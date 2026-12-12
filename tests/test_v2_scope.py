"""Tests for v2 configuration and the development-year restriction."""

import json
from pathlib import Path

import configs.dataset_v2 as v2
import configs.settings as settings
import pandas as pd
from src.preprocessing.development_scope import restrict_to_development


def test_v2_paths_are_separate_from_frozen_outputs() -> None:
    frozen = {
        (settings.FEATURES_DIR / "trainval_features.parquet").resolve(),
        (settings.DATASETS_DIR / "trainval_dataset.parquet").resolve(),
        (settings.DATASETS_DIR / "test_dataset.parquet").resolve(),
    }
    for path in (v2.V2_FEATURES_FILE, v2.V2_MANIFEST_FILE):
        assert path.resolve() not in frozen
        assert path.resolve().is_relative_to(v2.V2_PROCESSED_DIR.resolve())


def test_feature_columns_are_unique_and_grouped() -> None:
    assert len(v2.V2_FEATURE_COLUMNS) == len(set(v2.V2_FEATURE_COLUMNS))
    assert v2.FEATURE_GROUPS["filing_delay"] == ("filing_delay_log_days",)
    assert v2.DEVELOPMENT_END_YEAR == 2019


def test_restriction_keeps_only_development_years(tmp_path: Path) -> None:
    source = tmp_path / "combined.parquet"
    pd.DataFrame(
        {"filing_date": ["31-12-2018", "01-01-2019", "bad"], "mda": ["a", "b", "c"]}
    ).to_parquet(source, index=False)

    report = restrict_to_development(
        source, tmp_path / "development.parquet", tmp_path / "report.json"
    )

    kept = pd.read_parquet(tmp_path / "development.parquet")
    assert kept["filing_date"].tolist() == ["31-12-2018"]
    assert report["rows_excluded_2019_or_later"] == 1
    assert report["invalid_filing_dates"] == 1
    saved = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert saved == report
