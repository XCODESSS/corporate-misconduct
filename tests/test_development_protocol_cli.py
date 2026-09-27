import json
from pathlib import Path

import pandas as pd
import pytest
from scripts import audit_development_protocol as cli


def install_fixture(root):
    frame = pd.DataFrame(
        {
            "cik": ["1", "2"],
            "filing_type": ["10-K", "10-K"],
            "filing_date": ["01-03-2015", "01-03-2016"],
            "reporting_date": ["31-12-2014", "31-12-2015"],
            "filing_year": [2015, 2016],
            "reporting_year": [2014, 2015],
            "fraudulent": [0, 1],
            "mda_text_available": [1, 1],
            "f": [0.1, 0.2],
            "mda": ["must not load text", "must not load text"],
        }
    )
    for relative in cli.TRACKED_INPUTS:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("fixture provenance", encoding="utf-8")
    frame.to_parquet(root / cli.DEVELOPMENT)
    (root / cli.LM_SOURCE).write_text(
        "CIK,FILING_DATE\n1,20140301\n2,20150301\n", encoding="utf-8"
    )


def test_projection_fingerprints_and_no_overwrite(tmp_path, monkeypatch):
    install_fixture(tmp_path)
    monkeypatch.setattr(cli, "FEATURES", ["f"])
    real_read = pd.read_parquet
    reads = []

    def checked_read(path, *, columns):
        reads.append(Path(path).relative_to(tmp_path).as_posix())
        assert "mda" not in columns
        return real_read(path, columns=columns)

    monkeypatch.setattr(cli.pd, "read_parquet", checked_read)
    report = cli.build_report(tmp_path)
    assert reads == [cli.DEVELOPMENT]
    assert report["training_authorized"] is False
    assert report["quality"]["rows"] == 2
    assert "no_eligible_folds" in report["blocking_findings"]
    saved = cli.write_report(report, tmp_path / "out")
    assert json.loads(saved.read_text())["fingerprints"] == report["fingerprints"]
    with pytest.raises(FileExistsError):
        cli.write_report(report, tmp_path / "out")
    (tmp_path / "docs/development_protocol.md").write_text("changed")
    assert cli.build_report(tmp_path)["digest"] != report["digest"]


def test_input_change_during_audit_rejected(tmp_path, monkeypatch):
    install_fixture(tmp_path)
    monkeypatch.setattr(cli, "FEATURES", ["f"])
    real_audit = cli.audit_lm_source

    def mutate(frame, source):
        result = real_audit(frame, source)
        with source.open("a") as stream:
            stream.write("3,20140101\n")
        return result

    monkeypatch.setattr(cli, "audit_lm_source", mutate)
    with pytest.raises(RuntimeError, match="changed during audit"):
        cli.build_report(tmp_path)


def test_digest_tampering_is_rejected(tmp_path):
    from src.utils.fingerprints import sha256_json

    report = {"training_authorized": False}
    report["digest"] = sha256_json(report)
    report["training_authorized"] = True
    with pytest.raises(ValueError, match="digest mismatch"):
        cli.write_report(report, tmp_path / "out")
