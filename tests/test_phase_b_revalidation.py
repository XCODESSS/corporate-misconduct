"""Offline revalidation preserves immutable input and cannot dispatch HTTP."""

import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location(
    "revalidation", SCRIPTS / "revalidate_phase_b_sources.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
r = module.recovery


def original(tmp_path):
    run = tmp_path / "original"
    run.mkdir()
    (run / "body.partial").write_bytes(b"<html><body>" + b"Filing document " * 20)
    request = {
        "request_id": "1",
        "url": "https://www.sec.gov/index.htm",
        "cik": "0000000001",
    }
    r.write(run / "input_binding.json", {"request_manifest": {"requests": [request]}})
    r.write(
        run / "source_metadata.json",
        [
            {
                **request,
                "attempt": 1,
                "status": 200,
                "complete": True,
                "source_file": "body.partial",
                "sha256": r.sha(run / "body.partial"),
                "headers": {"Content-Type": "text/html"},
                "usable": False,
            }
        ],
    )
    r.write(
        run / "complete.json",
        {
            "http_attempts": 1,
            "hashes": {p.name: r.sha(p) for p in run.iterdir() if p.is_file()},
        },
    )
    return run


def validate(url, body, headers):
    return {"complete": True, "document_type": r.content_check(url, body, headers)}


def test_offline_revalidation_no_transport_and_no_overwrite(tmp_path, monkeypatch):
    run = original(tmp_path)
    before = module.verify_original(run)

    def forbidden(*args):
        raise AssertionError("Network dispatch prohibited")

    monkeypatch.setattr(r, "supervised", forbidden)
    output = tmp_path / "revalidation"
    summary = module.revalidate(run, output, validator=validate)
    assert summary["usable_documents"] == summary["newly_usable"] == 1
    assert summary["network_requests"] == 0
    assert not summary["feasibility_validated"]
    assert before == module.verify_original(run)
    for name, expected in r.read(output / "complete.json")["hashes"].items():
        assert r.sha(output / name) == expected
    with pytest.raises(FileExistsError):
        module.revalidate(run, output, validator=validate)


def test_tampered_source_rejected_before_report(tmp_path):
    run = original(tmp_path)
    (run / "body.partial").write_bytes(b"tampered")
    with pytest.raises(ValueError, match="Original artifact changed"):
        module.revalidate(run, tmp_path / "new", validator=validate)
    assert not (tmp_path / "new").exists()


def test_output_cannot_be_inside_original(tmp_path):
    run = original(tmp_path)
    with pytest.raises(ValueError, match="outside original"):
        module.revalidate(run, run / "new", validator=validate)


def test_redirect_stays_unresolved(tmp_path):
    run = original(tmp_path)
    records = r.read(run / "source_metadata.json")
    records[0].update(status=301, validation_error="Redirect outside frozen scope")
    (run / "source_metadata.json").unlink()
    r.write(run / "source_metadata.json", records)
    completion = r.read(run / "complete.json")
    completion["hashes"]["source_metadata.json"] = r.sha(run / "source_metadata.json")
    (run / "complete.json").unlink()
    r.write(run / "complete.json", completion)
    summary = module.revalidate(
        run, tmp_path / "new", validator=lambda *args: pytest.fail("Redirect parsed")
    )
    assert summary["usable_documents"] == 0
    assert len(summary["remaining_failures"]) == 1
