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
