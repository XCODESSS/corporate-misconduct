"""D-015 check 2, offline: freeze the case list, then extract saved-text leads.

freeze   write the fixed case list and the second-review subset
extract  pull passages about earlier announcements from saved MD&A text

Reads local files only. Fits nothing and makes no network requests.
"""

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from configs.dataset_v2 import V2_FEATURES_FILE, V2_INTERIM_DIR  # noqa: E402
from src.evaluation.v2_baselines import verify_complete  # noqa: E402
from src.evaluation.v2_folds import parse_filing_dates  # noqa: E402
from src.utils.fingerprints import sha256_file  # noqa: E402

RUN_B = ROOT / "reports" / "v2_baselines" / "B-1fa195fd2e05"
TEXT_FILE = V2_INTERIM_DIR / "deduplicated_firm_years.parquet"
OUT_DIR = ROOT / "reports" / "d015_disclosure_check"
KEY = ["cik", "filing_date", "reporting_date", "url"]
DETAILS = ["name", "lm_accession", "matched_fraud_start", "matched_fraud_end"]
DELAY_RANGE = (121, 365)
EXPECTED = (75, 71)  # filings, companies: fixed in D-015
SECOND_REVIEW_N, SEED = 15, 52

# Leads only: a match is something to read, never a code by itself.
LEADS = re.compile(
    r"restat(?:e|ed|ement|ements|ing)\b"
    r"|non-?reliance|no longer be relied|should not be relied"
    r"|irregularit|improper(?:ly)?\b|misstate|fraud"
    r"|(?:formal|informal|internal|special|independent|sec|commission'?s?)"
    r"\s+(?:\w+\s+){0,3}(?:investigation|inquiry|review)"
    r"|audit committee|special committee|class action|shareholder (?:suit|lawsuit)"
    r"|subpoena|wells notice|delist"
    r"|(?:resign|dismiss|withdr)\w*\s+(?:\w+\s+){0,8}(?:auditor|accountant|opinion)"
    r"|(?:auditor|accountant)s?\s+(?:\w+\s+){0,8}(?:resign|dismiss|withdr)"
    r"|(?:delay|late|untimely|unable)\w*\s+(?:\w+\s+){0,6}(?:fil(?:e|ing)|10-k)"
    r"|12b-25|nt 10-k",
    re.IGNORECASE,
)


def select_cases(predictions: pd.DataFrame) -> pd.DataFrame:
    """Every fraud-labelled test filing made 121-365 days after period end."""

    filed = parse_filing_dates(predictions["filing_date"])
    delay = (filed - pd.to_datetime(predictions["reporting_date"])).dt.days
    keep = (predictions["label"] == 1) & delay.between(*DELAY_RANGE)
    cases = predictions.loc[keep, ["target_row", "fold", "cik"]].copy()
    cases["delay_days"] = delay[keep]
    return cases.sort_values("target_row").reset_index(drop=True)


def passages(text: str, before: int = 300, after: int = 500) -> list[str]:
    """Merged windows of text around every lead."""

    spans: list[list[int]] = []
    for match in LEADS.finditer(text):
        start, end = max(0, match.start() - before), match.end() + after
        if spans and start <= spans[-1][1]:
            spans[-1][1] = end
        else:
            spans.append([start, end])
    return [" ".join(text[a:b].split()) for a, b in spans]


def write_new(path: Path, text: str) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


def freeze() -> Path:
    verify_complete(RUN_B)
    cases = select_cases(pd.read_parquet(RUN_B / "predictions.parquet"))
    if (len(cases), cases["cik"].nunique()) != EXPECTED:
        raise ValueError("case list does not match the count fixed in D-015")
    table = pd.read_parquet(V2_FEATURES_FILE, columns=KEY + DETAILS)
    rows = table.iloc[cases["target_row"]].reset_index(drop=True)
    if not (rows["cik"].astype(str) == cases["cik"]).all():
        raise ValueError("case rows do not match the v2 table")
    cases = pd.concat([cases.drop(columns="cik"), rows], axis=1)
    cases.insert(0, "case_id", [f"D015-{i:02d}" for i in range(1, len(cases) + 1)])
    chosen = np.random.default_rng(SEED).choice(len(cases), SECOND_REVIEW_N, False)
    cases["second_review"] = np.isin(np.arange(len(cases)), chosen)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / "cases.csv"
    write_new(path, cases.to_csv(index=False, date_format="%Y-%m-%d"))
    receipt = {
        "cases_sha256": sha256_file(path),
        "filings": len(cases),
        "companies": int(cases["cik"].nunique()),
        "run_b": RUN_B.name,
        "features_sha256": sha256_file(V2_FEATURES_FILE),
    }
    write_new(OUT_DIR / "cases.manifest.json", json.dumps(receipt, indent=2))
    print(json.dumps(receipt, indent=2))
    return path


def extract() -> Path:
    receipt = json.loads((OUT_DIR / "cases.manifest.json").read_text(encoding="utf-8"))
    if sha256_file(OUT_DIR / "cases.csv") != receipt["cases_sha256"]:
        raise ValueError("the frozen case list has changed")
    cases = pd.read_csv(OUT_DIR / "cases.csv", dtype={"cik": str})
    cases["reporting_date"] = pd.to_datetime(cases["reporting_date"])
    texts = pd.read_parquet(
        TEXT_FILE,
        columns=KEY + ["mda"],
        filters=[("url", "in", cases["url"].tolist())],
    )
    texts["cik"] = texts["cik"].astype(str)
    joined = cases.merge(texts, on=KEY, how="left", validate="one_to_one")
    if joined["mda"].isna().any():
        raise ValueError("saved text is missing for some cases")
    path = OUT_DIR / "mda_leads.jsonl"
    lines = [
        json.dumps(
            {
                "case_id": row.case_id,
                "name": row.name_,
                "filing_date": row.filing_date,
                "reporting_date": str(row.reporting_date.date()),
                "mda_chars": len(row.mda),
                "passages": passages(row.mda),
            }
        )
        for row in joined.rename(columns={"name": "name_"}).itertuples()
    ]
    write_new(path, "\n".join(lines) + "\n")
    print(json.dumps({"cases": len(lines), "sha256": sha256_file(path)}))
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("freeze", "extract"))
    {"freeze": freeze, "extract": extract}[parser.parse_args().step]()
