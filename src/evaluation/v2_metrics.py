"""v2 queue metrics with seeded tie-breaking, lift over random review,
and paired issuer-cluster bootstrap. Pure functions on fixed scores."""

import math

import numpy as np
import pandas as pd
from src.evaluation.calibration import compute_ece

METRICS = (
    "recall_at_5_percent",
    "precision_at_5_percent",
    "recall_lift",
    "precision_lift",
    "new_company_recall",
    "roc_auc",
    "pr_auc",
    "pr_auc_lift",
    "brier_score",
    "brier_skill_score",
    "ece",
)
DIFFERENCES = ("recall_at_5_percent", "recall_lift", "pr_auc", "new_company_recall")


def queue(scores, fraction: float, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Rank by score; ties broken by a seeded uniform draw, not row order."""

    scores = np.asarray(scores, dtype=float)
    if scores.ndim != 1 or not len(scores) or not np.isfinite(scores).all():
        raise ValueError("scores must be a finite nonempty vector")
    if ((scores < 0) | (scores > 1)).any():
        raise ValueError("scores outside probability range")
    tie = np.random.default_rng(seed).random(len(scores))
    order = np.lexsort((tie, -scores))
    rank = np.empty(len(scores), dtype=int)
    rank[order] = np.arange(1, len(scores) + 1)
    return rank, rank <= max(1, math.ceil(fraction * len(scores)))


def score_metrics(
    y, scores, new_company, fraction: float, seed: int, probabilities=None
) -> dict:
    """Rank by scores; Brier and ECE use probabilities (default: scores)."""

    from sklearn.metrics import average_precision_score, roc_auc_score

    y = np.asarray(y, dtype=int)
    scores = np.asarray(scores, dtype=float)
    new_company = np.asarray(new_company, dtype=bool)
    probabilities = np.asarray(
        scores if probabilities is None else probabilities, dtype=float
    )
    if not (y.shape == scores.shape == new_company.shape == probabilities.shape):
        raise ValueError("mismatched metric inputs")
    _, selected = queue(scores, fraction, seed)
    n, positives, review_n = len(y), int(y.sum()), int(selected.sum())
    prevalence = positives / n
    hits = int(y[selected].sum())
    both = 0 < positives < n
    recall = hits / positives if positives else None
    precision = hits / review_n
    pr_auc = float(average_precision_score(y, scores)) if both else None
    brier = float(np.mean((probabilities - y) ** 2))
    naive = prevalence * (1 - prevalence)
    new_n = int(new_company.sum())
    return {
        "test_n": n,
        "positive_n": positives,
        "prevalence": prevalence,
        "review_n": review_n,
        "queue_true_positives": hits,
        "recall_at_5_percent": recall,
        "precision_at_5_percent": precision,
        "random_expected_recall": review_n / n,
        "recall_lift": recall - review_n / n if recall is not None else None,
        "precision_lift": precision / prevalence if prevalence else None,
        "new_company_positive_n": new_n,
        "new_company_recall": (
            int((new_company & selected).sum()) / new_n if new_n else None
        ),
        "roc_auc": float(roc_auc_score(y, scores)) if both else None,
        "pr_auc": pr_auc,
        "pr_auc_lift": pr_auc / prevalence if pr_auc is not None else None,
        "brier_score": brier,
        "brier_skill_score": 1 - brier / naive if naive else None,
        "ece": compute_ece(y, probabilities, n_bins=10)["ece"],
    }


def fold_metrics(
    predictions: pd.DataFrame,
    score_columns: dict[str, str],
    fraction: float,
    seed: int,
) -> list[dict]:
    """One row per (fold, model). score_columns maps model name -> column."""

    rows = []
    for fold, part in predictions.groupby("fold", sort=True):
        part = part.sort_values("target_row", kind="stable")
        for model, column in score_columns.items():
            calibrated = column.replace("_score", "_probability")
            rows.append(
                {
                    "fold": int(fold),
                    "model": model,
                    **score_metrics(
                        part["label"],
                        part[column],
                        part["new_company"],
                        fraction,
                        seed + int(fold),
                        part[calibrated] if calibrated in part else None,
                    ),
                }
            )
    return rows


def macro(rows: list[dict], models) -> dict:
    result = {}
    for model in models:
        entries = [r for r in rows if r["model"] == model]
        result[model] = {}
        for metric in METRICS:
            values = [r[metric] for r in entries if r[metric] is not None]
            result[model][metric] = float(np.mean(values)) if values else None
    return result


def _difference(means: dict, left: str, right: str) -> dict:
    return {
        m: (
            means[right][m] - means[left][m]
            if means[left][m] is not None and means[right][m] is not None
            else None
        )
        for m in DIFFERENCES
    }


def paired_bootstrap(
    predictions: pd.DataFrame,
    score_columns: dict[str, str],
    fraction: float,
    seed: int,
    replicates: int,
) -> dict:
    """
    Paired issuer-cluster bootstrap of macro differences, second model
    minus first model in score_columns order. Issuers are drawn once
    per replicate across all folds; draws leaving any fold single-class
    are discarded and counted.
    """

    if len(score_columns) != 2 or not 1 <= replicates <= 1000:
        raise ValueError("need two models and 1-1000 replicates")
    left, right = list(score_columns)
    rows = fold_metrics(predictions, score_columns, fraction, seed)
    point = _difference(macro(rows, score_columns), left, right)
    groups = list(predictions.groupby("cik", sort=True).indices.values())
    folds = sorted(predictions["fold"].unique())
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(replicates):
        drawn = rng.integers(0, len(groups), size=len(groups))
        sample = (
            predictions.iloc[np.concatenate([groups[i] for i in drawn])]
            .sort_values("target_row", kind="stable")
            .reset_index(drop=True)
        )
        if any(
            sample.loc[sample["fold"] == fold, "label"].nunique() != 2 for fold in folds
        ):
            continue
        sample_rows = fold_metrics(sample, score_columns, fraction, seed)
        draws.append(_difference(macro(sample_rows, score_columns), left, right))
    intervals = {}
    for metric in DIFFERENCES:
        values = [d[metric] for d in draws if d[metric] is not None]
        intervals[metric] = (
            [float(np.quantile(values, 0.025)), float(np.quantile(values, 0.975))]
            if values
            else None
        )
    return {
        "difference": f"{right} minus {left}",
        "point": point,
        "intervals_95": intervals,
        "requested_replicates": replicates,
        "valid_replicates": len(draws),
        "method": "paired_issuer_cluster_percentile",
    }


def summarize(predictions: pd.DataFrame, fraction: float, seed: int, replicates: int):
    columns = {"dummy": "dummy_score", "logistic": "logistic_score"}
    rows = fold_metrics(predictions, columns, fraction, seed)
    return {
        "macro": macro(rows, columns),
        "logistic_vs_dummy": paired_bootstrap(
            predictions, columns, fraction, seed, replicates
        ),
        "folds": sorted(int(f) for f in predictions["fold"].unique()),
        "interpretation": "Exploratory retrospective evidence; no future confirmation.",
    }
