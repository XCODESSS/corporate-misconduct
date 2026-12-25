"""Offline same-agent review packet; never produces labels or earliest-date claims."""

from datetime import datetime, timezone
from pathlib import Path

import extract_phase_b_additional_sources as additional
import recover_phase_b_sources as core
from revalidate_phase_b_sources import verify_original

BASE = additional.BASE
EXTRACTION = BASE / "additional-evidence-extraction-20261002T054932819009Z"
FIRST_REVIEW = BASE / "evidence-review-20261002"
NEW_REVIEW = BASE / "additional-evidence-review-20261002"

# Human source-review assessments, not deterministic predictions or final labels.
ASSESSMENTS = {
    "0001335190": (
        "Magnum Hunter",
        "accounting_reporting_findings_candidate",
        "2013-03-18",
        "issuer_release_asserted_date",
        "Earlier filings describing control weaknesses; the release "
        "explicitly says previously disclosed.",
        43,
        "previously disclosed",
    ),
    "0000914712": (
        "ModusLink",
        "accounting_reporting_findings_candidate",
        "2012-06-11",
        "issuer_release_asserted_date",
        "Second-quarter FY2012 10-Q for period ended January 31, 2012; "
        "June 9 non-reliance decision is an internal clock.",
        2,
        "As previously disclosed",
    ),
    "0000908255": (
        "BorgWarner",
        "accounting_reporting_findings_candidate",
        None,
        "later_order_narrative",
        "Original filing disclosing Q4 2016 charge and 2017 10-K/A filed "
        "in 2018; neither narrative period establishes earliest "
        "publication.",
        38,
        "As reported in its 2017",
    ),
    "0001604028": (
        "Advanced Drainage Systems",
        "accounting_reporting_findings_candidate",
        "2015-08-17",
        "issuer_release_asserted_date",
        "July 15, 2015 8-K and earlier inventory disclosures; selected "
        "March 29, 2016 filing follows saved non-reliance release and is "
        "identified as restatement date in order.",
        44,
        "filed on July 15, 2015",
    ),
    "0000079879": (
        "PPG Industries",
        "accounting_reporting_findings_candidate",
        "2018-05-10",
        "internal_nonreliance_decision",
        "April 19, 2018 earnings release and contemporaneous "
        "investigation/non-reliance filings; April 16 internal report and "
        "May 10 internal decision are not publication clocks.",
        45,
        "On May 10, 2018",
    ),
    "0000910406": (
        "Hain Celestial",
        "accounting_reporting_findings_candidate",
        "2016-08",
        "later_order_month_narrative",
        "Original August 2016 filing-delay announcement and June 2017 "
        "annual controls disclosure. No required restatement does not "
        "negate explicit accounting-controls findings.",
        6,
        "In August 2016",
    ),
    "0001103982": (
        "Kraft / Mondelez / Cadbury",
        "target_scope_and_entity_role_unresolved",
        None,
        "no_prior_signal_source",
        "Findings concern Cadbury India and Cadbury; Mondelez formerly "
        "Kraft is responsible as acquirer. Determine scored-issuer "
        "consolidation/event linkage and target inclusion before "
        "chronology closure.",
        1,
        "subsequent acquisition",
    ),
    "0000066740": (
        "3M",
        "target_scope_unresolved",
        None,
        "no_prior_signal_source",
        "Books/records and controls findings concern China subsidiary "
        "travel expenses and FCPA. Decide target scope; preserve "
        "accounting nexus without assuming revenue or earnings fraud.",
        41,
        "overseas travel",
    ),
    "0000029915": (
        "Dow Chemical",
        "target_scope_unresolved",
        None,
        "no_prior_signal_source",
        "Findings concern annual proxy perquisite/compensation "
        "disclosures, not an established financial-statement misstatement. "
        "Explicit decision needed on financial-reporting target boundary.",
        4,
        "proxy statements",
    ),
    "0001116198": (
        "Sunrise Solar",
        "allegations_only_excluded_from_primary_support",
        "2012-09-28",
        "complaint_filing_footer",
        "Find qualifying subsequent findings/admission, if any; complaint "
        "cannot support primary positive label. Tanke nickname remains "
        "unsupported. Complaint date is not automatically first signal.",
        2,
        "alleges",
    ),
}


def review(output):
    parents = [
        EXTRACTION,
        FIRST_REVIEW,
        NEW_REVIEW,
        additional.PRIOR,
        additional.OLD_RUN,
        additional.NEW_RUN,
    ]
    bindings = {p: verify_original(p) for p in parents}
    evidence = core.read(EXTRACTION / "combined_document_evidence.json")
    indexes = {
        r["cik"]: r for r in core.read(additional.PRIOR / "filing_identities.json")
    }
    old_annotations = {
        r["cik"]: r for r in core.read(FIRST_REVIEW / "event_annotations.json")
    }
    new_annotations = {
        r["cik"]: r for r in core.read(NEW_REVIEW / "event_annotations.json")
    }
    events = core.read(EXTRACTION / "combined_event_ledger.json")
    rows = []
    for event in events:
        cik = event["cik"]
        row = dict(event)
        row.update(
            selected_filing_metadata=indexes[cik]["metadata"],
            review_author="same agent; independent adjudication pending",
            verified_vendor_label_lineage=False,
            prospective_observation_eligible=None,
            earliest_signal_certified=False,
            support_document_date=None,
            support_evidence_class=None,
            stricter_adjudicated_admitted_support=False,
        )
        if cik not in ASSESSMENTS:
            row.update(
                eligibility_review="quarantined"
                if event["status"] == "quarantined"
                else "no_acquired_event_document",
                chronology_gap=(
                    "No acquired event document; retain frozen group and do not "
                    "substitute another case."
                ),
            )
        else:
            issuer, assessment, candidate, clock, gap, attempt, term = ASSESSMENTS[cik]
            source = next(
                e for e in evidence if e["cik"] == cik and e["attempt"] == attempt
            )
            extraction = (
                EXTRACTION
                if source["source_run"] == str(additional.NEW_RUN)
                else additional.PRIOR
            )
            if source["document_type"] == "html":
                texts = [
                    (
                        "normalized HTML",
                        (extraction / "texts" / f"{attempt:03}-html.txt").read_text(
                            encoding="utf-8"
                        ),
                    )
                ]
            else:
                texts = [
                    (f"PDF page {i + 1}", t)
                    for i, t in enumerate(
                        core.read(extraction / "texts" / f"{attempt:03}-pages.json")
                    )
                ]
            matches = [
                (loc, t, t.lower().find(term.lower()))
                for loc, t in texts
                if term.lower() in t.lower()
            ]
            if not matches:
                raise ValueError(f"Missing cited evidence: {cik} {term}")
            loc, text, pos = matches[0]
            annotation = new_annotations.get(cik) or old_annotations.get(cik)
            support_date = annotation.get("document_date", annotation.get("order_date"))
            orders = [e for e in evidence if e["cik"] == cik and e.get("aaer_observed")]
            row.update(
                issuer=issuer,
                eligibility_review=assessment,
                chronology_candidate=candidate,
                chronology_candidate_clock=clock,
                chronology_gap=gap,
                support_document_date=support_date,
                support_evidence_class="settled_administrative_findings_no_general_admission"
                if orders
                else "complaint_allegations_only",
                support_references=[
                    {
                        k: e[k]
                        for k in [
                            "source_run",
                            "attempt",
                            "source_file",
                            "sha256",
                            "aaer_observed",
                        ]
                    }
                    for e in orders
                ],
                cited_passage={
                    "source_run": source["source_run"],
                    "attempt": attempt,
                    "source_sha256": source["sha256"],
                    "locator": loc,
                    "character_start": max(0, pos - 120),
                    "character_end": min(len(text), pos + 600),
                    "text": text[max(0, pos - 120) : pos + 600],
                },
                selected_filing_risk="potentially_already_public_and_revised"
                if cik == "0001604028"
                else "not_cleared_for_prospective_use",
            )
        # All final dates and event labels remain unresolved, including candidates.
        assert row["first_public_signal"] is None and row["label_available_at"] is None
        assert row["verified_event_id"] is None
        rows.append(row)
    assert len(rows) == 20 and len({r["cik"] for r in rows}) == 20
    output.mkdir(exist_ok=False)
    (output / "reviewer_source.py").write_bytes(Path(__file__).read_bytes())
    core.write(output / "event_review_ledger.json", rows)
    core.write(
        output / "chronology_followup_queue.json",
        [
            {
                "cik": r["cik"],
                "priority": "scope_or_support_decision"
                if r["eligibility_review"] != "accounting_reporting_findings_candidate"
                else "earlier_original_disclosure",
                "task": r["chronology_gap"],
                "url": None,
                "executable": False,
                "quarantined": r["status"] == "quarantined",
            }
            for r in rows
        ],
    )
    counts = {
        status: sum(r["eligibility_review"] == status for r in rows)
        for status in sorted({r["eligibility_review"] for r in rows})
    }
    core.write(
        output / "summary.json",
        {
            "network_requests": 0,
            "event_slots": 20,
            "review_counts": counts,
            "certified_first_signal_dates": 0,
            "label_available_dates": 0,
            "independent_review_complete": False,
            "feasibility_validated": False,
            "model_fits": 0,
        },
    )
    core.write(
        output / "input_binding.json",
        {str(p): result[0] for p, result in bindings.items()},
    )
    table = "\n".join(
        f"| {r.get('issuer', r['cik'])} | {r['eligibility_review']} | "
        f"{r.get('chronology_candidate') or 'unknown'} | "
        f"{r.get('chronology_candidate_clock', 'no source')} |"
        for r in rows
    )
    (output / "CHRONOLOGY_REVIEW.md").write_text(
        "# Disclosure chronology and event eligibility review\n\n"
        "Six cases have explicit accounting/reporting findings candidates "
        "in this same-agent assessment: Magnum Hunter, ModusLink, "
        "BorgWarner, ADS, PPG and Hain. This closes Hain's missing-order "
        "support-class gap; no restatement was required, but the order "
        "contains explicit books/records and accounting-controls findings. "
        "It does not close chronology or vendor-label linkage.\n\n"
        "Kraft/Cadbury, 3M and Dow require target-scope decisions. Sunrise "
        "Solar has allegations only and is excluded from primary positive "
        "support. Eight other slots have no acquired event document; two "
        "remain quarantined. All 20 frozen slots are retained. No case is "
        "certified as prospectively eligible.\n\n"
        "| Issuer / CIK | Preliminary eligibility review | Candidate date "
        "| Clock |\n|---|---|---|---|\n" + table + "\n\n"
        "No earliest-public date or label-availability date is certified. "
        "Issuer-release dates, complaint filing dates, internal decisions, "
        "later narrative months and source retrieval dates are distinct. "
        "PPG's April 19, 2018 release is an additional follow-up lead; its "
        "content and historical availability have not been checked. ADS's "
        "selected filing follows the saved August 2015 release and "
        "coincides with a later restatement: flag potential "
        "already-public/revised data rather than assign a prospective "
        "label.\n\n"
        "The observed support headers for PPG (2019), BorgWarner (2020) "
        "and 3M (2023) cannot supply enforcement-supported knowledge to an "
        "earlier historical training cutoff. They are source annotations "
        "only; no historical evaluation observations were inspected. Other "
        "header dates likewise do not establish exact publication "
        "timestamps. The stricter adjudicated/admitted-only class is not "
        "established by these settled orders.\n\n"
        "Each source-backed assessment has a hashed source reference and "
        "normalized text/page excerpt in event_review_ledger.json. "
        "chronology_followup_queue.json records specific missing-source or "
        "scope tasks with unknown URLs; it is not an executable collection "
        "queue. No inferred URL, collection, case substitution, "
        "feature/label rebuild or model work occurred. Independent "
        "adjudication remains pending.\n",
        encoding="utf-8",
    )
    for p, before in bindings.items():
        if verify_original(p) != before:
            raise ValueError("Review input changed")
    core.write(
        output / "complete.json",
        {
            "status": "same_agent_chronology_review_complete_unresolved_dates",
            "hashes": {
                p.relative_to(output).as_posix(): core.sha(p)
                for p in sorted(output.iterdir())
                if p.is_file()
            },
        },
    )
    return core.read(output / "summary.json")


if __name__ == "__main__":
    output = BASE / (
        "chronology-review-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    )
    print(review(output))
    print(output)
