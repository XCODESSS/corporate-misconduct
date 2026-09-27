import pandas as pd
import pytest
from src.features.lm_exact_match import COUNTS, match_filings


def target():
    return pd.DataFrame(
        [
            {
                "cik": "2098",
                "url": "https://www.sec.gov/Archives/edgar/data/2098/0000950123-96-001318.txt",
                "filing_date": "26-03-1996",
                "reporting_date": "1995-12-31",
                "filing_type": "10-K",
            }
        ]
    )


def source(**changes):
    raw = dict(
        CIK="2098",
        ACC_NUM="0000950123-96-001318",
        FILING_DATE="19960326",
        CPR="19951231",
        FORM_TYPE="10-K",
        **{c: "1" for c in COUNTS},
    )
    raw["N_Words"] = "100"
    raw.update(changes)
    return raw


def test_composite_key_avoids_other_company():
    result = match_filings(target(), [source(CIK="9999"), source()])
    assert result.loc[0, "lm_status"] == "matched"
    assert result.loc[0, "lm_source_cik"] == "0000002098"
    assert result.loc[0, "N_Words"] == 100
    assert not result.loc[0, "lm_historical_feature_vintage_verified"]


@pytest.mark.parametrize(
    "change,status",
    [
        ({"FILING_DATE": "19960327"}, "source_after_target"),
        ({"FILING_DATE": "19960325"}, "filing_date_mismatch"),
        ({"FORM_TYPE": "10-K/A"}, "form_mismatch"),
        ({"CPR": "19941231"}, "period_mismatch"),
        ({"N_Words": "-1"}, "invalid_source"),
    ],
)
def test_mismatch_never_attaches_counts(change, status):
    result = match_filings(target(), [source(**change)])
    assert result.loc[0, "lm_status"] == status
    assert pd.isna(result.loc[0, "N_Words"])


def test_duplicates_are_not_resolved_by_source_order():
    same = match_filings(target(), [source(), source()])
    assert same.loc[0, "lm_status"] == "matched"
    assert same.loc[0, "lm_identical_duplicates"] == 1
    for rows in (
        [source(), source(N_Negative="2")],
        [source(N_Negative="2"), source()],
    ):
        result = match_filings(target(), rows)
        assert result.loc[0, "lm_status"] == "conflicting_source_rows"
        assert pd.isna(result.loc[0, "N_Negative"])


def test_missing_source_and_missing_period():
    assert match_filings(target(), []).loc[0, "lm_status"] == "missing_source"
    r = match_filings(target(), [source(CPR="")])
    assert r.loc[0, "lm_status"] == "matched" and r.loc[0, "lm_missing_cpr"]


def test_amendment_is_its_own_filing():
    t = target()
    t["filing_type"] = "10-K/A"
    t["url"] = "https://www.sec.gov/Archives/edgar/data/2098/0000950123-96-001319.txt"
    assert match_filings(t, [source()]).loc[0, "lm_status"] == "missing_source"
    r = match_filings(t, [source(ACC_NUM="0000950123-96-001319", FORM_TYPE="10-K-A")])
    assert r.loc[0, "lm_status"] == "matched"


def test_no_later_development_rows_or_duplicate_targets():
    t = target()
    t["filing_date"] = "01-01-2019"
    with pytest.raises(ValueError):
        match_filings(t, [source()])
    with pytest.raises(ValueError):
        match_filings(pd.concat([target(), target()], ignore_index=True), [source()])


def test_reader_keeps_cross_chunk_duplicates(tmp_path):
    from src.features.lm_exact_match import read_candidates

    path = tmp_path / "lm.csv"
    pd.DataFrame([source(), source()]).to_csv(path, index=False)
    rows = read_candidates(path, {"000095012396001318"}, chunk_size=1)
    assert [r["_record_number"] for r in rows] == [1, 2]
    assert match_filings(target(), rows).loc[0, "lm_identical_duplicates"] == 1


def test_other_company_and_invalid_target_are_not_guessed():
    assert (
        match_filings(target(), [source(CIK="9999")]).loc[0, "lm_status"]
        == "cik_mismatch"
    )
    invalid = target()
    invalid["url"] = "https://example.com/not-a-filing"
    assert match_filings(invalid, [source()]).loc[0, "lm_status"] == "invalid_target"


def test_same_day_records_still_require_the_accession():
    wrong = source(ACC_NUM="0000950123-96-001319", N_Negative="70")
    result = match_filings(target(), [wrong, source()])
    assert result.loc[0, "N_Negative"] == 1.0


@pytest.mark.parametrize(
    "changes",
    [
        {"N_Words": "nan"},
        {"N_Words": "inf"},
        {"N_Words": "1.5"},
        {"CPR": "invalid"},
        {"FILING_DATE": "19960230"},
    ],
)
def test_invalid_source_fields(changes):
    assert (
        match_filings(target(), [source(**changes)]).loc[0, "lm_status"]
        == "invalid_source"
    )


def test_relevant_malformed_identifiers_stop_inspection(tmp_path):
    from src.features.lm_exact_match import read_candidates

    path = tmp_path / "source.csv"
    pd.DataFrame([source(CIK="oops")]).to_csv(path, index=False)
    with pytest.raises(ValueError):
        read_candidates(path, {"000095012396001318"})


def test_unused_vendor_fields_do_not_change_consumed_counts():
    result = match_filings(target(), [source(unused="a"), source(unused="b")])
    assert result.loc[0, "lm_identical_duplicates"] == 1
    assert len(set(result.loc[0, "lm_raw_row_hashes"])) == 2


def test_zero_words_match_but_are_not_invented():
    assert match_filings(target(), [source(N_Words="0")]).loc[0, "N_Words"] == 0
