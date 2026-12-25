"""Offline transport/controller checks; no SEC requests or dataset features."""

import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/recover_phase_b_sources.py"
spec = importlib.util.spec_from_file_location("recovery", SCRIPT)
recovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recovery)


class Clock:
    def __init__(self):
        self.value = 1000

    def now(self):
        return self.value

    def sleep(self, seconds):
        self.value += seconds


def inputs():
    requests = [
        {
            "request_id": str(i),
            "cik": f"{i:010}",
            "url": f"https://www.sec.gov/files/doc{i}.htm",
        }
        for i in range(5)
    ]
    sample = [
        {
            "cik": f"{i:010}",
            "kind": "positive" if i < 3 else "background",
            "key": str(i),
            "accession": str(i),
            "filing_date": "2012-01-01",
        }
        for i in range(5)
    ]
    return {
        "requests": requests,
        "scope": {"quarantined_event_ciks": []},
        "review_subset_ciks": ["0000000000"],
    }, sample


def fake_transport(clock, calls, results=None):
    def transport(url, body, metadata, agent, timeout):
        calls.append((url, clock.now(), timeout))
        body.write_bytes(b"raw original response")
        if results:
            return results[len(calls) - 1]
        return {"status": 200, "complete": True, "headers": {}}

    return transport


def valid(*args):
    return {"complete": True, "document_type": "html"}


def execute(tmp_path, results=None, validator=valid):
    manifest, sample = inputs()
    clock, calls = Clock(), []
    run = tmp_path / "new"
    result = recovery.collect(
        manifest,
        sample,
        run,
        "Research test@example.com",
        transport=fake_transport(clock, calls, results),
        validator=validator,
        now=clock.now,
        sleep=clock.sleep,
    )
    return result, calls, run


def test_full_queue_probe_reuse_spacing_hashes_and_slots(tmp_path):
    result, calls, run = execute(tmp_path)
    assert result["access_gate"] == "passed"
    assert result["http_attempts"] == 5
    assert len({c[0] for c in calls}) == 5
    assert all(b[1] - a[1] >= 1 for a, b in zip(calls, calls[1:]))
    assert len(recovery.read(run / "financial_coverage.json")) == 5
    assert len(recovery.read(run / "event_ledger.json")) == 3
    assert not result["feasibility_validated"]
    for name, expected in result["hashes"].items():
        assert recovery.sha(run / name) == expected
    with pytest.raises(FileExistsError):
        recovery.collect(*inputs(), run, "Research test@example.com")


@pytest.mark.parametrize(
    "response",
    [
        {"status": 403, "complete": True, "headers": {}},
        {"status": 302, "complete": True, "headers": {"Location": "/files/doc1.htm"}},
        {"status": 200, "complete": False, "error": "oversized"},
        {"complete": False, "error": "timeout"},
    ],
)
def test_probe_failure_closes_and_preserves_response(tmp_path, response):
    result, calls, run = execute(tmp_path, [response])
    assert result["access_gate"] == "failed"
    assert result["stop_reason"] == "access_gate_failed"
    assert len(calls) == 1
    assert (run / "sources/001-body.partial").read_bytes() == b"raw original response"


def test_content_failure_stops_gate(tmp_path):
    result, calls, _ = execute(
        tmp_path, validator=lambda *args: {"complete": False, "error": "Invalid XML"}
    )
    assert len(calls) == 1
    assert result["access_gate"] == "failed"


def test_parent_kills_stalled_worker(tmp_path):
    result = recovery.supervise_command(
        [sys.executable, "-c", "import time; time.sleep(30)"],
        tmp_path / "result.json",
        0.1,
    )
    assert result["error"] == "Parent supervisor timeout"


def test_deadline_stops_dispatch_and_clips_timeout(tmp_path):
    manifest, sample = inputs()
    clock, calls = Clock(), []
    base = fake_transport(clock, calls)

    def slow(*args):
        result = base(*args)
        clock.value += 104
        return result

    result = recovery.collect(
        manifest,
        sample,
        tmp_path / "run",
        "test@example.com",
        transport=slow,
        validator=valid,
        now=clock.now,
        sleep=clock.sleep,
    )
    assert len(calls) == 2
    assert calls[1][2] <= 1
    assert result["access_gate"] == "failed"


def test_reservation_survives_interruption(tmp_path):
    def interrupted(url, body, metadata, agent, timeout):
        assert (metadata.parent / "001-dispatch.json").exists()
        raise KeyboardInterrupt

    manifest, sample = inputs()
    run = tmp_path / "run"
    result = recovery.collect(
        manifest, sample, run, "test@example.com", transport=interrupted
    )
    assert result["http_attempts"] == 1
    assert result["stop_reason"] == "interrupted_closed_no_resume"
    assert not recovery.read(run / "attempts/001-outcome.json")["complete"]


def test_budget_stops_at_120(tmp_path):
    manifest, sample = inputs()
    manifest["requests"] = [manifest["requests"][i % 5] for i in range(130)]
    clock, calls = Clock(), []
    result = recovery.collect(
        manifest,
        sample,
        tmp_path / "run",
        "test@example.com",
        transport=fake_transport(clock, calls),
        validator=valid,
        now=clock.now,
        sleep=clock.sleep,
    )
    assert len(calls) == result["http_attempts"] == 120
    assert result["stop_reason"] == "deadline_or_budget_exhausted"


def test_redirect_scope_and_accounting(tmp_path):
    results = [{"status": 200, "complete": True}] * 3 + [
        {
            "status": 302,
            "complete": True,
            "headers": {"Location": "https://evil.example/doc"},
        },
        {"status": 200, "complete": True},
    ]
    result, calls, run = execute(tmp_path, results)
    assert len(calls) == 5
    documents = recovery.read(run / "source_metadata.json")
    assert "Redirect outside" in documents[3]["validation_error"]
    assert result["access_gate"] == "passed"


def test_content_checks_real_parsers(tmp_path):
    body = tmp_path / "body"
    body.write_bytes(
        b'<xbrl xmlns="http://www.xbrl.org/2003/instance"><context id="c"/></xbrl>'
    )
    assert (
        recovery.content_check(
            "https://www.sec.gov/x.xml", body, {"Content-Type": "text/xml"}
        )
        == "xbrl"
    )
    body.write_bytes(b"<html><body>Access Denied</body></html>")
    with pytest.raises(ValueError, match="Access-denial"):
        recovery.content_check(
            "https://www.sec.gov/x.htm", body, {"Content-Type": "text/html"}
        )
    body.write_bytes(b"%PDF-invalid")
    with pytest.raises(Exception):
        recovery.content_check(
            "https://www.sec.gov/x.pdf", body, {"Content-Type": "application/pdf"}
        )


def test_real_frozen_preflight_and_tamper(tmp_path):
    if not (
        Path(__file__).resolve().parents[1] / "reports/prospective_feasibility"
    ).exists():
        pytest.skip("needs the local Phase B reports, which are not in Git")
    manifest, sample = recovery.preflight()
    assert len(manifest["requests"]) == 50
    assert len(sample) == 30
    base = tmp_path / "bound"
    base.mkdir()
    recovery.write(base / "item.json", {"a": 1})
    recovery.write(base / "complete.json", {"hashes": {"item.json": "wrong"}})
    with pytest.raises(ValueError, match="hash mismatch"):
        recovery.verify_manifest(base, 1)


@pytest.mark.parametrize(
    "url",
    [
        "http://www.sec.gov/a",
        "https://user@www.sec.gov/a",
        "https://www.sec.gov:444/a",
        "https://evil.example/a",
    ],
)
def test_url_boundary(url):
    assert not recovery.allowed_url(url)


class Response:
    code = 200

    def __init__(self, chunks, headers=None):
        self.chunks = iter(chunks)
        self.headers = headers or {"Content-Type": "text/html"}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self, size):
        return next(self.chunks, b"")


@pytest.mark.parametrize(
    "kind", ["complete", "overflow", "length", "encoding", "connection"]
)
def test_worker_streaming_without_sockets(tmp_path, monkeypatch, kind):
    dispatched = []
    response = Response([b"original body"])
    if kind == "overflow":
        monkeypatch.setattr(recovery, "MAX_BYTES", 5)
    if kind == "length":
        response.headers["Content-Length"] = "100"
    if kind == "encoding":
        response.headers["Content-Encoding"] = "gzip"

    class Opener:
        def open(self, request, timeout):
            dispatched.append(request)
            if kind == "connection":
                raise OSError("simulated connection failure")
            assert request.headers["Accept-encoding"] == "identity"
            return response

    monkeypatch.setattr(recovery.urllib.request, "build_opener", lambda *args: Opener())
    body, meta = tmp_path / "body.partial", tmp_path / "result.json"
    recovery.http_worker(
        "https://www.sec.gov/files/a.htm", body, meta, "test@example.com"
    )
    assert len(dispatched) == 1
    result = recovery.read(meta)
    assert result["complete"] == (kind == "complete")
    if kind == "overflow":
        assert body.read_bytes() == b"origi"
    if kind != "connection":
        assert meta.with_suffix(".headers.json").exists()


def test_main_deadline_stops_remaining_queue(tmp_path):
    manifest, sample = inputs()
    clock, calls = Clock(), []
    base = fake_transport(clock, calls)

    def stalled(*args):
        result = base(*args)
        if len(calls) == 4:
            clock.value += 7200
        return result

    result = recovery.collect(
        manifest,
        sample,
        tmp_path / "run",
        "test@example.com",
        transport=stalled,
        validator=valid,
        now=clock.now,
        sleep=clock.sleep,
    )
    assert len(calls) == 4
    assert result["access_gate"] == "passed"
    assert result["stop_reason"] == "deadline_or_budget_exhausted"


def test_admitted_redirect_counted_separately(tmp_path):
    manifest, sample = inputs()
    target = manifest["requests"][4]
    target["cik"] = manifest["requests"][3]["cik"]
    results = [{"status": 200, "complete": True}] * 3 + [
        {"status": 302, "complete": True, "headers": {"Location": target["url"]}},
        {"status": 200, "complete": True},
        {"status": 200, "complete": True},
    ]
    clock, calls = Clock(), []
    result = recovery.collect(
        manifest,
        sample,
        tmp_path / "run",
        "test@example.com",
        transport=fake_transport(clock, calls, results),
        validator=valid,
        now=clock.now,
        sleep=clock.sleep,
    )
    assert len(calls) == result["http_attempts"] == 6


def test_supervised_content_parser_subprocess(tmp_path):
    run = tmp_path / "run"
    (run / "attempts").mkdir(parents=True)
    body = tmp_path / "body"
    body.write_bytes(b"<html><body>" + b"Document text " * 20 + b"</body></html>")
    recovery.write(
        run / "attempts/001-outcome.json", {"headers": {"Content-Type": "text/html"}}
    )
    result = recovery.validated_content("https://www.sec.gov/a.htm", body, run, 1, 5)
    assert result == {"complete": True, "document_type": "html"}


def test_html_optional_end_tags_are_accepted(tmp_path):
    body = tmp_path / "index.htm"
    body.write_bytes(
        b"<!DOCTYPE HTML><html><head><title>EDGAR Filing Documents</title>"
        b"</head><body><div>" + b"Filing accession and document table " * 10
    )
    assert (
        recovery.content_check(
            "https://www.sec.gov/index.htm", body, {"Content-Type": "text/html"}
        )
        == "html"
    )


@pytest.mark.parametrize(
    "data,media",
    [
        (b"<html><body>Access denied" + b" filler " * 30, "text/html"),
        (b"<html><body><script>" + b"javascript " * 30, "text/html"),
        (b"<htmlish><body>" + b"visible text " * 30, "text/html"),
        (b"<html><body>" + b"visible text " * 30, "text/plain"),
    ],
)
def test_relaxed_html_preserves_content_gates(tmp_path, data, media):
    body = tmp_path / "body"
    body.write_bytes(data)
    with pytest.raises(ValueError):
        recovery.content_check(
            "https://www.sec.gov/index.htm", body, {"Content-Type": media}
        )
