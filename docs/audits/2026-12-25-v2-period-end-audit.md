# Year-end date check for the v2 development data

Date: 2026-12-25. Read-only: no dataset, label or model run was changed.

## Question

`filing_delay_log_days` is the filing date minus the recorded year-end (`reporting_date`). Is that year-end right? The Loughran-McDonald date cannot answer this, because rows were kept only when the two agreed (41,739 of 41,739).

## Method

`python scripts/audit_v2_period_ends.py` compares each recorded date with the year-end dates written in the MD&A and with the fiscal-year-end field in the filing header. Dates within 10 days count as equal. Row-level output is in `reports/v2_period_end_audit/`, which is not in Git.

## Result

| Status | Rows | Share |
| --- | ---: | ---: |
| Agrees with a stated year-end | 35,531 | 85.1% |
| Recorded date is mentioned in the text | 5,410 | 13.0% |
| Text gives no usable date | 519 | 1.2% |
| Suspected wrong | 58 | 0.1% |
| Recorded date contradicted by the text | 221 | 0.5% |

Of the 221 contradicted rows:

- 191 are recorded too late and 30 too early. In 104, the recorded year-end is simply the filing date, giving a delay of zero.
- 5 are fraud rows. None would fall outside its matched fraud period if the date were corrected.
- 27 would move to a different delay band (120 days or less, 121–365, over 365).

Among the 75 filings frozen for D-015 check 2, one is contradicted (D015-27, Hollinger) and one is suspected (D015-01).

## Manual check

I read the text for 30 of the 221 rows, chosen at random (seed 7). The recorded date was wrong in all 30. The suggested replacement was wrong in one (Alico: it picked the prior year). A second sample showed the same fault for Moog. The check therefore finds wrong dates but must not be used to correct them automatically. Rows with other statuses were not sampled, so the 0.5% is a count of clear contradictions, not a full error rate.

## Consequence

Bad dates are rare, but they matter most to the delay feature, where 157 of the 190 rows with a recorded delay of 10 days or less are contradicted. The D-016 runs use the data as recorded. Correcting dates would change the dataset and needs its own decision.
