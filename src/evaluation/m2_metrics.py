"""Pure fixed-score M2 metrics and conditional issuer-cluster uncertainty."""

import math

import numpy as np
import pandas as pd
from src.evaluation.calibration import compute_ece
from src.evaluation.cross_validation import METRIC_NAMES, WalkForwardCV

MODELS = ("dummy", "logistic")
DIFFERENCES = ("recall_at_5_percent", "pr_auc", "brier_skill_score", "ece")
METRICS = tuple(n for n in METRIC_NAMES if n != "naive_brier_score") + ("ece", "mce")


def queue(scores):
    scores = np.asarray(scores, dtype=float)
    if scores.ndim != 1 or not len(scores) or not np.isfinite(scores).all():
        raise ValueError("scores must be a finite nonempty vector")
    if ((scores < 0) | (scores > 1)).any():
        raise ValueError("scores outside probability range")
    order = np.argsort(-scores, kind="stable")
    count = max(1, math.ceil(0.05 * len(scores)))
    rank = np.empty(len(scores), dtype=int)
    rank[order] = np.arange(1, len(scores) + 1)
    return rank, rank <= count


def score_metrics(y, scores) -> dict:
    y, scores = np.asarray(y), np.asarray(scores, dtype=float)
    if y.shape != scores.shape or not np.isin(y, [0, 1]).all():
        raise ValueError("invalid or mismatched labels")
    rank, selected = queue(scores)
    result = WalkForwardCV()._calculate_fold_metrics(
        y, scores, (scores >= 0.5).astype(int), 0, 0, 0.5, False, None
    )
    for name in ["test_year", "train_n", "calibrated", "raw_brier_score"]:
        result.pop(name)
    result.update(compute_ece(y, scores, n_bins=10))
    cutoff = float(scores[rank == selected.sum()][0])
    result.update(
        prevalence=float(y.mean()),
        queue_true_positives=int(y[selected].sum()),
        cutoff_score=cutoff,
        cutoff_tied_rows=int((scores == cutoff).sum()),
        cutoff_ties_selected=int(((scores == cutoff) & selected).sum()),
        random_expected_recall=float(selected.mean()),
        random_expected_precision=float(y.mean()),
    )
    return {
        k: (
            None
            if isinstance(v, (float, np.floating)) and not np.isfinite(v)
            else v.item()
            if isinstance(v, np.generic)
            else v
        )
        for k, v in result.items()
    }


def fold_metrics(predictions: pd.DataFrame) -> list[dict]:
    rows = []
    for year, part in predictions.groupby("year", sort=True):
        part = part.sort_values("target_row", kind="stable")
        for model in MODELS:
            rows.append(
                {
                    "year": int(year),
                    "model": model,
                    **score_metrics(part["label"], part[f"{model}_score"]),
                }
            )
    return rows


def macro(rows) -> dict:
    result = {}
    for model in MODELS:
        entries = [r for r in rows if r["model"] == model]
        result[model] = {}
        for metric in METRICS:
            values = [r[metric] for r in entries if r[metric] is not None]
            result[model][metric] = float(np.mean(values)) if values else None
    return result


def differences(means):
    return {
        name: (
            means["logistic"][name] - means["dummy"][name]
            if means["logistic"][name] is not None and means["dummy"][name] is not None
            else None
        )
        for name in DIFFERENCES
    }


def cluster_sample(frame, rng):
    """One shared draw of issuers preserves their histories across all years."""
    groups = list(frame.groupby("cik", sort=True).indices.values())
    drawn = rng.integers(0, len(groups), size=len(groups))
    indexes = np.concatenate([groups[i] for i in drawn])
    return (
        frame.iloc[indexes]
        .sort_values("target_row", kind="stable")
        .reset_index(drop=True)
    )


def summarize_predictions(predictions, replicates=200, seed=52) -> dict:
    if not 1 <= replicates <= 1000:
        raise ValueError("bootstrap replicates must be between 1 and 1000")
    rows = fold_metrics(predictions)
    means = macro(rows)
    years = sorted(predictions["year"].unique())
    pooled = {}
    for model in MODELS:
        scores = score_metrics(predictions["label"], predictions[f"{model}_score"])
        selected = [r for r in rows if r["model"] == model]
        queue_n = sum(r["review_n_at_5_percent"] for r in selected)
        positives = sum(r["test_fraud_n"] for r in selected)
        hits = sum(r["queue_true_positives"] for r in selected)
        pooled[model] = {
            "score_metrics": {
                m: scores[m]
                for m in METRICS
                if m not in ["recall_at_5_percent", "precision_at_5_percent"]
            },
            "per_fold_queue_totals": {
                "review_n": queue_n,
                "positives": positives,
                "true_positives": hits,
                "recall": hits / positives if positives else None,
                "precision": hits / queue_n,
            },
        }
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(replicates):
        sample = cluster_sample(predictions, rng)
        if any(
            sample.loc[sample.year == year, "label"].nunique() != 2 for year in years
        ):
            continue
        draws.append(differences(macro(fold_metrics(sample))))
    intervals = {}
    for metric in DIFFERENCES:
        values = [d[metric] for d in draws if d[metric] is not None]
        intervals[metric] = {
            "lower": float(np.quantile(values, 0.025)) if values else None,
            "upper": float(np.quantile(values, 0.975)) if values else None,
        }
    sensitivity = []
    if len(years) > 1:
        for year in years:
            sensitivity.append(
                {
                    "omitted_year": int(year),
                    "macro_difference": differences(
                        macro([r for r in rows if r["year"] != year])
                    ),
                }
            )
    return {
        "macro": means,
        "macro_defined_fold_counts": {
            model: {
                m: sum(r["model"] == model and r[m] is not None for r in rows)
                for m in METRICS
            }
            for model in MODELS
        },
        "logistic_minus_dummy": differences(means),
        "pooled": pooled,
        "uncertainty": {
            "method": "paired_issuer_cluster_percentile",
            "requested_replicates": replicates,
            "valid_replicates": len(draws),
            "discarded_replicates": replicates - len(draws),
            "seed": seed,
            "intervals": intervals,
            "scope": "Conditional on observed years and fixed predictions.",
            "discard_rule": "Any fixed year empty or single-class after resampling.",
        },
        "leave_one_year_out": sensitivity,
        "interpretation": "Exploratory retrospective evidence; no future confirmation.",
    }
