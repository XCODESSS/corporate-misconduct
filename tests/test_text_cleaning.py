"""Tests for MD&A cleaning and normalization."""

from src.preprocessing.normalize import TextNormalizer

SAMPLE = (
    "Revenue rose 3.5% to $1,250.4 million in fiscal 2008 for U.S. operations "
    "(see www.example.com). Net loss was $0.12 per share."
)


def test_normalization_preserves_numbers_and_abbreviations() -> None:
    normalized = TextNormalizer().normalize_text(SAMPLE)

    for token in ("3.5%", "$1,250.4", "U.S.", "www.example.com", "$0.12"):
        assert token in normalized


def test_normalization_separates_sentences_joined_by_markup_removal() -> None:
    normalized = TextNormalizer().normalize_text("Sales fell.Revenue rose;Costs held")

    assert normalized == "Sales fell. Revenue rose; Costs held"


def test_normalization_keeps_paragraph_breaks() -> None:
    normalized = TextNormalizer().normalize_text(
        "First   para. \n\n\n\n  Second\tpara."
    )

    assert normalized == "First para.\n\nSecond para."
