# Durable findings

Latest status (2026-09-29): M1 and the user-run M2 baselines are complete retrospective benchmarks; prospective-readiness findings are appended below. See [current state](STATE.md) and [verified baseline results](../experiment_log.md#2026-09-28--corrected-baselines-completed-and-reviewed). Earlier findings retain their original evidence dates and are superseded by the completed repair and baseline evidence below.

Observed: 2026-09-27. Paths below are relative to the actual repository root. These findings distinguish local evidence from proposals and do not claim a complete code audit.

| Finding | Evidence/source | Roadmap implication |
| --- | --- | --- |
| Development chronology is repaired in the present feature file. | Live `scripts/audit_temporal_folds.py` output: 41,748 rows, 21 folds, zero mismatch/overlap, pass; `data/processed/features/trainval_features.parquet`. | Verify and freeze current inputs; avoid an unnecessary rebuild. This check does not prove label availability. |
| Historical results cannot establish current model validity. | `README.md`, `docs/model_card.md`, `docs/audits/2026-08-17-temporal-validation-audit.md` invalidate Trial 196; `src/models/xgboost_model.py` rejects historical final evaluation. | Preserve the permanent 2019-2022 closure and distinguish new development results from independent confirmation. |
| No replacement strict-time model result was established. | Source declares experiment `xgboost_lm_text_surface_probability_v3_strict_time`; inspected `reports/models/` contains xgboost, v1 and v2 directories, not v3. | Corrected baseline and candidate evidence are remaining work. Absence at the expected location is not a search of every external machine or archive. |
| Label timing remains a consequential research question. | `docs/methodology.md` and `src/evaluation/label_maturity.py` explicitly leave AAER dateTime semantics unverified. That audit defaults to historical test features. | Resolve development label lineage separately; do not repurpose the historical audit or equate source-record time with publication time. |
| Fold coverage and queue ties need explicit reporting. | `src/evaluation/cross_validation.py` skips years with fewer than 30 positives and selects ceil(5% * n) rows using stable descending score order. | Publish omitted years and deterministic tie behavior; tied dummy scores can depend on input order and are not automatically a random ranking baseline. |
| Search objective and final selection serve different purposes. | `src/models/xgboost_model.py`: PR-AUC optimization, 200 default trials, CUDA, chronological calibration; `docs/model_card.md`: positive Brier gate, Recall@5% selection, PR-AUC tie-breaker. | Freeze and justify the contract and budget before a new search. Do not assume a default run is approved. |
| Baseline implementations exist, but their current results were not reproduced. | `src/models/dummy_classifier.py`, `src/models/logistic_regression.py`; latter retains Optuna storage paths. | Reuse code only after preflight; do not reuse old fitted/tuned artifacts without provenance verification. |
| Planning and presentation state is stale or incomplete. | `docs/experiment_log.md` has only a heading; `report.md` is a July baseline handoff; README/model card still instruct a rebuild. `src/features/behavioral_features.py` is a module docstring only; several feature parquet files are five-byte placeholders. | Update claims from actual run manifests and treat future feature families as proposals, not completed capabilities. |
| Portable historical evidence is available. | Live `python demo/generate_xgboost_demo.py --check` succeeded. | Build on the existing demo for a research release; this validates evidence inputs, not browser rendering or new model quality. |

Prior-session memory helped locate the correctly spelled checkout and identify safeguards to verify. Current roadmap completion claims rely on the live repository inspection and checks above, not on remembered model results or old test counts.

## 2026-09-27 — Exact LM match key checked before rebuilding

A read-only development/source inspection found one LM row per `(CIK, accession)` for all 41,748 targets, with zero date/form/CPR mismatches. Accession alone returned 43,001 source rows; 358 target URLs have a directory CIK different from the target CIK. Preserve target company identity instead of inferring it from the URL or accession prefix.

Source definitions, current hashes, counts and daily-availability limits are recorded in [the repair specification](../lm_filing_match_spec.md), with LM and SEC references checked on 2026-09-27. This is planning evidence, not a completed rebuild.

## 2026-09-28 — Completed exact LM repair evidence

Executed: 2026-09-28 (Asia/Kolkata), following the 2026-09-27 repair plan.

### Disposition

M1 source-identity repair is complete for a separate retrospective development candidate. All 41,748 filings match by CIK and accession; the independent checker recomputed those matches from the frozen CSV and verified the candidate. This records the repair-stage evidence; the candidate was subsequently promoted and used in the completed M2 baselines. No historical 2019-2022 dataset was read.

The [original M1 preflight](../audits/2026-09-27-development-preflight.md) remains the reference for the canonical file. Its company/year coverage is not an exact-filing coverage measure. The [specification](../lm_filing_match_spec.md) defines source semantics and the daily availability limitation.

### Reproducible outputs and provenance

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

### Observed comparison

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

### Validation and remaining limits

- Full regression suite: 103 passed. One existing pandas warning comes from an intentionally invalid-date test. Parser, duplicates/conflicts, amendments, malformed identifiers, late dates, cross-chunk matching, null metadata batches, input/ledger drift, failed output retention, no-overwrite, CLI boundaries and independent tamper rejection are covered.
- Ruff lint and formatting: passed; 67 files checked for formatting.
- Historical demo evidence check: passed against saved artifacts; no historical evaluation dataset was opened.
- `git diff --check`: passed. The existing Git line-ending warning concerns an already modified preflight document; this repair did not change it.
- Candidate temporal/quality checks and original-reference hashes: passed. Completion manifest artifact hashes: passed.

Availability remains `filing_date_only`. Exact public dissemination/acceptance time and historical LM dictionary/feature vintage remain unverified; both verification flags are false. Counts describe the vendor's cleaned filing summaries, not MD&A-only counts. Label availability remains unresolved; research scope is retrospective recorded-case ranking.

At the repair stage, promotion and model execution were still pending. Both were subsequently completed for M2; no optimization, GPU job or SHAP followed. See the current state and experiment log.
## 2026-09-29 — Wayfinder prospective-readiness inspection

Scope: code and documentation inspection plus separately linked primary-source research. No dataset reads, new metrics, fitting, tuning, model selection or historical evaluation access. These findings explain the gap between the current retrospective benchmark and the user's prospective destination.

- **Labels currently encode period overlap, not a warning target.** `src/ingestion/merge_labels.py` marks filings positive when reporting date or fiscal-year end overlaps an eventually recorded misconduct period; `src/ingestion/ingest_labels.py` persists period/certainty fields and CIK, not disclosure availability. A prospective design needs event identity, public-disclosure evidence and label availability in addition to accounting-period membership. A warning about a later disclosure is not automatically prediction of misconduct onset.
- **The chronological guard is necessary but insufficient.** `src/evaluation/temporal.py` orders filing dates at daily resolution. It does not verify public dissemination times, label availability at historical training cutoffs, outcome-horizon completion or feature vintages. New prospective rules should be a separate contract, preserving the completed benchmark.
- **Feature expansion is real implementation work.** The active schema in `configs/settings.py` contains seven LM densities and sixteen MD&A surface features. Financial, behavioral, semantic and embedding modules are docstring placeholders. Issuer-history, financial and richer text features are hypotheses, not currently implemented capabilities or established improvements.
- **The legacy optimizer is not the new experiment runner.** `src/models/xgboost_model.py` retains canonical-data loading and historical 200-trial/CUDA defaults; the promoted input and bounded comparison need deliberate integration. No entry point was invoked.
- **Broader search requires stronger evaluation separation.** The completed folds have already informed development decisions. Additional model/feature selection on them remains development research; evidence of generalization needs a separately designed selection/evaluation split and ultimately genuinely untouched confirmation. Repeated filings for one issuer/event also require explicit aggregation and uncertainty treatment. This is a design implication, not a measured performance failure of an unbuilt prospective model.

The [Wayfinder map](ROADMAP.md#wayfinder-map-strongest-defensible-prospective-early-warning-model) and its [decision tickets](DECISIONS.md#wf-001--establish-public-disclosure-timestamp-sources) hold the remaining questions. Earlier retrospective findings retain their original scope and status.

## 2026-10-01 — Phase B source collection remains incomplete

[Collection evidence](../../reports/prospective_feasibility/collection-20260930T092438Z/FEASIBILITY.md): 76 reconciled attempts yielded nine verified selected filing indexes and ten candidate enforcement-source leads. Complete event lineage, earliest-public-signal adjudication and accession-linked financial fact sets were not established. Two selected groups extend into 2019 and remain quarantined. The original collection deadline expired after interruption; finalization made no further external requests.

The Advanced Drainage source excerpt indicates that its selected 2016-03-29 filing followed a 2015-08-17 public non-reliance announcement. Period-overlap labels therefore cannot automatically define a pre-disclosure warning risk set. Hain's selected index displays after-hours acceptance on the day before its assigned filing date; availability needs its own convention and evidence. These are source leads/metadata findings, not a completed prospective target or measured model performance. Browser access failures, unarchived original documents, incomplete independent review and unrecovered AAER lineage remain explicit prerequisites.

## 2026-12-12 — v2 baselines: era reversal, new features and serial exclusion

Evidence: [experiment log](../experiment_log.md#2026-12-12--v2-baselines-a-a_serial-and-b-completed); runs under `reports/v2_baselines/`; protocol [D-013](DECISIONS.md#d-013--pre-registered-v2-baseline-protocol).

| Finding | Evidence | Implication |
| --- | --- | --- |
| ~~M2's 23 features reverse after 2007.~~ **Withdrawn 2026-12-25:** calibration caused the reversal (D-016). | Run A: ROC-AUC 0.55–0.67 in 8 of 9 folds 1998–2006, but 0.36–0.49 in all 9 folds 2010–2018. | A single macro average hides an era effect; report early and late folds separately. |
| ~~The v2 features remove the late-era reversal.~~ **Withdrawn 2026-12-25:** there was no reversal in the features. | Run B: ROC-AUC above 0.5 in all 9 late folds (mean 0.62); recall 18.5% vs 7.0% for A, interval +8.2 to +15.2 pts. | The corrected gain is +8.4 pts (+4.1 to +12.7), carried mostly by filing delay. [Results](../experiment_log.md#2026-12-25--six-v2-runs-repeated-with-the-ranking-fixed-d-016). |
| Serial-fraud exclusion barely matters here. | A_serial − A recall −0.1 pts (−1.0 to +1.2). | The earlier expectation that repeat companies inflated M2 is not supported. Keep the exclusion as the correct protocol. With ranking fixed, A finds 10.5% and M2 about 11.9%; the recorded 9.7% and 7.0% both reflect the calibration defect. Corrected A_serial − A: −0.2 pts (−1.5 to +1.5). |
| Detection extends to companies without a fraud history. | B new-company recall 14.0% vs 6.9% for A (+3.5 to +11.8 pts), on 295 new-company test positives. | The most conservative measure also improves, though per-fold counts are small (6–39). |
| Filing delay is the strongest new single feature, with a possible after-the-fact component. | Univariate AUC (no fitting): 0.64 in 1998–2006, 0.57 in 2010–2018. Filings more than 365 days late are 11.9% positive (159 filings) against 2.5% overall. | Some late filings may follow public disclosure of the misconduct (compare the 2026-10-01 non-reliance finding), which would make detection partly after the fact. Tested by the D-014 runs. |
| Filing delay carries B's gain; filings more than 365 days late do not (2026-12-25). | B_no_delay − B recall −12.0 pts (−15.1 to −8.5); B_no_late − B +0.1 pts (−0.8 to +1.0) on shared rows. [Results](../experiment_log.md#2026-12-25--filing-delay-follow-ups-b_no_delay-and-b_no_late-completed). | Corrected under D-016: −9.8 pts (−12.5 to −6.6) and +0.1 pts (−0.8 to +1.0); [results](../experiment_log.md#2026-12-25--six-v2-runs-repeated-with-the-ranking-fixed-d-016). Whether the other 37 features add to delay alone is inconclusive (+2.7 pts, −0.2 to +4.0). Do not present B as evidence that filing text detects misconduct. Moderately late filings (121–365 days) still need a check for prior public disclosure. |
| A row-order dummy understated random review. | Seeded tie-break dummy: 4.0% recall; M2 row-order dummy: 2.9%. | Compare models against random review, not against a tie-ordered dummy. |
