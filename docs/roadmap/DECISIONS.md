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
