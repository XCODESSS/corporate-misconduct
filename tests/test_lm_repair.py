import json

import pandas as pd
import pyarrow as pa
import pytest
from configs.settings import MODEL_FEATURE_COLUMNS
from src.features import lm_repair as repair
from src.features.lm_exact_match import COUNTS
from src.features.lm_repair import replace_lm_batch
from src.utils.fingerprints import sha256_file, sha256_json


def test_only_lm_values_change_and_densities_use_source_words():
    reference = pa.table(
        {
            "cik": ["2098"],
            "fraudulent": [1],
            "mda": ["unchanged"],
            "N_Words": [999.0],
            "negative_density": [0.9],
        }
    )
    ledger = pd.DataFrame(
        [
            {
                "N_Words": 100.0,
                "N_Negative": 3.0,
                "N_Positive": 1.0,
                "N_Uncertainty": 2.0,
                "N_Litigious": 1.0,
                "N_StrongModal": 1.0,
                "N_WeakModal": 1.0,
                "N_Constraining": 1.0,
                "lm_status": "matched",
            }
        ]
    )
    result = replace_lm_batch(reference, ledger)
    assert result["negative_density"][0].as_py() == 0.03
    assert result["N_Words"][0].as_py() == 100.0
    assert result.select(["cik", "fraudulent", "mda"]).equals(
        reference.select(["cik", "fraudulent", "mda"])
    )
    ledger.loc[0, "N_Words"] = 0.0
    assert pd.isna(replace_lm_batch(reference, ledger)["negative_density"][0].as_py())


def test_unmatched_row_cannot_keep_old_lm_values():
    reference = pa.table({"N_Words": [999.0], "negative_density": [0.9]})
    ledger = pd.DataFrame([{"lm_status": "missing_source"}])
    result = replace_lm_batch(reference, ledger)
    assert pd.isna(result["N_Words"][0].as_py())
    assert pd.isna(result["negative_density"][0].as_py())


def fixture_root(tmp_path):
    for name in [
        *repair.CODE_PATHS,
        "docs/lm_filing_match_spec.md",
        "docs/development_protocol.md",
    ]:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("synthetic fixture provenance", encoding="utf-8")
    targets, sources = [], []
    for i in range(80):
        year = 2015 + i // 40
        cik = str(1000 + i)
        accession = f"0000950123-{year % 100:02d}-{i + 1:06d}"
        targets.append(
            {
                **{name: 1.0 for name in MODEL_FEATURE_COLUMNS},
                **{name: 99.0 for name in COUNTS},
                "cik": cik,
                "url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession}.txt",
                "filing_date": f"01-03-{year}",
                "reporting_date": f"{year - 1}-12-31",
                "filing_type": "10-K",
                "filing_year": year,
                "reporting_year": year - 1,
                "fraudulent": int(i % 40 < 30),
                "mda": f"unchanged text {i}",
            }
        )
        sources.append(
            {
                **{name: "1" for name in COUNTS},
                "N_Words": "100",
                "N_Negative": "3",
                "CIK": cik,
                "ACC_NUM": accession,
                "FILING_DATE": f"{year}0301",
                "FORM_TYPE": "10-K",
                "CPR": f"{year - 1}1231",
            }
        )
    for name in (repair.DEVELOPMENT, repair.LM_SOURCE, repair.M1_REPORT):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(targets).to_parquet(tmp_path / repair.DEVELOPMENT, index=False)
    pd.DataFrame(sources).to_csv(tmp_path / repair.LM_SOURCE, index=False)
    old_report = {
        "contract": "development-protocol-v1",
        "training_authorized": False,
        "fingerprints": {
            n: sha256_file(tmp_path / n) for n in (repair.DEVELOPMENT, repair.LM_SOURCE)
        },
        "lm_source": {"matched_rows": 80, "unmatched_rows": 0},
    }
    old_report["digest"] = sha256_json(old_report)
    (tmp_path / repair.M1_REPORT).write_text(json.dumps(old_report), encoding="utf-8")
    return tmp_path


def test_build_preserves_originals_and_refuses_overwrite(tmp_path):
    root = fixture_root(tmp_path)
    before = repair.freeze_reference(root)
    run = repair.inspect(root)
    candidate = repair.build(root, run.name)
    original = pd.read_parquet(root / repair.DEVELOPMENT)
    result = pd.read_parquet(candidate)
    unchanged = [n for n in original if n not in COUNTS and n not in repair.DENSITIES]
    pd.testing.assert_frame_equal(original[unchanged], result[unchanged])
    assert result["negative_density"].eq(0.03).all()
    assert repair.freeze_reference(root) == before
    with pytest.raises(FileExistsError):
        repair.build(root, run.name)
    with pytest.raises(FileExistsError):
        repair.inspect(root)


@pytest.mark.parametrize("drift", ["source", "ledger", "code"])
def test_drift_stops_build_before_output(tmp_path, drift):
    root = fixture_root(tmp_path)
    run = repair.inspect(root)
    path = {
        "source": root / repair.LM_SOURCE,
        "ledger": run / "matches.parquet",
        "code": root / repair.CODE_PATHS[0],
    }[drift]
    with path.open("ab") as stream:
        stream.write(b"changed")
    with pytest.raises((ValueError, RuntimeError)):
        repair.build(root, run.name)
    assert not (run / "trainval_features.partial.parquet").exists()


def test_inspection_projects_only_development_metadata(tmp_path, monkeypatch):
    root = fixture_root(tmp_path)
    original = pd.read_parquet

    def projected(path, **kwargs):
        assert path == root / repair.DEVELOPMENT
        assert kwargs["columns"] == repair.TARGET_COLUMNS
        return original(path, **kwargs)

    monkeypatch.setattr(pd, "read_parquet", projected)
    repair.inspect(root)


def test_historical_targets_stop_inspection(tmp_path):
    root = fixture_root(tmp_path)
    path = root / repair.DEVELOPMENT
    frame = pd.read_parquet(path)
    frame.loc[0, "filing_date"] = "01-01-2019"
    frame.to_parquet(path, index=False)
    report = repair.read_json(root / repair.M1_REPORT)
    report.pop("digest")
    report["fingerprints"][repair.DEVELOPMENT] = sha256_file(path)
    report["digest"] = sha256_json(report)
    (root / repair.M1_REPORT).write_text(json.dumps(report))
    with pytest.raises(ValueError, match="2019"):
        repair.inspect(root)


def test_metadata_schema_is_stable_across_null_and_matched_batches():
    from src.features.lm_exact_match import match_filings
    from tests.test_lm_exact_match import source, target

    missing = match_filings(target(), [])
    matched = match_filings(target(), [source()])
    ledger = pd.concat([missing, matched], ignore_index=True)
    schema = repair.metadata_schema(ledger)
    tables = [
        repair.cast_metadata(
            replace_lm_batch(
                pa.table({"N_Words": [1.0]}), ledger.iloc[[i]].reset_index(drop=True)
            ),
            schema,
        )
        for i in range(2)
    ]
    assert tables[0].schema == tables[1].schema
    assert pa.concat_tables(tables).num_rows == 2


@pytest.mark.parametrize(
    "field",
    [
        "N_Negative",
        "negative_density",
        "fraudulent",
        "lm_accession",
        "row_order",
        "mda",
        "lm_public_time_verified",
        "extra_column",
        "missing_column",
    ],
)
def test_independent_check_rejects_tampering(tmp_path, field):
    root = fixture_root(tmp_path)
    before = repair.freeze_reference(root)
    run = repair.inspect(root)
    candidate = repair.build(root, run.name)
    frame = pd.read_parquet(candidate)
    if field == "row_order":
        frame = frame.iloc[::-1].reset_index(drop=True)
    elif field == "extra_column":
        frame["unexpected"] = 1
    elif field == "missing_column":
        frame = frame.drop(columns=["mda"])
    else:
        value = {
            "lm_accession": "000000000000000000",
            "fraudulent": 0,
            "mda": "modified",
            "lm_public_time_verified": True,
        }.get(field, 50.0)
        frame.loc[0, field] = value
    frame.to_parquet(candidate, index=False)
    with pytest.raises(ValueError):
        repair.check(root, run.name)
    assert not (run / "complete.json").exists()
    assert repair.freeze_reference(root) == before


@pytest.mark.parametrize("run_id", ["../outside", "a/b", "A" * 64, "x"])
def test_invalid_run_id_rejected_before_access(tmp_path, run_id):
    with pytest.raises(ValueError, match="run ID"):
        repair.build(tmp_path, run_id)
    with pytest.raises(ValueError, match="run ID"):
        repair.check(tmp_path, run_id)


def test_full_cli_flow_never_trains(tmp_path, monkeypatch):
    from scripts import repair_development_lm as cli
    from sklearn.linear_model import LogisticRegression
    from xgboost import XGBClassifier

    root = fixture_root(tmp_path)
    monkeypatch.setattr(cli, "ROOT", root)

    def forbidden(*args, **kwargs):
        raise AssertionError("model fitting is not allowed")

    monkeypatch.setattr(LogisticRegression, "fit", forbidden)
    monkeypatch.setattr(XGBClassifier, "fit", forbidden)
    for args in [["build"], ["inspect", "--run-id", "x"]]:
        with pytest.raises(SystemExit) as error:
            cli.main(args)
        assert error.value.code == 2
    assert cli.main(["inspect"]) == 0
    run = next((root / "reports/lm_filing_repair").iterdir())
    assert cli.main(["build", "--run-id", run.name]) == 0
    assert cli.main(["check", "--run-id", run.name]) == 0
    complete = repair.read_json(run / "complete.json")
    assert all(
        sha256_file(run / name) == value for name, value in complete["hashes"].items()
    )
    comparison = repair.read_json(run / "comparison.json")
    assert comparison["lm_changes"]["N_Negative"]["changed"] == 80
    assert comparison["lm_changes"]["negative_density"]["changed"] == 80
    assert comparison["temporal"]["candidate"]["evaluated_folds"] == 1
    with pytest.raises(FileExistsError):
        repair.check(root, run.name)


def test_failed_build_retains_partial_without_completion(tmp_path, monkeypatch):
    root = fixture_root(tmp_path)
    run = repair.inspect(root)

    def fail(*args):
        raise RuntimeError("simulated writer failure")

    monkeypatch.setattr(repair, "replace_lm_batch", fail)
    with pytest.raises(RuntimeError, match="simulated"):
        repair.build(root, run.name)
    assert (run / "trainval_features.partial.parquet").exists()
    assert not (run / "trainval_features.parquet").exists()
    assert not (run / "complete.json").exists()
    with pytest.raises(FileExistsError):
        repair.build(root, run.name)
