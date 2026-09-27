"""Report development LM key coverage without rebuilding features."""

from pathlib import Path

import pandas as pd
from src.evaluation.temporal import parse_filing_dates


def audit_lm_source(frame: pd.DataFrame, source: Path) -> dict:
    dates = pd.DatetimeIndex(parse_filing_dates(frame["filing_date"]))
    if frame.empty or (dates.year >= 2019).any():
        raise ValueError("empty development input or filings from 2019 onward")
    if frame[["cik", "reporting_year"]].isna().any().any():
        raise ValueError("missing LM lookup key")
    ciks = frame["cik"].astype(str).str.removesuffix(".0").str.zfill(10)
    years = pd.to_numeric(frame["reporting_year"], errors="raise")
    if not (years % 1 == 0).all():
        raise ValueError("noninteger reporting year")
    keys = list(zip(ciks, years.astype(int), strict=True))
    needed = set(keys)
    first = {}
    duplicate_rows = invalid_dates = 0
    for chunk in pd.read_csv(
        source, usecols=["CIK", "FILING_DATE"], dtype={"CIK": str}, chunksize=100_000
    ):
        source_dates = pd.to_datetime(
            chunk["FILING_DATE"].astype(str), format="%Y%m%d", errors="coerce"
        )
        invalid_dates += int(source_dates.isna().sum())
        source_ciks = (
            chunk["CIK"].astype(str).str.extract(r"(\d+)", expand=False).str.zfill(10)
        )
        for cik, date in zip(source_ciks, source_dates, strict=True):
            if pd.isna(date):
                continue
            key = (cik, date.year)
            if key not in needed:
                continue
            if key in first:
                duplicate_rows += 1
            else:
                first[key] = date
    matched = late = same = different = 0
    for key, target_date in zip(keys, dates, strict=True):
        if key not in first:
            continue
        matched += 1
        late += int(first[key] > target_date)
        same += int(first[key] == target_date)
        different += int(first[key] != target_date)
    return {
        "matched_rows": matched,
        "unmatched_rows": len(frame) - matched,
        "duplicate_required_source_rows": duplicate_rows,
        "invalid_source_dates": invalid_dates,
        "same_source_date_rows": same,
        "different_source_date_rows": different,
        "later_source_rows": late,
        "exact_filing_identity_verified": False,
        "selection_rule": "first source row per CIK and source filing year",
    }
