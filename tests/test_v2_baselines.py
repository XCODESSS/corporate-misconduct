"""v2 baseline wiring with fake models; real fitting is prohibited."""

import json

import numpy as np
import pandas as pd
import pytest
from configs.dataset_v2 import V2_FEATURE_COLUMNS
from src.evaluation.v2_baselines import (
    chronological_split,
    compare_runs,
    fit_and_score,
    load_v2,
    preflight,
    run_baseline,
)
from src.utils.fingerprints import sha256_file


@pytest.fixture(autouse=True)
def prohibit_fitting(monkeypatch):
    from sklearn.dummy import DummyClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler

    def forbidden(*args, **kwargs):
        raise AssertionError("real model fitting is prohibited in implementation tests")

    for cls in (DummyClassifier, LogisticRegression, StandardScaler):
        monkeypatch.setattr(cls, "fit", forbidden)


class FakeModel:
    fits: list[int] = []

    def fit(self, x, y):
        FakeModel.fits.append(len(x))
        return self

    def predict_proba(self, x):
        p = 1 / (1 + np.exp(-np.asarray(x)[:, 0]))
        return np.column_stack([1 - p, p])


def fake_scorer(x_train, y_train, years_train, x_test, log_columns):
    score = 1 / (1 + np.exp(-x_test[:, 0]))
    return {"dummy": np.full(len(x_test), y_train.mean()), "logistic": score}, "fake"


def _v2_files(tmp_path):
    rng = np.random.default_rng(0)
    rows = []
    for year in range(2000, 2006):
        for i in range(60):
            # Issuers 0-7: one long fraud that reaches every test window.
            # Issuers 8-15: a separate one-year case each year.
            positive = i < 16
            long_case = i < 8
            start = "1998-01-01" if long_case else f"{year}-01-01"
            end = "2010-12-31" if long_case else f"{year}-12-31"
            row = {
                "cik": f"{i:010d}",
                "filing_date": f"15-03-{year}",
                "reporting_date": pd.Timestamp(f"{year - 1}-12-31"),
                "filing_type": "10-K",
                "fraudulent": int(positive),
                "filing_year": year,
                "matched_fraud_start": pd.Timestamp(start) if positive else pd.NaT,
                "matched_fraud_end": pd.Timestamp(end) if positive else pd.NaT,
            }
            for column in V2_FEATURE_COLUMNS:
                row[column] = float(rng.normal()) + (2.0 if positive else 0.0)
            rows.append(row)
    frame = pd.DataFrame(rows)
    features = tmp_path / "features.parquet"
    frame.to_parquet(features, index=False)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps({"output_sha256": sha256_file(features), "rows": len(frame)}),
        encoding="utf-8",
    )
    return features, manifest


def test_chronological_split_keeps_latest_years_for_calibration():
    years = np.array([2000] * 4 + [2001] * 4 + [2002] * 2)
    fit, cal = chronological_split(years, 0.2)
    assert set(years[fit]) == {2000, 2001}
    assert set(years[cal]) == {2002}


def test_the_calibrated_model_is_the_one_that_scores():
    FakeModel.fits = []
    x = np.arange(20, dtype=float).reshape(-1, 1) - 10
    y = np.array([0, 1] * 10)
    years = np.repeat([2000, 2001, 2002, 2003, 2004], 4)
    scores, status = fit_and_score(
        x, y, years, x[:3], [], model_factory=FakeModel, mapper_factory=FakeModel
    )
    assert status == "calibrated_scoring_model"
    assert FakeModel.fits == [16, 4]
    assert scores["dummy"].tolist() == [0.5, 0.5, 0.5]
    assert scores["logistic"].shape == (3,)


def test_preflight_counts_serial_exclusions_without_fitting(tmp_path):
    frame, info = load_v2(*_v2_files(tmp_path))
    schedule = preflight(frame)
    assert info["rows"] == 360 and info["positives"] == 96
    assert schedule["scheme"] == "2_year_windows"
    assert [f["test_years"] for f in schedule["folds"]] == [[2002, 2003], [2004, 2005]]
    assert [f["serial_excluded_n"] for f in schedule["folds"]] == [16, 32]
    assert [f["new_company_positive_n"] for f in schedule["folds"]] == [0, 0]


def test_load_rejects_a_table_that_does_not_match_its_manifest(tmp_path):
    features, manifest = _v2_files(tmp_path)
    manifest.write_text(json.dumps({"output_sha256": "0" * 64, "rows": 360}))
    with pytest.raises(ValueError, match="manifest"):
        load_v2(features, manifest)


def test_runs_write_outputs_once_and_compare_pairwise(tmp_path):
    features, manifest = _v2_files(tmp_path)
    results = tmp_path / "results"
    a = run_baseline("A", features, manifest, results, 10, scorer=fake_scorer)
    serial = run_baseline(
        "A_serial", features, manifest, results, 10, scorer=fake_scorer
    )
    folds_a = pd.read_csv(a / "folds.csv")
    folds_serial = pd.read_csv(serial / "folds.csv")
    assert folds_a["excluded_n"].tolist() == [16, 32]
    assert folds_serial["excluded_n"].tolist() == [0, 0]
    assert sorted(p.name for p in a.iterdir()) == sorted(
        [
            "complete.json",
            "folds.csv",
            "fold_metrics.csv",
            "predictions.parquet",
            "run.json",
            "summary.json",
        ]
    )
    with pytest.raises(FileExistsError):
        run_baseline("A", features, manifest, results, 10, scorer=fake_scorer)
    result = compare_runs(a, serial, replicates=10)
    assert result["difference"] == f"{serial.name} minus {a.name}"
    assert result["valid_replicates"] > 0
