# Pharm3r | U.S. Import Intelligence

A preliminary **client-facing, single-page interactive report** exploring the geographic and operational exposure of FDA-regulated product imports into the United States.

**Source dashboards**
- [FDA Imports Entry Data Search](https://datadashboard.fda.gov/oii/cd/impentry-table.htm) (FDA entry fields and CSV download; individual search download capped at 10,000 rows).
- [FDA Import Shipment Details](https://datadashboard.fda.gov/oii/cd/imports-shipment-details.htm) (monthly official raw ZIP files).
- FDA's actual monthly file manifest: https://datadashboard.fda.gov/content/sdata/shipment-data.json

**Status (2026-12-01)**

- Responsive interactive dashboard at [index.html](index.html), with country, product, manufacturer and disposition filtering.
- Drill-down record explorer, CSV export, source metadata, and an explicit limitations page.
- Offline CSV/ZIP processing script with SHA-256 source checksums, row counters and exact duplicate handling.
- Source endpoint tested against official FDA site using GitHub Actions; October 2026 monthly ZIP exists and supports byte-range requests.
- A real, provenance-carrying **partial FDA October 2026 sample** is bundled in `data/fda_imports.json` and loads automatically. The synthetic fixtures appear only as a fallback when that official file is unavailable.
- Validated source subset: 16,777,216 bytes of the official October ZIP (WEEK-43.csv), 206,339 inspected CSV rows, 2,454 drug/biologics candidate records in the scanned prefix, and 2,000 published non-duplicate source-order records; 45 origin countries and 641 manufacturer FEIs. **This is a biased partial subset, not an October monthly population.**
- GitHub Pages workflow included. The repository owner must enable Pages and select **GitHub Actions** as deployment source under Settings → Pages if the Pages creation API is unavailable.

## Load real FDA export directly (browser)

1. Open FDA [Imports Entry Data Search](https://datadashboard.fda.gov/oii/cd/impentry-table.htm).
2. Specify an initial search, e.g. fiscal year and country, then click **Download Dataset**.
3. Export CSV, noting **the 10,000 record download cap**, selected filter window and export date.
4. Open the dashboard's **Data & provenance** section and select the exported CSV.
5. Review its import counts; optionally export filtered rows from the **Shipment explorer**.

No server receives uploaded files; parsing and filtering run in your browser. A local browser file import is an analyst-provided extract rather than independently authenticated direct FDA retrieval.

## Prepare official raw data for automatic loading

To use one or more downloaded FDA CSV/ZIP extracts:

```bash
python scripts/prepare_fda.py data/raw/fda_export.csv --output data/fda_imports.json --source-exported-at 2026-12-01
python scripts/verify_demo.py
```

Commit a prepared JSON only after verifying source URL, date, file identity, coverage and fields. The dashboard loads **data/fda_imports.json** automatically if present. The default cap is 50,000 distinct rows for browser performance, so totals are not full-universe counts when capped. The script reports input, accepted, rejected, duplicate, published and truncated counts.

The preparation script accepts ZIP containers with CSV or TXT members and does not automatically access external download endpoints. Use official download links from the FDA manifest; do not substitute unauthenticated third-party mirror datasets. Monthly ZIPs can be hundreds of MB (October 2026 ~619 MB as listed by FDA), so do not commit raw ZIPs to this GitHub repository.

## Analytical cautions

**Do not misrepresent FDA import entry records as tariff exposure or export-controls data.** An FDA entry's product category, origin, reported manufacturer, code and disposition are not an HTS code, CAS number, CBP entry valuation, patent status, country-specific export permit, or Section 232 determination.

- Entries are rows/product lines. Multiple lines can have one shipment ID. A row count is not a unique physical shipment count.
- FDA final dispositions cannot substitute for customs entry status or tariff payment.
- Partial extracts are not complete shipment statistics. Annual or national aggregates require full data and a reconciled denominator.
- Controlled materials need validated CAS/UNII, exporter/recipient, end use, country pair, control-list entry and licensing exemptions.
- Section 232 analysis needs independently verified HTSUS and rules as of entry date, along with product attributes and exemptions.
- FDA import-entry data alone cannot reconstruct the partner's inventory of 600+ materials across 49 countries.

## Verify and deploy

GitHub Actions workflows:
- [fda-probe.yml](.github/workflows/fda-probe.yml) verifies FDA public endpoints and official download manifest. It runs on workflow edits and can also be started manually. It performs no server-side data ingestion and should not be presented as a completed dataset import.
- [pages.yml](.github/workflows/pages.yml) runs data normalization tests and attempts a Pages deployment. If the Pages API reports a permissions error, go to repository **Settings → Pages → Build and deployment → Source: GitHub Actions**, then rerun the Pages workflow.

For local preview: `python -m http.server 8000` and open http://localhost:8000 .

## Preliminary client story

1. Identify countries, manufacturers and FDA products represented in actual shipment activity.
2. Screen potentially concentrated origins and high-frequency FDA non-release dispositions.
3. Review facility FEIs and manufacturer networks for alternative sourcing and regulatory history.
4. Join independently verified tariff/export-control datasets only as a subsequent enrichment layer.

© Pharm3r preliminary demonstration. Public FDA source material, with explicit provenance and coverage checks.
