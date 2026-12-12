# Experiment Log

## 2026-12-12 — v2 baselines A, A_serial and B completed

Protocol `v2-baselines-v1`, pre-registered in [D-013](roadmap/DECISIONS.md#d-013--pre-registered-v2-baseline-protocol); code `a9af935` on branch `v2-baselines`. Input: development dataset v2 (41,739 filings, 999 positives, features SHA-256 `1e5141d5ea4bc19a567ece45a5618a25c31bf510b477667bfd1a5a2d22be88b7`). 18 single-year folds (1998–2006, 2010–2018; 1994–1997 and 2007–2009 have fewer than 30 test positives). Paired issuer-cluster bootstrap, 200 replicates, all valid. Execution: the agent started each run in a visible terminal at the user's explicit request on 2026-12-12; each run took about 25 seconds. Outputs: `reports/v2_baselines/A-2e2fe2be488d`, `A_serial-15b7ecbcb07e`, `B-1fa195fd2e05`, and the two `compare-*.json` files beside them.

| Logistic, macro over 18 folds | A (M2's 23 features) | A_serial (no serial exclusion) | B (all 38 v2 features) |
| --- | --- | --- | --- |
| Recall in top 5% | 7.0% | 6.9% | 18.5% |
| Lift over random review | +1.9 pts | +1.9 pts | +13.5 pts |
| New-company recall | 6.9% | 7.1% | 14.0% |
| PR-AUC ÷ prevalence | 1.27 | 1.28 | 3.53 |
| ROC-AUC 1998–2006 / 2010–2018 | 0.59 / 0.41 | 0.61 / 0.41 | 0.58 / 0.62 |
| 2010–2018 folds with ROC-AUC below 0.5 | 9 of 9 | 9 of 9 | 0 of 9 |

The dummy (training prevalence, seeded tie-break) reached 4.0% recall, close to the 5% random expectation; M2's row-order dummy reached 2.9%.

Paired comparisons (right minus left, 95% interval):

- A_serial − A: recall −0.1 pts (−1.0 to +1.2); new-company recall +0.2 pts (−1.8 to +2.4); PR-AUC +0.001 (−0.004 to +0.006).
- B − A: recall +11.5 pts (+8.2 to +15.2); new-company recall +7.1 pts (+3.5 to +11.8); PR-AUC +0.043 (+0.034 to +0.068).
- Logistic − dummy within A: recall +3.0 pts (−0.7 to +4.7); PR-AUC +0.016 (+0.013 to +0.028).

Disposition: retrospective development evidence only. The v2 features clearly improve ranking over M2's features, including on companies with no prior positive in training. Serial-fraud exclusion did not change results. A follow-up is pre-registered in [D-014](roadmap/DECISIONS.md#d-014--pre-registered-filing-delay-follow-up-runs) because filing delay, the strongest new feature on its own, may partly reflect filings made after misconduct surfaced. No tuning, other model families, SHAP or 2019–2022 access ran.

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
