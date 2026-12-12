import json

import pyarrow.parquet as pq
import pytest
from src.ingestion.ingest_firm_years import FirmYearsIngestion


def _record(cik, **extra):
    record = {
        "cik": cik,
        "name": f"CO {cik}",
        "city": "X",
        "state": "NY",
        "sic": "1000",
        "incorp_state": "NY",
        "filing_type": "10-K",
        "fye": "31-12",
        "filing_date": "01-03-2010",
        "reporting_date": "31-12-2009",
        "url": "https://www.sec.gov/x",
        "mda": f"text {cik}",
    }
    record.update(extra)
    return record


def _ingestion(tmp_path, firm_years, labels, batch_size):
    (tmp_path / "fy.json").write_text(json.dumps(firm_years), encoding="utf-8")
    (tmp_path / "lab.json").write_text(json.dumps(labels), encoding="utf-8")

    class Local(FirmYearsIngestion):
        FIRM_YEARS_FILE = tmp_path / "fy.json"
        LABEL_FIRM_YEARS_FILE = tmp_path / "lab.json"
        OUTPUT_FILE = tmp_path / "combined.parquet"
        REPORT_FILE = tmp_path / "report.json"

    return Local(batch_size=batch_size)


def test_ingestion_writes_fixed_size_batches_in_order(tmp_path):
    ingestion = _ingestion(
        tmp_path,
        [_record(1), _record(2), _record(3)],
        [_record(4), _record(5)],
        batch_size=2,
    )

    ingestion.run()

    parquet = pq.ParquetFile(tmp_path / "combined.parquet")
    table = parquet.read()
    assert table.column("cik").to_pylist() == [1, 2, 3, 4, 5]
    assert table.column("mda").to_pylist()[4] == "text 5"
    assert str(table.schema.field("cik").type) == "int64"
    assert (
        max(
            parquet.metadata.row_group(i).num_rows
            for i in range(parquet.metadata.num_row_groups)
        )
        <= 2
    )

    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert report["firm_year_records"] == 3
    assert report["label_firm_year_records"] == 2
    assert report["combined_records"] == 5
    assert report["batch_size"] == 2
    assert report["batches_written"] == 3
    assert report["schema_match"] is True


def test_missing_required_column_fails_without_output(tmp_path):
    broken = _record(1)
    del broken["mda"]
    ingestion = _ingestion(tmp_path, [broken], [_record(2)], batch_size=2)

    with pytest.raises(ValueError, match="mda"):
        ingestion.run()

    assert not (tmp_path / "combined.parquet").exists()


def test_unknown_fields_are_reported_and_schema_mismatch_flagged(tmp_path):
    ingestion = _ingestion(
        tmp_path,
        [_record(1)],
        [_record(2, extra_field="y")],
        batch_size=10,
    )

    ingestion.run()

    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert report["schema_match"] is False
    assert report["dropped_unknown_columns"] == ["extra_field"]
