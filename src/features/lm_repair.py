"""Isolated development-only LM repair with immutable reference manifests."""

import json
import re
from itertools import zip_longest
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from configs.settings import MODEL_FEATURE_COLUMNS
from scripts.audit_temporal_folds import audit
from src.evaluation.development_audit import METADATA, summarize_development
from src.features.filing_identity import accession_from_url
from src.features.lm_exact_match import COUNTS, match_filings, read_candidates
from src.utils.fingerprints import sha256_file, sha256_json

DENSITIES = {
    "negative_density": "N_Negative",
    "positive_density": "N_Positive",
    "uncertainty_density": "N_Uncertainty",
    "litigious_density": "N_Litigious",
    "strong_modal_density": "N_StrongModal",
    "weak_modal_density": "N_WeakModal",
    "constraining_density": "N_Constraining",
}


def replace_lm_batch(table: pa.Table, ledger: pd.DataFrame) -> pa.Table:
    if len(table) != len(ledger):
        raise ValueError("ledger/batch length mismatch")
    values = ledger.reindex(columns=list(COUNTS)).astype(float).copy()
    values.loc[~ledger["lm_status"].eq("matched").to_numpy(), :] = np.nan
    denominator = values["N_Words"].where(values["N_Words"] > 0)
    for density, count in DENSITIES.items():
        values[density] = values[count] / denominator
    for name in values:
        array = pa.array(values[name], type=pa.float64(), from_pandas=True)
        idx = table.schema.get_field_index(name)
        table = (
            table.set_column(idx, name, array)
            if idx >= 0
            else table.append_column(name, array)
        )
    for name in ledger.columns:
        if name.startswith("lm_"):
            if name in table.column_names:
                raise ValueError("reference already contains repair metadata")
            table = table.append_column(name, pa.array(ledger[name], from_pandas=True))
    return table


DEVELOPMENT = "data/processed/features/trainval_features.parquet"
LM_SOURCE = "data/raw/lm/Loughran-McDonald_10X_Summaries_1993-2025.csv"
M1_REPORT = (
    "reports/development_protocol/"
    "927ee9851b126463e79aee6a486ff6d5776a350f7b16891cd0358bbd3ce03e11.json"
)
CODE_PATHS = [
    "src/features/filing_identity.py",
    "src/features/lm_exact_match.py",
    "src/features/lm_repair.py",
    "scripts/repair_development_lm.py",
    "configs/settings.py",
    "src/utils/fingerprints.py",
    "src/utils/record_ids.py",
    "src/evaluation/temporal.py",
    "src/evaluation/development_audit.py",
    "scripts/audit_temporal_folds.py",
]
TARGET_COLUMNS = ["cik", "url", "filing_date", "reporting_date", "filing_type"]


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict) -> None:
    encoded = json.dumps(payload, indent=2, allow_nan=False) + "\n"
    with path.open("x", encoding="utf-8") as stream:
        stream.write(encoded)


def freeze_reference(root: Path) -> dict:
    report = read_json(root / M1_REPORT)
    digest = report.pop("digest")
    if digest != sha256_json(report):
        raise RuntimeError("invalid M1 report digest")
    protected = {DEVELOPMENT, LM_SOURCE, "docs/development_protocol.md"}
    protected.update(
        p.relative_to(root).as_posix()
        for p in (root / "reports/development_protocol").rglob("*")
        if p.is_file()
    )
    hashes = {name: sha256_file(root / name) for name in sorted(protected)}
    for name in (DEVELOPMENT, LM_SOURCE):
        if hashes[name] != report["fingerprints"][name]:
            raise RuntimeError(f"M1 reference input drift: {name}")
    return {
        "contract": "exact-lm-filing-v1",
        "protected_hashes": hashes,
        "code_hashes": {n: sha256_file(root / n) for n in sorted(CODE_PATHS)},
        "spec_sha256": sha256_file(root / "docs/lm_filing_match_spec.md"),
        "ordered_features": list(MODEL_FEATURE_COLUMNS),
        "training_authorized": False,
        "public_time_verified": False,
        "historical_feature_vintage_verified": False,
    }


def run_path(root: Path, run_id: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{64}", run_id):
        raise ValueError("invalid run ID")
    base = (root / "reports/lm_filing_repair").resolve()
    path = base / run_id
    if path.resolve().parent != base:
        raise ValueError("run path escapes repair directory")
    return path


def verify_reference(root: Path, run: Path) -> dict:
    reference = read_json(run / "reference.json")
    if sha256_json(reference) != run.name or freeze_reference(root) != reference:
        raise RuntimeError("reference, code or specification changed")
    return reference


def fresh_matches(root: Path) -> pd.DataFrame:
    targets = pd.read_parquet(root / DEVELOPMENT, columns=TARGET_COLUMNS)
    accessions = set()
    for url in targets["url"]:
        try:
            accessions.add(accession_from_url(url))
        except ValueError:
            pass  # The matcher records invalid targets without dropping them.
    return match_filings(targets, read_candidates(root / LM_SOURCE, accessions))


def match_summary(ledger: pd.DataFrame) -> dict:
    ready = (
        ledger["lm_status"].eq("matched").all()
        and not ledger["lm_missing_cpr"].any()
        and ledger["N_Words"].gt(0).all()
    )
    return {
        "status": "ready_to_build" if ready else "needs_review",
        "rows": len(ledger),
        "status_counts": ledger["lm_status"].value_counts().to_dict(),
        "identical_duplicates": int(ledger["lm_identical_duplicates"].sum()),
        "missing_cpr": int(ledger["lm_missing_cpr"].sum()),
        "directory_cik_differences": int(ledger["lm_url_directory_cik_differs"].sum()),
        "zero_word_rows": int(ledger["N_Words"].eq(0).sum()),
        "amendment_rows": int(
            ledger["lm_source_form"].str.endswith("/A").fillna(False).sum()
        ),
        "availability_basis": "filing_date_only",
        "public_time_verified": False,
        "historical_feature_vintage_verified": False,
    }


def inspect(root: Path) -> Path:
    reference = freeze_reference(root)
    run = run_path(root, sha256_json(reference))
    run.mkdir(parents=True, exist_ok=False)
    write_json(run / "reference.json", reference)
    ledger = fresh_matches(root)
    with (run / "matches.parquet").open("xb") as stream:
        ledger.to_parquet(stream, index=False)
    verify_reference(root, run)
    write_json(
        run / "inspection.json",
        {
            **match_summary(ledger),
            "ledger_sha256": sha256_file(run / "matches.parquet"),
        },
    )
    return run


def load_ledger(run: Path, row_count: int) -> pd.DataFrame:
    summary = read_json(run / "inspection.json")
    if summary["status"] != "ready_to_build":
        raise ValueError("inspection needs review")
    if sha256_file(run / "matches.parquet") != summary["ledger_sha256"]:
        raise ValueError("ledger hash mismatch")
    ledger = pd.read_parquet(run / "matches.parquet")
    if len(ledger) != row_count or not np.array_equal(
        ledger["target_row"], np.arange(row_count)
    ):
        raise ValueError("ledger length/order mismatch")
    if match_summary(ledger) != {
        k: v for k, v in summary.items() if k != "ledger_sha256"
    }:
        raise ValueError("inspection summary mismatch")
    return ledger


def metadata_schema(ledger: pd.DataFrame) -> pa.Schema:
    return pa.Table.from_pandas(
        ledger.filter(regex="^lm_"), preserve_index=False
    ).schema


def cast_metadata(table: pa.Table, schema: pa.Schema) -> pa.Table:
    for field in schema:
        table = table.set_column(
            table.schema.get_field_index(field.name),
            field,
            table[field.name].cast(field.type),
        )
    return table


def build(root: Path, run_id: str) -> Path:
    run = run_path(root, run_id)
    verify_reference(root, run)
    reader = pq.ParquetFile(root / DEVELOPMENT)
    ledger = load_ledger(run, reader.metadata.num_rows)
    schema = metadata_schema(ledger)
    partial = run / "trainval_features.partial.parquet"
    candidate = run / "trainval_features.parquet"
    if any(
        (run / n).exists()
        for n in [
            candidate.name,
            partial.name,
            "build.json",
            "comparison.json",
            "complete.json",
        ]
    ):
        raise FileExistsError("candidate or incomplete output already exists")
    start = 0
    with partial.open("xb") as stream:
        writer = None
        try:
            for batch in reader.iter_batches(batch_size=512):
                original = pa.Table.from_batches([batch])
                part = ledger.iloc[start : start + len(batch)].reset_index(drop=True)
                repaired = cast_metadata(replace_lm_batch(original, part), schema)
                if writer is None:
                    writer = pq.ParquetWriter(stream, repaired.schema)
                writer.write_table(repaired)
                start += len(batch)
        finally:
            if writer is not None:
                writer.close()
    if start != len(ledger):
        raise ValueError("row count changed")
    verify_reference(root, run)
    partial.rename(candidate)
    return candidate


def check(root: Path, run_id: str) -> dict:
    run = run_path(root, run_id)
    if (run / "complete.json").exists() or (run / "comparison.json").exists():
        raise FileExistsError("comparison or completion already exists")
    reference = verify_reference(root, run)
    candidate = run / "trainval_features.parquet"
    candidate_hash = sha256_file(candidate)
    original = pq.ParquetFile(root / DEVELOPMENT)
    repaired = pq.ParquetFile(candidate)
    stored = load_ledger(run, original.metadata.num_rows)
    ledger = fresh_matches(root)
    if match_summary(ledger)["status"] != "ready_to_build":
        raise ValueError("fresh source matching needs review")
    if not pa.Table.from_pandas(stored, preserve_index=False).equals(
        pa.Table.from_pandas(ledger, preserve_index=False)
    ):
        raise ValueError("saved ledger differs from fresh source matching")
    metadata = metadata_schema(ledger)
    expected_names = original.schema_arrow.names + metadata.names
    if repaired.schema_arrow.names != expected_names:
        raise ValueError("candidate schema has missing or unexpected columns")
    if original.metadata.num_rows != repaired.metadata.num_rows:
        raise ValueError("candidate row count changed")
    lm_columns = list(COUNTS) + list(DENSITIES)
    unchanged = [c for c in original.schema_arrow.names if c not in lm_columns]
    changes = {
        c: dict(
            changed=0,
            missing_to_value=0,
            value_to_missing=0,
            missing_before=0,
            missing_after=0,
            infinite_before=0,
            infinite_after=0,
        )
        for c in lm_columns
    }
    zero_before = zero_after = start = 0
    batches = zip_longest(
        original.iter_batches(batch_size=512), repaired.iter_batches(batch_size=512)
    )
    for old_batch, new_batch in batches:
        if old_batch is None or new_batch is None or len(old_batch) != len(new_batch):
            raise ValueError("candidate batch order/length changed")
        old, new = (
            pa.Table.from_batches([old_batch]),
            pa.Table.from_batches([new_batch]),
        )
        if not old.select(unchanged).equals(new.select(unchanged)):
            raise ValueError("candidate changed a protected column or row order")
        part = ledger.iloc[start : start + len(old)].reset_index(drop=True)
        for field in metadata:
            expected = pa.array(part[field.name], type=field.type, from_pandas=True)
            actual = new[field.name].combine_chunks()
            if not actual.equals(expected):
                raise ValueError(f"candidate source metadata mismatch: {field.name}")
        words = part["N_Words"].to_numpy(dtype=float)
        for name in lm_columns:
            expected = (
                part[name].to_numpy(dtype=float)
                if name in COUNTS
                else part[DENSITIES[name]].to_numpy(dtype=float)
                / np.where(words > 0, words, np.nan)
            )
            current = new[name].to_numpy().astype(float)
            previous = old[name].to_numpy().astype(float)
            if not np.array_equal(expected, current, equal_nan=True):
                raise ValueError(f"candidate LM value mismatch: {name}")
            old_missing, new_missing = np.isnan(previous), np.isnan(current)
            increments = {
                "changed": int(
                    (~((previous == current) | (old_missing & new_missing))).sum()
                ),
                "missing_to_value": int((old_missing & ~new_missing).sum()),
                "value_to_missing": int((~old_missing & new_missing).sum()),
                "missing_before": int(old_missing.sum()),
                "missing_after": int(new_missing.sum()),
                "infinite_before": int(np.isinf(previous).sum()),
                "infinite_after": int(np.isinf(current).sum()),
            }
            for key, value in increments.items():
                changes[name][key] += value
        zero_before += int((old["N_Words"].to_numpy() == 0).sum())
        zero_after += int((words == 0).sum())
        start += len(old)
    columns = list(dict.fromkeys(METADATA + list(MODEL_FEATURE_COLUMNS)))
    quality = {}
    temporal = {}
    for label, path in [("reference", root / DEVELOPMENT), ("candidate", candidate)]:
        quality[label] = summarize_development(
            pd.read_parquet(path, columns=columns), list(MODEL_FEATURE_COLUMNS)
        )
        temporal[label] = audit(path)
        if (
            temporal[label]["status"] != "pass"
            or temporal[label]["evaluated_folds"] <= 0
        ):
            raise ValueError("temporal audit failed or no eligible folds")
    if temporal["reference"] != temporal["candidate"]:
        raise ValueError("temporal audit changed")
    if (
        quality["reference"]["ordered_id_sha256"]
        != quality["candidate"]["ordered_id_sha256"]
    ):
        raise ValueError("stable ID order changed")
    if quality["candidate"]["duplicate_id_rows"] or any(
        quality["candidate"]["infinite"].values()
    ):
        raise ValueError("duplicate filing IDs or infinite features")
    if any(quality["candidate"]["missing"].values()):
        raise ValueError("candidate has missing model features")
    old_report = read_json(root / M1_REPORT)
    comparison = {
        "run_id": run_id,
        "rows": start,
        "reference_sha256": reference["protected_hashes"][DEVELOPMENT],
        "candidate_sha256": candidate_hash,
        "fresh_source_sha256": reference["protected_hashes"][LM_SOURCE],
        "original_m1_digest": old_report["digest"],
        "unchanged_columns": unchanged,
        "protected_value_changes": 0,
        "old_company_year_coverage": old_report["lm_source"],
        "exact_filing_coverage": match_summary(ledger),
        "coverage_note": (
            "Different join rules; old key coverage is not exact filing coverage."
        ),
        "lm_changes": changes,
        "zero_denominator_before": zero_before,
        "zero_denominator_after": zero_after,
        "date_form_cpr_mismatch_rows": int(
            ledger["lm_status"]
            .isin(["filing_date_mismatch", "form_mismatch", "period_mismatch"])
            .sum()
        ),
        "source_after_target_rows": int(
            ledger["lm_status"].eq("source_after_target").sum()
        ),
        "quality": quality,
        "temporal": temporal,
        "public_time_verified": False,
        "historical_feature_vintage_verified": False,
        "training_authorized": False,
        "canonical_promoted": False,
    }
    verify_reference(root, run)
    if sha256_file(candidate) != candidate_hash:
        raise RuntimeError("candidate changed during independent check")
    write_json(run / "comparison.json", comparison)
    files = [
        "reference.json",
        "matches.parquet",
        "inspection.json",
        "trainval_features.parquet",
        "comparison.json",
    ]
    write_json(
        run / "complete.json",
        {
            "run_id": run_id,
            "status": "checked_retrospective_candidate",
            "hashes": {name: sha256_file(run / name) for name in files},
            "canonical_promoted": False,
            "training_authorized": False,
        },
    )
    return comparison
