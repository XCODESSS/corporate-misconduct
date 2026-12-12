"""Tests for the isolated v2 pipeline runner."""

from pathlib import Path

import configs.dataset_v2 as v2
import configs.settings as settings
import pytest
from src.pipeline.run_v2_pipeline import (
    STAGE_CLASSES,
    STAGES,
    relocated,
    run_v2_pipeline,
)
from src.preprocessing.deduplicate import Deduplicator

V2_ROOTS = (v2.V2_INTERIM_DIR.resolve(), v2.V2_PROCESSED_DIR.resolve())


def test_stage_order_has_no_split_or_test_stage() -> None:
    assert [name for name, _ in STAGES] == [
        "ingest-firm-years",
        "restrict-development",
        "ingest-labels",
        "merge-labels",
        "clean-text",
        "normalize",
        "quality-check",
        "deduplicate",
        "features",
    ]


@pytest.mark.parametrize("name", sorted(STAGE_CLASSES))
def test_stage_outputs_stay_inside_v2_directories(name: str) -> None:
    stage = STAGE_CLASSES[name]
    for attribute in ("OUTPUT_FILE", "REPORT_FILE"):
        if hasattr(stage, attribute):
            path = Path(getattr(stage, attribute)).resolve()
            assert any(path.is_relative_to(root) for root in V2_ROOTS), attribute


@pytest.mark.parametrize("name", sorted(STAGE_CLASSES))
def test_stage_inputs_are_raw_or_v2(name: str) -> None:
    stage = STAGE_CLASSES[name]
    allowed = V2_ROOTS + (settings.RAW_DIR.resolve(),)
    for attribute in dir(stage):
        if attribute.endswith("_FILE"):
            path = Path(getattr(stage, attribute)).resolve()
            assert any(path.is_relative_to(root) for root in allowed), attribute


def test_relocated_rejects_unknown_attribute() -> None:
    with pytest.raises(AttributeError):
        relocated(Deduplicator, NOT_A_PATH=Path("x"))


def test_unknown_stage_is_rejected() -> None:
    with pytest.raises(ValueError):
        run_v2_pipeline("split")
