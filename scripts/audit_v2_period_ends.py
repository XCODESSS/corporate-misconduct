"""Read-only audit of recorded period ends in the v2 development dataset.

``filing_delay_log_days`` is the filing date minus ``reporting_date``. The
Loughran-McDonald period cannot check ``reporting_date``: rows were kept only when
the two agreed. This script instead compares it with dates written in the MD&A
and with the header's fiscal-year-end field. It changes no dataset.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

FEATURES = Path("data/processed/v2/development_features.parquet")
TEXT = Path("data/interim/v2/deduplicated_firm_years.parquet")
OUTPUT = Path("reports/v2_period_end_audit")
KEY = ["cik", "filing_date", "reporting_date", "url"]
COLUMNS = [
    *KEY,
    "name",
    "filing_type",
    "fye",
    "fraudulent",
    "matched_fraud_start",
    "matched_fraud_end",
    "lm_source_cpr",
]
TOLERANCE_DAYS = 10  # covers 52/53-week years described by the calendar month end
MONTHS = [
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
]
# The first-letter class lets the scanner skip quickly through long texts.
_TAILS = [m[1:] for m in MONTHS] + [m[1:].upper() for m in MONTHS]
DATE = re.compile(
    r"\b([JFMASOND](?:" + "|".join(_TAILS) + r"))\s+(\d{1,2})\s*,?\s*((?:19|20)\d\d)"
    r"((?:\s*(?:,\s*and|,|and|&)\s*(?:19|20)\d\d\b)*)"
)
ANNUAL = re.compile(
    r"(?:years?|twelve[- ]months?|12[- ]months?"
    r"|(?:52|53|fifty-(?:two|three))[- ]?weeks?|fiscal(?: \d{4})?)"
    r"(?: periods?)?,?(?: which)? ended(?: on)?:?\s*$",
    re.I,
)
YEAR = re.compile(r"\d{4}")
STATUSES = [
    "confirmed_wrong",
    "suspected",
    "unverifiable",
    "consistent_annual",
    "consistent_mention",
]


def extract_dates(text: str | None) -> tuple[Counter, Counter]:
    """Count (annual-period-end dates, all full dates) written in the text."""
    annual, mentioned = Counter(), Counter()
    for match in DATE.finditer(text or ""):
        month = MONTHS.index(match[1].lower()) + 1
        is_annual = ANNUAL.search(text, max(0, match.start() - 60), match.start())
        for year in {match[3], *YEAR.findall(match[4])}:
            try:
                found = date(int(year), month, int(match[2]))
            except ValueError:
                continue
            mentioned[found] += 1
            if is_annual:
                annual[found] += 1
    return annual, mentioned


def near(counts: Counter, target: date | None) -> int:
    if target is None:
        return 0
    return sum(n for d, n in counts.items() if abs((d - target).days) <= TOLERANCE_DAYS)


def fye_distance(day: date, fye: str) -> int:
    """Days from ``day`` to the closest anniversary of a dd-mm fiscal year end."""
    dd, mm = map(int, fye.split("-"))
    distances = []
    for year in (day.year - 1, day.year, day.year + 1):
        try:
            anniversary = date(year, mm, dd)
        except ValueError:  # 29 February
            anniversary = date(year, mm, 28)
        distances.append(abs((anniversary - day).days))
    return min(distances)


def classify(
    recorded: date,
    filed: date,
    fye: str,
    form: str,
    annual: Counter,
    mentioned: Counter,
) -> dict:
    """Classify one row. ``text_period`` is the latest annual end not after filing."""
    annual = Counter({d: n for d, n in annual.items() if d <= filed})
    mentioned = Counter({d: n for d, n in mentioned.items() if d <= filed})
    latest = max(annual, default=None)
    a_text, b_text = near(annual, latest), near(mentioned, latest)
    a_rec, b_rec = near(annual, recorded), near(mentioned, recorded)
    fye_off = fye_distance(recorded, fye) > TOLERANCE_DAYS
    gap = (latest - recorded).days if latest else None
    delay = (filed - recorded).days
    replaced = a_rec == 0 and b_rec <= 0.25 * b_text

    if gap is not None and abs(gap) <= TOLERANCE_DAYS:
        status, reason = "consistent_annual", "recorded date is the latest annual end"
    elif gap is not None and gap > 0 and replaced and b_text >= 3:
        status, reason = "confirmed_wrong", "text reports a later year end"
    elif gap is not None and 350 <= gap <= 380 and b_text >= max(3, b_rec):
        status, reason = "confirmed_wrong", "text reports the following fiscal year"
    elif gap is not None and gap < 0 and replaced and fye_off and b_text >= 3:
        status, reason = "confirmed_wrong", "text and header year end are earlier"
    elif gap is not None and replaced and (gap > 0 or fye_off):
        status, reason = "suspected", "conflicting year end, thin text evidence"
    elif gap is not None and gap > 0 and a_rec == 0:
        status, reason = "suspected", "later year end, recorded date also mentioned"
    elif gap is not None and gap < 0 and fye_off and a_rec == 0 and delay <= 30:
        status, reason = "suspected", "recorded date is close to the filing date"
    elif latest is None and fye_off and b_rec <= 2:
        status, reason = "suspected", "header year end differs, no annual end in text"
    elif a_rec:
        status, reason = "consistent_annual", "recorded date is an annual end in text"
    elif b_rec:
        status, reason = "consistent_mention", "recorded date is mentioned in text"
    else:
        status, reason = "unverifiable", "text does not date the current period"
    if status == "confirmed_wrong" and form.upper() == "10-KT":
        status, reason = "suspected", "transition report: " + reason
    return {
        "status": status,
        "reason": reason,
        "text_period": latest,
        "gap_days": gap,
        "recorded_delay_days": delay,
        "text_delay_days": (filed - latest).days if latest else None,
        "text_period_annual_mentions": a_text,
        "text_period_mentions": b_text,
        "recorded_annual_mentions": a_rec,
        "recorded_mentions": b_rec,
        "recorded_differs_from_header_fye": fye_off,
    }


def era(filing_year: int) -> str:
    if filing_year <= 2006:
        return "<=2006"
    return "2007-2009" if filing_year < 2010 else "2010+"


def delay_band(days: int) -> str:
    return "<=120" if days <= 120 else "121-365" if days <= 365 else ">365"


def scan_row_group(args: tuple[str, int]) -> pd.DataFrame:
    path, group = args
    frame = pq.ParquetFile(path).read_row_group(group, columns=[*KEY, "mda"])
    frame = frame.to_pandas()
    frame["dates"] = [extract_dates(text) for text in frame.pop("mda")]
    return frame


def audit(features: Path, text: Path, workers: int) -> pd.DataFrame:
    rows = pd.read_parquet(features, columns=COLUMNS)
    filed = pd.to_datetime(rows["filing_date"], format="%d-%m-%Y")
    if (filed.dt.year >= 2019).any():
        raise ValueError("development only: filings from 2019 onward rejected")
    groups = [(str(text), i) for i in range(pq.ParquetFile(text).num_row_groups)]
    with ProcessPoolExecutor(workers) as pool:
        scanned = pd.concat(pool.map(scan_row_group, groups), ignore_index=True)
    joined = rows.merge(scanned, on=KEY, how="left", validate="1:1")
    if joined["dates"].isna().any() or len(scanned) != len(rows):
        raise ValueError("feature and text rows do not match one to one")
    results = [
        classify(
            row.reporting_date.date(),
            datetime.strptime(row.filing_date, "%d-%m-%Y").date(),
            row.fye,
            row.filing_type,
            *row.dates,
        )
        for row in joined.itertuples()
    ]
    joined = pd.concat([joined.drop(columns="dates"), pd.DataFrame(results)], axis=1)
    joined["era"] = filed.dt.year.map(era)
    joined["delay_band"] = joined["recorded_delay_days"].map(delay_band)
    return joined


def summarise(rows: pd.DataFrame) -> dict:
    def table(column: str) -> dict:
        counts = pd.crosstab(rows[column], rows["status"])
        counts = counts.reindex(columns=STATUSES, fill_value=0).assign(
            rows=lambda t: t.sum(axis=1)
        )
        return {str(k): v for k, v in counts.to_dict("index").items()}

    wrong = rows[rows["status"].eq("confirmed_wrong")]
    text_period = pd.to_datetime(wrong["text_period"])
    fraud = wrong["fraudulent"].eq(1)
    # Same overlap rule as src/ingestion/merge_labels.py.
    overlaps = (
        text_period - pd.DateOffset(years=1) < wrong["matched_fraud_end"]
    ) & text_period.ge(wrong["matched_fraud_start"])
    moved = pd.crosstab(wrong["delay_band"], wrong["text_delay_days"].map(delay_band))
    return {
        "rows": len(rows),
        "status": rows["status"].value_counts().reindex(STATUSES, fill_value=0),
        "reason": rows.groupby("status")["reason"].value_counts().unstack(0).to_dict(),
        "by_era": table("era"),
        "by_fraud_label": table("fraudulent"),
        "by_recorded_delay_band": table("delay_band"),
        "lm_period_equals_reporting_date": int(
            pd.to_datetime(rows["lm_source_cpr"]).eq(rows["reporting_date"]).sum()
        ),
        "confirmed_wrong": {
            "recorded_too_late": int(wrong["gap_days"].lt(0).sum()),
            "recorded_too_early": int(wrong["gap_days"].gt(0).sum()),
            "recorded_equals_filing_date": int(
                wrong["recorded_delay_days"].eq(0).sum()
            ),
            "recorded_delay_days": wrong["recorded_delay_days"].describe(),
            "text_delay_days": wrong["text_delay_days"].describe(),
            "recorded_band_to_text_band": moved.to_dict("index"),
            "fraud_rows": int(fraud.sum()),
            "fraud_rows_outside_matched_period_after_fix": int(
                (fraud & ~overlaps).sum()
            ),
        },
        "rows_with_recorded_delay_10_days_or_less": rows.loc[
            rows["recorded_delay_days"].le(10), "status"
        ].value_counts(),
    }


def to_json(value):
    if isinstance(value, pd.Series):
        return value.to_dict()
    return value.item()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--features", type=Path, default=FEATURES)
    parser.add_argument("--text", type=Path, default=TEXT)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit(f"refusing to overwrite {args.output}")
    rows = audit(args.features, args.text, args.workers)
    summary = json.dumps(summarise(rows), indent=2, default=to_json)
    args.output.mkdir(parents=True)
    rows.to_csv(args.output / "rows.csv", index=False)
    (args.output / "summary.json").write_text(summary + "\n", encoding="utf-8")
    print(summary)


if __name__ == "__main__":
    main()
