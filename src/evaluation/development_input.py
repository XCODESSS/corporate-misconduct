"""Verified promotion pointer for the M2 development input; no fitting."""

from pathlib import Path

import pandas as pd
from configs.settings import MODEL_FEATURE_COLUMNS
from src.evaluation.development_audit import METADATA, summarize_development
from src.features import lm_repair as repair
from src.utils.fingerprints import sha256_file, sha256_json

POINTER = "configs/development_input.json"
ARTIFACTS = (
    "reference.json",
    "matches.parquet",
    "inspection.json",
    "trainval_features.parquet",
    "comparison.json",
)


def verify_repair(root: Path, run_id: str) -> dict:
    run = repair.run_path(root, run_id)
    complete = repair.read_json(run / "complete.json")
    if (
        complete.get("run_id") != run_id
        or complete.get("status") != "checked_retrospective_candidate"
    ):
        raise ValueError("repair is not complete")
    if set(complete["hashes"]) != set(ARTIFACTS):
        raise ValueError("repair artifact manifest is incomplete")
    for name in ARTIFACTS:
        path = run / name
        if path.resolve().parent != run.resolve():
            raise ValueError("repair artifact path escapes its run")
        if sha256_file(path) != complete["hashes"][name]:
            raise ValueError(f"repair artifact hash mismatch: {name}")
    repair.verify_reference(root, run)
    comparison = repair.read_json(run / "comparison.json")
    if (
        comparison["run_id"] != run_id
        or comparison["candidate_sha256"]
        != complete["hashes"]["trainval_features.parquet"]
        or comparison["protected_value_changes"] != 0
        or comparison["temporal"]["candidate"]["status"] != "pass"
        or comparison["exact_filing_coverage"]["status_counts"]
        != {"matched": comparison["rows"]}
    ):
        raise ValueError("repair acceptance checks failed")
    return {
        "contract": "promoted-development-input-v1",
        "repair_run_id": run_id,
        "repair_complete_sha256": sha256_file(run / "complete.json"),
        "candidate_path": (run / "trainval_features.parquet")
        .relative_to(root)
        .as_posix(),
        "candidate_sha256": comparison["candidate_sha256"],
        "rows": comparison["rows"],
        "ordered_id_sha256": comparison["quality"]["candidate"]["ordered_id_sha256"],
        "features": list(MODEL_FEATURE_COLUMNS),
        "claim_scope": "retrospective_recorded_case_ranking",
        "agent_training_authorized": False,
        "execution_owner": "user",
        "public_time_verified": False,
        "historical_feature_vintage_verified": False,
    }


def promote(root: Path, run_id: str) -> Path:
    path = root / POINTER
    if path.exists():
        raise FileExistsError("development promotion already exists")
    pointer = verify_repair(root, run_id)
    pointer["digest"] = sha256_json(pointer)
    path.parent.mkdir(parents=True, exist_ok=True)
    repair.write_json(path, pointer)
    return path


def load_input(root: Path) -> tuple[pd.DataFrame, dict]:
    pointer = repair.read_json(root / POINTER)
    payload = {k: v for k, v in pointer.items() if k != "digest"}
    if pointer.get("digest") != sha256_json(payload):
        raise ValueError("promotion digest mismatch")
    if verify_repair(root, pointer["repair_run_id"]) != payload:
        raise ValueError("promoted repair identity or hash changed")
    path = root / pointer["candidate_path"]
    columns = list(
        dict.fromkeys(
            METADATA
            + list(MODEL_FEATURE_COLUMNS)
            + ["url", "lm_accession", "lm_status"]
        )
    )
    frame = pd.read_parquet(path, columns=columns)
    quality = summarize_development(frame, list(MODEL_FEATURE_COLUMNS))
    if (
        quality["rows"] != pointer["rows"]
        or quality["ordered_id_sha256"] != pointer["ordered_id_sha256"]
        or quality["duplicate_id_rows"]
        or any(quality["missing"].values())
        or any(quality["infinite"].values())
        or not frame["lm_status"].eq("matched").all()
    ):
        raise ValueError("promoted development quality mismatch")
    if sha256_file(path) != pointer["candidate_sha256"]:
        raise ValueError("promoted candidate changed during read")
    return frame, pointer
