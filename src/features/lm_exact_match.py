"""Exact filing identity matching; no model or historical dataset access."""

import math
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

import numpy as np
import pandas as pd
from src.evaluation.temporal import parse_filing_dates
from src.features.filing_identity import (
    accession_from_url,
    normalize_accession,
    normalize_cik,
    normalize_form,
)
from src.utils.fingerprints import sha256_json
from src.utils.record_ids import stable_filing_id

COUNTS = (
    "N_Words",
    "N_Negative",
    "N_Positive",
    "N_Uncertainty",
    "N_Litigious",
    "N_StrongModal",
    "N_WeakModal",
    "N_Constraining",
)


def source_record(raw: dict) -> dict:
    def date(value):
        text = str(value).strip()
        if len(text) != 8 or not text.isdigit():
            raise ValueError("invalid source date")
        return datetime.strptime(text, "%Y%m%d").date().isoformat()

    record = {
        "cik": normalize_cik(raw["CIK"]),
        "accession": normalize_accession(raw["ACC_NUM"]),
        "date": date(raw["FILING_DATE"]),
        "form": normalize_form(raw["FORM_TYPE"]),
        "cpr": date(raw["CPR"]) if str(raw.get("CPR", "")).strip() else None,
    }
    for name in COUNTS:
        value = float(raw[name])
        if not math.isfinite(value) or value < 0 or not value.is_integer():
            raise ValueError("invalid LM count")
        record[name] = value
    return record


def read_candidates(
    path: Path, accessions: set[str], *, chunk_size: int = 100_000
) -> list[dict]:
    rows = []
    offset = 0
    for chunk in pd.read_csv(
        path, dtype=str, keep_default_na=False, chunksize=chunk_size
    ):
        for number, raw in enumerate(chunk.to_dict("records"), start=offset + 1):
            compact = str(raw.get("ACC_NUM", "")).strip().replace("-", "")
            if compact not in accessions:
                continue
            normalize_accession(raw["ACC_NUM"])
            normalize_cik(raw["CIK"])
            rows.append(
                {**raw, "_record_number": number, "_raw_sha256": sha256_json(raw)}
            )
        offset += len(chunk)
    return rows


def resolve_rows(rows: list[dict], target: dict) -> tuple[str, dict | None]:
    if not rows:
        return "missing_source", None
    try:
        records = [source_record(row) for row in rows]
    except (ValueError, TypeError, KeyError, OverflowError):
        return "invalid_source", None
    distinct = {sha256_json(record): record for record in records}
    if len(distinct) != 1:
        return "conflicting_source_rows", None
    record = next(iter(distinct.values()))
    if record["date"] > target["date"]:
        return "source_after_target", None
    if record["date"] != target["date"]:
        return "filing_date_mismatch", None
    if record["form"] != target["form"]:
        return "form_mismatch", None
    if record["cpr"] is not None and record["cpr"] != target["cpr"]:
        return "period_mismatch", None
    return "matched", record


def match_filings(targets: pd.DataFrame, candidates: list[dict]) -> pd.DataFrame:
    required = ["cik", "url", "filing_date", "reporting_date", "filing_type"]
    if targets.empty or not set(required).issubset(targets.columns):
        raise ValueError("empty targets or missing identity columns")
    dates = pd.DatetimeIndex(parse_filing_dates(targets["filing_date"]))
    if (dates.year >= 2019).any():
        raise ValueError("development only: filings from 2019 onward rejected")
    groups = defaultdict(list)
    accessions = set()
    for number, row in enumerate(candidates, 1):
        raw = {k: v for k, v in row.items() if not k.startswith("_")}
        accession = normalize_accession(raw["ACC_NUM"])
        cik = normalize_cik(raw["CIK"])
        groups[cik, accession].append(
            {
                **raw,
                "_record_number": row.get("_record_number", number),
                "_raw_sha256": row.get("_raw_sha256", sha256_json(raw)),
            }
        )
        accessions.add(accession)
    ledger, seen = [], set()
    for position, row in enumerate(targets.to_dict("records")):
        result = {
            "target_row": position,
            "filing_id": None,
            "lm_accession": None,
            "lm_source_cik": None,
            "lm_status": "invalid_target",
            "lm_source_date": None,
            "lm_source_form": None,
            "lm_source_cpr": None,
            "lm_source_record_numbers": [],
            "lm_raw_row_hashes": [],
            "lm_identical_duplicates": 0,
            "lm_missing_cpr": False,
            "lm_url_directory_cik_differs": False,
            "lm_availability_basis": None,
            "lm_public_time_verified": False,
            "lm_historical_feature_vintage_verified": False,
            **dict.fromkeys(COUNTS, np.nan),
        }
        try:
            cik = normalize_cik(row["cik"])
            accession = accession_from_url(row["url"])
            form = normalize_form(row["filing_type"])
            reporting = pd.to_datetime(
                row["reporting_date"], format="mixed", dayfirst=True, errors="raise"
            )
            if pd.isna(reporting):
                raise ValueError("missing reporting date")
            filing_id = stable_filing_id(
                cik, row["filing_date"], reporting, row["filing_type"]
            )
        except (ValueError, TypeError, OverflowError):
            ledger.append(result)
            continue
        key = (cik, accession)
        if key in seen:
            raise ValueError("duplicate target CIK/accession")
        seen.add(key)
        directory = urlsplit(str(row["url"])).path.split("/")[4]
        result.update(
            filing_id=filing_id,
            lm_accession=accession,
            lm_url_directory_cik_differs=normalize_cik(directory) != cik,
        )
        rows = sorted(groups.get(key, []), key=lambda r: r["_record_number"])
        result["lm_source_record_numbers"] = [r["_record_number"] for r in rows]
        result["lm_raw_row_hashes"] = [r["_raw_sha256"] for r in rows]
        status, record = resolve_rows(
            rows,
            {
                "date": dates[position].date().isoformat(),
                "form": form,
                "cpr": reporting.date().isoformat(),
            },
        )
        if not rows and accession in accessions:
            status = "cik_mismatch"
        result["lm_status"] = status
        if record is not None:
            result.update({name: record[name] for name in COUNTS})
            result.update(
                lm_source_cik=record["cik"],
                lm_source_date=record["date"],
                lm_source_form=record["form"],
                lm_source_cpr=record["cpr"],
                lm_missing_cpr=record["cpr"] is None,
                lm_identical_duplicates=len(rows) - 1,
                lm_availability_basis="filing_date_only",
            )
        ledger.append(result)
    return pd.DataFrame(ledger)
