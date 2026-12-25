"""Frozen Phase B acquisition. Preflight is offline; collect is user-launched.

No automatic event adjudication, label changes, or source expansion. Each HTTP
attempt runs in a disposable subprocess so the parent enforces wall deadlines.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
DIGEST = "2ec64e6f38ad8d0cce94cec1310ac7503b3690e63b06d36380ab53028799ad2b"
PREP = Path("reports/prospective_feasibility") / f"recovery-preflight-{DIGEST}"
MAX_BYTES = 8 * 1024 * 1024
PARSER = "recovery-content-v2"


class DocumentHTML(HTMLParser):
    """Accept optional HTML end tags; inspect parsed structure and visible text."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags = set()
        self.text = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        self.tags.add(tag)
        if tag in {"script", "style"}:
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.text.append(data)


def utc(timestamp=None):
    return datetime.fromtimestamp(
        time.time() if timestamp is None else timestamp, timezone.utc
    ).isoformat()


def sha(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            result.update(chunk)
    return result.hexdigest()


def write(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def safe_path(base, relative):
    path = (base / relative).resolve()
    if not path.is_relative_to(base.resolve()):
        raise ValueError("Artifact path escapes its bound directory")
    return path


def verify_manifest(base, expected_count):
    manifest = read(base / "complete.json")
    if len(manifest["hashes"]) != expected_count:
        raise ValueError("Unexpected artifact count")
    for name, expected in manifest["hashes"].items():
        if sha(safe_path(base, name)) != expected:
            raise ValueError(f"Artifact hash mismatch: {name}")
    return manifest


def allowed_url(url):
    parts = urlsplit(url)
    return (
        parts.scheme == "https"
        and parts.hostname == "www.sec.gov"
        and parts.port in (None, 443)
        and not parts.username
        and not parts.password
        and not parts.query
        and not parts.fragment
    )


def preflight(root=ROOT):
    import pypdf  # noqa: F401 -- PDF parsing dependency, checked before dispatch

    prep = root / PREP
    complete = verify_manifest(prep, 4)
    manifest = read(prep / "request_manifest.json")
    content = {key: value for key, value in manifest.items() if key != "digest"}
    actual = hashlib.sha256(
        json.dumps(content, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    if actual != DIGEST or complete["digest"] != DIGEST:
        raise ValueError("Preparation digest mismatch")
    sample_dir = (
        root
        / "reports/prospective_feasibility"
        / ("sampling-" + manifest["sample_digest"])
    )
    prior = safe_path(root, manifest["prior_run"])
    for path, expected in (
        (sample_dir / "complete.json", manifest["sample_completion_sha256"]),
        (prior / "complete.json", manifest["prior_completion_sha256"]),
        (sample_dir / "sample.csv", manifest["sample_sha256"]),
    ):
        if sha(path) != expected:
            raise ValueError(f"Binding hash mismatch: {path.name}")
    verify_manifest(sample_dir, 6)
    verify_manifest(prior, 48)
    binding = read(prep / "sample_binding.json")
    if binding["sample_completion"] != read(sample_dir / "complete.json"):
        raise ValueError("Sample completion binding differs")
    if binding["prior_completion_sha256"] != manifest["prior_completion_sha256"]:
        raise ValueError("Prior completion binding differs")
    with (sample_dir / "sample.csv").open(encoding="utf-8", newline="") as stream:
        sample = list(csv.DictReader(stream))
    selected = {row["cik"]: row for row in sample}
    requests = manifest["requests"]
    if len(sample) != 30 or len(selected) != 30 or len(requests) != 50:
        raise ValueError("Frozen sample/queue counts differ")
    if len({r["url"] for r in requests}) != 50:
        raise ValueError("Duplicate URLs")
    if len({r["request_id"] for r in requests}) != 50:
        raise ValueError("Duplicate request IDs")
    probes = manifest["access_gate"]["probe_request_order"]
    if [r["request_id"] for r in requests[:3]] != probes:
        raise ValueError("Probe order mismatch")
    if [r["initial_probe"] for r in requests] != [True] * 3 + [False] * 47:
        raise ValueError("Probe membership mismatch")
    for request in requests:
        if not allowed_url(request["url"]) or request["cik"] not in selected:
            raise ValueError("Queue scope violation")
        if request["cik"] in manifest["scope"]["quarantined_event_ciks"]:
            row = selected[request["cik"]]
            parts = urlsplit(request["url"])
            if (
                row["filing_date"] >= "2019-01-01"
                or f"/{row['accession']}/" not in parts.path
                or not parts.path.endswith("-index.htm")
            ):
                raise ValueError("Quarantined event request")
    with (prep / "request_queue.csv").open(encoding="utf-8", newline="") as stream:
        queue = list(csv.DictReader(stream))
    if [(r["request_id"], r["cik"], r["url"]) for r in queue] != [
        (r["request_id"], r["cik"], r["url"]) for r in requests
    ]:
        raise ValueError("CSV queue differs from manifest")
    return manifest, sample


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def http_worker(url, body, metadata, user_agent):
    """Exactly one dispatch; redirects and errors remain response objects."""
    result = {"url": url, "retrieved_at": utc(), "complete": False}
    try:
        if not allowed_url(url):
            raise ValueError("HTTP worker URL outside official SEC scope")
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), NoRedirect()
        )
        request = urllib.request.Request(
            url, headers={"User-Agent": user_agent, "Accept-Encoding": "identity"}
        )
        try:
            response = opener.open(request, timeout=30)
        except urllib.error.HTTPError as error:
            response = error
        with response, body.open("xb") as stream:
            result.update(status=response.code, headers=dict(response.headers.items()))
            # Persist headers even if a later body read stalls.
            write(metadata.with_suffix(".headers.json"), result)
            size = 0
            while True:
                chunk = response.read(min(65536, MAX_BYTES - size + 1))
                if not chunk:
                    break
                if size + len(chunk) > MAX_BYTES:
                    stream.write(chunk[: MAX_BYTES - size])
                    raise ValueError("Document exceeds 8 MiB decoded-byte cap")
                stream.write(chunk)
                stream.flush()
                size += len(chunk)
            length = response.headers.get("Content-Length")
            if length is not None and int(length) != size:
                raise ValueError("Incomplete/mismatched Content-Length")
            encoding = response.headers.get("Content-Encoding", "identity").lower()
            if encoding not in ("", "identity"):
                raise ValueError("Unexpected encoded response; identity required")
            result["complete"] = True
    except Exception as error:
        result["error"] = f"{type(error).__name__}: {error}"
    write(metadata, result)


def supervised(url, body, metadata, user_agent, timeout):
    command = [
        sys.executable,
        str(Path(__file__).resolve()),
        "_http",
        url,
        str(body),
        str(metadata),
        user_agent,
    ]
    return supervise_command(command, metadata, timeout)


def supervise_command(command, metadata, timeout):
    process = subprocess.Popen(
        command,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        headers = metadata.with_suffix(".headers.json")
        result = read(headers) if headers.exists() else {}
        result.update(complete=False, error="Parent supervisor timeout")
        return result
    except BaseException:
        process.kill()
        process.wait()
        raise
    if not metadata.exists():
        return {"complete": False, "error": f"Worker exit {process.returncode}"}
    return read(metadata)


def content_check(url, body, headers):
    """Transport/content validation only; publication and issuer remain unverified."""
    data = body.read_bytes()
    media = next((v for k, v in headers.items() if k.lower() == "content-type"), "")
    lower = data[:65536].lower()
    if any(
        marker in lower
        for marker in (
            b"request rate threshold exceeded",
            b"your request originates from an undeclared",
            b"access denied",
            b"automated tool",
        )
    ):
        raise ValueError("Access-denial content")
    if urlsplit(url).path.lower().endswith(".pdf"):
        from pypdf import PdfReader

        if "pdf" not in media.lower() or not data.startswith(b"%PDF-"):
            raise ValueError("PDF type/signature mismatch")
        pdf = PdfReader(io.BytesIO(data), strict=True)
        if not pdf.pages or not any(
            (page.extract_text() or "").strip() for page in pdf.pages
        ):
            raise ValueError("PDF has no usable text")
        return "pdf"
    if urlsplit(url).path.lower().endswith(".xml"):
        if (
            "xml" not in media.lower()
            or b"<!doctype" in data.lower()
            or b"<!entity" in data.lower()
        ):
            raise ValueError("XML type or entity declaration rejected")
        document = ET.fromstring(data)
        if document.tag != "{http://www.xbrl.org/2003/instance}xbrl":
            raise ValueError("Not an XBRL instance")
        if not document.findall("{http://www.xbrl.org/2003/instance}context"):
            raise ValueError("XBRL lacks contexts")
        return "xbrl"
    html = DocumentHTML()
    html.feed(data.decode("utf-8", errors="replace"))
    html.close()
    if "html" not in media.lower() or not {"html", "body"} <= html.tags:
        raise ValueError("HTML type/content mismatch")
    text = " ".join(" ".join(html.text).split())
    if len(text) < 100:
        raise ValueError("HTML lacks usable text")
    return "html"


def validated_content(url, body, run, number, timeout):
    """Bound parsers too; a malformed PDF cannot stall the collection window."""
    metadata = run / "attempts" / f"{number:03}-parse.json"
    command = [
        sys.executable,
        str(Path(__file__).resolve()),
        "_parse",
        url,
        str(body),
        str(run / "attempts" / f"{number:03}-outcome.json"),
        str(metadata),
    ]
    return supervise_command(command, metadata, timeout)


def collect(
    manifest,
    sample,
    run,
    user_agent,
    *,
    transport=supervised,
    validator=validated_content,
    now=time.time,
    sleep=time.sleep,
    redirect_policy=None,
    source_snapshots=None,
):
    run.mkdir(parents=True, exist_ok=False)
    (run / "sources").mkdir()
    (run / "attempts").mkdir()
    started = now()
    deadline = started + 7200
    write(
        run / "input_binding.json",
        {
            "request_manifest": manifest,
            "sample": sample,
            "started_at": utc(started),
            "deadline": utc(deadline),
            "max_http_attempts": 120,
            "user_agent": user_agent,
            "collector_sha256": sha(Path(__file__).resolve()),
            "parser_version": PARSER,
            "source_expansion": "disabled; frozen queue only",
        },
    )
    if source_snapshots:
        source_directory = run / "collector_source"
        source_directory.mkdir()
        for name, data in source_snapshots.items():
            with safe_path(source_directory, name).open("xb") as stream:
                stream.write(data)
    outcomes = []
    documents = []
    last_dispatch = None
    gate = "pending"
    stop = "queue_exhausted"
    queued_urls = {r["url"] for r in manifest["requests"]}
    try:
        for index, request in enumerate(manifest["requests"]):
            if index == 3:
                gate = "passed"
            url = request["url"]
            for redirect in range(4):
                limit = min(deadline, started + 105) if index < 3 else deadline
                if last_dispatch is not None:
                    sleep(max(0, 1 - (now() - last_dispatch)))
                if now() >= limit or len(outcomes) >= 120:
                    stop = "deadline_or_budget_exhausted"
                    raise StopIteration
                number = len(outcomes) + 1
                dispatch = {
                    "attempt": number,
                    "request_id": request["request_id"],
                    "cik": request["cik"],
                    "url": url,
                    "redirect": redirect,
                    "dispatched_at": utc(now()),
                }
                write(run / "attempts" / f"{number:03}-dispatch.json", dispatch)
                outcomes.append(
                    dict(dispatch, complete=False, error="Interrupted reservation")
                )
                last_dispatch = now()
                body = run / "sources" / f"{number:03}-body.partial"
                metadata = run / "attempts" / f"{number:03}-transport.json"
                result = transport(
                    url, body, metadata, user_agent, min(35, limit - now())
                )
                outcome = dict(
                    dispatch, **{k: v for k, v in result.items() if k not in dispatch}
                )
                outcome.update(
                    finished_at=utc(now()),
                    parser_version=PARSER,
                    source_publication_precision="unverified",
                )
                if body.exists():
                    outcome.update(
                        bytes=body.stat().st_size,
                        sha256=sha(body),
                        source_file=body.relative_to(run).as_posix(),
                    )
                write(run / "attempts" / f"{number:03}-outcome.json", outcome)
                outcomes[-1] = outcome
                print(
                    f"Attempt {number}/120: CIK {request['cik']} "
                    f"HTTP {result.get('status', 'error')}",
                    flush=True,
                )
                status = result.get("status")
                if now() >= limit or not result.get("complete"):
                    outcome["validation_error"] = result.get(
                        "error", "Deadline reached"
                    )
                elif status == 200:
                    parsed = validator(url, body, run, number, min(35, limit - now()))
                    if parsed.get("complete") and now() < limit:
                        final = body.with_suffix(".bin")
                        # Exclusive publish, then discard only this run's partial name.
                        os.link(body, final)
                        body.unlink()
                        outcome.update(
                            source_file=final.relative_to(run).as_posix(),
                            document_type=parsed["document_type"],
                            usable=True,
                        )
                    else:
                        outcome["validation_error"] = parsed.get(
                            "error", "Parse deadline"
                        )
                elif status in (301, 302, 303, 307, 308):
                    headers = result.get("headers", {})
                    location = next(
                        (v for k, v in headers.items() if k.lower() == "location"), ""
                    )
                    target = urljoin(url, location)
                    # Only exact pre-admitted URLs for this CIK may be redirect targets.
                    same_scope = any(
                        r["url"] == target and r["cik"] == request["cik"]
                        for r in manifest["requests"]
                    )
                    scoped_redirect = (target in queued_urls and same_scope) or (
                        redirect_policy is not None
                        and redirect_policy(request, url, target)
                    )
                    if (
                        index < 3
                        or redirect == 3
                        or not allowed_url(target)
                        or not scoped_redirect
                    ):
                        outcome["validation_error"] = (
                            "Redirect outside frozen scope or probe/redirect limit"
                        )
                    else:
                        outcome["redirect_target"] = target
                else:
                    outcome["validation_error"] = f"HTTP {status}"
                write(run / "attempts" / f"{number:03}-validation.json", outcome)
                documents.append(outcome)
                if index < 3 and not outcome.get("usable"):
                    gate, stop = "failed", "access_gate_failed"
                    raise StopIteration
                if "redirect_target" in outcome:
                    url = outcome["redirect_target"]
                    continue
                break
    except StopIteration:
        pass
    except KeyboardInterrupt:
        stop = "interrupted_closed_no_resume"
    except Exception as error:
        stop = f"collector_error: {type(error).__name__}: {error}"
    if gate == "pending":
        gate = "failed_incomplete"
    finalize(run, manifest, sample, outcomes, documents, gate, stop)
    return read(run / "complete.json")


def finalize(run, manifest, sample, attempts, documents, gate, stop):
    for attempt in attempts:
        path = run / "attempts" / f"{attempt['attempt']:03}-outcome.json"
        if not path.exists():
            write(path, attempt)
    write(run / "source_metadata.json", documents)
    positive = [r for r in sample if r["kind"] == "positive"]
    write(
        run / "event_ledger.json",
        [
            {
                "cik": r["cik"],
                "provisional_group": r["key"],
                "status": "quarantined"
                if r["cik"] in manifest["scope"]["quarantined_event_ciks"]
                else "unadjudicated",
                "verified_event_id": None,
                "source_references": [],
                "evidence_class": None,
            }
            for r in positive
        ],
    )
    write(
        run / "chronology_ledger.json",
        [
            {
                "cik": r["cik"],
                "first_public_signal": None,
                "label_available_at": None,
                "status": "unresolved; bounded earlier-reference tracing not performed",
            }
            for r in positive
        ],
    )
    write(
        run / "financial_coverage.json",
        [
            {
                "cik": r["cik"],
                "accession": r["accession"],
                "filing_date": r["filing_date"],
                "retrieved_usable_documents": sum(
                    d.get("usable", False) for d in documents if d["cik"] == r["cik"]
                ),
                "identity_verified": False,
                "concept_families_verified": 0,
                "status": (
                    "raw sources only; fact extraction and identity validation pending"
                ),
            }
            for r in sample
        ],
    )
    write(
        run / "review_status.json",
        {
            "status": "independent_review_pending",
            "reviewer": None,
            "review_subset_ciks": manifest["review_subset_ciks"],
            "agreement": None,
        },
    )
    usable = sum(d.get("usable", False) for d in documents)
    write(
        run / "summary.json",
        {
            "stop_reason": stop,
            "access_gate": gate,
            "http_attempts": len(attempts),
            "usable_documents": usable,
            "queued_documents": len(manifest["requests"]),
            "training_performed": False,
            "labels_changed": False,
            "historical_evaluation_accessed": False,
            "feasibility_validated": False,
            "unattempted_request_ids": [
                r["request_id"]
                for r in manifest["requests"]
                if r["request_id"] not in {a["request_id"] for a in attempts}
            ],
        },
    )
    with (run / "FEASIBILITY.md").open("x", encoding="utf-8") as stream:
        stream.write(
            f"# Source recovery acquisition report\n\nStop: {stop}\n\n"
            f"Access gate: {gate}. HTTP attempts: {len(attempts)}. "
            f"Usable documents: {usable}/{len(manifest['requests'])}.\n\n"
            "This report closes acquisition only. Document retrieval does not verify "
            "event linkage, first publication, label availability, financial facts, "
            "or prospective feasibility. All 30 sample slots are preserved. "
            "Event adjudication, earlier-reference tracing, concept extraction, "
            "and independent review remain pending. No automatic linked-document "
            "expansion is implemented. No resume or overwrite is allowed.\n"
        )
    hashes = {
        p.relative_to(run).as_posix(): sha(p)
        for p in sorted(run.rglob("*"))
        if p.is_file()
    }
    write(
        run / "complete.json",
        {
            "status": "acquisition_report_finalized",
            "access_gate": gate,
            "stop_reason": stop,
            "http_attempts": len(attempts),
            "feasibility_validated": False,
            "finalized_at": utc(),
            "hashes": hashes,
        },
    )


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "_http":
        http_worker(sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]), sys.argv[5])
        return
    if len(sys.argv) > 1 and sys.argv[1] == "_parse":
        result = {"complete": False}
        try:
            result["document_type"] = content_check(
                sys.argv[2],
                Path(sys.argv[3]),
                read(Path(sys.argv[4])).get("headers", {}),
            )
            result["complete"] = True
        except Exception as error:
            result["error"] = f"{type(error).__name__}: {error}"
        write(Path(sys.argv[5]), result)
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["preflight", "collect"])
    parser.add_argument("--user-agent", help="Research identity with name and contact")
    args = parser.parse_args()
    manifest, sample = preflight()
    if args.mode == "preflight":
        print(
            "PASS: 4 preparation, 6 sample and 48 prior artifacts verified; "
            "50 frozen requests; network requests=0"
        )
        return
    if not args.user_agent or not re.search(
        r"[^\s@]+@[^\s@]+\.[^\s@]+", args.user_agent
    ):
        parser.error(
            "collect requires --user-agent with a research identity and contact email"
        )
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run = (
        ROOT
        / "reports/prospective_feasibility"
        / f"recovery-{stamp}-{DIGEST}-{uuid.uuid4().hex[:8]}"
    )
    print(f"Run: {run}", flush=True)
    result = collect(manifest, sample, run, args.user_agent)
    print(json.dumps({k: v for k, v in result.items() if k != "hashes"}, indent=2))
    if result["access_gate"] != "passed" or result["stop_reason"] != "queue_exhausted":
        sys.exit(2)


if __name__ == "__main__":
    main()
