# D-015 check 2: offline first pass

Date: 2026-12-25. Rules: [D-015](../roadmap/DECISIONS.md#d-015--is-filing-delay-a-warning-sign-or-an-after-the-fact-marker). Status: **incomplete; no verdict.** No downloads or model runs were made.

## Frozen cases

75 filings from 71 companies, written before any lookup to `reports/d015_disclosure_check/cases.csv` (SHA-256 `309666f6186b121867e05b0dceae20dcb95af3b504bdc05313508507d10ae2d8`). The 15 second-review cases (seed 52) are marked in the same file. `reports/` is not tracked by git, so this hash is the committed record. Rebuild with `python scripts/freeze_d015_cases.py freeze`.

## What was read

Only the MD&A section of each filing is saved locally, not the whole filing. `python scripts/freeze_d015_cases.py extract` pulls passages mentioning restatements, investigations, auditor changes, lawsuits or late filing. The reviewer (Claude) read up to five of the strongest sentences per case, not every passage or the full MD&A. This is therefore only part of search step 1.

## Leads, not codes

D-015 requires the original announcement, so what a filing says about earlier events is a lead only. Per-case levels are in `reports/d015_disclosure_check/first_pass.csv`.

| Lead in the sentences read | Filings |
| --- | --- |
| EXPLICIT: says the accounting problem was announced, disclosed or in litigation before this filing | 20 |
| PROBLEM: describes an accounting problem, but not clearly that it was already public | 39 |
| NONE: no relevant lead, or only an ambiguous one | 16 |

These counts are not the low and high shares in the decision rule. MD&A often omits such history, so NONE does not mean NONE_FOUND.

## Provisional codes

Three cases have an original company press release saved from Phase B (`reports/prospective_feasibility/recovery-20261001T133545Z-…`; file hashes verified). Each predates the filing and names the accounting problem:

| Case | Release | Filed | Signal | Source file |
| --- | --- | --- | --- | --- |
| D015-59 ModusLink | 2012-06-11 | 2013-01-11 | Expects to restate; earlier statements not to be relied upon; SEC inquiry | `002-body.bin` |
| D015-60 Magnum Hunter | 2013-03-18 | 2013-06-14 | Annual report delayed; material weaknesses in financial reporting and share-based compensation. The release says no restatement was needed, so this is the least clear-cut of the three | `043-body.bin` |
| D015-67 Advanced Drainage | 2015-08-17 | 2016-03-29 | Will restate; earlier statements not to be relied upon | `044-body.bin` |

**Coded so far: 3 PUBLIC, 72 not yet coded.** Uncoded cases are not UNRESOLVED, because their search is unfinished. Hain Celestial (D015-71) has only a later SEC order describing an August 2016 announcement, so its original is still needed. Freedom Environmental (D015-50, D015-55) shares an issuer with the Phase B sample but has no saved original.

## Data problem

D015-27, Hollinger International, is recorded with a period end of 31 March 2002. Its text reports the year ended 31 December 2002, so the filing came about 90 days after period end, not 365, and was not late by this check's definition. The frozen list is unchanged and the case is flagged. A text scan of the other 74 found no other clear error: 73 mention their recorded period end, and D015-01 does not mention it in the saved text. Wrong period ends would also distort the `filing_delay_log_days` feature, and the rest of the dataset has not been checked.

## Remaining work

1. Prepare an exact request list for the original announcements and SEC filings, for user approval. The user launches any retrieval.
2. Complete the fixed search and code the remaining 72 cases.
3. Have a second reviewer code the 15 marked cases without seeing the first codes.
4. Apply the D-015 decision rule. No conclusion should be drawn before then.
