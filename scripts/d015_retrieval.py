"""D-015 check 2 retrieval. Only `collect --execute` uses the network.

prepare         offline: one EDGAR filing-list request per company
collect         user-launched: fetch exactly what a manifest allows
plan-documents  offline: turn saved filing lists into an exact document manifest
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import time
from collections import deque
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

import recover_phase_b_sources as core

BASE = core.ROOT / "reports/d015_disclosure_check"
CASES_SHA256 = "309666f6186b121867e05b0dceae20dcb95af3b504bdc05313508507d10ae2d8"
AGENT_VARIABLE = "SEC_USER_AGENT"
SECONDS_BETWEEN_REQUESTS = 1.0
REQUEST_TIMEOUT = 35
MAX_CONSECUTIVE_FAILURES = 3
PER_CASE_CAP = 30
FIRST_CLOSED_DATE = "2019-01-01"
# Attempts accumulate across resumed launches; seconds apply to each launch.
LIMITS = {
    "listings": {"max_attempts": 200, "max_seconds": 1800},
    "documents": {"max_attempts": 2400, "max_seconds": 7200},
}
FORM_PRIORITY = (
    r"NTN? 10-?[KQ][A-Z0-9]*(/A)?",  # late-filing notices
    r"8-K(/A)?",
    r"10-?[KQ][A-Z0-9]*/A",  # amended annual and quarterly reports
    r"10-?Q[A-Z]*",
)
LISTING_PATH = r"/submissions/CIK\d{10}(-submissions-\d{3})?\.json"
DOCUMENT_PATH = r"/Archives/edgar/data/\d+/(\d{18}/)?[\w.-]+\.(txt|html?)"


def allowed_url(url):
    parts = urlsplit(url)
    path = {"data.sec.gov": LISTING_PATH, "www.sec.gov": DOCUMENT_PATH}.get(
        parts.netloc
    )
    return bool(
        parts.scheme == "https"
        and path
        and re.fullmatch(path, parts.path)
        and not parts.query
        and not parts.fragment
    )


def digest_of(manifest):
    content = {key: value for key, value in manifest.items() if key != "digest"}
    return hashlib.sha256(
        json.dumps(content, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def save_manifest(base, manifest):
    """The directory name carries the digest, so the same plan is never rewritten."""
    manifest["digest"] = digest_of(manifest)
    path = base / f"{manifest['stage']}-{manifest['digest'][:12]}/request_manifest.json"
    if path.exists():
        load_manifest(path)
    else:
        path.parent.mkdir(parents=True)
        core.write(path, manifest)
    return path


def load_manifest(path):
    manifest = core.read(path)
    if digest_of(manifest) != manifest["digest"]:
        raise ValueError("Manifest digest mismatch")
    if manifest["limits"] != LIMITS[manifest["stage"]]:
        raise ValueError("Manifest limits differ from the limits in this script")
    for request in manifest["requests"]:
        if not allowed_url(request["url"]):
            raise ValueError(f"URL outside scope: {request['url']}")
        if request.get("filing_date", "") >= FIRST_CLOSED_DATE:
            raise ValueError("Document dated 2019 or later")
    return manifest


def case_window(row):
    """12 months before period end through the day before the filing date."""
    period = date.fromisoformat(row["reporting_date"])
    day = 28 if (period.month, period.day) == (2, 29) else period.day
    filed = datetime.strptime(row["filing_date"], "%d-%m-%Y").date()
    return {
        "case_id": row["case_id"],
        "cik": row["cik"],
        "start": period.replace(year=period.year - 1, day=day).isoformat(),
        "end": (filed - timedelta(days=1)).isoformat(),
    }


def prepare(base=BASE, cases_sha256=CASES_SHA256):
    cases = base / "cases.csv"
    if core.sha(cases) != cases_sha256:
        raise ValueError("Frozen case list hash mismatch")
    with cases.open(encoding="utf-8", newline="") as stream:
        windows = [case_window(row) for row in csv.DictReader(stream)]
    requests = [
        {"cik": cik, "url": f"https://data.sec.gov/submissions/CIK{cik}.json"}
        for cik in dict.fromkeys(window["cik"] for window in windows)
    ]
    return save_manifest(
        base,
        {
            "stage": "listings",
            "cases_sha256": cases_sha256,
            "limits": LIMITS["listings"],
            "cases": windows,
            "requests": requests,
        },
    )


def listing_rows(table):
    """EDGAR stores a filing list as parallel columns."""
    names = ("accessionNumber", "filingDate", "form", "primaryDocument", "size")
    return [
        dict(zip(names, values, strict=True))
        for values in zip(*(table[name] for name in names), strict=True)
    ]


def shard_requests(payload, cik, windows):
    """Older-history files that could hold a filing inside one of the windows."""
    requests = []
    for shard in payload["filings"]["files"]:
        if not re.fullmatch(rf"CIK{cik}-submissions-\d{{3}}\.json", shard["name"]):
            raise ValueError(f"Unexpected history file name: {shard['name']}")
        if any(
            shard["filingFrom"] <= window["end"]
            and shard["filingTo"] >= window["start"]
            for window in windows
            if window["cik"] == cik
        ):
            url = f"https://data.sec.gov/submissions/{shard['name']}"
            requests.append({"cik": cik, "url": url})
    return requests


def is_main_listing(url):
    return bool(re.search(r"/CIK\d{10}\.json$", url))


def validate(request, body, headers, windows):
    """Raise unless the body is the thing requested, not an error page."""
    if request["url"].endswith(".json"):
        payload = json.loads(body.read_bytes())
        if is_main_listing(request["url"]):
            if int(payload["cik"]) != int(request["cik"]):
                raise ValueError("Filing list is for another company")
            shard_requests(payload, request["cik"], windows)
            payload = payload["filings"]["recent"]
        listing_rows(payload)
    elif request["kind"] == "full_submission":
        if request["accession"].encode() not in body.read_bytes()[:65536]:
            raise ValueError("Accession number missing from submission header")
    else:
        core.content_check(request["url"], body, headers)


def load_history(run):
    """Return attempts used and the best outcome per URL, re-hashing saved files."""
    outcomes = {}
    dispatches = sorted((run / "attempts").glob("*-dispatch.json"))
    for path in dispatches:
        finished = path.with_name(path.name.replace("dispatch", "outcome"))
        # A dispatch without an outcome was interrupted; it still used an attempt.
        outcome = core.read(finished if finished.exists() else path)
        if outcome.get("ok"):
            if core.sha(core.safe_path(run, outcome["file"])) != outcome["sha256"]:
                raise ValueError(f"Saved file hash mismatch: {outcome['file']}")
        if not outcomes.get(outcome["url"], {}).get("ok"):
            outcomes[outcome["url"]] = outcome
    return len(dispatches), outcomes


def supervised(url, body, metadata, timeout):
    """One request in a subprocess that is killed at the timeout.

    The worker reads the User-Agent from the environment, so it stays out of
    command lines and saved files.
    """
    command = [sys.executable, str(Path(__file__).resolve()), "_http"]
    return core.supervise_command(
        [*command, url, str(body), str(metadata)], metadata, timeout
    )


def collect(path, *, transport=supervised, now=time.time, sleep=time.sleep):
    manifest = load_manifest(path)
    run = path.parent
    (run / "attempts").mkdir(exist_ok=True)
    (run / "sources").mkdir(exist_ok=True)
    limits, windows = manifest["limits"], manifest["cases"]
    used, history = load_history(run)

    def shards_of(request):
        outcome = history.get(request["url"], {})
        if not outcome.get("ok") or not is_main_listing(request["url"]):
            return []
        return shard_requests(core.read(run / outcome["file"]), request["cik"], windows)

    requests = list(manifest["requests"])
    requests += [shard for request in requests for shard in shards_of(request)]
    remaining = [r for r in requests if not history.get(r["url"], {}).get("ok")]
    # Never-tried requests first, so old failures cannot block a resumed run.
    queue = deque(sorted(remaining, key=lambda r: r["url"] in history))
    started, last, failures, stop = now(), None, 0, "complete"
    while queue:
        if last is not None:
            sleep(max(0, SECONDS_BETWEEN_REQUESTS - (now() - last)))
        seconds_left = started + limits["max_seconds"] - now()
        if used >= limits["max_attempts"] or seconds_left <= 0:
            stop = "attempt_cap" if seconds_left > 0 else "time_cap"
            break
        request = queue.popleft()
        used += 1
        stem = run / "attempts" / f"{used:04}"
        body = run / "sources" / f"{used:04}.bin"
        last = now()
        outcome = {**request, "attempt": used, "dispatched_at": core.utc(last)}
        core.write(stem.with_name(f"{used:04}-dispatch.json"), outcome)
        result = transport(
            request["url"],
            body,
            stem.with_name(f"{used:04}-transport.json"),
            min(REQUEST_TIMEOUT, seconds_left),
        )
        outcome.update(ok=False, status=result.get("status"), error=result.get("error"))
        if body.exists():
            outcome.update(file=f"sources/{body.name}", sha256=core.sha(body))
        if result.get("complete") and result["status"] == 200:
            try:
                validate(request, body, result["headers"], windows)
                outcome["ok"] = True
            except (ValueError, KeyError, TypeError) as error:
                outcome["error"] = f"{type(error).__name__}: {error}"
        core.write(stem.with_name(f"{used:04}-outcome.json"), outcome)
        history[request["url"]] = outcome
        queue.extend(shards_of(request))
        failures = 0 if outcome["ok"] else failures + 1
        if outcome["status"] in (403, 429):
            stop = "access_refused"
            break
        if failures == MAX_CONSECUTIVE_FAILURES:
            stop = "consecutive_failures"
            break
    saved = sum(bool(outcome.get("ok")) for outcome in history.values())
    failed = len(history) - saved
    return {"stop": stop, "attempts_used": used, "saved": saved, "failed": failed}


def document_request(cik, filing):
    """Prefer the full submission: it carries 8-K press-release exhibits."""
    accession = filing["accessionNumber"]
    folder = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}"
    if filing["size"] <= core.MAX_BYTES:
        kind, url = "full_submission", f"{folder}/{accession}.txt"
    else:
        name = filing["primaryDocument"]
        kind = "primary_document"
        url = f"{folder}/{accession.replace('-', '')}/{name}"
        if not name.lower().endswith((".htm", ".html")) or not allowed_url(url):
            return None
    return {
        "cik": cik,
        "url": url,
        "kind": kind,
        "accession": accession,
        "form": filing["form"],
        "filing_date": filing["filingDate"],
        "listed_bytes": filing["size"],
    }


def form_rank(form):
    for rank, pattern in enumerate(FORM_PRIORITY):
        if re.fullmatch(pattern, form):
            return rank
    return None


def select_filings(filings, window):
    """In-window filings of the fixed forms, by form priority then newest first."""
    unique = {filing["accessionNumber"]: filing for filing in filings}
    kept = [
        filing
        for filing in unique.values()
        if form_rank(filing["form"]) is not None
        and window["start"] <= filing["filingDate"] <= window["end"]
        and filing["filingDate"] < FIRST_CLOSED_DATE
    ]
    kept.sort(key=lambda f: (f["filingDate"], f["accessionNumber"]), reverse=True)
    return sorted(kept, key=lambda f: form_rank(f["form"]))


def plan_documents(path, base=BASE):
    manifest = load_manifest(path)
    if manifest["stage"] != "listings":
        raise ValueError("plan-documents needs the listings manifest")
    _, history = load_history(path.parent)

    filings, incomplete, hashes = {}, set(), {}
    for request in manifest["requests"]:
        cik = request["cik"]
        filings[cik] = []
        pending = deque([request["url"]])
        while pending:
            url = pending.popleft()
            if url not in history:
                raise ValueError("Filing lists not fully attempted; resume collect")
            if not history[url].get("ok"):
                incomplete.add(cik)
                continue
            payload = core.read(path.parent / history[url]["file"])
            hashes[url] = history[url]["sha256"]
            if is_main_listing(url):
                shards = shard_requests(payload, cik, manifest["cases"])
                pending.extend(shard["url"] for shard in shards)
                payload = payload["filings"]["recent"]
            filings[cik] += listing_rows(payload)

    requests, cases = {}, []
    for window in manifest["cases"]:
        cik = window["cik"]
        matched = select_filings(filings[cik], window)
        omitted = [filing["accessionNumber"] for filing in matched[PER_CASE_CAP:]]
        for filing in matched[:PER_CASE_CAP]:
            request = document_request(cik, filing)
            if request is None:
                omitted.append(filing["accessionNumber"])
                continue
            entry = requests.setdefault(request["url"], {**request, "case_ids": []})
            entry["case_ids"].append(window["case_id"])
        cases.append(
            {
                **window,
                "matched": len(matched),
                "omitted_accessions": omitted,
                "listing_complete": cik not in incomplete,
                # NONE_FOUND needs a finished search, so it is barred otherwise.
                "can_support_none_found": cik not in incomplete and not omitted,
            }
        )
    return save_manifest(
        base,
        {
            "stage": "documents",
            "cases_sha256": manifest["cases_sha256"],
            "listings_digest": manifest["digest"],
            "listing_hashes": hashes,
            "per_case_cap": PER_CASE_CAP,
            "limits": LIMITS["documents"],
            "cases": cases,
            "requests": list(requests.values()),
        },
    )


def describe(path):
    manifest = load_manifest(path)
    count = len(manifest["requests"])
    print(f"Manifest: {path}\nRequests: {count}; limits: {manifest['limits']}")
    print(f"Pacing alone: about {count * SECONDS_BETWEEN_REQUESTS / 60:.1f} minutes")
    if manifest["stage"] == "documents":
        listed = sum(request["listed_bytes"] for request in manifest["requests"])
        cut = sum(not case["can_support_none_found"] for case in manifest["cases"])
        print(
            f"Listed size: {listed / 1e6:.0f} MB; cases with incomplete search: {cut}"
        )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("prepare")
    collector = commands.add_parser("collect")
    collector.add_argument("--manifest", type=Path, required=True)
    collector.add_argument("--execute", action="store_true")
    planner = commands.add_parser("plan-documents")
    planner.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "prepare":
        describe(prepare())
    elif args.command == "plan-documents":
        describe(plan_documents(args.manifest.resolve()))
    else:
        if not args.execute:
            parser.error("collect uses the network; add --execute to allow it")
        if not re.search(r"[^\s@]+@[^\s@]+\.\w+", os.environ.get(AGENT_VARIABLE, "")):
            parser.error(
                f"set {AGENT_VARIABLE} yourself, including a contact email; "
                "SEC requires automated clients to identify themselves"
            )
        result = collect(args.manifest.resolve())
        print(json.dumps(result, indent=2))
        if result["stop"] != "complete" or result["failed"]:
            sys.exit(2)


if __name__ == "__main__":
    if sys.argv[1:2] == ["_http"]:
        # The shared worker admits www.sec.gov only; filing lists are on data.sec.gov.
        core.allowed_url = allowed_url
        address, body_path, metadata_path = sys.argv[2:]
        core.http_worker(
            address, Path(body_path), Path(metadata_path), os.environ[AGENT_VARIABLE]
        )
    else:
        main()
