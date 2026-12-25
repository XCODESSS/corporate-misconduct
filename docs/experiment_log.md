# Experiment Log

## 2026-12-25 — Six v2 runs repeated with the ranking fixed (D-016)

Contract `v2-baselines-v2`: companies are ranked by the model's own probability; calibrated probabilities are used only for Brier score and ECE. Rules fixed beforehand in [D-016](roadmap/DECISIONS.md#d-016--rank-by-the-uncalibrated-score-and-repeat-the-v2-runs). Run by the agent at the user's request. Mean Brier scores match the v1 runs to five decimals, as expected, since only the ranking changed.

| Run | Directory | Top-5% recall, v1 → v2 | 1998–2006 | 2010–2018 | ROC-AUC, v1 → v2 |
| --- | --- | ---: | ---: | ---: | ---: |
| A | `A-7c88c32e678f` | 7.0% → 10.5% | 11.9% | 9.2% | 0.503 → 0.590 |
| A_serial | `A_serial-4bb769c2d219` | 6.9% → 10.3% | 11.5% | 9.2% | 0.510 → 0.598 |
| B | `B-4e466cb25b28` | 18.5% → 18.9% | 17.8% | 19.9% | 0.599 → 0.607 |
| B_no_delay | `B_no_delay-d868b842d78f` | 6.5% → 9.1% | 9.3% | 8.9% | 0.481 → 0.586 |
| B_no_late | `B_no_late-07eb21a222c5` | 16.7% → 17.1% | 14.8% | 19.3% | 0.587 → 0.594 |
| B_delay_only | `B_delay_only-1ba4cd5da534` | 14.4% → 16.1% | 18.8% | 13.5% | 0.566 → 0.591 |

Random review finds 5.0%. The other tables show v2 values only.

| Comparison | Top-5% recall difference | 95% interval | Conclusion under the fixed rules |
| --- | ---: | ---: | --- |
| `A_serial − A` | −0.2 pts | −1.5 to +1.5 | No demonstrated effect. |
| `B − A` | +8.4 pts | +4.1 to +12.7 | **B improves on A.** The v1 gain of 11.5 pts was overstated. |
| `B_no_delay − B` | −9.8 pts | −12.5 to −6.6 | **Filing delay carries most of the gain** (threshold −4.2 pts, half of 8.4). |
| `B_no_late − B`, shared rows | +0.1 pts | −0.8 to +1.0 | The gain does not depend on filings more than 365 days late. |
| `B − B_delay_only` | +2.7 pts | −0.2 to +4.0 | **Inconclusive.** Replaces the v1 verdict "other features add value". |

`B − B_delay_only` by era: −1.0 pts (−5.1 to +1.7) in 1998–2006 and +6.4 pts (+2.2 to +9.1) in 2010–2018. The era split does not change the verdict, and the later-era result is only a lead.

**The post-2007 reversal was a calibration artifact.** A and B_no_delay now have ROC-AUC above 0.5 in all nine 2010–2018 folds. The old features rank weakly in both eras; they do not reverse.

Every fold of B_delay_only ranks later filings as riskier. Delay is in whole days, so 45–88 filings tie at the review cutoff in each 2010–2018 fold and a seeded draw decides which are reviewed. These are retrospective results on data already examined, not evidence of early warning.

**M2 had the same defect in 4 of its 21 folds: 1999, 2014, 2015 and 2016.** All 21 folds were refitted in memory and matched the saved scores. Ranking by the uncalibrated score would give macro top-5% recall of 11.9% instead of the recorded 9.7%, and ROC-AUC of 0.625 instead of 0.574. The zero-recall years 2015 and 2016 become 12.5% and 17.5%. This is a diagnostic: the frozen M2 results stay as recorded, and M2 still fails its Brier gate, which does not depend on ranking.

## 2026-12-25 — B_delay_only completed; calibration found to reverse rankings

Run `B_delay_only-937e4d8be43a`, executed by the agent after the user delegated decisions. Top-5% recall 14.4%, against 18.5% for B. `B − B_delay_only`: +4.1 pts (+1.1 to +5.2). D-015 check 1 verdict as pre-registered: **other features add value**. By era: +0.1 pts (−3.5 to +2.5) in 1998–2006 and +8.1 pts (+3.1 to +11.6) in 2010–2018.

**Defect.** The queue ranks calibrated scores, and the calibration map can have a negative slope, which reverses the model's ranking. A scratch reproduction matched all six runs' saved scores and found negative slopes in these folds:

| Run | Reversed folds |
| --- | --- |
| A, A_serial, B_no_delay | 1998 and all nine of 2010–2018 |
| B, B_no_late | 1998 |
| B_delay_only | 1998 and 2017 |

So the 2010–2018 ROC-AUC values below 0.5 for A and B_no_delay come from this reversal; before calibration they would be above 0.5. The B − A gain, the D-014 attribution to delay and the check 1 verdict all compare runs with different numbers of reversed folds. **Treat all three as unreliable until the runs are repeated with ranking that calibration cannot reverse.** Recorded results are unchanged. Exploratory: sorting directly by delay gives 16.1% recall, 2.3 pts below B; no interval was computed.

## 2026-12-25 — Filing-delay follow-ups B_no_delay and B_no_late completed

Pre-registered in [D-014](roadmap/DECISIONS.md#d-014--pre-registered-filing-delay-follow-up-runs); protocol `v2-baselines-v1`, same input and 18 folds as the entry below. The user ran both fits; the agent ran the comparisons. Completion hashes verify for all five v2 runs. Outputs: `reports/v2_baselines/B_no_delay-de365f8a52cc`, `B_no_late-85d51d9c73dd` and the two `compare-B-*.json` files.

| Logistic, macro over 18 folds | A | B | B_no_delay (37 features) | B_no_late (filings ≤ 365 days late) |
| --- | --- | --- | --- | --- |
| Recall in top 5% | 7.0% | 18.5% | 6.5% | 16.7% |
| Lift over random review | +1.9 pts | +13.5 pts | +1.4 pts | +11.6 pts |
| New-company recall | 6.9% | 14.0% | 5.7% | 10.6% |
| PR-AUC ÷ prevalence | 1.27 | 3.53 | 1.24 | 3.25 |
| ROC-AUC 1998–2006 / 2010–2018 | 0.59 / 0.41 | 0.58 / 0.62 | 0.56 / 0.40 | 0.56 / 0.61 |

The B_no_late column uses its own, smaller test set; use the shared-row differences below to compare it with B.

Paired differences from B (95% interval, 200 valid replicates):

| Metric | B_no_delay − B (34,539 rows) | B_no_late − B (34,380 shared rows; 159 only in B) |
| --- | --- | --- |
| Recall, all folds (lift difference is identical) | −12.0 pts (−15.1 to −8.5) | +0.1 pts (−0.8 to +1.0) |
| Recall, 1998–2006 | −8.5 pts (−11.5 to −5.4) | −0.5 pts (−1.6 to +0.7) |
| Recall, 2010–2018 | −15.5 pts (−21.2 to −8.9) | +0.7 pts (−0.3 to +1.9) |
| New-company recall | −8.2 pts (−13.8 to −3.8) | +0.3 pts (−0.9 to +1.1) |
| PR-AUC | −0.047 (−0.071 to −0.039) | −0.002 (−0.007 to +0.004) |

Disposition under the rules fixed in D-014: **filing delay carries most of B's gain** (interval below zero, point estimate below −5.8 pts). **The gain does not depend on filings more than 365 days late** (interval includes zero). Without delay, the logistic is not distinguishable from the dummy on recall (+2.5 pts, −1.2 to +3.9), and all 9 folds in 2010–2018 have ROC-AUC below 0.5 again.

Exploratory, not pre-registered, no fitting: filings 121–365 days after period end are 13.6% positive (75 of 551), against 2.3% (785 of 33,829) for those within 120 days. Filings more than 120 days after period end are 2.1% of test filings but about 30% of B's queue and about half of the frauds it catches (77 of 154, pooled). The 365-day cutoff therefore left most moderately late filings in place, and B_no_late does not rule out filings made after misconduct surfaced. Whether any of these delays followed public disclosure remains untested.

No tuning, other model families, SHAP or 2019–2022 access ran.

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

## 2026-10-01 — Phase B collection closed with incomplete evidence

Run: `collection-20260930T092438Z`; frozen sample digest: `a29f46a97f6852fb84c8a8e5259e835d0729acdc914c4f962d1060eb03a30ebd`. [Feasibility report](../reports/prospective_feasibility/collection-20260930T092438Z/FEASIBILITY.md). The authorized collection began September 30, was interrupted, and its original two-hour deadline expired. October 1 continuation finalized saved evidence without further retrievals.

76 attempts after recovering four saved predecessor searches omitted from the counter; 9/30 selected filing indexes verified, eight XBRL instance listings, 10/20 candidate event-source leads, two quarantined cross-period groups and eight other unresolved groups. Zero fully adjudicated events, verified first-public-signal dates or complete financial fact sets. The independent five-event review remains incomplete. Caller-visible attempt accounting does not expose browser-provider internal requests or enforceable source-download bounds; original document bytes were not archived. The report retains these limits and all failed/unresolved slots. No model results were produced, labels changed or historical evaluation accessed.

## 2026-09-28 — Corrected baselines completed and reviewed

Execution owner: user. Full run: `13514a6cd4362256317b9e4d86185e6433490ce8cb2ec8080491d785bb0234ed`. Skeleton: `19d13843864c13ac716bfe1371211244a0847c68ce0ab08c94037554b51e3a8d`. Outputs: `reports/m2_baselines/<run_id>/`. Recorded scope digest: `db28958f9b2feeac41029fc52456c23a5a13cd5037dd055b09f0b52add33a219`; candidate SHA-256: `4ab8e12130e09dc8d0b6cb89c41e3ab62fd7879767caf63e55e9842f089b113d`.

The user completed both supervised runs. Review verified completion hashes, full-to-skeleton linkage, then-current scope compatibility, the 21 frozen years (1998–2018), all filing IDs/labels against the promoted input, finite probability scores, stable per-year queues, recomputed per-fold metrics and macro means. Output order is year then original input order within year. There are 40,097 unique out-of-fold filings and 1,064 positive filings; the other 1,651 development rows precede the evaluated years. Every evaluated prediction reports chronological sigmoid calibration. No review-time fits or historical evaluation access occurred.

| Macro metric (21 equal-weight years) | Dummy | Logistic |
| --- | ---: | ---: |
| Recall@5% | 0.02924938 | 0.09710895 |
| Precision@5% | 0.01558764 | 0.06482766 |
| Average precision (reported as PR-AUC) | 0.03252058 | 0.05369531 |
| ROC-AUC | 0.50000000 | 0.57360615 |
| Brier score | 0.03143990 | 0.03179576 |
| Brier skill, validation-prevalence reference | -0.01524631 | -0.01369496 |
| ECE | 0.01807348 | 0.01022257 |

Analytic random-review macro recall is 0.05032638 and precision is 0.03252058. Logistic recall is approximately 1.93 times the random expectation. The observed tied dummy queue is row-order-dependent, not a random-review realization. Across yearly queues, logistic finds 107 positives among 2,015 reviewed filings (10.056% pooled recall, 5.310% precision), versus 30 for dummy. Do not substitute these pooled figures for macro averages.

All 200 paired issuer-cluster bootstrap draws were valid. The exploratory 95% percentile interval for the macro logistic-minus-dummy recall difference is +0.03595 to +0.09642; average-precision difference +0.01664 to +0.03667; Brier-skill difference -0.00817 to +0.01210. Recall and AP advantages stay positive in each leave-one-year-out comparison. These intervals condition on observed years and fixed predictions; they do not establish future performance or include training instability.

Ranking varies substantially: ROC-AUC is below 0.5 in 1999 and 2014–2016; the 2015 and 2016 queues capture zero positives. Logistic has positive Brier skill in 12/21 years but negative macro Brier skill, so it does not satisfy the positive-mean-Brier eligibility gate. Smaller ECE does not override this failure. Absolute macro Brier score is worse than dummy even though macro Brier skill is slightly better: each year's skill uses a different prevalence denominator. Mostly zero F1 reflects the fixed 0.50 threshold, separate from the top-5% queue.

Disposition: M2 complete as a baseline evidence milestone; no final model selected and no M3 `no_eligible_candidate` manifest implied. Prepare the bounded M3 comparison in the existing roadmap. No further M2 fitting is needed. The 2019–2022 evaluation remains permanently closed; label timing, public dissemination time and historical feature vintage remain unverified.

Preparation evidence retained from the removed standalone report: 126 no-fit tests passed in 39.38 seconds, one expected invalid-date warning; Python 3.12.6 and dependency check passed; scoped Ruff lint/format passed (78 files); output create/read/delete check passed. A fresh Windows temporary fixture directory resolved the initial pytest permission failure. Unrelated interview-preparation scripts had 314 lint errors and four formatting failures and were not changed. Actual run completion subsequently established that fitting succeeded; this review did not measure training runtime.


## 2026-09-28 — Candidate promoted; M2 prepared for user execution

Promotion: `07e7be2`. M2 implementation: `ec69ee2`. [Workflow](methodology.md#corrected-reference-baseline-workflow). This preparation-stage entry predates the completed run recorded above.

Registered the repaired candidate without replacing canonical reference data. No-fit preflight passed on 41,748 rows, 23 features, skeleton year 1998 and 21 eligible folds through 2018. Scope digest: `db28958f9b2feeac41029fc52456c23a5a13cd5037dd055b09f0b52add33a219`. All 126 tests pass; M2 tests substitute fixed scores/recording fakes and prohibit real fitting. Lint/format, dependency and whitespace checks pass.

No models were fitted. The user will execute skeleton/full with explicit time budgets; convergence, runtime and model metrics remain unmeasured. No M2 output directory or completion artifact was created on the real dataset. M3 and historical evaluation remain outside scope.

## 2026-09-28 — Exact LM development repair; no model run

Run: `27571c3763cfdf4f04466ab37a81aa19da9f7b14c358e8b6130100fc0943b79f`. Implementation: `793c3dc` with the three preceding parser/matcher/writer commits. [Full repair evidence](roadmap/FINDINGS.md#2026-09-28--completed-exact-lm-repair-evidence).

41,748/41,748 exact CIK/accession matches; zero date/form/CPR conflicts or unresolved targets. The separate candidate preserves all non-LM values and row order, removes 600 missing values per LM density, and passes the same 21 eligible chronological folds. Candidate SHA-256: `4ab8e12130e09dc8d0b6cb89c41e3ab62fd7879767caf63e55e9842f089b113d`. Original inputs, protocol and machine reports retain their hashes.

Disposition: source alignment repaired for retrospective use; candidate ready for explicit review/promotion. Daily filing-date consistency does not establish intraday public availability, historical dictionary/feature vintage or as-of label availability. Those limits remain unresolved. No promotion, training, tuning, SHAP, historical dataset read or model evaluation ran.

Validation: 103 tests, Ruff lint/format, pip check, saved demo evidence, reference/candidate integrity checks and Git whitespace checks passed. Completion manifest written last and verified. Next gate is candidate promotion and a separately approved M2 baseline run.



## 2026-09-27 — M1 audit only; no model run

Protocol: `development-protocol-v1`; SHA-256 `0d0d0267d5f68705b46c5a5e52054778c9ea21c74249593b544858ce5195d152`.

Audit report digest: `927ee9851b126463e79aee6a486ff6d5776a350f7b16891cd0358bbd3ce03e11`. Development SHA-256: `758fc97606c9e012a7c1d57dd88639afac5b153af0ad45b1145cbe5af44e4038`.

Disposition: M1 blocked on LM filing alignment and ambiguous source keys. Chronology passes on 41,748 rows and 21 folds; 39,248 matched source/target dates disagree. Label claims are retrospective only.

See [preflight evidence](audits/2026-09-27-development-preflight.md) for validation, source limitations and the next repair-planning action. No training, tuning, SHAP, feature rebuild, final-test read or model evaluation ran.
