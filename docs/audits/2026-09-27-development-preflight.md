# Development preflight — 2026-09-27

## Disposition

**M1 blocked; source-alignment repair/design required.** The diagnostic implementation is complete. This is not a model experiment or an approval to train. Filing chronology passes, but source-to-filing feature alignment is unresolved.

## Evidence identity

- Audit code commit: `b78fe13` (following protocol commit `6b7be98`).
- Machine report: `reports/development_protocol/927ee9851b126463e79aee6a486ff6d5776a350f7b16891cd0358bbd3ce03e11.json` (ignored local output).
- Content digest: `927ee9851b126463e79aee6a486ff6d5776a350f7b16891cd0358bbd3ce03e11`.
- The report records individual development input, LM source, ordered features, protocol and code hashes, and rejects inputs changing during the audit. No raw filing text or company predictions are included.

## Observed results

| Check | Result |
| --- | --- |
| Development records / positives | 41,748 / 1,110 |
| Temporal audit | 21 eligible folds; zero year mismatch or overlap |
| Duplicate stable filing IDs | 0 rows |
| Repeated-issuer rows | 41,482; dependence must be retained in uncertainty analysis |
| Amendment / missing-text indicator rows | 0 / 0; this does not verify text extraction completeness |
| LM key coverage | 41,150 matched; 598 unmatched |
| Selected LM source date agrees with target | 1,902 rows |
| Selected LM source date differs from target | 39,248 rows; unresolved filing alignment |
| Selected LM source later than target | 0 rows under the current first-key lookup; this is not exact filing provenance |
| Additional source rows sharing required LM keys | 135,083; not 135,083 distinct keys or development rows |
| Invalid source filing dates | 0 |
| Missing values per LM density feature | 600 (598 missing N_Words plus 2 zero N_Words, verified by projected development columns) |
| Missing text-surface features / infinite feature values | 0 / 0 |
| Calibration partitions in the 21 eligible folds | All have nonempty, two-class fit/calibration partitions |

The new audit records `source_filing_alignment_requires_review` and `ambiguous_lm_source_keys`. A matching company/year does not identify a particular filing, and date equality alone is not proof of identity. Disagreements establish a material unresolved source-alignment issue; they do not by themselves prove future-data leakage or misconduct.

Excluded validation years are preserved: 1994 (172 rows, 1 positive, no earlier training rows), 1995 (205/5), 1996 (491/14), and 1997 (783/26). The latter three fail the minimum-30-positive rule. The 1995 calibration inventory is empty-partition; it is already excluded. Exclusion can bias reported coverage toward years with more recorded positives.

## Manual provenance review

- Labels: ingest_labels.py drops dateTime; merge_labels.py uses reporting/fiscal-period overlap. Retrospective scope only, per [label lineage](2026-09-27-development-label-lineage.md).
- Text features: text_surface_features.py calculates per-record lexical/size/readability measures with fixed rules; no corpus fit. The audit checks metadata and missingness, not the correctness of every underlying MD&A extraction.
- LM features: lm_features.py selects the first source row for company/source-filing-year, then attaches using company/reporting-year. Source row order and ambiguous keys affect which filing is selected. Exact source identity must be established before modeling readiness.
- Missingness: current model adapters fill missing features with fixed zero. This is not a learned global transformation; the source-coverage and zero-word-count limitation must be disclosed. No imputation change was made.
- Scaling: logistic_regression.py keeps StandardScaler in its estimator Pipeline; fits belong inside each training partition. The M2 protocol requires the same partition discipline for chronological calibration.
- Calibration: calibration.py splits on whole training years, trains its mapper on the later training partition and refits the base estimator on outer training data. Empty splits raise; single-class partitions use an uncalibrated fallback. None of these fit methods was executed.
- Identity: no duplicate composite IDs or amendments were observed. Composite CIK/date/type identifiers are not independent SEC accession verification.

## Next action

Plan an exact filing-level LM join with source identifiers, deterministic handling of multiple/amended filings, explicit availability constraints, and a development-only migration/audit. Preserve existing evidence and inspect source identity semantics before rebuilding. Do not initiate training, reopen 2019-2022, or change the join within this M1 implementation.

## Validation and reproducibility

All required checks completed on 2026-09-27. Clean environment: `<temporary environment>`. Python 3.12.6; pandas 2.3.3, NumPy 2.4.6, PyArrow 20.0.0, scikit-learn 1.9.0, pytest 9.0.2, Ruff 0.11.0. Full pinned requirements-dev.txt installation succeeded, and `pip check` reported no broken requirements.

The initial `py` launcher was unavailable; the verified Python 3.12 executable created the environment instead. An old default pytest temporary directory was inaccessible; unique new temporary directories were used, without deleting the old directory. Both issues were resolved.

| Command/check | Observed result |
| --- | --- |
| `python -m pytest tests -q -p no:cacheprovider --basetemp <unique temporary directory>` | 47 passed in 20.39 seconds in clean environment; one expected invalid-date-fixture parsing warning |
| `python -m ruff check --no-cache src tests configs scripts/audit_development_protocol.py` | Pass |
| `python -m ruff format --check --no-cache src tests configs scripts/audit_development_protocol.py` | 61 files already formatted |
| `python demo/generate_xgboost_demo.py --check` | Versioned historical evidence validated |
| `python scripts/audit_temporal_folds.py --input data/processed/features/trainval_features.parquet` | Pass; 41,748 rows, 21 folds, zero mismatches/overlap |
| `python scripts/audit_development_protocol.py` | Fingerprinted report generated with source-alignment and ambiguous-key blockers; CLI maps findings to exit 2 |
| Clean-environment `build_report(ROOT)` digest comparison | Exact match to saved `927ee985...ce03e11` report; existing output not overwritten |
| Changed-input/digest/immutable-output tests | Pass as part of the regression suite |
| Documentation local-link checks and `git diff --check` | Pass |

In the command table, `python` denotes the clean environment interpreter for its regression/lint/demo checks. The initial live audits ran with the existing Python 3.12 environment; the full development evidence was then independently reproduced with the pinned clean environment. The existing-environment suite also passed all 47 tests (34.14 seconds). No estimator fitting occurred in either suite.

Full clean-environment package versions are retained locally in `reports/development_protocol/environment-freeze.txt`; SHA-256: `d55600c496a5fcf3957af3c4ade9a7ec96ca8c5ceeba3a538cea279822d79556`. Temporary environment retained for reuse; no global packages were changed.

The implementation uses the plan's code interfaces and approved scope. Execution used a direct inline workflow because the optional named execution skills were unavailable. The label research stopped at the supported retrospective scope decision; it did not claim to reconstruct publication dates. No source-join repair was attempted.
