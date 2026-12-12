import numpy as np
import pandas as pd
import pytest
from src.evaluation.v2_metrics import (
    fold_metrics,
    paired_bootstrap,
    queue,
    score_metrics,
)


def test_ties_are_broken_by_seed_not_row_order():
    scores = np.full(100, 0.3)
    rank_a, selected_a = queue(scores, 0.05, seed=1)
    rank_b, _ = queue(scores, 0.05, seed=1)
    _, selected_c = queue(scores, 0.05, seed=2)
    assert selected_a.sum() == 5
    assert np.array_equal(rank_a, rank_b)
    assert not np.array_equal(selected_a, selected_c)
    assert not selected_a[:5].all()


def test_constant_scores_recover_random_review_on_average():
    y = np.zeros(1000, dtype=int)
    y[::20] = 1
    recalls = [
        score_metrics(y, np.full(1000, 0.05), np.zeros(1000, bool), 0.05, s)[
            "recall_at_5_percent"
        ]
        for s in range(200)
    ]
    assert np.mean(recalls) == pytest.approx(0.05, abs=0.01)


def test_lift_and_new_company_recall():
    y = np.array([1, 1, 0, 0] + [0] * 36)
    scores = np.array([0.9, 0.1, 0.8] + [0.2] * 37)
    new = np.array([False, True] + [False] * 38)
    m = score_metrics(y, scores, new, 0.05, seed=0)
    assert m["review_n"] == 2
    assert m["recall_at_5_percent"] == 0.5
    assert m["random_expected_recall"] == 0.05
    assert m["recall_lift"] == pytest.approx(0.45)
    assert m["precision_lift"] == pytest.approx(0.5 / 0.05)
    assert m["new_company_recall"] == 0.0
    assert m["pr_auc_lift"] == pytest.approx(m["pr_auc"] / 0.05)


def _predictions():
    rows = []
    for fold in (2015, 2016):
        for i in range(40):
            rows.append(
                dict(
                    fold=fold,
                    cik=str(i),
                    target_row=len(rows),
                    label=int(i < 8),
                    new_company=i < 4,
                    dummy_score=0.2,
                    logistic_score=0.9 if i < 8 else 0.1,
                )
            )
    return pd.DataFrame(rows)


def test_fold_metrics_cover_every_fold_and_model():
    rows = fold_metrics(
        _predictions(), {"dummy": "dummy_score", "logistic": "logistic_score"}, 0.05, 52
    )
    assert [(r["fold"], r["model"]) for r in rows] == [
        (2015, "dummy"),
        (2015, "logistic"),
        (2016, "dummy"),
        (2016, "logistic"),
    ]
    assert rows[1]["recall_at_5_percent"] == 0.25


def test_paired_bootstrap_is_reproducible_and_counts_discards():
    columns = {"dummy": "dummy_score", "logistic": "logistic_score"}
    first = paired_bootstrap(_predictions(), columns, 0.05, 52, 20)
    assert first == paired_bootstrap(_predictions(), columns, 0.05, 52, 20)
    assert first["difference"] == "logistic minus dummy"
    assert first["point"]["recall_at_5_percent"] > 0
    assert 0 < first["valid_replicates"] <= 20
