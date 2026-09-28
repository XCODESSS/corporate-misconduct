# Development data checks — 27 September 2026

The M1 code is finished, and all 47 tests pass. The data checks found a problem that needs to be resolved before training: **39,248 matched LM source records have a different filing date from the target filing.** The lookup also has multiple source records for the same company/year key.

The chronological split passes its checks. The remaining problem is how LM features are matched to filings. M1 is therefore not ready for the next training step.

No models were trained. No tuning, SHAP analysis, feature rebuild, or historical-test data access took place.

## What was built

The changes add a written research protocol and read-only checks for development data, fold boundaries, missing features, filing IDs, and LM source matching. The checks save a JSON report with SHA-256 hashes of the inputs, feature order, protocol, and relevant code. If an input changes while the check is running, the report is rejected.

The research question is limited to ranking filings linked to eventually recorded misconduct cases. The current data does not establish when each label became available, so these results cannot support a claim that the model could have predicted misconduct using only labels known at the time.

## What the data checks found

Here, a positive means a filing with a recorded misconduct label. It does not mean that this check independently verified misconduct.

| Check | Result |
| --- | --- |
| Development rows | 41,748 |
| Rows with a positive label | 1,110 |
| Eligible chronological validation folds | 21 |
| Stored filing-year mismatches | 0 |
| Training/validation date overlaps | 0 |
| Rows with duplicate stable filing IDs | 0 |
| Rows whose company appears more than once | 41,482 |
| Amendment rows | 0 |
| Rows marked as missing text | 0 |
| Rows matched to an LM company/year key | 41,150 |
| Rows without an LM key match | 598 |
| Matched LM source date equals the target filing date | 1,902 |
| Matched LM source date differs from the target filing date | 39,248 |
| Selected LM source date is later than the target filing date | 0 |
| Additional LM source rows sharing the required lookup keys | 135,083 |
| Invalid LM source filing dates | 0 |
| Missing values in each LM density feature | 600 |
| Missing text-surface feature values | 0 |
| Infinite feature values | 0 |
| Fit/calibration partitions in the 21 eligible folds | All are nonempty and contain both classes |

The 135,083 count refers to additional source rows, not distinct lookup keys or development rows. The 600 missing values in each LM density feature come from 598 missing `N_Words` values and two zero word counts. This was checked using only the relevant development columns.

The repeated-company rows matter when estimating uncertainty: filings from the same company should not be treated as independent observations. The absence of missing-text flags does not prove that every MD&A section was extracted correctly.

## Why the LM matching needs work

The current lookup takes the first LM source row for each company and source filing year. It then attaches that row to a development record using the company's reporting year.

That key does not identify a specific filing. When several source records share it, their order determines which record gets selected. The large number of source/target date differences means we need to check whether the features belong to the intended filings.

None of the selected source dates is later than its target date. That is useful, but it does not prove that the correct source filing was selected. Even matching dates are not enough to verify filing identity. These findings also do not, by themselves, prove future-data leakage or misconduct.

The JSON report records two issues:

- `source_filing_alignment_requires_review`
- `ambiguous_lm_source_keys`

The audit reports these issues without changing the join or rebuilding features.

## Years excluded from validation

| Year | Rows | Positive labels | Reason excluded |
| --- | --- | --- | --- |
| 1994 | 172 | 1 | No earlier training rows |
| 1995 | 205 | 5 | Fewer than 30 positives |
| 1996 | 491 | 14 | Fewer than 30 positives |
| 1997 | 783 | 26 | Fewer than 30 positives |

The 1995 calibration split also has an empty partition, but that year is already excluded. All 21 eligible folds have nonempty fit/calibration partitions with both classes. These are checks of the partitions; no calibration model was fitted.

The minimum-30-positive rule means the reported validation results would cover years with more recorded cases. That limitation needs to remain visible in later model reports.

## What was checked in the code

**Labels.** `ingest_labels.py` drops `dateTime`. `merge_labels.py` assigns labels from overlaps between reporting/fiscal periods and recorded misconduct periods. Neither establishes when a label became available for training. The [label notes](2026-09-27-development-label-lineage.md) explain why the current study is retrospective.

**Text features.** `text_surface_features.py` calculates length, lexical, and readability measures separately for each record using fixed rules. It does not fit on the whole corpus. This review did not verify every underlying MD&A extraction.

**LM features.** `lm_features.py` uses the first company/source-filing-year match and attaches it through company/reporting-year. The source filing needs to be identified more precisely before training.

**Missing values.** The model input code replaces missing feature values with a fixed zero. This is not an imputation rule learned from the full dataset. However, the missing source matches and zero word counts still need to be reported. No imputation behavior was changed.

**Scaling.** `logistic_regression.py` keeps `StandardScaler` inside the estimator `Pipeline`. It must be fitted only within the relevant training partition, including during calibration in M2.

**Calibration.** `calibration.py` splits training data by whole years. It fits the probability mapping on the later training partition, then refits the base estimator on all outer-training data. An empty partition raises an error; a single-class partition falls back to an uncalibrated estimator. None of these fit methods ran during this work.

**Filing IDs.** No duplicate composite IDs or amendments were found. The IDs combine CIK, dates, and filing type; they have not been independently checked against SEC accession numbers.

## Tests and reproducibility

All checks below completed on 27 September 2026.

| Check | Result |
| --- | --- |
| Full test suite in the clean environment | 47 passed in 20.39 seconds |
| Full test suite in the existing environment | 47 passed in 34.14 seconds |
| Ruff lint | Passed |
| Ruff formatting | 61 files already formatted |
| Static demo check | Saved historical evidence validated |
| Chronological data audit | Passed: 41,748 rows, 21 folds, zero year mismatches or overlap |
| New development audit | Saved the report with the two LM matching issues; the CLI returns exit code 2 for these findings |
| Audit repeated in the clean environment | Exact match to the saved report's SHA-256 digest; existing output was not overwritten |
| Changed-input, digest, and overwrite-protection tests | Passed as part of the test suite |
| Local documentation links and `git diff --check` | Passed |
| Dependency check | `pip check` found no broken requirements |

The clean test run produced one parsing warning from the deliberately invalid-date test. No estimator fitting occurred in either test run.

The initial data audits used the existing Python environment. The full development report was then reproduced in a fresh environment with the pinned dependencies. The same report digest was produced in both environments.

Commands used for the checks:

```powershell
python -m pytest tests -q -p no:cacheprovider --basetemp <unique temporary directory>
python -m ruff check --no-cache src tests configs scripts/audit_development_protocol.py
python -m ruff format --check --no-cache src tests configs scripts/audit_development_protocol.py
python demo/generate_xgboost_demo.py --check
python scripts/audit_temporal_folds.py --input data/processed/features/trainval_features.parquet
python scripts/audit_development_protocol.py
```

For the clean test, lint, and demo runs, `python` was the fresh environment's interpreter. The clean report comparison called `build_report(ROOT)` directly so it could compare the digest without overwriting the saved JSON.

The `py` launcher was unavailable, so the verified Python 3.12 executable was used to create the environment. The old default pytest temporary directory was inaccessible; new, uniquely named temporary directories resolved that issue without deleting the old one.

## Saved files and versions

- Audit code commit: `b78fe13`.
- Research protocol commit: `6b7be98`.
- JSON report: `reports/development_protocol/927ee9851b126463e79aee6a486ff6d5776a350f7b16891cd0358bbd3ce03e11.json`.
- Report SHA-256: `927ee9851b126463e79aee6a486ff6d5776a350f7b16891cd0358bbd3ce03e11`.
- Full package list: `reports/development_protocol/environment-freeze.txt`.
- Package-list SHA-256: `d55600c496a5fcf3957af3c4ade9a7ec96ca8c5ceeba3a538cea279822d79556`.

The JSON and package list are local files excluded from Git. The report contains hashes for the development input, LM source, ordered feature list, protocol, and relevant code. It does not contain raw filing text or company predictions.

The clean environment is at:

```text
<temporary environment>
```

It uses Python 3.12.6, pandas 2.3.3, NumPy 2.4.6, PyArrow 20.0.0, scikit-learn 1.9.0, pytest 9.0.2, and Ruff 0.11.0. Installation from `requirements-dev.txt` succeeded. The temporary environment was kept for reuse; global packages were not changed.

The work followed the saved plan directly because its optional execution skills were unavailable. Label research stopped once the available evidence supported the limited retrospective research question. It did not reconstruct label publication dates.

## What needs to happen next

Write a focused repair plan for matching each development filing to the correct LM source record. It should define the source identifiers, how multiple records and amendments are handled, and how to check that the source was available by the target filing date.

Confirm what those identifiers mean before rebuilding development features. Keep the current data and reports as a reference, then rerun these checks after the repair.

No source-join repair was made in M1. Training remains a separate step, and the historical 2019-2022 test period stays closed.
