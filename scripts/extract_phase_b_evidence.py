"""Offline source annotation and raw XBRL extraction; no labels or features."""

from __future__ import annotations

import argparse
import io
import re
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import recover_phase_b_sources as core
from bs4 import BeautifulSoup
from pypdf import PdfReader
from revalidate_phase_b_sources import verify_original

VERSION = "phase-b-evidence-v3"
XI = "{http://www.xbrl.org/2003/instance}"
FAMILIES = {
    "Assets": {"Assets"},
    "Liabilities": {"Liabilities"},
    "StockholdersEquity": {"StockholdersEquity"},
    "Revenues_or_SalesRevenueNet": {
        "Revenues",
        "SalesRevenueNet",
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "RevenueFromContractWithCustomerIncludingAssessedTax",
    },
    "NetIncomeLoss": {"NetIncomeLoss"},
    "NetCashProvidedByUsedInOperatingActivities": {
        "NetCashProvidedByUsedInOperatingActivities"
    },
}
KEYWORDS = re.compile(
    r"restat|no longer.*reli|previously disclose|announc|investigation|"
    r"material weakness|without admitting|commission finds|relevant period",
    re.I,
)
DATE_PATTERN = re.compile(
    r"\b(?:January|February|March|April|May|June|July|August|September|October|"
    r"November|December)\s+\d{1,2},?\s+\d{4}\b"
)


def normalize(text):
    return " ".join(text.split())


def evidence_spans(text, locator):
    hits = []
    for match in KEYWORDS.finditer(text):
        start, end = max(0, match.start() - 200), min(len(text), match.end() + 500)
        hits.append(
            {
                "locator": locator,
                "character_start": start,
                "character_end": end,
                "passage": text[start:end],
                "interpretation": "candidate passage; not adjudicated",
            }
        )
    return hits


def index_identity(data, url, sample):
    soup = BeautifulSoup(data, "html.parser")
    text = normalize(soup.get_text(" ", strip=True))
    fields = {}
    for head in soup.select(".infoHead"):
        sibling = head.find_next_sibling()
        fields[head.get_text(strip=True)] = (
            sibling.get_text(strip=True) if sibling else None
        )
    accession = re.search(r"SEC Accession No\.\s*(\d{10}-\d{2}-\d{6})", text)
    form = re.search(r"Form\s+([A-Z0-9/-]+)\s*-", text)
    ciks = re.findall(r"CIK\s*:\s*(\d{10})", text)
    documents = []
    for row in soup.select("table.tableFile tr"):
        cells = row.find_all("td")
        if len(cells) < 5:
            continue
        link = cells[2].find("a", href=True)
        documents.append(
            {
                "sequence": cells[0].get_text(strip=True),
                "description": cells[1].get_text(" ", strip=True),
                "url": urljoin(url, link["href"]) if link else None,
                "form": cells[3].get_text(strip=True),
                "listed_bytes": cells[4].get_text(strip=True),
            }
        )
    observed = accession.group(1).replace("-", "") if accession else None
    observed_form = form.group(1) if form else None
    checks = {
        "accession_matches": observed == sample["accession"],
        "selected_cik_is_filer": sample["cik"] in ciks,
        "filing_date_matches": fields.get("Filing Date") == sample["filing_date"],
        "form_matches": observed_form == sample["filing_type"],
    }
    return {
        "cik": sample["cik"],
        "sample_accession": sample["accession"],
        "observed_accession": observed,
        "observed_form": observed_form,
        "filer_ciks": ciks,
        "metadata": fields,
        "checks": checks,
        "identity_crosscheck_passed": all(checks.values()),
        "documents": documents,
        "accepted_timezone": "raw EDGAR string; timezone convention not checked",
        "historical_public_availability": None,
        "availability_note": "Current index metadata does not prove first publication",
    }


def parse_xbrl(data):
    if b"<!doctype" in data.lower() or b"<!entity" in data.lower():
        raise ValueError("XML entity/doctype declarations forbidden")
    namespaces = list(ET.iterparse(io.BytesIO(data), events=["start-ns"]))
    prefixes = {uri: prefix for _, (prefix, uri) in namespaces}
    tree = ET.fromstring(data)
    if tree.tag != XI + "xbrl":
        raise ValueError("Not an XBRL instance")
    contexts = {}
    for context in tree.findall(XI + "context"):
        key = context.attrib["id"]
        if key in contexts:
            raise ValueError("Duplicate context ID")
        identifier = context.find(".//" + XI + "identifier")
        period = context.find(XI + "period")
        dimensions = [
            ET.tostring(x, encoding="unicode")
            for x in context.iter()
            if x.tag.endswith(("}explicitMember", "}typedMember"))
        ]
        contexts[key] = {
            "identifier": (identifier.text or "").strip()
            if identifier is not None
            else None,
            "identifier_raw": identifier.text if identifier is not None else None,
            "identifier_scheme": identifier.get("scheme")
            if identifier is not None
            else None,
            "period": {
                x.tag.removeprefix(XI): x.text.strip() if x.text else x.text
                for x in period
            }
            if period is not None
            else {},
            "period_raw": {x.tag.removeprefix(XI): x.text for x in period}
            if period is not None
            else {},
            "dimensions": dimensions,
            "context_xml_parser_serialized": ET.tostring(context, encoding="unicode"),
        }
    units = {}
    for unit in tree.findall(XI + "unit"):
        if unit.attrib["id"] in units:
            raise ValueError("Duplicate unit ID")
        units[unit.attrib["id"]] = {
            "unit_xml_parser_serialized": ET.tostring(unit, encoding="unicode"),
            "measures": [(x.text or "").strip() for x in unit.iter(XI + "measure")],
            "measure_values_raw": [x.text for x in unit.iter(XI + "measure")],
            "is_divide": unit.find(XI + "divide") is not None,
        }
    dei = {}
    facts = []
    for ordinal, node in enumerate(tree):
        namespace, _, local = (
            node.tag[1:].partition("}")
            if node.tag.startswith("{")
            else ("", "", node.tag)
        )
        if re.fullmatch(
            r"http://(?:xbrl.sec.gov|xbrl.us)/dei/\d{4}-\d{2}-\d{2}", namespace
        ):
            dei.setdefault(local, []).append(
                {"value": node.text, "context_ref": node.get("contextRef")}
            )
        if not node.get("unitRef"):
            continue
        context = contexts.get(node.get("contextRef"))
        unit = units.get(node.get("unitRef"))
        raw = node.text
        nil = node.get("{http://www.w3.org/2001/XMLSchema-instance}nil") == "true"
        try:
            number = Decimal(raw) if raw is not None and not nil else None
            numeric_valid = number is not None and number.is_finite()
        except InvalidOperation:
            numeric_valid = False
        family = next(
            (
                k
                for k, names in FAMILIES.items()
                if local in names
                and re.fullmatch(
                    r"http://(?:fasb.org|xbrl.us)/us-gaap/\d{4}-\d{2}-\d{2}", namespace
                )
            ),
            None,
        )
        facts.append(
            {
                "ordinal": ordinal,
                "raw_tag_expanded": node.tag,
                "raw_tag": f"{prefixes.get(namespace, '')}:{local}",
                "taxonomy_namespace": namespace,
                "value_raw": raw,
                "nil": nil,
                "numeric_valid": numeric_valid,
                "decimals": node.get("decimals"),
                "precision": node.get("precision"),
                "context_ref": node.get("contextRef"),
                "unit_ref": node.get("unitRef"),
                "context_found": context is not None,
                "unit_found": unit is not None,
                "concept_family_candidate": family,
            }
        )
    return {
        "dei": dei,
        "contexts": contexts,
        "units": units,
        "namespace_bindings": [pair for _, pair in namespaces],
        "facts": facts,
    }


def dei_value(parsed, name, cik=None):
    rows = parsed["dei"].get(name, [])
    if cik is not None:
        rows = [
            r
            for r in rows
            if (context := parsed["contexts"].get(r["context_ref"], {})).get(
                "identifier"
            )
            == cik
            and not context.get("dimensions")
        ]
    values = {
        r["value"].strip() if isinstance(r["value"], str) else r["value"] for r in rows
    }
    return next(iter(values)) if len(values) == 1 else None


def financial_coverage(parsed, sample, index, url):
    accession = sample["accession"]
    document_type = dei_value(parsed, "DocumentType")
    period_end = dei_value(parsed, "DocumentPeriodEndDate")
    identity = {
        "cik_matches": dei_value(parsed, "EntityCentralIndexKey", sample["cik"])
        == sample["cik"],
        "form_matches": document_type == sample["filing_type"],
        "accession_url_matches": f"/{accession}/" in urlsplit(url).path,
        "instance_listed_on_selected_index": bool(index)
        and any(d["url"] == url for d in index["documents"]),
        "period_end_matches_index": bool(index)
        and period_end == index["metadata"].get("Period of Report"),
        "selected_index_identity_passed": bool(index)
        and index["identity_crosscheck_passed"],
    }
    families = {}
    for family in FAMILIES:
        candidates = []
        for fact in parsed["facts"]:
            if fact["concept_family_candidate"] != family or not fact["numeric_valid"]:
                continue
            context = parsed["contexts"].get(fact["context_ref"], {})
            unit = parsed["units"].get(fact["unit_ref"], {})
            period = context.get("period", {})
            end = period.get("endDate", period.get("instant"))
            annual = "instant" in period
            if "startDate" in period and "endDate" in period:
                days = (
                    date.fromisoformat(period["endDate"])
                    - date.fromisoformat(period["startDate"])
                ).days
                annual = 330 <= days <= 400
            if (
                context.get("identifier") == sample["cik"]
                and not context.get("dimensions")
                and unit.get("measures") == ["iso4217:USD"]
                and not unit.get("is_divide")
                and annual
            ):
                candidates.append(
                    {
                        "fact_ordinal": fact["ordinal"],
                        "raw_tag": fact["raw_tag"],
                        "value_raw": fact["value_raw"],
                        "period": period,
                        "current_report_period": end == period_end,
                    }
                )
        current = [c for c in candidates if c["current_report_period"]]
        prior = [c for c in candidates if not c["current_report_period"]]
        families[family] = {
            "current_candidates": current,
            "other_period_candidates": prior,
            "status": "raw_candidates_present"
            if current
            else "missing_current_candidate",
            "mapping_review": "pending; alternatives/duplicates not resolved",
            "prior_version_note": (
                "Prior values repeated in this submission, not original prior filings"
            ),
        }
    return {
        "cik": sample["cik"],
        "accession": accession,
        "dei": parsed["dei"],
        "identity_checks": identity,
        "identity_crosscheck_passed": all(identity.values()),
        "families": families,
        "amendment_flag": dei_value(parsed, "AmendmentFlag"),
        "feature_construction": False,
        "historical_availability_verified": False,
    }


def extract(revalidation, output):
    revalidation_hash, revalidation_completion = verify_original(revalidation)
    summary = core.read(revalidation / "summary.json")
    original = Path(summary["original_run"])
    original_hash, original_completion = verify_original(original)
    if original_hash != summary["original_completion_sha256"]:
        raise ValueError("Revalidation/original binding differs")
    binding = core.read(original / "input_binding.json")
    sample = {r["cik"]: r for r in binding["sample"]}
    records = core.read(revalidation / "source_metadata.json")
    output.mkdir(parents=True, exist_ok=False)
    (output / "extractor_source.py").write_bytes(Path(__file__).read_bytes())
    (output / "texts").mkdir()
    (output / "xbrl").mkdir()
    indexes, xbrls, evidence, source_inventory = {}, [], [], []
    for record in records:
        if not record["usable"]:
            source_inventory.append(
                {**record, "extraction_status": "unresolved_response"}
            )
            continue
        body = core.safe_path(original, record["source_file"])
        if core.sha(body) != record["sha256"]:
            raise ValueError("Source changed")
        data = body.read_bytes()
        identity = {
            k: record[k] for k in ["attempt", "cik", "url", "sha256", "source_file"]
        }
        source_inventory.append(
            {
                **identity,
                "document_type": record["document_type"],
                "extraction_status": "parsed",
                "parser_version": VERSION,
            }
        )
        if record["url"].endswith("-index.htm"):
            index = index_identity(data, record["url"], sample[record["cik"]])
            indexes[record["cik"]] = {**index, **identity}
        elif record["document_type"] == "xbrl":
            xbrls.append((identity, parse_xbrl(data)))
        elif record["document_type"] == "pdf":
            reader = PdfReader(io.BytesIO(data), strict=True)
            pages = [normalize(page.extract_text() or "") for page in reader.pages]
            core.write(output / "texts" / f"{record['attempt']:03}-pages.json", pages)
            first = pages[0]
            aaer = re.search(
                r"ACCOUNTING AND AUDITING ENFORCEMENT Release No\.\s*(\d+)", first
            )
            proceeding = re.search(r"File No\.\s*([\d-]+)", first)
            release = re.findall(
                r"Release No\.\s*(\d+)\s*/\s*([A-Za-z]+\s+\d+,\s+\d{4})", first
            )
            passages = [
                span
                for i, text in enumerate(pages)
                for span in evidence_spans(text, f"PDF page {i + 1}, normalized text")
            ]
            evidence.append(
                {
                    **identity,
                    "document_type": "pdf",
                    "page_count": len(pages),
                    "aaer_observed": aaer.group(1) if aaer else None,
                    "administrative_file_observed": proceeding.group(1)
                    if proceeding
                    else None,
                    "release_header_candidates": release,
                    "header_text": first,
                    "procedural_class_candidate": "settled_administrative_findings"
                    if "Offer" in " ".join(pages[:2])
                    and "Commission finds" in " ".join(pages[:3])
                    else "unresolved",
                    "admission_language": "without admitting or denying"
                    if "without admitting or denying" in " ".join(pages[:2])
                    else None,
                    "passages": passages,
                    "first_public_signal": None,
                    "label_available_at": None,
                    "event_link_review": "pending; vendor-label lineage unknown",
                }
            )
        else:
            soup = BeautifulSoup(data, "html.parser")
            for element in soup(["script", "style", "nav", "header", "footer"]):
                element.decompose()
            main = soup.find("main") or soup
            text = normalize(main.get_text(" ", strip=True))
            (output / "texts" / f"{record['attempt']:03}-html.txt").write_text(
                text, encoding="utf-8"
            )
            links = [
                {
                    "text": normalize(a.get_text(" ", strip=True)),
                    "url": urljoin(record["url"], a["href"]),
                }
                for a in main.find_all("a", href=True)
            ]
            evidence.append(
                {
                    **identity,
                    "document_type": "html",
                    "links": links,
                    "date_mentions": [m.group() for m in DATE_PATTERN.finditer(text)],
                    "passages": evidence_spans(text, "normalized HTML text offsets"),
                    "first_public_signal": None,
                    "label_available_at": None,
                    "publication_date_status": "date mentions; interpretation pending",
                    "event_link_review": "pending",
                }
            )
    coverage = []
    raw_count = 0
    for identity, parsed in xbrls:
        cik = identity["cik"]
        result = financial_coverage(
            parsed, sample[cik], indexes.get(cik), identity["url"]
        )
        coverage.append({**identity, **result})
        core.write(
            output / "xbrl" / f"{identity['attempt']:03}-contexts-units.json",
            {k: v for k, v in parsed.items() if k != "facts"},
        )
        with (output / "xbrl" / f"{identity['attempt']:03}-facts.jsonl").open(
            "x", encoding="utf-8"
        ) as stream:
            for fact in parsed["facts"]:
                stream.write(
                    core.json.dumps(
                        {**identity, "accession": sample[cik]["accession"], **fact},
                        ensure_ascii=False,
                    )
                    + "\n"
                )
        raw_count += len(parsed["facts"])
    # Preserve every sample slot, including issuers without any acquired instance.
    by_cik = {c["cik"]: c for c in coverage}
    financial_slots = [
        by_cik.get(
            cik,
            {
                "cik": cik,
                "accession": row["accession"],
                "identity_crosscheck_passed": False,
                "status": "selected instance not acquired; no replacement",
                "families": {},
            },
        )
        for cik, row in sample.items()
    ]
    events = [
        {
            "cik": cik,
            "provisional_group": row["key"],
            "evidence_attempts": [e["attempt"] for e in evidence if e["cik"] == cik],
            "status": "quarantined"
            if cik in binding["request_manifest"]["scope"]["quarantined_event_ciks"]
            else "adjudication_pending",
            "first_public_signal": None,
            "label_available_at": None,
            "verified_event_id": None,
        }
        for cik, row in sample.items()
        if row["kind"] == "positive"
    ]
    core.write(output / "source_inventory.json", source_inventory)
    core.write(output / "filing_identities.json", list(indexes.values()))
    core.write(output / "document_evidence.json", evidence)
    core.write(output / "financial_coverage.json", financial_slots)
    core.write(output / "event_ledger.json", events)
    counts = {
        "network_requests": 0,
        "parser_version": VERSION,
        "sample_slots": len(sample),
        "event_slots": len(events),
        "filing_index_identity_passed": sum(
            i["identity_crosscheck_passed"] for i in indexes.values()
        ),
        "filing_indexes": len(indexes),
        "xbrl_instances": len(xbrls),
        "xbrl_identity_passed": sum(c["identity_crosscheck_passed"] for c in coverage),
        "raw_numeric_fact_records": raw_count,
        "six_families_current_candidates": sum(
            all(f["current_candidates"] for f in c["families"].values())
            for c in coverage
        ),
        "pdf_documents": sum(e["document_type"] == "pdf" for e in evidence),
        "other_html_documents": sum(e["document_type"] == "html" for e in evidence),
        "event_adjudication_complete": False,
        "independent_review_complete": False,
        "feasibility_validated": False,
        "model_fits": 0,
        "original_completion_sha256": original_hash,
        "revalidation_completion_sha256": revalidation_hash,
        "extractor_sha256": core.sha(Path(__file__)),
    }
    if verify_original(original) != (original_hash, original_completion):
        raise ValueError("Original changed during extraction")
    if verify_original(revalidation) != (revalidation_hash, revalidation_completion):
        raise ValueError("Revalidation changed during extraction")
    core.write(output / "summary.json", counts)
    core.write(
        output / "review_status.json",
        {
            "status": "independent_review_pending",
            "reviewer": None,
            "review_subset_ciks": binding["request_manifest"]["review_subset_ciks"],
            "notes": "Machine extraction does not close the independent review gate",
        },
    )
    with (output / "EXTRACTION.md").open("x", encoding="utf-8") as stream:
        stream.write(
            "# Offline evidence extraction\n\n"
            "Filing identities crosschecked: "
            f"{counts['filing_index_identity_passed']}/{len(indexes)}. "
            "XBRL identities crosschecked: "
            f"{counts['xbrl_identity_passed']}/{len(xbrls)}. "
            f"Raw numeric fact records: {raw_count}.\n\n"
            f"Six current-period concept families have raw candidates in "
            f"{counts['six_families_current_candidates']}/{len(xbrls)} "
            "acquired instances, "
            "out of 30 sampled issuers. Candidate mappings, duplicates, dimensions "
            "and financial-statement scope require review; no features were built. "
            "Prior values repeated in a later submission are not original prior "
            "filing versions and must not be backfilled.\n\n"
            "Six administrative orders and five other HTML sources were extracted "
            "with PDF page or normalized-text offsets. Document date mentions are "
            "candidates; first-public-signal and label-availability fields remain "
            "unknown. Earlier references require tracing. All 20 provisional event "
            "slots and 30 financial slots are preserved. Missing records were not "
            "replaced. Later enforcement orders are annotation sources for selected "
            "pre-2019 groups, not historical evaluation observations.\n\n"
            "No network requests, raw vendor labels, historical evaluation data, "
            "feature construction or model fits. Original and revalidation manifests "
            "verified before and after. Independent review and prospective "
            "feasibility remain open.\n"
        )
    core.write(
        output / "complete.json",
        {
            "status": "offline_raw_extraction_complete_review_pending",
            "network_requests": 0,
            "hashes": {
                p.relative_to(output).as_posix(): core.sha(p)
                for p in sorted(output.rglob("*"))
                if p.is_file()
            },
        },
    )
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revalidation", required=True, type=Path)
    args = parser.parse_args()
    path = args.revalidation.resolve()
    if not path.is_relative_to(core.ROOT / "reports/prospective_feasibility"):
        parser.error("Input must be in reports/prospective_feasibility")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = path.parent / f"evidence-extraction-{stamp}"
    counts = extract(path, output)
    print(f"Report: {output}")
    print(core.json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
