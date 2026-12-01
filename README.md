# Pharm3r | U.S. FDA Import Intelligence Demo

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
