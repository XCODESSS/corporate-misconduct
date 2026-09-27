# Project state

Updated: 2026-09-27

## Current

M1 protocol and audit implementation completed; **modeling readiness blocked on LM source alignment**. The code is tested and audits ran on development inputs only. See [preflight evidence](../audits/2026-09-27-development-preflight.md).

Actual repository: `<path to this repository>`. The task workspace with spelling `corperate` is a separate directory. Protocol/audit commits: `6b7be98`, `699dcaa`, `fa2cc38`, `b78fe13`.

## Verified evidence

- Temporal audit: 41,748 development rows, 21 eligible folds, zero filing-year mismatch and zero temporal overlap.
- LM audit: 41,150 key matches; 598 unmatched; 39,248 matched source dates disagree with the target; 135,083 additional source rows share required lookup keys.
- Zero selected source dates later than the target does not establish exact filing identity. Source alignment and first-row ambiguity remain blockers.
- No duplicate stable filing IDs; 600 missing values per LM density feature; zero missing text-surface values or infinite features.
- Research scope frozen to retrospective recorded-case ranking; as-of label availability remains unverified.
- 47 synthetic regression tests pass in both the existing and clean pinned environments; lint/format and historical demo evidence checks pass. Clean dependency installation and pip check pass; the clean environment reproduces the exact saved audit digest.

## Boundaries

No model fit, optimization, GPU job, candidate review, SHAP, feature rebuild, historical evaluation dataset read, or new model result. Existing historical artifacts remain nonconfirmatory. Source data and model behavior were not modified. Data/report hashes are recorded in the machine audit.

## Next action

Prepare a scoped exact filing-level LM source-join/provenance repair plan. Establish source identifiers, deterministic duplicate/amendment handling, and availability semantics before rebuilding development features. Rerun M1 readiness checks after that repair; M2 remains unapproved.

No follow-on modeling or repair implementation is authorized by this state file. Pre-existing resume, interview preparation and skills-lock files remain untouched.
