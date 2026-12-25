# Source recovery collector and user handoff

## October 2 offline correction and verified result

The user completed the live queue on October 1 in about 68 seconds: 50 attempts,
47 complete HTTP 200 responses and three blocked redirects. The original v1
validator incorrectly required a closing `</html>` tag, rejecting all 30 saved
annual filing indexes. Parser v2 uses parsed HTML/body structure and visible text
instead, retaining media-type and access-denial checks. Completion and hash checks
remain prerequisites for offline revalidation.

`scripts/revalidate_phase_b_sources.py` rechecked the saved responses with no live
requests, preserving all 355 original hashed artifacts before and after parsing.
The corrected content validation count is **47/50**: 30 filing indexes plus five
other HTML documents, six PDFs and six XBRL instances. The three redirect
responses remain unresolved; no target was fetched. This is document content
validation, not verified event, chronology or financial fact coverage.

The separate report is
`reports/prospective_feasibility/revalidation-20261002T044728672341Z-recovery-20261001T133545Z-2ec64e6f38ad8d0cce94cec1310ac7503b3690e63b06d36380ab53028799ad2b-8feaa59e/REVALIDATION.md`.
The original acquisition report remains unchanged at 17 usable documents under
its original parser. All 41 scoped recovery, revalidation and sampling tests
passed; scoped lint and format checks passed. Regression coverage includes
optional HTML end tags, denial/invalid-content rejection, tampered input,
output no-overwrite and unresolved redirect preservation.

The next step is offline source annotation: filing identity, event linkage,
chronology tracing and financial fact extraction, followed by independent review.
Another live collection window is not authorized by this correction.

The user authorized implementation and offline tests on October 1, 2026 and
explicitly reserved live execution for themselves. No live acquisition was
performed during implementation.

`scripts/recover_phase_b_sources.py` verifies the frozen preparation digest and
four prepared artifacts, six sample artifacts, and 48 prior-run artifacts. It
uses only the original 50-document queue and preserves the expired collection.
The three initial PDF/HTML/XBRL probes must pass before the rest of the queue is
attempted. Failed probes stop acquisition. Successful probes are reused.

Each HTTP attempt is reserved in an exclusive dispatch file before the worker
starts. Connections, failures and redirects consume the same 120-attempt budget.
The absolute two-hour window includes interruptions, with no resume option.
One request is active, dispatches are at least one second apart, and a parent
process kills a stalled worker after at most 35 seconds or the remaining
deadline. The initial gate is additionally limited to three dispatches and
105 seconds. No automatic retries, proxies, credentials or browser providers
are used. TLS verification and identity encoding are enabled. Original/partial
bytes are retained within the 8 MiB cap; successful content is published without
overwrite. PDF, HTML and XBRL content validation also has a supervised timeout.

Redirects can only reach exact queue URLs admitted for the same CIK, at most
three redirects per document. Initial probes do not follow redirects. This is
a conservative subset of the prepared expansion policy: new linked documents
are not automatically admitted. Collection does not perform earlier-reference
tracing or source expansion.

Every new run produces input binding, source bytes, attempt reservations and
outcomes, source metadata, all 30 financial coverage slots, all 20 provisional
event and chronology slots, independent review status, a summary and
`FEASIBILITY.md`. The completion manifest is written last and hashes the output
files. It confirms report finalization, not validated prospective feasibility.
Publication dates, verified event identities, evidence classes, financial facts
and concepts remain unresolved pending source annotation and review. No labels,
features, models or historical evaluation data are changed or accessed.

## PowerShell commands

The available Python 3.12 environment has `pypdf`, which is required for PDF
validation. The transport uses the Python standard library. Preflight checks
that dependency without opening a socket.

```powershell
Set-Location '<path to this repository>'
python scripts/recover_phase_b_sources.py preflight
if ($LASTEXITCODE -ne 0) { throw 'Preflight failed; collection not started.' }

$researchEmail = Read-Host 'Your contact email for the SEC research User-Agent'
python scripts/recover_phase_b_sources.py collect --user-agent "Academic Research $researchEmail"
```

`collect` starts live HTTP acquisition. Run it once for this pass. The output
directory is printed before the first attempt, followed by per-attempt progress.
Keep the terminal open. Ctrl+C closes the pass and preserves incomplete evidence;
it does not pause the clock or enable resume. A denied probe may finish within
minutes. Two hours is the maximum acquisition window, not a guaranteed runtime
or completion estimate. Local finalization can continue after acquisition closes.

Exit code 2 means the gate failed or collection stopped before exhausting the
queue. Even exit code 0 does not establish complete document coverage: inspect
`summary.json` for usable documents and individual failures. Do not retry failed
access probes or run another window as a workaround. Share the printed run path
and its `FEASIBILITY.md` for review.

Offline verification commands:

```powershell
python -m pytest tests/test_phase_b_recovery.py tests/test_prospective_sampling.py -q --basetemp .pytest_tmp_recovery_check
python -m ruff check scripts/recover_phase_b_sources.py tests/test_phase_b_recovery.py
```
