"""Keep only development filing years before labels are attached."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from configs.dataset_v2 import DEVELOPMENT_END_YEAR

FILING_DATE_FORMAT = "%d-%m-%Y"


def restrict_to_development(
    input_file: Path,
    output_file: Path,
    report_file: Path,
) -> dict:
    """Stream input_file and write only rows filed before DEVELOPMENT_END_YEAR."""

    parquet = pq.ParquetFile(input_file)
    rows_read = rows_written = invalid = 0
    writer = None
    try:
        for batch in parquet.iter_batches(batch_size=4096):
            table = pa.Table.from_batches([batch])
            dates = pd.to_datetime(
                pd.Series(table.column("filing_date").to_pylist()),
                format=FILING_DATE_FORMAT,
                errors="coerce",
            )
            invalid += int(dates.isna().sum())
            mask = (dates.dt.year < DEVELOPMENT_END_YEAR).to_numpy(dtype=bool)
            kept = table.filter(pa.array(mask))
            rows_read += table.num_rows
            if kept.num_rows:
                if writer is None:
                    writer = pq.ParquetWriter(
                        output_file, kept.schema, compression="snappy"
                    )
                writer.write_table(kept)
                rows_written += kept.num_rows
    finally:
        if writer is not None:
            writer.close()

    report = {
        "rows_read": rows_read,
        "rows_written": rows_written,
        "rows_excluded_2019_or_later": rows_read - rows_written - invalid,
        "invalid_filing_dates": invalid,
        "development_end_year_exclusive": DEVELOPMENT_END_YEAR,
    }
    report_file.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report
