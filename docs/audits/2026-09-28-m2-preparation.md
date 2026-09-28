# M2 promotion and preparation checks

Date: 2026-09-28. Scope: implementation and no-fit preflight only.

The checked LM candidate is registered by [development_input.json](../../configs/development_input.json). Its canonical reference was not overwritten. Promotion commit: `07e7be2`; M2 code/contract commit: `ec69ee2`.

The candidate SHA-256 remains `4ab8e12130e09dc8d0b6cb89c41e3ab62fd7879767caf63e55e9842f089b113d`; original inputs and repair completion hashes were verified during promotion and preflight. The [repair report](2026-09-27-lm-filing-repair.md) remains the source of repair evidence.

## Observed checks

| Check | Result |
| --- | --- |
| Real-data preflight | ready_for_user_run; zero model fits |
| Rows / ordered model features | 41,748 / 23 |
| Skeleton year | 1998 |
| Eligible full-run folds | 21; 1998 through 2018 |
| Scope digest | `db28958f9b2feeac41029fc52456c23a5a13cd5037dd055b09f0b52add33a219` |
| Full regression suite | 126 passed in 14.23 seconds |
| Ruff lint and formatting | Passed; 73 files formatted |
| Pinned environment dependency check | No broken requirements |
| Git whitespace check | Passed |
| Real M2 output directory | Absent; no model results generated |

The one test warning is the existing deliberately invalid-date parser warning. M2 tests replace fitting with fixed synthetic scores/recording fakes and prohibit real estimator, scaler and calibrator fitting. They verify promotion/input drift, queue/tie arithmetic, issuer-history resampling, default no-fit CLI, incomplete/incompatible skeleton refusal, paired OOF metadata, immutable artifacts, failure handling and timeout termination. Real model convergence and end-to-end multiprocessing execution with trained estimators remain for the user to verify.

The pinned Python environment from M1 was reused; no packages were installed. The agent executed `scripts/run_m2_baselines.py preflight` only. The [run guide](../m2_baselines.md) contains the user's skeleton/full commands and budget semantics.

## Remaining work and interpretation

The user runs and reviews the 1998 skeleton before running the full frozen schedule. M2 is not complete until actual outputs pass and are reviewed. No predictive performance, calibration improvement, runtime estimate, model selection or future-validation result is asserted here.

Source availability remains filing-date-only. Historical dictionary/feature vintage, intraday public availability and as-of label timing remain unverified. The analysis is retrospective recorded-case ranking. Historical 2019-2022 evaluation stays closed.
