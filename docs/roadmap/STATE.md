# Project state

Updated: 2026-12-25

## Current

**M1 and M2 are complete retrospective benchmarks. The immediate priority is Wayfinder planning for prospective early warning, using filing text and additional point-in-time public data.** The user selected the strongest defensible model without an invented performance target and required reliable public-disclosure timing before any early-warning claim. M3 remains an intermediate retrospective option. No model execution or data/label rebuild is authorized by this planning update. The decision map lives in [ROADMAP.md](ROADMAP.md#wayfinder-map-strongest-defensible-prospective-early-warning-model), its local child tickets in [DECISIONS.md](DECISIONS.md#d-011--prospective-early-warning-and-broader-public-data-research), and existing results in [the experiment log](../experiment_log.md#2026-09-28--corrected-baselines-completed-and-reviewed).

## Verified evidence

- M1: 41,748/41,748 exact CIK/accession matches; 35 non-LM columns and row order preserved. Original reference hashes remain unchanged. Candidate promoted through `configs/development_input.json`.
- Repair run: `27571c3763cfdf4f04466ab37a81aa19da9f7b14c358e8b6130100fc0943b79f`. Candidate SHA-256: `4ab8e12130e09dc8d0b6cb89c41e3ab62fd7879767caf63e55e9842f089b113d`. [Repair evidence](FINDINGS.md#2026-09-28--completed-exact-lm-repair-evidence).
- M2 skeleton: `19d13843864c13ac716bfe1371211244a0847c68ce0ab08c94037554b51e3a8d`.
- M2 full run: `13514a6cd4362256317b9e4d86185e6433490ce8cb2ec8080491d785bb0234ed`. 21 folds, 1998–2018; 40,097 evaluated filings, 1,064 positives; completion hashes and prediction/metric arithmetic verified.
- Logistic macro Recall@5% 9.71%, versus random expectation 5.03% and observed dummy 2.92%; macro AP 0.05370; ROC-AUC 0.57361; Brier skill -0.01369. M2 is complete, but logistic fails the positive-mean-Brier eligibility gate.
- The recorded 2014–2016 weakness, including zero recall in 2015 and 2016, came from reversed calibration, not from the features. No final model selected.
- Preparation: 126 no-fit tests passed; dependencies, scoped lint/format and report-directory write checks passed. Model execution was performed only by the user.

## Documentation and provenance

The existing methodology now contains the baseline workflow; existing findings retain M1 repair evidence. Redundant M1/M2 plans and standalone handoff reports were removed. The frozen M1 protocol, filing-match specification, foundational audits, datasets, code and result manifests are retained because they are source/provenance records, not duplicate milestone plans.

Relocating the fingerprinted M2 guide changes the current scope. Completed outputs still verify against their own completion manifests; their original scope digest remains `db28958f9b2feeac41029fc52456c23a5a13cd5037dd055b09f0b52add33a219`. Do not rewrite old hashes or reuse the old skeleton for a new scope. No rerun is needed to retain these verified results.

## Consolidation validation

All 126 tests passed after relocating the fingerprint reference (60.25 seconds; one expected invalid-date warning). Scoped Ruff lint and formatting passed for 78 files; Git whitespace and local documentation-link checks passed. Both completed M2 runs still pass their artifact hashes, and input, policy, folds and recorded environment match the current preflight. No new milestone file or model output was created.

## Next action and limits

**Ranking defect fixed and six v2 runs repeated (2026-12-25): read this first.** Calibration had reversed some rankings. Under the corrected contract, run B finds 18.9% of frauds in the top-5% queue against 10.5% for the older features (+8.4 pts, +4.1 to +12.7). Filing delay carries most of that gain, and D-015 check 1 is inconclusive. The post-2007 reversal is withdrawn. M2 had the same defect in 1999 and 2014–2016; its frozen results stay as recorded. See the [experiment log](../experiment_log.md#2026-12-25--six-v2-runs-repeated-with-the-ranking-fixed-d-016) and [D-016](DECISIONS.md#d-016--rank-by-the-uncalibrated-score-and-repeat-the-v2-runs).

**Year-end dates checked (2026-12-25).** 221 of 41,739 recorded year-ends (0.5%) contradict the filing's own text; no data was changed. See the [audit](../audits/2026-12-25-v2-period-end-audit.md).

**D-015 check 2 is open.** The 75 cases are frozen and read offline ([audit note](../audits/2026-12-25-d015-offline-first-pass.md)); a verdict needs the original SEC announcements. Collection needs the user's approval and launch ([plan](../audits/2026-12-25-d015-retrieval-plan.md)).

**Filing-delay follow-ups completed (2026-12-25), superseded by the repeat runs above.** The original v1 figures are in the [experiment log](../experiment_log.md#2026-12-25--filing-delay-follow-ups-b_no_delay-and-b_no_late-completed).

**v2 baselines completed (2026-12-12).** Run B (all 38 v2 features) found 18.5% of frauds in the top-5% queue against 7.0% for M2's features; serial exclusion changed nothing. These v1 figures are superseded by the repeat runs above. See the [experiment log](../experiment_log.md#2026-12-12--v2-baselines-a-a_serial-and-b-completed). Its filing-delay follow-ups are complete; see the entry above.

**v2 baseline protocol ready for user runs (2026-12-12).** Pre-registered in [D-013](DECISIONS.md#d-013--pre-registered-v2-baseline-protocol). Check: `python scripts/run_v2_baselines.py preflight` (no fitting). Run: `python scripts/run_v2_baselines.py run --run A --execute`, then `--run A_serial`, then `--run B`. Compare: `python scripts/run_v2_baselines.py compare --left <A dir> --right <A_serial dir>` and `--left <A dir> --right <B dir>` (directory names under `reports/v2_baselines/`). Headline metrics: `recall_lift`, `new_company_recall`, `pr_auc_lift`.

**Development dataset v2 code ready for user build (2026-12-12).** Bugs 1a–1g, cleaning items and four new feature groups are implemented and tested; see [D-012](DECISIONS.md#d-012--development-dataset-v2-preprocessing-fixes-label-corrections-new-features). The user builds it with `python -m src.pipeline.run_v2_pipeline --through features` (resume with `--from <stage>`). Outputs: `data/processed/v2/development_features.parquet` and its manifest; stage reports in `data/interim/v2/validated/`. Frozen M1/M2 artifacts are untouched. Next: inspect `quality_check_report.json` → `development_label_rates` (dropped-filing bias check), then a separately planned, user-run baseline on v2.

**Disclosure chronology and eligibility reviewed offline.** Same-agent source
assessment records six accounting/reporting findings candidates, three target-scope
questions (Kraft/Cadbury, 3M, Dow), one allegations-only complaint, eight slots without
acquired event documents and two quarantined slots. All 20 remain in the ledger.
Hain's missing-order class gap is resolved at the preliminary source-review level;
first disclosure and vendor-label linkage remain open. No earliest-signal or
label-availability date is certified. ADS is flagged potentially already public
and revised; PPG's internal decision date is not publication. See
[chronology review](../audits/2026-10-02-chronology-eligibility-review.md).
Next: obtain the specified earlier original disclosures and resolve target scope,
then independent adjudication. The follow-up task ledger has unknown URLs and is
not a live executable queue. No further acquisition or model work was performed.
Earlier extraction and collector statuses below are retained as history.


**Additional sources extracted and reviewed offline.** The user completed the
16-document queue in 17 attempts; all 128 collection artifact hashes verify.
Combined coverage is 18/30 selected XBRL instances, 18/18 identity crosschecks,
29,059 finite values and 339 nil facts. Seven issuers have raw current candidates
for all six strict families. Event documents cover 10/20 provisional slots,
including an allegations-only Sunrise Solar complaint excluded from primary
positive support. All 17,170 new raw fact records match source XML; 15 scoped
tests pass. See [additional-source review](../audits/2026-10-02-additional-source-review.md).
Next: resolve disclosure chronology and event/target eligibility, then independent
adjudication. Dates, labels, features and prospective readiness remain unverified.
Earlier collector/queue status below is retained as history.


**Missing-source collector ready for user launch.** Adaptation and offline
validation are complete for the frozen 16-request queue. The controller passed
43 scoped tests and preflight/hash checks. Three PDF/PDF/XBRL probes stop on
failure; the new wrapper admits only narrowly matched official same-document
SEC PDF path migrations after the gate, with separate attempt accounting.
No live window started. The user will run the command in the
[collector handoff audit](../audits/2026-10-02-missing-source-collector.md).
After the user pass, inspect saved failures/coverage and continue source review.
Independent adjudication, earliest-disclosure coverage and model readiness
remain unresolved. Earlier preparation status below is retained as history.

**Missing-source queue prepared.** The user prioritized the queue over
independent reviewer dispatch. Offline preparation froze 16 exact requests:
four explicitly linked/redirected enforcement documents and 12 selected annual
XBRL instances. Both oversized instances, both quarantined issuers and nine
indexes without listed instances remain visible. Seven earlier-chronology
references have no confirmed URL and are excluded from the executable queue.
Eight scoped tests and artifact/request/parent-hash checks passed. No live
requests occurred. See [queue audit](../audits/2026-10-02-missing-source-queue.md).
Next: prepare a controller/access protocol for the new manifest before the
user launches any separately authorized collection window. Independent review
remains open; no reviewer was dispatched by this preparation.

**October 2 saved-source extraction.** Offline extraction and same-agent checks
are complete: 30/30 filing identities, 6/6 acquired XBRL identities, 12,155 finite
numeric values plus 73 nil facts, and six directly observed AAER IDs. Three of
six acquired instances contain current candidates for all six strict concept
families; four narrower/missing mappings remain visible. Eleven event/chronology
sources cover seven of 20 provisional positive slots, with linkage still pending.
ADS's selected March 2016 filing follows the saved August 2015 non-reliance release
and is flagged as potentially already public/revised. No first-public-signal or
label-availability date was certified. See
[extraction audit](../audits/2026-10-02-saved-source-extraction.md).
Next: independent source/mapping review and a separate decision on recovery of
missing linked sources. No live requests, features or model fits occurred.

**October 2 recovery update.** The user completed the new frozen acquisition
queue in about 68 seconds: 50 HTTP attempts with the access gate passed. Offline
parser v2 correction recovered the 30 saved filing indexes rejected for omitted
HTML end tags, raising content-usable documents from 17 to 47/50. Three redirects
remain unresolved. A separate revalidation report preserves the original report;
all 355 original artifact hashes verified before and after. All 41 scoped tests
and lint/format checks passed. No live requests occurred during correction.
See [collector audit](../audits/2026-10-01-source-recovery-collector.md).
The next step is offline source annotation and review; no new collection window
is authorized. Event linkage, first-public dates and financial facts remain
unverified, and prospective feasibility remains open. The preparation history
below describes the state before the user's completed acquisition.

Phase A local metadata preflight is complete following the user's `continue`. [Sampling report](../../reports/prospective_feasibility/sampling-a29f46a97f6852fb84c8a8e5259e835d0729acdc914c4f962d1060eb03a30ebd/PREFLIGHT.md): verified 41,748 development rows and froze 20 provisional positive period groups plus 10 background observations across 30 issuers; every slot is filled. No event identity or first-disclosure date was newly verified. All candidate forms are annual reports; there are zero quarterly filings, so quarterly coverage remains a separate prerequisite. Seven synthetic sampling tests, scoped lint/format, artifact hashes and independent manifest/selection checks passed. One failed accession-format attempt was corrected and preserved as incomplete.

Phase B was authorized and started on 2026-09-30, then interrupted. Its original two-hour window expired; collection is now closed with incomplete evidence. [Feasibility report](../../reports/prospective_feasibility/collection-20260930T092438Z/FEASIBILITY.md): 76 reconciled external attempts, 9/30 selected filing indexes verified, 8 XBRL instances listed, and 10/20 positive groups with candidate enforcement-source leads. Two groups extending into 2019 are quarantined; eight other groups remain unresolved. No full event adjudication, first-public-signal date or financial fact set was verified. Four predecessor searches omitted from the old counter were recovered from saved request/response files. Browser-provider internal requests and limits were opaque, so the report does not claim a strict wire-request ceiling or original-document archival. No collection occurred after the deadline.

The warning definition, high-confidence evaluation, monthly 5% company-review budget and settlement-inclusive evidence class with stricter sensitivity reporting remain accepted. The label/evaluation ticket stays open. Source-recovery preparation now freezes [50 exact document requests](../../reports/prospective_feasibility/recovery-preflight-2ec64e6f38ad8d0cce94cec1310ac7503b3690e63b06d36380ab53028799ad2b/request_manifest.json) from the same sample and existing evidence. The proposed new pass is capped at 120 HTTP attempts/two hours, beginning with three original-document access probes; access-gate failure stops collection. [Execution/access specification](DECISIONS.md#phase-b-source-recovery-preparation--2026-10-01). Collector implementation and offline validation are complete; the user will launch the live pass themselves. The new controller passed 32 offline recovery/sampling tests, and preflight reverified all 58 bound artifacts. See [collector handoff](../audits/2026-10-01-source-recovery-collector.md). A new live window, event adjudication, financial fact extraction and independent review remain pending; implementation made zero live external requests. Quarterly acquisition remains separate. Maturity rules and genuinely untouched confirmation are unresolved. Existing M3 remains a retrospective option rather than the current prospective protocol.

Historical 2019–2022 evaluation remains permanently closed. Current model results support retrospective recorded-case ranking only. Original source data, labels and completed benchmark artifacts were not modified. No public-source acquisition, feature construction, model fits, Optuna, GPU or SHAP occurred during Phase A.
