import numpy as np
import pandas as pd
import pytest
from src.evaluation.v2_folds import (
    build_folds,
    case_keys,
    new_company_positives,
    parse_filing_dates,
    serial_keep_mask,
)

T = pd.Timestamp


def test_filing_dates_use_the_explicit_day_first_format():
    parsed = parse_filing_dates(["31-12-2009", "05-03-2009"])
    assert parsed.dt.month.tolist() == [12, 3]
    with pytest.raises(ValueError, match="invalid filing date count: 1"):
        parse_filing_dates(["05-03-2009", "2009-03-05"])


def test_single_year_folds_need_enough_test_positives():
    years = np.repeat([2000, 2001, 2002], 10)
    labels = np.array([1] * 3 + [0] * 7 + [1] * 2 + [0] * 8 + [1] * 4 + [0] * 6)
    schedule = build_folds(years, labels, 3, 1, 2)
    assert schedule["scheme"] == "single_year"
    assert [f["fold"] for f in schedule["folds"]] == [2002]
    assert schedule["uncovered_years"] == [2000, 2001]
    assert schedule["folds"][0]["train_n"] == 20


def test_two_year_windows_when_too_few_single_years_qualify():
    years = np.repeat([2000, 2001, 2002, 2003, 2004], 10)
    labels = np.tile([1, 1] + [0] * 8, 5)
    schedule = build_folds(years, labels, 3, 2, 2)
    assert schedule["scheme"] == "2_year_windows"
    assert [f["test_years"] for f in schedule["folds"]] == [[2001, 2002], [2003, 2004]]
    assert schedule["folds"][0]["train_n"] == 10
    assert schedule["uncovered_years"] == [2000]


def _cases():
    return pd.DataFrame(
        {
            "cik": ["1", "1", "1", "2", "2", "3"],
            "fraudulent": [1, 1, 1, 1, 0, 1],
            "matched_fraud_start": [T("2001-01-01")] * 3
            + [T("1999-01-01"), pd.NaT, T("2003-01-01")],
            "matched_fraud_end": [T("2003-12-31")] * 3
            + [T("1999-12-31"), pd.NaT, T("2003-12-31")],
        }
    )


def test_training_rows_of_a_case_continuing_into_test_are_excluded():
    frame = _cases()
    keys = case_keys(frame)
    assert keys.isna().tolist() == [False, False, False, False, True, False]
    keep = serial_keep_mask(keys, np.array([0, 1, 3, 4]), np.array([2, 5]))
    assert keep.tolist() == [False, False, True, True]


def test_new_company_positives_ignore_issuers_already_positive_in_training():
    frame = _cases()
    labels = frame["fraudulent"].to_numpy()
    mask = new_company_positives(
        frame["cik"], labels, np.array([0, 1, 3, 4]), np.array([2, 5])
    )
    assert mask.tolist() == [False, True]
