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
from src.evaluation.v2_metrics import (
    fold_metrics,
    paired_bootstrap,
    queue,
    summarize,
)
from src.evaluation.v2_preprocess import FoldPreprocessor
from src.evaluation.v2_protocol import (
    COUNT_FEATURES,
    DELAY_ONLY_MARGIN,
    ERAS,
    POLICY,
    RUNS,
)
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
    Rankings use the model's own probability: the map's slope can be
    negative, which would reverse them (D-016).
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
            logistic = model.predict_proba(x_out)[:, 1]
            probability = mapper.predict_proba(logistic.reshape(-1, 1))[:, 1]
            status = "calibrated_scoring_model"
        else:
            model = model_factory().fit(x_fit, y_train)
            logistic = probability = model.predict_proba(x_out)[:, 1]
            status = "uncalibrated_single_class_partition"
    return {
        "dummy": dummy,
        "logistic": logistic,
        "logistic_probability": probability,
    }, status


def run_manifest(
    run_name: str, info: dict, schedule: dict, replicates: int, attempt: int
) -> dict:
    """Run identity. Keys are added only for runs that use them, so the
    digests of runs A, A_serial and B stay as recorded."""

    spec = RUNS[run_name]
    manifest = {
        "policy": POLICY,
        "run": run_name,
        "features": list(spec["features"]),
        "exclude_serial": spec["exclude_serial"],
        "input": info,
        "schedule": schedule,
        "replicates": replicates,
        "attempt": attempt,
    }
    if "max_filing_delay_days" in spec:
        manifest["max_filing_delay_days"] = spec["max_filing_delay_days"]
    return manifest


def filing_delay_mask(frame: pd.DataFrame, max_days: int | None) -> np.ndarray:
    """Rows kept by the late-filer rule; every row when max_days is None."""

    if max_days is None:
        return np.ones(len(frame), dtype=bool)
    filed = parse_filing_dates(frame["filing_date"]).to_numpy()
    reported = pd.to_datetime(frame["reporting_date"]).to_numpy()
    delay = (filed - reported) / np.timedelta64(1, "D")
    return ~(delay > max_days)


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
    manifest = run_manifest(run_name, info, schedule, replicates, attempt)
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
    on_time = filing_delay_mask(frame, spec.get("max_filing_delay_days"))
    predictions, fold_rows = [], []
    for fold in schedule["folds"]:
        in_train = years < fold["fold"]
        in_test = np.isin(years, fold["test_years"])
        late_n = int(((in_train | in_test) & ~on_time).sum())
        train = np.flatnonzero(in_train & on_time)
        test = np.flatnonzero(in_test & on_time)
        keep = (
            serial_keep_mask(keys, train, test)
            if spec["exclude_serial"]
            else np.ones(len(train), dtype=bool)
        )
        kept = train[keep]
        row = {
            **fold,
            "test_n": len(test),
            "positive_n": int(y[test].sum()),
            "train_kept_n": len(kept),
            "excluded_n": int((~keep).sum()),
            "late_excluded_n": late_n,
        }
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
        part["logistic_probability"] = scores.get(
            "logistic_probability", scores["logistic"]
        )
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


def delay_only_verdict(interval: list[float]) -> str:
    """D-015 check 1 rule on the B minus B_delay_only recall interval."""

    low, high = interval
    if high < DELAY_ONLY_MARGIN:
        return "delay_is_enough"
    if low > 0:
        return "other_features_add_value"
    return "inconclusive"


def delay_ranking_diagnostics(predictions: pd.DataFrame) -> list[dict]:
    """Per fold: do later filings score higher, and how many tie at the cutoff?"""

    filed = parse_filing_dates(predictions["filing_date"])
    delay = (filed - pd.to_datetime(predictions["reporting_date"])).dt.days
    rows = []
    for fold, part in predictions.assign(delay=delay).groupby("fold", sort=True):
        part = part.sort_values("target_row", kind="stable")
        scores = part["logistic_score"].to_numpy()
        _, selected = queue(
            scores, POLICY["queue_fraction"], POLICY["seed"] + int(fold)
        )
        tied = scores == scores[selected].min()
        correlation = part["delay"].corr(part["logistic_score"], method="spearman")
        rows.append(
            {
                "fold": int(fold),
                "later_ranks_riskier": bool(correlation > 0),
                "tied_at_cutoff_n": int(tied.sum()),
                "tied_at_cutoff_reviewed_n": int((tied & selected).sum()),
            }
        )
    return rows


def compare_runs(
    left: Path, right: Path, replicates: int = 200, shared_rows_only: bool = False
) -> dict:
    """
    Paired issuer bootstrap of right-run logistic minus left-run logistic,
    overall and for each era in ERAS. Runs must score the same test rows
    unless shared_rows_only, which restricts both to the rows they share.
    """

    for run_dir in (left, right):
        verify_complete(run_dir)
    manifests = [
        json.loads((d / "run.json").read_text(encoding="utf-8")) for d in (left, right)
    ]
    if manifests[0]["policy"] != manifests[1]["policy"]:
        raise ValueError("runs were made under different contracts")
    a = pd.read_parquet(left / "predictions.parquet")
    b = pd.read_parquet(right / "predictions.parquet")
    key = ["target_row", "fold"]
    a_keys = set(map(tuple, a[key].to_numpy()))
    b_keys = set(map(tuple, b[key].to_numpy()))
    rows = {
        "shared": len(a_keys & b_keys),
        "left_only": len(a_keys - b_keys),
        "right_only": len(b_keys - a_keys),
    }
    if (rows["left_only"] or rows["right_only"]) and not shared_rows_only:
        raise ValueError("runs do not share the same test rows and folds")
    joined = (
        a[["target_row", "fold", "cik", "label", "new_company", "logistic_score"]]
        .rename(columns={"logistic_score": "left_score"})
        .merge(
            b[key + ["logistic_score"]].rename(
                columns={"logistic_score": "right_score"}
            ),
            on=key,
            how="inner",
            validate="one_to_one",
        )
        .sort_values("target_row", kind="stable")
        .reset_index(drop=True)
    )
    columns = {left.name: "left_score", right.name: "right_score"}
    fraction, seed = POLICY["queue_fraction"], POLICY["seed"]
    result = paired_bootstrap(joined, columns, fraction, seed, replicates)
    eras = {}
    for era, (first, last) in ERAS.items():
        part = joined[joined["fold"].between(first, last)].reset_index(drop=True)
        if part.empty:
            eras[era] = None
            continue
        era_result = paired_bootstrap(part, columns, fraction, seed, replicates)
        era_result["folds"] = sorted(int(f) for f in part["fold"].unique())
        eras[era] = era_result
    result.update(left=left.name, right=right.name, rows=rows, eras=eras)
    if [m["run"] for m in manifests] == ["B_delay_only", "B"]:
        result["d015_check_1"] = {
            "margin": DELAY_ONLY_MARGIN,
            "verdict": delay_only_verdict(
                result["intervals_95"]["recall_at_5_percent"]
            ),
            "delay_only_folds": delay_ranking_diagnostics(a),
        }
    return result
