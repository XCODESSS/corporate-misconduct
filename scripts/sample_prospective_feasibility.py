"""Offline metadata-only sampling; no model, feature, or network operations."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
import uuid
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

import pyarrow.parquet as pq

RUN = "27571c3763cfdf4f04466ab37a81aa19da9f7b14c358e8b6130100fc0943b79f"
EXPECTED_HASH = "4ab8e12130e09dc8d0b6cb89c41e3ab62fd7879767caf63e55e9842f089b113d"
POINTER = "configs/development_input.json"
CANDIDATE = f"reports/lm_filing_repair/{RUN}/trainval_features.parquet"
REQUIRED = [
    "cik",
    "filing_date",
    "reporting_date",
    "filing_type",
    "filing_year",
    "fraudulent",
    "url",
    "lm_accession",
    "matched_fraud_start",
    "matched_fraud_end",
]
OPTIONAL = ["certainty_start", "certainty_end"]
STRATA = [("2009-2013", 2009, 2013), ("2014-2018", 2014, 2018)]
CONTRACT = {
    "version": "prospective-sampling-v1",
    "seed": 52,
    "positive_groups_per_stratum": 10,
    "backgrounds_per_stratum": 5,
    "strata": STRATA,
    "required_columns": REQUIRED,
    "optional_columns": OPTIONAL,
    "max_seconds": 900,
    "candidate": CANDIDATE,
    "ranking": "sha256(UTF8(52|kind|stratum|key)); canonical-key tie break",
    "issuer_policy": "one issuer overall; positive strata first, then backgrounds",
    "filing_dates": "DD-MM-YYYY or ISO YYYY-MM-DD; no heuristic parsing",
    "accessions": "18 digits; accept dashed source representation and remove dashes",
    "event_identity": "provisional CIK|matched-start|matched-end, not verified event",
    "training_authorized": False,
    "network_authorized": False,
}


def digest(value):
    return hashlib.sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode()
    ).hexdigest()


def file_hash(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def write_json(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


def parse_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        if re.fullmatch(r"\d{2}-\d{2}-\d{4}", value):
            return datetime.strptime(value, "%d-%m-%Y").date()
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            return date.fromisoformat(value)
    raise ValueError("missing or unrecognized date")


def rank(kind, stratum, key):
    return hashlib.sha256(f"52|{kind}|{stratum}|{key}".encode()).hexdigest()


def build_selection(rows):
    groups = defaultdict(list)
    backgrounds = []
    forms = Counter()
    seen = set()
    excluded = []
    for index, row in enumerate(rows):
        cik = str(row["cik"]).removesuffix(".0")
        if not re.fullmatch(r"\d{1,10}", cik):
            raise ValueError(f"invalid CIK at row {index}")
        cik = cik.zfill(10)
        filed = parse_date(row["filing_date"])
        reported = parse_date(row["reporting_date"])
        if filed.year >= 2019 or filed.year != row["filing_year"]:
            raise ValueError(f"invalid development boundary/year at row {index}")
        form = str(row["filing_type"]).strip().upper()
        accession = str(row["lm_accession"])
        if not re.fullmatch(r"\d{10}-\d{2}-\d{6}|\d{18}", accession):
            raise ValueError(f"invalid accession at row {index}")
        accession = accession.replace("-", "")
        if not form or not isinstance(row["url"], str) or not row["url"].strip():
            raise ValueError(f"missing form/URL at row {index}")
        if row["fraudulent"] not in (0, 1):
            raise ValueError(f"invalid source label at row {index}")
        filing_id = digest(
            {
                "cik": cik,
                "filing_date": filed.isoformat(),
                "reporting_date": reported.isoformat(),
                "filing_type": form,
            }
        )
        if filing_id in seen:
            raise ValueError("duplicate filing identity")
        seen.add(filing_id)
        forms[form] += 1
        base = {
            "cik": cik,
            "filing_date": filed.isoformat(),
            "reporting_date": reported.isoformat(),
            "filing_type": form,
            "accession": accession,
            "filing_id": filing_id,
            "url": row["url"],
            "source_row": index,
            "existing_label": row["fraudulent"],
        }
        if row["fraudulent"] == 1:
            try:
                start = parse_date(row["matched_fraud_start"])
                end = parse_date(row["matched_fraud_end"])
                if start > end:
                    raise ValueError("reversed period")
            except (ValueError, TypeError):
                excluded.append({"filing_id": filing_id, "reason": "invalid_period"})
                continue
            key = f"{cik}|{start.isoformat()}|{end.isoformat()}"
            groups[key].append(base)
        elif 2009 <= filed.year <= 2018:
            backgrounds.append(base)

    candidates = []
    for key, members in sorted(groups.items()):
        eligible = [
            m for m in members if "2009-01-01" <= m["filing_date"] <= "2018-12-31"
        ]
        if not eligible:
            excluded.append({"key": key, "reason": "no_pilot_window_filing"})
            continue
        anchor = min(eligible, key=lambda x: (x["filing_date"], x["filing_id"]))
        candidates.append(
            {
                **anchor,
                "kind": "positive",
                "key": key,
                "member_filing_ids": sorted(m["filing_id"] for m in members),
            }
        )
    for row in backgrounds:
        key = f"{row['cik']}|{row['accession']}|{row['filing_date']}"
        candidates.append(
            {
                **row,
                "kind": "background",
                "key": key,
                "member_filing_ids": [row["filing_id"]],
            }
        )

    ordering, selected, counts = [], [], []
    used_issuers = set()
    for kind, limit in [("positive", 10), ("background", 5)]:
        for stratum, lo, hi in STRATA:
            pool = [
                dict(c)
                for c in candidates
                if c["kind"] == kind and lo <= int(c["filing_date"][:4]) <= hi
            ]
            for item in pool:
                item.update(
                    stratum=stratum, rank_sha256=rank(kind, stratum, item["key"])
                )
            pool.sort(key=lambda c: (c["rank_sha256"], c["key"]))
            taken = 0
            for item in pool:
                if item["cik"] in used_issuers:
                    reason = "issuer_already_selected"
                elif taken >= limit:
                    reason = "quota_reached"
                else:
                    reason = "selected"
                    selected.append(item)
                    used_issuers.add(item["cik"])
                    taken += 1
                ordering.append(
                    {
                        "kind": kind,
                        "stratum": stratum,
                        "key": item["key"],
                        "rank_sha256": item["rank_sha256"],
                        "disposition": reason,
                    }
                )
            counts.append(
                {
                    "kind": kind,
                    "stratum": stratum,
                    "candidates": len(pool),
                    "selected": taken,
                    "unfilled_slots": limit - taken,
                }
            )
    return selected, {
        "input_rows": len(rows),
        "forms": dict(sorted(forms.items())),
        "provisional_period_groups": len(groups),
        "strata": counts,
        "invalid_or_outside_groups": excluded,
        "full_selection_order": ordering,
    }


def run(root, stage):
    root = root.resolve()
    paths = {name: (root / name).resolve() for name in [POINTER, CANDIDATE]}
    for path in paths.values():
        if not path.is_relative_to(root):
            raise ValueError("input path escapes workspace")
    pointer_path, candidate = paths[POINTER], paths[CANDIDATE]
    complete_path = candidate.parent / "complete.json"
    pointer_hash = file_hash(pointer_path)
    pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
    if pointer["digest"] != digest({k: v for k, v in pointer.items() if k != "digest"}):
        raise ValueError("pointer digest mismatch")
    if pointer["candidate_path"] != CANDIDATE or pointer["repair_run_id"] != RUN:
        raise ValueError("pointer does not identify approved input")
    if (
        pointer["candidate_sha256"] != EXPECTED_HASH
        or file_hash(candidate) != EXPECTED_HASH
    ):
        raise ValueError("candidate fingerprint mismatch")
    complete_hash = file_hash(complete_path)
    if complete_hash != pointer["repair_complete_sha256"]:
        raise ValueError("completion fingerprint mismatch")
    complete = json.loads(complete_path.read_text(encoding="utf-8"))
    if (
        complete["run_id"] != RUN
        or complete["status"] != "checked_retrospective_candidate"
        or complete["hashes"][candidate.name] != EXPECTED_HASH
    ):
        raise ValueError("completion identity mismatch")
    parquet = pq.ParquetFile(candidate)
    missing = sorted(set(REQUIRED) - set(parquet.schema_arrow.names))
    schema = {
        "columns": [
            {"name": field.name, "type": str(field.type)}
            for field in parquet.schema_arrow
        ],
        "rows": parquet.metadata.num_rows,
        "missing_required": missing,
        "missing_optional": sorted(set(OPTIONAL) - set(parquet.schema_arrow.names)),
    }
    write_json(stage / "schema_inventory.json", schema)
    if missing:
        raise ValueError(f"missing required sampling metadata: {missing}")
    columns = REQUIRED + [c for c in OPTIONAL if c in parquet.schema_arrow.names]
    rows = parquet.read(columns=columns).to_pylist()
    if len(rows) != pointer["rows"]:
        raise ValueError("row count mismatch")
    selected, exclusions = build_selection(rows)
    if file_hash(candidate) != EXPECTED_HASH or file_hash(pointer_path) != pointer_hash:
        raise ValueError("input changed during sampling")
    if file_hash(complete_path) != complete_hash:
        raise ValueError("completion changed during sampling")
    identities = {
        "candidate": CANDIDATE,
        "candidate_sha256": EXPECTED_HASH,
        "pointer": POINTER,
        "pointer_sha256": pointer_hash,
        "pointer_digest": pointer["digest"],
        "complete_sha256": complete_hash,
        "helper_sha256": file_hash(Path(__file__)),
        "projected_columns": columns,
    }
    manifest = {"contract": CONTRACT, "inputs": identities, "selected": selected}
    manifest_id = digest(manifest)
    manifest["digest"] = manifest_id
    write_json(stage / "input_identity.json", identities)
    write_json(stage / "selection_manifest.json", manifest)
    write_json(stage / "exclusions.json", exclusions)
    fields = [
        "kind",
        "stratum",
        "cik",
        "key",
        "filing_date",
        "filing_type",
        "accession",
        "filing_id",
        "existing_label",
        "url",
        "rank_sha256",
    ]
    with (stage / "sample.csv").open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(selected)
    quarterly = sum(v for k, v in exclusions["forms"].items() if k.startswith("10-Q"))
    report = [
        "# Prospective feasibility sampling preflight",
        "",
        "Status: local metadata sampling complete; no source collection or training.",
        f"Manifest: `{manifest_id}`.",
        "",
        f"Verified rows: {len(rows):,}. Selected unique issuers: {len(selected)}.",
        f"Observed forms: {exclusions['forms']}. Quarterly filing rows: {quarterly}.",
        "",
        "| Pool | Stratum | Candidates | Selected | Unfilled |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for item in exclusions["strata"]:
        report.append(
            f"| {item['kind']} | {item['stratum']} | {item['candidates']} | "
            f"{item['selected']} | {item['unfilled_slots']} |"
        )
    report.extend(
        [
            "",
            "## Interpretation and limits",
            "",
            "Positive slots are provisional CIK/period groups, not verified events.",
            "Backgrounds are not proven clean. Labels were not re-adjudicated.",
            "Absent quarterly coverage must be established separately.",
            "No text or model-feature values were parsed; no network requests,",
            "and no historical evaluation or raw/interim source data were opened.",
            "The full candidate was read as opaque bytes for pre/post hashing.",
            "Period certainty fields were projected but did not affect selection.",
            "Failed later source matches remain in the sample; no replacements.",
            "This cannot establish performance or a universal maturity lag.",
            "Phase B collection requires separate review and authorization.",
            "",
        ]
    )
    (stage / "PREFLIGHT.md").write_text("\n".join(report), encoding="utf-8")
    hashes = {p.name: file_hash(p) for p in stage.iterdir() if p.is_file()}
    write_json(
        stage / "complete.json",
        {
            "status": "metadata_sampling_complete",
            "digest": manifest_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "hashes": hashes,
            "training_performed": False,
            "network_requests": 0,
        },
    )
    destination = stage.parent / f"sampling-{manifest_id}"
    if destination.exists():
        raise FileExistsError("immutable destination already exists")
    stage.rename(destination)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--worker-stage", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.worker_stage:
        stage = args.worker_stage.resolve()
        expected_parent = (root / "reports/prospective_feasibility").resolve()
        if stage.parent != expected_parent or not stage.name.startswith("attempt-"):
            raise ValueError("invalid staging path")
        print(run(root, stage))
        return
    if not args.execute:
        parser.error(
            "sampling requires --execute; no collection or fitting is supported"
        )
    base = root / "reports/prospective_feasibility"
    base.mkdir(parents=True, exist_ok=True)
    stage = base / f"attempt-{uuid.uuid4().hex}"
    stage.mkdir()
    try:
        result = subprocess.run(
            [
                sys.executable,
                str(Path(__file__).resolve()),
                "--worker-stage",
                str(stage),
            ],
            timeout=CONTRACT["max_seconds"],
            capture_output=True,
            text=True,
        )
        if result.returncode:
            raise RuntimeError(result.stderr)
        print(result.stdout.strip())
    except Exception as exc:
        if stage.exists():
            write_json(
                stage / "failure.json",
                {
                    "status": "incomplete",
                    "error": str(exc),
                    "type": type(exc).__name__,
                },
            )
        raise


if __name__ == "__main__":
    main()
