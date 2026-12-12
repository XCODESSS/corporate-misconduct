"""Tests for MD&A cleaning and normalization."""

from src.preprocessing.clean_text import MdaTextCleaner, split_tables
from src.preprocessing.normalize import TextNormalizer
from src.preprocessing.quality_checks import QualityChecker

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


RAW_WITH_TABLE = (
    "Overview of results. \n\n##TABLE_END \n\nRevenue grew.\n\n"
    "##TABLE_START &#160; 2009 \n\n 100.00 \n\n 65.23 ##TABLE_END \n\n"
    "Margins improved.##PAGE 12"
)


def test_cleaner_moves_tables_out_of_prose() -> None:
    record = MdaTextCleaner().process_record({"mda": RAW_WITH_TABLE, "cik": "1"})

    assert "##" not in record["mda"]
    assert "65.23" not in record["mda"]
    assert "Revenue grew." in record["mda"]
    assert "Margins improved." in record["mda"]
    assert record["mda_table_count"] == 1
    assert 0.0 < record["mda_table_char_share"] < 1.0
    assert record["cik"] == "1"


def test_cleaner_reports_no_tables_for_plain_or_missing_text() -> None:
    cleaner = MdaTextCleaner()

    assert cleaner.process_record({"mda": "Plain text."})["mda_table_count"] == 0
    missing = cleaner.process_record({"mda": None})
    assert missing["mda"] == ""
    assert missing["mda_table_char_share"] == 0.0


def test_split_tables_closes_unterminated_table_at_end() -> None:
    prose, count, share = split_tables("Intro. ##TABLE_START 1 2 3")

    assert prose.strip() == "Intro."
    assert count == 1
    assert share > 0.0


def test_quality_schema_keeps_table_columns() -> None:
    names = set(QualityChecker.build_schema().names)

    assert {"mda_table_count", "mda_table_char_share"} <= names
