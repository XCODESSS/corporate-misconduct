from collections import Counter
from datetime import date

import pytest
from scripts.audit_v2_period_ends import (
    classify,
    delay_band,
    era,
    extract_dates,
    fye_distance,
)


def run(text, recorded, filed, fye="31-12", form="10-K"):
    return classify(recorded, filed, fye, form, *extract_dates(text))


def test_extract_dates_expands_year_lists_and_separates_quarters():
    annual, mentioned = extract_dates(
        "For the years ended December 31, 2002, 2001 and 2000. "
        "Three months ended March 31, 2002. Year ended February 30, 2001."
    )
    assert annual == Counter({date(y, 12, 31): 1 for y in (2000, 2001, 2002)})
    assert mentioned[date(2002, 3, 31)] == 1
    assert extract_dates(None) == (Counter(), Counter())


def test_hollinger_pattern_is_confirmed_wrong():
    text = "year ended December 31, 2002 and 2001. " * 3
    result = run(text, date(2002, 3, 31), date(2003, 3, 31))
    assert result["status"] == "confirmed_wrong"
    assert result["text_period"] == date(2002, 12, 31)
    assert (result["recorded_delay_days"], result["text_delay_days"]) == (365, 90)


def test_filing_date_recorded_as_period_is_confirmed_wrong():
    text = "fiscal year ended December 31, 2009. At December 31, 2009 cash fell. " * 2
    result = run(text, date(2010, 3, 12), date(2010, 3, 12))
    assert result["status"] == "confirmed_wrong"


@pytest.mark.parametrize(
    ("text", "recorded", "filed", "fye"),
    [
        # 52-week year described by its calendar month end
        ("year ended December 31, 2005. " * 3, "2005-12-25", "2006-03-28", "31-12"),
        # genuinely late filing that also mentions a later year end
        (
            "year ended May 29, 2004. " * 5 + "fiscal year ended May 28, 2005.",
            "2004-05-29",
            "2006-10-06",
            "31-05",
        ),
        # annual end dated after filing is ignored
        (
            "year ended June 30, 2009. fiscal year ended June 30, 2010.",
            "2009-06-30",
            "2009-09-01",
            "30-06",
        ),
    ],
)
def test_legitimate_cases_are_consistent(text, recorded, filed, fye):
    result = run(text, date.fromisoformat(recorded), date.fromisoformat(filed), fye)
    assert result["status"] == "consistent_annual"


def test_old_year_only_text_is_unverifiable_and_transition_is_capped():
    text = "year ended December 31, 2014. " * 4
    row = run(text, date(2015, 12, 31), date(2016, 3, 15))
    assert row["status"] == "unverifiable"
    row = run(text, date(2015, 3, 31), date(2015, 6, 15), form="10-KT")
    assert row["status"] == "suspected"


def test_small_helpers():
    assert fye_distance(date(2010, 1, 2), "31-12") == 2
    assert fye_distance(date(2009, 2, 28), "29-02") == 0
    assert [delay_band(d) for d in (120, 121, 365, 366)] == [
        "<=120",
        "121-365",
        "121-365",
        ">365",
    ]
    assert [era(y) for y in (2006, 2007, 2010)] == ["<=2006", "2007-2009", "2010+"]
