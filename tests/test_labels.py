"""Tests for AAER ingestion and label merging."""

import pandas as pd
from src.ingestion.ingest_labels import FraudPeriodsIngestion
from src.ingestion.merge_labels import LabelMerger, period_overlaps

T = pd.Timestamp


def make_aaer(**overrides: str) -> dict:
    row = dict.fromkeys(FraudPeriodsIngestion.COLUMN_NAMES)
    row.update(
        cik="876883",
        fraud_start="01-2009",
        fraud_end="12-2014",
        certainty_start="1",
        certainty_end="1",
        aaerNo="AAER-1",
        dateTime="2017-01-18T08:24:41-05:00",
        fsf="1",
        corruption="0",
    )
    row.update(overrides)
    return row


def test_bribery_only_releases_are_excluded() -> None:
    ingestion = FraudPeriodsIngestion()
    frame = pd.DataFrame(
        [
            make_aaer(),
            make_aaer(cik="1", fsf=None, corruption="1"),
            make_aaer(cik="2", fsf="1", corruption="1"),
        ]
    )

    kept = ingestion.exclude_out_of_scope(ingestion.prepare_dataset(frame))

    assert kept["cik"].tolist() == ["876883", "2"]
    assert ingestion.excluded_bribery_only == 1
    assert ingestion.report()["excluded_bribery_only"] == 1


def test_prepared_periods_keep_release_identity() -> None:
    prepared = FraudPeriodsIngestion().prepare_dataset(pd.DataFrame([make_aaer()]))

    assert prepared.loc[0, "aaer_no"] == "AAER-1"
    assert prepared.loc[0, "aaer_record_time"] == "2017-01-18T08:24:41-05:00"
    assert prepared.loc[0, "fsf"] == "1"
    assert prepared.loc[0, "corruption"] == "0"


def test_fiscal_year_overlapping_fraud_window_is_positive() -> None:
    assert period_overlaps(T("2005-12-31"), T("2005-01-01"), T("2005-06-30"))


def test_fiscal_years_outside_fraud_window_are_negative() -> None:
    assert not period_overlaps(T("2004-12-31"), T("2005-01-01"), T("2005-06-30"))
    assert not period_overlaps(T("2006-06-30"), T("2005-01-01"), T("2005-06-30"))
    assert not period_overlaps(pd.NaT, T("2005-01-01"), T("2005-06-30"))


def test_label_dataset_uses_overlap_rule() -> None:
    firm_years = pd.DataFrame(
        {
            "cik": ["0000000001", "0000000001"],
            "reporting_date": [T("2004-12-31"), T("2005-12-31")],
        }
    )
    lookup = {"0000000001": [(T("2005-01-01"), T("2005-06-30"), 1, 1)]}

    labeled = LabelMerger().label_dataset(firm_years, lookup)

    assert labeled["fraudulent"].tolist() == [0, 1]
    assert labeled.loc[1, "matched_fraud_end"] == T("2005-06-30")


def test_reporting_dates_parse_with_explicit_day_first_format() -> None:
    firm_years = pd.DataFrame(
        {"cik": ["1", "2"], "reporting_date": ["2009-03-05", "31-12-2009"]}
    )

    prepared, _ = LabelMerger().prepare_datasets(firm_years, pd.DataFrame({"cik": []}))

    assert pd.isna(prepared.loc[0, "reporting_date"])
    assert prepared.loc[1, "reporting_date"] == T("2009-12-31")
