"""Development dataset v2 build: development years only, isolated from v1 outputs."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from pathlib import Path

import configs.dataset_v2 as v2
from configs.settings import LM_SUMMARIES_FILE
from src.features.v2_build import build_development_features
from src.ingestion.ingest_firm_years import FirmYearsIngestion
from src.ingestion.ingest_labels import FraudPeriodsIngestion
from src.ingestion.merge_labels import LabelMerger
from src.preprocessing.clean_text import MdaTextCleaner
from src.preprocessing.deduplicate import Deduplicator
from src.preprocessing.development_scope import restrict_to_development
from src.preprocessing.normalize import TextNormalizer
from src.preprocessing.quality_checks import QualityChecker


def relocated(base: type, **paths: Path) -> type:
    """Subclass a stage with its path attributes pointed at v2 locations."""
    unknown = [name for name in paths if not hasattr(base, name)]
    if unknown:
        raise AttributeError(f"{base.__name__} has no path attributes {unknown}")
    return type(f"V2{base.__name__}", (base,), dict(paths))


INTERIM = v2.V2_INTERIM_DIR
REPORTS = v2.V2_REPORTS_DIR
COMBINED = INTERIM / "firm_years_combined.parquet"
DEVELOPMENT = INTERIM / "development_firm_years.parquet"
FRAUD_PERIODS = INTERIM / "fraud_periods.parquet"
LABELED = INTERIM / "labeled_firm_years.parquet"
CLEANED = INTERIM / "cleaned_firm_years.parquet"
NORMALIZED = INTERIM / "normalized_firm_years.parquet"
QUALITY = INTERIM / "quality_checked_firm_years.parquet"
DEDUPLICATED = INTERIM / "deduplicated_firm_years.parquet"

STAGE_CLASSES: dict[str, type] = {
    "ingest-firm-years": relocated(
        FirmYearsIngestion,
        OUTPUT_FILE=COMBINED,
        REPORT_FILE=REPORTS / "firm_years_ingestion_report.json",
    ),
    "ingest-labels": relocated(
        FraudPeriodsIngestion,
        OUTPUT_FILE=FRAUD_PERIODS,
        REPORT_FILE=REPORTS / "fraud_periods_report.json",
    ),
    "merge-labels": relocated(
        LabelMerger,
        FIRM_YEARS_FILE=DEVELOPMENT,
        FRAUD_PERIODS_FILE=FRAUD_PERIODS,
        OUTPUT_FILE=LABELED,
        REPORT_FILE=REPORTS / "merge_report.json",
    ),
    "clean-text": relocated(MdaTextCleaner, INPUT_FILE=LABELED, OUTPUT_FILE=CLEANED),
    "normalize": relocated(TextNormalizer, INPUT_FILE=CLEANED, OUTPUT_FILE=NORMALIZED),
    "quality-check": relocated(
        QualityChecker,
        INPUT_FILE=NORMALIZED,
        OUTPUT_FILE=QUALITY,
        REPORT_FILE=REPORTS / "quality_check_report.json",
    ),
    "deduplicate": relocated(
        Deduplicator,
        INPUT_FILE=QUALITY,
        OUTPUT_FILE=DEDUPLICATED,
        REPORT_FILE=REPORTS / "deduplication_report.json",
    ),
}


def _run_stage(name: str) -> Callable[[], object]:
    return lambda: STAGE_CLASSES[name]().run()


Stage = tuple[str, Callable[[], object]]
STAGES: tuple[Stage, ...] = (
    ("ingest-firm-years", _run_stage("ingest-firm-years")),
    (
        "restrict-development",
        lambda: restrict_to_development(
            COMBINED, DEVELOPMENT, REPORTS / "development_scope_report.json"
        ),
    ),
    ("ingest-labels", _run_stage("ingest-labels")),
    ("merge-labels", _run_stage("merge-labels")),
    ("clean-text", _run_stage("clean-text")),
    ("normalize", _run_stage("normalize")),
    ("quality-check", _run_stage("quality-check")),
    ("deduplicate", _run_stage("deduplicate")),
    (
        "features",
        lambda: build_development_features(
            DEDUPLICATED, LM_SUMMARIES_FILE, v2.V2_FEATURES_FILE, v2.V2_MANIFEST_FILE
        ),
    ),
)


def run_v2_pipeline(through: str, start: str | None = None) -> list[str]:
    names = [name for name, _ in STAGES]
    for stage in (through, start):
        if stage is not None and stage not in names:
            raise ValueError(f"Unknown v2 stage: {stage}")
    first = names.index(start) if start else 0
    last = names.index(through)
    if first > last:
        raise ValueError("--from stage comes after --through stage")
    v2.ensure_directories()
    completed = []
    for name, function in STAGES[first : last + 1]:
        function()
        completed.append(name)
    return completed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--list", action="store_true", help="List v2 stages.")
    group.add_argument("--through", choices=[name for name, _ in STAGES])
    parser.add_argument("--from", dest="start", choices=[name for name, _ in STAGES])
    args = parser.parse_args()
    if args.list:
        print("\n".join(name for name, _ in STAGES))
        return
    run_v2_pipeline(args.through, args.start)


if __name__ == "__main__":
    main()
