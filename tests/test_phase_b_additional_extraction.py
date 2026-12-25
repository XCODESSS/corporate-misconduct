"""Additional-source merge and evidence-class regression checks, offline only."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import extract_phase_b_additional_sources as a  # noqa: E402


def test_complaint_allegations_are_not_settled_findings():
    assert (
        a.classify_pdf(
            [
                "DISTRICT COURT COMPLAINT SEC alleges accounting misconduct",
                "Requested relief includes civil penalties",
            ]
        )
        == "complaint_allegations_only"
    )


def test_order_requires_findings_not_just_settlement_language():
    assert a.classify_pdf(
        ["ORDER Offer of Settlement", "Commission finds that"]
    ).startswith("settled_")
    assert (
        a.classify_pdf(["ORDER Offer of Settlement", "No findings provided"])
        == "procedural_class_unresolved"
    )


def test_new_instance_preserves_all_sample_slots_and_original_version():
    sample = [{"cik": "1"}, {"cik": "2"}, {"cik": "3"}]
    prior = [
        {"cik": "1", "identity_checks": {"match": True}},
        {"cik": "2", "status": "missing"},
        {"cik": "3", "status": "quarantined"},
    ]
    fresh = {"cik": "2", "identity_checks": {"match": True}, "source_run": "new"}
    merged = a.merge_financial_slots(sample, prior, [fresh])
    assert len(merged) == 3
    assert merged[0]["source_run"] == str(a.OLD_RUN)
    assert merged[1]["source_run"] == "new"
    assert merged[2]["status"] == "quarantined"
    assert prior[1]["status"] == "missing"
    assert "source_run" not in prior[0]


def test_existing_instance_cannot_be_silently_replaced():
    with pytest.raises(ValueError, match="already extracted"):
        a.merge_financial_slots(
            [{"cik": "1"}], [{"cik": "1", "identity_checks": {}}], [{"cik": "1"}]
        )


def test_additional_issuer_not_in_sample_is_rejected():
    with pytest.raises(ValueError, match="frozen sample"):
        a.merge_financial_slots([{"cik": "1"}], [{"cik": "1"}], [{"cik": "2"}])
