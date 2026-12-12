"""Build the v2 development feature table; no fitting, no held-out years."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pyarrow as pa
from configs.dataset_v2 import (
    DATASET_VERSION,
    DEVELOPMENT_END_YEAR,
    FEATURE_GROUPS,
    V2_FEATURE_COLUMNS,
)
from configs.settings import LM_DENSITY_FEATURE_COLUMNS
from src.features.filing_identity import accession_from_url
from src.features.lm_exact_match import match_filings, read_candidates
from src.features.lm_repair import replace_lm_batch
from src.features.text_surface_features import add_text_surface_features
from src.features.v2_features import (
    filing_delay_log_days,
    industry_relative_rates,
    parse_filing_dates,
    prior_mda_change,
    transition_report_flag,
)
from src.utils.fingerprints import sha256_file

IDENTITY_COLUMNS = ["cik", "url", "filing_date", "reporting_date", "filing_type"]


def attach_exact_lm(frame: pd.DataFrame, lm_source: Path) -> pd.DataFrame:
    """Add LM counts/densities matched by exact CIK + accession (M1 matcher)."""
    accessions = set()
    for url in frame["url"]:
        try:
            accessions.add(accession_from_url(url))
        except ValueError:
            pass  # match_filings records the row as invalid_target
    ledger = match_filings(
        frame[IDENTITY_COLUMNS], read_candidates(lm_source, accessions)
    )
    table = pa.Table.from_pandas(frame, preserve_index=False)
    return replace_lm_batch(table, ledger).to_pandas()


def build_development_features(
    input_file: Path,
    lm_source: Path,
    output_file: Path,
    manifest_file: Path,
) -> Path:
    if output_file.exists() or manifest_file.exists():
        raise FileExistsError("v2 features already exist; build a new version")

    frame = pd.read_parquet(input_file)
    filed = parse_filing_dates(frame["filing_date"])
    if (filed.dt.year >= DEVELOPMENT_END_YEAR).any():
        raise ValueError(
            f"development only: filings from {DEVELOPMENT_END_YEAR} onward rejected"
        )
    frame = (
        frame.assign(_filed=filed)
        .sort_values(["_filed", "cik"], kind="stable")
        .drop(columns="_filed")
        .reset_index(drop=True)
    )
    frame["filing_year"] = parse_filing_dates(frame["filing_date"]).dt.year.astype(
        "int32"
    )

    frame = add_text_surface_features(frame)
    frame = pd.concat([frame, prior_mda_change(frame)], axis=1)
    frame = frame.drop(columns=["mda"])
    frame = attach_exact_lm(frame, lm_source)
    frame = pd.concat(
        [frame, industry_relative_rates(frame, LM_DENSITY_FEATURE_COLUMNS)], axis=1
    )
    frame["filing_delay_log_days"] = filing_delay_log_days(
        frame["filing_date"], frame["reporting_date"]
    )
    frame["is_transition_report"] = transition_report_flag(frame["filing_type"])

    missing = [column for column in V2_FEATURE_COLUMNS if column not in frame]
    if missing:
        raise ValueError(f"missing v2 features: {missing}")

    output_file.parent.mkdir(parents=True, exist_ok=True)
    with output_file.open("xb") as stream:
        frame.to_parquet(stream, index=False)

    manifest = {
        "dataset_version": DATASET_VERSION,
        "rows": int(len(frame)),
        "positives": int(frame["fraudulent"].sum()),
        "filing_years": [
            int(frame["filing_year"].min()),
            int(frame["filing_year"].max()),
        ],
        "lm_status_counts": {
            str(k): int(v) for k, v in frame["lm_status"].value_counts().items()
        },
        "feature_groups": {k: list(v) for k, v in FEATURE_GROUPS.items()},
        "label_rule": "fiscal_period_overlap",
        "aaer_scope": "exclude corruption=1 without fsf=1",
        "input_sha256": sha256_file(input_file),
        "lm_source_sha256": sha256_file(lm_source),
        "output_sha256": sha256_file(output_file),
        "claim_scope": "retrospective_recorded_case_ranking",
        "training_authorized": False,
        "execution_owner": "user",
    }
    with manifest_file.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(manifest, indent=2) + "\n")
    return output_file
