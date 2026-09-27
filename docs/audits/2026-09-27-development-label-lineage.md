# Development label lineage

The present target is retrospective ranking of filings linked to eventually
recorded misconduct periods. It is not verified as-of-label prediction.

Raw AAER dateTime is a source-record timestamp with unverified publication
semantics. The current ingestion output drops that field. Development labels
are assigned by reporting/fiscal-period overlap with misconduct periods.
Actual filing-date folds do not establish historical training-label availability.
Unlabeled filings are not verified clean companies.

Prospective claims are blocked until authoritative availability semantics and
a source-to-development-row linkage support an as-of training policy.

## Evidence inspected 2026-09-27

- `src/ingestion/ingest_labels.py:44-105,234`: raw schema names dateTime, but the persisted output retains cik, fraud_start, fraud_end, certainty_start, certainty_end only.
- `src/ingestion/merge_labels.py:295-330`: reporting-date or fiscal-year-end overlap assigns the positive label; the first matching period supplies recorded period metadata. No availability cutoff is applied.
- Development parquet schema inspected locally contains matched_fraud_start/end, certainty fields and filing/reporting dates; no label-publication date. No labeled historical-test rows were read.
- `docs/methodology.md` and `src/evaluation/label_maturity.py` explicitly leave dateTime publication semantics unverified. The latter targets the historical test and was not executed.

Local evidence is sufficient to select the roadmap's conservative retrospective scope. No claim of authoritative publication-date research or reconstructed historical labels is made. The bounded source-research spike stops here because the immediate scope decision is supported; prospective reconstruction remains a separate design requiring source documentation and linkage.
