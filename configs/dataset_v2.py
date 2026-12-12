"""Paths and feature groups for development dataset version 2.

configs/settings.py is fingerprinted by the frozen M1/M2 checks,
so every v2 setting lives here instead.
"""

from configs.settings import (
    INTERIM_DIR,
    LM_DENSITY_FEATURE_COLUMNS,
    PROCESSED_DIR,
    TEXT_SURFACE_FEATURE_COLUMNS,
)

DATASET_VERSION = "development-dataset-v2"

# Filing years at or after this year belong to the permanently closed
# 2019-2022 evaluation and are never labeled in v2.
DEVELOPMENT_END_YEAR = 2019

V2_INTERIM_DIR = INTERIM_DIR / "v2"
V2_REPORTS_DIR = V2_INTERIM_DIR / "validated"
V2_PROCESSED_DIR = PROCESSED_DIR / "v2"
V2_FEATURES_FILE = V2_PROCESSED_DIR / "development_features.parquet"
V2_MANIFEST_FILE = V2_PROCESSED_DIR / "development_features.manifest.json"

FEATURE_GROUPS: dict[str, tuple[str, ...]] = {
    "lm_densities": LM_DENSITY_FEATURE_COLUMNS,
    "text_surface": TEXT_SURFACE_FEATURE_COLUMNS,
    "tables": ("mda_table_count", "mda_table_char_share"),
    "filing_delay": ("filing_delay_log_days",),
    "prior_mda_change": (
        "has_prior_mda",
        "mda_prior_similarity",
        "mda_log_length_change",
    ),
    "industry_relative": tuple(
        f"{column}_industry_rel" for column in LM_DENSITY_FEATURE_COLUMNS
    )
    + ("industry_peer_available",),
    "transition_report": ("is_transition_report",),
}

V2_FEATURE_COLUMNS: tuple[str, ...] = tuple(
    column for group in FEATURE_GROUPS.values() for column in group
)


def ensure_directories() -> None:
    for directory in (V2_INTERIM_DIR, V2_REPORTS_DIR, V2_PROCESSED_DIR):
        directory.mkdir(parents=True, exist_ok=True)
