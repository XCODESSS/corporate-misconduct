"""Tiny synthetic source fixtures; no network, vendor labels or model fits."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import extract_phase_b_evidence as e  # noqa: E402

XML = b"""<xbrl xmlns="http://www.xbrl.org/2003/instance"
 xmlns:dei="http://xbrl.sec.gov/dei/2014-01-31"
 xmlns:us-gaap="http://fasb.org/us-gaap/2014-01-31"
 xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
 <context id="current"><entity><identifier scheme="CIK">0000000001</identifier></entity>
 <period><instant>2014-12-31</instant></period></context>
 <context id="prior"><entity><identifier scheme="CIK">0000000001</identifier></entity>
 <period><instant>2013-12-31</instant></period></context>
 <unit id="usd"><measure>iso4217:USD</measure></unit>
 <dei:EntityCentralIndexKey contextRef="current">0000000001</dei:EntityCentralIndexKey>
 <dei:DocumentType contextRef="current">10-K</dei:DocumentType>
 <dei:DocumentPeriodEndDate contextRef="current">2014-12-31</dei:DocumentPeriodEndDate>
 <dei:AmendmentFlag contextRef="current">false</dei:AmendmentFlag>
 <us-gaap:Assets contextRef="current" unitRef="usd" decimals="-6"
 >12345678901234567890</us-gaap:Assets>
 <us-gaap:Assets contextRef="prior" unitRef="usd" decimals="-6">100</us-gaap:Assets>
 <us-gaap:Liabilities contextRef="current" unitRef="usd" xsi:nil="true"/>
 </xbrl>"""


def sample():
    return {
        "cik": "0000000001",
        "accession": "000000000114000001",
        "filing_type": "10-K",
        "filing_date": "2015-02-01",
    }


def test_raw_precision_nil_and_context_period_preserved():
    parsed = e.parse_xbrl(XML)
    assert len(parsed["facts"]) == 3
    assert parsed["facts"][0]["value_raw"] == "12345678901234567890"
    assert parsed["facts"][0]["decimals"] == "-6"
    assert parsed["facts"][2]["nil"] and not parsed["facts"][2]["numeric_valid"]
    assert parsed["contexts"]["prior"]["period"] == {"instant": "2013-12-31"}


def test_later_prior_values_are_separate_candidates_not_backfilled():
    parsed = e.parse_xbrl(XML)
    url = "https://www.sec.gov/Archives/edgar/data/1/000000000114000001/a.xml"
    index = {
        "documents": [{"url": url}],
        "metadata": {"Period of Report": "2014-12-31"},
        "identity_crosscheck_passed": True,
    }
    coverage = e.financial_coverage(parsed, sample(), index, url)
    assert coverage["identity_crosscheck_passed"]
    assets = coverage["families"]["Assets"]
    assert (
        len(assets["current_candidates"]) == len(assets["other_period_candidates"]) == 1
    )
    assert coverage["families"]["Liabilities"]["status"] == "missing_current_candidate"
    assert not coverage["historical_availability_verified"]


def test_context_dimensions_exclude_consolidated_candidates():
    xml = XML.replace(
        b"<entity><identifier",
        b'<entity><segment xmlns:d="http://xbrl.org/2006/xbrldi">'
        b'<d:explicitMember dimension="us-gaap:Axis">'
        b"us-gaap:Member</d:explicitMember></segment><identifier",
    )
    parsed = e.parse_xbrl(xml)
    coverage = e.financial_coverage(parsed, sample(), None, "https://www.sec.gov/a.xml")
    assert not coverage["families"]["Assets"]["current_candidates"]
    assert not coverage["identity_crosscheck_passed"]


def test_unknown_context_retained_but_not_coverage():
    parsed = e.parse_xbrl(
        XML.replace(
            b'contextRef="current" unitRef="usd"', b'contextRef="missing" unitRef="usd"'
        )
    )
    assert not parsed["facts"][0]["context_found"]
    coverage = e.financial_coverage(parsed, sample(), None, "https://www.sec.gov/a.xml")
    assert not coverage["families"]["Assets"]["current_candidates"]


def test_duplicate_context_and_entity_declarations_rejected():
    with pytest.raises(ValueError, match="entity/doctype"):
        e.parse_xbrl(b"<!DOCTYPE xbrl>" + XML)
    with pytest.raises(ValueError, match="Duplicate context"):
        e.parse_xbrl(XML.replace(b'id="prior"', b'id="current"'))


def test_index_identity_uses_filer_cik_not_accession_prefix():
    html = b"""<html><body>SEC Accession No. 0000000001-14-000001
 Form 10-K - Annual report CIK: 0000000001
 <div class="infoHead">Filing Date</div><div class="info">2015-02-01</div>
 <div class="infoHead">Accepted</div><div class="info">2015-02-01 17:00:00</div>
 <div class="infoHead">Period of Report</div><div class="info">2014-12-31</div>
 <table class="tableFile"><tr><td>1</td><td>INSTANCE</td>
 <td><a href="a.xml">a.xml</a></td><td>EX-101.INS</td>
 <td>100</td></tr></table>"""
    index = e.index_identity(html, "https://www.sec.gov/Archives/index.htm", sample())
    assert index["identity_crosscheck_passed"]
    assert index["documents"][0]["url"] == "https://www.sec.gov/Archives/a.xml"
    changed = dict(sample(), cik="0000000002")
    assert not e.index_identity(html, "https://www.sec.gov/index.htm", changed)[
        "identity_crosscheck_passed"
    ]


def test_candidates_do_not_assert_date_semantics():
    spans = e.evidence_spans(
        "On June 1, 2012 the company announced a restatement.", "page 1"
    )
    assert spans and all(s["interpretation"].startswith("candidate") for s in spans)


def test_legacy_dei_and_gaap_taxonomy_is_recognized():
    old = XML.replace(
        b"http://xbrl.sec.gov/dei/2014-01-31", b"http://xbrl.us/dei/2009-01-31"
    )
    old = old.replace(
        b"http://fasb.org/us-gaap/2014-01-31", b"http://xbrl.us/us-gaap/2009-01-31"
    )
    parsed = e.parse_xbrl(old)
    assert e.dei_value(parsed, "EntityCentralIndexKey") == "0000000001"
    assert parsed["facts"][0]["concept_family_candidate"] == "Assets"


def test_xml_whitespace_normalized_without_losing_raw_dates_or_values():
    xml = XML.replace(
        b"<instant>2014-12-31</instant>", b"<instant>\n2014-12-31\n</instant>"
    )
    xml = xml.replace(b">0000000001</identifier>", b">\n0000000001\n</identifier>")
    xml = xml.replace(b">10-K</dei:DocumentType>", b">\n10-K\n</dei:DocumentType>")
    parsed = e.parse_xbrl(xml)
    assert parsed["contexts"]["current"]["period"]["instant"] == "2014-12-31"
    assert parsed["contexts"]["current"]["period_raw"]["instant"] == "\n2014-12-31\n"
    assert parsed["contexts"]["current"]["identifier"] == "0000000001"
    assert parsed["contexts"]["current"]["identifier_raw"] == "\n0000000001\n"
    assert e.dei_value(parsed, "DocumentType") == "10-K"
    assert parsed["dei"]["DocumentType"][0]["value"] == "\n10-K\n"


def test_multi_registrant_dei_requires_selected_consolidated_context():
    parsed = e.parse_xbrl(XML)
    parsed["contexts"]["subsidiary"] = dict(
        parsed["contexts"]["current"], dimensions=["subsidiary"]
    )
    parsed["dei"]["EntityCentralIndexKey"].append(
        {"value": "0000000002", "context_ref": "subsidiary"}
    )
    assert e.dei_value(parsed, "EntityCentralIndexKey") is None
    assert e.dei_value(parsed, "EntityCentralIndexKey", "0000000001") == "0000000001"
    assert e.dei_value(parsed, "EntityCentralIndexKey", "0000000002") is None
    parsed["dei"]["EntityCentralIndexKey"][0]["value"] = "0000000002"
    assert e.dei_value(parsed, "EntityCentralIndexKey", "0000000001") == "0000000002"
