# Exact LM filing matches: repair specification

Date: 2026-09-27. This is the specification for the M1 repair, not a completed rebuild. It applies only to development data.

## Confirmed identifiers

The [LM field documentation](https://sraf.nd.edu/sec-edgar-data/lm_10x_summaries/) defines `ACC_NUM` as a submission identifier, `CIK` as the filer identifier, `FILING_DATE` as the form's filing date, `FORM_TYPE` as its form, and optional `CPR` as the reporting-period end. The summaries describe cleaned filings; do not relabel their counts as MD&A-only counts.

The [SEC archive documentation](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) shows both dashed accession filenames and compact accession directories. Its accession prefix can belong to a filing agent. The [SEC glossary](https://www.sec.gov/submit-filings/filer-support-resources/edgar-glossary) also distinguishes a submission identifier from acceptance. Use the target row's CIK, not the accession prefix or URL directory, as the company check.

Observed local formats: `ACC_NUM` is a dashed 10-2-6 string; source dates are YYYYMMDD; target filing dates are DD-MM-YYYY; target reporting dates are timestamps. All target URLs are SEC archive URLs and contain one distinct accession. Read identifiers as strings; never pass an accession through floating point.

## Read-only inspection results

The source and development SHA-256 hashes still equal the M1 reference hashes. The inspection projected development metadata and streamed the LM CSV; it wrote no features or new model results.

| Check | Observed |
| --- | --- |
| Development rows and distinct target accessions | 41,748 each |
| Missing or unparseable target accessions | 0 |
| LM rows sharing any target accession | 43,001 |
| LM rows in duplicate-accession groups before checking CIK | 2,025 |
| LM rows matching target CIK plus accession | 41,748 |
| Duplicate CIK/accession source keys in the target subset | 0 |
| Missing CIK/accession matches | 0 |
| Filing-date / form / present CPR mismatches | 0 / 0 / 0 |
| Missing or invalid CPR in these matches | 0 |
| Selected source date later than target | 0 |
| Zero source word counts in these matches | 0 |
| URL directory CIK differs from target CIK | 358 |

Target forms: 39,539 `10-K`, 2,105 `10-K405`, and 104 `10-KT`. These are different forms, not aliases. Local source data also contains amendment spelling `10-K-A`; normalize only the amendment separator to `10-K/A`. Never remove the amendment marker or turn `10-K405` into `10-K`.

The 358 directory differences are an observed metadata difference, not a reason to replace the target CIK. All those targets still have an exact LM CIK/accession match. Accession-only duplicates may refer to different source CIKs; they must not create a many-to-many join.

These counts establish that the proposed key is feasible on the current inputs. They are not the results of the future matcher tests or rebuilt-feature audit.

## Matching rules

1. Extract the accession only from the path of an HTTP(S) SEC archive URL. Ignore query/fragment text. Accept dashed or compact accessions, preserve leading zeros, and require one unique accession across path occurrences. Conflicting directory/filename accessions are invalid.
2. The lookup key is `(normalized target CIK, normalized accession)`. Preserve the existing stable filing ID and row order; add the accession as a new audit field. No company/year, nearest-date, reporting-period or first-row fallback is allowed.
3. For each key, normalize source identity metadata, form spelling and the eight LM counts. Identical relevant records may be collapsed, retaining their 1-based CSV data-record numbers and duplicate count. Differences in date, form, CPR or any consumed count mean `conflicting_source_rows`; attach nothing. Differences only in unused vendor columns are retained in raw-row hashes and reported, not used to choose counts.
4. Require the source filing date to equal the target filing date and also check it is not later. Require exact normalized form equality. If CPR exists, require it to agree with target reporting_date; missing CPR is an explicit warning, not a reason to guess another record. Invalid CPR is rejected.
5. Amendments have their own accessions. A target amendment can match only its own accession and amended form. Never substitute a later amendment for an original, or an original for an amendment.
6. Invalid target identity, missing source, CIK mismatch, source conflict, date/form/CPR mismatch or invalid counts produce an explicit status and missing LM counts/densities. Preserve the target row and its other fields. Zero word count is reported separately; its density values stay missing. Never carry old LM values into an unresolved row.
7. Count values must be finite nonnegative integers. Do not invent constraints linking different dictionary categories. Zero N_Words is not a valid denominator.

## What the availability check can and cannot establish

For this retrospective daily study, require the exact accession, CIK, form and filing date checks, and record `availability_basis=filing_date_only`. This verifies the recorded filing-date condition; it is not proof of an exact public-release time. Keep `public_time_verified=false` and `historical_feature_vintage_verified=false`.

SEC documentation describes dissemination timing and later corrections to archive records. Do not invent midnight acceptance times or equate an accession number with public availability. Exact intraday availability would require separately sourced dissemination/acceptance evidence with documented timestamp semantics and corrections. That work is outside this repair.

The [LM dictionary page](https://sraf.nd.edu/loughranmcdonald-master-dictionary/) documents version changes and dates when words entered or left categories. The 1993-2025 summary file does not prove that its dictionary, counts or processing pipeline existed at each historical filing date. This repair can support a retrospective fixed-dictionary analysis; it cannot establish a historically deployable feature pipeline. Label availability remains separately unresolved under the existing protocol.

If the intended claim requires the processed LM feature itself to have existed at the target date, stop: historical dictionary/source snapshots or point-in-time recomputation need a separate plan. Do not mark that requirement satisfied by a successful date join.

## Preserve the reference and write a candidate

Keep these files untouched:

- `data/processed/features/trainval_features.parquet` — SHA-256 `758fc97606c9e012a7c1d57dd88639afac5b153af0ad45b1145cbe5af44e4038`.
- `data/raw/lm/Loughran-McDonald_10X_Summaries_1993-2025.csv` — SHA-256 `a3e847b450a2842fd7ee4e1f24025256f68721d32052879d51cb5e1bdd92878f`.
- Existing `reports/development_protocol/` outputs, including report digest `927ee9851b126463e79aee6a486ff6d5776a350f7b16891cd0358bbd3ce03e11`.
- Existing research protocol and the historical 2019-2022 data/artifacts.

Create a content-addressed repair run directory beneath `reports/lm_filing_repair/`. First write a reference manifest and match ledger. Rebuild only into that run directory as `trainval_features.parquet`, with separate summary/comparison/complete manifests. Do not overwrite canonical data, original reports, or model configuration.

The rebuild starts from the current feature file, replaces only the eight LM counts and seven densities, and adds match metadata. Reuse the existing text-surface values; do not reparse MD&A or rerun label ingestion. Preserve every other value, label, timestamp, row and its order. Work in Arrow batches so the full MD&A column need not be loaded into memory.

After rebuilding, independently recompute matches from the frozen source, compare all attached values, rerun the temporal and quality checks on the candidate, and verify reference hashes did not change. A successful report permits review of the candidate, not automatic promotion or training. With the current frozen inputs, expect all 41,748 keys to resolve; any unresolved target blocks completion until explained.

## Done when

The matcher tests cover duplicates, conflicts, amendments, malformed identifiers and late source dates. The versioned candidate has no identity/date/form mismatch among attached rows, no unexpected row changes, no undocumented availability claim, and no change to the reference hashes. The independent audit, test suite and lint pass. Only then record the repair complete for retrospective use and propose a separate candidate promotion/M2 step.
