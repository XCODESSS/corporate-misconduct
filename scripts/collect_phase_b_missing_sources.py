"""User-launched collection for the frozen 16-request missing-source packet."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import prepare_phase_b_missing_sources as preparation
import recover_phase_b_sources as core
from revalidate_phase_b_sources import verify_original

PREPARED = preparation.BASE / "missing-source-preflight-20261002T051611372034Z"
DIGEST = "5c441c17072ba21c638dc1961afa1eae26ed3c26f3a1d5abc13a416764ede670"


def canonical_litigation_redirect(request, current, target):
    """Allow only same-document SEC /litigation <-> /files/litigation moves."""
    if not core.allowed_url(target) or not core.allowed_url(current):
        return False
    pattern = r"/(?:files/)?litigation/(admin|complaints)/(\d{4})/([A-Za-z0-9-]+\.pdf)"
    initial = re.fullmatch(pattern, urlsplit(request["url"]).path)
    present = re.fullmatch(pattern, urlsplit(current).path)
    destination = re.fullmatch(pattern, urlsplit(target).path)
    return bool(
        initial
        and present
        and destination
        and initial.groups() == present.groups() == destination.groups()
        and current != target
    )


def runtime_manifest(prepared, original_binding):
    requests = prepared["requests"]
    pdfs = [r for r in requests if r["url"].endswith(".pdf")]
    xml = [r for r in requests if r["url"].endswith(".xml")]
    if len(pdfs) != 4 or len(xml) != 12:
        raise ValueError("Expected four PDF and twelve XML requests")
    probes = pdfs[:2] + xml[:1]
    probe_ids = {r["request_id"] for r in probes}
    ordered = probes + [r for r in requests if r["request_id"] not in probe_ids]
    runtime = {
        "contract": "phase-b-missing-source-execution-v1",
        "prepared_manifest_digest": prepared["digest"],
        "prepared_manifest": prepared,
        "requests": ordered,
        "scope": {"quarantined_event_ciks": prepared["quarantined_ciks"]},
        "review_subset_ciks": original_binding["request_manifest"][
            "review_subset_ciks"
        ],
        "access_gate": {
            "probe_request_ids": [r["request_id"] for r in probes],
            "types": ["pdf", "pdf", "xbrl"],
            "max_http_dispatches": 3,
            "max_seconds": 105,
            "redirects_followed": False,
            "requires": "Complete HTTP 200 bytes and usable content for all three",
        },
        "budget": {
            "max_http_attempts": 120,
            "max_elapsed_seconds": 7200,
            "carryover_attempts": 0,
            "resume": False,
        },
        "redirect_policy": (
            "At most three redirects per document, separately counted; only exact "
            "queued URLs for the same CIK or official same-year/same-filename "
            "/litigation <-> /files/litigation PDF moves. No redirects in probes."
        ),
        "automatic_new_link_admission": False,
        "historical_public_availability_verified": False,
        "controller_sha256": core.sha(Path(__file__)),
        "transport_parser_sha256": core.sha(Path(core.__file__)),
    }
    runtime["runtime_digest"] = hashlib.sha256(
        json.dumps(runtime, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return runtime


def preflight():
    # Recheck original 4/6/48 preparation/sample/prior artifacts and PDF dependency.
    _, sample = core.preflight()
    verify_original(PREPARED)
    prepared = core.read(PREPARED / "request_manifest.json")
    content = {k: v for k, v in prepared.items() if k != "digest"}
    if (
        hashlib.sha256(
            json.dumps(content, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        != DIGEST
    ):
        raise ValueError("Frozen missing-source manifest digest mismatch")
    if prepared["digest"] != DIGEST or prepared["request_count"] != 16:
        raise ValueError("Frozen missing-source identity mismatch")
    inputs = {
        "acquisition": preparation.ACQUISITION,
        "extraction": preparation.EXTRACTION,
        "review": preparation.REVIEW,
    }
    for name, path in inputs.items():
        observed, _ = verify_original(path)
        if observed != prepared["input_completion_hashes"][name]:
            raise ValueError(f"Bound input differs: {name}")
    binding = core.read(preparation.ACQUISITION / "input_binding.json")
    if sample != binding["sample"]:
        raise ValueError("Original sample binding differs")
    selected = {r["cik"]: r for r in sample}
    indexes = {
        r["cik"]: r
        for r in core.read(preparation.EXTRACTION / "filing_identities.json")
    }
    acquired = {
        r["url"]
        for r in core.read(preparation.ACQUISITION / "source_metadata.json")
        if r.get("usable")
    }
    if len({r["url"] for r in prepared["requests"]}) != 16:
        raise ValueError("Queue has duplicate URLs")
    for request in prepared["requests"]:
        if (
            not core.allowed_url(request["url"])
            or request["cik"] not in selected
            or request["cik"] in prepared["quarantined_ciks"]
            or request["url"] in acquired
        ):
            raise ValueError("Request scope violation")
        if (
            core.sha(
                core.safe_path(preparation.ACQUISITION, request["parent_source_file"])
            )
            != request["parent_source_sha256"]
        ):
            raise ValueError("Parent source binding mismatch")
        identity = {k: v for k, v in request.items() if k != "request_id"}
        if (
            hashlib.sha256(
                json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest()
            != request["request_id"]
        ):
            raise ValueError("Request ID mismatch")
        if "selected_accession" in request:
            index = indexes[request["cik"]]
            disposition, documents = preparation.instance_disposition(
                index, acquired, set(prepared["quarantined_ciks"])
            )
            if (
                disposition != "queue_candidate"
                or documents[0]["url"] != request["url"]
                or selected[request["cik"]]["accession"]
                != request["selected_accession"]
                or int(documents[0]["listed_bytes"]) != request["known_listed_bytes"]
            ):
                raise ValueError("Selected instance changed or excluded")
    return runtime_manifest(prepared, binding), sample


def launch(runtime, sample, run, user_agent, **test_controls):
    snapshots = {
        "missing_collector.py": Path(__file__).read_bytes(),
        "transport_collector.py": Path(core.__file__).read_bytes(),
    }
    for name, expected in (
        ("missing_collector.py", runtime["controller_sha256"]),
        ("transport_collector.py", runtime["transport_parser_sha256"]),
    ):
        if hashlib.sha256(snapshots[name]).hexdigest() != expected:
            raise ValueError("Collector code changed after preflight")
    return core.collect(
        runtime,
        sample,
        run,
        user_agent,
        redirect_policy=canonical_litigation_redirect,
        source_snapshots=snapshots,
        **test_controls,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["preflight", "collect"])
    parser.add_argument("--user-agent", help="Name, research purpose and contact email")
    args = parser.parse_args()
    runtime, sample = preflight()
    if args.mode == "preflight":
        print("PASS: 16 requests and source/sample hashes verified; live requests=0")
        print("Probes: Kraft order, Tanke complaint, BorgWarner XBRL; no redirects")
        return
    if not args.user_agent or not re.search(
        r"[^\s@]+@[^\s@]+\.[^\s@]+", args.user_agent
    ):
        parser.error(
            "collect requires --user-agent with research identity and contact email"
        )
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run = (
        preparation.BASE
        / f"missing-source-collection-{stamp}-{DIGEST}-{uuid.uuid4().hex[:8]}"
    )
    print(f"Run: {run}", flush=True)
    result = launch(runtime, sample, run, args.user_agent)
    print(json.dumps({k: v for k, v in result.items() if k != "hashes"}, indent=2))
    if result["access_gate"] != "passed" or result["stop_reason"] != "queue_exhausted":
        sys.exit(2)


if __name__ == "__main__":
    main()
