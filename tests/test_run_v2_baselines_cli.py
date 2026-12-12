import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _cli():
    spec = importlib.util.spec_from_file_location(
        "run_v2_baselines", ROOT / "scripts" / "run_v2_baselines.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_model_runs_require_execute_flag():
    with pytest.raises(SystemExit) as error:
        _cli().main(["run", "--run", "A"])
    assert error.value.code == 2


def test_unknown_run_names_are_rejected():
    with pytest.raises(SystemExit) as error:
        _cli().main(["run", "--run", "C", "--execute"])
    assert error.value.code == 2
