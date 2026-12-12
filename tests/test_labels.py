"""Tests for AAER ingestion and label merging."""

import pandas as pd
from src.ingestion.ingest_labels import FraudPeriodsIngestion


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
