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
