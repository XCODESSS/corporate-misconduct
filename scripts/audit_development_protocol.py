"""Audit development inputs only; never train or access historical test data."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
from configs.settings import MODEL_FEATURE_COLUMNS  # noqa: E402
from src.evaluation.development_audit import (  # noqa: E402
    METADATA,
    summarize_development,
)
from src.evaluation.lm_provenance import audit_lm_source  # noqa: E402
from src.utils.fingerprints import sha256_file, sha256_json  # noqa: E402

FEATURES = list(MODEL_FEATURE_COLUMNS)
DEVELOPMENT = "data/processed/features/trainval_features.parquet"
LM_SOURCE = "data/raw/lm/Loughran-McDonald_10X_Summaries_1993-2025.csv"
TRACKED_INPUTS = [
    DEVELOPMENT,
    LM_SOURCE,
    "docs/development_protocol.md",
    "docs/audits/2026-09-27-development-label-lineage.md",
    "configs/settings.py",
    "requirements.txt",
    "requirements-dev.txt",
    "src/ingestion/ingest_labels.py",
    "src/ingestion/merge_labels.py",
    "src/features/lm_features.py",
    "src/features/text_surface_features.py",
    "src/evaluation/temporal.py",
    "src/evaluation/calibration.py",
    "src/evaluation/cross_validation.py",
    "src/evaluation/development_audit.py",
    "src/models/dummy_classifier.py",
    "src/models/logistic_regression.py",
    "src/models/xgboost_model.py",
    "src/evaluation/lm_provenance.py",
    "src/utils/record_ids.py",
    "src/utils/fingerprints.py",
    "scripts/audit_development_protocol.py",
]


def build_report(root: Path) -> dict:
    before = {p: sha256_file(root / p) for p in TRACKED_INPUTS}
    columns = list(dict.fromkeys(METADATA + FEATURES))
    frame = pd.read_parquet(root / DEVELOPMENT, columns=columns)
    quality = summarize_development(frame, FEATURES)
    source = audit_lm_source(frame, root / LM_SOURCE)
    after = {p: sha256_file(root / p) for p in TRACKED_INPUTS}
    if before != after:
        raise RuntimeError("inputs changed during audit")
    blockers = []
    if quality["duplicate_id_rows"]:
        blockers.append("duplicate_filing_ids")
    if any(quality["infinite"].values()):
        blockers.append("nonfinite_features")
    if not any(f["eligible"] for f in quality["folds"]):
        blockers.append("no_eligible_folds")
    if source["different_source_date_rows"]:
        blockers.append("source_filing_alignment_requires_review")
    if source["later_source_rows"]:
        blockers.append("source_available_after_target_filing")
    if source["duplicate_required_source_rows"]:
        blockers.append("ambiguous_lm_source_keys")
    report = {
        "contract": "development-protocol-v1",
        "claim_scope": "retrospective_recorded_case_ranking",
        "training_authorized": False,
        "fingerprints": before,
        "features": FEATURES,
        "feature_schema_sha256": sha256_json(FEATURES),
        "quality": quality,
        "lm_source": source,
        "blocking_findings": blockers,
        "required_reviews": [
            "label_lineage_and_claim_scope",
            "missingness_and_lm_coverage",
            "filing_identity_and_amendments",
            "calibration_fallbacks",
            "transformations_fit_within_training_partitions",
        ],
    }
    report["digest"] = sha256_json(report)
    return report


def write_report(report: dict, output: Path) -> Path:
    expected = sha256_json({k: v for k, v in report.items() if k != "digest"})
    if report["digest"] != expected:
        raise ValueError("report digest mismatch")
    output.mkdir(parents=True, exist_ok=True)
    path = output / f"{report['digest']}.json"
    with path.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    return path


def main() -> int:
    report = build_report(ROOT)
    path = write_report(report, ROOT / "reports/development_protocol")
    print(
        json.dumps(
            {
                "report": str(path),
                "blocking_findings": report["blocking_findings"],
                "training_authorized": False,
            },
            indent=2,
        )
    )
    return 2 if report["blocking_findings"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
