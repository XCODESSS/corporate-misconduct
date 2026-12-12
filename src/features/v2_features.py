"""Point-in-time development features added in dataset version 2."""

from __future__ import annotations

import math
import re
from collections import Counter

import numpy as np
import pandas as pd

FILING_DATE_FORMAT = "%d-%m-%Y"
MAX_PRIOR_GAP_DAYS = 550
MIN_INDUSTRY_PEERS = 5
TOKEN_PATTERN = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")


def parse_filing_dates(values: pd.Series) -> pd.Series:
    parsed = pd.to_datetime(values, format=FILING_DATE_FORMAT, errors="coerce")
    if parsed.isna().any():
        raise ValueError(f"invalid filing date count: {int(parsed.isna().sum())}")
    return parsed


def filing_delay_log_days(
    filing_dates: pd.Series, reporting_dates: pd.Series
) -> pd.Series:
    """log(1 + days from period end to filing); NaN when the period end is missing."""
    delay = (parse_filing_dates(filing_dates) - pd.to_datetime(reporting_dates)).dt.days
    return np.log1p(delay.clip(lower=0)).astype(float)


def transition_report_flag(filing_types: pd.Series) -> pd.Series:
    """1.0 for 10-KT transition reports (a fiscal-year change), else 0.0."""
    forms = filing_types.fillna("").astype(str).str.strip().str.upper()
    return forms.eq("10-KT").astype(float)


def _token_counts(text: object) -> Counter:
    if not isinstance(text, str):
        return Counter()
    return Counter(token.lower() for token in TOKEN_PATTERN.findall(text))


def _cosine(left: Counter, right: Counter) -> float:
    left_norm = math.sqrt(sum(v * v for v in left.values()))
    right_norm = math.sqrt(sum(v * v for v in right.values()))
    if not left_norm or not right_norm:
        return float("nan")
    dot = sum(left[token] * right[token] for token in left.keys() & right.keys())
    return dot / (left_norm * right_norm)


def prior_mda_change(frame: pd.DataFrame) -> pd.DataFrame:
    """Compare each MD&A with the same company's previous, earlier-filed MD&A."""
    filing_dates = parse_filing_dates(frame["filing_date"])
    result = pd.DataFrame(
        {
            "has_prior_mda": 0.0,
            "mda_prior_similarity": np.nan,
            "mda_log_length_change": np.nan,
        },
        index=frame.index,
    )
    order = (
        pd.DataFrame({"cik": frame["cik"], "date": filing_dates})
        .sort_values(["cik", "date"], kind="stable")
        .index
    )
    previous_cik, previous_date, previous_counts = None, None, None
    for position in order:
        cik = frame.at[position, "cik"]
        date = filing_dates.at[position]
        counts = _token_counts(frame.at[position, "mda"])
        if (
            cik == previous_cik
            and previous_date < date
            and (date - previous_date).days <= MAX_PRIOR_GAP_DAYS
        ):
            result.at[position, "has_prior_mda"] = 1.0
            result.at[position, "mda_prior_similarity"] = _cosine(
                counts, previous_counts
            )
            current_words = sum(counts.values())
            prior_words = sum(previous_counts.values())
            if current_words and prior_words:
                result.at[position, "mda_log_length_change"] = math.log(
                    current_words / prior_words
                )
        previous_cik, previous_date, previous_counts = cik, date, counts
    return result


def industry_relative_rates(
    frame: pd.DataFrame, columns: tuple[str, ...]
) -> pd.DataFrame:
    """Each rate minus the previous filing year's median for the same 2-digit SIC."""
    sic = frame["sic"].fillna("").astype(str).str.strip()
    valid = sic.str.fullmatch(r"\d{3,4}")
    sic2 = sic.str.zfill(4).str[:2].where(valid)
    years = parse_filing_dates(frame["filing_date"]).dt.year
    previous_year_keys = pd.MultiIndex.from_arrays([sic2, years - 1])
    result = pd.DataFrame(index=frame.index)
    available = None
    for column in columns:
        grouped = frame[column].groupby([sic2, years]).agg(["median", "count"])
        medians = grouped.loc[grouped["count"] >= MIN_INDUSTRY_PEERS, "median"]
        peer_median = medians.reindex(previous_year_keys).to_numpy(dtype=float)
        result[f"{column}_industry_rel"] = (
            frame[column].to_numpy(dtype=float) - peer_median
        )
        if available is None:
            available = ~np.isnan(peer_median)
    result["industry_peer_available"] = available.astype(float)
    return result
