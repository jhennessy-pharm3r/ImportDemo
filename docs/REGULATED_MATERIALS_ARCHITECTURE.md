# Regulated Materials & Trade Exposure: evidence architecture and data dictionary

**Version:** 2026-12-01 research pilot  |  **Status:** partially verified; not a complete company customs/ingredient/permit ledger.

## Scope

This module extends the existing pharmaceutical-only ImportDemo without replacing its existing FDA 2026 dashboard, map, tariff catalogue, or shareable URLs. Its initial detailed manufacturer is Diagnostica Stago and the Stago group. Static deployment uses `regulated-materials.html`, `regulated-materials.js`, `regulated-materials.css` and self-hosted Leaflet/world GeoJSON. It can be generalized by replacing the Stago-specific ingestion adapters with source-identity-independent ones.

## Source-backed identity graph

```text
Corporate entity (alias + valid dates)
    -> site/establishment (name + country + address + FEI when available)
    -> registration (FDA registration_number / official REG_KEY)
    -> FDA registered proprietary device name + product code + 510(k) applicant
    -> commercial catalogue REF / UDI labeler + model
    -> IFU/SDS document (edition, market, page, SHA, exact URL)
    -> kit component -> chemical or biological material -> taxon / agency legal provision
    -> product-specific exemption (exact manufacturer, formulation, time)
    -> FDA entry/document/product line / separate non-FDA customs documentation
    -> confirmed grade A/B or lower-confidence contextual C/D/E relationship
    -> actual HTSUS ten-digit customs classification, transaction date and country rules
```

Never collapse FEI identities sharing an address. Legal ownership is time-bounded; Tcoag, DSRV and HemoSonics predecessor records must not be retroactively labeled Stago group imports.

## Main normalized physical data structures

| Dataset/path | Primary key and grain | Observed source evidence |
|---|---|---|
| `data/stago/facility_registry.json` | `facility.id`; named source site-address | 41 site/address records, 10 FEIs (9 user-provided; 1 direct historical FDA recalling firm). Remaining 31 without confirmed FEI are directory addresses |
| `data/stago/corporate_history.json` | group event/year; alternate address | date-aware corporate research and source links |
| `data/stago/regulatory/product_index.json` | `FEI + proprietary_name + FDA product_code + application` | 386 current FDA listing combinations, 35 direct-name 510(k) records; snapshot is not a historic product ledger |
| `data/stago/udi/catalogue.json` | `public_device_record_key`/primary DI | 162 FDA labeler UDI identifiers, may overlap catalogue refs |
| `data/stago/catalogues/product_master.json` | US catalogue reference (current latest edition) | 129 extracted unique REF codes from 2024/25 PDFs; PDF pages and source SHA, not full worldwide product set |
| `data/stago/sds/index.json` | `source list id + reference + kit name` | 118 dated entries; 73 unique REF codes in two original Stago-hosted lists; full SDS files not yet ingested |
| `data/regulated/materials_reference.json` | `material.id` | 17 research reference materials and historical FDA kit-component references; **not** 17 ingredients in current Stago products |
| `data/regulated/stago_product_material_evidence.json` | `evidence_id` | 8 curated product/material mentions, with role and evidence status; never generalize measured analyte as kit ingredient |
| `data/regulated/stago_import_lines.json` | source archive + ZIP member + source row number | 188 direct manufacturer-FEI lines for 2016-01 and 2026-10; 9 separate name-only review rows |
| `data/regulated/stago_fda_code_crosswalk.json` | original import-line evidence id + FEI + 3-char FDA device code | 98 FEI+device-code contextual overlaps; never confirmed SKU imports |
| `data/stago/historical/*.json` | FDA official monthly archive member | Original SHA/CRC and full all-industry scan audit for Jan 2016 and Oct 2026 only |
| `data/regulated/source_registry.json` | source id | dated coverage, availability and blockers; scripts without completed output are marked pending |

## Product/material relationship classifications

- `finished_product_material`: ingredient or component directly described in a product source; composition may still be partial.
- `kit_component`: component explicitly in kit; species/form needs independent confirmation unless stated.
- `assay_principle`: an assay method (e.g. dilute Russell's viper venom) is not independently confirmed composition or biological country of origin.
- `assay_analyte`: substance detected (e.g. heparin or Protein S) is **not** assumed present as product ingredient.
- `product_identity_only`: a product named after a venom enzyme is not an independently source-confirmed natural-species origin.
- `candidate`, `none_verified`, `unresolved`: not affirmative evidence of physical ingredient or a regulatory violation.

### Substance / taxonomic reference data model

Material reference has `id`, `name`, `type`, multiple `categories`, synonyms, optional CAS/UNII, optional scientifically confirmed species, candidate species kept separate from verified species, and dated legal authority. Product link evidence has the original manufacturer REF, component/ingredient role, short source support, original document URL/page/vintage and analyst status. No concentration, country, substance identity or species should be inferred from the absence of an SDS disclosure.

### Regulatory rules

Barbital: 21 CFR 1308.14(c)(3) Schedule IV, DEA code 2145 (substance-level). An exemption may only attach to the exact preparation/manufacturer under applicable effective dates. The module currently has **no verified Stago barbital product link** and no source-backed product-specific exemption match. Candidate Russell's viper and Reptilase species are not protected-species determinations; APHIS/USFWS/CITES requirements depend on exact derivative, origin, date and trade purpose.

## FDA import line grain and relationship grades

Original FDA Shipment Details `Entry/DOC/Line` can appear more than once across documentary actions, so use `(archive_month, csv_member, source_row_number)` as an **evidence-row** identifier. Preserve the full original record in offline extracts. A single line is not a unique shipment/customs entry, nor is the declared manufacturer FEI the legal importer of record.

- **A**: original line plus source-verified commercial REF/GTIN/model explicitly identifies the imported product.
- **B**: material directly on a shipment record and importer/manufacturer relationship confirmed independently.
- **C**: strong product-family evidence from descriptions and corroborating independent parties; not a specific SKU.
- **D**: exact declared manufacturer FEI plus FDA product code/company/commodity overlap; 98 current registration-code matches in two sample months.
- **E**: composition potential only; product exists but no shipment relationship verified.

Only original entries with an exact FEI match are declared `confirmed_manufacturer_fei` at company identity level. Name-only source matches go to a review queue and are not added to confirmed FEI KPIs. The 130 months in the official FDA manifest are not automatically treated as 130 ingested months.

## Tariff/HTS classification

FDA medical device category codes such as 81JPA are **not** legal 10-digit HTSUS classification. Heading 3822 (certain diagnostic reagents), 9027 (certain analysis equipment) and 9018 (medical instruments where applicable) are only *candidate headings*. Final legal duties require exact SKU technical classification, goods form, actual country of origin, customs entry date, legally effective restrictions/exclusions and independently disclosed customs value. ImportDemo's pharmaceutical 2026 Section 232 reference cannot automatically be assigned to Stago IVDs.

## Source quality and release gates

Every source runs through: official URL -> date/vintage -> download bytes -> original ZIP SHA-256/CRC -> parsed rows and rejects -> canonical keys -> dedup/ambiguity queue -> indexed rows -> published static subset -> UI source/detail. A source is not marked implemented because its script exists. No missing data is silently filled with zero. Nonpublic contact addresses, email addresses or personal correspondent fields from bulk FDA records must not be published to a public demo. Sensitive/trade-restricted document content must remain private.

### Current limitations

- No complete, validated manufacturer-specific import history for the intervening 128 months.
- Four of six FDA import refusal ZIP groups verified (2002–2006, 2007–2010, 2011–2013 and 2024–present), with 2 exact-FEI Stago-group refusal lines (2012 and 2026). The 2014–2018 and 2019–2023 official ZIP paths returned HTTP 404; they are missing coverage, never zero-refusal periods. No valid refusal percentage without same-period denominator.
- Current FDA manufacturer-to-importer declarations are verified: 303 original relation rows deduplicated to four FEI→one importer business (Diagnostica Stago Inc.) pairs. These are not customs entry records.
- Two dated manufacturer SDS index PDFs were downloaded and SHA-verified (118 source-list entries, 73 unique product references), but **zero individual SDS PDFs** have been validated for ingredient identity/concentration; absence of a kit in these lists does not prove its chemical safety.
- No specific Stago product-to-shipment verified grade A or ingredient-to-shipment grade B links.
- No company-specific 10-digit customs HTSUS classification, tariff amounts or product-specific DEA/APHIS/wildlife exemption/permit decisions.
- No exhaustive international Stago product catalogue (129 distinct reference codes are a cleaned parse of two US catalogue editions, with known 00594/00600 conflicts reconciled).
- No full CITES trade/ESA/LEMIS wildlife records/USITC aggregate import value ingestion into the case study.
- Real desktop/mobile Playwright screenshots and interactive source QA are part of the feature-branch workflow, with source-invariant tests passing. Browser map lifecycle defects are under correction and a complete browser PASS/deployed Pages response has not yet been independently verified.

## Local and GitHub workflow rebuild

```sh
python scripts/verify_regulated_materials.py
python scripts/build_stago_historical.py --discover
python scripts/build_stago_historical.py --year 2026 --month 10
python scripts/build_regulated_import_lines.py
python scripts/build_stago_regulatory.py     # install ijson first
python scripts/build_stago_udi.py
python scripts/build_stago_catalogues.py     # install pymupdf first
python scripts/build_stago_sds_inventory.py  # install pymupdf first
python scripts/build_stago_importer_relationships.py
python scripts/build_stago_refusals.py
python -m http.server 8000
```

Feature-branch workflows separately run source ingestion, use official source checksums and record evidence. The regulated materials QA workflow runs data validation, JS syntax and Playwright desktop/mobile checks. The `main` Pages workflow gates production deployment on source integrity and JavaScript syntax. Full 130-month ingestion uses a costly multi-run build and should be monitored for runner cost/quotas; do not quietly assume all months completed.


## Additional official-source outcomes and current release gates

The following independently source-traceable conclusions supplement the baseline graph. They do not justify a legal or customs compliance conclusion.

- **Five additional historical source manufacturer FEI candidates**: 3005646812 (Thrombinoscope BV, NL), 3010833378 (Stago SAS, FR), 3009856291 (Stago Canada, CA), 1000174108 (Diagnostica Stago, FR) and 3002519602 (BioCytex Biotechnology, FR). These appear in nine name-review FDA import lines from 2016/2026. None matched the current FDA Registration.zip master FEI lookup. They are **not** counted in the ten individually identified baseline FEIs or 188 confirmed manufacturer-source lines. See `data/stago/facility_candidate_feis.json` and `data/stago/importer_relationships/candidate_fei_reconciliation.json`.
- **Verified source import month completeness**: `data/stago/historical/coverage.json` explicitly reports January 2016 and October 2026 verified (16,197,749 FDA source product/document lines scanned; 188 FEI-confirmed, nine review) and the remaining **128 of 130** monthly archives unverified. The first file includes week 52 of 2015. Do not infer total 2016–2026 import activity from two months.
- **Original FDA refusal source record evidence**: `data/stago/refusals/public_evidence.json` retains direct FDA July 2012 Taverny (FEI 3003565434, plasma coagulation control) and April 2026 Tcoag Ireland (FEI 3009022753, activated partial thromboplastin) refused lines with original archive URL, ZIP SHA256, entry/DOC/line and verbatim charge identifiers; no charge statutory interpretation or reported refusal percentages until independently verified.
- **Official FDA premarket PDF original document audit**: `data/stago/fda_documents/manifest.json` records 28 of 34 original FDA 510(k) PDFs with independent K-number identity check and full original PDF SHA-256; six URLs/doc identities unresolved; seven contain candidate text keywords requiring analyst PDF inspection. These are not automatically formulas.
- **2006 composition**: `data/regulated/stago_historical_fda_composition.json` documents original FDA K061805 Staclot dRVV subject-device reagent components Russell's viper venom, phospholipids, calcium, heparin inhibitor. This is historical family evidence, not proof for every 2025 commercial REF.
- **2026 composition**: `data/regulated/stago_recent_fda_composition.json` documents original FDA K260214 STA Liquid Anti-Xa kit components synthetic chromogenic substrate (reagent 1) and bovine Factor Xa (reagent 2); heparin is the **measured patient-plasma analyte**, not an established kit ingredient. Original FDA PDF SHA is recorded; bovine processing/tissue and country are unknown and no APHIS permit conclusion is made.
- **Relevant public source URLs and hashes** are in the individual `data/stago/` and `data/regulated/` outputs. `data/regulated/source_registry.json` is the central dated source coverage and blocker index.
- **No verified SKU-specific U.S. import quantity, 10-digit HTSUS, customs value, or recognized DEA/APHIS/CITES violation** is asserted from these sources.

The hosted preview source files are on main at `regulated-materials.html`, `stago.html` and ImportDemo `index.html`; screenshot/live Pages QA must pass before labeling release fully production/client-ready.
