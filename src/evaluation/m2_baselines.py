"""User-executed CPU baselines and immutable M2 result artifacts."""

import re
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from src.evaluation.m2_metrics import MODELS, fold_metrics, queue, summarize_predictions
from src.evaluation.m2_protocol import POLICY, preflight
from src.features.lm_repair import read_json, write_json
from src.utils.fingerprints import sha256_file, sha256_json

OUTPUTS = (
    "run.json",
    "folds.csv",
    "fold_metrics.csv",
    "predictions.parquet",
    "summary.json",
)


def result_path(root, run_id):
    if not re.fullmatch(r"[0-9a-f]{64}", run_id):
        raise ValueError("invalid M2 run ID")
    base = (root / "reports/m2_baselines").resolve()
    path = base / run_id
    if path.resolve().parent != base:
        raise ValueError("M2 run path escapes output directory")
    return path


def verify_complete(root, run_id):
    path = result_path(root, run_id)
    complete = read_json(path / "complete.json")
    if (
        complete.get("status") != "complete"
        or complete.get("run_id") != run_id
        or set(complete["hashes"]) != set(OUTPUTS)
    ):
        raise ValueError("M2 completion manifest invalid")
    for name in OUTPUTS:
        artifact = path / name
        if artifact.resolve().parent != path.resolve():
            raise ValueError("M2 artifact path escapes output directory")
        if sha256_file(artifact) != complete["hashes"][name]:
            raise ValueError(f"M2 artifact hash mismatch: {name}")
    manifest = read_json(path / "run.json")
    if sha256_json(manifest) != run_id:
        raise ValueError("M2 run digest mismatch")
    return manifest


def prepare_run(
    root: Path,
    stage: str,
    max_minutes: float,
    replicates: int = 200,
    attempt: int = 1,
    skeleton_run: str | None = None,
) -> Path:
    if stage not in {"skeleton", "full"}:
        raise ValueError("execution stage must be skeleton or full")
    if not np.isfinite(max_minutes) or not 0 < max_minutes <= 1440:
        raise ValueError("max_minutes must be finite, positive and at most 1440")
    if not 1 <= replicates <= 1000 or attempt < 1:
        raise ValueError("invalid bootstrap count or attempt")
    if (stage == "full") != bool(skeleton_run):
        raise ValueError("full requires a completed skeleton; skeleton takes none")
    _, scope = preflight(root)
    skeleton_digest = None
    if skeleton_run:
        previous = verify_complete(root, skeleton_run)
        if previous["stage"] != "skeleton" or previous["scope"] != scope:
            raise ValueError("skeleton is not compatible with the current M2 scope")
        skeleton_digest = sha256_file(result_path(root, skeleton_run) / "complete.json")
    manifest = {
        "scope": scope,
        "stage": stage,
        "max_minutes": max_minutes,
        "bootstrap_replicates": replicates,
        "attempt": attempt,
        "skeleton_run": skeleton_run,
        "skeleton_complete_sha256": skeleton_digest,
        "selected_years": (
            [scope["skeleton_year"]] if stage == "skeleton" else scope["eligible_years"]
        ),
        "execution_owner": "user",
    }
    path = result_path(root, sha256_json(manifest))
    path.mkdir(parents=True, exist_ok=False)
    write_json(path / "run.json", manifest)
    return path


def make_estimators():
    """Construct estimators only; fitting is owned by the explicit execution path."""
    from sklearn.dummy import DummyClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    return (
        DummyClassifier(**POLICY["dummy"]),
        Pipeline(
            [
                ("scaler", StandardScaler()),
                ("model", LogisticRegression(**POLICY["logistic"])),
            ]
        ),
    )


def fit_scores(x_train, y_train, years_train, x_test, calibration_status):
    from sklearn.exceptions import ConvergenceWarning
    from src.evaluation.calibration import ProbabilityCalibrator
    from threadpoolctl import threadpool_limits

    if calibration_status not in {"ready", "single_class_partition"}:
        raise ValueError("unsupported calibration partition")
    dummy, logistic = make_estimators()
    with warnings.catch_warnings(), threadpool_limits(limits=1):
        warnings.simplefilter("error", ConvergenceWarning)
        dummy.fit(x_train, y_train)
        calibrator = ProbabilityCalibrator(**POLICY["calibration"])
        calibrator.fit(logistic, x_train, y_train, years=years_train)
        return {
            "dummy": dummy.predict_proba(x_test)[:, 1],
            "logistic": calibrator.predict_proba(x_test),
        }


def run_baselines(root: Path, run: Path, scorer=None) -> dict:
    """Fit only when explicitly called by the supervised CLI; inject fakes in tests."""
    if run.resolve() != result_path(root, run.name).resolve():
        raise ValueError("invalid execution path")
    if any(p.name != "run.json" for p in run.iterdir()):
        raise FileExistsError("M2 attempt already has output; choose another attempt")
    manifest = read_json(run / "run.json")
    if sha256_json(manifest) != run.name:
        raise ValueError("run manifest changed")
    frame, scope = preflight(root)
    if scope != manifest["scope"]:
        raise RuntimeError("M2 scope changed before execution")
    if manifest["skeleton_run"]:
        previous = verify_complete(root, manifest["skeleton_run"])
        if (
            previous["scope"] != scope
            or sha256_file(
                result_path(root, manifest["skeleton_run"]) / "complete.json"
            )
            != manifest["skeleton_complete_sha256"]
        ):
            raise ValueError("skeleton evidence changed")
    scorer = fit_scores if scorer is None else scorer
    x = frame[POLICY["features"]].to_numpy(dtype=float)
    y = frame["fraudulent"].to_numpy(dtype=int)
    years = frame["filing_year"].to_numpy(dtype=int)
    all_predictions = []
    schedule = []
    for fold in scope["folds"]:
        selected = fold["year"] in manifest["selected_years"]
        schedule.append({**fold, "selected_for_run": selected})
        if not selected:
            continue
        train = np.flatnonzero(years < fold["year"])
        test = np.flatnonzero(years == fold["year"])
        scores = scorer(
            x[train], y[train], years[train], x[test], fold["calibration_status"]
        )
        if set(scores) != set(MODELS):
            raise ValueError("scorer must return both paired baselines")
        prediction = frame.iloc[test][
            [
                "target_row",
                "filing_id",
                "cik",
                "lm_accession",
                "filing_date",
                "reporting_date",
                "filing_type",
            ]
        ].copy()
        prediction["year"] = int(fold["year"])
        prediction["label"] = y[test]
        prediction["training_prior"] = float(y[train].mean())
        prediction["candidate_sha256"] = scope["input"]["candidate_sha256"]
        prediction["logistic_calibration"] = (
            "sigmoid_chronological"
            if fold["calibration_status"] == "ready"
            else "uncalibrated_single_class_fallback"
        )
        for model in MODELS:
            value = np.asarray(scores[model], dtype=float)
            if value.shape != (len(test),):
                raise ValueError("score length mismatch")
            rank, reviewed = queue(value)
            prediction[f"{model}_score"] = value
            prediction[f"{model}_rank"] = rank
            prediction[f"{model}_reviewed"] = reviewed
            prediction[f"{model}_predicted_label"] = (value >= 0.5).astype(int)
        all_predictions.append(prediction)
    predictions = pd.concat(all_predictions, ignore_index=True)
    metrics = fold_metrics(predictions)
    for row in metrics:
        fold = next(f for f in scope["folds"] if f["year"] == row["year"])
        row.update(
            train_n=fold["train_n"],
            calibration_status="not_applied"
            if row["model"] == "dummy"
            else fold["calibration_status"],
        )
    summary = summarize_predictions(
        predictions, manifest["bootstrap_replicates"], POLICY["seed"]
    )
    summary.update(
        stage=manifest["stage"],
        evaluated_years=manifest["selected_years"],
        scope_digest=scope["digest"],
        candidate_sha256=scope["input"]["candidate_sha256"],
        model_selection_performed=False,
        historical_evaluation_accessed=False,
    )
    _, after = preflight(root)
    if after != scope:
        raise RuntimeError("M2 inputs, code or environment changed during execution")
    for name, table in [
        ("folds.csv", pd.DataFrame(schedule)),
        ("fold_metrics.csv", pd.DataFrame(metrics)),
    ]:
        with (run / name).open("x", encoding="utf-8", newline="") as stream:
            table.to_csv(stream, index=False)
    with (run / "predictions.parquet").open("xb") as stream:
        predictions.to_parquet(stream, index=False)
    write_json(run / "summary.json", summary)
    write_json(
        run / "complete.json",
        {
            "status": "complete",
            "run_id": run.name,
            "hashes": {name: sha256_file(run / name) for name in OUTPUTS},
        },
    )
    return summary


def worker(root, run):
    """Spawn-safe worker records failures without declaring completion."""
    try:
        run_baselines(root, run)
    except Exception as exc:
        write_json(
            run / "failure.json",
            {"status": "failed", "error_type": type(exc).__name__, "message": str(exc)},
        )
        raise


def supervise(root, run, seconds, context=None):
    import multiprocessing

    context = multiprocessing.get_context("spawn") if context is None else context
    process = context.Process(target=worker, args=(root, run))
    process.start()
    try:
        process.join(seconds)
        if process.is_alive():
            process.terminate()
            process.join()
            # Completion wins only if it was fully written and verified before timeout.
            if (run / "complete.json").exists():
                verify_complete(root, run.name)
                return
            if not (run / "failure.json").exists():
                write_json(
                    run / "failure.json",
                    {"status": "timeout", "budget_seconds": seconds},
                )
            raise TimeoutError("M2 wall-clock budget exhausted; attempt is incomplete")
        if process.exitcode != 0:
            if not (run / "failure.json").exists():
                write_json(
                    run / "failure.json",
                    {"status": "failed", "exitcode": process.exitcode},
                )
            raise RuntimeError("M2 worker failed; inspect failure.json")
        verify_complete(root, run.name)
    except BaseException:
        if process.is_alive():
            process.terminate()
            process.join()
        if not (run / "complete.json").exists() and not (run / "failure.json").exists():
            write_json(run / "failure.json", {"status": "interrupted"})
        raise
