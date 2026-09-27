# Development research protocol

Date: 2026-09-27. Contract: `development-protocol-v1`. Scope: roadmap M1 only.

This contract freezes audit and interpretation rules, not permission to train. See [label lineage](audits/2026-09-27-development-label-lineage.md) and [roadmap](roadmap/ROADMAP.md).

## Research contract

| Contract element | Required content |
| --- | --- |
| Contract identity | `development-protocol-v1`; audit-only, training authorization absent |
| Target | Retrospective recorded-case ranking as described above; explain case ascertainment and delayed/missing labels |
| Inputs | Canonical development parquet and canonical LM CSV; source hashes, ordered MODEL_FEATURE_COLUMNS, code hashes and protocol hash recorded by Task 4 |
| Time | Filing dates only, no rows from 2019 onward, expanding calendar-year folds; first year has no training rows; retain all excluded-year counts and reasons |
| Eligibility | Existing minimum 30 validation positives; disclose coverage bias rather than changing it during M1 |
| Calibration | Sigmoid chronological holdout, fraction 0.20, boundary on complete filing years as in ProbabilityCalibrator; base refit on full outer training data is existing behavior. Report empty/single-class partitions and any uncalibrated fallback distinctly. No silent random-CV substitution |
| Features | 23 ordered configured LM/text-surface features; audit missing/nonfinite values, missing text and source matching. Existing deterministic zero fill must be disclosed, not learned globally; StandardScaler stays within each model-fit partition |
| Provenance | First LM row per CIK/source filing year joined to reporting_year is current behavior, not verified exact-filing linkage. Duplicate keys or later source dates require investigation before modeling |
| Baseline specification for later M2 | DummyClassifier(strategy='prior'); untuned LogisticRegression(C=1.0, solver='lbfgs', class_weight=None, max_iter=1000) behind StandardScaler. Proposed shared seed 52 for a new run, explicitly recorded rather than inherited from inconsistent defaults. No old best-parameter or Optuna database reuse |
| Review queue | Per-fold max(1, ceil(0.05*n)); stable descending score order. Later M2 must freeze input row order and persist ordered filing-ID hash. Tied dummy queue is order dependent; accompany it with analytic random-review expected recall q/n and expected precision P/n, not a claim of observed random performance |
| Metrics | Per-fold Recall@5%, Precision@5%, average precision (named PR-AUC), Brier skill, ECE with 10 equal-width bins, and fixed-0.50 classification metrics. Macro means primary; pooled counts and pooled score metrics separately labeled |
| Brier reference | Current gate uses validation-fold prevalence reference, an evaluation benchmark. Also report actual training-prior dummy performance later. Do not silently replace the existing gate or present the fold-rate reference as a fitted model |
| Uncertainty for later M2 | Report year-by-year metrics and positive counts. Use paired issuer-cluster resampling retaining each issuer's entire time history, within each fixed year, for exploratory metric differences; preserve the fold schedule and recompute the queue. State that these intervals condition on observed years and are not independent future-year confidence. Add leave-one-year-out sensitivity for calendar concentration; no iid filing bootstrap or significance claims from selected candidates |
| Selection | Positive mean Brier skill then Recall@5%, PR-AUC tie-breaker; keep PR-AUC search objective distinct and retain it for the first future bounded comparison. Changing this requires a new contract |
| Compute/stopping | M1: zero fitting, tuning or SHAP. M2/M3 budgets remain unapproved; exact trial/time/device limits must be written and approved before their execution. Stop on input drift, chronology failure, unresolved material provenance or exhausted approved budget |
| Claims | Development selection is not external validation; keep Trial 196 invalidation and permanent 2019-2022 closure visible. No company accusations or causal interpretation |


## Evidence and readiness

`python scripts/audit_development_protocol.py` reads only the canonical development parquet and public LM CSV, projects metadata and features without loading MD&A text, and binds results to protocol, code, configuration and dependency-file hashes. It never fits models or opens the historical evaluation dataset. Source snapshot hashes establish identity, not independently verified origin or exact filing identity.

Exit 0 means no automated blocker was found; exit 2 reports blocking findings. Neither authorizes modeling. Missingness, amendments, repeated issuers, calibration fallbacks and transformation provenance require documented human review. Audit results include all filing years and exclusion reasons. Their ordered filing-ID digest freezes tie-order evidence.

Modeling readiness requires resolving material source alignment/availability issues and passing reproducibility checks. A successful diagnostic implementation can leave M1 blocked. Rebuilds or source-join repairs require a separate scoped change. The historical 2019-2022 period is permanently closed.

## Calibration failure semantics

The current year-boundary splitter raises on an empty partition. If a nonempty fit/calibration partition is single-class, calibration falls back to an uncalibrated estimator trained on the outer training set. These outcomes must be explicit in subsequent M2 reporting; audit eligibility alone does not promise a trainable/calibratable fold.

## Future experiment budget

M1 budget: zero fitting, tuning, GPU and SHAP runs. M2/M3 remain unapproved. Before any such work, record model parameters, seeds, row order, folds, trial/time/device limits, compute estimate and stop rules in a separate approved execution scope.
