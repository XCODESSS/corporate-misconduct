"""Tests for the v2 development feature build."""

import json
from pathlib import Path

import pandas as pd
import pytest
from configs.dataset_v2 import V2_FEATURE_COLUMNS
from src.features.lm_exact_match import COUNTS
from src.features.v2_build import build_development_features

URL = "https://www.sec.gov/Archives/edgar/data/2098/{}.txt"


def lm_row(accession: str, filed: str, period: str) -> dict:
    row = {
        "CIK": "2098",
        "ACC_NUM": accession,
        "FILING_DATE": filed,
        "CPR": period,
        "FORM_TYPE": "10-K",
        **{name: "1" for name in COUNTS},
    }
    row["N_Words"] = "100"
    return row


def write_inputs(tmp_path: Path, last_filing: str = "25-03-1997") -> tuple[Path, Path]:
    dedup = tmp_path / "dedup.parquet"
    pd.DataFrame(
        {
            "cik": ["0000002098", "0000002098"],
            "name": ["ACME", "ACME"],
            "sic": ["3679", "3679"],
            "filing_type": ["10-K", "10-K"],
            "filing_date": ["26-03-1996", last_filing],
            "reporting_date": pd.to_datetime(["1995-12-31", "1996-12-31"]),
            "url": [
                URL.format("0000950123-96-001318"),
                URL.format("0000950123-97-001111"),
            ],
            "mda": ["Revenue rose. Costs fell.", "Revenue rose again. Costs fell."],
            "mda_table_count": [0, 1],
            "mda_table_char_share": [0.0, 0.2],
            "fraudulent": [0, 1],
        }
    ).to_parquet(dedup, index=False)
    lm = tmp_path / "lm.csv"
    pd.DataFrame(
        [
            lm_row("0000950123-96-001318", "19960326", "19951231"),
            lm_row("0000950123-97-001111", "19970325", "19961231"),
        ]
    ).to_csv(lm, index=False)
    return dedup, lm


def test_build_writes_all_v2_features_and_manifest(tmp_path: Path) -> None:
    dedup, lm = write_inputs(tmp_path)
    output, manifest = tmp_path / "out.parquet", tmp_path / "out.json"

    build_development_features(dedup, lm, output, manifest)

    frame = pd.read_parquet(output)
    assert set(V2_FEATURE_COLUMNS) <= set(frame.columns)
    assert "mda" not in frame.columns
    assert frame["negative_density"].tolist() == pytest.approx([0.01, 0.01])
    assert frame["has_prior_mda"].tolist() == [0.0, 1.0]
    saved = json.loads(manifest.read_text(encoding="utf-8"))
    assert saved["rows"] == 2
    assert saved["positives"] == 1
    assert saved["lm_status_counts"] == {"matched": 2}
    assert saved["training_authorized"] is False


def test_build_refuses_to_overwrite(tmp_path: Path) -> None:
    dedup, lm = write_inputs(tmp_path)
    output, manifest = tmp_path / "out.parquet", tmp_path / "out.json"
    build_development_features(dedup, lm, output, manifest)

    with pytest.raises(FileExistsError):
        build_development_features(dedup, lm, output, manifest)


def test_build_rejects_held_out_years(tmp_path: Path) -> None:
    dedup, lm = write_inputs(tmp_path, last_filing="25-03-2019")

    with pytest.raises(ValueError, match="2019"):
        build_development_features(
            dedup, lm, tmp_path / "out.parquet", tmp_path / "out.json"
        )
