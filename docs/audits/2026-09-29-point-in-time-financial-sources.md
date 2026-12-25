# Point-in-time public financial sources for early warning

Date: 2026-09-29. Wayfinder research: WF-002. Status: documentation research complete; acquisition and empirical feasibility untested.

## Finding

SEC filings offer a plausible public foundation for financial features, but no examined endpoint directly supplies a ready-to-use historical information set. The proposed solution is an accession-level fact store with explicit availability times and preserved revisions. Financial feature feasibility does not establish that first public misconduct disclosure dates can be reconstructed reliably; that is a separate prerequisite for an early-warning claim.

This note reads official documentation only. No individual companies, misconduct outcomes, datasets, historical evaluation rows, or model results were queried. No acquisition or training was performed. All implementation and feature choices below are proposals for the decision map.

## What the sources provide

| Source | Verified capability | Proposed role |
| --- | --- | --- |
| SEC submissions API | Filing history by CIK; the recent array contains at least one year or 1,000 filings, with older history referenced through additional files. | Discover accessions and join filing metadata; do not equate the recent array with complete history. |
| Companyfacts / companyconcept | Aggregates standard-taxonomy, entity-wide XBRL facts across submissions; companyconcept separates units. Companyfacts returns a company's concepts together. | Convenient extraction candidate, subject to accession and time filtering. Custom and dimensional disclosures require another path. |
| Frames | Selects a last-filed fact fitting a calendar period; fiscal periods can differ across issuers. | Exclude from historical feature reconstruction: selecting by calendar period alone can admit later revisions. |

These capabilities and the lack of API-key requirements are documented by the [SEC API guide](https://www.sec.gov/search-filings/edgar-application-programming-interfaces). The exclusion of frames is a methodological inference from its documented selection rule, not an SEC recommendation.

The Financial Statement Data Sets provide quarterly, as-filed primary-statement extracts. The SEC warns that extraction may introduce errors and that metadata is incomplete. In December 2024 the files were reprocessed around rendered primary statements, adding a segments field. Therefore a present download is not itself proof of the exact historical extract that users could download at a past date. [Dataset description and revision notice](https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets)

The current technical specification separates submissions (SUB), numbers (NUM), tags (TAG), and presentation (PRE). Accession links the tables. NUM distinguishes taxonomy version, reporting date, duration, unit, segments and co-registrant. SUB includes filed and accepted times. TAG includes custom tags. Amendments and multiple reporting periods coexist. Notably, `prevrpt` indicates subsequent amendment, so treating today's value as a historical predictor could leak later information. [Current data specification](https://www.sec.gov/files/financial-statement-data-sets.pdf)

## Time and revision traps

Reporting-period end describes the accounting interval, not when the number became available. The SEC distinguishes acceptance time, assigned filing date and date of change; filings are often public within 1–3 minutes of acceptance, not necessarily at acceptance itself. [SEC timestamp FAQ](https://www.sec.gov/about/webmaster-frequently-asked-questions) Official filing dates can be adjusted without adjusting the acceptance time. [Filing-date adjustments](https://www.sec.gov/submit-filings/filer-support-resources/how-do-i-guides/request-filing-date-adjustment)

SEC indexes can reflect post-acceptance corrections or removals, and different index types update differently. Accession identifies a submission; its first digits can identify an agent rather than the issuer. Use the issuer CIK in filing metadata, not an accession-prefix shortcut. [Accessing EDGAR data](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data)

Proposed implications:

- A later filing that repeats or restates an old accounting period becomes eligible only when that later submission was public. Never backfill it into earlier prediction rows.
- Preserve both original and revised observations. Select the latest eligible version at each cutoff under an explicit policy, while retaining the original for audit.
- An amendment is not automatically evidence of misconduct. A restatement or investigation disclosure that constitutes the target event must not enter its own pre-disclosure feature row.
- A date-only source cannot support an intraday claim. Initially use a conservative next-business-day scoring convention after the later of verified acceptance and assigned filing date; exclude unresolved timestamp conflicts. This is a reproducible operational assumption, not proof of exact historical dissemination.
- Preserve raw timestamp strings, timezone interpretation, retrieval time, parser version and content hash. Reconcile acceptance metadata with the filing header before relying on intraday ordering.

## Proposed as-of join contract

1. **Observation:** `(issuer_cik, prediction_cutoff, triggering_accession)`. Define whether scoring follows each annual filing or a regular schedule before constructing labels. The triggering filing is usable only after its availability cutoff.
2. **Fact identity:** retain source accession, raw tag and taxonomy version, standardized concept, value, unit/currency, period start/end or instant, dimensional context, consolidation scope, form, accepted time, assigned filing date, and source URL/hash.
3. **Eligibility:** require `fact_available_at <= prediction_cutoff`. Keep accounting period dates separately. An old period does not make a later-filed value eligible.
4. **Selection:** partition by issuer, compatible concept, accounting period, unit and consolidation context; resolve duplicates and revisions only among eligible submissions. Quarantine unexplained conflicting values rather than picking the largest or latest download row.
5. **Derived features:** every input must pass the cutoff independently. Store contributing accessions. Match fiscal duration before computing changes; do not subtract a quarterly flow from a year-to-date flow without explicit conversion.
6. **Labels:** require the prediction cutoff to precede the verified first-public-event time and any chosen lead-time buffer. Label availability at training time, horizon and censoring remain separate contracts. Financial-data availability cannot repair missing event chronology.
7. **Validation fixtures:** a later amendment must not change an earlier feature vector; equal-period facts in different currencies must not merge; multiple dimensions must not duplicate consolidated assets; missing facts must remain missing; adding future filings must not alter historical rows.

This contract is proposed engineering policy, not implemented behavior or verified coverage.

## Coverage and comparability

The original XBRL mandate phased in across issuer groups in 2009–2011, with initial-exhibit grace periods and later detailed footnote tagging. This rules out assuming homogeneous early coverage from the first mandated year. [SEC phase-in guide](https://www.sec.gov/resources-small-businesses/small-business-compliance-guides/interactive-data-financial-reporting) Inline XBRL had a later adoption schedule; it should not be confused with the beginning of machine-readable XBRL reporting. [SEC Inline XBRL overview](https://www.sec.gov/data-research/structured-data/inline-xbrl)

Before feature construction, the proposed feasibility audit should measure development-only coverage by year, form, issuer group and concept. Keep missingness reasons: absent disclosure, unsupported extension, parser failure, incompatible duration, and unavailable historical filing. Do not silently restrict the universe to firms with clean facts or surviving current tickers.

Proposed normalization rules: distinguish US GAAP and IFRS mappings; preserve units and currency; allow documented concept aliases only after semantic review; avoid matching custom tags solely by their English labels; separate instant balance-sheet facts from duration flows; retain negative and zero denominators as explicit cases; apply industry-specific interpretation for financial institutions. Test whether missingness or filer size explains apparent gains before claiming financial signal.

## Staged feature proposals

| Stage | Candidate features | Admission condition |
| --- | --- | --- |
| 1: core financial statements | Leverage, liquidity, profitability, operating cash flow/assets, net income minus operating cash flow scaled by assets, sales and asset growth | Auditable concept mapping, consistent periods and denominator policy; demonstrate incremental value over text on development folds. |
| 2: within-company changes | Changes in accrual proxy, receivables relative to sales, inventory relative to sales, margins, and financial-versus-language changes | Compatible prior observations that were public by the cutoff; distinguish a revised prior figure from its original report. |
| 3: filing behavior and richer disclosure | Reporting lag, amendment history known at cutoff, accounting-policy changes, footnote and governance signals | Dedicated parsing and first-public-event screening; verify that the feature is not the event announcement itself. |

These are hypotheses, not established predictors or promised performance improvements. Stage order favors traceability and coverage before complexity. Financial-only, text-only and combined ablations should precede attributing gains to either source.

## Access and next decision

SEC currently limits automated access to 10 requests per second and requires a declared User-Agent. A proposed collector should use a shared rate limiter below that ceiling, caching, retry/backoff and resumable acquisition. [SEC fair-access guidance](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) The SEC recommends bulk archives for large API retrievals and refreshes them nightly. [API bulk guidance](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)

Recommended next decision: approve a narrowly scoped, development-only acquisition/coverage pilot after selecting the prediction unit and availability convention. Compare accession-filtered companyfacts against original filings for a predeclared sample, then determine whether custom XBRL parsing or the financial-statement extracts are necessary. Do not choose a training method or claim early-warning feasibility from documentation alone. This note does not authorize the pilot, sealed-data access, tuning or training.
