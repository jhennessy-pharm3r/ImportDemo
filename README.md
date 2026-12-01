# Pharm3r | U.S. FDA Import Intelligence Demo


## December 1, 2026 — Verified Stago Regulated Materials & Trade Exposure demo

**[Open the regulated-materials dashboard](https://jhennessy-pharm3r.github.io/ImportDemo/regulated-materials.html)** · **[Stago facility & product directory](https://jhennessy-pharm3r.github.io/ImportDemo/stago.html)**

A ten-view, source-evidence-first insurance and life-science trade exposure module is now included in the site navigation. It covers company establishments, manufacturer-declared importer relationships, 2024–2025 Stago product catalogues, FDA registered/UDI devices, dated IFU/SDS document discovery, DEA substance references, human/animal/wildlife source evidence, original FDA import lines, refusals, conditional tariff screening, regulatory timeline and source-quality coverage.

As of December 1, 2026, verified source data include:

- **41** global site/address records in **20** countries/territories: **10 known FEIs** and **five additional original-FDA reported FEI candidates** whose physical and legal identities require review.
- **288** current FDA listing rows, **386** distinct FEI/product/code/application combinations, **35** direct applicant-name 510(k) rows, **162** UDI records, and **129** parsed unique commercial catalogue references.
- **118** manufacturer SDS inventory rows (**73** distinct product references), but **zero** original individual SDS files chemically reviewed.
- Two independent original FDA submissions: **K061805 (2006)** explicitly reports Russell's viper venom, phospholipids, calcium and heparin inhibitor in Staclot dRVV reagent family, and **K260214 (2026)** describes bovine Factor Xa as reagent 2 and synthetic chromogenic substrate as reagent 1 in STA Liquid Anti-Xa. Neither proves a modern specific U.S. imported SKU or wildlife permit status.
- Direct FDA manufacturer/importer sources: **303** raw declaration rows normalize into **four** manufacturer-FEI to Diagnostica Stago Inc registered-importer relationships, **not** 303 customs transactions.
- The official FDA monthly import archive index spans **January 2016–October 2026 (130 months)**. Only January 2016 and October 2026 have complete original-source archive/CRC validation as part of this research: **16,197,749** original FDA rows scanned, **188** exact manufacturer-FEI Stago-group product/document line observations, **nine** name-only review candidates and **98** grade-D FEI+FDA-code overlaps. **Zero** exact commercial SKU imports or customs HTSUS rates are independently identified.
- Four historical FDA refusal archive groups were downloaded back to **2002**, with two direct-FEI refusal line records; 2014–2018 and 2019–2023 source ZIP URLs return HTTP 404 and **must not be counted as zero**.

**Verification:** Browser automated checks PASSED (desktop/mobile screenshots, filters/map, evidence drillthrough, navigation). The public GitHub Pages deployment matched **12/12** original committed asset SHA-256 checks in a separate live smoke test. See [deployment audit](reports/qa/regulated_live_smoke.json), [source data dictionary](docs/REGULATED_MATERIALS_ARCHITECTURE.md) and the [draft source-backfill PR #4](https://github.com/jhennessy-pharm3r/ImportDemo/pull/4).

**Important boundaries:** This is a verified *research demonstration*, **not** a completed comprehensive FDA import, customs, DEA, APHIS, USFWS/CITES or tariff compliance audit. The remaining 128 FDA monthly archives, two historical refusal archive gaps, product-specific original IFU/SDS formulas, exact ingredient species/source, trade permits, CBP importer-of-record and legal 10-digit HTSUS duties remain unresolved. Manufacturer FEI does not establish customs importer-of-record; an assay analyte does not establish a kit ingredient.

---


## December 1, 2026 — Expanded official FDA drug registries and U.S. tariff research

ImportDemo now includes a separate **Marketed Drugs / NDC** directory and richer **Section 232 tariff intelligence**. These regulator records supplement the verified August–October import observations, but do not turn labeler/product names into proven shipment or factory relationships.

### Four complete official FDA datasets

The `scripts/build_fda_registries.py` pipeline downloads every source part advertised by the [official FDA data manifest](https://api.fda.gov/download.json), reconciles original result counts, and retains original ZIP SHA-256 and CRC-32, date and URL.

| FDA source | Download records | Independently reported details |
|---|---:|---|
| NDC Directory (Dec. 1, 2026) | 138,687 | Marketed-product NDCs, brand/generic names, labelers, ingredients, routes and forms |
| Drugs@FDA (Dec. 1, 2026) | 29,491 | Application numbers, sponsors and approved products |
| Orange Book (Dec. 1, 2026) | 48,990 | Application/product, therapeutic equivalence, patent and exclusivity records |
| Drug enforcement (Nov. 30, 2026) | 18,202 | Recalling firms, recall status, classification and reasons |

The exact-name matching produced **30,433 NDC product listings** associated with **933 independently identified FDA import companies**; **5,990 exact Drugs@FDA applications** and **5,875 exact Orange Book application matches**, plus **1,694 historical recall reports** matched by recalling-firm name to **157 import company identities**. **23,545 ambiguous NDC source-name matches were not asserted as direct entity associations.**

These are **labeler/recalling-firm names**, NOT independently proven FEI-to-NDC physical manufacturing, imported shipment identity, legal ownership, product-specific recalls or API supply. NDC listings are not FDA approval; FDA NDC omits many bulk APIs and products intended for further processing. Orange Book patent information does not establish the Section 232 patent treatment of imported goods.

The `data/registries/` folder contains a source manifest, complete name-matched company records, a searchable NDC index, 16 lazy manufacturer-product shards, and exact application references. The client-facing route is `#/ndc`. Company profile pages retain source evidence separately from import observations.

### Expanded U.S. pharmaceutical tariff reference and country screening

`data/tariff_catalog.json` combines the official [Commerce September 23 notice](https://www.govinfo.gov/content/pkg/FR-2026-09-23/html/2026-19498.htm), [CBP September 28 instructions](https://content.govdelivery.com/accounts/USDHSCBP/bulletins/42cf077), and [USITC HTS 2026 Revision 23](https://hts.usitc.gov/). It retains original source SHA-256.

- **149 amended Annex I ten-digit HTSUS codes**: 72 Chapter 29 and 77 Chapter 30 classifications. Every entry includes its official USITC description and published Column 1 General/Special and Column 2 reference text.
- **31 jurisdictions** qualify for the conditional 15% combined Section 232 category and **46 jurisdictions** are on a separate specialty pharmaceutical eligibility list; these overlap. A jurisdiction match does not establish product eligibility.
- **137 observed FDA-reported origins** across **291,602 FDA product-line observations**, with independent country-policy context, selectable in the global map and dashboards.
- Nine specialty drug families and the Commerce supporting-evidence fields required for an urgent U.S. health-need decision.
- Searchable and selectable 149-code customs reference, exportable country policy context, and source-linked legal implementation timeline.

**No FDA import line has an independently identified ten-digit HTSUS or an assigned legal duty.** FDA origin is not verified customs origin. Combined 15% or 100% rates are not the same as 0% *additional* Section 232: ordinary and other applicable duties may remain. Company agreements, use, classification, patent status and actual customs entries require separate verification.

---

## December 1, 2026 — Three verified source archives and synchronized global dashboards

The source-backed demonstration now covers complete public FDA August, September and October 2026 shipment archive ZIP members, not just October. **All counts below represent FDA entry/document/product-line records, not unique shipments or customs entries.**

| Full FDA archive-period cohort | August 2026 | September 2026 | October 2026 | Three archives |
|---|---:|---:|---:|---:|
| Source FDA rows processed | 14,982,299 | 12,173,907 | 12,883,298 | **40,039,504** |
| Selected pharma-related FDA industry-code lines | 114,718 | 87,729 | 89,155 | **291,602** |
| Reported origin country codes | 116 | 105 | 107 | **137 distinct** |
| Reported manufacturer FEIs | 10,288 | 8,748 | 8,868 | **19,029 distinct identities** |
| Distinct FDA product codes | 8,724 | 7,543 | 7,430 | **13,957 distinct** |

All **13 complete weekly ZIP members** were validated against original FDA ZIP CRC-32 checks and compressed/uncompressed SHA-256; all period counts and exact company × FDA product code × origin × FDA outcome × week intersections reconcile to the published cohort. The source files are `data/history/2026-08.json`, `2026-09.json`, `2026-10.json` and `overview.json`. The `master_companies.json` and `master_products.json` catalogs add all observed manufacturers and FDA commodity codes to the directories, including those absent in October.

### Global filters that update the entire dashboard

The persistent filter bar supports **FDA source archive period, continent, reported country of origin, FDA industry category, FDA disposition, FEI/manufacturer name, FDA code/product description and source-backed text search**. Every choice updates the same verified event cohort for:

- KPI totals, distinct origin countries, distinct FEIs and FDA refusal/detention counts.
- Country and product-category charts; disposition distribution; source archive/weekly trend.
- Top manufacturers, FDA product-code rankings and dynamic featured company/product examples.
- Interactive map polygons, country ranking, selected-country detail and map totals.
- Country-specific Section 232 **conditional jurisdiction context** (not an assigned tariff rate).
- Company and product directory membership, profile count, source geography and FDA action views.
- The **sampled** record explorer, with the sample label retained; record-only search does not modify full-source KPIs.
- Data & provenance details, period and filter scope, source file checksums and validity.

The URL query parameters preserve the selected global filters for sharing. Clicking a map country applies/removes that country filter everywhere. All archive/source filters use the **full indexed population**, not the 10,000-row October record sample.

### Open-source, no-key mapping

Leaflet 1.9.4 (BSD-2-Clause) is vendored under `vendor/leaflet/` with source provenance and license. Country polygons are self-hosted **Natural Earth 1:110m plus 1:50m** public-domain boundaries, with official source URLs and SHA-256 digests under `data/geo/`. All 107 October reported origins are mapped; the three-month selector covers 137 reported country codes. Country polygons are geographic context, not physical shipping routes or definitive customs legal origin.

### Trade and tariff alignment — evidence boundaries

The tariff source registry contains the **149 amended ten-digit HTSUS Annex I codes** under the September 23, 2026 Commerce pharmaceutical tariff clarification, cross-checked against **USITC 2026 HTS Revision 23, released November 10, 2026**. Conditional geographic rules from the CBP September 28, 2026 implementation bulletin are presented alongside FDA-reported origin activity.

**No FDA code or FDA shipment line is automatically assigned an HTSUS, duty, CAS, patented/generic status or Section 232 exemption.** The report requires independently sourced customs classification and transaction attributes for any defensible legal or financial determination.

This project is a public source demonstration, **not the prospective client's actual 600-material / 49-country inventory**.

---


A preliminary, data-backed interactive dashboard for pharmaceutical supply-chain screening. The website reports **FDA import entry/product-line events**, country of origin, manufacturer identities, FDA commodity codes and FDA actions. It does not claim to classify exports or calculate U.S. pharmaceutical tariffs.

[**Live interactive report**](https://jhennessy-pharm3r.github.io/ImportDemo/) | [**Full executive report**](reports/FDA_Import_Executive_Report_2026-10.md) | [Interactive report source](index.html) | [FDA Imports Entry Search](https://datadashboard.fda.gov/oii/cd/impentry-table.htm) | [FDA Monthly Shipment Details](https://datadashboard.fda.gov/oii/cd/imports-shipment-details.htm)

## Verified data: October 2026 FDA monthly archive

| Metric | Verified count |
|---|---:|
| Source FDA entry/document/line records inspected | **12,883,298** |
| Selected pharmaceutical-related FDA industry records | **89,155** |
| Reported origin countries or territories | **107** |
| Distinct nonempty manufacturer FEIs | **8,868** |
| FDA industry 54 rows excluded as ambiguous | **38,159** |
| Bounded record-level sample for the browser | **10,000** |
| Entire weekly CSV source members integrity-validated | **4 / 4** |

**Coverage:** The complete October 2026 FDA source ZIP contains WEEK-40.csv, WEEK-41.csv, WEEK-42.csv and WEEK-43.csv. All four members were fully extracted and reconciled, with their compressed and uncompressed SHA-256 hashes, CRC-32 checks and source byte ranges preserved under the data file's metadata.sourceFiles.

**Scope:** Includes FDA industries 55 (pharmaceutical necessities), 56 (antibiotics), 57 (biologics), and 60-66 (drugs). These broad FDA product-code categories do **not** establish material CAS numbers, commercial pharmaceutical use, patent status or API identity. Industry 54 was excluded because it includes food, dietary supplements and drug categories that cannot be reliably separated by the two-digit industry code alone.

**Important denominators:** The 12.88 million counts reflect the complete FDA source archive, while the 89,155 rows reflect the selected FDA code cohort. These are not unique physical shipments, imports by weight, U.S. customs entries, dollar value, or the partner's catalogue of 600 materials or 49 countries. Some October source file records have earlier arrival dates.

## Important preliminary findings

Within the selected cohort, the largest FDA-reported origins are **United States (29,362 lines), India (18,157), Canada (8,814), China (7,202), and Germany (4,322)**. The **United States accounts for 32.9%** of the cohort; this is a reported FDA field, not proof of customs origin or foreign import value.

Frequent product codes include **ANTI-MICROBIAL N.E.C., topical anti-infectives, povidone iodine, alcohol products, and in-vitro diagnostic products**. Consequently these FDA industry categories **do not isolate bulk APIs or manufacturing intermediates**. See the [executive report](reports/FDA_Import_Executive_Report_2026-10.md) for audited distributions and supplier examples.

## Company, product and 2026 U.S. tariff intelligence (December 2026 extension)

This release adds first-class **Companies** and **Products** directories and an interactive **U.S. Section 232 pharmaceutical tariff reference**.

**Source-backed scale:** The full four-week FDA archive is reprocessed to capture exact observed manufacturer FEI × FDA product code × reported origin × FDA disposition × source-week associations, rather than inferring relationships from separate top-N rankings or the 10,000-row sample. Published data include 8,868 FEI-identified manufacturers, 7,430 distinct FDA product codes, 25,378 observed grouped associations, and 89,155 reconciled source rows.

- `data/intelligence/companies.json`: searchable FDA manufacturer identity directory (all FEIs).
- `data/intelligence/products.json`: complete FDA commodity-code directory.
- `data/intelligence/company-links/` and `product-links/`: 16 lazy-loaded JSON shards each, with direct observed intersections and counts, never sample-estimated.
- `data/intelligence/featured.json`: four verified example manufacturers and four FDA-code profiles from full source; visible on Overview.
- `data/marketed_product_examples.json`: separately sourced **DailyMed** examples, with exact NDC, SPL Set ID, NDA/marketing identifier, ingredient UNII and documented labeler/packager roles. These **do not establish** that any particular FDA import source record equals the marketed NDC product, or that the FEI directly manufactured it.
- `data/tariff_reference.json`: **149** ten-digit HTSUS pharmaceutical Annex I classifications from the September 23, 2026 Commerce amendment; source SHA-256; **USITC 2026 HTS Revision 23** published November 10, 2026, with official descriptions; conditional CBP Chapter 99 provision reference.
- `tariff.js`: a conditional rules screener requiring a user-supplied HTSUS, origin, date and product/patent status. **It does not classify FDA codes to HTSUS or calculate an actual CBP duty obligation.**

Use shareable routes: `#/companies`, `#/company/FEI%3A3004932373`, `#/products`, `#/product/65NCY64`, `#/tariff`.

To reproduce the complete-source intersections, run the **Build complete FDA October 2026 pharmaceutical cohort** GitHub Actions workflow or locally run the verified weekly workflow followed by `scripts/build_company_product_intelligence.py`. The build validates each full weekly source member and reconciles all company/product relationships to the primary 89,155-row cohort.

To refresh U.S. tariff references, run **Build official 2026 US pharmaceutical tariff reference**; verify that source dates and amendments are still current. The latest HTS schedule used for this 2026-12-01 demonstration is Revision 23 (November 10, 2026), which is not a guarantee that future HTS revisions will be unchanged.

**Company/product relationship caveats:** FEI identity is an FDA-reported manufacturer; it is not an ultimate parent. FDA product codes are commodity classes and do not prove an actual NDC, active ingredient, formulation or API material. Independent SPL evidence has been deliberately segregated. Corporate owners, facility relationships, CAS/API identity and customs entry-specific tariff treatment require further linked source evidence.

## Dashboard

- **Overview:** Complete-cohort totals for FDA product-line activity, origin countries, manufacturer FEIs and FDA action types, filterable by origin, product category and action grouping.
- **Trend:** Weekly source file membership (W40-W43), not a measure of arrival volume.
- **Top FDA product codes:** Complete selected-industry counts by code; product codes are NOT customs HTSUS classifications.
- **Detail explorer:** Deterministic reservoir sample of 2,500 source rows per complete week (10,000 rows total), with search and CSV export. Free-text search is explicitly limited to the detail sample, while category/origin/action filters operate on the full cohort.
- **Section 232 screening:** Dated official regulatory context plus data fields still needed before an actual tariff determination.
- **Data provenance:** Official URLs, source coverage, processing method and source-integrity audit.

## Official data and regulation references

- [FDA October 2026 ZIP archive](https://datadashboard.fda.gov/content/sdata/Shipment-Details-2026-10.zip)
- [FDA official archive manifest](https://datadashboard.fda.gov/content/sdata/shipment-data.json)
- [FDA product codes and builder](https://www.fda.gov/industry/import-program-tools/product-codes-and-product-code-builder)
- [FDA supplemental import-code guidance](https://www.fda.gov/media/102470/download)
- [Presidential Proclamation 11020, April 2, 2026](https://www.govinfo.gov/content/pkg/FR-2026-04-09/html/2026-06956.htm)
- [Commerce September 23, 2026 pharmaceutical tariff clarification](https://www.govinfo.gov/content/pkg/FR-2026-09-23/html/2026-19498.htm)
- [CBP September 28, 2026 guidance CSMS 70054007](https://content.govdelivery.com/accounts/USDHSCBP/bulletins/42cf077)

**Limitations:** FDA product codes do not establish HTSUS, CAS, origin under customs law, product patent/generic status, approved company exemptions, import values, licensing conditions or Section 232 duty. FDA may-proceed or refusal actions are not customs tariff decisions. The dashboard never assigns a tariff rate to source rows.

## Reproducible build

Run the website locally using the command below from repository root:

    python -m http.server 8000

Open http://localhost:8000 . The dashboard automatically loads its packaged data/fda_imports.json dataset.

For a fresh copy of the validated October 2026 dataset, run the [complete source workflow](.github/workflows/fda-full-month.yml), which:

1. Retrieves the four official FDA weekly members via validated ZIP byte ranges.
2. Streams each weekly compressed member to disk and checks CRC, size and SHA-256 integrity.
3. Parses every source row to build a complete selected-industry aggregate with a bounded 2,500-row reservoir sample per week.
4. Reconciles the four weekly aggregate cubes, preserves source provenance and publishes data/fda_imports.json.
5. Re-runs [validation tests](scripts/verify_demo.py) and checks source counts.

This pipeline is deliberately **pinned to October 2026**. Other months require verifying their weekly archive member inventory, calendar alignment and schema before adapting the workflow.

Other scripts: [monthly ZIP member inventory](scripts/fda_zip_range.py), [weekly full-member processor](scripts/build_fda_week.py), [month reconciler](scripts/combine_fda_month.py), and [CSV/ZIP export normalizer](scripts/prepare_fda.py). The legacy partial sample writes data/fda_partial_sample.json separately and cannot overwrite the full-cohort dashboard.

For manual FDA entry-table exports, use the website's Data & provenance tab to load a local CSV; individual FDA filtered exports are capped at 10,000 records. User-loaded file authenticity and completeness are not independently verified.

## Publish

[GitHub Pages deployment](.github/workflows/pages.yml) validates the dataset and publishes the static report if repository Settings > Pages is configured to use GitHub Actions.

Expected site URL once deployed: https://jhennessy-pharm3r.github.io/ImportDemo/

## Client positioning

The demo can identify reported FDA manufacturers and origins for selected drug- and biologic-related product-code groups. It cannot yet determine which of the partner's **600+ individual materials across 49 countries** require trade permissions or trigger U.S. tariffs. That requires the client's material list, verified CAS/HTSUS mappings, actual origin-destination pairs and country-specific regulation, customs entry information and expert review.

© Pharm3r — preliminary demonstration, not a legal, customs, export-control or insurance determination.
