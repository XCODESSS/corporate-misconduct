"""Simulated new-pass acquisition; no sockets, public requests or model fits."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import collect_phase_b_missing_sources as c  # noqa: E402


@pytest.fixture(scope="module")
def checked():
    if not (
        Path(__file__).resolve().parents[1] / "reports/prospective_feasibility"
    ).exists():
        pytest.skip("needs the local Phase B reports, which are not in Git")
    return c.preflight()


class Clock:
    value = 1000

    def now(self):
        return self.value

    def sleep(self, amount):
        self.value += amount


def validator(url, *args):
    return {
        "complete": True,
        "document_type": "xbrl" if url.endswith(".xml") else "pdf",
    }


def test_runtime_order_preserves_frozen_ids_and_all_slots(checked):
    runtime, sample = checked
    assert len(runtime["requests"]) == 16
    assert len(sample) == 30
    assert {r["request_id"] for r in runtime["requests"]} == {
        r["request_id"] for r in runtime["prepared_manifest"]["requests"]
    }
    assert [r["request_id"] for r in runtime["requests"][:3]] == runtime["access_gate"][
        "probe_request_ids"
    ]
    assert runtime["access_gate"]["types"] == ["pdf", "pdf", "xbrl"]
    assert runtime["budget"]["carryover_attempts"] == 0


@pytest.mark.parametrize(
    "target",
    [
        "https://www.sec.gov/files/litigation/admin/2019/34-84781.pdf",
        "https://www.sec.gov/files/litigation/admin/2018/34-84782.pdf",
        "https://www.sec.gov/files/litigation/complaints/2018/34-84781.pdf",
        "https://other.example/files/litigation/admin/2018/34-84781.pdf",
        "https://www.sec.gov/files/litigation/admin/2018/34-84781.pdf?next=other",
    ],
)
def test_pdf_migration_cannot_expand_document_scope(target):
    url = "https://www.sec.gov/litigation/admin/2018/34-84781.pdf"
    assert not c.canonical_litigation_redirect({"url": url}, url, target)


def test_frozen_16_requests_collect_without_duplicate_probes(tmp_path, checked):
    runtime, sample = checked
    calls, clock = [], Clock()

    def transport(url, body, metadata, agent, timeout):
        calls.append((url, clock.now()))
        assert (metadata.parent / f"{len(calls):03}-dispatch.json").exists()
        body.write_bytes(b"simulated source bytes")
        return {"status": 200, "complete": True}

    run = tmp_path / "new"
    result = c.launch(
        runtime,
        sample,
        run,
        "Research test@example.com",
        transport=transport,
        validator=validator,
        now=clock.now,
        sleep=clock.sleep,
    )
    assert result["access_gate"] == "passed"
    assert result["http_attempts"] == 16
    assert len({url for url, _ in calls}) == 16
    assert len(c.core.read(run / "event_ledger.json")) == 20
    assert len(c.core.read(run / "financial_coverage.json")) == 30
    assert all(b[1] - a[1] >= 1 for a, b in zip(calls, calls[1:]))
    assert c.core.read(run / "summary.json")["usable_documents"] == 16
    assert (
        c.core.sha(run / "collector_source/missing_collector.py")
        == runtime["controller_sha256"]
    )
    for name, expected in result["hashes"].items():
        assert c.core.sha(run / name) == expected
    with pytest.raises(FileExistsError):
        c.launch(runtime, sample, run, "Research test@example.com")


def test_admitted_hain_redirect_counts_as_separate_attempt(tmp_path, checked):
    runtime, sample = checked
    calls, clock = [], Clock()
    legacy = "https://www.sec.gov/litigation/admin/2018/34-84781.pdf"
    migrated = "https://www.sec.gov/files/litigation/admin/2018/34-84781.pdf"

    def transport(url, body, metadata, agent, timeout):
        calls.append(url)
        body.write_bytes(b"simulated response")
        if url == legacy:
            return {"status": 301, "complete": True, "headers": {"Location": migrated}}
        return {"status": 200, "complete": True}

    result = c.launch(
        runtime,
        sample,
        tmp_path / "run",
        "test@example.com",
        transport=transport,
        validator=validator,
        now=clock.now,
        sleep=clock.sleep,
    )
    assert result["http_attempts"] == 17
    assert calls.count(legacy) == calls.count(migrated) == 1
    assert result["access_gate"] == "passed"


def test_probe_redirect_stops_without_following_even_if_canonical(tmp_path, checked):
    runtime, sample = checked
    calls = []

    def transport(url, body, metadata, agent, timeout):
        calls.append(url)
        body.write_bytes(b"redirect")
        return {
            "status": 301,
            "complete": True,
            "headers": {"Location": url.replace("/files/litigation/", "/litigation/")},
        }

    result = c.launch(
        runtime,
        sample,
        tmp_path / "run",
        "test@example.com",
        transport=transport,
        validator=validator,
    )
    assert len(calls) == 1
    assert result["access_gate"] == "failed"
    assert result["stop_reason"] == "access_gate_failed"
