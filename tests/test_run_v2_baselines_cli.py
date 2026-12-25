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


def test_compare_accepts_the_shared_rows_flag(monkeypatch, tmp_path):
    cli = _cli()
    calls = []

    def fake_compare(left, right, replicates, shared_rows_only=False):
        calls.append((left.name, right.name, replicates, shared_rows_only))
        return {"ok": True}

    monkeypatch.setattr(cli, "compare_runs", fake_compare)
    monkeypatch.setattr(cli, "RESULTS_DIR", tmp_path)
    assert cli.main(["compare", "--left", "L", "--right", "R", "--shared-rows"]) == 0
    assert calls == [("L", "R", 200, True)]
    assert (tmp_path / "compare-L-vs-R.json").exists()


def test_follow_up_runs_are_accepted_by_the_cli():
    for name in ("B_no_delay", "B_no_late", "B_delay_only"):
        with pytest.raises(SystemExit) as error:
            _cli().main(["run", "--run", name])
        assert error.value.code == 2
        assert name in _cli().RUNS
