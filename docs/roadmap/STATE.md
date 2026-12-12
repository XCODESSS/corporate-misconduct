# Project state

Updated: 2026-09-28

## Current

**M1 repair is promoted for M2; M2 implementation is ready for the user to run.** Promotion commit `07e7be2` registers the checked candidate in `configs/development_input.json`; implementation commit `ec69ee2` adds no-fit preflight and explicitly gated skeleton/full execution. See the [run guide](../m2_baselines.md) and [preparation checks](../audits/2026-09-28-m2-preparation.md). No models were fitted and no M2 predictive results exist yet.

Actual repository: `<path to this repository>`; the task workspace spelling `corperate` is a separate directory. Protocol/audit commits: `6b7be98`, `699dcaa`, `fa2cc38`, `b78fe13`. Repair commits: `e3a46fc`, `aa74d7a`, `0c55bb8`, `793c3dc`.

## Verified candidate evidence

- Run: `reports/lm_filing_repair/27571c3763cfdf4f04466ab37a81aa19da9f7b14c358e8b6130100fc0943b79f/`; completion manifest and all artifact hashes checked.
- 41,748 of 41,748 exact CIK/accession matches; zero unresolved targets, conflicting identities, date/form/CPR mismatches, missing CPR or zero-word sources.
- 358 URL-directory CIK differences are retained as warnings; no company identity was inferred from the URL directory or accession prefix.
- All 35 non-LM columns, rows, order, labels, dates, text and stable IDs unchanged. All original protected files retain their hashes.
- 21 eligible chronological folds; zero filing-year mismatch or temporal overlap; zero duplicate stable IDs, missing model features or infinite model features.
- 103 regression tests pass; Ruff lint/format, dependency, saved historical-demo and Git whitespace checks pass.
- Candidate SHA-256: `4ab8e12130e09dc8d0b6cb89c41e3ab62fd7879767caf63e55e9842f089b113d`.

## Boundaries and limits

Canonical reference data and existing M1 machine reports remain unchanged. The candidate is now promoted through a new input pointer for M2. No model fit, optimization, GPU job, SHAP, historical evaluation dataset read or new model result occurred. Existing historical artifacts remain nonconfirmatory.

Source availability is verified only at recorded filing-date resolution. Exact public time, historical processed-feature vintage and as-of label availability remain unverified. This supports retrospective recorded-case ranking, not historical deployment or independent future validation.

## M2 preparation evidence

- No-fit real-data preflight passed with 41,748 rows and 23 ordered features.
- First eligible skeleton year: 1998. Full frozen schedule: 21 years, 1998-2018.
- Scope digest: `db28958f9b2feeac41029fc52456c23a5a13cd5037dd055b09f0b52add33a219`.
- 126 tests pass; real fitting is blocked in M2 tests and replaced with fixed-score/recording fakes. Ruff lint/format (73 files), pip check and whitespace checks pass.
- Model output directory `reports/m2_baselines/` has not been created by this preparation. Synthetic test outputs live only in temporary fixtures.

## Next action

**v2 baselines completed (2026-12-12).** Run B (all 38 v2 features) found 18.5% of frauds in the top-5% queue against 7.0% for M2's features (paired interval +8.2 to +15.2 pts), and removed the post-2010 reversal; serial exclusion changed nothing. See the [experiment log](../experiment_log.md#2026-12-12--v2-baselines-a-a_serial-and-b-completed). Next: implement and run the filing-delay follow-ups pre-registered in [D-014](DECISIONS.md#d-014--pre-registered-filing-delay-follow-up-runs).

**v2 baseline protocol ready for user runs (2026-12-12).** Pre-registered in [D-013](DECISIONS.md#d-013--pre-registered-v2-baseline-protocol). Check: `python scripts/run_v2_baselines.py preflight` (no fitting). Run: `python scripts/run_v2_baselines.py run --run A --execute`, then `--run A_serial`, then `--run B`. Compare: `python scripts/run_v2_baselines.py compare --left <A dir> --right <A_serial dir>` and `--left <A dir> --right <B dir>` (directory names under `reports/v2_baselines/`). Headline metrics: `recall_lift`, `new_company_recall`, `pr_auc_lift`.

**Development dataset v2 code ready for user build (2026-12-12).** Bugs 1a–1g, cleaning items and four new feature groups are implemented and tested; see [D-012](DECISIONS.md#d-012--development-dataset-v2-preprocessing-fixes-label-corrections-new-features). The user builds it with `python -m src.pipeline.run_v2_pipeline --through features` (resume with `--from <stage>`). Outputs: `data/processed/v2/development_features.parquet` and its manifest; stage reports in `data/interim/v2/validated/`. Frozen M1/M2 artifacts are untouched. Next: inspect `quality_check_report.json` → `development_label_rates` (dropped-filing bias check), then a separately planned, user-run baseline on v2.

The user runs preflight, then the 1998 skeleton with `--execute` and a chosen time budget. Review its completed output before invoking full mode with that skeleton ID. Exact PowerShell commands are in [M2 run guide](../m2_baselines.md). The agent is explicitly not authorized to run models.

M2 completion, convergence, measured runtime and predictive performance await those user runs. M3 remains outside this implementation. The old legacy baseline entry points still use canonical reference data; use the new M2 CLI.

## Previous canonical-reference evidence (2026-09-27)

The following results still describe the unchanged canonical file, not the candidate:

- Temporal audit: 41,748 development rows, 21 eligible folds, zero filing-year mismatch and zero temporal overlap.
- LM audit: 41,150 key matches; 598 unmatched; 39,248 matched source dates disagree with the target; 135,083 additional source rows share required lookup keys.
- Zero selected source dates later than the target does not establish exact filing identity. Source alignment and first-row ambiguity remain blockers.
- No duplicate stable filing IDs; 600 missing values per LM density feature; zero missing text-surface values or infinite features.
- Research scope frozen to retrospective recorded-case ranking; as-of label availability remains unverified.
- 47 synthetic regression tests pass in both the existing and clean pinned environments; lint/format and historical demo evidence checks pass. Clean dependency installation and pip check pass; the clean environment reproduces the exact saved audit digest.
