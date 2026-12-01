# Pharm3r | Preliminary U.S. FDA Import Intelligence Report

**FDA October 2026 source archive**  |  **Prepared December 1, 2026**  |  **Public regulatory data**

## Executive findings

The full official monthly ZIP was processed from all four weekly CSV members. The report examines FDA entry/document/line records in product-code industries associated with drug manufacturing, antibiotics, biologics and pharmaceutical necessities. It does not classify legally controlled exports, patented drugs, specific APIs or tariff liability.

| Measure | Result |
| --- | --- |
| All FDA source records scanned | 12,883,298 |
| Selected FDA-industry product-line records | 89,155 |
| Distinct reported origin countries or territories | 107 |
| Distinct manufacturer FEIs | 8,868 |
| Industry 54 source rows excluded pending program-level classification | 38,159 |
| Record-level sample published for exploration | 10,000 |
| Fully verified weekly source files | 4 / 4 |

## Reported origin countries

Counts represent FDA lines in the selected industry-code cohort. This is not a breakdown of imports by value or quantity; U.S.-origin FDA lines may appear.

| FDA-reported origin | FDA lines | Share of selected cohort |
| --- | --- | --- |
| United States (US) | 29,362 | 32.9% |
| India (IN) | 18,157 | 20.4% |
| Canada (CA) | 8,814 | 9.9% |
| China (CN) | 7,202 | 8.1% |
| Germany (DE) | 4,322 | 4.8% |
| Mexico (MX) | 4,086 | 4.6% |
| Taiwan (TW) | 2,890 | 3.2% |
| France (FR) | 2,240 | 2.5% |
| Italy (IT) | 1,462 | 1.6% |
| United Kingdom (GB) | 1,113 | 1.2% |
| Ireland (IE) | 965 | 1.1% |
| Spain (ES) | 847 | 1.0% |
| Switzerland (CH) | 740 | 0.8% |
| Japan (JP) | 633 | 0.7% |
| South Korea (KR) | 605 | 0.7% |

## FDA commodity categories

These are **broad FDA industry groups**, not CAS-identified materials. Pharmaceutical necessities may include non-drug articles.

| FDA category | FDA lines | Share of selected cohort |
| --- | --- | --- |
| Drug products | 75,667 | 84.9% |
| Biologics | 6,690 | 7.5% |
| Pharmaceutical necessities | 4,570 | 5.1% |
| Antibiotics | 2,228 | 2.5% |

## FDA action types

FDA may-proceed, release, refusal and hold are FDA processing events; they are **not CBP tariff decisions**, customs clearance rates, or a causal finding about supplier quality.

| FDA action category | FDA lines | Share of selected cohort |
| --- | --- | --- |
| FDA may proceed | 86,904 | 97.5% |
| FDA release | 1,069 | 1.2% |
| FDA refusal | 789 | 0.9% |
| Cancelled / other | 392 | 0.4% |
| Other / unclassified | 1 | 0.0% |

## Source week distribution

Source-file weeks cross month boundaries. Among the selected-industry records with an action date, the observed date span is 2026-09-28 to 2026-10-25. Do not interpret these weekly counts as arrival-month import volume.

| Source file week | FDA lines | Share |
| --- | --- | --- |
| W40 | 20,774 | 23.3% |
| W41 | 22,432 | 25.2% |
| W42 | 21,382 | 24.0% |
| W43 | 24,567 | 27.6% |

## Most frequent reported manufacturers

Reported names and FEIs are unnormalized FDA source identities; these are **not** ultimate-parent company rollups. This ranking reflects line frequency, not import value.

| Manufacturer as reported | FEI | Reported manufacturer country | FDA lines |
| --- | --- | --- | --- |
| CareFusion 213, LLC | 3004932373 | US | 19,579 |
| Medline Industries, LP | 3011508621 | US | 3,338 |
| Apollo Health And Beauty Care, Inc. | 3003173295 | CA | 2,672 |
| Lights Medical Manufacture Co., Ltd | 3005310494 | CN | 2,345 |
| Changzhou Maokang Medical Products Co., Ltd | 3010623099 | CN | 1,933 |
| Nice-Pak Products LLC | 1025121 | US | 1,735 |
| Mission Hills, S.A. de C.V. | 3001119986 | MX | 1,392 |
| Miltenyi Biotec Gmbh | 3004112148 | DE | 940 |
| Genetex International | 3009514084 | TW | 824 |
| Jubilant Draximage Inc. | 3009003838 | CA | 823 |
| Professional Disposables International, Inc. | 2411192 | US | 629 |
| GOJO Industries LLC | 1519176 | US | 628 |
| Attitude | 3013514974 | CA | 567 |
| Boiron | 3004611192 | FR | 559 |
| Berry Plastics Canada Inc | 3007360896 | CA | 482 |

## Most frequent FDA product codes

These classifications are **not HTSUS tariff codes** and do not establish API, CAS or patent status.

| FDA code | Reported product description | FDA lines |
| --- | --- | --- |
| 62HBK99 | ANTI-MICROBIAL N.E.C. | 10,938 |
| 62FBK99 | ANTI-INFECTIVE, TOPICAL N.E.C. | 6,788 |
| 62FAL34 | POVIDONE IODINE (ANTI-INFECTIVE, TOPICAL) | 3,699 |
| 62HAL05 | ETHYL ALCOHOL (ANTI-MICROBIAL) | 2,697 |
| 57VH99 | IN-VITRO DIAG PRODUCTS, N.E.C. | 2,497 |
| 62FAY23 | ISOPROPYL ALCOHOL (ANTI-INFECTIVE, TOPICAL) | 2,023 |
| 61LBK14 | CHLORHEXIDINE GLUCONATE | 1,730 |
| 63RAY04 | SODIUM FLUORIDE (DENTAL CARIES PROPHYLACTIC) | 1,349 |
| 62FAK34 | POVIDONE IODINE (ANTI-INFECTIVE, TOPICAL) | 1,253 |
| 62FAK23 | ISOPROPYL ALCOHOL (ANTI-INFECTIVE, TOPICAL) | 850 |
| 55RP99 | PHARMACEUTIC NECESSITIES, N.E.C. | 810 |
| 62FBL34 | POVIDONE IODINE (ANTI-INFECTIVE, TOPICAL) | 703 |
| 64AAL99 | DISINFECTANT N.E.C. | 685 |
| 65NCY64 | SODIUM IODIDE I 131 (RADIOACTIVE AGENT) | 654 |
| 62FAL23 | ISOPROPYL ALCOHOL (ANTI-INFECTIVE, TOPICAL) | 638 |

## Source audit and reproducibility

The monthly ZIP was indexed through the FDA public shipment manifest. Each complete weekly compressed member was fetched and validated using ZIP CRC32, uncompressed size, and compressed/uncompressed SHA-256 digests. The per-week selected-cohort counts sum to the published month aggregate.

| Source member | All FDA lines | Selected industry lines | Integrity | Compressed SHA-256 prefix |
| --- | --- | --- | --- | --- |
| WEEK-40.csv | 3,109,538 | 20,774 | Pass | 9fb4fc1c8fd27422… |
| WEEK-41.csv | 3,205,535 | 22,432 | Pass | 9a9805525747e94b… |
| WEEK-42.csv | 3,322,712 | 21,382 | Pass | 4fe4f90fd1a57f38… |
| WEEK-43.csv | 3,245,513 | 24,567 | Pass | db68a434ab7544fe… |

Official source: https://datadashboard.fda.gov/content/sdata/Shipment-Details-2026-10.zip

Manifest: https://datadashboard.fda.gov/content/sdata/shipment-data.json

Dataset and full member digests: [data/fda_imports.json](../data/fda_imports.json)

## U.S. Section 232 tariff context

Proclamation 11020 (April 2, 2026) and its September 2026 Commerce/CBP implementation notices cover specified patented pharmaceuticals, related active pharmaceutical ingredients and key starting materials, subject to multiple product, company, country and use-based conditions. The FDA import database does not contain sufficient customs information to assign a covered HTSUS heading or a legally valid rate.

- [Proclamation 11020, Federal Register](https://www.govinfo.gov/content/pkg/FR-2026-04-09/html/2026-06956.htm)
- [September 23, 2026 Commerce implementing guidance](https://www.govinfo.gov/content/pkg/FR-2026-09-23/html/2026-19498.htm)
- [September 28, 2026 CBP customs guidance](https://content.govdelivery.com/accounts/USDHSCBP/bulletins/42cf077)

## Pharm3r opportunity and next data joins

The observed manufacturer FEIs and FDA product codes can be linked to Pharm3r facility, company and pharmaceutical product intelligence, subject to entity-resolution and regulatory evidence validation. A credible assessment of the partner's **600+ materials across 49 countries** requires the actual material inventory, CAS/UNII identifiers, manufacturer/supplier linkage, the origin-to-destination flow matrix, verified HTSUS classification, applicable export-control lists, customs transaction facts and exemption documentation.

## Limitations

- Complete **October FDA source archive**, not an exhaustive enumeration of customs entries or a count of all physical shipments in October.
- Categories come from FDA product-code prefixes; industry 54 is excluded because drug status is ambiguous.
- Counts and percentage shares are within the **89,155-line selected-industry cohort** and must not be generalized to all U.S. imports.
- Individual explorer records are a 10,000-line stratified-by-week reservoir sample; percentage figures above use **full-cohort counts**, not that sample.
- A may-proceed or refusal record does not establish final tariff treatment, legal export restrictions or an insurer's loss exposure.
- This work is preliminary supply-chain intelligence, not a legal, customs, export-licensing or insurance underwriting determination.
