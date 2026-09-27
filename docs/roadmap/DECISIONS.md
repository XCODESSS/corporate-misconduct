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
