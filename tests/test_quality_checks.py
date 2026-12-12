"""Tests for quality filtering and its report."""

from src.preprocessing.quality_checks import QualityChecker

LONG_TEXT = "word " * 250


def record(**overrides) -> dict:
    base = {
        "filing_type": "10-K",
        "filing_date": "15-03-2008",
        "mda": LONG_TEXT,
        "fraudulent": 0,
    }
    base.update(overrides)
    return base


def test_each_removed_row_counts_once_under_its_primary_reason() -> None:
    checker = QualityChecker()
    rows = [
        record(),
        record(filing_type="10-K/A", mda="short"),
        record(mda="short text", fraudulent=1),
    ]

    kept = [checker.should_keep(row) for row in rows]

    assert kept == [True, False, False]
    assert dict(checker.removed_by_reason) == {"amended_filing": 1, "short_mda": 1}
    assert checker.rows_with_multiple_reasons == 1


def test_report_reasons_add_up_to_rows_removed() -> None:
    checker = QualityChecker()
    for row in (record(), record(mda="x"), record(filing_type="10-K/A", mda="x")):
        checker.rows_read += 1
        checker.rows_written += int(checker.should_keep(row))

    report = checker.report()

    assert sum(report["removed_by_primary_reason"].values()) == report["total_removed"]


def test_label_rates_cover_development_years_only() -> None:
    checker = QualityChecker()
    checker.should_keep(record(mda="x", fraudulent=1))
    checker.should_keep(record(fraudulent=1))
    checker.should_keep(record(filing_date="15-03-2019", fraudulent=1))

    rates = checker.report()["development_label_rates"]

    assert rates["short_mda"] == {"rows": 1, "positives": 1, "positive_rate": 1.0}
    assert rates["kept"] == {"rows": 1, "positives": 1, "positive_rate": 1.0}
    assert sum(group["rows"] for group in rates.values()) == 2
