"""v2 folds, serial-fraud exclusion and new-company positives; no fitting."""

import numpy as np
import pandas as pd
from src.evaluation.v2_protocol import FILING_DATE_FORMAT


def parse_filing_dates(values) -> pd.Series:
    """Parse DD-MM-YYYY filing dates; reject any other format."""

    parsed = pd.to_datetime(
        pd.Series(values), format=FILING_DATE_FORMAT, errors="coerce"
    )
    invalid = int(parsed.isna().sum())
    if invalid:
        raise ValueError(f"invalid filing date count: {invalid}")
    return parsed


def _candidate(years: np.ndarray, labels: np.ndarray, test_years: list[int]) -> dict:
    test = np.isin(years, test_years)
    train = years < min(test_years)
    return {
        "fold": int(min(test_years)),
        "test_years": [int(year) for year in test_years],
        "train_n": int(train.sum()),
        "train_positive_n": int(labels[train].sum()),
        "test_n": int(test.sum()),
        "positive_n": int(labels[test].sum()),
    }


def build_folds(
    years: np.ndarray,
    labels: np.ndarray,
    min_positives: int,
    min_single_year_folds: int,
    window: int,
) -> dict:
    """
    Expanding-window folds. Single test years with at least
    min_positives positives are used; if fewer than
    min_single_year_folds qualify, non-overlapping windows of
    `window` years ending at the last year are used instead.
    """

    years = np.asarray(years, dtype=int)
    labels = np.asarray(labels, dtype=int)
    unique = sorted(set(years.tolist()))

    def eligible(candidate: dict) -> bool:
        return candidate["train_n"] > 0 and candidate["positive_n"] >= min_positives

    single = [_candidate(years, labels, [year]) for year in unique]
    folds = [c for c in single if eligible(c)]
    scheme = "single_year"

    if len(folds) < min_single_year_folds:
        scheme = f"{window}_year_windows"
        windows = []
        end = unique[-1]
        while end - window + 1 >= unique[0]:
            windows.append(list(range(end - window + 1, end + 1)))
            end -= window
        windows.reverse()
        candidates = [_candidate(years, labels, w) for w in windows]
        folds = [c for c in candidates if eligible(c)]

    covered = {year for fold in folds for year in fold["test_years"]}
    return {
        "scheme": scheme,
        "folds": folds,
        "uncovered_years": [year for year in unique if year not in covered],
    }


def case_keys(frame: pd.DataFrame) -> pd.Series:
    """One key per AAER case for positive rows; missing for negatives."""

    key = (
        frame["cik"].astype(str)
        + "|"
        + frame["matched_fraud_start"].astype(str)
        + "|"
        + frame["matched_fraud_end"].astype(str)
    )
    return key.where(frame["fraudulent"].eq(1))


def serial_keep_mask(
    keys: pd.Series, train_idx: np.ndarray, test_idx: np.ndarray
) -> np.ndarray:
    """
    Boolean mask over train_idx. False marks a positive training row
    whose AAER case also has a positive row in the test window.
    """

    test_cases = set(keys.iloc[test_idx].dropna())
    return ~keys.iloc[train_idx].isin(test_cases).to_numpy()


def new_company_positives(
    cik: pd.Series,
    labels: np.ndarray,
    train_idx: np.ndarray,
    test_idx: np.ndarray,
) -> np.ndarray:
    """
    Boolean mask over test_idx: positive test rows whose issuer has no
    positive row anywhere in the training window (before exclusion).
    """

    labels = np.asarray(labels, dtype=int)
    prior = set(cik.iloc[train_idx][labels[train_idx] == 1])
    known = cik.iloc[test_idx].isin(prior).to_numpy()
    return (labels[test_idx] == 1) & ~known
