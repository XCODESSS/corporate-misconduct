# Public disclosure sources for early-warning labels

Date: 2026-09-29. Wayfinder research child: WF-001.

## Finding and scope

Public SEC sources support reconstructing a documented disclosure chronology, but they do not supply a universal first-public-disclosure field. A first observed enforcement date is insufficient to establish that a prediction preceded public knowledge. Feasibility is **conditional on an evidence-ledger pilot and explicit uncertainty rules**; dataset coverage and historical linkage have not been verified.

This is source-documentation research only. No company-specific cases were investigated, datasets accessed, historical evaluation rows inspected, models fitted, or labels changed. Generic search results included case titles, but none were pursued or used as evidence. The existing [development label-lineage note](2026-09-27-development-label-lineage.md) documents the repository's present retrospective boundary. This report proposes the research needed to cross that boundary; it does not claim it has been crossed.

## Sources and their timestamp meanings

| Source | What it can establish | What it cannot establish alone |
|---|---|---|
| [SEC Form 8-K, Item 4.02](https://www.sec.gov/files/form8-k.pdf), pp. 25–26 | Dates of a non-reliance conclusion or accountant notification, affected statements, and explanatory facts. The general reporting deadline is four business days unless otherwise specified. | The internal decision date is not necessarily the public disclosure date; the item concerns accounting errors and does not itself establish intentional misconduct. |
| [Form 8-K general instructions](https://www.sec.gov/files/form8-k.pdf), pp. 4–5 | Previously reported information need not be reported again; published statements can be incorporated through exhibits. | Searching only Item 4.02 can miss an earlier public announcement. Follow referenced disclosures and original exhibits. |
| [SEC AAER index](https://www.sec.gov/enforcement-litigation/accounting-auditing-enforcement-releases?page=0) | Dated enforcement releases and links to related official documents. | The SEC says the list is not exhaustive. An enforcement release need not be the first disclosure of the underlying matter. |
| [SEC litigation releases](https://www.sec.gov/enforcement-litigation/litigation-releases) and [administrative proceedings](https://www.sec.gov/enforcement-litigation/administrative-proceedings) | Official procedural records for linking a matter, release, complaint, order, or later action. | A later order's narrative date does not make its contents historically public on that date. Separate allegation, finding, and disposition. |
| [SEC investigation guidance](https://www.sec.gov/submit-tip-or-complaint/tips-complaints-resources/filing-guidance-confidentiality) | Investigations are generally confidential, and information may become public through proceedings. | Investigation commencement, a private tip, or a privately received notice cannot be assumed publicly observable. |
| [EDGAR API documentation](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) | Submissions history and financial-statement XBRL data are available through public APIs; updates follow dissemination. | Present API retrieval is not proof of first historical publication or a complete history of earlier versions. |

Issuer investor-relations releases and original public allegation documents are additional **candidate** first-party sources. Their availability, timestamp integrity, historical persistence, and coverage have not been tested. Excluding such sources would narrow the claim to first disclosure found in the searched official sources, rather than first disclosure anywhere publicly accessible.

## EDGAR acceptance is not first publication

The SEC distinguishes the report-period end, assigned filing date, acceptance date/time, and post-acceptance change date. Its FAQ explicitly states that no timestamp records when content first becomes available on sec.gov. Availability often follows acceptance by minutes, but the SEC does not guarantee the lag. Preserve raw timestamps and source-specific timezone semantics rather than silently equating these fields. [SEC webmaster FAQ](https://www.sec.gov/about/webmaster-frequently-asked-questions)

Most accepted transmissions beginning after 5:30 p.m. ET receive the next business day's filing date and are disseminated the next business day; exceptions exist for specified form types. Therefore, applying a fixed few-minute lag to every acceptance timestamp is invalid. The official filing date can also be adjusted without changing acceptance time. [Filing status and dissemination rules](https://www.sec.gov/submit-filings/filer-support-resources/how-do-i-guides/determine-status-my-filing), [filing-date adjustments](https://www.sec.gov/submit-filings/filer-support-resources/how-do-i-guides/request-filing-date-adjustment)

**Proposed policy:** start with daily rather than intraday prediction cutoffs, document a conservative availability convention, and flag post-cutoff, same-day, after-hours, timezone, and corrected-filing ambiguity. A convention is a modeling assumption, not proof of publication time. Archive source bytes and metadata when future collection is authorized.

## Keep these clocks separate

The following is a proposed domain model, not a claim that these dates already exist in the repository:

| Clock | Meaning and use |
|---|---|
| `conduct_start/end` | Period of alleged or established conduct, potentially reconstructed much later. Describes the event; cannot establish label availability. |
| `first_public_signal` | Earliest qualifying public allegation or disclosure located for the same event under the defined source-search protocol. Can precede formal confirmation. |
| `investigation_started` / `investigation_disclosed` | Distinct internal/procedural date and date the investigation became public. Only the latter is an observable public signal. |
| `nonreliance_decided` / `nonreliance_disclosed` | Internal conclusion and its public announcement; retain separately from publication of restated numbers. |
| `restatement_published` | Publication of corrected statements, which may follow the first signal. A later restatement must not overwrite earlier feature values. |
| `enforcement_released` | Public official action; retain each procedural stage rather than compressing a case into its final disposition. |
| `label_available_at` | Earliest date on which the project's chosen label definition could be assigned from then-public evidence. This may be later than `first_public_signal` when the target requires eventual enforcement confirmation. |
| `retrieved_at` / `ingested_at` | Research-system observation and storage timestamps. Neither substitutes for historical public availability. |

The key distinction is between **event timing used to evaluate lead time** and **label knowledge allowed in training**. Knowing today that an old allegation later led to enforcement must not make that confirmed label available to an earlier training fold.

## Proposed evidence ledger

Use one evidence record per document/event relation, with a separate adjudicated event record:

- Identity: stable `event_id`, issuer CIK, historical issuer name, entity-role relation, AAER/release identifiers, accession number where applicable, and duplicate/related-event links.
- Evidence: source URL and publisher, document type, version/hash, precise page or section, short supporting passage, whether the source is contemporaneous or a later retrospective account.
- Time: asserted event date, source publication date/time, raw EDGAR acceptance value, official filing date, timezone, precision, earliest/latest plausible bounds, retrieval time, ingestion time, and the rule deriving usable availability.
- Interpretation: signal category, allegation/finding/settlement status, event-link confidence, timestamp confidence, unresolved conflicts, and reviewer rationale.
- Adjudication: selected first qualifying signal, sources searched and search boundary, earlier-reference checks, label-availability date and definition, adjudicator, version, and exclusion/censoring reason.

Do not automatically select the minimum of every extracted date: an onset date in a later complaint is not a publication event. Unknown dates must remain unknown. Preserve conflicting evidence rather than overwriting it.

## Feasibility gate before early-warning experiments

An authorized development-only pilot should establish whether event-to-issuer linkage, earlier-disclosure tracing, timestamp precision, and adjudicator agreement are sufficient. Report denominators and missingness separately for each requirement; source existence is not coverage evidence.

Freeze a definition of qualifying disclosure, prediction horizon, minimum useful lead time, and event recurrence before fitting. Exclude already-public same-event observations from the early-warning risk set. Apply historical label-availability cutoffs in each training fold and account for incomplete follow-up; absence of an AAER is not proof of absence of misconduct.

Date ambiguity requires two different conservative treatments: features become usable only after their plausible availability window; a claimed pre-disclosure prediction must precede the earliest plausible disclosure boundary. Cases with unresolved earlier references cannot support a strong first-disclosure claim.

Proceed with an early-warning label build only if the pilot supports auditable dates and usable coverage. Otherwise retain the existing retrospective benchmark, label it accurately, and report the specific evidence gap. Neither stronger features nor a more flexible model resolves uncertain target chronology.
