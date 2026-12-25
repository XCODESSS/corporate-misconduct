"""Prepare exact missing-source requests offline; never launches acquisition."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import recover_phase_b_sources as core
from revalidate_phase_b_sources import verify_original

BASE = core.ROOT / "reports/prospective_feasibility"
ACQUISITION = BASE / (
    "recovery-20261001T133545Z-"
    "2ec64e6f38ad8d0cce94cec1310ac7503b3690e63b06d36380ab53028799ad2b-8feaa59e"
)
EXTRACTION = BASE / "evidence-extraction-20261002T050013193454Z"
REVIEW = BASE / "evidence-review-20261002"


def instance_disposition(index, acquired, quarantined):
    candidates = [d for d in index["documents"] if d["form"] == "EX-101.INS"]
    if len(candidates) != 1:
        return (
            "not_listed" if not candidates else "ambiguous_multiple_instances",
            candidates,
        )
    document = candidates[0]
    if document["url"] in acquired:
        return "already_acquired", candidates
    if index["cik"] in quarantined:
        return "quarantined_index_only_scope", candidates
    try:
        size = int(document["listed_bytes"])
    except (ValueError, TypeError):
        return "listed_size_unverified", candidates
    if size > core.MAX_BYTES:
        return "above_8_MiB_cap", candidates
    if size <= 0:
        return "listed_size_unverified", candidates
    if not index["identity_crosscheck_passed"]:
        return "index_identity_conflict", candidates
    if (
        not core.allowed_url(document["url"])
        or f"/{index['sample_accession']}/" not in urlsplit(document["url"]).path
        or not urlsplit(document["url"]).path.endswith(".xml")
    ):
        return "instance_scope_conflict", candidates
    return "queue_candidate", candidates


def request(cik, url, purpose, parent_url, locator, origin, source_hash, size=None):
    if not core.allowed_url(url):
        raise ValueError("Nonofficial or ambiguous request URL")
    record = {
        "cik": cik,
        "url": url,
        "purpose": purpose,
        "parent_url": parent_url,
        "parent_locator": locator,
        "parent_source_file": origin,
        "parent_source_sha256": source_hash,
        "known_listed_bytes": size,
        "retrieval_status": "not_started",
        "event_link_status": "candidate; subject to document review",
        "source_expansion": "explicit saved link or selected accession only",
    }
    record["request_id"] = hashlib.sha256(
        json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return record


def prepare(output):
    extraction_hash, extraction_complete = verify_original(EXTRACTION)
    acquisition_hash, acquisition_complete = verify_original(ACQUISITION)
    review_hash, review_complete = verify_original(REVIEW)
    evidence = core.read(EXTRACTION / "document_evidence.json")
    indexes = core.read(EXTRACTION / "filing_identities.json")
    binding = core.read(ACQUISITION / "input_binding.json")
    selected = {r["cik"]: r for r in binding["sample"]}
    quarantined = set(binding["request_manifest"]["scope"]["quarantined_event_ciks"])
    sources = core.read(ACQUISITION / "source_metadata.json")
    acquired = {r["url"] for r in sources if r.get("usable")}
    queue = []
    for record in sources:
        if record.get("status") not in (301, 302, 303, 307, 308):
            continue
        location = next(
            (
                v
                for k, v in record.get("headers", {}).items()
                if k.lower() == "location"
            ),
            None,
        )
        if not location or record["cik"] in quarantined:
            raise ValueError("Redirect identity or quarantine conflict")
        target = urljoin(record["url"], location)
        queue.append(
            request(
                record["cik"],
                target,
                "Recover candidate enforcement document; "
                "allegations alone are insufficient",
                record["url"],
                f"Attempt {record['attempt']:03}, HTTP Location header",
                f"attempts/{record['attempt']:03}-outcome.json",
                acquisition_complete["hashes"][
                    f"attempts/{record['attempt']:03}-outcome.json"
                ],
            )
        )
    hain = next(e for e in evidence if e["cik"] == "0000910406" and e["attempt"] == 42)
    order_links = [link for link in hain["links"] if link["text"] == "SEC Order"]
    if len(order_links) != 1:
        raise ValueError("Hain order link absent or ambiguous")
    queue.append(
        request(
            hain["cik"],
            order_links[0]["url"],
            "Retrieve underlying Hain order explicitly linked by acquired SEC release",
            hain["url"],
            "HTML attempt 042, anchor text SEC Order",
            hain["source_file"],
            hain["sha256"],
        )
    )
    if len(queue) != 4:
        raise ValueError("Expected three redirect targets and one Hain order")
    coverage = []
    for index in indexes:
        disposition, candidates = instance_disposition(index, acquired, quarantined)
        exclusion_reasons = []
        if index["cik"] in quarantined:
            exclusion_reasons.append("quarantined_index_only_scope")
        for document in candidates:
            if (
                str(document["listed_bytes"]).isdigit()
                and int(document["listed_bytes"]) > core.MAX_BYTES
            ):
                exclusion_reasons.append("above_8_MiB_cap")
        coverage.append(
            {
                "cik": index["cik"],
                "sample_accession": index["sample_accession"],
                "disposition": disposition,
                "instance_listings": candidates,
                "additional_exclusion_reasons": exclusion_reasons,
            }
        )
        if disposition == "queue_candidate":
            document = candidates[0]
            item = request(
                index["cik"],
                document["url"],
                "Acquire raw financial facts from the frozen selected annual accession",
                index["url"],
                "Document Format Files table; type EX-101.INS",
                index["source_file"],
                index["sha256"],
                int(document["listed_bytes"]),
            )
            item["selected_accession"] = index["sample_accession"]
            item["background_outcome_research"] = False
            item["request_id"] = hashlib.sha256(
                json.dumps(
                    {k: v for k, v in item.items() if k != "request_id"},
                    sort_keys=True,
                    separators=(",", ":"),
                ).encode()
            ).hexdigest()
            queue.append(item)
    if len({r["url"] for r in queue}) != len(queue):
        raise ValueError("Duplicate queue URLs")
    if any(r["cik"] not in selected or r["url"] in acquired for r in queue):
        raise ValueError("Selected scope or already-acquired URL conflict")
    if any(r["cik"] in quarantined for r in queue):
        raise ValueError("Quarantined request")
    unresolved = [
        {
            "cik": "0000914712",
            "reference": (
                "Second-quarter FY2012 Form 10-Q; June 11 release says "
                "inquiry was previously disclosed"
            ),
            "parent_attempt": 2,
            "url": None,
            "status": "exact accession/URL unresolved; do not guess",
        },
        {
            "cik": "0001335190",
            "reference": (
                "Earlier SEC filings and material weaknesses referenced by "
                "March 18, 2013 issuer release"
            ),
            "parent_attempt": 43,
            "url": None,
            "status": "exact earlier accession/URL unresolved",
        },
        {
            "cik": "0001604028",
            "reference": "July 15, 2015 8-K referenced by August 17 issuer release",
            "parent_attempt": 44,
            "url": None,
            "status": "exact URL unresolved; selected later filing remains flagged",
        },
        {
            "cik": "0000908255",
            "reference": "Q4 2016 charge and 2018 restatement in later order",
            "parent_attempt": 38,
            "url": None,
            "status": "no guessed publication date or accession",
        },
        {
            "cik": "0000079879",
            "reference": "Earlier public disclosure of non-reliance/restatement",
            "parent_attempt": 45,
            "url": None,
            "status": "internal decision date cannot substitute for source publication",
        },
        {
            "cik": "0000910406",
            "reference": "August 2016 reporting-delay announcement in SEC release",
            "parent_attempt": 42,
            "url": None,
            "status": "exact original disclosure URL unresolved",
        },
        {
            "cik": "0000066740",
            "reference": "Earlier public signal for selected China expense matter",
            "parent_attempt": 41,
            "url": None,
            "status": "no explicit original-document URL located in saved evidence",
        },
    ]
    # Reverify bound source collections before publishing the offline plan.
    for path, before in [
        (EXTRACTION, (extraction_hash, extraction_complete)),
        (ACQUISITION, (acquisition_hash, acquisition_complete)),
        (REVIEW, (review_hash, review_complete)),
    ]:
        if verify_original(path) != before:
            raise ValueError("Input changed while preparing queue")
    manifest = {
        "contract": "phase-b-missing-sources-offline-v1",
        "network_requests": 0,
        "status": "offline_prepared_not_authorized_for_live_execution",
        "input_completion_hashes": {
            "acquisition": acquisition_hash,
            "extraction": extraction_hash,
            "review": review_hash,
        },
        "request_count": len(queue),
        "requests": queue,
        "budget_proposal": {
            "max_http_attempts": 120,
            "max_elapsed_seconds": 7200,
            "new_window_requires_explicit_authorization": True,
            "start": None,
            "deadline": None,
            "unused_attempts_carried_forward": 0,
        },
        "transport_constraints": binding["request_manifest"]["transport"],
        "access_gate": (
            "New execution/access protocol must be reviewed before launch; "
            "no automatic reuse of expired collectors"
        ),
        "quarantined_ciks": sorted(quarantined),
        "scope": (
            "Same frozen 30 issuers; exact linked orders/redirect destinations "
            "and selected annual instances only"
        ),
        "prohibited": [
            "live execution during preparation",
            "background outcome search",
            "bulk/issuer-wide crawls",
            "invented accessions",
            "replacement filings",
            "quarterly acquisition",
            "training",
            "historical evaluation access",
        ],
        "independent_review": "pending; preparation does not dispatch a reviewer",
        "feasibility_validated": False,
        "preparer_sha256": core.sha(Path(__file__)),
    }
    manifest["digest"] = hashlib.sha256(
        json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    output.mkdir(parents=True, exist_ok=False)
    (output / "preparer_source.py").write_bytes(Path(__file__).read_bytes())
    core.write(output / "request_manifest.json", manifest)
    core.write(output / "financial_instance_coverage.json", coverage)
    core.write(output / "unresolved_chronology_references.json", unresolved)
    core.write(output / "sample_slots.json", binding["sample"])
    with (output / "request_queue.csv").open(
        "x", encoding="utf-8", newline=""
    ) as stream:
        fields = [
            "request_id",
            "cik",
            "url",
            "purpose",
            "parent_url",
            "parent_locator",
            "known_listed_bytes",
        ]
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(queue)
    counts = dict(Counter(r["disposition"] for r in coverage))
    core.write(
        output / "validation.json",
        {
            "network_requests": 0,
            "requests": len(queue),
            "unique_urls": len({r["url"] for r in queue}),
            "financial_dispositions": counts,
            "sample_slots": len(selected),
            "explicit_reference_provenance": True,
        },
    )
    with (output / "PREPARATION.md").open("x", encoding="utf-8") as stream:
        stream.write(
            "# Missing-source queue, offline only\n\n"
            f"Exact requests: {len(queue)}; four enforcement targets and "
            f"{counts.get('queue_candidate', 0)} selected-accession XBRL instances. "
            "No live requests were made.\n\n"
            "The four enforcement targets comprise three saved HTTP redirect Locations "
            "and the Hain SEC Order hyperlink. Each request retains its parent, exact "
            "source locator and hash. Allegations alone remain outside "
            "positive support. A URL is a retrieval candidate, "
            "not verified evidence or a confirmed event.\n\n"
            f"All 30 financial slots are retained. Dispositions: {counts}. "
            "Not listed means no EX-101.INS row in this selected saved index, "
            "not proof that financial data do not exist. Oversized instances and "
            "quarantined issuers remain excluded. Already-acquired documents are "
            "not queued again. No cap increase, replacement filing or later-outcome "
            "investigation is inferred.\n\n"
            "Seven chronology references remain separate unresolved records because "
            "their exact accessions/URLs were not established from saved evidence. "
            "They are not executable requests. No guessed URL, date or first signal "
            "is admitted. Independent review and prospective feasibility "
            "remain open.\n\n"
            "Live execution requires a separately approved window and controller "
            "adaptation to this new manifest. Proposed ceilings remain 120 attempts "
            "and two hours; there is no start/deadline or carryover budget. "
            "The existing collectors are bound to other frozen queues and must not "
            "be launched against this packet. Background slots are for financial "
            "acquisition only. Original files and completed reports remain unchanged.\n"
        )
    core.write(
        output / "complete.json",
        {
            "status": "offline_missing_source_queue_prepared",
            "network_requests": 0,
            "digest": manifest["digest"],
            "hashes": {
                p.relative_to(output).as_posix(): core.sha(p)
                for p in sorted(output.iterdir())
                if p.is_file()
            },
        },
    )
    return manifest, counts


if __name__ == "__main__":
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = BASE / f"missing-source-preflight-{stamp}"
    manifest, counts = prepare(output)
    print(f"Prepared: {output}")
    print(
        f"Exact requests: {manifest['request_count']}; "
        f"financial dispositions: {counts}; network requests: 0"
    )
