# Planning decisions

## D-001 — Preserve research scope and historical-test closure

Date: 2026-09-27. Status: accepted existing constraint, reaffirmed from current README, methodology, model card and future-work backlog.

Decision: prioritize defensible development research; never rerun the historical 2019-2022 evaluation. Retain its evidence as historical and nonconfirmatory.

Rationale: the selection pipeline was invalidated and the final outcomes have already been observed. Reopening them cannot create a fresh confirmatory experiment.

Trade-off: a corrected model initially has development-only evidence. Revisit the availability of independent confirmation only when a genuinely new preregistered, untouched, label-mature cohort exists; this does not reopen the old period.

## D-002 — Freeze current development evidence before rebuilding or tuning

Date: 2026-09-27. Status: adopted roadmap sequencing choice; no implementation or compute authorization implied.

Candidates: immediately rerun feature engineering/tuning, or verify provenance and resolve the protocol first.

Decision: use M1 to establish the protocol and input identities, then run corrected baselines before bounded candidate selection.

Rationale: the current development file already passes the temporal audit, but that says nothing about label availability or feature provenance. Default expensive search would bypass unresolved interpretation and budget questions.

Trade-off: new model metrics arrive later. Revisit the rebuild decision if hashes, source coverage, schema, or quality checks expose stale or defective inputs.

## D-003 — Target semantics require an explicit decision

Date: 2026-09-27. Status: proposed, unresolved pending the M1 evidence spike.

Candidates: retrospective ranking of eventually recorded cases, or historically deployable prediction with verified as-of training labels.

Recommended default if availability cannot be established: retrospective development research with explicit limits. Prospective claims require reliable label-availability timestamps and a corresponding training/maturity policy.

Rationale: actual filing dates solve one time-ordering problem; they do not establish when a misconduct label became knowable. AAER source-record timestamps have unverified publication semantics.

Trade-off: narrower claims may reduce apparent product readiness but preserve the validity of the research question. Revisit when authoritative timestamp semantics and development coverage support an as-of policy.

Resolution: D-005 adopts the retrospective scope for the current M1 contract; the prospective option remains evidence-gated.

## D-004 — Prefer an honest result over indefinite model expansion

Date: 2026-09-27. Status: adopted roadmap recommendation; existing selection gates remain unchanged.

Decision: M5 may release a negative development result. Feature experiments are hypothesis-led and optional; no eligible model means no selected-model or SHAP artifact. SHAP and expensive experiments retain their existing separate approval gates.

Rationale: the repository explicitly accepts `no_eligible_candidate`, and extra complexity cannot repair uncertain labels or repeated reuse of selection data.

Trade-off: fewer features and possibly no deployed model. Revisit additional research only with a specific failure diagnosis, a frozen comparison protocol, and an approved budget.

## D-005 — Retrospective label scope for development-protocol-v1

Date: 2026-09-27. Status: accepted for M1; resolves D-003 for this contract.

Decision: study retrospective ranking of eventually recorded cases. The ingestion drops dateTime, and no verified availability field reaches development features. The [label-lineage audit](../audits/2026-09-27-development-label-lineage.md) records inspected source evidence.

Rationale: strict filing-date folds do not reconstruct historical training-label availability. This scope permits an honestly limited study without inventing publication timestamps.

Trade-off: no claim of deployable prospective early warning. Revisit when authoritative timestamp semantics and source-to-development-row linkage support a separately designed as-of policy. No modeling authorization follows from this decision.

## D-006 — Exact filing key and separate repaired candidate

Date: 2026-09-27. Status: accepted for the requested repair plan; implementation not started.

Use target CIK plus accession, validate date/form/CPR, and never fall back to company/year or source row order. Keep amendments separate. Write a versioned candidate and compare it with the unchanged reference before any promotion.

Why: all 41,748 current targets resolve uniquely under this key, while accession-only matches include additional source CIKs. The [specification](../lm_filing_match_spec.md) records the observed evidence and primary-source meanings.

Trade-off: incomplete or conflicting identities stay unresolved instead of inflating coverage. Filing-date checks support only the stated daily retrospective analysis; public-release time and historical dictionary vintage remain unverified. Revisit if source definitions change or the research requires historically available feature vintages.


## D-007 — Promote by pointer and leave M2 execution to the user

Date: 2026-09-28. Status: explicitly authorized and implemented; supersedes D-006's planning-only implementation status.

Decision: register the verified LM repair candidate in `configs/development_input.json` instead of overwriting canonical reference data. Prepare a new M2 preflight/skeleton/full CLI with fixed dummy/logistic policy and immutable outputs. The user explicitly requested implementation and commits but reserved all model execution for themselves.

Rationale: preserve repair/reference reproducibility and separate preparation evidence from model results. Existing M1-hashed modules and legacy model entry points remain unchanged. The M2 guide identifies the new active workflow and the original data boundary.

Trade-off: new runs must verify the local candidate and complete the skeleton before full mode. No candidate performance, convergence or runtime claim is available until the user runs it. Intraday feature availability, historical dictionary vintage and label timing remain unresolved. M3 needs a separate bounded scope after M2 results.


## D-008 — Close M2 with mixed baseline evidence

Date: 2026-09-28. Status: accepted completion of the user-run baseline milestone; updates D-007's pending-execution status.

The completed skeleton/full artifacts passed integrity and metric review. Record M2 as complete without selecting logistic: macro queue recall improves over random expectation, but negative mean Brier skill fails the eligibility gate and ranking degrades in 2014–2016. Preserve the positive-Brier gate and retrospective interpretation. M3 may return no eligible candidate. A successful baseline milestone is not approval for tuning.

## D-009 — Consolidate milestone documentation into existing project files

Date: 2026-09-28. Status: explicitly requested by the user and implemented.

Keep milestone plans in ROADMAP.md, current status in STATE.md, results in experiment_log.md, repair evidence in FINDINGS.md and workflow in methodology.md. Remove the redundant M1 repair and M2 implementation plans, standalone repair/preparation reports and M2 guide after consolidating their durable content. Preserve foundational audits and frozen M1 protocol/source specification because the checked repair fingerprints depend on them. Do not delete model code, input data or machine-readable results as part of documentation cleanup.

The M2 fingerprint document reference moves to methodology.md; drift tests move with it. This intentionally creates a new current scope, so old skeleton/full artifacts cannot be resumed as if unchanged. Existing completion hashes remain valid and are not rewritten. Future comparison must pin the old baseline manifest plus semantically identical input/folds/policy, rather than weakening integrity guards. Revisit only if a separate archival migration is explicitly scoped.

## D-010 — M3 budget remains a proposal

Date: 2026-09-28. Status: proposed, not execution approval.

The roadmap now specifies a CPU-only one-fold skeleton followed by a capped 20-trial search and bounded finalization, with immutable paired comparison evidence. Search objective remains mean AP, eligibility positive mean Brier skill, ranking Recall@5% then AP. Scope/budget approval and implementation are still pending. No existing default 200-trial GPU job is authorized. Parameter/search decisions must be frozen before observing candidate results.

## D-011 — Prospective early warning and broader public-data research

Date: 2026-09-29. Status: explicitly selected by the user during Wayfinder destination discovery.

Pursue the strongest defensible model for warning before misconduct becomes publicly knowable. Do not invent a numeric performance target. Investigate both model and feature improvements, including financial statements and other point-in-time public sources. Reconstruct label logic around verifiable public disclosure; if reliable dates cannot be established, retain the retrospective setup as an intermediate benchmark without calling it early warning. This expands the destination beyond the prior portfolio-release assumption and makes prospective feasibility the immediate planning priority. It does not alter historical results, reopen the historical evaluation, approve data reconstruction, or authorize model execution.

## D-012 — Development dataset v2: preprocessing fixes, label corrections, new features

Date: 2026-12-12. Status: requested by the user; implemented as an isolated dataset version.

The user asked to fix every confirmed preprocessing bug (1a–1g), add three cleaning improvements and four point-in-time features. Fixes: numbers and abbreviations survive normalization; sentences no longer split on decimals or abbreviations; marked tables are moved out of the prose and measured; paragraph breaks are kept; deduplication keys on (CIK, period end) and keeps the first public filing; the quality report counts each dropped row once and reports development-year label rates per drop reason. Label corrections, explicitly approved by the user: a firm-year is positive when its fiscal period overlaps the AAER window (previously only when its period end fell inside it; 68 more AAER cases reach a positive year on the 2026-12-12 data); bribery-only AAER releases (`corruption=1` without `fsf=1`, 91 of 566) are excluded as outside the accounting-misconduct scope. Reporting dates are parsed with an explicit `DD-MM-YYYY` format. New features: filing delay, prior-MD&A similarity and length change, previous-year industry-relative LM rates, transition-report flag, table count/share.

v2 is built only from filings before 2019, under `data/interim/v2/` and `data/processed/v2/`, through `src/pipeline/run_v2_pipeline.py`. Frozen M1/M2 inputs, code fingerprints, labels and results are unchanged; v2 results are not comparable to M2 without a fresh, user-run baseline on v2. Building v2 does not authorize model fitting by the agent, reopen 2019–2022, or adopt any feature for the prospective design (WF-005 remains open).

## D-013 — Pre-registered v2 baseline protocol

Date: 2026-12-12. Status: requested by the user; protocol fixed before any v2 result.

The ML review found: 69% of M2 test positives (66% in v2) belong to an issuer already positive in training, mostly the same continuing fraud; the dummy's top-5% queue was the first 5% by row order (2.9% recall against 5% expected from random review), inflating "logistic minus dummy"; v2 features have intended missing values; count features are heavily skewed; `temporal.py` guesses date formats; metrics at a 0.5 cutoff are uninformative at ~2.4% prevalence; M2 calibration maps were learned on one model and applied to another.

Contract `v2-baselines-v1` (`src/evaluation/v2_protocol.py`): expanding-window single-year folds with ≥ 30 test positives (2-year windows only if fewer than 10 qualify; on the 2026-12-12 v2 table 18 folds qualify: 1998–2006, 2010–2018, checked from label counts only); training rows of an AAER case that continues into the test window are removed (runs A and B); seeded random tie-breaking; lift over random review; new-company recall; training-fold median imputation, log1p of count features and 1/99 percentile clipping; logistic regression (C=1, lbfgs, unweighted) with sigmoid calibration learned on the later ~20% of training years and applied to the same model; dummy = training prevalence; paired issuer-cluster bootstrap, seed 52, 200 replicates.

Runs, all user-executed: A (M2's 23 features), A_serial (the same without serial exclusion, measuring how much repeat issuers inflate results), B (all 38 v2 features). Comparisons: A vs A_serial, A vs B. M2 code and results are unchanged. No point-in-time-label run, no tuning, no other model families, and no 2019–2022 access are authorized by this decision.

## D-014 — Pre-registered filing-delay follow-up runs

Date: 2026-12-12. Status: requested by the user after runs A, A_serial and B; fixed before either follow-up run exists.

Question: how much of run B's gain over A depends on filing delay and on filings made more than a year late, which may follow public disclosure of the misconduct?

Two runs under contract `v2-baselines-v1`, identical to run B except as stated:

- `B_no_delay`: B's 38 features minus `filing_delay_log_days` (37 features).
- `B_no_late`: B's 38 features, with filings whose filing date is more than 365 days after their reporting date removed from training and test. It keeps D-013's 18-fold schedule (1998–2006, 2010–2018) even if a fold falls below 30 test positives, so the comparison with B stays paired.

Comparisons, logistic right minus left, same paired issuer bootstrap (seed 52, 200 replicates): `B_no_delay − B` on identical test rows; `B_no_late − B` on the test rows both runs share (B's predictions restricted to rows kept in B_no_late). Reported metrics: recall in the top 5%, lift over random review, new-company recall and PR-AUC, overall and separately for 1998–2006 and 2010–2018.

Interpretation fixed in advance: if `B_no_delay − B` recall has an interval entirely below zero and a point estimate below −5.8 pts (half of B's 11.5-pt gain over A), filing delay carries most of the gain. If `B_no_late − B` recall has an interval entirely below zero, the gain depends on late filers. Otherwise the gain is not attributed to filing delay.

Implementation needed before the runs: register both runs in `src/evaluation/v2_protocol.py`, add the late-filer filter, and let `compare_runs` restrict to shared test rows; existing runs A, A_serial and B keep their definitions and outputs. Not authorized by this decision: rolling training windows, tuning, other model families, SHAP, or any 2019–2022 access.

Outcome, 2026-12-25: `B_no_delay − B` recall −12.0 pts (−15.1 to −8.5), so filing delay carries most of the gain. `B_no_late − B` +0.1 pts (−0.8 to +1.0), so the gain does not depend on filings more than 365 days late. Both conclusions held when the runs were repeated under D-016, with smaller numbers. [Results](../experiment_log.md#2026-12-25--filing-delay-follow-ups-b_no_delay-and-b_no_late-completed).

## D-015 — Is filing delay a warning sign or an after-the-fact marker?

Date: 2026-12-25. Status: **approved by the user on 2026-12-25; rules frozen.** They were written and accepted before either check was run.

D-014 showed that `filing_delay_log_days` carries most of run B's gain. Two questions follow: do the other 37 features add anything to lateness, and was the trouble already public when the late reports were filed?

**Already known when these rules were written:** all D-014 results; the feature's univariate AUC (0.64 in 1998–2006, 0.57 in 2010–2018); and that filings more than 120 days after period end supply about half the frauds B catches. No delay-only top-5% recall and no disclosure date for the 75 filings below has been computed or collected as part of this decision.

### Check 1 — Delay-only baseline

One new run, `B_delay_only`, under contract `v2-baselines-v1`: identical to run B, including serial exclusion and the same 18 folds, but with `filing_delay_log_days` as its only feature.

Comparison: `B − B_delay_only` on identical test rows, logistic, same paired issuer bootstrap (seed 52, 200 replicates). The deciding metric is macro recall in the top 5%. The margin is 2.9 pts, a quarter of B's 11.5-pt gain over A. Apply the first rule that matches:

| Order | Result for `B − B_delay_only` recall | Conclusion |
| --- | --- | --- |
| 1 | 95% interval entirely below +2.9 pts | **Delay is enough.** The other 37 features add nothing material; `B_delay_only` replaces B as the reference to beat. |
| 2 | 95% interval entirely above zero | **The other features add value.** Report the size; B remains the reference. |
| 3 | Anything else | **Inconclusive.** Make no claim that the other features help; report both runs and use the simpler one as the reference. |

Also report, without changing the conclusion: new-company recall, PR-AUC, both eras, `B_delay_only` lift over random review, whether each fold ranks later filings as riskier, and how many filings tie at the 5% cutoff (delay is in whole days, so ties are expected and use the existing seeded tie-break). D-014's intervals were about ±3 pts wide, so an inconclusive result is a real possibility; it does not justify more replicates, a new margin or another run.

### Check 2 — Was the trouble already public?

**Cases.** All 75 fraud-labelled test filings in run B made 121–365 days after period end (71 companies; 46 filings before 2007, 29 from 2010 on). This is every such case, not a sample. Freeze the list with its hash before looking anything up. No replacements. Reuse saved Phase B evidence where a filing overlaps.

**Question for each filing.** Was there a public signal, dated at least one calendar day before the filing date, that the company had an accounting or reporting problem related to the labelled misconduct?

| Code | Meaning |
| --- | --- |
| PUBLIC | A dated contemporaneous source shows a related restatement or non-reliance notice, accounting investigation, auditor departure citing accounting reliability, late-filing notice that names an accounting problem, or a specific documented allegation. |
| LATE_ONLY | The company publicly said it would file late but named no accounting problem. This does not count as PUBLIC. |
| NONE_FOUND | The fixed search was completed and found no earlier signal. This is not proof that none existed. |
| UNRESOLVED | A required source could not be retrieved, or the date or link to the misconduct is unclear. |

A signal on the filing date itself is not PUBLIC; count it separately. A later document that mentions an earlier announcement is only a lead: the original must be found, otherwise the case is UNRESOLVED. These codes describe the public record only and do not change any label.

**Fixed search, in order.** (1) The filing's own text, for references to earlier announcements. (2) The company's SEC filings dated from 12 months before period end to the day before the filing: late-filing notices, 8-Ks, 10-Qs and amended reports. (3) SEC enforcement releases for the matched misconduct, used to link events and find earlier references. (4) The original of any announcement named in steps 1–3. Record every source checked, with its URL, date, hash and a short excerpt. Stop at the first qualifying PUBLIC signal; the exact earliest date is not needed for this check.

**Decision rule.** Unresolved cases are counted both ways. The low share is PUBLIC ÷ 75; the high share is (PUBLIC + UNRESOLVED) ÷ 75.

| Result | Conclusion |
| --- | --- |
| Low share ≥ 50% (38 or more PUBLIC) | **After-the-fact marker.** Do not describe delay, or any model relying on it, as early warning. |
| High share ≤ 25% (18 or fewer PUBLIC + UNRESOLVED) | **Possible warning sign.** Delay stays a candidate feature for the prospective design. This is not proof of early warning. |
| Anything else | **Mixed or unresolved.** Make no early-warning claim. Any later use of delay must first exclude filings made after a public signal. |

The 50% and 25% cutoffs are judgement calls, not statistical results. Also report counts by era, by company, and before and after 23 August 2004, when 8-K non-reliance disclosure began: 37 of the 75 filings predate it, so signals are harder to find and NONE_FOUND is weaker evidence there.

**Quality check.** A second reviewer independently codes 15 filings chosen with seed 52, without seeing the first codes. If more than 3 differ on PUBLIC versus not PUBLIC, clarify the definitions and recode all 75 before calculating the shares. An agent as second reviewer is a consistency check, not independent expert review.

**Limits.** Reviewers know every case is a recorded fraud, so hindsight can bias coding. There is no comparison group of ordinary late filers, so this check cannot say how often they also had public trouble. It covers 75 of the 94 frauds filed more than 120 days after period end; the 19 filed after more than 365 days are outside it.

### Reading the two together

| | After-the-fact marker | Possible warning sign | Mixed or unresolved |
| --- | --- | --- | --- |
| **Delay is enough** | B's gain is mostly lateness, and that lateness often follows public trouble. Stop developing this feature set. | Use a simple lateness ranking as the baseline that any new model must beat. | Keep the lateness ranking as a retrospective baseline only. |
| **Other features add value** | Re-test those features on filings with no earlier public signal before any further claim. | Keep B as the baseline and consider new features under WF-005. | Keep B as a retrospective baseline only. |
| **Inconclusive** | Treat as "delay is enough" for planning, and make no claim about the other features. | Same as "delay is enough". | Same as "delay is enough". |

### Order, permissions and stopping

1. Check 1 first: register the run and test it without fitting; the user executes it, then compares.
2. Check 2, offline part: freeze the 75-case list and review text and evidence already saved.
3. Check 2, live part: prepare an exact request list and limits for approval. Any SEC retrieval needs that separate approval and is launched by the user.

Do Check 2 whatever Check 1 shows. Accepting this decision authorizes only the Check 1 code and tests and the offline part of Check 2. It does not authorize model runs by the agent, live requests, label or dataset changes, tuning, other model families, SHAP or any 2019–2022 evaluation access. Every document used to code PUBLIC predates its filing, so all are from before 2019; later enforcement releases may be used only to link a selected case to its misconduct.

Progress, 2026-12-25: Check 1 was repeated under [D-016](#d-016--rank-by-the-uncalibrated-score-and-repeat-the-v2-runs) and is **inconclusive**: `B − B_delay_only` +2.7 pts (−0.2 to +4.0). For Check 2 the 75 cases are frozen and an offline first pass is recorded in the [audit note](../audits/2026-12-25-d015-offline-first-pass.md): 3 provisional PUBLIC codes, 72 not yet coded, no verdict.

## D-016 — Rank by the uncalibrated score and repeat the v2 runs

Date: 2026-12-25. Status: requested by the user ("fix the bug and repeat all six runs"); written before any repeat run exists.

**Defect.** Contract `v2-baselines-v1` ranks companies by the calibrated score. The sigmoid map can have a negative slope, which reverses the model's ranking. It did so in 10 of 18 folds for A, A_serial and B_no_delay, 2 for B_delay_only and 1 for B and B_no_late.

**Fix.** Contract `v2-baselines-v2`: the queue, ROC-AUC and PR-AUC use the fitted model's own probability. Brier score, Brier skill and ECE still use the calibrated probability. Features, folds, training rows, preprocessing, model, calibration fit, seeds, tie-breaking and bootstrap are unchanged. Runs from different contracts cannot be compared. The v1 outputs stay as recorded.

**Runs.** A, A_serial, B, B_no_delay, B_no_late and B_delay_only, once each.

**Comparisons and rules**, using macro top-5% recall and its 95% paired interval:

1. `A_serial − A` and `B − A`: reported as in D-013. B improves on A only if the interval is entirely above zero.
2. `B_no_delay − B`: the D-014 rule with its threshold recomputed the same way, as half of the repeated `B − A` gain. Delay carries most of the gain if the interval is entirely below zero and the drop exceeds that half. This applies only if B improves on A; otherwise there is no gain to attribute.
3. `B_no_late − B` on shared rows: the D-014 rule, unchanged.
4. `B − B_delay_only`: the D-015 check 1 rules with the frozen 2.9-pt margin, unchanged.

These results replace the v1 conclusions whichever way they fall.

**Already known when this was written:** all v1 results; which folds were reversed, so ROC-AUC for A and B_no_delay is expected to rise above 0.5 in 2010–2018; and that sorting directly by delay gives 16.1% recall. This is a correction on data already examined, not independent confirmation.

Not authorized: tuning, new features, other model families, SHAP, dataset changes or 2019–2022 access.

Outcome, 2026-12-25: `B − A` +8.4 pts (+4.1 to +12.7), so B improves on A. `B_no_delay − B` −9.8 pts (−12.5 to −6.6), so delay carries most of the gain. `B_no_late − B` +0.1 pts (−0.8 to +1.0). `B − B_delay_only` +2.7 pts (−0.2 to +4.0): **inconclusive**. [Results](../experiment_log.md#2026-12-25--six-v2-runs-repeated-with-the-ranking-fixed-d-016).

## WF-001 — Establish public-disclosure timestamp sources

Parent: WF-MAP-001. Label: `wayfinder:research`. Status: closed. Assignee: Codex for the user. Blocked by: none.

### Question

Which primary public sources can support a documented first-public-disclosure timestamp for misconduct, and what does each timestamp actually establish? Distinguish misconduct onset, first public allegation/disclosure, restatement/non-reliance, investigation announcement, enforcement and source-record ingestion. Identify reliability limits, coverage limitations and an evidence-ledger design without collecting company outcomes or claiming a timestamp has been validated on this dataset.

### Resolution comment — 2026-09-29

Source-documentation investigation complete: [public-disclosure sources](../audits/2026-09-29-public-disclosure-sources.md). Official filings/releases can support an auditable chronology, but no universal first-public-disclosure field or dataset coverage has been established. Acceptance, internal non-reliance decisions, enforcement release and first public signal are different clocks. Keep first qualifying signal separate from label availability when eventual confirmation is required. The note proposes evidence fields and an empirical feasibility gate; closing this research question does not validate any label or authorize acquisition. The warning-event decision remains open.

## WF-002 — Establish point-in-time financial-data feasibility

Parent: WF-MAP-001. Label: `wayfinder:research`. Status: closed. Assignee: Codex for the user. Blocked by: none.

### Question

Which primary public financial-data sources permit reconstruction of what was available at prediction time? Examine SEC filing/accession linkage, acceptance versus period dates, restatements/amendments, XBRL coverage and bulk/API constraints. Identify a defensible point-in-time feature contract and limitations, without downloading datasets or asserting row coverage.

### Resolution comment — 2026-09-29

Source-documentation investigation complete: [point-in-time financial sources](../audits/2026-09-29-point-in-time-financial-sources.md). SEC accession-linked facts are a plausible foundation with version preservation, availability filtering and explicit taxonomy/unit/period rules. Current frames or later restatements cannot be treated as historically available values. XBRL coverage is not uniform across the benchmark years; a new comparable cohort must be justified rather than silently dropping rows. Proposed feature families and an as-of join contract are recorded, but extraction, coverage and incremental value remain untested. No source or feature is admitted to a model by this resolution.

## WF-003 — Define the warning event, prediction time and horizon

Parent: WF-MAP-001. Label: `wayfinder:grilling`. Status: closed. Assignee: Codex for the user. Blocked by: WF-001.

### Question

What event should an alert anticipate, when is a score issued, and how far ahead should it be useful? Decide whether the target is hidden ongoing misconduct or a future public disclosure of subsequently substantiated misconduct, the admissible public-evidence threshold, warning horizon and minimum lead time, handling of already-public cases, and filing versus issuer alert unit. The current 5% filing queue is a benchmark, not an automatic prospective policy. Resolve with the user after source feasibility is understood; a later enforcement date cannot stand in for first public knowledge.

### Discussion comment — 2026-09-29

User selected accounting and financial-reporting misconduct. Other misconduct categories are excluded from the initial prospective design. This settles event-category scope only; the ticket remains open. The accepted early-warning objective still requires reliable public-disclosure evidence, separate historical training-label availability, and an explicit substantiation standard. Do not automatically treat a restatement, accounting error or allegation as established misconduct.

Next design round: choose whether scoring follows annual filings only or annual and quarterly filings; select the forecast horizon as an operational requirement rather than a performance target; and agree whether eventual documented enforcement substantiation defines positive events. Proposed defaults, not adopted decisions: score after annual/quarterly filings under a conservative availability convention, use a 12-month primary horizon, and trace the first qualifying public signal of an eventually substantiated event. Lead-time buffer, exact signal/adjudication rules, alert deduplication and treatment of unconfirmed matters remain to be settled.

### Accepted choices — 2026-09-29

The user accepted all three defaults in the preceding discussion: update scores after annual and quarterly filings once publicly available; use a 12-month primary forecast horizon; and define positive events through subsequent documented enforcement evidence, measuring warning time against the first qualifying public disclosure rather than the later enforcement date. This supersedes the proposed status of those three defaults only. The event-category scope remains accounting and financial-reporting misconduct. No numeric model-performance target is adopted.

The operational question is now: at each eligible filing's scoring cutoff, will a qualifying first public disclosure of accounting/reporting misconduct occur within the next 12 months, with the event subsequently supported by documented enforcement evidence? This is disclosure-risk prediction; it does not identify misconduct onset. Information public at scoring time supplies features; later evidence may adjudicate outcomes but cannot be backdated into training-label knowledge.

The ticket remains open for minimum useful warning lead time, precise public-signal/adjudication rules and alert unit. Label maturity, uncertain/unconfirmed cases, overlapping windows and independent evaluation belong to the dependent label/evaluation ticket. No implementation or training is authorized by accepting the defaults.

### Accepted warning lead time — 2026-09-29

The user accepted the recommended minimum of 30 days before the first qualifying public disclosure for a warning to count as timely. The forecast horizon remains 12 months; report the full lead-time distribution, including late warnings. This is an operational usefulness requirement, not a promised model score.

Label-design implication: a disclosure less than 30 days after scoring is still a real within-horizon event; it must not be relabeled negative merely because an alert is late. Separate event labels from timely-warning credit. Exact boundary/timezone and uncertain-date handling will be specified with the availability policy.

Remaining event-design recommendations, awaiting user response: use the earliest verifiable, event-specific public signal, including a traceable original allegation before an official announcement, when it can be linked to the subsequently substantiated event; do not let a later enforcement date create artificial lead time. Maintain company-level risk scores refreshed at each eligible filing, and count each underlying misconduct event once when measuring successful warnings. Anonymous unsupported rumors, ambiguous event links and unknown dates require explicit adjudication/exclusion rules rather than automatic labels.

### Resolution comment — 2026-09-30

The user accepted both remaining recommendations. This resolution supersedes the earlier pending statements and closes the warning-definition decision:

- Scope: accounting and financial-reporting misconduct supported by subsequent documented enforcement evidence.
- Scoring: company-level risk, refreshed after each annual or quarterly filing becomes publicly available; only information available at that cutoff may enter the score.
- Target: first qualifying public disclosure within the next 12 months. Use the earliest verifiable event-specific public signal, including a traceable documented allegation linked to the subsequently substantiated event, rather than defaulting to the later official announcement.
- Timeliness: at least 30 days before that disclosure for timely-warning credit; retain the full lead-time distribution and late-warning results. A late warning does not turn a positive event into a negative label.
- Counting: count each underlying misconduct event once when measuring successful warnings, even if several filing-triggered scores warned about it. This does not eliminate the need to report repeated-alert workload.
- Boundary: an observation after a qualifying signal is public cannot earn early-warning credit for the same event. Ordinary errors, restatements or unsubstantiated allegations are not automatically positive misconduct labels.

The dependent label/evaluation ticket owns implementation-ready adjudication rules, evidentiary status, uncertain timestamps, event recurrence/linkage, training-label availability, outcome maturity, review-queue policy and repeated-alert workload. These details remain open rather than silently adopted. The historical benchmark contract remains unchanged. This is a settled research objective, not an implemented prospective model or authorization to train.

## WF-004 — Define leakage-resistant labels and independent evaluation

Parent: WF-MAP-001. Label: `wayfinder:grilling`. Status: open. Assignee: Codex for the user. Blocked by: WF-001, WF-002, WF-003.

### Question

How will available-at-training-time labels, unknown/immature outcomes, repeated issuer/event records and horizon overlap be represented, and how will model/feature search be separated from independent confirmation? Determine as-of cutoff and censoring rules, eligible cohort, label-maturity policy, inner model selection versus outer evaluation, and a genuinely untouched confirmation plan. Keep 2019-2022 permanently closed; do not nominate a later cohort as untouched without checking its exposure history. Distinguish prediction of disclosure from latent misconduct and avoid counting several filings for one event as independent successful warnings.

### Draft protocol for discussion — 2026-09-30

Status: proposed, not a frozen contract. User requested the next Wayfinder step; no data access, fitting, tuning or implementation is authorized. This ticket is claimed before drafting. The existing retrospective protocol remains unchanged.

**Record and clocks.** One observation is a company at the scoring cutoff of an eligible annual/quarterly filing. Preserve feature availability, earliest qualifying public signal, enforcement evidence availability, historical training cutoff, outcome follow-up cutoff and research retrieval time separately. For a subsequently supported event, the target is whether its first public signal lies after scoring and within the following 12 calendar months. A true within-horizon event remains positive when it occurs in fewer than 30 days; timely-warning credit requires at least 30 days of lead time. Preserve source-level evidence and uncertainty intervals.

**Evidence eligibility.** Proposed primary evaluation: events with auditable company/event linkage, qualifying public signal and sufficient enforcement evidence; ambiguous event links, contradictory dates and unconfirmed allegations remain unresolved and are reported separately. No model-based label guessing. Enumerate exclusions and compare source/year/issuer coverage so easier-to-adjudicate cases do not silently become the entire claimed population. Exact enforcement evidence classes and adjudication rubric must be specified before the source pilot; a complaint and an adjudicated finding must not be flattened into the same evidentiary status.

**Training knowledge.** At each historical training cutoff, admit positive labels only when the required supporting evidence was publicly available by that cutoff. A later confirmation may establish an evaluation outcome but must not become a known label in an earlier fit. Historical eligibility and exclusions must use then-available information: do not retrospectively remove an apparently negative training observation merely because future enforcement later revealed a case. Keep versioned as-of label snapshots and audit later revisions separately.

**Outcome states and maturity.** Distinguish supported positives; unresolved/pending cases; insufficient follow-up; and mature observations with no qualifying recorded event under the specified search protocol. The last category is an observed negative for this ascertainment process, not proof that a company was misconduct-free. A completed 12-month forecast window alone does not establish sufficient enforcement follow-up. Propose choosing the additional maturity rule from a development-only delay/coverage study, freezing it before model comparison, and reporting residual delayed-confirmation bias and sensitivity. No fixed maturity lag or coverage threshold is invented here; pilot scope and empirical results remain prerequisites for finalization.

**Evaluation separation.** Propose chronological outer development folds, with preprocessing, imputation, feature selection, calibration and hyperparameter decisions learned only in earlier inner training/validation periods. Remove training labels whose outcome/availability windows are incomplete at the fitting cutoff; explicitly audit issuer/event overlap and information availability. Earlier history from a company may be usable when predicting that company later; also report an unseen-company stress test rather than equating all repeated issuers with leakage. Reusing inspected outer results to revise features makes them development feedback. Independent confirmation requires a separately preregistered, genuinely unexamined and sufficiently mature cohort; do not invent dates or reopen 2019-2022. If none is available, report development evidence and propose prospective shadow collection.

**Alert workload and outcome accounting.** Proposed operating policy for discussion: a monthly ranking of eligible companies using their latest available filing-triggered score; review the top 5% of companies at each monthly cutoff. This preserves a comparable budget scale but changes the denominator and schedule from the retrospective annual filing queue, so the old Recall@5% is not directly comparable. Define stale/missing-score eligibility and same-event post-disclosure exclusion before evaluation. Report unique events warned about at least 30 days early, all lead times, late warnings, company-month review workload and repeat reviews. Credit an event once; include its detection opportunity/coverage denominator and do not omit missed events merely because no eligible score existed. Alerts involving immature or unresolved outcomes remain explicitly unresolved rather than automatic false positives. Review budget is an operating choice, not a performance target.

**Comparison and calibration.** Re-estimate simple baselines under the exact prospective cohort, time rules and operating policy. Report timely event recall, ascertainment-qualified precision, workload, average precision, probability calibration and year/issuer consistency. Use issuer/event-aware uncertainty with limitations stated. Existing retrospective Brier eligibility and metric definitions are not silently rewritten; the prospective selection rule needs a separately frozen definition before fitting.

**Accepted user choices — 2026-09-30.** The user accepted a high-confidence primary evaluation with uncertain cases tracked separately, and a monthly review of the highest-risk 5% of eligible companies using their latest filing-triggered scores. Repeated reviews remain visible in workload reporting and each underlying misconduct event receives successful-warning credit at most once. These two choices supersede their proposed status above; acceptance does not freeze the rest of this draft or authorize data acquisition, label reconstruction or training.

**Remaining work.** Specify an auditable enforcement-evidence/adjudication rubric and a bounded development-only coverage/maturity pilot before locking the prospective contract. The pilot must measure usable disclosure dates, event linkage, financial-data availability and follow-up limits, including unresolved/excluded cases; it must not select cohorts or maturity rules to improve model scores. Training-cutoff eligibility must use then-available evidence even when today's primary evaluation uses later-confirmed labels. Exact maturity lag, cohort dates, missing/stale-score eligibility, monthly cutoff/ties, and independent confirmation remain unresolved. This ticket stays open until those dependencies are addressed; draft completeness is not empirical readiness.

### Evidence rubric and feasibility-study draft — 2026-09-30

This is a proposed design, not an approved collection job. No sample has been selected and no case outcomes have been inspected. The user's accepted high-confidence evaluation and monthly review policy remain unchanged.

**Evidence classes (eligibility choice accepted 2026-09-30; operational adjudication still to be specified):**

| Class | Required evidence | Research treatment |
| --- | --- | --- |
| Adjudicated or expressly admitted conduct | Final merits findings or explicit admissions addressing the relevant accounting/reporting conduct, with auditable issuer/event linkage | Eligible positive-event support, retaining exact finding/admission and procedural status |
| Settled administrative findings | Issued SEC settled order with explicit findings addressing the relevant accounting/reporting conduct; record admissions/denials separately | Eligible as an enforcement-supported event, separately flagged and excluded in a stricter sensitivity analysis; never describe settlement as an admission or court-proven fraud |
| Consent judgment without merits findings/admission | Judgment resolves a proceeding but does not itself establish the relevant conduct through findings or admission | Separate settlement-only category outside the primary positive-support class; do not promote complaint allegations into findings |
| Pending allegations | Complaint, charges, investigation or public allegation without qualifying subsequent support | Unresolved; may locate an event's earliest public signal if later linked to qualifying support, but is not itself a positive training label |
| Insufficient or contrary evidence | Unlinked auditor action, ordinary error/restatement alone, ambiguous issuer, reversed/vacated support, dismissed or contradicted allegation | Exclude or retain unresolved with reason; dismissal alone does not establish a clean-company negative |

Eligibility requires the conduct to concern the scored issuer's accounting/reporting. An action against its auditor or officer is not sufficient without a documented link to the issuer event. Preserve action IDs and cross-links so multiple releases do not create duplicate events. An enforcement-supported label measures this documented ascertainment process, not all latent misconduct.

Source basis for the distinctions: [SEC investigation/enforcement process](https://www.sec.gov/about/divisions-offices/division-enforcement/how-investigations-work) and [administrative-proceeding overview](https://www.sec.gov/enforcement-litigation/administrative-proceedings). [Official 2023 CFR, Rule 201.240(c)(7)](https://www.govinfo.gov/content/pkg/CFR-2023-title17-vol3/pdf/CFR-2023-title17-vol3-part201.pdf) describes settlement acceptance and findings/orders in that edition. [SEC 2012 settlement testimony](https://www.sec.gov/newsroom/speeches-statements/2012-ts051712rkhtm) explains no-admission consent judgments as historical context, not a complete statement of current policy. These sources support separating procedural/evidentiary classes; primary-label eligibility is the user-accepted research choice, not an SEC endorsement of the model. No individual cases were investigated.

**Date adjudication proposal.** For each eligible event, trace references backward from the supporting action to contemporaneous filings, issuer releases and original public allegations. Retain supporting excerpts and source locations; dates stated in a later narrative do not prove contemporaneous publication. Store the first qualifying signal's date/interval, supporting-action availability, evidence class and a bounded search log separately. A search limit ending with unresolved earlier references produces an unresolved date, not a guessed earliest date. For an uncertain interval, claim 30-day warning only when the actual alert precedes the earliest plausible signal boundary by at least 30 days. Use monthly alert time, not merely filing-score time, when computing operational lead time.

**Pilot purpose.** Establish whether the required records can be constructed, estimate per-record effort, and expose chronology/coverage failure modes. It cannot estimate model performance, population prevalence, complete enforcement-delay tails or prove that a chosen maturity lag is sufficient.

**Proposed bounded sample.** Up to 20 distinct development accounting/reporting events and 10 additional company/date observations from the development universe without an already-recorded positive label. The latter are background observations, not certified controls. For initial XBRL feasibility, propose 2009-2013 and 2014-2018 strata with up to 10 events and 5 background observations each; preserve unfilled strata instead of silently changing the rules. This is a source-coverage pilot, not a final cohort choice or evidence of pre-2009 feasibility. Deduplicate known event identities and spread across issuers; freeze a deterministic seed-52 selection manifest before looking up new evidence. Preserve unavailable/failed records rather than replacing them with easy successes.

**Boundary.** Sampling uses only authorized development metadata. Do not read 2019-2022 evaluation files, investigate outcomes for that prediction period, or explore a proposed untouched future confirmation cohort. A later-dated enforcement document may support a selected pre-2019 development event; extract only that event's provenance, do not repurpose other outcomes it describes. Quarantine scope-crossing references. The actual sampling manifest and access paths must be checked before any collection starts.

**Resource proposal.** One local process, no paid data or paid inference, no bulk acquisition; stop at 120 primary-document retrievals or two hours of collection work, whichever occurs first. This is a hard proposed ceiling, not a runtime promise. Incomplete records stay incomplete and completion coverage is reported. Respect source access terms/rate limits. Budget approval and acquisition remain separate from agreement on this plan.

**Record-level checks.** For events, check issuer/event identity, evidence category, earliest-public-signal traceability, historical supporting-label availability and eligible pre-disclosure annual/quarterly filings. For both events and background observations, test accession-linked availability of core financial facts and prior values, preserving units, periods, original/revised versions and missingness reasons. Record onset dates separately where present. Re-review a prespecified subset of five events independently of the first extraction and report disagreement; agent re-review is a consistency check, not independent expert adjudication. Unresolved disputes require human adjudication.

**Outputs and disposition.** Propose a new immutable pilot directory under reports/prospective_feasibility, containing the frozen sample/source manifest, event-evidence ledger, financial-coverage table and limitations report, with source URLs/hashes and retrieval times. Do not overwrite benchmark data, labels or manifests. Report each denominator, failure reason and effort count. Observed disclosure-to-support delays are selected/censored observations: a small completed-case sample cannot choose a universal maturity lag. Use the pilot to specify a subsequent broader maturity/coverage study, revise the event definition transparently, or retain retrospective-only claims if feasibility is poor. No automatic training follows.

**Accepted evidence choice — 2026-09-30.** The user selected the recommended rule: admit settled SEC administrative orders with explicit relevant findings as a separately identified positive-support class, preserve settlement/admission status, and report an adjudicated/admitted-only sensitivity analysis. Pending charges and settlement-only judgments without findings/admissions remain outside that primary class. This settles evidence-class eligibility only; operational adjudication, sampling, collection, budget and maturity rules are not approved by this answer. The label/evaluation ticket remains open.

**Next action.** Prepare the exact development-only sampling and access specification for the proposed feasibility study, including event deduplication, issuer/date strata, immutable output paths and stopping counters. Verify the proposed input schema and construct a reviewable selection manifest only within an explicitly authorized metadata scope; do not infer permission to inspect outcomes or acquire case documents from the evidence-rule choice. Freeze the sample before new outcome/source lookup, retain failed records, and keep empirical feasibility separate from model performance.

### Sampling and access specification — 2026-09-30

Status: prepared for review, not executed. This specification makes the preceding pilot proposal concrete and corrects its assumption that existing rows already identify distinct enforcement events. Code/configuration were inspected; datasets, Parquet schemas and case documents were not opened. The general event-label decisions remain accepted, while this execution scope remains unapproved.

**Observed lineage constraint.** `src/ingestion/ingest_labels.py` retains CIK, misconduct-period bounds and certainty fields but drops raw enforcement identifiers/URLs. `src/ingestion/merge_labels.py` assigns the first matched period when more than one overlaps. The repaired candidate preserves non-LM columns according to `src/features/lm_repair.py`, but actual column presence still requires a schema check. Therefore `(CIK, matched period)` is a provisional sampling group, not a verified event identity. No distinct-event count or one-to-one source linkage is claimed.

**Phase A: local sampling preflight, proposed authorization scope.** Read the existing `configs/development_input.json`, the candidate it names, and that repair run's `complete.json` solely for identity checks and metadata projection. Current candidate: `reports/lm_filing_repair/27571c3763cfdf4f04466ab37a81aa19da9f7b14c358e8b6130100fc0943b79f/trainval_features.parquet`; recorded SHA-256 `4ab8e12130e09dc8d0b6cb89c41e3ab62fd7879767caf63e55e9842f089b113d`. Resolve paths under the workspace, validate the pointer digest and require the pointer/candidate/completion identities to agree. Verify candidate bytes against the recorded hash before and after reading. This fingerprint check reads file bytes but does not parse text/features. Reject drift rather than following a changed pointer silently.

- Inspect only the candidate's Parquet schema and project `cik`, `filing_date`, `reporting_date`, `filing_type`, `filing_year`, `fraudulent`, `url`, `lm_accession`, `matched_fraud_start`, `matched_fraud_end`, `certainty_start`, `certainty_end`. The identity/label/period fields are required for sampling; record optional certainty fields as absent when missing. Do not load MD&A text, numerical model features, predictions or fitted artifacts. Do not call the generic `load_input` helper, which reads features and verifies broader references, or import a pipeline/model entry point.
- Reject any candidate filing dated 2019 or later. Use actual filing dates to select 2009-2013 and 2014-2018 strata. Earlier development metadata may be read for identity consistency but supplies no pilot slots. Malformed identities/dates and missing required columns block selection; invalid period groups are excluded with explicit counts, never guessed.
- Create provisional positive groups from binary existing `fraudulent=1` rows by normalized CIK and matched period bounds. Choose each group's earliest eligible filing as the anchor and assign its stratum from that filing date. Retain every member filing ID in the audit record. A group spanning strata is assigned only once. Do not use new disclosure or confirmation dates in sample selection.
- Deterministic ranking: sort groups by SHA-256 of the UTF-8 string `52|positive|<stratum>|<normalized-group-key>`, breaking impossible hash ties by the canonical group key. Select up to ten groups per stratum, at most one per issuer across the pilot; visit strata in chronological order. Log issuer exclusions and unfilled slots. Canonical keys use zero-padded CIK and ISO dates; malformed date strings are not normalized by guessing.
- For background slots, rank existing `fraudulent=0` filing observations with the analogous `52|background|<stratum>|<CIK>|<accession>|<filing-date>` string. Select up to five per stratum, at most one observation per issuer and excluding issuers already selected for positive groups. Do not inspect later records to certify background companies as clean. Retain potential selection bias in the report.
- The resulting cap is 20 provisional positive groups and 10 background company/date observations, not 20 verified misconduct events. No replacement after later evidence lookup. If multiple groups are later linked to one event, preserve their sampling slots, deduplicate event-level reporting and disclose the reduced unique-event count. If one group contains several events, record the one-to-many linkage without expanding the collection budget or choosing whichever event yields the most attractive lead time.
- Run offline in one process with a 15-minute wall-clock ceiling for metadata preflight/selection; this is a budget proposal, not a runtime estimate. No network, training, feature generation or benchmark mutation. Do not access raw AAER/interim combined datasets, original LM summaries or evaluation files as a fallback. Missing identifiers can be reported as an unresolved lineage prerequisite.

**Phase A outputs.** Write a new directory `reports/prospective_feasibility/sampling-<manifest-digest>/` containing `input_identity.json`, `schema_inventory.json`, `selection_manifest.json`, `sample.csv`, `exclusions.json`, `PREFLIGHT.md` and a completion manifest written last. The digest binds input hashes, the sampling specification/version and selected keys. Use a temporary unique staging directory, publish without overwrite, and keep a timeout/failure record separate from a completed manifest. Include selection denominators, unfilled slots, full selection ordering/hash method, source paths, cutoff and file hashes. No original files are edited. If implementation code is needed, limit it to a new dedicated sampling helper; use tiny synthetic fixtures for selection/deduplication checks, not estimator fits.

**Phase B: public-source feasibility, separate scope after Phase A review.** Use the frozen manifest; trace only the selected pre-2019 groups and financial records. Start with official SEC/issuer documents; follow an original public allegation only when explicitly linked to that selected event. AAER identifiers must be reconstructed rather than inferred from period overlap. The existing ceiling of 120 retrievals or two hours remains proposed. Count every external search/open/API/download attempt, including retries and failed responses, under a shared counter; cap redirect chains, document sizes and retries before implementation. A deadline stops dispatching new work and bounded in-flight calls; do not silently resume or extend. Preserve incomplete entries. No bulk endpoints, paid APIs, or broad issuer-wide outcome crawl. No collection begins from Phase A authorization alone.

**Phase B evidence and outputs.** Preserve company/event/source linkage, procedural/admission class, exact supporting section, publication/availability bounds and retrieval time, plus original financial accession/tag/unit/period/version. Write source/attempt logs, event ledger, financial coverage and feasibility report in a new collection run linked to the immutable sample manifest. Later-dated documents may support the selected earlier event but do not authorize investigating 2019-2022 prediction outcomes. Cross-period or ambiguous event scope is quarantined. Stop when reliable linkage cannot be established within the budget; no inferred dates or invented labels.

**Decision after preflight.** Review sampling coverage, provisional-group limitations and the exact selected records before deciding whether Phase B is justified or needs a lineage-recovery prerequisite. Phase A cannot prove prospective feasibility, choose a maturity lag, or establish source coverage. Neither phase authorizes model fitting, tuning, SHAP, changing existing labels or reading the historical evaluation.

### Phase A execution and verification — 2026-09-30

Authorization: the user's `continue` following the sampling/access plan was applied to the announced local Phase A scope only. Earlier proposed/unexecuted statements above are historical; this entry records the completed metadata preflight. Phase B remains separate and unexecuted.

Added `scripts/sample_prospective_feasibility.py`, an offline helper with the pinned candidate path/hash, strict schema/date/identity checks, metadata-only projection, deterministic seed-52 SHA-256 ranking, issuer deduplication, immutable outputs and a supervised 900-second worker limit. No pipeline or model entry points were called. Added seven synthetic tests covering issuer/event-period grouping, source-order-independent ranking, exact quotas, missing periods, closed-date boundaries, duplicate identities, date parsing and equivalent compact/dashed accessions.

The first attempt stopped on the helper's overly narrow dashed-accession validator. The repository stores normalized 18-digit accessions; the validator was corrected to accept both documented representations and canonicalize to 18 digits before selection, with an equivalence test. The incomplete attempt and its failure record were preserved; no sample was published from it. The successful attempt completed in approximately four seconds of command wall time, below the 15-minute worker limit.

Completed sample: [preflight report](../../reports/prospective_feasibility/sampling-a29f46a97f6852fb84c8a8e5259e835d0729acdc914c4f962d1060eb03a30ebd/PREFLIGHT.md), [frozen sample](../../reports/prospective_feasibility/sampling-a29f46a97f6852fb84c8a8e5259e835d0729acdc914c4f962d1060eb03a30ebd/sample.csv), [selection manifest](../../reports/prospective_feasibility/sampling-a29f46a97f6852fb84c8a8e5259e835d0729acdc914c4f962d1060eb03a30ebd/selection_manifest.json).

- Verified candidate, pointer and repair-completion hashes; 41,748 development rows. Candidate hash remained `4ab8e12130e09dc8d0b6cb89c41e3ab62fd7879767caf63e55e9842f089b113d`.
- Selected 20 provisional positive CIK/period groups and 10 background observations across 30 distinct issuers; all four strata/quotas filled. Positive pools: 105 groups anchored in 2009-2013 and 58 in 2014-2018. Background pools: 11,198 and 14,001 filing observations respectively, before issuer exclusions.
- All-development positive period groups: 377; 214 have no eligible pilot-window filing. No invalid-period exclusions occurred. These are period groups, not verified distinct misconduct events.
- Actual form coverage: 39,539 10-K, 2,105 10-K405 and 104 10-KT; zero quarterly filings. Annual-source feasibility can be investigated with this sample, but it cannot establish the agreed quarterly workflow. Quarterly data coverage is an explicit future acquisition/design prerequisite.
- Independent post-run checks verified all six completion-listed artifact hashes, manifest digest, helper/input identity, every selected ranking hash, issuer uniqueness, strata quotas, complete recorded ranking dispositions, CSV/manifest agreement and development-date boundaries. Seven synthetic tests and scoped Ruff lint/format checks passed. No full model test suite was run.

Only allowed metadata was parsed. Full candidate bytes were hashed for integrity without decoding text/features. No network requests, historical evaluation access, original-label changes, feature engineering, fits, tuning or SHAP occurred. The label/evaluation ticket remains open: source traceability, quarterly coverage, empirical maturity and independent confirmation are not established by successful sampling.

### Phase B collection disposition — 2026-10-01

Authorization: the user's `Start` authorized the frozen-sample Phase B collection under the announced 120-attempt/two-hour ceiling. Later `Continue Phase B` and `continue` requests resumed the same run and its finalization. The original run began 2026-09-30 at 09:24:38 UTC; its absolute deadline was 11:24:38 UTC. Collection was interrupted and the deadline expired before October 1 continuation. No new retrievals followed expiry; no automatic window extension was applied.

[Collection report](../../reports/prospective_feasibility/collection-20260930T092438Z/FEASIBILITY.md) and [summary](../../reports/prospective_feasibility/collection-20260930T092438Z/summary.json): 76 reconciled external attempts, 9/30 selected filing indexes verified, eight XBRL instances listed, and 10/20 provisional positive groups with candidate enforcement-source leads. Two cross-period groups were quarantined; eight other groups remain unresolved. There are zero fully adjudicated events, verified first-public-signal dates or complete financial fact sets. Listed attachments and search excerpts do not satisfy those gates.

Acquisition/accounting limitations: four predecessor searches were saved without the prior counter update; request/response files support their recovery, but exact dispatch timestamps are absent and original attempt numbers collide with continuation numbers. The final ledger assigns unique accounting IDs without rewriting original files. Caller-visible attempts are bounded; provider-internal browser requests, redirects, retries and document sizes are opaque, so strict wire-request/download compliance is not established. The direct SEC probe returned HTTP 403. Saved browser-response hashes identify representations, not original source bytes. These deviations are explicitly retained.

The saved Advanced Drainage issuer-release excerpt describes a 2015-08-17 non-reliance announcement before the selected 2016-03-29 filing; this indicates an already-public candidate event, subject to full lineage/source review. No earliest-signal date is assigned from that excerpt. The prespecified five-group same-agent consistency check is recorded, but independent review and a disagreement rate remain incomplete.

Disposition: reporting finalized for an incomplete collection; source feasibility and the label/evaluation ticket remain open. The next prerequisite is a newly bounded source-recovery pass on the same frozen sample with enforceable document transport, original enforcement linkage, contemporaneous chronology, financial facts and independent review. Quarterly acquisition remains separate. Original sample/data/labels and benchmark results are preserved. No fitting, tuning, SHAP or historical-evaluation access occurred.

### Phase B source-recovery preparation — 2026-10-01

Status: offline preparation complete; new collection window not started. The user's `next` was applied to preparing a concrete source-recovery scope. It does not silently renew the expired run. Keep `collection-20260930T092438Z` immutable, including its 76 reconciled attempts and incomplete disposition.

**Frozen input and exact queue.** [Request manifest](../../reports/prospective_feasibility/recovery-preflight-2ec64e6f38ad8d0cce94cec1310ac7503b3690e63b06d36380ab53028799ad2b/request_manifest.json) and [ordered queue](../../reports/prospective_feasibility/recovery-preflight-2ec64e6f38ad8d0cce94cec1310ac7503b3690e63b06d36380ab53028799ad2b/request_queue.csv), digest `2ec64e6f38ad8d0cce94cec1310ac7503b3690e63b06d36380ab53028799ad2b`: 50 unique official SEC document URLs derived from the original sample and saved evidence. This includes 30 selected annual indexes, ten candidate enforcement documents, four additional chronology documents after URL deduplication, and six XBRL instances within the size cap. Request purposes and their saved-source origins are retained. Dow and Bancorp's two oversized instances remain excluded; no cap increase is inferred. No new issuer/outcome searches were used to construct the queue.

**Proposed new authorization scope.** A new single-process pass using this queue, at most 120 total HTTP attempts or 7,200 elapsed seconds, whichever ends first. The absolute deadline begins only when the separately authorized new pass starts and includes interruptions. No unused attempts carry forward from the expired run. Every dispatch, failed connection, HTTP error and redirect consumes the same counter. No automatic retries; one active request, at least one second between dispatches, at most three redirects per document, at most 8 MiB decoded bytes per document, and a supervised 35-second maximum per HTTP attempt clipped to the remaining overall deadline. Finalization can report local evidence after timeout but cannot issue new requests. Paid APIs, browser/search-provider acquisition, bulk endpoints, access-denial workarounds, training and historical evaluation are outside this scope.

**Access proof comes first.** The first three queue entries are the Magnum Hunter order `34-77345.pdf`, the selected-event ModusLink issuer release `d365175dex991.htm`, and Hain's selected-accession instance `hain-20140630.xml`. These probe PDF, HTML and XML transport. Allow at most three HTTP dispatches and 105 seconds; record redirects without following them in this initial check. Require complete HTTP 200 bytes, within the cap, with usable document type/content for all three. An access denial, partial/oversized response, redirect requiring another dispatch, parse/content failure or timeout fails the gate and stops collection. Save each original response, including failures; never substitute a cached snippet or repeatedly probe denied endpoints. Successful probe documents are reused in the main queue rather than downloaded again.

**Required collector behavior before live execution.** Implement a new run/controller; do not modify or reuse the expired helper's run identity. Verify the six sample hashes, 48 prior-run hashes, preparation digest and its four completion-listed artifacts before reserving a request. Restrict the initial queue to its exact URLs and selected CIKs. Validate every redirected URL against the official domain and document/event scope before dispatch; count it separately. New linked documents require a recorded parent URL, precise link/reference and selected-event or selected-accession rationale before admission under the existing counter. Issuer-wide crawls, replacement filings and background-outcome research are prohibited. Keep the two cross-period event CIKs `0001688568` and `0001295401` quarantined; their original pre-2019 financial accession indexes alone remain in scope.

Use one serialized writer and exclusive append-only attempt files with fresh, monotonic accounting IDs. Persist a dispatch reservation before opening a socket and a distinct outcome afterward; an interrupted reservation consumes budget. Use a declared research User-Agent, TLS verification, no credentials, no hidden retries and identity encoding. Stream into an exclusive partial file, enforce size during streaming and use a parent-process timeout so stalled headers/reads cannot extend the deadline. On success, hash original bytes and publish without overwrite; on failure, preserve partial bytes and the reason, without claiming a complete original document. Record the requested/final URL, headers/status, retrieval UTC, redirects, byte count, hash, document media type, source-publication precision and parser version. Cached search-response hashes from the first pass are not original-document hashes.

**Extraction and claims.** For candidate events, record issuer/entity role, an independently reconstructed public release/action/AAER identifier where the original document supplies one, conduct bounds, accounting/reporting nexus, procedural status, admission/denial language and precise findings/section references. A public-document event reconstruction is a new evidence annotation: it cannot certify which dropped raw vendor identifier originally generated a label without original lineage evidence. Keep ambiguous one-to-many/group-to-event relations and reporting-scope exclusions visible. No raw local label data is authorized as a fallback. Complaint allegations alone remain outside positive support; settled administrative findings follow the accepted separate evidence class and stricter sensitivity rule.

Trace earlier same-event public disclosures only through explicit references and preserve unresolved references. Internal tip/decision dates and retrospective narrative dates cannot establish historical publication. Store public-signal and supporting-label availability separately with precision/bounds; do not assign a first date until the bounded trace is complete. Advanced Drainage's selected filing remains flagged as potentially already public, pending full source/linkage review. For financial documents, verify CIK, accession, form and filing date, then retain raw tag/taxonomy, value, unit, context/dimensions, period start/end, and the original versus revised submission. Check the six concept families and compatible prior periods; keep missingness reasons. Do not backfill later restated values, build model features or silently treat current download time as historical availability. Quarterly acquisition remains separate.

**Review and outputs.** Preserve all 20 positive and ten background slots. The five-event review subset remains CIKs `0001443818`, `0001335190`, `0001103982`, `0001116198` and `0000895642`; unavailable sources are unresolved review entries, not replaced cases. Obtain a separately identified independent reviewer and report agreement/disagreement only for reviewed, source-supported fields; same-agent re-extraction cannot close that gate. Human adjudication is required for unresolved interpretation disputes. This preparation does not dispatch a reviewer.

A new `reports/prospective_feasibility/recovery-<UTC-start>-<request-manifest-digest>/` must contain input binding, original/partial response bytes, dispatch/outcome records, source metadata, event and chronology ledgers, accession/concept coverage, review status, failure reasons and a feasibility report. Write its final manifest last; distinguish a completed report from complete collection or validated feasibility. Stop at access-gate failure, budget/deadline exhaustion or an unrecoverable scope/identity conflict. Validate integrity, issuer/sample coverage, timing, counter and no-overwrite behavior offline with fakes before acquisition. No successful acquisition automatically authorizes label changes, maturity selection, fitting, tuning, GPU or SHAP.

**Preparation validation.** The 48 prior-run artifacts and six sample artifacts verify; 50 request IDs/URLs are unique, every CIK is selected, the three probes lead the queue, and both oversized instances are explicitly excluded. Four prepared artifacts verify against their new completion manifest. Network requests and model fits during preparation: zero. The proposed runtime budget and new start/deadline await the user's explicit new-pass approval under the preceding Phase B stopping rule.

### Source-recovery collector implementation — 2026-10-01

The user authorized collector implementation and offline testing, then explicitly
reserved the live two-hour pass for themselves. The new
`scripts/recover_phase_b_sources.py` controller is prepared for user execution;
the old helper and expired collection remain unchanged. See the
[collector handoff](../audits/2026-10-01-source-recovery-collector.md) for commands,
enforced transport controls and output interpretation. Offline preparation and
tests issue no live requests. Exact frozen queue acquisition is implemented;
automatic linked-document admission, event adjudication, earlier-reference
tracing, financial fact extraction and independent review remain pending. A
completed acquisition report must not close those evidence gates.

### User acquisition and offline HTML correction — 2026-10-02

The user ran the frozen pass: 50 HTTP attempts, access gate passed, queue
exhausted, 47 complete HTTP 200 responses and three blocked redirects. The v1
validator misclassified all 30 filing indexes because their optional HTML end
tags were absent. The user's `next` authorized offline correction and saved-byte
revalidation. Parser v2 recovered all 30 without live requests, producing a
separate report with 47/50 content-usable documents. All 355 original artifact
hashes verified before and after; the old report was not rewritten. The three
redirects remain unresolved. All 41 scoped tests and lint/format checks passed.
See [collector audit](../audits/2026-10-01-source-recovery-collector.md) for the
report location. Event adjudication, chronology, financial fact identity and
independent review remain pending. No new acquisition window or model execution
was performed or authorized by this offline step.

### Saved-source extraction and annotation — 2026-10-02

The user's `start` authorized offline source extraction and initial annotation.
All 30 selected filing indexes and six acquired XBRL instances crosscheck their
sample identities. Raw facts retain exact values, periods, contexts, units,
taxonomy versions and original response hashes: 12,228 unit-bearing records,
12,155 finite numeric values and 73 nil facts. Three instances contain current
raw candidates for all six strict concept families; narrower tags and missing
concepts remain gaps. Six original orders supply observed AAER identifiers;
first-public-signal, label-availability and vendor-event-lineage fields remain
unresolved. ADS's March 2016 filing follows the saved August 2015 non-reliance
release and must not be assumed eligible for pre-disclosure prediction.
The [source extraction audit](../audits/2026-10-02-saved-source-extraction.md)
records provenance, mapping limitations and review outputs. All sample slots
are preserved. Independent adjudication is pending; the same-agent checks do
not close it. No new collection, feature construction or model execution was
performed by this offline step.

### Missing-source queue prioritized — 2026-10-02

The user explicitly selected **Prepare the missing-source queue first**.
The resulting [frozen queue audit](../audits/2026-10-02-missing-source-queue.md)
binds 16 exact requests: three saved redirect destinations, Hain's linked
underlying order and 12 within-cap XBRL instances from the original selected
accessions. Two quarantined issuers and both oversized instances remain
excluded; previously acquired documents are not queued again. Seven unresolved
earlier-disclosure references have no guessed executable URL. Eight scoped tests,
manifest/artifact/request-ID checks and parent-source hash checks passed.
This is offline preparation only: no new live window, access-protocol approval,
independent reviewer dispatch, model fitting or label changes. Existing
collectors require adaptation to the new manifest before user execution.

### Missing-source collector adapted — 2026-10-02

The user's `start` authorized offline collector adaptation and validation for
the 16-request manifest. The user retains live execution. The new wrapper's
access gate uses two PDF and one XBRL requests, limited to three dispatches and
105 seconds with no probe redirects. Afterward only exact queued same-CIK URLs
or official same-year/same-filename SEC litigation PDF prefix migrations can
be followed, at most three per document with separate attempt counting. The
120-attempt/two-hour ceiling and all transport/source limits remain. Old default
redirect behavior is preserved. All 43 scoped tests, input and source hash
checks, lint/format and whitespace checks passed. No live request or new
collection window began. See the
[collector audit](../audits/2026-10-02-missing-source-collector.md) and its linked
runtime/source-snapshot handoff. Independent review and prospective feasibility
remain pending; collection does not authorize labels, features or model fits.

### Additional-source offline extraction — 2026-10-02

The user-run queue is exhausted with all 16 documents acquired. Offline extraction
and same-agent review now cover 18 selected XBRL instances and 10 provisional
event slots. Source identity is verified; event eligibility, earliest-public dates
and point-in-time financial use are not. Sunrise Solar's allegations-only complaint
is excluded from primary positive support. The multi-registrant United filing is
checked against the selected issuer's consolidated context. Original artifacts
remain immutable; the corrected extraction and separate review bind their parents.
Fifteen scoped tests and direct XML checks passed. Independent adjudication and
prospective feasibility remain open. See [review audit](../audits/2026-10-02-additional-source-review.md).

### Disclosure chronology and eligibility source review — 2026-10-02

Offline same-agent review preserves all 20 provisional groups: six explicit
accounting/reporting findings candidates, three unresolved target-scope cases,
one allegations-only complaint outside primary positive support, eight without
acquired event documents and two quarantined. No final dates, labels or event IDs
were assigned. Hain's acquired order supports an accounting-controls findings
candidate despite no required restatement. ADS's selected filing is potentially
already public/revised; PPG's internal May 10 decision is not a publication date.
The follow-up ledger names missing original disclosures without guessing URLs.
All input completion hashes and cited source/text excerpts verify. The rubric and
user-accepted target are unchanged; no boundary decision for FCPA/acquirer or proxy
compensation cases is silently adopted. Independent adjudication remains pending.
See [review audit](../audits/2026-10-02-chronology-eligibility-review.md).

## WF-005 — Choose feature hypotheses and controlled model comparisons

Parent: WF-MAP-001. Label: `wayfinder:grilling`. Status: open. Assignee: unassigned. Blocked by: WF-002, WF-003, WF-004.

### Question

Which feature hypotheses and model families warrant the first controlled comparisons under the prospective contract? Consider issuer-relative language change, text representations, financial ratios and changes, and combined models against transparent baselines. Specify point-in-time eligibility, ablations, metric/selection rules, training-only preprocessing and fair comparison cohorts. Decide how existing retrospective M3 informs the work without treating it as prospective proof. Investigate options before selecting architectures; no formula, model family or performance threshold is preselected here.

## WF-006 — Set research resources and experiment stopping rules

Parent: WF-MAP-001. Label: `wayfinder:grilling`. Status: open. Assignee: unassigned. Blocked by: WF-003, WF-004, WF-005.

### Question

What time, hardware, data-access and complexity limits should bound each research stage, and what evidence warrants continuing, stopping or revising it? The ambition is strongest credible generalization, without an invented score target or an indefinite search. Set budget proposals after source and design feasibility; separate planning agreement, implementation authorization and user-owned training execution. Do not inherit the old M3 budget as authorization for this broader effort.
