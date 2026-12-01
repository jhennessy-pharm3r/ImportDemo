# Stago case study — official data access blockers and draft FOIA requests

**Status:** Drafts only. No FOIA requests were submitted, no credentials/paid services were created, and no payments authorized. Last research review December 1, 2026.

## 1. US Fish & Wildlife Service — LEMIS historic wildlife trade declarations

**Suggested recipient:** USFWS FOIA Office through its official submission portal. **Proposed period:** January 1, 2002 through the latest available release.

> Under the Freedom of Information Act, please provide the broadest available machine-readable public-use extract of Law Enforcement Management Information System (LEMIS) import/export declarations for the period January 1, 2002 through the date of your search. Where legally releasable, requested fields include original public declaration or record identifier, direction, clearance date, scientific and common species name, wildlife code, source/purpose codes, product form/derivative, quantity and units, declared biological origin, shipping country, import/export country, border port and any legally releasable importer and exporter entity fields. Please include dictionary, codebook, historical schema changes and release dates. If company-level details are exempt, please provide redacted records or aggregate species-country-year records and identify the withheld fields and statutory exemptions. If Stago, Diagnostica Stago, BioCytex, HemoSonics or Tcoag group names cannot be reliably searched, please provide the general public-use extract rather than treating a name search as proof of no shipments.

**Reason:** A potential snake-venom assay is not evidence of a wildlife import or protected species. Species listing, derivative and actual declaration must be linked separately. Historical species names and protected dates must be preserved.

## 2. FDA OASIS / Import Refusal Report and legacy pre-2016 import lines

**Suggested recipient:** FDA Division of Freedom of Information, or the appropriate official FDA data program contact. **Proposed period:** January 1, 2002 through December 31, 2015 (plus later complete open source audit where available).

> Under FOIA, please provide a machine-readable extract, public-use schema, data dictionary and source vintage for FDA import entry/document/product line and final refusal records between January 1, 2002 and December 31, 2015, including where releasable the declared manufacturer FEI/name, manufacturer country, original FDA product code/description, entry/document/line identifiers, event/disposition dates, refusal charge IDs, import district and the source system lineage. We are investigating FDA-identifiable device manufacturer facilities including FEIs 2245451, 3003565434, 3001573851, 3002806856, 3009022753, 3008386529, 3003943960, 3004737529, 3014240198 and historically reported recalling-firm FEI 3005261996. If the original source data omit importers of record, please identify the data boundary; do not infer importer identity from manufacturer fields. If pre-2016 full entries are unavailable, please produce released historical import refusal data and describe temporal coverage and exclusions.

**Reason:** Official FDA monthly shipment ZIP manifest presently exposes 130 monthly files from January 2016 through October 2026. Refusal-only data before 2016 cannot be used as the denominator for refusal rates; public data may include later refusal history with separate official access rules.

## 3. FDA — Medical device registered importer relationships, historical versions

**Suggested recipient:** FDA CDRH Registration and Listing / Division of Freedom of Information.

> Please provide, to the extent routinely releasable, historic FDA establishment registration and device listing extracts or change logs identifying the declared relationships 'non-registered importers identified by manufacturers', 'manufacturers identified by importers', and 'registered importers identified by manufacturers', especially keyed by original FDA registration key and source FEI. Please include source date, original key dictionaries, registration/FEI crosswalks and, if available, historical snapshots or effective-period indicators for the Stago-related FEI list above. Manufacturer-declared importer records will be treated as declarative regulatory relationship evidence, not proof of a specific customs import transaction. Personal correspondent email/telephone fields are not requested.

**Reason:** Current FDA public Registration ZIP and associated importer relationship ZIPs can provide useful directed relationships, but a current version does not establish the roles for every historical shipment.

## 4. FDA — device clearance summaries and historical product composition references

**Suggested recipient:** FDA CDRH Reading Room / FOIA.

> Please identify and provide any publicly releasable 510(k) summaries, substantial equivalence and device descriptions, chemical or biological reagent composition sections, supplements, labeling and decision records for Diagnostica Stago and affiliated applicants, with initial attention to K061805 and K111822 and related cross-references. Please include the exact document URL, the original applicant/manufacturer, clearance date, device name and the submission part associated with each statement. For any redactions, identify whether information is withheld as trade secret or confidential commercial information.

**Reason:** Subject-device composition cannot be taken from a predicate comparison or analyte name. Product-specific IFUs, SDSs and explicit kit component sources remain higher-quality evidence for chemical/biological ingredient matching.

## 5. CBP / USITC / PGA historical flags

**Suggested recipient:** CBP Trade Transformation Office / USITC DataWeb contacts before any FOIA submission.

> Please point us to machine-readable historical HTSUS ten-digit classifications and effective-date version changes, and any publicly releasable agency/commodity program crosswalk fields for FDA, APHIS, USFWS and other applicable Partner Government Agencies. We seek classification reference data, not confidential company-specific customs entries. Please identify retroactive corrections, country-specific effective-date programs and explicit conditions for the reporting flags.

**Reason:** FDA 5-character IVD product codes are not customs HTSUS, and broad categories 3822/9027/9018 are candidate headings only.

## Acquisition prioritization / lawful alternative paths

| Priority | Source | Current status | Authorized next avenue |
|---|---|---|---|
| Completed | FDA manufacturer/importer relationship ZIPs | Four original ZIPs parsed, 303 Stago manufacturer/importer declaration rows, deduplicated to 4 FEI→Diagnostica Stago Inc pairs | Historical validity, exact SKU and customs importer-of-record still unverified |
| 1 | Full FDA monthly source history 2016-2026 | January 2016 and October 2026 verified, with 188 FEI-confirmed lines; 128 months unverified | Partitioned 130-month job, bounded GitHub Actions or local pipeline; publish coverage gaps |
| 1 | Stago individual SDS/IFU documents | 118 entries from two source lists, 0 individual SDSs downloaded | Official Stago IFU and SDS portals, public access only; retain market/vintage and source PDF SHA |
| 2 | FDA historical refusals from 2002 | Four official archive groups parsed, 2 exact-FEI refused lines; 2014–2018 and 2019–2023 official ZIP links returned HTTP 404 | Seek FDA restored original ZIPs or lawfully authorized mirror with source provenance, or FDA release; do not count missing years as zero |
| 2 | FDA pre-2016 full import lines | No official monthly ZIP manifest coverage | FDA FOIA/reading room data, not invented API backfill |
| 2 | Product-specific DEA exempt chemical preparations | Direct verified matching to Stago products unavailable | DEA public exempt list and Federal Register effective dates; no automatic exemption |
| 3 | Wildlife LEMIS, CITES, ESA | No source-backed Stago shipment or species | Public release/FOIA and official historical protected species list, avoiding generic venom inference |
| 3 | Historical 10-digit tariff/PGA flags | No Stago product-specific customs classification | USITC historical revisions, CBP public flag guides, qualified tariff classification review |

Use only publicly accessible files, supported official APIs, or sources authorized/licensed for this project. Do not bypass website authentication, export private contact details or request paid services without prior approval.

## Evidence collected before sending any request

All requests above remain unsent. The FDA manufacturer/importer relationship data is now available as direct source-keyed relationships, so that portion does not require a FOIA request for its **current** snapshot. The FDA 510(k) original PDF retrieval verified 28 documents, and the Stago/BioCytex SDS list source PDFs document 73 distinct catalogue refs; neither supplies a complete source-country/ingredient ledger. The FDA has 2014–2023 import refusal archive source-access gaps (two official ZIP paths returned HTTP 404); they are suitable for a narrow official-source repair or FOIA request. Five additional name-associated FEIs from original import lines have not been matched in the current FDA registration master and should be researched historically before any claim of additional current manufacturing facilities.
