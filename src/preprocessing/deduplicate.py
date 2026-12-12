"""
Remove duplicate filings of the same reporting period.

Key: (cik, reporting_date). Canonical row: earliest filing date,
then longest MD&A, then earliest position. Rows missing either key
part are always kept.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import configs.settings as settings
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from src.utils.logger import get_logger

logger = get_logger(__name__)

FILING_DATE_FORMAT = "%d-%m-%Y"
DUPLICATE_KEY = ["cik", "reporting_date"]
CANONICAL_RULE = "earliest filing_date, then longest mda, then earliest row"


def select_canonical_rows(meta: pd.DataFrame) -> np.ndarray:
    """Boolean keep-mask: one canonical row per (cik, reporting_date)."""

    keyed = (meta["cik"].notna() & meta["reporting_date"].notna()).to_numpy()
    ranking = pd.DataFrame(
        {
            "cik": meta["cik"].to_numpy(),
            "reporting_date": meta["reporting_date"].to_numpy(),
            "filed": pd.to_datetime(
                meta["filing_date"], format=FILING_DATE_FORMAT, errors="coerce"
            ).to_numpy(),
            "neg_length": -meta["mda_length"].fillna(0).to_numpy(),
            "position": np.arange(len(meta)),
        }
    )[keyed]
    ranking = ranking.sort_values(
        [*DUPLICATE_KEY, "filed", "neg_length", "position"],
        na_position="last",
        kind="stable",
    )
    winners = ranking.drop_duplicates(DUPLICATE_KEY, keep="first")["position"]
    keep = ~keyed
    keep[winners.to_numpy()] = True
    return keep


class Deduplicator:
    INPUT_FILE = settings.INTERIM_CLEANED_DIR / "quality_checked_firm_years.parquet"
    OUTPUT_FILE = settings.INTERIM_CLEANED_DIR / "deduplicated_firm_years.parquet"
    REPORT_FILE = settings.INTERIM_VALIDATED_DIR / "deduplication_report.json"

    BATCH_SIZE = 4096

    def __init__(self) -> None:
        self.rows_read = 0
        self.rows_written = 0
        self.duplicate_rows = 0
        self.same_company_same_year_rows = 0
        self.duplicate_examples: list[dict[str, Any]] = []

    def read_meta(self, parquet: pq.ParquetFile) -> pd.DataFrame:
        parts = []
        for batch in parquet.iter_batches(
            batch_size=self.BATCH_SIZE,
            columns=["cik", "reporting_date", "filing_date", "mda"],
        ):
            lengths = pc.utf8_length(batch.column("mda").fill_null(""))
            parts.append(
                pd.DataFrame(
                    {
                        "cik": batch.column("cik").to_pandas(),
                        "reporting_date": batch.column("reporting_date").to_pandas(),
                        "filing_date": batch.column("filing_date").to_pandas(),
                        "mda_length": lengths.to_pandas(),
                    }
                )
            )
        return pd.concat(parts, ignore_index=True)

    def run(self) -> Path:
        parquet = pq.ParquetFile(self.INPUT_FILE)
        meta = self.read_meta(parquet)
        keep = select_canonical_rows(meta)

        self.rows_read = len(meta)
        self.rows_written = int(keep.sum())
        self.duplicate_rows = self.rows_read - self.rows_written
        dropped = meta.loc[~keep].head(25)
        self.duplicate_examples = [
            {
                "cik": row.cik,
                "reporting_date": str(row.reporting_date.date()),
                "filing_date": row.filing_date,
            }
            for row in dropped.itertuples()
        ]
        kept = meta.loc[keep]
        self.same_company_same_year_rows = int(
            kept.assign(year=kept["reporting_date"].dt.year)
            .dropna(subset=["cik", "year"])
            .duplicated(["cik", "year"])
            .sum()
        )

        offset = 0
        writer = None
        try:
            for batch in parquet.iter_batches(batch_size=self.BATCH_SIZE):
                mask = keep[offset : offset + batch.num_rows]
                offset += batch.num_rows
                table = pa.Table.from_batches([batch]).filter(pa.array(mask))
                if table.num_rows:
                    if writer is None:
                        writer = pq.ParquetWriter(
                            self.OUTPUT_FILE, table.schema, compression="snappy"
                        )
                    writer.write_table(table)
        finally:
            if writer is not None:
                writer.close()

        self.validate_output()
        self.write_report()
        return self.OUTPUT_FILE

    def validate_output(self) -> None:
        written = pd.read_parquet(self.OUTPUT_FILE, columns=DUPLICATE_KEY)
        if len(written) != self.rows_written:
            raise ValueError(
                f"Row mismatch: expected {self.rows_written}, got {len(written)}"
            )
        keyed = written.dropna(subset=DUPLICATE_KEY)
        if keyed.duplicated(DUPLICATE_KEY).any():
            raise ValueError("Duplicate found after deduplication.")

    def report(self) -> dict[str, Any]:
        pct = (self.duplicate_rows / self.rows_read * 100) if self.rows_read else 0
        return {
            "input_records": self.rows_read,
            "output_records": self.rows_written,
            "duplicate_records": self.duplicate_rows,
            "duplicate_percentage": round(pct, 4),
            "duplicate_key": DUPLICATE_KEY,
            "canonical_rule": CANONICAL_RULE,
            "same_company_same_year_rows": self.same_company_same_year_rows,
            "sample_duplicate_records": self.duplicate_examples,
        }

    def write_report(self) -> None:
        with open(self.REPORT_FILE, "w", encoding="utf-8") as f:
            json.dump(self.report(), f, indent=4, ensure_ascii=False)

    def log_summary(self) -> None:
        logger.info("=" * 60)
        logger.info("Deduplication Summary")
        for key, value in self.report().items():
            if key != "sample_duplicate_records":
                logger.info("%s: %s", key, value)
        logger.info("=" * 60)


def deduplicate_dataset() -> Path:
    deduplicator = Deduplicator()
    output = deduplicator.run()
    deduplicator.log_summary()
    return output


def main() -> None:
    output = deduplicate_dataset()
    logger.info("Deduplicated dataset written to: %s", output)


if __name__ == "__main__":
    main()
