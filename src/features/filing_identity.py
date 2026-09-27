"""Filing identifiers; no network or dataset access."""

import re
from urllib.parse import urlsplit

ACCESSION = re.compile(r"(?<!\d)(\d{10}-\d{2}-\d{6}|\d{18})(?!\d)")
FORMS = {"10-K", "10-K405", "10-KT", "10-Q", "10-Q405", "10-QT"}


def normalize_cik(value: object) -> str:
    text = str(value).strip()
    if not re.fullmatch(r"\d{1,10}", text):
        raise ValueError("invalid CIK")
    return text.zfill(10)


def normalize_accession(value: object) -> str:
    text = str(value).strip()
    if not re.fullmatch(r"\d{10}-\d{2}-\d{6}|\d{18}", text):
        raise ValueError("invalid accession")
    return text.replace("-", "")


def accession_from_url(value: object) -> str:
    url = urlsplit(str(value))
    if url.scheme not in {"http", "https"} or url.hostname not in {
        "sec.gov",
        "www.sec.gov",
    }:
        raise ValueError("not an SEC archive URL")
    if not re.match(r"^/Archives/edgar/data/\d+/", url.path):
        raise ValueError("not an SEC filing path")
    values = {normalize_accession(x) for x in ACCESSION.findall(url.path)}
    if len(values) != 1:
        raise ValueError("missing or conflicting path accession")
    return values.pop()


def normalize_form(value: object) -> str:
    text = str(value).strip().upper()
    if text.endswith("-A"):
        text = text[:-2] + "/A"
    base = text[:-2] if text.endswith("/A") else text
    if base not in FORMS:
        raise ValueError("unsupported 10-X form")
    return text
