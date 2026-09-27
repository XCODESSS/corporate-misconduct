"""Pure development-only quality and chronology inventory; no fitting."""

import math

import numpy as np
import pandas as pd
from src.evaluation.temporal import parse_filing_dates
from src.utils.fingerprints import sha256_json
from src.utils.record_ids import stable_filing_id

IDENTITY = ["cik", "filing_date", "reporting_date", "filing_type"]
METADATA = IDENTITY + [
    "filing_year",
    "reporting_year",
    "fraudulent",
    "mda_text_available",
]


def summarize_development(frame: pd.DataFrame, features: list[str]) -> dict:
    required = list(dict.fromkeys(METADATA + features))
    missing = sorted(set(required) - set(frame.columns))
    if missing or frame.empty:
        raise ValueError(f"empty dataset or missing columns: {missing}")
    if frame[IDENTITY].isna().any().any():
        raise ValueError("missing identity value")
    for name in ("cik", "filing_type"):
        if frame[name].astype(str).str.strip().eq("").any():
            raise ValueError("empty identity value")
    dates = parse_filing_dates(frame["filing_date"])
    years = pd.DatetimeIndex(dates).year.to_numpy()
    if (years >= 2019).any():
        raise ValueError("development audit rejects filings from 2019 onward")
    if not np.array_equal(years, frame["filing_year"].to_numpy()):
        raise ValueError("filing year mismatch")
    if not frame["fraudulent"].isin([0, 1]).all():
        raise ValueError("labels must be binary")
    ids = [
        stable_filing_id(*row)
        for row in frame[IDENTITY].itertuples(index=False, name=None)
    ]
    x = frame[features].apply(pd.to_numeric, errors="raise")
    y = frame["fraudulent"].to_numpy(dtype=int)
    folds = []
    for year in sorted(set(years)):
        train = np.flatnonzero(years < year)
        test = np.flatnonzero(years == year)
        positives = int(y[test].sum())
        reason = (
            "no_training_rows"
            if not len(train)
            else "fewer_than_30_positives"
            if positives < 30
            else "eligible"
        )
        fold = {
            "year": int(year),
            "train_n": len(train),
            "test_n": len(test),
            "positive_n": positives,
            "prevalence": positives / len(test),
            "eligible": reason == "eligible",
            "reason": reason,
            "queue_n": max(1, math.ceil(0.05 * len(test))),
            "test_min": str(dates[test].min()),
            "test_max": str(dates[test].max()),
            "train_max": str(dates[train].max()) if len(train) else None,
            "calibration_status": "no_training_rows",
        }
        if len(train):
            if dates[train].max() >= dates[test].min():
                raise ValueError("temporal overlap")
            ordered = np.sort(years[train], kind="stable")
            position = min(max(1, math.ceil(len(train) * 0.8)), len(train) - 1)
            boundary = ordered[position]
            fit = train[years[train] < boundary]
            calibration = train[years[train] >= boundary]
            status = (
                "empty_partition"
                if not len(fit) or not len(calibration)
                else "single_class_partition"
                if len(np.unique(y[fit])) < 2 or len(np.unique(y[calibration])) < 2
                else "ready"
            )
            fold.update(
                calibration_status=status,
                calibration_start_year=int(boundary),
                fit_n=len(fit),
                calibration_n=len(calibration),
                fit_positive_n=int(y[fit].sum()),
                calibration_positive_n=int(y[calibration].sum()),
            )
        folds.append(fold)
    cik = frame["cik"].astype(str).str.removesuffix(".0").str.zfill(10)
    return {
        "rows": len(frame),
        "positive_n": int(y.sum()),
        "ordered_id_sha256": sha256_json(ids),
        "duplicate_id_rows": int(pd.Series(ids).duplicated(False).sum()),
        "repeated_issuer_rows": int(cik.duplicated(False).sum()),
        "amendment_rows": int(
            frame["filing_type"].astype(str).str.upper().str.endswith("/A").sum()
        ),
        "missing_text_rows": int(frame["mda_text_available"].eq(0).sum()),
        "missing": {c: int(x[c].isna().sum()) for c in features},
        "infinite": {
            c: int(np.isinf(x[c].to_numpy(dtype=float)).sum()) for c in features
        },
        "folds": folds,
    }
