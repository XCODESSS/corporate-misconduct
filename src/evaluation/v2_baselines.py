"""v2 baseline runs. Preflight is pure; fitting happens only when the user
calls run_baseline through scripts/run_v2_baselines.py --execute."""

import json
import math
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from configs.dataset_v2 import V2_FEATURE_COLUMNS
from src.evaluation.v2_folds import (
    build_folds,
    case_keys,
    new_company_positives,
    parse_filing_dates,
    serial_keep_mask,
)
from src.evaluation.v2_metrics import fold_metrics, paired_bootstrap, summarize
from src.evaluation.v2_preprocess import FoldPreprocessor
from src.evaluation.v2_protocol import COUNT_FEATURES, POLICY, RUNS
from src.utils.fingerprints import sha256_file, sha256_json

OUTPUTS = (
    "run.json",
    "folds.csv",
    "fold_metrics.csv",
    "predictions.parquet",
    "summary.json",
)
IDENTITY = ["cik", "filing_date", "reporting_date", "filing_type"]
LABEL_COLUMNS = [
    "fraudulent",
    "filing_year",
    "matched_fraud_start",
    "matched_fraud_end",
]
SCORE_COLUMNS = {"dummy": "dummy_score", "logistic": "logistic_score"}


def _write_json(path: Path, payload: dict) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2, sort_keys=True)


def load_v2(features_file: Path, manifest_file: Path) -> tuple[pd.DataFrame, dict]:
    """Load the v2 table after checking it against its manifest."""

    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    digest = sha256_file(features_file)
    if digest != manifest["output_sha256"]:
        raise ValueError("v2 features do not match their manifest")
    columns = list(dict.fromkeys(IDENTITY + LABEL_COLUMNS + list(V2_FEATURE_COLUMNS)))
    frame = pd.read_parquet(features_file, columns=columns)
    if len(frame) != manifest["rows"]:
        raise ValueError("v2 row count does not match the manifest")
    if not frame["fraudulent"].isin([0, 1]).all():
        raise ValueError("labels must be binary")
    years = parse_filing_dates(frame["filing_date"]).dt.year.to_numpy()
    if not np.array_equal(years, frame["filing_year"].to_numpy()):
        raise ValueError("filing_year disagrees with filing_date")
    if (years >= 2019).any():
        raise ValueError("v2 baselines reject filings from 2019 onward")
    info = {
        "features_sha256": digest,
        "manifest_sha256": sha256_file(manifest_file),
        "rows": len(frame),
        "positives": int(frame["fraudulent"].sum()),
    }
    return frame, info


def preflight(frame: pd.DataFrame) -> dict:
    """Fold schedule and per-run exclusion counts. No fitting."""

    years = frame["filing_year"].to_numpy(dtype=int)
    labels = frame["fraudulent"].to_numpy(dtype=int)
    schedule = build_folds(
        years,
        labels,
        POLICY["min_test_positives"],
        POLICY["min_single_year_folds"],
        POLICY["fallback_window_years"],
    )
    if not schedule["folds"]:
        raise ValueError("no eligible folds")
    keys = case_keys(frame)
    cik = frame["cik"].astype(str)
    for fold in schedule["folds"]:
        train = np.flatnonzero(years < fold["fold"])
        test = np.flatnonzero(np.isin(years, fold["test_years"]))
        keep = serial_keep_mask(keys, train, test)
        fold["serial_excluded_n"] = int((~keep).sum())
        fold["new_company_positive_n"] = int(
            new_company_positives(cik, labels, train, test).sum()
        )
    for name, spec in RUNS.items():
        missing = [c for c in spec["features"] if c not in frame.columns]
        if missing:
            raise ValueError(f"run {name} is missing features: {missing}")
    return schedule


def chronological_split(years: np.ndarray, holdout_fraction: float):
    """Earlier years fit the model; the latest ~holdout_fraction calibrate it."""

    years = np.asarray(years)
    ordered = np.sort(years, kind="stable")
    position = min(
        max(1, math.ceil(len(years) * (1 - holdout_fraction))), len(years) - 1
    )
    boundary = ordered[position]
    return np.flatnonzero(years < boundary), np.flatnonzero(years >= boundary)


def default_model():
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    return Pipeline(
        [
            ("scaler", StandardScaler()),
            ("model", LogisticRegression(**POLICY["logistic"])),
        ]
    )


def default_mapper():
    from sklearn.linear_model import LogisticRegression

    return LogisticRegression(C=1e6, solver="lbfgs")


def fit_and_score(
    x_train: np.ndarray,
    y_train: np.ndarray,
    years_train: np.ndarray,
    x_test: np.ndarray,
    log_columns: list[int],
    model_factory=default_model,
    mapper_factory=default_mapper,
) -> tuple[dict, str]:
    """
    Dummy = training prevalence. Logistic is fitted on the earlier
    training years, a sigmoid map is fitted on its scores for the
    later training years, and that same model scores the test fold.
    """

    from sklearn.exceptions import ConvergenceWarning
    from threadpoolctl import threadpool_limits

    preprocessor = FoldPreprocessor(log_columns, tuple(POLICY["clip_quantiles"]))
    x_fit = preprocessor.fit(x_train).transform(x_train)
    x_out = preprocessor.transform(x_test)
    dummy = np.full(len(x_test), float(np.mean(y_train)))
    fit_idx, cal_idx = chronological_split(
        years_train, POLICY["calibration"]["holdout_fraction"]
    )
    with warnings.catch_warnings(), threadpool_limits(limits=1):
        warnings.simplefilter("error", ConvergenceWarning)
        if (
            len(fit_idx)
            and len(cal_idx)
            and len(np.unique(y_train[fit_idx])) == 2
            and len(np.unique(y_train[cal_idx])) == 2
        ):
            model = model_factory().fit(x_fit[fit_idx], y_train[fit_idx])
            calibration_scores = model.predict_proba(x_fit[cal_idx])[:, 1]
            mapper = mapper_factory().fit(
                calibration_scores.reshape(-1, 1), y_train[cal_idx]
            )
            raw = model.predict_proba(x_out)[:, 1]
            logistic = mapper.predict_proba(raw.reshape(-1, 1))[:, 1]
            status = "calibrated_scoring_model"
        else:
            model = model_factory().fit(x_fit, y_train)
            logistic = model.predict_proba(x_out)[:, 1]
            status = "uncalibrated_single_class_partition"
    return {"dummy": dummy, "logistic": logistic}, status


def run_baseline(
    run_name: str,
    features_file: Path,
    manifest_file: Path,
    results_dir: Path,
    replicates: int = 200,
    attempt: int = 1,
    scorer=fit_and_score,
) -> Path:
    """Fit and score one pre-registered run. User-executed only."""

    spec = RUNS[run_name]
    frame, info = load_v2(features_file, manifest_file)
    schedule = preflight(frame)
    features = list(spec["features"])
    manifest = {
        "policy": POLICY,
        "run": run_name,
        "features": features,
        "exclude_serial": spec["exclude_serial"],
        "input": info,
        "schedule": schedule,
        "replicates": replicates,
        "attempt": attempt,
    }
    digest = sha256_json(manifest)
    out = results_dir / f"{run_name}-{digest[:12]}"
    out.mkdir(parents=True, exist_ok=False)
    _write_json(out / "run.json", manifest)

    x = frame[features].to_numpy(dtype=float)
    y = frame["fraudulent"].to_numpy(dtype=int)
    years = frame["filing_year"].to_numpy(dtype=int)
    keys = case_keys(frame)
    cik = frame["cik"].astype(str)
    log_columns = [i for i, c in enumerate(features) if c in COUNT_FEATURES]
    predictions, fold_rows = [], []
    for fold in schedule["folds"]:
        train = np.flatnonzero(years < fold["fold"])
        test = np.flatnonzero(np.isin(years, fold["test_years"]))
        keep = (
            serial_keep_mask(keys, train, test)
            if spec["exclude_serial"]
            else np.ones(len(train), dtype=bool)
        )
        kept = train[keep]
        row = {**fold, "train_kept_n": len(kept), "excluded_n": int((~keep).sum())}
        if len(np.unique(y[kept])) < 2:
            fold_rows.append({**row, "status": "skipped_training_single_class"})
            continue
        scores, status = scorer(x[kept], y[kept], years[kept], x[test], log_columns)
        fold_rows.append({**row, "status": status})
        part = frame.iloc[test][IDENTITY].copy()
        part["target_row"] = test
        part["fold"] = fold["fold"]
        part["label"] = y[test]
        part["new_company"] = new_company_positives(cik, y, train, test)
        part["cik"] = cik.iloc[test].to_numpy()
        for model, column in SCORE_COLUMNS.items():
            value = np.asarray(scores[model], dtype=float)
            if value.shape != (len(test),):
                raise ValueError("score length mismatch")
            part[column] = value
        predictions.append(part)

    table = pd.concat(predictions, ignore_index=True)
    fraction, seed = POLICY["queue_fraction"], POLICY["seed"]
    metrics = fold_metrics(table, SCORE_COLUMNS, fraction, seed)
    summary = summarize(table, fraction, seed, replicates)
    summary.update(run=run_name, input=info)
    if sha256_file(features_file) != info["features_sha256"]:
        raise RuntimeError("v2 features changed during the run")
    with (out / "folds.csv").open("x", encoding="utf-8", newline="") as stream:
        pd.DataFrame(fold_rows).to_csv(stream, index=False)
    with (out / "fold_metrics.csv").open("x", encoding="utf-8", newline="") as stream:
        pd.DataFrame(metrics).to_csv(stream, index=False)
    with (out / "predictions.parquet").open("xb") as stream:
        table.to_parquet(stream, index=False)
    _write_json(out / "summary.json", summary)
    _write_json(
        out / "complete.json",
        {"status": "complete", "hashes": {n: sha256_file(out / n) for n in OUTPUTS}},
    )
    return out


def verify_complete(run_dir: Path) -> None:
    complete = json.loads((run_dir / "complete.json").read_text(encoding="utf-8"))
    if complete.get("status") != "complete":
        raise ValueError(f"{run_dir.name} is not complete")
    for name in OUTPUTS:
        if sha256_file(run_dir / name) != complete["hashes"][name]:
            raise ValueError(f"{run_dir.name}: hash mismatch for {name}")


def compare_runs(left: Path, right: Path, replicates: int = 200) -> dict:
    """Paired issuer bootstrap of right-run logistic minus left-run logistic."""

    for run_dir in (left, right):
        verify_complete(run_dir)
    a = pd.read_parquet(left / "predictions.parquet")
    b = pd.read_parquet(right / "predictions.parquet")
    if not a["target_row"].equals(b["target_row"]) or not a["fold"].equals(b["fold"]):
        raise ValueError("runs do not share the same test rows and folds")
    joined = a[["target_row", "fold", "cik", "label", "new_company"]].copy()
    joined["left_score"] = a["logistic_score"].to_numpy()
    joined["right_score"] = b["logistic_score"].to_numpy()
    result = paired_bootstrap(
        joined,
        {left.name: "left_score", right.name: "right_score"},
        POLICY["queue_fraction"],
        POLICY["seed"],
        replicates,
    )
    result.update(left=left.name, right=right.name)
    return result
