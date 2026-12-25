# Saved-source extraction and annotation

The user's `start` authorized offline extraction from the completed acquisition
and revalidation. No live requests, vendor-label reads, historical evaluation
access, feature construction or model fits occurred.

The primary extraction is
`reports/prospective_feasibility/evidence-extraction-20261002T050013193454Z/`.
Its source snapshot, completion manifest, original response hashes, XML context
and unit stores, raw fact JSONL files, filing identities and document evidence
preserve provenance. The v2 extractor recognizes the older 2009 `xbrl.us`
taxonomies in Kraft's selected filing, as well as later SEC/FASB namespaces.
The v1 output is retained but superseded for taxonomy coverage.

The source review is
`reports/prospective_feasibility/evidence-review-20261002/SOURCE_REVIEW.md`.
Its event annotations, financial checks, rendered PDF header/summary sheets and
input/completion manifests preserve a separate same-agent interpretation layer.
It does not close the independent review gate.

Verified results:

- 30/30 filing indexes crosscheck CIK, accession, form and filing date.
- 6/30 issuers have acquired XBRL instances; all six match DEI and selected-index
  accession/document metadata. This is not historical dissemination proof.
- 12,228 unit-bearing raw fact records include 12,155 finite numeric values and
  73 nil facts. Every extracted tag, lexical value, context reference and unit
  reference was checked directly against original XML, independently of the
  extraction helper. No record lacked a context or unit definition.
- Kraft, PPG and Hain have raw current-period candidates for all six strict
  concept families. ADS revenue uses a goods-sales tag; 3M and Watts have
  continuing-operations cash-flow tags; Watts lacks a direct liabilities
  candidate. These are mapping gaps, not permission to silently substitute or
  derive model inputs. Hain has duplicate revenue concepts with the same value.
- Six orders contain observed AAER IDs and settled-findings/no-general-admission
  language. Eleven event/chronology documents cover seven provisional positive
  slots; issuer/period linkage remains subject to adjudication. 3M's FCPA
  books/records nexus requires target-scope review. Hain's underlying order is
  absent. Earlier references and three blocked redirects remain unresolved.

The selected ADS filing is March 29, 2016, after the saved issuer release's
August 17, 2015 date. The order also identifies March 29 as the restatement date.
It is flagged as potentially already public and revised; no pre-disclosure
feature eligibility is claimed. ModusLink's June 2012 release and Magnum
Hunter's March 2013 release explicitly refer to earlier disclosures. PPG's
internal May 2018 non-reliance decision is not treated as publication time.

All 20 provisional positive groups and ten background slots are retained.
First-public-signal and label-availability values remain unknown, and no dropped
vendor-event identifiers are reconstructed merely from source similarity.
The independent five-event subset is unchanged; only Magnum Hunter has an
acquired order within that subset. Missing sources cannot support agreement.

Next work is independent review of source annotations and financial mappings,
then an explicit decision on bounded recovery of missing linked documents.
Quarterly coverage, maturity/availability rules and untouched confirmation are
still unresolved. This extraction does not validate prospective feasibility.

Validation: all 49 scoped extraction, recovery, revalidation and sampling tests
passed. Scoped lint/format and Git whitespace checks passed. All 355 acquisition,
50 revalidation, 32 extraction and six source-review artifact hashes verified
after the work. The extraction source snapshot is included in its manifest.
