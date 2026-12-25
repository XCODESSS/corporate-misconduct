"""D-015 retrieval with a fake transport; sockets and subprocesses are blocked."""

import json
import socket
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import d015_retrieval as d  # noqa: E402

CIK = "0000000011"
MAIN = f"https://data.sec.gov/submissions/CIK{CIK}.json"
WINDOW = {"case_id": "C1", "cik": CIK, "start": "2004-12-31", "end": "2006-06-29"}


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("network or subprocess use in a test")

    monkeypatch.setattr(socket, "socket", blocked)
    monkeypatch.setattr(subprocess, "Popen", blocked)


class Clock:
    value = 1000.0

    def now(self):
        return self.value

    def sleep(self, amount):
        self.value += amount


class Transport:
    """Serve canned bodies by URL; anything else is a 404."""

    def __init__(self, bodies, clock=None, seconds=0, status=404):
        self.bodies, self.calls, self.status = bodies, [], status
        self.clock, self.seconds = clock, seconds

    def __call__(self, url, body, metadata, timeout):
        self.calls.append(url)
        if self.clock:
            self.clock.value += self.seconds
        if url not in self.bodies:
            return {"status": self.status, "headers": {}, "complete": True}
        body.write_bytes(self.bodies[url])
        return {"status": 200, "headers": {}, "complete": True}


def filing(number, filed, form, size=1000, document="a.htm"):
    return (f"0000000011-06-{number:06}", filed, form, document, size)


def table(*filings):
    names = ("accessionNumber", "filingDate", "form", "primaryDocument", "size")
    return {name: [f[i] for f in filings] for i, name in enumerate(names)}


def listing(*filings, files=(), cik=CIK):
    payload = {"cik": cik, "filings": {"recent": table(*filings), "files": list(files)}}
    return json.dumps(payload).encode()


def make_cases(base, count=1):
    rows = ["case_id,cik,filing_date,reporting_date"]
    rows += [f"C{i},{i * 11:010},30-06-2006,2005-12-31" for i in range(1, count + 1)]
    path = base / "cases.csv"
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return d.prepare(base, d.core.sha(path))


def run(path, transport, clock=None):
    clock = clock or Clock()
    return d.collect(path, transport=transport, now=clock.now, sleep=clock.sleep)


def plan(tmp_path, body, extra=None):
    path = make_cases(tmp_path)
    assert run(path, Transport({MAIN: body, **(extra or {})}))["failed"] == 0
    return json.loads(d.plan_documents(path, tmp_path).read_text())


def test_collect_refuses_without_execute_or_user_agent(tmp_path, monkeypatch, capsys):
    command = ["collect", "--manifest", str(make_cases(tmp_path))]
    monkeypatch.setenv(d.AGENT_VARIABLE, "Someone someone@example.com")
    with pytest.raises(SystemExit):
        d.main(command)
    assert "--execute" in capsys.readouterr().err
    for value in (None, "", "no contact"):
        if value is None:
            monkeypatch.delenv(d.AGENT_VARIABLE)
        else:
            monkeypatch.setenv(d.AGENT_VARIABLE, value)
        with pytest.raises(SystemExit):
            d.main([*command, "--execute"])
        assert d.AGENT_VARIABLE in capsys.readouterr().err


def test_window_is_inclusive_of_start_and_excludes_filing_date():
    row = {"case_id": "C1", "cik": CIK, "filing_date": "30-06-2006"}
    assert d.case_window({**row, "reporting_date": "2005-12-31"}) == WINDOW
    assert d.case_window({**row, "reporting_date": "2004-02-29"})["start"] == (
        "2003-02-28"
    )
    dates = ["2004-12-30", "2004-12-31", "2006-06-29", "2006-06-30"]
    rows = d.listing_rows(table(*(filing(i, x, "8-K") for i, x in enumerate(dates))))
    kept = [f["filingDate"] for f in d.select_filings(rows, WINDOW)]
    assert kept == ["2006-06-29", "2004-12-31"]


def test_nothing_from_2019_can_be_planned_or_loaded(tmp_path):
    late = {**WINDOW, "start": "2018-01-01", "end": "2019-06-30"}
    rows = d.listing_rows(
        table(filing(1, "2018-12-31", "8-K"), filing(2, "2019-01-01", "8-K"))
    )
    kept = d.select_filings(rows, late)
    assert [f["filingDate"] for f in kept] == ["2018-12-31"]
    manifest = {
        "stage": "documents",
        "limits": d.LIMITS["documents"],
        "requests": [d.document_request(CIK, rows[1])],
    }
    with pytest.raises(ValueError, match="2019"):
        d.save_manifest(tmp_path, manifest)
        d.load_manifest(next(tmp_path.glob("documents-*/request_manifest.json")))


@pytest.mark.parametrize(
    ("form", "rank"),
    [
        ("NT 10-K", 0),
        ("NT 10-Q/A", 0),
        ("NTN 10K", 0),
        ("8-K", 1),
        ("8-K/A", 1),
        ("10-K/A", 2),
        ("10-KSB/A", 2),
        ("10-K405/A", 2),
        ("10-Q/A", 2),
        ("10-Q", 3),
        ("10QSB", 3),
        ("10-K", None),
        ("4", None),
        ("NT 11-K", None),
        ("S-8", None),
    ],
)
def test_form_filter(form, rank):
    assert d.form_rank(form) == rank


def test_priority_cap_and_omissions(tmp_path, monkeypatch):
    monkeypatch.setattr(d, "PER_CASE_CAP", 4)
    manifest = plan(
        tmp_path,
        listing(
            filing(1, "2006-05-15", "10-Q"),
            filing(2, "2006-05-01", "10-K/A"),
            filing(3, "2006-01-01", "8-K"),
            filing(4, "2006-04-01", "8-K/A"),
            filing(5, "2006-03-16", "NT 10-K"),
            filing(6, "2006-03-16", "10-K"),
        ),
    )
    assert [r["form"] for r in manifest["requests"]] == [
        "NT 10-K",
        "8-K/A",
        "8-K",
        "10-K/A",
    ]
    case = manifest["cases"][0]
    assert case["matched"] == 5
    assert case["omitted_accessions"] == ["0000000011-06-000001"]
    assert not case["can_support_none_found"]


def test_oversized_submission_uses_primary_page_or_is_omitted(tmp_path):
    big = d.core.MAX_BYTES + 1
    manifest = plan(
        tmp_path,
        listing(
            filing(1, "2006-02-01", "8-K", big),
            filing(2, "2006-01-01", "8-K", big, "a.txt"),
        ),
    )
    assert [r["kind"] for r in manifest["requests"]] == ["primary_document"]
    assert manifest["cases"][0]["omitted_accessions"] == ["0000000011-06-000002"]


def test_only_overlapping_shards_are_fetched_and_used(tmp_path):
    def shard(number, start, end):
        name = f"CIK{CIK}-submissions-{number:03}.json"
        return {"name": name, "filingFrom": start, "filingTo": end}

    files = [
        shard(1, "2006-06-29", "2010-01-01"),
        shard(2, "2000-01-01", "2004-12-31"),
        shard(3, "1996-01-01", "2004-12-30"),
    ]
    old = json.dumps(table(filing(9, "2005-06-01", "8-K"))).encode()
    urls = [f"https://data.sec.gov/submissions/{f['name']}" for f in files]
    path = make_cases(tmp_path)
    transport = Transport({MAIN: listing(files=files), urls[0]: old, urls[1]: old})
    assert run(path, transport)["stop"] == "complete"
    assert transport.calls == [MAIN, urls[0], urls[1]]
    manifest = json.loads(d.plan_documents(path, tmp_path).read_text())
    assert [r["accession"] for r in manifest["requests"]] == ["0000000011-06-000009"]


def test_foreign_shard_name_is_rejected(tmp_path):
    bad = {"name": "../x.json", "filingFrom": "2005-01-01", "filingTo": "2006-01-01"}
    assert run(make_cases(tmp_path), Transport({MAIN: listing(files=[bad])})) == {
        "stop": "complete",
        "attempts_used": 1,
        "saved": 0,
        "failed": 1,
    }


def test_hashes_are_verified(tmp_path):
    with pytest.raises(ValueError, match="case list"):
        make_cases(tmp_path)
        d.prepare(tmp_path, "0" * 64)
    path = make_cases(tmp_path)
    run(path, Transport({MAIN: listing()}))
    saved = path.parent / "sources/0001.bin"
    saved.write_bytes(saved.read_bytes() + b" ")
    with pytest.raises(ValueError, match="Saved file"):
        run(path, Transport({}))
    with pytest.raises(ValueError, match="Saved file"):
        d.plan_documents(path, tmp_path)
    path.write_text(path.read_text().replace("2006-06-29", "2006-06-30"))
    with pytest.raises(ValueError, match="digest"):
        run(path, Transport({}))


def cik_bodies(count):
    ciks = [f"{i * 11:010}" for i in range(1, count + 1)]
    return {
        f"https://data.sec.gov/submissions/CIK{cik}.json": listing(cik=cik)
        for cik in ciks
    }


def test_attempt_cap_persists_and_resume_does_not_refetch(tmp_path, monkeypatch):
    limits = {"max_attempts": 3, "max_seconds": 1800}
    monkeypatch.setitem(d.LIMITS, "listings", limits)
    bodies = cik_bodies(5)
    path = make_cases(tmp_path, 5)
    first = Transport(bodies)
    clock = Clock()
    assert run(path, first, clock)["stop"] == "attempt_cap"
    assert len(first.calls) == 3 and clock.value >= 1002
    again = Transport(bodies)
    assert run(path, again)["stop"] == "attempt_cap"
    assert again.calls == []
    with pytest.raises(ValueError, match="not fully attempted"):
        d.plan_documents(path, tmp_path)


def test_time_cap_stops_then_resume_fetches_only_the_rest(tmp_path, monkeypatch):
    limits = {"max_attempts": 200, "max_seconds": 50}
    monkeypatch.setitem(d.LIMITS, "listings", limits)
    bodies = cik_bodies(3)
    path = make_cases(tmp_path, 3)
    clock = Clock()
    first = Transport(bodies, clock, seconds=30)
    assert run(path, first, clock)["stop"] == "time_cap"
    second = Transport(bodies)
    assert run(path, second)["stop"] == "complete"
    assert first.calls + second.calls == list(bodies)


def test_refusal_and_repeated_failures_stop_the_run(tmp_path):
    path = make_cases(tmp_path, 6)
    assert run(path, Transport({}, status=403))["stop"] == "access_refused"
    transport = Transport({})
    assert run(path, transport)["stop"] == "consecutive_failures"
    assert len(transport.calls) == 3
    # The untried companies come before the failed ones on the next launch.
    transport = Transport(cik_bodies(6))
    assert run(path, transport)["saved"] == 6
    assert transport.calls[:2] == list(cik_bodies(6))[4:]


def test_document_collection_checks_the_submission_header(tmp_path):
    path = make_cases(tmp_path)
    body = listing(filing(1, "2006-02-01", "8-K"), filing(2, "2006-01-01", "8-K"))
    run(path, Transport({MAIN: body}))
    documents = d.plan_documents(path, tmp_path)
    urls = [r["url"] for r in json.loads(documents.read_text())["requests"]]
    good = b"<SEC-DOCUMENT>0000000011-06-000001.txt"
    result = run(documents, Transport({urls[0]: good, urls[1]: b"an error page"}))
    assert (result["saved"], result["failed"]) == (1, 1)


def test_url_scope():
    assert d.allowed_url(MAIN)
    for url in (
        MAIN.replace("https", "http"),
        MAIN + "?x=1",
        "https://data.sec.gov.example.com/submissions/CIK0000000011.json",
        "https://www.sec.gov/cgi-bin/browse-edgar",
    ):
        assert not d.allowed_url(url)
