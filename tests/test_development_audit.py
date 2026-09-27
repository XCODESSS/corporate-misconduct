import numpy as np
import pandas as pd
import pytest
from src.evaluation.development_audit import summarize_development


def fixture():
    years = [2015] * 40 + [2016] * 40 + [2017] * 40
    return pd.DataFrame(
        {
            "cik": [str(i + 1) for i in range(120)],
            "filing_type": ["10-K"] * 120,
            "filing_date": [f"01-03-{y}" for y in years],
            "reporting_date": [f"31-12-{y - 1}" for y in years],
            "filing_year": years,
            "reporting_year": np.array(years) - 1,
            "fraudulent": ([1] * 30 + [0] * 10) * 3,
            "mda_text_available": [1] * 120,
            "feature": [0.2] * 120,
        }
    )


def test_fold_inventory_includes_skipped_years():
    result = summarize_development(fixture(), ["feature"])
    assert result["rows"] == 120
    assert [x["eligible"] for x in result["folds"]] == [False, True, True]
    assert result["folds"][0]["reason"] == "no_training_rows"
    assert result["folds"][1]["train_max"] < result["folds"][1]["test_min"]
    assert result["folds"][1]["calibration_status"] == "empty_partition"


@pytest.mark.parametrize(
    "column,value,message",
    [
        ("filing_date", "01-01-2019", "2019"),
        ("filing_date", "bad", "invalid filing"),
        ("filing_year", 1900, "year mismatch"),
        ("fraudulent", 2, "binary"),
        ("cik", None, "identity"),
    ],
)
def test_rejects_invalid_inputs(column, value, message):
    frame = fixture()
    frame.loc[0, column] = value
    with pytest.raises(ValueError, match=message):
        summarize_development(frame, ["feature"])


def test_quality_and_skipped_positive_counts():
    frame = fixture()
    frame.loc[80:, "fraudulent"] = 0
    frame.loc[1, "feature"] = np.nan
    frame.loc[2, "feature"] = np.inf
    frame.loc[3] = frame.loc[0]
    result = summarize_development(frame, ["feature"])
    assert result["duplicate_id_rows"] == 2
    assert result["missing"]["feature"] == 1
    assert result["infinite"]["feature"] == 1
    assert result["folds"][-1]["reason"] == "fewer_than_30_positives"


def test_calibration_inventory_matches_existing_year_partition():
    from src.evaluation.calibration import ProbabilityCalibrator

    frame = fixture()
    extra = frame.iloc[:40].copy()
    extra["cik"] = [str(1000 + i) for i in range(40)]
    extra["filing_date"] = "01-03-2018"
    extra["reporting_date"] = "31-12-2017"
    extra["filing_year"] = 2018
    extra["reporting_year"] = 2017
    frame = pd.concat([frame, extra], ignore_index=True)
    report = summarize_development(frame, ["feature"])
    train_years = frame.loc[frame.filing_year < 2018, "filing_year"].to_numpy()
    calibrator = ProbabilityCalibrator(strategy="chronological_holdout")
    fit, calibration = calibrator._chronological_holdout_indices(train_years)
    observed = report["folds"][-1]
    assert observed["fit_n"] == len(fit)
    assert observed["calibration_n"] == len(calibration)
    assert observed["calibration_start_year"] == int(train_years[calibration].min())
    with pytest.raises(ValueError, match="empty"):
        calibrator._chronological_holdout_indices(np.array([2015] * 40))
