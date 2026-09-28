"""M2 verification with synthetic scores; real fitting is prohibited."""

import numpy as np
import pandas as pd
import pytest
from src.evaluation.m2_metrics import score_metrics, summarize_predictions


@pytest.fixture(autouse=True)
def prohibit_fitting(monkeypatch):
    from sklearn.dummy import DummyClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from src.evaluation.calibration import ProbabilityCalibrator

    def forbidden(*args, **kwargs):
        raise AssertionError("real model fitting is prohibited in implementation tests")

    for cls in [
        DummyClassifier,
        LogisticRegression,
        StandardScaler,
        ProbabilityCalibrator,
    ]:
        monkeypatch.setattr(cls, "fit", forbidden)


def test_fixed_queue_and_dummy_ties():
    y = np.array([1, 1] + [0] * 18)
    metrics = score_metrics(y, np.full(20, 0.1))
    assert metrics["recall_at_5_percent"] == 0.5
    assert metrics["precision_at_5_percent"] == 1.0
    assert metrics["random_expected_recall"] == 0.05
    assert metrics["random_expected_precision"] == 0.1
    assert metrics["cutoff_tied_rows"] == 20
    assert metrics["cutoff_ties_selected"] == 1


def synthetic_predictions():
    rows = []
    for year in [2015, 2016, 2017]:
        for i in range(40):
            rows.append(
                dict(
                    year=year,
                    cik=str(i),
                    target_row=len(rows),
                    label=int(i < 10),
                    dummy_score=0.25,
                    logistic_score=0.8 if i < 10 else 0.1,
                )
            )
    return pd.DataFrame(rows)


def test_uncertainty_is_paired_and_reproducible():
    frame = synthetic_predictions()
    first = summarize_predictions(frame, replicates=10, seed=52)
    assert first == summarize_predictions(frame, replicates=10, seed=52)
    assert first["uncertainty"]["valid_replicates"] == 10
    assert len(first["leave_one_year_out"]) == 3
    frame["logistic_score"] = frame["dummy_score"]
    same = summarize_predictions(frame, replicates=10, seed=52)
    assert all(
        v["lower"] == v["upper"] == 0 for v in same["uncertainty"]["intervals"].values()
    )


@pytest.fixture
def m2_root(tmp_path):
    import json

    from src.evaluation.development_input import promote
    from src.evaluation.m2_protocol import CODE_PATHS
    from src.features import lm_repair as repair
    from src.utils.fingerprints import sha256_file, sha256_json
    from tests.test_lm_repair import fixture_root

    root = fixture_root(tmp_path)
    base = pd.read_parquet(root / repair.DEVELOPMENT).iloc[0].to_dict()
    original_source = pd.read_csv(root / repair.LM_SOURCE, dtype=str).iloc[0].to_dict()
    targets, sources = [], []
    for i in range(160):
        year = 2014 + i // 40
        cik = str(1000 + i % 40)
        accession = f"0000950123-{year % 100:02d}-{i + 1:06d}"
        targets.append(
            {
                **base,
                "cik": cik,
                "url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession}.txt",
                "filing_date": f"01-03-{year}",
                "reporting_date": f"{year - 1}-12-31",
                "filing_year": year,
                "reporting_year": year - 1,
                "fraudulent": int(i % 40 < (10 if year < 2016 else 30)),
            }
        )
        sources.append(
            {
                **original_source,
                "CIK": cik,
                "ACC_NUM": accession,
                "FILING_DATE": f"{year}0301",
                "CPR": f"{year - 1}1231",
            }
        )
    pd.DataFrame(targets).to_parquet(root / repair.DEVELOPMENT, index=False)
    pd.DataFrame(sources).to_csv(root / repair.LM_SOURCE, index=False)
    report = repair.read_json(root / repair.M1_REPORT)
    report.pop("digest")
    report["fingerprints"] = {
        n: sha256_file(root / n) for n in (repair.DEVELOPMENT, repair.LM_SOURCE)
    }
    report["lm_source"] = {"matched_rows": 160, "unmatched_rows": 0}
    report["digest"] = sha256_json(report)
    (root / repair.M1_REPORT).write_text(json.dumps(report))
    run = repair.inspect(root)
    repair.build(root, run.name)
    repair.check(root, run.name)
    promote(root, run.name)
    for name in CODE_PATHS:
        path = root / name
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("synthetic code or protocol provenance")
    return root


def fake_scores(x_train, y_train, years_train, x_test, calibration_status):
    assert calibration_status == "ready"
    assert len(x_train) in [80, 120]
    assert years_train.max() in [2015, 2016]
    return {
        "dummy": np.full(len(x_test), y_train.mean()),
        "logistic": np.linspace(0.8, 0.1, len(x_test)),
    }


def test_preflight_and_fake_score_full_flow(m2_root):
    from src.evaluation.m2_baselines import prepare_run, run_baselines, verify_complete
    from src.evaluation.m2_protocol import preflight
    from src.features.lm_repair import read_json

    frame, scope = preflight(m2_root)
    assert "mda" not in frame
    assert scope["eligible_years"] == [2016, 2017]
    assert scope["skeleton_year"] == 2016
    assert scope["folds"][1]["evaluation_status"] == "fewer_than_30_positives"
    skeleton = prepare_run(m2_root, "skeleton", 1, replicates=3)
    run_baselines(m2_root, skeleton, scorer=fake_scores)
    assert verify_complete(m2_root, skeleton.name)["stage"] == "skeleton"
    full = prepare_run(m2_root, "full", 1, replicates=3, skeleton_run=skeleton.name)
    summary = run_baselines(m2_root, full, scorer=fake_scores)
    assert summary["evaluated_years"] == [2016, 2017]
    predictions = pd.read_parquet(full / "predictions.parquet")
    assert len(predictions) == 80 and predictions.filing_id.is_unique
    assert predictions.groupby("year").dummy_reviewed.sum().tolist() == [2, 2]
    assert predictions["target_row"].tolist() == list(range(80, 160))
    assert predictions.logistic_calibration.eq("sigmoid_chronological").all()
    assert read_json(full / "complete.json")["status"] == "complete"
    with pytest.raises(FileExistsError):
        prepare_run(m2_root, "skeleton", 1, replicates=3)
    with pytest.raises(FileExistsError):
        run_baselines(m2_root, full, scorer=fake_scores)
    (skeleton / "summary.json").write_text("{}")
    with pytest.raises(ValueError, match="hash"):
        prepare_run(
            m2_root, "full", 1, replicates=3, attempt=2, skeleton_run=skeleton.name
        )


def test_scope_drift_stops_before_scorer(m2_root):
    from src.evaluation.m2_baselines import prepare_run, run_baselines

    run = prepare_run(m2_root, "skeleton", 1, replicates=2)
    (m2_root / "docs/m2_baselines.md").write_text("changed")

    def forbidden(*args):
        raise AssertionError("scorer reached despite provenance drift")

    with pytest.raises(RuntimeError, match="scope changed"):
        run_baselines(m2_root, run, scorer=forbidden)
    assert not (run / "complete.json").exists()


def test_scorer_failure_cannot_complete(m2_root):
    from src.evaluation.m2_baselines import prepare_run, run_baselines

    run = prepare_run(m2_root, "skeleton", 1, replicates=2)

    def fail(*args):
        raise RuntimeError("simulated fit failure")

    with pytest.raises(RuntimeError, match="simulated"):
        run_baselines(m2_root, run, scorer=fail)
    assert not (run / "complete.json").exists()


def test_cli_defaults_to_no_fit_preflight(m2_root, monkeypatch, capsys):
    from scripts import run_m2_baselines as cli

    monkeypatch.setattr(cli, "ROOT", m2_root)
    assert cli.main([]) == 0
    assert '"model_fits": 0' in capsys.readouterr().out
    assert not (m2_root / "reports/m2_baselines").exists()
    for args in [
        ["skeleton"],
        ["skeleton", "--execute"],
        ["full", "--max-minutes", "1"],
        ["preflight", "--execute"],
    ]:
        with pytest.raises(SystemExit) as error:
            cli.main(args)
        assert error.value.code == 2


@pytest.mark.parametrize("budget", [0, -1, float("nan"), float("inf"), 1441])
def test_invalid_budget_rejected_before_access(tmp_path, budget):
    from src.evaluation.m2_baselines import prepare_run

    with pytest.raises(ValueError, match="max_minutes"):
        prepare_run(tmp_path, "skeleton", budget)


def test_full_requires_skeleton(tmp_path):
    from src.evaluation.m2_baselines import prepare_run

    with pytest.raises(ValueError, match="completed skeleton"):
        prepare_run(tmp_path, "full", 1)


def test_timeout_terminates_without_model_or_completion(tmp_path):
    from src.evaluation.m2_baselines import supervise
    from src.features.lm_repair import read_json

    class Process:
        exitcode = None
        alive = True

        def start(self):
            pass

        def join(self, seconds=None):
            pass

        def is_alive(self):
            return self.alive

        def terminate(self):
            self.alive = False

    process = Process()

    class Context:
        def Process(self, **kwargs):
            return process

    with pytest.raises(TimeoutError):
        supervise(tmp_path, tmp_path, 0.01, context=Context())
    assert not process.alive
    assert read_json(tmp_path / "failure.json")["status"] == "timeout"
    assert not (tmp_path / "complete.json").exists()


def test_estimator_configuration_without_fitting():
    from src.evaluation.m2_baselines import make_estimators

    dummy, logistic = make_estimators()
    assert dummy.strategy == "prior" and dummy.random_state == 52
    params = logistic.get_params()
    assert params["model__C"] == 1.0 and params["model__max_iter"] == 1000
    assert params["model__class_weight"] is None and params["model__random_state"] == 52
    assert not hasattr(logistic["scaler"], "mean_")


def test_fit_adapter_uses_chronological_calibrator_with_recording_fakes(monkeypatch):
    from src.evaluation import m2_baselines as m2
    from src.evaluation.calibration import ProbabilityCalibrator

    seen = {}

    class Dummy:
        def fit(self, x, y):
            seen["dummy_training_rows"] = len(x)

        def predict_proba(self, x):
            return np.tile([0.7, 0.3], (len(x), 1))

    pipeline = object()

    def record(self, estimator, x, y, years=None):
        seen.update(
            estimator=estimator,
            strategy=self.strategy,
            fraction=self.holdout_fraction,
            method=self.method,
            years=years.tolist(),
        )
        return self

    monkeypatch.setattr(m2, "make_estimators", lambda: (Dummy(), pipeline))
    monkeypatch.setattr(ProbabilityCalibrator, "fit", record)
    monkeypatch.setattr(
        ProbabilityCalibrator, "predict_proba", lambda self, x: np.full(len(x), 0.4)
    )
    scores = m2.fit_scores(
        np.ones((4, 2)),
        np.array([0, 1, 0, 1]),
        np.array([2014, 2014, 2015, 2015]),
        np.ones((2, 2)),
        "ready",
    )
    assert seen["strategy"] == "chronological_holdout" and seen["fraction"] == 0.2
    assert seen["estimator"] is pipeline and seen["dummy_training_rows"] == 4
    assert scores["logistic"].tolist() == [0.4, 0.4]


@pytest.mark.parametrize("scores", [[float("nan")], [-0.1], [1.1]])
def test_invalid_prediction_values_rejected(scores):
    with pytest.raises(ValueError):
        score_metrics(np.array([1]), np.array(scores))


def test_cluster_resampling_keeps_each_issuer_history():
    from src.evaluation.m2_metrics import cluster_sample

    frame = synthetic_predictions()
    sample = cluster_sample(frame, np.random.default_rng(52))
    multiplicities = sample.groupby(["cik", "year"]).size().unstack(fill_value=0)
    assert multiplicities.nunique(axis=1).eq(1).all()
    assert sample.target_row.is_monotonic_increasing


def test_incompatible_skeleton_rejected(m2_root):
    from src.evaluation.m2_baselines import prepare_run, run_baselines

    skeleton = prepare_run(m2_root, "skeleton", 1, replicates=2)
    run_baselines(m2_root, skeleton, scorer=fake_scores)
    (m2_root / "docs/m2_baselines.md").write_text("new frozen policy")
    with pytest.raises(ValueError, match="compatible"):
        prepare_run(m2_root, "full", 1, replicates=2, skeleton_run=skeleton.name)


def test_incomplete_skeleton_rejected(m2_root):
    from src.evaluation.m2_baselines import prepare_run

    skeleton = prepare_run(m2_root, "skeleton", 1, replicates=2)
    with pytest.raises(FileNotFoundError):
        prepare_run(m2_root, "full", 1, replicates=2, skeleton_run=skeleton.name)
