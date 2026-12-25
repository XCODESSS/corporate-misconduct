"""D-015 check 2: case selection and lead extraction."""

import pandas as pd
from scripts.freeze_d015_cases import passages, select_cases


def test_only_fraud_filings_121_to_365_days_late_are_selected():
    delays = [120, 121, 365, 366, 200]
    period_end = pd.Timestamp("2001-12-31")
    filed = [period_end + pd.Timedelta(days=d) for d in delays]
    predictions = pd.DataFrame(
        {
            "target_row": [4, 3, 2, 1, 0],
            "fold": 2002,
            "cik": list("abcde"),
            "label": [1, 1, 1, 1, 0],
            "filing_date": [d.strftime("%d-%m-%Y") for d in filed],
            "reporting_date": period_end,
        }
    )
    cases = select_cases(predictions)
    assert cases["target_row"].tolist() == [2, 3]
    assert cases["delay_days"].tolist() == [365, 121]


def test_passages_merge_nearby_leads_and_ignore_ordinary_text():
    assert passages("Revenue rose because we sold more units.") == []
    text = "On May 1 we announced a restatement. The Audit Committee began a review."
    assert passages(text) == [text]
    far = "restatement" + " x" * 2000 + " subpoena"
    assert len(passages(far)) == 2
