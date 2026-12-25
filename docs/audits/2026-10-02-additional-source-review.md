# Additional-source review — 2026-10-02

The user-run pass retrieved all 16 queued documents in 17 HTTP attempts (one permitted Hain redirect), about 31 seconds. The 128 collection artifacts verify against their immutable completion manifest.

Offline extraction adds four PDFs and 12 selected XBRL instances. Combined coverage is 18/30 instances with 18/18 identity crosschecks, 29,398 unit-bearing records, 29,059 finite values and 339 nil facts. Seven issuers have current raw candidates in all six strict financial families. This does not establish usable features or point-in-time financial coverage.

All 17,170 new raw fact records were checked against direct source XML children: ordinal, expanded tag, raw value, context, unit, decimals, precision and nil state match. Whitespace dates now have normalized semantic fields alongside original raw text. United's combined filing contains three registrants; the CIK check now uses the selected issuer's undimensioned context and retains all other registrant facts. The ambiguous global CIK result in the earlier extraction was a parser limitation, not a substituted filing. Fifteen scoped tests and Ruff lint/format passed.

The first two pages of each PDF were rendered and visually reviewed against extracted text. Nine combined documents carry AAER headers; documents cover 10/20 provisional event slots. These counts are document coverage, not verified positive labels. Sunrise Solar's complaint is allegations-only and excluded from primary positive support. Kraft/Cadbury has acquirer and subsidiary scope issues; Dow concerns proxy perquisites; Hain concerns incentives and controls without required restatement. Full annotations and page locators are in event_annotations.json.

All earliest-public-signal, label-availability and verified-event fields remain null. Independent adjudication and prospective feasibility remain open. Prior chronology concerns (including ADS, ModusLink, Magnum and PPG) remain unresolved. The nine indexes without listed instances, size exclusions, quarantined issuers and seven unknown-URL chronology references retain their original dispositions.

The interrupted whitespace-failure extraction remains incomplete; the subsequent extraction with global multi-registrant ambiguity is retained as superseded. The current extraction is additional-evidence-extraction-20261002T054932819009Z. Input manifests verified before and after extraction. This review made zero network requests and no labels, features, models or historical evaluation were accessed.

[Review artifacts](../../reports/prospective_feasibility/additional-evidence-review-20261002/SOURCE_REVIEW.md).

[Current extraction](../../reports/prospective_feasibility/additional-evidence-extraction-20261002T054932819009Z/EXTRACTION.md).
