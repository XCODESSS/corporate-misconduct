"""Offline additional-source extraction and merged coverage; no labels/features."""

from __future__ import annotations

import io
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import extract_phase_b_evidence as first
import recover_phase_b_sources as core
from pypdf import PdfReader
from revalidate_phase_b_sources import verify_original

BASE = core.ROOT / "reports/prospective_feasibility"
PRIOR = BASE / "evidence-extraction-20261002T050013193454Z"
OLD_RUN = BASE / (
    "recovery-20261001T133545Z-"
    "2ec64e6f38ad8d0cce94cec1310ac7503b3690e63b06d36380ab53028799ad2b-8feaa59e"
)
NEW_RUN = BASE / (
    "missing-source-collection-20261002T052959Z-"
    "5c441c17072ba21c638dc1961afa1eae26ed3c26f3a1d5abc13a416764ede670-6f9a6ca6"
)


def classify_pdf(pages):
    """Document class is evidence support, not an automatic event/label decision."""
    header = pages[0]
    opening = " ".join(pages[:3])
    if "COMPLAINT" in header and re.search(r"\balleges\b", header, re.I):
        return "complaint_allegations_only"
    if "Offer" in opening and "Commission finds" in opening:
        return "settled_administrative_findings_candidate"
    return "procedural_class_unresolved"


def merge_financial_slots(sample, prior_slots, additional):
    by_cik = {r["cik"]: dict(r, source_run=str(OLD_RUN)) for r in prior_slots}
    for row in additional:
        existing = by_cik.get(row["cik"])
        if existing and "identity_checks" in existing:
            raise ValueError("New instance conflicts with an already extracted issuer")
        by_cik[row["cik"]] = row
    if set(by_cik) != {r["cik"] for r in sample}:
        raise ValueError("Merged financial slots differ from frozen sample")
    return [by_cik[r["cik"]] for r in sample]


def extract(output):
    bindings = {path: verify_original(path) for path in [PRIOR, OLD_RUN, NEW_RUN]}
    old_binding = core.read(OLD_RUN / "input_binding.json")
    new_binding = core.read(NEW_RUN / "input_binding.json")
    if new_binding["sample"] != old_binding["sample"]:
        raise ValueError("New pass changes original sample")
    sample = old_binding["sample"]
    selected = {r["cik"]: r for r in sample}
    indexes = {r["cik"]: r for r in core.read(PRIOR / "filing_identities.json")}
    requests = {r["request_id"]: r for r in new_binding["request_manifest"]["requests"]}
    records = core.read(NEW_RUN / "source_metadata.json")
    output.mkdir(parents=True, exist_ok=False)
    (output / "texts").mkdir()
    (output / "xbrl").mkdir()
    (output / "extractor_source.py").write_bytes(Path(__file__).read_bytes())
    (output / "parser_source.py").write_bytes(Path(first.__file__).read_bytes())
    new_financial, pdf_evidence, inventory = [], [], []
    numeric = nil = unit_bearing = 0
    for record in records:
        if not record.get("usable"):
            inventory.append(
                {
                    **record,
                    "source_run": str(NEW_RUN),
                    "status": "non-document response, preserved",
                }
            )
            continue
        if record["cik"] not in selected or record["request_id"] not in requests:
            raise ValueError("Additional document outside selected sample/queue")
        body = core.safe_path(NEW_RUN, record["source_file"])
        if core.sha(body) != record["sha256"]:
            raise ValueError("New document hash differs")
        identity = {
            k: record[k]
            for k in ["attempt", "request_id", "cik", "url", "source_file", "sha256"]
        }
        identity["source_run"] = str(NEW_RUN)
        inventory.append({**identity, "document_type": record["document_type"]})
        data = body.read_bytes()
        if record["document_type"] == "xbrl":
            request = requests[record["request_id"]]
            if (
                request.get("selected_accession")
                != selected[record["cik"]]["accession"]
            ):
                raise ValueError("New instance changes selected accession")
            parsed = first.parse_xbrl(data)
            coverage = first.financial_coverage(
                parsed, selected[record["cik"]], indexes[record["cik"]], record["url"]
            )
            new_financial.append({**identity, **coverage})
            core.write(
                output / "xbrl" / f"{record['attempt']:03}-contexts-units.json",
                {k: v for k, v in parsed.items() if k != "facts"},
            )
            with (output / "xbrl" / f"{record['attempt']:03}-facts.jsonl").open(
                "x", encoding="utf-8"
            ) as stream:
                for fact in parsed["facts"]:
                    stream.write(
                        json.dumps(
                            {
                                **identity,
                                "accession": request["selected_accession"],
                                **fact,
                            },
                            ensure_ascii=False,
                        )
                        + "\n"
                    )
            unit_bearing += len(parsed["facts"])
            numeric += sum(f["numeric_valid"] for f in parsed["facts"])
            nil += sum(f["nil"] for f in parsed["facts"])
        elif record["document_type"] == "pdf":
            pages = [
                first.normalize(p.extract_text() or "")
                for p in PdfReader(io.BytesIO(data)).pages
            ]
            core.write(output / "texts" / f"{record['attempt']:03}-pages.json", pages)
            header = pages[0]
            aaer = re.search(
                r"ACCOUNTING AND AUDITING ENFORCEMENT Release No\.\s*(\d+)", header
            )
            administrative = re.search(r"File No\.\s*([\d-]+)", header)
            docket = re.search(r"Case No\.\s*([\w:-]+)", header)
            procedural_class = classify_pdf(pages)
            pdf_evidence.append(
                {
                    **identity,
                    "document_type": "pdf",
                    "page_count": len(pages),
                    "procedural_class": procedural_class,
                    "aaer_observed": aaer.group(1) if aaer else None,
                    "administrative_file_observed": administrative.group(1)
                    if administrative
                    else None,
                    "court_case_observed": docket.group(1) if docket else None,
                    "release_header_candidates": re.findall(
                        r"Release No\.\s*(\d+)\s*/\s*([A-Za-z]+\s+\d+,\s+\d{4})", header
                    ),
                    "header_text": header,
                    "passages": [
                        span
                        for i, text in enumerate(pages)
                        for span in first.evidence_spans(
                            text, f"PDF page {i + 1}, normalized text"
                        )
                    ],
                    "first_public_signal": None,
                    "label_available_at": None,
                    "verified_vendor_label_lineage": False,
                    "primary_positive_eligible": False
                    if procedural_class == "complaint_allegations_only"
                    else None,
                    "independent_review": "pending",
                }
            )
    merged_financial = merge_financial_slots(
        sample, core.read(PRIOR / "financial_coverage.json"), new_financial
    )
    old_evidence = [
        dict(r, source_run=str(OLD_RUN))
        for r in core.read(PRIOR / "document_evidence.json")
    ]
    merged_evidence = old_evidence + pdf_evidence
    events = []
    for row in sample:
        if row["kind"] != "positive":
            continue
        sources = [
            {
                "source_run": e["source_run"],
                "attempt": e["attempt"],
                "source_file": e["source_file"],
                "sha256": e["sha256"],
            }
            for e in merged_evidence
            if e["cik"] == row["cik"]
        ]
        events.append(
            {
                "cik": row["cik"],
                "provisional_group": row["key"],
                "source_references": sources,
                "status": "quarantined"
                if row["cik"]
                in old_binding["request_manifest"]["scope"]["quarantined_event_ciks"]
                else "adjudication_pending",
                "first_public_signal": None,
                "label_available_at": None,
                "verified_event_id": None,
            }
        )
    # Combine numeric counts by streaming earlier raw stores without reading features.
    prior_numeric = prior_nil = prior_records = 0
    for file in (PRIOR / "xbrl").glob("*-facts.jsonl"):
        with file.open(encoding="utf-8") as stream:
            for line in stream:
                fact = json.loads(line)
                prior_records += 1
                prior_numeric += fact["numeric_valid"]
                prior_nil += fact["nil"]
    instances = [r for r in merged_financial if "identity_checks" in r]
    summary = {
        "network_requests": 0,
        "sample_slots": len(sample),
        "event_slots": len(events),
        "additional_pdf_documents": len(pdf_evidence),
        "additional_xbrl_instances": len(new_financial),
        "additional_finite_numeric_values": numeric,
        "additional_nil_records": nil,
        "additional_unit_bearing_records": unit_bearing,
        "combined_unit_bearing_records": prior_records + unit_bearing,
        "combined_finite_numeric_values": prior_numeric + numeric,
        "combined_nil_records": prior_nil + nil,
        "combined_xbrl_instances": len(instances),
        "combined_xbrl_identity_passed": sum(
            r["identity_crosscheck_passed"] for r in instances
        ),
        "combined_strict_six_family_current_candidates": sum(
            all(f["current_candidates"] for f in r["families"].values())
            for r in instances
        ),
        "combined_aaer_document_count": sum(
            bool(e.get("aaer_observed")) for e in merged_evidence
        ),
        "provisional_event_slots_with_sources": sum(
            bool(e["source_references"]) for e in events
        ),
        "complaint_only_new_documents": sum(
            e["procedural_class"] == "complaint_allegations_only" for e in pdf_evidence
        ),
        "independent_review_complete": False,
        "feasibility_validated": False,
        "model_fits": 0,
        "input_bindings": {str(path): before[0] for path, before in bindings.items()},
        "extractor_sha256": core.sha(Path(__file__)),
        "raw_parser_sha256": core.sha(Path(first.__file__)),
    }
    core.write(output / "additional_source_inventory.json", inventory)
    core.write(output / "additional_financial_coverage.json", new_financial)
    core.write(output / "additional_document_evidence.json", pdf_evidence)
    core.write(output / "combined_financial_coverage.json", merged_financial)
    core.write(output / "combined_document_evidence.json", merged_evidence)
    core.write(output / "combined_event_ledger.json", events)
    core.write(output / "summary.json", summary)
    core.write(
        output / "raw_store_index.json",
        {
            "prior_raw_store": str(PRIOR / "xbrl"),
            "additional_raw_store": str(output / "xbrl"),
            "identity": (
                "source_run plus attempt/ordinal; attempt numbers alone "
                "are not unique across runs"
            ),
        },
    )
    for path, before in bindings.items():
        if verify_original(path) != before:
            raise ValueError("Bound collection/extraction changed")
    with (output / "EXTRACTION.md").open("x", encoding="utf-8") as stream:
        stream.write(
            "# Additional sources and combined coverage\n\n"
            f"New PDF documents: {len(pdf_evidence)}. "
            f"New XBRL instances: {len(new_financial)}. "
            f"New finite numeric values: {numeric}; nil facts: {nil}.\n\n"
            f"Combined selected instances: {len(instances)}/30; "
            f"identity crosschecks passed: {summary['combined_xbrl_identity_passed']}. "
            f"Strict six-family current-period candidates: "
            f"{summary['combined_strict_six_family_current_candidates']}/30. "
            f"Combined finite values: {summary['combined_finite_numeric_values']}; "
            f"nil facts: {summary['combined_nil_records']}.\n\n"
            "Observed AAER-bearing documents: "
            f"{summary['combined_aaer_document_count']}. "
            "Provisional event slots with documents: "
            f"{summary['provisional_event_slots_with_sources']}/20. "
            "This is source coverage, not verified-event or positive-label coverage. "
            "The Sunrise Solar complaint is allegations-only; no merits decision "
            "was acquired. Kraft/Cadbury and Dow require careful reporting-scope "
            "and entity-role review. Hain's underlying order is now available.\n\n"
            "First-public-signal and label-availability fields remain unknown. "
            "Earlier references, reporting-scope differences, narrowed/custom tags, "
            "nil facts, and prior figures repeated in later filings remain visible. "
            "No features, labels, training or historical evaluation were accessed. "
            "All original collection/extraction manifests verified before and after. "
            "Independent review and prospective feasibility remain open.\n"
        )
    core.write(
        output / "complete.json",
        {
            "status": "offline_additional_extraction_complete_review_pending",
            "network_requests": 0,
            "hashes": {
                p.relative_to(output).as_posix(): core.sha(p)
                for p in sorted(output.rglob("*"))
                if p.is_file()
            },
        },
    )
    return summary


if __name__ == "__main__":
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = BASE / f"additional-evidence-extraction-{stamp}"
    try:
        summary = extract(output)
    except Exception as error:
        if output.exists() and not (output / "complete.json").exists():
            core.write(
                output / "failure.json",
                {
                    "status": "incomplete_extraction",
                    "network_requests": 0,
                    "error": f"{type(error).__name__}: {error}",
                },
            )
        raise
    print(f"Report: {output}")
    print(json.dumps(summary, indent=2))
