# Corporate Misconduct Warning: forward roadmap

Updated: 2026-09-28. Start with [STATE.md](STATE.md); evidence is in [FINDINGS.md](FINDINGS.md), rationale in [DECISIONS.md](DECISIONS.md).

## Outcome and scope

Give a researcher or human analyst a reproducible answer to whether filing-language features improve a fixed 5% review queue for recorded misconduct cases. A successful research release may conclude that no model is eligible; it must distinguish evidence of ranking utility from calibrated probabilities and future predictive validity.

Core flow: development filings and documented labels -> availability-aware features -> chronological development evaluation and calibration -> reproducible ranked queue -> report of utility, uncertainty, and limitations.

Working assumption: the immediate goal is a credible research/portfolio release, consistent with the current README and model card. A production product would need separate scoping. No deadline, compute budget, or weekly capacity has been supplied.

In scope: evaluation integrity, label semantics, corrected baselines, bounded model comparison, incremental feature research, and clear reproducible reporting. Non-goals: production fraud scoring, enforcement/investment decisions, API/dashboard expansion, broad model sweeps, Beneish M-Score, and reopening the historical 2019-2022 final test.

## Current results

M1 exact-filing repair completed: 41,748/41,748 CIK/accession matches, unchanged protected columns and reference hashes, and 21 passing chronological folds. The candidate has been promoted through `configs/development_input.json` for the new M2 workflow. See [repair results](../audits/2026-09-27-lm-filing-repair.md).

M2 baseline implementation is prepared and all 126 tests pass. Real-data preflight passed without fitting. There are no M2 model results yet; the user will run the models. See [preparation evidence](../audits/2026-09-28-m2-preparation.md).

## COMPLETED — M1 exact filing repair

**Goal met:** identify the LM record for every development filing by CIK/accession and retain the original feature file and reports as a reference. The steps below record the completed repair sequence.

**Work in order:**

1. Confirm what LM `ACC_NUM`, `CIK`, `FILING_DATE`, `FORM_TYPE` and `CPR` mean, and whether the development SEC URL contains the filing accession. Record primary-source references and actual local formats before choosing the join.
2. Match by accession plus company identity, then validate filing date and form. Define separate handling for amendments, repeated identical source rows, conflicting source rows, missing matches and invalid identifiers. Never silently select the first source row or fall back to company/year.
3. Check source availability at the target filing date. Distinguish daily filing dates from exact acceptance timestamps and distinguish the public filing from the later LM summary/dictionary release. Do not claim intraday or historical-vintage availability without evidence.
4. Implement and test the matcher on synthetic fixtures, then run a development-only match report before rebuilding. Preserve every target row and report unresolved cases explicitly.
5. Build a separate versioned development feature candidate only after identifier and matching checks pass. Keep row order, labels, dates and existing text features unchanged. Do not overwrite the current feature file or historical reports.
6. Rerun chronology, source matching, feature quality, fingerprint and regression checks on the candidate; compare old and new coverage and feature values. Make promotion a separate explicit action after reviewing the comparison.

**Dependencies:** the current development features, LM CSV, frozen reference hashes, verified source definitions and a focused repair plan. No model run is required.

**Done when:** every attached LM record has an exact, checked filing identity; unresolved rows keep missing LM values and an explicit reason; conflicting identities are not accepted; availability checks pass at the documented time resolution; the candidate and comparison report reproduce; the original inputs and reports retain their hashes. M1 stays blocked if important source or availability questions remain unresolved.

**Identifier check completed:** all 41,748 targets have one LM match by CIK plus accession, with matching filing date, form and CPR. See the [repair specification](../lm_filing_match_spec.md) for source definitions and availability limits. The separate feature candidate was rebuilt and independently checked on 2026-09-28.

The [focused repair plan](../superpowers/plans/2026-09-27-exact-lm-filing-match-repair.md) is complete. Availability remains limited to recorded filing dates; no historical-vintage or intraday availability claim follows from promotion.

## NOW — M2 user-run reference baselines

The [M2 implementation plan](../superpowers/plans/2026-09-28-m2-baselines.md) is implemented and the [run guide](../m2_baselines.md) is ready. Promotion and preparation are complete; model execution belongs to the user.

1. Run no-fit preflight against the promoted candidate.
2. Run the fixed dummy/logistic skeleton on 1998 with an explicit time budget.
3. Review its predictions, queue metrics, calibration, uncertainty and completion manifest.
4. Run all 21 frozen folds with the compatible completed skeleton ID.

The code enforces input/code/environment fingerprints, completed-skeleton linkage, CPU/thread limits, exclusive output attempts and wall-clock termination. No training or predictive evaluation was executed during implementation. Later milestones remain contingent on the user's M2 results.

## NEXT — outcomes, not a speculative task backlog

| Milestone | Demonstrable result and exit gate | Depends on | Main uncertainty |
| --- | --- | --- | --- |
| M2: corrected reference baselines | Dummy and logistic regression run on the same frozen folds and features. Save per-fold metrics and out-of-fold predictions linked to filing IDs and hashes, plus queue size, prevalence, tie behavior, calibration, and uncertainty. Baselines reproduce without historical-test access. | M1 and explicit run approval | Whether any language signal beats a meaningful review baseline; old logistic tuning artifacts are not automatically reusable. |
| M3: bounded candidate selection | One preregistered, budget-limited strict-time XGBoost comparison against M2; versioned outputs and selection manifest show either `selected` or `no_eligible_candidate`. Preserve positive mean Brier skill, Recall@5% priority, PR-AUC tie-breaker, and fixed threshold. No model/SHAP artifact if no candidate qualifies. | M2 and separate Optuna/candidate/GPU approval | Calibration failure, tuning optimism, compute cost; development selection is not independent confirmation. |
| M4: targeted feature evidence | Test one hypothesis at a time on the same protocol, starting with issuer-history language changes or normalized language measures. Report ablations, fold consistency, missingness and availability, including negative results. Retain complexity only with predeclared, credible incremental evidence. | M2; M3 supplies a reference if eligible | Issuer history may be sparse; peer baselines and financial features require true point-in-time availability. |
| M5: reproducible research release | A documented command produces development results and a review-queue export with stable IDs. Update the model card, experiment log, README and portable demo; visually separate historical invalidated results from new development evidence. Demonstrate the flow in a clean environment. | M2 and M3 disposition; M4 optional | Claims drifting beyond evidence; portability of local inputs. A negative-result release is acceptable. |

Walking skeleton: use one eligible development fold with dummy and logistic baselines to prove feature loading -> chronological fit/calibration -> out-of-fold scores -> fixed 5% queue -> saved metrics and manifest. Then expand to the full frozen fold set. This workflow is implemented; its model runs have not been executed.

Do not run a default 200-trial search just because the current class supplies that default. Obtain a budget and prove the skeleton first. If M3 returns no eligible candidate, publish that finding, investigate calibration/data limitations within development scope, and allow at most a newly justified, separately scoped research cycle rather than unbounded retuning.

SHAP is optional, after a candidate is selected and separately approved. Interpretations describe model associations, not causes or accusations.

## LATER — M6: genuinely new external confirmation

Preregister a previously unexamined future cohort, frozen model/selection policy, label-source snapshot, maturity rule, and evaluation procedure before accessing its outcomes. Establish that the cohort is genuinely untouched and labels are sufficiently mature; a later calendar year alone is insufficient. If this cannot be established, continue development-only reporting and prospective shadow collection without confirmation claims.

Only after independent evidence and a separately agreed product scope consider an analyst workflow, operational monitoring, deployment, or richer embeddings/financial features. These are conditional bets, not prerequisites for a useful research release.

## Sequence, capacity, and stop conditions

Critical path: M1 source-matching repair and recheck -> M2 -> M3 result -> M5. M4 is optional and follows M2; M6 depends on untouched mature data, not simply engineering completion. One contributor cannot realize parallel calendar savings from parallel-looking work.

M1 and M2 implementation checks have passed. Execute M2 as the user-controlled next step; keep M3-M6 contingent on its results. No completion date is set; later training estimates depend on the approved experiment and measured runtime.

Stop modeling on temporal or fingerprint failure; stop prospective claims on unresolved label availability; stop candidate escalation on exhausted budget or no eligible candidate. The historical 2019-2022 period stays permanently closed in every branch.
