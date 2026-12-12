# Durable findings

Latest status (2026-09-28): exact LM repair completed and promoted for M2. The M2 implementation passed 126 tests and real-data preflight with zero model fits; user-run results are pending. See [preparation evidence](../audits/2026-09-28-m2-preparation.md). Earlier findings below retain their original evidence dates.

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

## 2026-12-12 — v2 baselines: era reversal, new features and serial exclusion

Evidence: [experiment log](../experiment_log.md#2026-12-12--v2-baselines-a-a_serial-and-b-completed); runs under `reports/v2_baselines/`; protocol [D-013](DECISIONS.md#d-013--pre-registered-v2-baseline-protocol).

| Finding | Evidence | Implication |
| --- | --- | --- |
| M2's 23 features reverse after 2007. | Run A: ROC-AUC 0.55–0.67 in 8 of 9 folds 1998–2006, but 0.36–0.49 in all 9 folds 2010–2018. | A single macro average hides an era effect; report early and late folds separately. |
| The v2 features remove the late-era reversal. | Run B: ROC-AUC above 0.5 in all 9 late folds (mean 0.62); recall 18.5% vs 7.0% for A, interval +8.2 to +15.2 pts. | v2 features carry real retrospective signal; the gain must be attributed before it is trusted. |
| Serial-fraud exclusion barely matters here. | A_serial − A recall −0.1 pts (−1.0 to +1.2). | The earlier expectation that repeat companies inflated M2 is not supported. Keep the exclusion as the correct protocol. M2's 9.7% → A's 7.0% is driven by the other v2 changes together, which these runs do not separate. |
| Detection extends to companies without a fraud history. | B new-company recall 14.0% vs 6.9% for A (+3.5 to +11.8 pts), on 295 new-company test positives. | The most conservative measure also improves, though per-fold counts are small (6–39). |
| Filing delay is the strongest new single feature, with a possible after-the-fact component. | Univariate AUC (no fitting): 0.64 in 1998–2006, 0.57 in 2010–2018. Filings more than 365 days late are 11.9% positive (159 filings) against 2.5% overall. | Some late filings may follow public disclosure of the misconduct (compare the 2026-10-01 non-reliance finding), which would make detection partly after the fact. Tested by the D-014 runs. |
| A row-order dummy understated random review. | Seeded tie-break dummy: 4.0% recall; M2 row-order dummy: 2.9%. | Compare models against random review, not against a tie-ordered dummy. |
