import pytest
from src.features.filing_identity import (
    accession_from_url,
    normalize_accession,
    normalize_cik,
    normalize_form,
)


def test_agent_prefix_and_directory_do_not_define_company():
    url = (
        "https://www.sec.gov/Archives/edgar/data/2098/"
        "000095012396001318/0000950123-96-001318.txt"
    )
    assert accession_from_url(url) == "000095012396001318"
    assert normalize_cik("2098") == "0000002098"


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com/Archives/edgar/data/1/0000000001-96-000001.txt",
        "https://www.sec.gov/Archives/edgar/data/1/no-id.txt?acc=0000000001-96-000001",
        "https://www.sec.gov/Archives/edgar/data/1/000000000196000002/0000000001-96-000001.txt",
    ],
)
def test_invalid_or_conflicting_url_is_rejected(url):
    with pytest.raises(ValueError):
        accession_from_url(url)


def test_accession_and_form_normalization():
    assert normalize_accession("0000002098-96-000003") == "000000209896000003"
    assert normalize_form("10-K-A") == "10-K/A"
    assert normalize_form("10-K/A") != normalize_form("10-K")
    assert normalize_form("10-K405") != normalize_form("10-K")
    assert normalize_form("10-KT") != normalize_form("10-K")
    with pytest.raises(ValueError):
        normalize_accession("2.09896000003e+11")


def test_older_archive_path():
    assert (
        accession_from_url(
            "https://www.sec.gov/Archives/edgar/data/2098/0000002098-96-000003.txt"
        )
        == "000000209896000003"
    )


@pytest.mark.parametrize("value", ["", None, "1.0", "abc", "12345678901"])
def test_invalid_cik(value):
    with pytest.raises(ValueError):
        normalize_cik(value)
