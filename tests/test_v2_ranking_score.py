"""D-016: calibration must never change who is reviewed."""

import json

import numpy as np
import pandas as pd
import pytest
from src.evaluation.v2_baselines import compare_runs, fit_and_score, run_baseline
from src.evaluation.v2_metrics import fold_metrics
from src.utils.fingerprints import sha256_file
from tests.test_v2_baselines import (
    FakeModel,
    _v2_files,
    fake_scorer,
    prohibit_fitting,  # noqa: F401
)


class ReversingMapper(FakeModel):
    def predict_proba(self, x):
        return super().predict_proba(x)[:, ::-1]


def test_a_negative_calibration_slope_does_not_reverse_the_ranking():
    x = np.arange(20, dtype=float).reshape(-1, 1) - 10
    y = np.array([0, 1] * 10)
    years = np.repeat([2000, 2001, 2002, 2003, 2004], 4)
    scores, _ = fit_and_score(
        x, y, years, x[5:9], [], model_factory=FakeModel, mapper_factory=ReversingMapper
    )
    assert (np.diff(scores["logistic"]) > 0).all()
    assert (np.diff(scores["logistic_probability"]) < 0).all()


def test_ranking_uses_scores_and_brier_uses_probabilities():
    label = np.array([1] * 2 + [0] * 38)
    table = pd.DataFrame(
        {
            "fold": 2015,
            "target_row": range(40),
            "label": label,
            "new_company": False,
            "logistic_score": np.where(label, 0.9, 0.1),
            "logistic_probability": np.where(label, 0.0, 1.0),
        }
    )
    (row,) = fold_metrics(table, {"logistic": "logistic_score"}, 0.05, 52)
    assert row["recall_at_5_percent"] == row["roc_auc"] == 1.0
    assert row["brier_score"] == 1.0


def test_runs_from_different_contracts_cannot_be_compared(tmp_path):
    features, manifest = _v2_files(tmp_path)
    a, b = (
        run_baseline(n, features, manifest, tmp_path / "r", 2, scorer=fake_scorer)
        for n in ("A", "B")
    )
    payload = json.loads((a / "run.json").read_text(encoding="utf-8"))
    payload["policy"]["contract"] = "v2-baselines-v1"
    (a / "run.json").write_text(json.dumps(payload), encoding="utf-8")
    complete = json.loads((a / "complete.json").read_text(encoding="utf-8"))
    complete["hashes"]["run.json"] = sha256_file(a / "run.json")
    (a / "complete.json").write_text(json.dumps(complete), encoding="utf-8")
    with pytest.raises(ValueError, match="different contracts"):
        compare_runs(a, b, replicates=2)
