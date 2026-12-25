"""Admission/exclusion checks for offline missing-source preparation."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import prepare_phase_b_missing_sources as p  # noqa: E402


def index(size="100", url=None):
    return {
        "cik": "0000000001",
        "sample_accession": "000000000114000001",
        "identity_crosscheck_passed": True,
        "documents": [
            {
                "form": "EX-101.INS",
                "listed_bytes": size,
                "url": url
                or "https://www.sec.gov/Archives/edgar/data/1/000000000114000001/a.xml",
            }
        ],
    }


def test_only_original_selected_accession_is_admitted():
    assert p.instance_disposition(index(), set(), set())[0] == "queue_candidate"
    bad = index(
        url="https://www.sec.gov/Archives/edgar/data/1/000000000115000001/a.xml"
    )
    assert p.instance_disposition(bad, set(), set())[0] == "instance_scope_conflict"


def test_quarantine_and_previous_acquisition_are_preserved():
    row = index()
    assert (
        p.instance_disposition(row, set(), {row["cik"]})[0]
        == "quarantined_index_only_scope"
    )
    assert (
        p.instance_disposition(row, {row["documents"][0]["url"]}, set())[0]
        == "already_acquired"
    )


@pytest.mark.parametrize(
    "size,expected",
    [
        (str(p.core.MAX_BYTES + 1), "above_8_MiB_cap"),
        ("unknown", "listed_size_unverified"),
        ("0", "listed_size_unverified"),
    ],
)
def test_size_caps_not_silently_increased(size, expected):
    assert p.instance_disposition(index(size), set(), set())[0] == expected


def test_absent_and_ambiguous_instances_are_not_guessed():
    row = index()
    row["documents"] = []
    assert p.instance_disposition(row, set(), set())[0] == "not_listed"
    row = index()
    row["documents"] *= 2
    assert (
        p.instance_disposition(row, set(), set())[0] == "ambiguous_multiple_instances"
    )


def test_denied_domain_never_admitted():
    with pytest.raises(ValueError, match="Nonofficial"):
        p.request(
            "0000000001",
            "https://example.com/source.pdf",
            "event",
            "parent",
            "header",
            "file",
            "hash",
        )


def test_failed_index_identity_not_used_for_acquisition():
    row = index()
    row["identity_crosscheck_passed"] = False
    assert p.instance_disposition(row, set(), set())[0] == "index_identity_conflict"
