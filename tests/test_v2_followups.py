"""D-014 follow-up runs: filing-delay ablation and late-filer removal."""

import json

import numpy as np
import pandas as pd
import pytest
from configs.dataset_v2 import V2_FEATURE_COLUMNS
from src.evaluation.v2_baselines import compare_runs, run_baseline, run_manifest
from src.evaluation.v2_protocol import ERAS, RUNS
from src.utils.fingerprints import sha256_file
from tests.test_v2_baselines import _v2_files, fake_scorer

# Negative filers (issuer 20) in each year 2000-2005.
DELAY = "filing_delay_log_days"
LATE_ROWS = [20, 80, 140, 200, 260, 320]


@pytest.fixture(autouse=True)
def prohibit_fitting(monkeypatch):
    from sklearn.dummy import DummyClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler

    def forbidden(*args, **kwargs):
        raise AssertionError("real model fitting is prohibited in implementation tests")

    for cls in (DummyClassifier, LogisticRegression, StandardScaler):
        monkeypatch.setattr(cls, "fit", forbidden)


def _with_late_filers(tmp_path):
    features, manifest = _v2_files(tmp_path)
    frame = pd.read_parquet(features)
    # Reporting date two years before filing: delay well over 365 days.
    frame.loc[LATE_ROWS, "reporting_date"] = frame.loc[
        LATE_ROWS, "reporting_date"
    ] - pd.DateOffset(years=2)
    frame.to_parquet(features, index=False)
    manifest.write_text(
        json.dumps({"output_sha256": sha256_file(features), "rows": len(frame)}),
        encoding="utf-8",
    )
    return features, manifest


def test_follow_up_runs_are_registered_as_pre_registered():
    assert RUNS["B_no_delay"] == {
        "features": tuple(c for c in V2_FEATURE_COLUMNS if c != DELAY),
        "exclude_serial": True,
    }
    assert len(RUNS["B_no_delay"]["features"]) == len(V2_FEATURE_COLUMNS) - 1
    assert RUNS["B_no_late"] == {
        "features": tuple(V2_FEATURE_COLUMNS),
        "exclude_serial": True,
        "max_filing_delay_days": 365,
    }
    assert ERAS == {"1998-2006": (1998, 2006), "2010-2018": (2010, 2018)}


def test_existing_run_manifests_are_unchanged():
    for name in ("A", "A_serial", "B", "B_no_delay"):
        manifest = run_manifest(name, {"rows": 1}, {"folds": []}, 200, 1)
        assert "max_filing_delay_days" not in manifest
        assert set(manifest) == {
            "policy",
            "run",
            "features",
            "exclude_serial",
            "input",
            "schedule",
            "replicates",
            "attempt",
        }
    late = run_manifest("B_no_late", {"rows": 1}, {"folds": []}, 200, 1)
    assert late["max_filing_delay_days"] == 365


def test_late_filers_leave_training_and_test_but_folds_stay(tmp_path):
    features, manifest = _with_late_filers(tmp_path)
    results = tmp_path / "results"
    full = run_baseline("B", features, manifest, results, 10, scorer=fake_scorer)
    late = run_baseline(
        "B_no_late", features, manifest, results, 10, scorer=fake_scorer
    )
    folds_full = pd.read_csv(full / "folds.csv")
    folds_late = pd.read_csv(late / "folds.csv")
    assert folds_full["fold"].tolist() == folds_late["fold"].tolist()
    assert folds_full["late_excluded_n"].tolist() == [0, 0]
    # Fold 2002 trains on 2000-2001 (late rows 20, 80) and tests 2002-2003
    # (late rows 140, 200); fold 2004 trains on 2000-2003 and tests 2004-2005.
    assert folds_late["late_excluded_n"].tolist() == [4, 6]
    assert (folds_full["train_kept_n"] - folds_late["train_kept_n"]).tolist() == [2, 4]
    assert folds_full["test_n"].tolist() == [120, 120]
    assert folds_late["test_n"].tolist() == [118, 118]
    rows_full = set(pd.read_parquet(full / "predictions.parquet")["target_row"])
    rows_late = set(pd.read_parquet(late / "predictions.parquet")["target_row"])
    assert rows_full - rows_late == {140, 200, 260, 320}
    assert rows_late < rows_full


def test_compare_requires_shared_rows_flag_for_different_test_rows(tmp_path):
    features, manifest = _with_late_filers(tmp_path)
    results = tmp_path / "results"
    full = run_baseline("B", features, manifest, results, 10, scorer=fake_scorer)
    late = run_baseline(
        "B_no_late", features, manifest, results, 10, scorer=fake_scorer
    )
    with pytest.raises(ValueError, match="same test rows"):
        compare_runs(full, late, replicates=10)
    result = compare_runs(full, late, replicates=10, shared_rows_only=True)
    assert result["rows"] == {"shared": 236, "left_only": 4, "right_only": 0}
    assert result["valid_replicates"] > 0


def test_compare_reports_each_era(tmp_path):
    features, manifest = _v2_files(tmp_path)
    results = tmp_path / "results"
    a = run_baseline("A", features, manifest, results, 10, scorer=fake_scorer)
    b = run_baseline("B", features, manifest, results, 10, scorer=fake_scorer)
    result = compare_runs(a, b, replicates=10)
    assert result["rows"] == {"shared": 240, "left_only": 0, "right_only": 0}
    assert set(result["eras"]) == {"1998-2006", "2010-2018"}
    early = result["eras"]["1998-2006"]
    assert early["folds"] == [2002, 2004]
    assert early["point"] == result["point"]
    assert result["eras"]["2010-2018"] is None
    assert np.isfinite(early["point"]["recall_at_5_percent"])
