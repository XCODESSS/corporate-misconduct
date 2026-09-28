# Exact LM filing repair results

Executed: 2026-09-28 (Asia/Kolkata), following the 2026-09-27 repair plan.

## Disposition

M1 source-identity repair is complete for a separate retrospective development candidate. All 41,748 filings match by CIK and accession; the independent checker recomputed those matches from the frozen CSV and verified the candidate. The candidate is ready for review for retrospective comparison. It is not promoted or trained, and no historical 2019-2022 dataset was read.

The [original M1 preflight](2026-09-27-development-preflight.md) remains the reference for the canonical file. Its company/year coverage is not an exact-filing coverage measure. The [specification](../lm_filing_match_spec.md) defines source semantics and the daily availability limitation.

## Reproducible outputs and provenance

Run: `reports/lm_filing_repair/27571c3763cfdf4f04466ab37a81aa19da9f7b14c358e8b6130100fc0943b79f/`.

- [Reference manifest](../../reports/lm_filing_repair/27571c3763cfdf4f04466ab37a81aa19da9f7b14c358e8b6130100fc0943b79f/reference.json)
- [Match ledger](../../reports/lm_filing_repair/27571c3763cfdf4f04466ab37a81aa19da9f7b14c358e8b6130100fc0943b79f/matches.parquet)
- [Inspection](../../reports/lm_filing_repair/27571c3763cfdf4f04466ab37a81aa19da9f7b14c358e8b6130100fc0943b79f/inspection.json)
- [Separate development candidate](../../reports/lm_filing_repair/27571c3763cfdf4f04466ab37a81aa19da9f7b14c358e8b6130100fc0943b79f/trainval_features.parquet)
- [Full comparison](../../reports/lm_filing_repair/27571c3763cfdf4f04466ab37a81aa19da9f7b14c358e8b6130100fc0943b79f/comparison.json)
- [Completion manifest](../../reports/lm_filing_repair/27571c3763cfdf4f04466ab37a81aa19da9f7b14c358e8b6130100fc0943b79f/complete.json)

These files are local, ignored outputs. Completion hashes were checked after the run. Existing run directories cannot be overwritten; repeating inspection on identical inputs intentionally refuses. The independent comparison reproduces source matches and density arithmetic without trusting candidate values or the saved ledger.

| Artifact | SHA-256 |
| --- | --- |
| Canonical development reference, unchanged | `758fc97606c9e012a7c1d57dd88639afac5b153af0ad45b1145cbe5af44e4038` |
| LM source CSV, unchanged | `a3e847b450a2842fd7ee4e1f24025256f68721d32052879d51cb5e1bdd92878f` |
| Repaired candidate | `4ab8e12130e09dc8d0b6cb89c41e3ab62fd7879767caf63e55e9842f089b113d` |
| Original M1 content digest, unchanged | `927ee9851b126463e79aee6a486ff6d5776a350f7b16891cd0358bbd3ce03e11` |
| Match ledger | `13e363e83fb4c4f4592be5a8320967bdd5b92b05c16e428d943e89a2fc436122` |

All protected inputs, protocol and existing machine reports were checked before/after stages. The run ID also hashes the repair code, reused audit helpers, source specification and ordered model feature list.

Implementation commits, in order: `e3a46fc` (identity parsing), `aa74d7a` (matching), `0c55bb8` (isolated writer), `793c3dc` (independent comparison and CLI). The optional execution skills were unavailable; execution followed the plan directly without additional agents.

Environment: existing pinned Python 3.12 environment at `<temporary environment>/Scripts/python.exe`. No dependency installation was needed; `pip check` passed.

```powershell
& $m1Python scripts/repair_development_lm.py inspect
& $m1Python scripts/repair_development_lm.py build --run-id 27571c3763cfdf4f04466ab37a81aa19da9f7b14c358e8b6130100fc0943b79f
& $m1Python scripts/repair_development_lm.py check --run-id 27571c3763cfdf4f04466ab37a81aa19da9f7b14c358e8b6130100fc0943b79f
```

The commands above were run sequentially. Build followed successful inspection. Check wrote `complete.json` last; rerunning against this completed directory refuses to overwrite it.

## Observed comparison

| Check | Reference | Candidate |
| --- | ---: | ---: |
| Rows | 41,748 | 41,748 |
| Coverage | 41,150 company/year key matches | 41,748 checked exact filing matches |
| Missing source rows | 598 under old rule | 0 |
| Missing values per LM count | 598 | 0 |
| Missing values per LM density | 600 | 0 |
| Zero word denominators | 2 | 0 |
| Infinite LM values | 0 | 0 |
| Eligible chronological folds | 21 | 21 |
| Filing-year mismatch / temporal overlap | 0 / 0 | 0 / 0 |

There are zero source date/form/CPR mismatches, later-than-target source dates, missing CPR, identical source duplicates or unresolved targets in the exact match ledger. There are 358 URL-directory CIK differences; target CIK plus accession still matches exactly. No target amendments are present; synthetic tests cover amendment separation.

All 35 non-LM columns compare equal, including MD&A, text-surface features, labels, filing/reporting dates, URLs and row order. Ordered stable-ID digest is unchanged: `65012c5df9f96f078979dfe810a77e357aaf82085c5aa11ef81c14d384b4bf02`. No stable IDs are duplicated. All model features in the candidate are finite and nonmissing.

Only the eight LM counts and seven densities were replaced; documented `lm_` metadata was appended. Densities use the matched filing's `N_Words` denominator. Changed counts below include missing-to-value changes; there were no value-to-missing changes.

| Feature | Changed rows | Missing to value | Missing before / after |
| --- | ---: | ---: | ---: |
| `N_Words` | 39,853 | 598 | 598 / 0 |
| `N_Negative` | 39,735 | 598 | 598 / 0 |
| `N_Positive` | 39,407 | 598 | 598 / 0 |
| `N_Uncertainty` | 39,622 | 598 | 598 / 0 |
| `N_Litigious` | 39,638 | 598 | 598 / 0 |
| `N_StrongModal` | 39,313 | 598 | 598 / 0 |
| `N_WeakModal` | 39,323 | 598 | 598 / 0 |
| `N_Constraining` | 39,531 | 598 | 598 / 0 |
| `negative_density` | 39,855 | 600 | 600 / 0 |
| `positive_density` | 39,855 | 600 | 600 / 0 |
| `uncertainty_density` | 39,855 | 600 | 600 / 0 |
| `litigious_density` | 39,854 | 600 | 600 / 0 |
| `strong_modal_density` | 39,855 | 600 | 600 / 0 |
| `weak_modal_density` | 39,855 | 600 | 600 / 0 |
| `constraining_density` | 39,855 | 600 | 600 / 0 |

## Validation and remaining limits

- Full regression suite: 103 passed. One existing pandas warning comes from an intentionally invalid-date test. Parser, duplicates/conflicts, amendments, malformed identifiers, late dates, cross-chunk matching, null metadata batches, input/ledger drift, failed output retention, no-overwrite, CLI boundaries and independent tamper rejection are covered.
- Ruff lint and formatting: passed; 67 files checked for formatting.
- Historical demo evidence check: passed against saved artifacts; no historical evaluation dataset was opened.
- `git diff --check`: passed. The existing Git line-ending warning concerns an already modified preflight document; this repair did not change it.
- Candidate temporal/quality checks and original-reference hashes: passed. Completion manifest artifact hashes: passed.

Availability remains `filing_date_only`. Exact public dissemination/acceptance time and historical LM dictionary/feature vintage remain unverified; both verification flags are false. Counts describe the vendor's cleaned filing summaries, not MD&A-only counts. Label availability remains unresolved; research scope is retrospective recorded-case ranking.

Next gate: review and explicitly promote this specific candidate before a separately approved M2 dummy/logistic baseline run. No optimization, GPU job, SHAP, model-input redirection or new model metric was produced.
