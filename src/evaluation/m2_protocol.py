"""Frozen M2 scope and no-fit preflight."""

import platform
from importlib.metadata import version
from pathlib import Path

import numpy as np
from configs.settings import MODEL_FEATURE_COLUMNS
from src.evaluation.development_audit import summarize_development
from src.evaluation.development_input import POINTER, load_input
from src.evaluation.temporal import assert_strict_fold_order
from src.features.filing_identity import normalize_cik
from src.utils.fingerprints import sha256_file, sha256_json
from src.utils.record_ids import stable_filing_id

POLICY = {
    "contract": "m2-baselines-v1",
    "seed": 52,
    "min_validation_positives": 30,
    "threshold": 0.5,
    "queue_fraction": 0.05,
    "numerical_threads": 1,
    "dummy": {"strategy": "prior", "random_state": 52},
    "logistic": {
        "C": 1.0,
        "solver": "lbfgs",
        "class_weight": None,
        "max_iter": 1000,
        "random_state": 52,
    },
    "calibration": {
        "method": "sigmoid",
        "strategy": "chronological_holdout",
        "holdout_fraction": 0.20,
    },
    "features": list(MODEL_FEATURE_COLUMNS),
    "claim_scope": "retrospective_recorded_case_ranking",
}
CODE_PATHS = [
    "src/evaluation/development_input.py",
    "src/evaluation/m2_protocol.py",
    "src/evaluation/m2_metrics.py",
    "src/evaluation/m2_baselines.py",
    "scripts/run_m2_baselines.py",
    "src/evaluation/calibration.py",
    "src/evaluation/cross_validation.py",
    "src/evaluation/temporal.py",
    "src/evaluation/development_audit.py",
    "src/utils/fingerprints.py",
    "src/utils/record_ids.py",
    "configs/settings.py",
    POINTER,
    "docs/development_protocol.md",
    "docs/m2_baselines.md",
    "requirements.txt",
    "requirements-dev.txt",
]


def preflight(root: Path):
    hashes = {p: sha256_file(root / p) for p in CODE_PATHS}
    frame, pointer = load_input(root)
    quality = summarize_development(frame, list(MODEL_FEATURE_COLUMNS))
    frame["target_row"] = np.arange(len(frame))
    frame["filing_id"] = [
        stable_filing_id(*r)
        for r in frame[
            ["cik", "filing_date", "reporting_date", "filing_type"]
        ].itertuples(index=False, name=None)
    ]
    frame["cik"] = frame["cik"].map(normalize_cik)
    years = frame["filing_year"].to_numpy()
    folds = []
    for fold in quality["folds"]:
        train = np.flatnonzero(years < fold["year"])
        test = np.flatnonzero(years == fold["year"])
        assert_strict_fold_order(frame["filing_date"], train, test)
        fold = dict(fold)
        fold["evaluation_status"] = "evaluate" if fold["eligible"] else fold["reason"]
        if fold["eligible"]:
            if frame.iloc[train]["fraudulent"].nunique() < 2:
                fold["evaluation_status"] = "skipped_training_single_class"
            elif fold["calibration_status"] == "empty_partition":
                raise ValueError("eligible fold has empty chronological calibration")
        fold["train_id_sha256"] = sha256_json(frame.iloc[train]["filing_id"].tolist())
        fold["validation_id_sha256"] = sha256_json(
            frame.iloc[test]["filing_id"].tolist()
        )
        folds.append(fold)
    usable = [f["year"] for f in folds if f["evaluation_status"] == "evaluate"]
    if not usable:
        raise ValueError("no paired evaluable folds")
    if hashes != {p: sha256_file(root / p) for p in CODE_PATHS}:
        raise RuntimeError("M2 code or specification changed during preflight")
    scope = {
        "policy": POLICY,
        "input": pointer,
        "fingerprints": hashes,
        "folds": folds,
        "ordered_id_sha256": quality["ordered_id_sha256"],
        "eligible_years": usable,
        "skeleton_year": usable[0],
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "packages": {
                p: version(p)
                for p in [
                    "numpy",
                    "pandas",
                    "pyarrow",
                    "scikit-learn",
                    "scipy",
                    "threadpoolctl",
                ]
            },
        },
    }
    scope["digest"] = sha256_json(scope)
    return frame, scope
