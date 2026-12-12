"""Tests for v2 point-in-time feature functions."""

import math

import pandas as pd
import pytest
from src.features.v2_features import (
    filing_delay_log_days,
    industry_relative_rates,
    parse_filing_dates,
    prior_mda_change,
    transition_report_flag,
)


def test_filing_delay_is_log_days_after_period_end() -> None:
    delay = filing_delay_log_days(
        pd.Series(["31-03-2009", "15-01-2009"]),
        pd.Series(pd.to_datetime(["2008-12-31", "2009-01-15"])),
    )

    assert delay.tolist() == pytest.approx([math.log1p(90), 0.0])


def test_transition_flag_marks_only_10kt() -> None:
    flags = transition_report_flag(pd.Series(["10-K", " 10-kt ", None]))

    assert flags.tolist() == [0.0, 1.0, 0.0]


def test_prior_change_uses_only_recent_earlier_filing_of_same_company() -> None:
    frame = pd.DataFrame(
        {
            "cik": ["A", "A", "A", "B"],
            "filing_date": ["01-03-2006", "01-03-2005", "01-03-2009", "01-03-2006"],
            "mda": ["revenue rose revenue rose", "revenue rose", "cash fell", "x"],
        }
    )

    result = prior_mda_change(frame)

    assert result.loc[0, "has_prior_mda"] == 1.0
    assert result.loc[0, "mda_prior_similarity"] == pytest.approx(1.0)
    assert result.loc[0, "mda_log_length_change"] == pytest.approx(math.log(2))
    assert result.loc[[1, 2, 3], "has_prior_mda"].tolist() == [0.0, 0.0, 0.0]
    assert result.loc[[1, 2, 3], "mda_prior_similarity"].isna().all()


def test_industry_rates_compare_with_previous_year_peers() -> None:
    rows = [
        {"sic": "3679", "filing_date": "01-03-2007", "negative_density": 0.01 * k}
        for k in range(1, 6)
    ]
    rows += [
        {"sic": "3600", "filing_date": "01-03-2008", "negative_density": 0.05},
        {"sic": "", "filing_date": "01-03-2008", "negative_density": 0.10},
        {"sic": "7372", "filing_date": "01-03-2008", "negative_density": 0.10},
    ]

    result = industry_relative_rates(pd.DataFrame(rows), ("negative_density",))

    assert result.loc[5, "negative_density_industry_rel"] == pytest.approx(0.02)
    assert result.loc[5, "industry_peer_available"] == 1.0
    assert result.loc[[0, 6, 7], "negative_density_industry_rel"].isna().all()
    assert result.loc[[0, 6, 7], "industry_peer_available"].tolist() == [0.0] * 3


def test_invalid_filing_dates_are_rejected() -> None:
    with pytest.raises(ValueError, match="invalid filing date"):
        parse_filing_dates(pd.Series(["2008-12-31"]))
