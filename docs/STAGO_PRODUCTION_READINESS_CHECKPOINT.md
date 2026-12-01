# Production readiness — measured checkpoint, 2026-12-01

Draft [PR #5](https://github.com/jhennessy-pharm3r/ImportDemo/pull/5) is the integration branch. No merge or deployment of this branch is claimed. Reconcile against current main before release; do not blindly merge diverged PR #4.

## Executed evidence

- [Historical workflow](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46703825803): full ZIP SHA-256 and member CRC validation; separate checkpoints. January–November 2016 completed: 11 whole ZIPs, 34,011,599 source rows, 1,343 exact declared-FEI observations, 232 name-only review observations, zero rejected or duplicate source IDs. These are checkpoint counts, not released aggregate data. Do not double count January 2016 baseline.
- [Staged browser QA](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46705704476) passed; [data and staging validation](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46705704493) passed. Subsequent changes require fresh checks. Ten routes at 1440, 768 and 390 pixels; relationship filtering, persisted URL/back navigation, map, CSV/JSON export, Company 360, dossier and timeline pagination.
- [Source expansion manifest](../reports/regulated/source-expansion/manifest.json): DRAP 227-page original PDF hashed, 22 REF/address bounded marker checks pass, two conflicting references quarantined. DEA 253 text pages name-screen only; no exemption determination. Pool Norm K142132 original PDF validated; historical family evidence is not exact current SKU composition.
- Four catalogue editions downloaded and hashed: US 2019 144; CA 2022 141; CA 2025 132; IT 2022 139. Total 556 edition-specific reference/name machine candidates; six ambiguous name observations in US 2019. Files under reports/regulated/source-expansion/. Not 556 distinct products, verified compositions, or additions to the reviewed master.
- Zero verified specific commercial SKU shipment links. Declared FEI/code overlap, labeler, declared foreign regulatory manufacturing site, REF and composition remain separate evidence scopes.

## Remaining gates

| Gate | Measured status |
| --- | --- |
| All FDA history | External workflow still running. Complete all required months; validate aggregate publication, per-period counts and final QA. |
| Refusals | 2014–2018 and 2019–2023 official URLs again returned 404; four prior groups verified. Need authorized official data, not assumed zero. Authoritative charge mapping outstanding. |
| Facility identity | Five historical FEI candidates not confirmed in current registration; no name-only merge. |
| IFU/SDS | Public landing page retrieved; no individual product IFU/SDS verified. Use legitimate links or authorized access. |
| DEA/APHIS/wildlife | General rules and historical composition only; exact current REF, formulation, origin, species/processing and exemptions remain unverified. |
| HTS/PGA | Five dated archive downloads returned 403. API metadata identifies 2026 Rev 23 but ten-digit export validation failed. No unsupported tariff, HTS assignment or flag. |
| SKU import links | No authoritative shipment-level commercial identifier verified. |
| Catalogue expansion | 556 candidates await source-page review, conflict resolution and valid-time master integration. |
| Release | Reconcile current main, complete final data/browser validation, review/merge and deploy, verify live assets/browser. |

No paid acquisition, private portal login, FOIA submission, review bypass or unsupported regulatory conclusions. Prior verified data preserved.


## Subsequent measured checkpoint — 2026-12-01

- Incremental reconciliation [passed](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46710975592): 34/130 months in the reconciled dataset (33 full ZIP SHA-256, one previously validated member-level archive), 124,359,164 original rows, 4,030 exact known-FEI observations, 691 name-only observations and 19 distinct candidate FEIs. At this checkpoint 41 complete monthly ZIP checkpoints exist; the remaining original [historical ingestion](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46703825803) is still running. Counts from unreconciled checkpoints are not added to the public aggregate.
- [Official source recovery](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46711319899) passed: FDA charge dictionary 4/4 observed identifiers matched; 19 candidate FEIs checked against 45,129 FDA registration rows with zero current matches (historical identity unresolved); full USITC 2026 Revision 23 export validated (35,805 rows, 125 scoped classification records, 94 ten-digit codes). Five historical direct HTS downloads remain 403. No product-specific tariff assignments.
- Original catalogue audit: 556 dated records, 327 pair-corroborated, 218 name-conflict review, 11 unresolved. Original audit preserved. Subsequent source-page review of Canadian and Italian 2022 PDFs corrected eight merged reference/name pairs and recovered eight omitted references. Updated history: 564 observations, {"source_table_pair_corroborated":265,"name_conflict_review":218,"source_text_pair_corroborated":78,"source_page_unresolved":3}. Historical observations are not promoted to the US master.
- [Staged browser QA](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46711778865) and [data/staging QA](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46711794327) passed before the final catalogue corrections; rerun against latest branch. Main divergence limited to a newer live-QA report; preserve it. No production merge or deployment.
- [Official public refusal dashboard export attempt](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46712080575): in_progress; outcome not yet verified. Legacy refusal ZIPs remain 404. Do not interpret missing coverage as zero refusals. FDA public dashboard cannot establish coverage before October 2016.
- Remaining gates: full historical ingestion and aggregate reconciliation; further dated catalogue ambiguity resolution; historical FEI identity verification; authentic individual IFU/SDS and product-specific regulated material/exemption evidence; historical HTS and refusal coverage; shipment-level product/ingredient evidence; final branch reconciliation, QA, and release. No bypass of external access controls and no inferred ingredient or shipment attribution.


## Subsequent source recovery and incremental reconciliation

- [Incremental reconciliation, second batch](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46713197415): PASS. 45 of 130 months reconciled, 44 full ZIP SHA-256 validations and one previous member-level verified month. 165,031,087 original source rows, 5,263 exact known-FEI line observations, 874 manufacturer-name observations and 21 additional candidate FEIs. Original [historical workflow](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46703825803) continues: 47 complete ZIP checkpoints observed; unreconciled data not included in public aggregate.
- [USITC original archive chapter recovery](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46713628701): PASS. All ten requested official chapter 38/90 PDFs recovered across the five selected editions, original revision headers and SHA-256 validated. Official release inventory retained. The current 2026 Rev 23 export remains separately verified. Historical normalized statistical suffix/rate rows and additional duties are not established.
- FDA K111822 page 3: visually reviewed subject-device descriptions for three historical human-plasma heparin calibrator/control families; modern REF associations are name-based review only. FDA K211485 page 4: visually reviewed rabbit-derived thromboplastin, heparin inhibitor and calcium-solvent description for NeoPTimal; exact commercial REF, biological country of origin, current formulation and actual import are unverified. Four new dated family records integrated; [browser QA](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46713488424) passed for these changes.
- [Alternative public FDA refusal export](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46712080575): FAIL. Public UI responded but the export timed out. No newly verified refusal data; two legacy archive groups remain missing.
- [Initial public Stago IFU/SDS pilot](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46713197624): FAIL; visible custom country selector rather than HTML select; zero searches and documents. [Corrected public REF search](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46713628361) still executing at checkpoint. No credential/access bypass.
- [Latest archive integration staging validation](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46713957961): PASS. [Final browser run for archive integration](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46713957937) executing at checkpoint. Release remains draft. Do not equate original file acquisition with a complete historical rate model or apply current legal rates to historical entries.

Remaining hard evidence gaps: complete 130-month aggregate and fresh final QA; the expanded manufacturer-name FEI identities and historical ownership; actual product-specific IFU/SDS; 218 dated catalogue name conflicts and 3 unresolved source-page extractions; 2014–2023 legacy refusal records; normalized historical HTS rate/PGA/Chapter 99 applicability; exact shipment-to-SKU/material identifiers; product-specific species, biological origin, preparation, exemption and permit determinations. No main merge or live deployment certified.
