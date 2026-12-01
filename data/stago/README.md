# Diagnostica Stago group — full product/import scope

## Seed entities

`data/stago/establishments.csv` contains nine user-supplied FDA establishment identifiers, including separate Tcoag Ireland site FEIs. This is a user-supplied reconciliation list, not independently verified current FDA registrations. Do not merge FEIs solely on common name or city.

## Why the original tariff model does not fit

The existing demo ingests only pharma-related FDA industries 55–57 and 60–66 into the global dashboard. Diagnostica Stago primarily sells coagulation diagnostics, clinical laboratory instruments, reagents, controls, test kits and consumables. The previously modeled pharmaceutical Section 232 and Chapter 29/30 Annex I references cannot be treated as applicable duties for all Stago products.

Do not assign HTSUS or tariffs based solely on FDA product code, registered company, origin country, or the grouping of diagnostic equipment and reagents. Candidate HTS headings may include 3822, 9027 and 9018 depending on actual product design and technical documentation. Ten-digit USITC classification, customs origin, exclusions, applicable tariff measures, value and entry date must be established from independent customs documentation before calculating duties.

## Extract all FDA industries before filtering

1. Download official FDA Shipment Details monthly source ZIPs (not the filtered `data/history` JSON):
   - https://datadashboard.fda.gov/content/sdata/Shipment-Details-2026-08.zip
   - https://datadashboard.fda.gov/content/sdata/Shipment-Details-2026-09.zip
   - https://datadashboard.fda.gov/content/sdata/Shipment-Details-2026-10.zip
2. Run `python scripts/extract_stago_imports.py --zip Shipment-Details-2026-08.zip --zip Shipment-Details-2026-09.zip --zip Shipment-Details-2026-10.zip`.
3. Review `data/stago/extracted/confirmed_fei.csv` (exact site-ID evidence) and `name_review.csv` (unverified candidate relationships). Confirm the FEI field's actual semantic role (manufacturer/importer/shipper) before describing record relationships.
4. Compare manifest SHA-256 and `audit.json` scanned counts against the original monthly archive counts. Preserve archive names, source member names, original row columns, and dates.
5. Join confirmed FDA product codes to official device product classification and medical-device registration/listing records, keeping FDA code and registered product identity distinct from shipment product description. Also enrich from verified company product catalogues with an explicit unproven-product-to-import linkage flag.
6. Display this *separate* Stago cohort in the UI; do not replace or quietly inflate the existing pharmaceutical-only global denominators. Label full-industry Stago data and candidate matches clearly.

## Product taxonomy

- Coagulation/hemostasis instruments and point-of-care systems
- Assay reagents, IVD diagnostic kits, controls and calibrators
- Sample preparation, cuvettes, pipettes, containers and analyzer consumables
- Instrument modules, accessories, spare parts and maintenance products
- Other FDA-coded and non-device goods present in actual source records

Never infer that a product is imported simply because it is listed under an FDA registration, nor that a related supplier is a Stago subsidiary. Never infer legal tariff rates from country-policy eligibility.

## Status

Seed records and extraction code are committed. Source ZIP files have **not** yet been processed in this change; therefore no counts, countries, product totals or commercial import associations from this extractor are asserted. Full-site integration and tariff-specific customs classification remain outstanding.

## Expanded corporate footprint and long-range FDA coverage — December 1, 2026

The group-wide facility registry contains 40 source-linked name/address records across 20 countries/territories. Nine contain user-supplied FEIs. The other 31 are candidate site/office addresses from Stago company directories, **not 31 newly confirmed FDA-registered establishments**. Different addresses can reflect the same FEI, relocations, sales offices or shared industrial sites.

### Committed research and ingestion files

- `data/stago/facility_registry.json` — current/alternate site addresses, roles, country, official links, FEI when supplied, evidence status.
- `data/stago/corporate_history.json` — acquisition timeline and address variants. DSRV, Tcoag and HemoSonics predecessors must be joined only for evidence-backed ownership periods.
- `scripts/build_stago_historical.py` — discovers earliest and latest monthly archive from FDA's official source manifest and extracts original records across **all FDA industries**, exact manufacturer FEI matches separately from manufacturer-name and filer-name review queues. ZIP CRC, source hashes and source row counts are retained.
- `scripts/build_stago_regulatory.py` — bulk scans all officially advertised device registration/listing, 510(k), PMA, recall, enforcement and classification ZIPs via api.fda.gov/download.json; source counts and SHA-256 checked, new FEIs written to a review queue.
- `scripts/verify_stago_registry.py` — integrity checks for site count, source URLs, known FEI preservation and acquisition milestones.
- `.github/workflows/stago-history.yml` and `.github/workflows/stago-regulatory.yml` — attempt actual source ingestion on branch push, without modifying the existing pharmaceutical dashboard population.

Run official monthly archive discovery with `python scripts/build_stago_historical.py --discover`, then process a specific month with `python scripts/build_stago_historical.py --year 2026 --month 10`. To run bulk FDA regulatory extraction, install `ijson` and run `python scripts/build_stago_regulatory.py`.

**History coverage:** Current ImportDemo imported Aug–Oct 2026 pharma-only FDA product lines; the archive extractor now scans all product categories for any month the FDA official monthly manifest exposes. The supplied CI workflow starts with earliest available, latest available and 2026-10 months; it does **not** claim to have ingested every intervening month. FDA import refusal historical archives go back to 2002, but only document refused lines. FDA device recalls include a documented Stago record in 2002; 510(k) and PMA records have older decision dates. Device registration listing is a current-view dataset, not a complete temporal FEI ledger. Historical FDA inspection classifications, individual 483s, warning letters and UDI/GUDID remain additional independent reconciliation sources.

**Evidence boundaries:** manufacturer FEI in an FDA import line identifies a reported manufacturer, not necessarily the importer of record; filer legal name does not prove importer or subsidiary ownership; direct device registration/510(k)/recall matches do not prove a product was imported. The 40 site-address records must not be reported as 40 importing establishments. No HTSUS or legal duties are inferred from FDA codes, countries or these group relationships.

**Validated extract status:** No actual source archive extraction outputs or completed CI run have been observed in the feature branch as of this update. Source download, cohort counts, newly discovered FEIs and browser UI integration must be verified before merger.
