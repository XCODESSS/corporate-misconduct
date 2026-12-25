# Methodology

## Research question

Can language features rank recorded misconduct cases into the highest-scoring 5% of corporate filings, representing a fixed analyst-review budget?

## Time and data availability

`filing_date` is the only field allowed to determine temporal folds. `reporting_year` describes the accounting period and may support source lookup, but it cannot control training or evaluation membership. Every development fold must satisfy:

```text
max(training filing_date) < min(test filing_date)
```

The automated audit rejects malformed filing dates, stored-year drift, and temporal overlap.

## Metrics and selection

- Recall@5% is primary and measures how many recorded positives appear in the fixed review queue.
- Precision@5% is reported alongside recall.
- Positive mean Brier skill is an eligibility gate.
- Mean PR-AUC is the tie-breaker.
- Classification metrics use the fixed 0.50 threshold; in-sample threshold optimization is prohibited.
- `no_eligible_candidate` is a valid result and creates no model or SHAP artifact.

## Calibration and provenance

Calibration partitions are chronological and use only development data. New candidate reviews embed hashes of the development feature file, ordered feature schema, calibration configuration, and selection policy. A mismatch blocks artifact reuse.

## Historical evaluation status

The Trial 196 development folds used reporting years and are invalidated. The 2019-2022 evaluation was already opened under that selection pipeline, so it is retained only as historical evidence and is permanently closed to reruns. A corrected model may report development results only until a genuinely new, preregistered, label-mature holdout exists.

## Label semantics

AAER `dateTime` is treated only as an AAER source-record timestamp. It is not asserted to be an enforcement or publication date, and absence of a recorded label does not establish absence of misconduct.

The following workflow is retained for reproducibility, not a request to rerun completed M2. This consolidation changes the fingerprinted documentation path from the removed milestone guide to `docs/methodology.md`; new preflight scopes therefore differ from the completed runs. Existing completion manifests and outputs remain unchanged and independently hash-verifiable. A new full run cannot reuse the old skeleton under a changed scope. Reproducing the old scope requires the original code/documentation checkout. M3 must pin the completed M2 artifacts by their recorded identity, not rewrite their manifests to match current documentation.

## Corrected reference baseline workflow

Contract: `m2-baselines-v1`. Date: 2026-09-28. Execution owner: user.

### Scope and frozen policy

Use only the candidate registered in `configs/development_input.json`. Promotion selects an input for the new M2 workflow; it does not overwrite the original canonical file or alter legacy entry points. Verify the repair completion manifest, all artifact hashes, original reference hashes and candidate ordered filing IDs before use. Historical 2019-2022 evaluation is permanently closed.

Use the 23 configured features in their existing order, actual filing dates and expanding calendar-year folds with at least 30 validation positives. Preserve every excluded-year reason. Both models use identical outer training/validation rows. Reject empty calibration splits and skip both baselines on single-class outer training data, with an explicit reason. Nonempty single-class calibration partitions use the existing uncalibrated full-training fallback and report it.

Models are a training-prior DummyClassifier and StandardScaler followed by untuned LogisticRegression(C=1, solver=lbfgs, class_weight=None, max_iter=1000, random_state=52). The dummy has no calibration. Logistic uses the existing ProbabilityCalibrator sigmoid mapping on a chronological 20% holdout at a complete-year boundary, then refits the base pipeline on all outer training data. The mapper uses the existing C=1e6 lbfgs implementation. Scaling fits only inside each training partition. Convergence warnings stop execution. One CPU numerical thread; no hyperparameter search, threshold optimization, GPU, SHAP or fitted-model export.

The operating point is max(1, ceil(0.05*n)) per year with stable descending score order and original row order breaking ties. The classification threshold is 0.50. Report each queue's cutoff tie count and selected ties. Dummy observed queue metrics depend on row order; analytic random-review expectations are recall=q/n and precision=P/n.

Per-fold metrics: Recall@5%, Precision@5%, average precision (named PR-AUC), ROC-AUC, Brier score, validation-prevalence-reference Brier skill, ten-bin equal-width ECE/MCE and fixed-threshold classification metrics. Macro means are primary. Report actual training-prior dummy results separately; validation-fold prevalence is an evaluation benchmark, not a fitted model. Pooled score metrics and sums of per-fold queue counts are separately named.

Exploratory uncertainty uses 200 paired issuer-cluster bootstrap draws by default, seed 52. Draw issuers once per replicate across all evaluated years, retain their entire observed histories, preserve original row order and recompute each year's queue. Both models receive the same sampled rows. Discard a replicate if any fixed year becomes empty or single-class, and report valid/discarded counts. Report percentile ranges for macro logistic-minus-dummy differences and leave-one-year-out sensitivity. Intervals condition on observed years and predictions; they do not include training instability or constitute independent future-year confidence/significance.

### Execution boundary

Preflight constructs no estimators and fits nothing. Model execution requires the user to specify skeleton/full, `--execute` and `--max-minutes`. A parent process enforces that wall-clock deadline; a timeout or fit/convergence/integrity failure leaves an incomplete attempt. Full mode requires the hash-verified output of a compatible completed skeleton. Attempt directories are content-addressed and never overwritten; choose a new positive attempt number for a deliberate retry.

Source availability is verified only at filing-date resolution. Public dissemination time, historical dictionary/feature vintage and as-of label availability remain unverified. Results support retrospective recorded-case ranking only. The user completed the skeleton and full runs on 2026-09-28; verified results are recorded in [the experiment log](experiment_log.md#2026-09-28--corrected-baselines-completed-and-reviewed).


### Run it yourself

Open PowerShell and use the validated environment already on this machine:

```powershell
Set-Location '<path to this repository>'
$m2Python = '<path to your Python 3.12 environment>/Scripts/python.exe'
& $m2Python scripts/run_m2_baselines.py preflight
if ($LASTEXITCODE -ne 0) { throw 'Preflight failed; stop here.' }
```

If that temporary environment has been removed, use a Python 3.12 environment with `requirements-dev.txt` installed and replace `$m2Python`. Complete skeleton/full in the same unchanged environment; versions are fingerprinted.

First run the one-fold skeleton. This is the first command that fits models:

```powershell
& $m2Python scripts/run_m2_baselines.py skeleton --execute --max-minutes 15 --bootstrap-replicates 200
if ($LASTEXITCODE -ne 0) { throw 'Skeleton failed; inspect its attempt directory.' }
```

The command prints its `run_id` and output directory before starting. Review `fold_metrics.csv`, `summary.json`, and queue columns in `predictions.parquet`. Confirm `complete.json` exists. The skeleton uses the earliest eligible fold (1998 for this candidate), not a year selected for performance.

Then run the same baselines on all eligible folds:

```powershell
$skeletonRun = Read-Host 'Paste the completed skeleton run_id'
& $m2Python scripts/run_m2_baselines.py full --execute --max-minutes 120 --bootstrap-replicates 200 --skeleton-run $skeletonRun
if ($LASTEXITCODE -ne 0) { throw 'Full run failed; inspect its attempt directory.' }
```

Fifteen and 120 minutes are user-controlled ceilings, not measured runtimes. The deadline covers the spawned worker, including its verification and uncertainty calculations; preparation/preflight before startup is separate. Choose another positive ceiling up to 1,440 minutes if needed. Bootstrap count accepts 1–1,000; retain the 200-replicate default for the initial comparison.

Failed attempts are retained. After diagnosis, add `--attempt 2` (then 3, etc.) for a deliberate retry. Existing attempts never overwrite. Code, specification, dependency, environment or input changes invalidate skeleton compatibility and require a new skeleton.

### Output contract

Each run is saved to `reports/m2_baselines/<run_id>/`, ignored by Git:

- `run.json`: scope, features, candidate hash, code/dependency/environment fingerprints, frozen folds, parameters, seed, stage, budget, bootstrap count and skeleton linkage.
- `folds.csv`: all years, eligibility/calibration/exclusion reasons, stage selection, row counts and ordered train/validation ID hashes.
- `fold_metrics.csv`: two rows per evaluated year, with queue/tie behavior, classification, calibration and random-review expectations.
- `predictions.parquet`: original row position, stable filing ID, CIK/accession, dates/form, label, training prior, scores, ranks, per-fold queue membership, fixed-threshold predictions, logistic calibration state and candidate hash.
- `summary.json`: macro means and defined-fold counts, paired differences, separately labeled pooled metrics/queue totals, conditional cluster-bootstrap intervals and leave-one-year-out sensitivity. Positive recall/AP/Brier-skill differences favor logistic; negative ECE differences favor logistic.
- `complete.json`: written last, hashing every required result artifact. Missing completion means incomplete; `failure.json` records worker errors/timeouts when available.

No fitted model, optimizer database or selected-candidate artifact is written. M3 remains separate. Use these commands for M2; legacy model entry points still use the untouched original data.

### Implementation verification

The agent ran no model fits. Tests use synthetic scores or recording fakes and block real estimator/calibrator/scaler fitting. Real-data verification is preflight only. Tests establish orchestration, guards and arithmetic; the subsequent user runs completed successfully. Their saved predictions and metrics were verified without refitting; elapsed training runtime was not measured by the review.
