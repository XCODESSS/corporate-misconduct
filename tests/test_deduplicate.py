"""Tests for filing-period deduplication."""

from pathlib import Path

import pandas as pd
from src.preprocessing.deduplicate import Deduplicator, select_canonical_rows


def meta(rows: list[tuple]) -> pd.DataFrame:
    return pd.DataFrame(
        rows, columns=["cik", "reporting_date", "filing_date", "mda_length"]
    ).assign(reporting_date=lambda f: pd.to_datetime(f["reporting_date"]))


def test_earliest_filing_wins_within_a_period() -> None:
    keep = select_canonical_rows(
        meta(
            [
                ("1", "2008-12-31", "20-04-2009", 900),
                ("1", "2008-12-31", "15-03-2009", 100),
                ("1", "2007-12-31", "15-03-2008", 50),
                ("2", None, "01-01-2009", 10),
                (None, "2008-12-31", "01-01-2009", 10),
            ]
        )
    )

    assert keep.tolist() == [False, True, True, True, True]


def test_longest_text_breaks_same_day_ties() -> None:
    keep = select_canonical_rows(
        meta(
            [
                ("1", "2008-12-31", "15-03-2009", 100),
                ("1", "2008-12-31", "15-03-2009", 900),
            ]
        )
    )

    assert keep.tolist() == [False, True]


def test_run_writes_one_row_per_period(tmp_path: Path) -> None:
    source = tmp_path / "in.parquet"
    pd.DataFrame(
        {
            "cik": ["1", "1", "1"],
            "reporting_date": pd.to_datetime(
                ["2008-12-31", "2008-12-31", "2007-12-31"]
            ),
            "filing_date": ["20-04-2009", "15-03-2009", "15-03-2008"],
            "mda": ["long text here", "short", "older"],
            "fraudulent": [0, 0, 1],
        }
    ).to_parquet(source, index=False)
    stage = type(
        "TmpDeduplicator",
        (Deduplicator,),
        {
            "INPUT_FILE": source,
            "OUTPUT_FILE": tmp_path / "out.parquet",
            "REPORT_FILE": tmp_path / "report.json",
        },
    )

    stage().run()

    out = pd.read_parquet(tmp_path / "out.parquet")
    assert out["filing_date"].tolist() == ["15-03-2009", "15-03-2008"]
    assert (tmp_path / "report.json").exists()
