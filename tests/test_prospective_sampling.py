"""Synthetic checks for the metadata-only pilot selection contract."""

import unittest

from scripts.sample_prospective_feasibility import build_selection, parse_date


def row(cik, year=2010, label=1, start="2008-01-01", end="2015-12-31"):
    return {
        "cik": str(cik),
        "filing_date": f"12-03-{year}",
        "reporting_date": f"{year - 1}-12-31",
        "filing_type": "10-K",
        "filing_year": year,
        "fraudulent": label,
        "url": f"https://example.invalid/{cik}/{year}",
        "lm_accession": f"{cik:010d}-{year % 100:02d}-000001",
        "matched_fraud_start": start,
        "matched_fraud_end": end,
    }


class SamplingTests(unittest.TestCase):
    def test_compact_and_dashed_accessions_have_same_sampling_key(self):
        dashed = row(1, label=0)
        compact = {**dashed, "lm_accession": dashed["lm_accession"].replace("-", "")}
        first, _ = build_selection([dashed])
        second, _ = build_selection([compact])
        self.assertEqual(first, second)

    def test_issuer_exclusivity_and_spanning_period(self):
        rows = [row(1), row(1, 2015), row(1, 2016, 0), row(2, 2015), row(3, 2016, 0)]
        selected, details = build_selection(rows)
        self.assertEqual(len(selected), len({r["cik"] for r in selected}))
        positive = next(r for r in selected if r["cik"] == "0000000001")
        self.assertEqual(positive["stratum"], "2009-2013")
        self.assertEqual(len(positive["member_filing_ids"]), 2)
        self.assertEqual(sum(r["selected"] for r in details["strata"]), 3)

    def test_ranking_independent_of_source_row_order(self):
        rows = [row(i) for i in range(1, 25)] + [row(i, label=0) for i in range(25, 40)]
        original, _ = build_selection(rows)
        reversed_rows, _ = build_selection(list(reversed(rows)))
        self.assertEqual(
            [r["key"] for r in original], [r["key"] for r in reversed_rows]
        )
        self.assertEqual(sum(r["kind"] == "positive" for r in original), 10)
        self.assertEqual(sum(r["kind"] == "background" for r in original), 5)

    def test_missing_period_excluded_without_replacement_or_guess(self):
        selected, details = build_selection([row(1, start=None), row(2, label=0)])
        self.assertEqual([r["kind"] for r in selected], ["background"])
        self.assertEqual(
            details["invalid_or_outside_groups"][0]["reason"], "invalid_period"
        )
        self.assertEqual(details["strata"][0]["unfilled_slots"], 10)

    def test_closed_boundary_and_year_mismatch_rejected(self):
        for item in [row(1, 2019), {**row(1), "filing_year": 2009}]:
            with self.assertRaises(ValueError):
                build_selection([item])

    def test_duplicate_identity_rejected(self):
        with self.assertRaises(ValueError):
            build_selection([row(1), row(1)])

    def test_dates_not_guessed(self):
        self.assertEqual(parse_date("12-03-2010").isoformat(), "2010-03-12")
        with self.assertRaises(ValueError):
            parse_date("03/12/2010")


if __name__ == "__main__":
    unittest.main()
