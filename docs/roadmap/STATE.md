# Project state

Updated: 2026-09-28

## Current

**M1 exact LM source-identity repair completed for a separate retrospective candidate.** All five repair-plan tasks ran in order. The candidate passed independent source, value-preservation, chronology, quality and fingerprint checks. See [repair results](../audits/2026-09-27-lm-filing-repair.md).

Actual repository: `<path to this repository>`; the task workspace spelling `corperate` is a separate directory. Protocol/audit commits: `6b7be98`, `699dcaa`, `fa2cc38`, `b78fe13`. Repair commits: `e3a46fc`, `aa74d7a`, `0c55bb8`, `793c3dc`.

## Verified candidate evidence

- Run: `reports/lm_filing_repair/27571c3763cfdf4f04466ab37a81aa19da9f7b14c358e8b6130100fc0943b79f/`; completion manifest and all artifact hashes checked.
- 41,748 of 41,748 exact CIK/accession matches; zero unresolved targets, conflicting identities, date/form/CPR mismatches, missing CPR or zero-word sources.
- 358 URL-directory CIK differences are retained as warnings; no company identity was inferred from the URL directory or accession prefix.
- All 35 non-LM columns, rows, order, labels, dates, text and stable IDs unchanged. All original protected files retain their hashes.
- 21 eligible chronological folds; zero filing-year mismatch or temporal overlap; zero duplicate stable IDs, missing model features or infinite model features.
- 103 regression tests pass; Ruff lint/format, dependency, saved historical-demo and Git whitespace checks pass.
- Candidate SHA-256: `4ab8e12130e09dc8d0b6cb89c41e3ab62fd7879767caf63e55e9842f089b113d`.

## Boundaries and limits

Canonical development data and existing M1 reports remain unchanged. No candidate promotion, model fit, optimization, GPU job, SHAP, historical evaluation dataset read or new model result occurred. Existing historical artifacts remain nonconfirmatory.

Source availability is verified only at recorded filing-date resolution. Exact public time, historical processed-feature vintage and as-of label availability remain unverified. This supports retrospective recorded-case ranking, not historical deployment or independent future validation.

## Next action

Review and explicitly promote the completed candidate above, then separately approve and scope M2's dummy/logistic baseline skeleton before expansion to all frozen folds. No further repair implementation is pending. Modeling remains gated on candidate promotion and M2 approval; this state file grants neither.

The [repair plan](../superpowers/plans/2026-09-27-exact-lm-filing-match-repair.md) is executed. This status supersedes the planning-time "not rebuilt" statements in the roadmap/specification. Pre-existing resume, interview preparation, decision history and skills-lock files remain untouched.

## Previous canonical-reference evidence (2026-09-27)

The following results still describe the unchanged canonical file, not the candidate:

- Temporal audit: 41,748 development rows, 21 eligible folds, zero filing-year mismatch and zero temporal overlap.
- LM audit: 41,150 key matches; 598 unmatched; 39,248 matched source dates disagree with the target; 135,083 additional source rows share required lookup keys.
- Zero selected source dates later than the target does not establish exact filing identity. Source alignment and first-row ambiguity remain blockers.
- No duplicate stable filing IDs; 600 missing values per LM density feature; zero missing text-surface values or infinite features.
- Research scope frozen to retrospective recorded-case ranking; as-of label availability remains unverified.
- 47 synthetic regression tests pass in both the existing and clean pinned environments; lint/format and historical demo evidence checks pass. Clean dependency installation and pip check pass; the clean environment reproduces the exact saved audit digest.
