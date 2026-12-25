# Corporate Misconduct Warning: forward roadmap

Updated: 2026-09-30. Start with [STATE.md](STATE.md); evidence is in [FINDINGS.md](FINDINGS.md), rationale in [DECISIONS.md](DECISIONS.md).

## Outcome and scope

Develop the strongest defensible early-warning model for accounting and financial-reporting misconduct, combining filing text with point-in-time public data. The agreed operational design is company-level scores updated after annual/quarterly filings, a 12-month forecast horizon, at least 30 days of timely-warning lead, and monthly review of the highest-risk 5% of eligible companies. Existing retrospective results remain an intermediate benchmark; no performance level is promised.

Intended flow: verified public-event chronology and historical label availability -> point-in-time features -> chronological model selection and evaluation -> company review queue -> event-level warning, workload and uncertainty reporting. Source feasibility and independent confirmation must be established before claiming prospective validity.

The user has superseded the portfolio-release destination with the strongest defensible prospective early-warning model, investigating both model families and features from filing text and additional point-in-time public data. There is no invented numerical performance target. Existing results remain retrospective benchmarks until reliable public-disclosure dates and a prospective protocol exist. This is research planning, not production deployment or authorization to rebuild data or fit models. No deadline, compute budget, or weekly capacity has been supplied.

In scope: prospective label semantics, public-disclosure timing, point-in-time financial and filing features, evaluation integrity, controlled model comparison, and reproducible evidence. Existing milestone contracts below remain frozen historical/retrospective references; the Wayfinder decisions must define a separate prospective contract before implementation. Non-goals: enforcement/investment decisions, API/dashboard expansion, uncontrolled model sweeps, and reopening the historical 2019-2022 final test. No particular model family or feature formula is selected by broadening the research scope.

## Wayfinder map: strongest defensible prospective early-warning model

Tracker identity: WF-MAP-001. Label: `wayfinder:map`. Status: open.

### Destination

An implementation-ready research design for the strongest defensible model that flags accounting and financial-reporting misconduct before it becomes publicly knowable, using filing text and point-in-time public data. Settle the label, prediction-time, horizon, evaluation, feature and model-search decisions without promising a score; building and running the design is a subsequent authorized phase.

### Notes

- User confirmed this destination on 2026-09-29. Retrospective recorded-case ranking remains the intermediate benchmark when public-disclosure dates cannot be established; it is not true early warning.
- The warning definition is settled in the linked decision below: company-level scores after annual/quarterly filings, a 12-month horizon and 30-day timely-warning requirement for accounting/reporting misconduct. Other corporate-misconduct categories are outside this map. Detailed label adjudication and evaluation policy remain open.
- Use Matt Pocock's Wayfinder, grilling, domain-modeling and research instructions. Source: https://github.com/mattpocock/skills/blob/main/skills/engineering/wayfinder/SKILL.md .
- Local Markdown tracker: this section is the map; `WF-*` sections in DECISIONS.md are its children. Each child has status, label, parent, assignee and blocked-by metadata. A closed blocker releases its dependent; the frontier is open, unassigned children whose blockers are all closed. Display linked titles to the user, not bare IDs. Resolution comments are separate from question bodies. Claim a child before working it. Query metadata in DECISIONS.md rather than copying open tickets here.
- No tracker configuration was found. Wayfinder's local fallback is used; `/setup-matt-pocock-skills` can configure a different tracker later. Existing roadmap/decision files are reused to preserve the consolidation convention.
- Research agents collect primary-source documentation, not company-level outcomes, datasets or model results. Findings are saved as source notes under docs/audits and linked from resolution comments. No branch switches in the existing dirty checkout; research notes are captured locally rather than on throwaway branches.
- Do not open the historical 2019-2022 evaluation, retrain, tune, run SHAP, acquire bulk data or rewrite frozen contracts. Models remain user-executed pending separate scope/budget approval. No requirement of perfect prediction and no fabricated performance threshold.

### Decisions so far

- [Establish public-disclosure timestamp sources](DECISIONS.md#wf-001--establish-public-disclosure-timestamp-sources): documented sources support a chronology in principle; reliable first-disclosure coverage requires empirical verification.
- [Establish point-in-time financial-data feasibility](DECISIONS.md#wf-002--establish-point-in-time-financial-data-feasibility): accession-linked financial facts are plausible inputs, subject to availability, version and coverage checks.
- [Define the warning event, prediction time and horizon](DECISIONS.md#wf-003--define-the-warning-event-prediction-time-and-horizon): user settled the warning objective, earliest verifiable public signal and company/event counting rules; prospective label/evaluation design is next.

### Not yet specified

Feature and architecture details depend on source feasibility and usable historical coverage. The frozen annual-report pilot's Phase B collection closed incomplete after interruption and deadline expiry: 9/30 filing indexes and 10/20 candidate event-source leads, with zero fully adjudicated events, first-public-signal dates or complete financial fact sets. [Evidence and acquisition limits](../../reports/prospective_feasibility/collection-20260930T092438Z/FEASIBILITY.md). A separately bounded source-recovery pass must resolve document access, original event lineage, chronology, fact extraction and independent review. The quarterly-source acquisition route and eligible prospective cohort still need specification. Restricting the cohort or narrowing the claim requires those evidence and label/evaluation decisions first.

### Out of scope

Model execution and production deployment; reopening the historical evaluation; guaranteed or perfect performance claims; treating enforcement announcement dates as automatically the first public disclosure; presenting unrecorded cases as confirmed clean negatives.

## COMPLETED — M1 exact filing repair

All 41,748 development filings match exactly by target CIK and accession. Date/form/reporting-period checks pass; 35 non-LM columns, row order and original source hashes remain unchanged. The checked candidate is promoted through `configs/development_input.json`. Daily filing-date consistency is established; historical feature vintage, intraday availability and as-of labels remain unverified. [Full repair evidence](FINDINGS.md#2026-09-28--completed-exact-lm-repair-evidence); [frozen source specification](../lm_filing_match_spec.md).

## COMPLETED — M2 corrected reference baselines

The user completed the 1998 skeleton and all 21 frozen folds through 2018. Completion hashes, candidate linkage, out-of-fold filing identities, labels, queues, metrics and macro aggregates passed review without refitting. Full run: `13514a6cd4362256317b9e4d86185e6433490ce8cb2ec8080491d785bb0234ed`.

Logistic macro Recall@5% is 9.71% versus analytic random expectation 5.03%; AP 0.05370 and ROC-AUC 0.57361. Macro Brier skill is -0.01369, and 2015/2016 review queues recover zero positives. These are completed baseline findings, not an eligible selected model or independent future confirmation. No additional M2 run is needed. [Results and uncertainty](../experiment_log.md#2026-09-28--corrected-baselines-completed-and-reviewed); [workflow](../methodology.md#corrected-reference-baseline-workflow).

## RETROSPECTIVE OPTION — M3 bounded candidate comparison proposal

The prospective destination above supersedes this proposal as the immediate critical path. Retain M3 as a possible intermediate benchmark; do not silently apply its existing labels, 23-feature restriction or budget to the new prospective experiment.

**Status:** planning only. The completed M2 evidence supports defining this comparison; it does not authorize implementation, Optuna, fitting, GPU use, candidate selection execution or SHAP. Keep the plan here and edit existing project files; do not create another milestone document.

**Question:** can one bounded XGBoost search improve the fixed review queue while meeting positive mean Brier skill, without changing the repaired input, years, labels or operating point to favor the result?

**Fixed comparison contract:**

- Pin the completed M2 full and skeleton manifests and their hashes. Verify their internal artifact integrity and baseline policy explicitly. The consolidated documentation creates a new current scope; do not require equality to the old whole-code/documentation fingerprint, and do not bypass checks on input hash, ordered features, row IDs, folds, labels, calibration rules, queues or metrics. A mismatch in these comparison fields blocks M3.
- Load only the promoted candidate and the same 23 ordered features. Use the same 21 filing-date folds, per-fold IDs, excluded-year reasons, minimum 30 validation positives and stable original input order. Both baseline and candidate scores must align by filing ID.
- Preserve chronological sigmoid calibration with a 20% complete-year holdout and full outer-training refit, reporting all fallbacks. Fit only within the relevant training partition. Keep the threshold at 0.50 and the per-year queue at ceil(5% of filings).
- Keep mean average precision (reported as PR-AUC) as the search objective, distinct from eligibility/selection. A candidate must have finite complete metrics on the frozen schedule and positive macro Brier skill. Rank eligible candidates by macro Recall@5%, with macro AP as tie-breaker. Report improvement or deterioration against both M2 logistic and dummy; eligibility alone does not mean the candidate beats logistic. Do not silently add or relax a gate after seeing results.
- Report all years, especially the already observed 2014–2016 weakness; do not drop or tune separately to those years. Include absolute Brier scores, Brier skill, ECE/MCE and queue ties. Retain macro metrics as primary, separately report pooled totals, and repeat the same 200 paired issuer-cluster draws and leave-one-year-out sensitivity for the final comparison. Intervals omit training/search instability and are exploratory.

**Proposed compute scope, not approved and not a runtime estimate:** one CPU process/thread, seed 52, no GPU, no old optimizer database. First prove a 1998 one-fold plumbing run with a 15-minute wall-clock ceiling and one frozen parameter set; do not select parameters using its score. Then allow at most 20 sequential Optuna trials or 120 minutes, whichever ends first, followed by a separately recorded 30-minute ceiling for evaluating/reporting the chosen completed trial. No automatic retry, budget extension, resumed historical study or default 200-trial search. The finalization ceiling is additional to the search ceiling and requires the same explicit budget approval. If the skeleton demonstrates that this budget is inadequate, revise this proposal before further execution.

**Proposed initial parameter contract:** reuse the existing `_sample_parameters` ranges in `src/models/xgboost_model.py`: n_estimators 200–1200 step 50; learning_rate 0.005–0.20 log; max_depth 3–8; min_child_weight 1–20; subsample/colsample_bytree 0.60–1.00; gamma 0–10; reg_alpha 1e-8–5 log; reg_lambda 1e-8–20 log. The plumbing-only fixed set is n_estimators=200, learning_rate=0.05, max_depth=3, min_child_weight=1, subsample=1, colsample_bytree=1, gamma=0, reg_alpha=1e-8, reg_lambda=1. Use binary logistic objective, histogram tree method and explicitly pinned CPU settings. No outer-validation early stopping, threshold search or parameter changes based on M2 weak years. Freeze sampler/pruner configuration before implementation; proposed sampler is seeded TPE with no pruning so every completed trial covers the same folds.

**Implementation sequence after separate authorization:**

1. Inspect the legacy XGBoost input loader and persistence paths; adapt the comparison to the promoted input and fresh immutable output namespace. Do not run the legacy default entry point, which uses original data and historical optimizer conventions.
2. Add no-fit input/policy/baseline compatibility checks and a user-owned execution boundary with explicit trial/time/device limits. Keep old run files immutable and distinguish completed, failed, timed-out and ineligible trials.
3. Validate chronology, paired row alignment, calibration partitions, selection arithmetic, timeout termination and no-overwrite behavior with synthetic predictions and recording fakes. No estimator fits during implementation tests.
4. Hand the user the explicit skeleton/search commands only after no-fit checks pass and the budget is approved. A timed-out or failed run is incomplete, not an eligible result. Consider only fully completed comparable trials under the frozen selection rule.
5. Review outputs without refitting; record either `selected` or `no_eligible_candidate` with reasons in the existing experiment log, model card and state. No fitted-model or SHAP artifact if none qualifies; SHAP remains separately authorized even after selection.

**Exit:** complete immutable comparison evidence and selection disposition, with input/policy hashes, per-fold predictions, calibrated/fallback states, metrics, excluded years, completed/failed trial counts and budget usage. All comparison checks must pass. No positive Brier candidate means an honest negative result; it is not permission to expand the search.

**Immediate next action:** finalize the proposed budget and contract before implementation/execution. All model execution remains with the user. No M3 code or training has been started.

## RETAINED RETROSPECTIVE ROADMAP — outcomes and possible reuse

The following milestone sequence predates the 2026-09-29 destination change. It remains useful for the intermediate benchmark; prospective feature/model work must follow the new map's source and evaluation decisions. The old placement of financial/semantic features after release does not restrict the newly authorized research scope.

| Milestone | Demonstrable result and exit gate | Depends on | Main uncertainty |
| --- | --- | --- | --- |
| M4: targeted feature evidence | Test one hypothesis at a time on the same protocol, starting with issuer-history language changes or normalized language measures. Report ablations, fold consistency, missingness and availability, including negative results. Retain complexity only with predeclared, credible incremental evidence. | M2; M3 supplies a reference if eligible | Issuer history may be sparse; peer baselines and financial features require true point-in-time availability. |
| M5: reproducible research release | A documented command produces development results and a review-queue export with stable IDs. Update the model card, experiment log, README and portable demo; visually separate historical invalidated results from new development evidence. Demonstrate the flow in a clean environment. | M2 and M3 disposition; M4 optional | Claims drifting beyond evidence; portability of local inputs. A negative-result release is acceptable. |

SHAP is optional, after a candidate is selected and separately approved. Interpretations describe model associations, not causes or accusations.

## CONFIRMATION REQUIREMENT — M6: genuinely new external confirmation

Preregister a previously unexamined future cohort, frozen model/selection policy, label-source snapshot, maturity rule, and evaluation procedure before accessing its outcomes. Establish that the cohort is genuinely untouched and labels are sufficiently mature; a later calendar year alone is insufficient. If this cannot be established, continue development-only reporting and prospective shadow collection without confirmation claims.

Only after independent evidence and a separately agreed product scope consider an operational analyst workflow, monitoring or deployment. Richer text representations and financial features are now in scope for research under the Wayfinder map; their selection and implementation depend on source and evaluation feasibility.

## Sequence, capacity, and stop conditions

Current planning path: source feasibility -> warning-event/time/horizon decision -> as-of labels and independent evaluation -> feature/model comparison design -> resource/stopping agreement. Historical benchmark path: completed M1 -> completed M2 -> optional approved M3 -> M5. M6 depends on untouched mature data, not simply engineering completion. One contributor cannot realize parallel calendar savings from parallel-looking work.

M1 and M2 are complete. M3 is a retrospective planning proposal; its budget, implementation and execution remain separately gated. The prospective effort has no approved experiment budget or completion date. Training estimates require an agreed experiment and measured runtime. Strong-model ambition does not imply unlimited compute, guaranteed accuracy or permission to keep changing the evaluation after observing results.

Stop modeling on temporal or fingerprint failure; stop prospective claims on unresolved label availability; stop candidate escalation on exhausted budget or no eligible candidate. The historical 2019-2022 period stays permanently closed in every branch.
