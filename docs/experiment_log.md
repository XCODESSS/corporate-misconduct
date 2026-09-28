# Experiment Log

## 2026-09-28 — Candidate promoted; M2 prepared for user execution

Promotion: `07e7be2`. M2 implementation: `ec69ee2`. [Run guide](m2_baselines.md); [preparation evidence](audits/2026-09-28-m2-preparation.md).

Registered the repaired candidate without replacing canonical reference data. No-fit preflight passed on 41,748 rows, 23 features, skeleton year 1998 and 21 eligible folds through 2018. Scope digest: `db28958f9b2feeac41029fc52456c23a5a13cd5037dd055b09f0b52add33a219`. All 126 tests pass; M2 tests substitute fixed scores/recording fakes and prohibit real fitting. Lint/format, dependency and whitespace checks pass.

No models were fitted. The user will execute skeleton/full with explicit time budgets; convergence, runtime and model metrics remain unmeasured. No M2 output directory or completion artifact was created on the real dataset. M3 and historical evaluation remain outside scope.

## 2026-09-28 — Exact LM development repair; no model run

Run: `27571c3763cfdf4f04466ab37a81aa19da9f7b14c358e8b6130100fc0943b79f`. Implementation: `793c3dc` with the three preceding parser/matcher/writer commits. [Full repair results](audits/2026-09-27-lm-filing-repair.md).

41,748/41,748 exact CIK/accession matches; zero date/form/CPR conflicts or unresolved targets. The separate candidate preserves all non-LM values and row order, removes 600 missing values per LM density, and passes the same 21 eligible chronological folds. Candidate SHA-256: `4ab8e12130e09dc8d0b6cb89c41e3ab62fd7879767caf63e55e9842f089b113d`. Original inputs, protocol and machine reports retain their hashes.

Disposition: source alignment repaired for retrospective use; candidate ready for explicit review/promotion. Daily filing-date consistency does not establish intraday public availability, historical dictionary/feature vintage or as-of label availability. Those limits remain unresolved. No promotion, training, tuning, SHAP, historical dataset read or model evaluation ran.

Validation: 103 tests, Ruff lint/format, pip check, saved demo evidence, reference/candidate integrity checks and Git whitespace checks passed. Completion manifest written last and verified. Next gate is candidate promotion and a separately approved M2 baseline run.



## 2026-09-27 — M1 audit only; no model run

Protocol: `development-protocol-v1`; SHA-256 `0d0d0267d5f68705b46c5a5e52054778c9ea21c74249593b544858ce5195d152`.

Audit report digest: `927ee9851b126463e79aee6a486ff6d5776a350f7b16891cd0358bbd3ce03e11`. Development SHA-256: `758fc97606c9e012a7c1d57dd88639afac5b153af0ad45b1145cbe5af44e4038`.

Disposition: M1 blocked on LM filing alignment and ambiguous source keys. Chronology passes on 41,748 rows and 21 folds; 39,248 matched source/target dates disagree. Label claims are retrospective only.

See [preflight evidence](audits/2026-09-27-development-preflight.md) for validation, source limitations and the next repair-planning action. No training, tuning, SHAP, feature rebuild, final-test read or model evaluation ran.
