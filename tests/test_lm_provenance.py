import pandas as pd
import pytest
from src.evaluation.lm_provenance import audit_lm_source


def test_coverage_does_not_hide_late_or_duplicate_source_rows(tmp_path):
    path = tmp_path / "lm.csv"
    path.write_text(
        "CIK,FILING_DATE\n1,20151231\n1,20150101\n2,invalid\n",
        encoding="utf-8",
    )
    frame = pd.DataFrame(
        {
            "cik": ["0000000001", "0000000002"],
            "reporting_year": [2015, 2015],
            "filing_date": ["01-03-2015", "01-03-2015"],
        }
    )
    result = audit_lm_source(frame, path)
    assert result["matched_rows"] == 1
    assert result["unmatched_rows"] == 1
    assert result["duplicate_required_source_rows"] == 1
    assert result["later_source_rows"] == 1
    assert result["different_source_date_rows"] == 1
    assert result["invalid_source_dates"] == 1


def test_matching_date_is_not_named_verified_provenance(tmp_path):
    path = tmp_path / "lm.csv"
    path.write_text("CIK,FILING_DATE\n1,20150301\n", encoding="utf-8")
    frame = pd.DataFrame(
        {"cik": ["1"], "reporting_year": [2015], "filing_date": ["01-03-2015"]}
    )
    result = audit_lm_source(frame, path)
    assert result["same_source_date_rows"] == 1
    assert result["exact_filing_identity_verified"] is False


def test_rejects_non_development_rows_before_source_read(tmp_path):
    frame = pd.DataFrame(
        {"cik": ["1"], "reporting_year": [2018], "filing_date": ["01-03-2019"]}
    )
    with pytest.raises(ValueError, match="2019"):
        audit_lm_source(frame, tmp_path / "must_not_be_opened.csv")
