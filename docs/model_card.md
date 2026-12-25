# Model Card: Corporate Misconduct Warning

## Status

This is a research ranking project, not a production fraud score. Trial 196's reported development Recall@5% of 26.22% is invalidated because reporting-year folds admitted later filings into training.

The already-observed 2019-2022 result—Recall@5% 12.07% (7 of 58), Precision@5% 0.96%, and Brier skill -0.0201—is historical and nonconfirmatory. It belongs to the invalidated selection pipeline and is permanently closed to reruns.

## Corrected baseline results

M1 and the user-run M2 evaluation are complete. Across 21 chronological years (1998–2018), logistic macro Recall@5% is 9.71%, Precision@5% 6.48%, average precision 0.05370 and ROC-AUC 0.57361. Random-review expected macro recall is 5.03%. Across yearly queues, 107 of 1,064 positive filings are captured in 2,015 reviewed filings.

Macro Brier skill is -0.01369, so logistic fails the positive-mean-Brier eligibility gate; no final model is selected. Ranking is weak in 2014–2016 and the 2015/2016 queues capture zero positives. That weakness came from a calibration step that reversed the ranking in 1999 and 2014–2016; with ranking fixed, Recall@5% would be about 11.9% ([details](experiment_log.md#2026-12-25--six-v2-runs-repeated-with-the-ranking-fixed-d-016)). The recorded results are unchanged. Lower ECE does not establish reliable probabilities. Evidence is retrospective and development-only. [Verified results and limitations](experiment_log.md#2026-09-28--corrected-baselines-completed-and-reviewed).

## Intended use

The project tests whether filing language can help a human analyst prioritize a fixed 5% review queue. It must not drive enforcement, compliance, investment, or automated company-level decisions.

## Corrected evaluation contract

- `filing_date` alone determines temporal membership.
- `reporting_year` is separate metadata and cannot determine folds.
- Every fold must satisfy `max(training filing_date) < min(test filing_date)`.
- Recall@5% is primary; Precision@5% is reported alongside it.
- Positive mean Brier skill is required; mean PR-AUC breaks ties.
- Classification metrics use a fixed 0.50 threshold.
- New artifacts are bound to development-data and configuration hashes.
- `no_eligible_candidate` is a valid result and produces no model or SHAP artifact.

## Label limitations

Recorded misconduct labels arrive late. The historical audit observed a median delay of 1,236.5 days, with 39 of 58 final-period positives appearing after 2022. AAER `dateTime` is treated only as a source-record timestamp, not an enforcement or publication date.

## Portable demonstration

The demo reads tracked historical evidence and never trains, tunes, scores, or opens the historical final set:

```powershell
.\demo\open_demo.ps1
python demo\generate_xgboost_demo.py --check
```

Evidence:

- [historical evidence](../demo/artifacts/historical_evidence.json)
- [historical SHAP importance](../demo/artifacts/shap_importance.csv)
- [temporal validation audit](audits/2026-08-17-temporal-validation-audit.md)

## Next permitted step

Prepare the bounded M3 comparison in the [existing roadmap](roadmap/ROADMAP.md). No new fitting, tuning, GPU work or SHAP is authorized. Preserve the completed M2 artifacts as the baseline reference and the original development data as a canonical reference. Exact filing alignment is repaired; as-of labels, intraday availability and historical feature vintage remain unverified. The historical 2019–2022 period remains permanently closed.
