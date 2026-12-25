# Missing-source collector prepared for user execution

The user's `start` authorized adaptation and offline tests for the 16-request
queue. Live execution remains with the user; no live requests or collection
window were started during implementation.

`scripts/collect_phase_b_missing_sources.py` binds the frozen missing-source
manifest digest `5c441c17072ba21c638dc1961afa1eae26ed3c26f3a1d5abc13a416764ede670`.
It rechecks original preparation/sample/prior hashes, the eight queue artifacts,
all acquisition/extraction/review artifacts, request IDs, parent-source hashes,
selected accessions, size exclusions and quarantines before dispatch.

The initial probes are Kraft's order, Tanke's complaint and BorgWarner's selected
XBRL instance. These cover the two new document types in the queue; no HTML
document is added merely to repeat earlier transport validation. Probes are
limited to three HTTP dispatches/105 seconds and require usable complete HTTP
200 responses with no redirect following. Successes are reused. Failure stops
the pass.

The existing controlled HTTP transport enforces the 120-attempt/two-hour ceiling,
one-second dispatch spacing, one active worker, zero retries, 8 MiB cap and
supervised attempt/parser deadlines. Old collectors keep their default strict
redirect behavior. The new wrapper additionally allows same-document official
SEC `/litigation/` versus `/files/litigation/` PDF moves, preserving administrative
versus complaint type, year and filename. Every followed redirect consumes an
attempt; probe redirects and changes of document/domain/query remain blocked.

New runs have distinct `missing-source-collection-*` identities, collector code
snapshots, input binding, original/partial bytes, attempt/source metadata, full
sample slots and completion hashes. Prepared runtime digest:
`31a89b12e08e351c8d622e13b7414e4eb652db8322cddb2e8f6f27d869a9c9c4`.

The handoff packet is
`reports/prospective_feasibility/missing-source-execution-ready-20261002/EXECUTION.md`.
It includes launch commands, a runtime contract and source snapshots; all four
packet hashes verified. All 43 scoped recovery, revalidation and new-wrapper
tests passed, including simulated full-queue/redirect runs. Scoped lint, format
and Git whitespace checks passed. Bound completed collections remain unchanged.

No training, label changes, feature construction, quarterly acquisition,
background-outcome research or historical evaluation access is included.
Independent adjudication and prospective feasibility remain pending; successful
complaint retrieval does not establish positive-support findings.
