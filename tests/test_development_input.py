"""Promotion tests use synthetic repair artifacts and never fit models."""

import pytest
from src.evaluation import development_input as inputs
from src.features import lm_repair as repair
from tests.test_lm_repair import fixture_root


def completed_root(tmp_path):
    root = fixture_root(tmp_path)
    run = repair.inspect(root)
    repair.build(root, run.name)
    repair.check(root, run.name)
    return root, run


def test_promotion_and_drift(tmp_path):
    root, run = completed_root(tmp_path)
    pointer = inputs.promote(root, run.name)
    frame, provenance = inputs.load_input(root)
    assert len(frame) == 80 and "mda" not in frame
    assert provenance["candidate_sha256"]
    assert pointer == root / inputs.POINTER
    with pytest.raises(FileExistsError):
        inputs.promote(root, run.name)
    with (run / "trainval_features.parquet").open("ab") as stream:
        stream.write(b"tampered")
    with pytest.raises(ValueError, match="hash"):
        inputs.load_input(root)


def test_invalid_repair_path(tmp_path):
    with pytest.raises(ValueError):
        inputs.promote(tmp_path, "../outside")
