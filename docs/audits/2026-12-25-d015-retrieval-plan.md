# D-015 check 2: SEC retrieval plan

Date: 2026-12-25. Rules: [D-015](../roadmap/DECISIONS.md#d-015--is-filing-delay-a-warning-sign-or-an-after-the-fact-marker). Status: **ready for approval; nothing has been requested from SEC.**

This covers search step 2 only: each company's own SEC filings from 12 months before period end to the day before the late filing. It does not cover the filings' own full text (step 1), SEC enforcement releases (step 3) or announcements published elsewhere (step 4).

## How it works

1. **Get each company's filing list.** One request per company to `https://data.sec.gov/submissions/CIK##########.json`. This holds recent filings and names any older-history files, whose names cannot be known beforehand. The collector then fetches only those older files whose date range overlaps a case window and whose name matches that company.
2. **Plan the documents, offline.** The planner keeps the fixed forms inside the window and orders them: late-filing notices, 8-Ks, amended 10-Ks and 10-Qs, then 10-Qs, newest first within each group. It keeps up to 30 per case and writes the exact list of URLs. This list needs its own approval.
3. **Get those documents.** Each request is for the complete submission, because the press release is often an exhibit to the 8-K. If a submission is over 8 MB, only its main page is requested, and exhibits would then need a separate look.

EDGAR's quarterly indexes were the alternative. The windows touch 83 quarters, and each index lists every company, so this would download far more to find the same filings.

## Size and limits

| | Filing lists | Documents |
| --- | --- | --- |
| Requests | 71, plus older-history files (number unknown) | Unknown until lists are saved; at most 2,250 (75 × 30) |
| Total attempts allowed, across all launches | 200 | 2,400 |
| Time allowed per launch | 30 minutes | 2 hours |
| Time from the rate limit alone | 1.2 minutes for 71; at most 3.3 for 200 | At most 38 minutes for 2,250 |

The rate is one request per second; SEC's published limit is ten. Slow responses add time, up to 35 seconds each.

- A launch stops at once if SEC refuses access (403 or 429), and after three failures in a row.
- Redirects are not followed, and there are no automatic retries. Running the same command again skips saved files, tries new requests first, then retries failures.
- Every saved file is hashed and re-checked on each launch and before planning. The case list and both request lists are also hash-checked.
- No document dated 2019 or later can enter the document list. The filing lists themselves cover each company's whole history, so they will contain later dates; the planner ignores them.

## Commands

SEC asks automated clients to identify themselves with a contact address. Set this yourself; it is sent only to SEC and is not saved.

```powershell
$env:SEC_USER_AGENT = Read-Host 'Name and contact email for SEC'
python scripts/d015_retrieval.py collect --manifest reports/d015_disclosure_check/listings-3a1e6d886583/request_manifest.json --execute
python scripts/d015_retrieval.py plan-documents --manifest reports/d015_disclosure_check/listings-3a1e6d886583/request_manifest.json
```

The last command prints the document count, total size and new manifest path. Review them before running:

```powershell
python scripts/d015_retrieval.py collect --manifest <path printed above> --execute
```

`python scripts/d015_retrieval.py prepare` has already been run offline and gives the same manifest if repeated. Its full digest is `3a1e6d88658369483a6cfed4b5fc3531bda475a81ff907b45e4589f68179dfb4`; `reports/` is not tracked by git, so this is the committed record.

## What to watch for

- The 30-document cap was set before seeing any filing list. If it cuts filings from a case, or a filing list is missing, the plan marks that case `can_support_none_found: false`. It can still be coded PUBLIC, but not NONE_FOUND. A failed document download has the same effect and must be checked when coding.
- A filing made under a different company number, such as a predecessor's, will not be found.
- D015-27 has a wrong recorded period end. Its window is built from the frozen values, so it starts earlier than it should but still ends the day before the filing.
- The code has been tested only with simulated responses. The first launch is the first test against SEC's real format; an unexpected format is recorded as a failure, not saved as valid.
