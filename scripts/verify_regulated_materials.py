#!/usr/bin/env python3
"""Regression checks for source-driven Regulated Materials & Trade Exposure demo."""
import collections
import json
import pathlib
import re

ROOT=pathlib.Path(__file__).resolve().parents[1]
def load(path):
    file=ROOT/path
    assert file.is_file(),f"Required public source missing: {path}"
    return json.loads(file.read_text(encoding="utf-8"))
fac=load("data/stago/facility_registry.json")
catalogue=load("data/stago/catalogues/product_master.json")
reg=load("data/stago/regulatory/product_index.json")
udi=load("data/stago/udi/catalogue.json")
mat=load("data/regulated/materials_reference.json")
evidence=load("data/regulated/stago_product_material_evidence.json")
sources=load("data/regulated/source_registry.json")
sds=load("data/stago/sds/index.json")
importers=load("data/stago/importer_relationships/normalized.json")
crosswalk=load("data/regulated/stago_fda_code_crosswalk.json")
historical_composition=load("data/regulated/stago_historical_fda_composition.json")
recent_composition=load("data/regulated/stago_recent_fda_composition.json")
refusal_evidence=load("data/stago/refusals/public_evidence.json")
original_fda_docs=load("data/stago/fda_documents/manifest.json")
candidate_feis=load("data/stago/facility_candidate_feis.json")
candidate_fda_current=load("data/stago/importer_relationships/candidate_fei_reconciliation.json")
archive_coverage=load("data/stago/historical/coverage.json")
months=[x["manifest"] for x in archive_coverage.get("archive_audits",[])] or [load("data/stago/historical/2016-01.json"),load("data/stago/historical/2026-10.json")]
import_lines=load("data/regulated/stago_import_lines.json")
assert len(fac["facilities"])==fac["count"]>=41
feis={str(x["fei"]) for x in fac["facilities"] if x.get("fei")}
assert len(feis)>=10 and "3005261996" in feis
assert catalogue["distinct_latest_reference_numbers"]==len(catalogue["products"])>50
refs=[x["reference_number"] for x in catalogue["products"]]
assert len(refs)==len(set(refs)),"One row per catalog reference in current materialized master"
for p in catalogue["products"]:
    assert len(p["source_pdf_sha256"])==64
    assert p["source_page"]>0 and p["source_year"] in (2024,2025)
    assert p["import_shipment_link_status"]=="not_verified"
# PDF detail table must win over the separate calibration/control summary.
byref={x["reference_number"]:x for x in catalogue["products"]}
assert byref["00594"]["product_name"].startswith("Staclot LA 20"),byref["00594"]
assert byref["00600"]["product_name"]=="Staclot LA",byref["00600"]
assert byref["00339"]["product_name"].startswith("STA-Staclot DRVV Screen 2")
assert byref["01139"]["product_name"]=="Pool Norm"
assert reg["counts"]["distinct_fei_proprietary_name_code_k_combinations"]==len(reg["registered_products"])>300
assert reg["counts"]["matched_510k_records"]==len(reg["direct_510k"])>=30
assert udi["matched_distinct_record_keys"]==len(udi["records"])>=150
ids={m["id"] for m in mat["materials"]}
assert len(ids)==len(mat["materials"])>=12
assert evidence["record_count"]==len(evidence["evidence"])>=8
for e in evidence["evidence"]:
    assert e["material_id"] in ids
    assert e["product_reference"] in byref,("Unknown catalogue reference",e["product_reference"])
    assert e["import_shipment_confirmed"] is False
    assert e["source_url"].startswith("https://")
recorded=[e for e in evidence["evidence"] if e["evidence_status"].startswith("documented")]
assert recorded,"No documented manufacturer source evidence"
plasma=next(x for x in evidence["evidence"] if x["product_reference"]=="01139")
assert plasma["material_id"]=="mat-human-plasma" and plasma["evidence_status"]=="documented_presence"
assert all(not e["evidence_status"].startswith("documented") for e in evidence["evidence"] if e["material_id"]=="mat-russell-viper-venom")
assert not any(e["material_id"] in ("mat-barbital","mat-sodium-barbital") for e in evidence["evidence"])
assert all(not item.get("import_shipment_confirmed",False) for item in udi["records"])
assert sds["verified_list_count"]==2 and sds["total_index_rows"]==len(sds["records"])==118
assert sds["unique_catalogue_references"]==len({x["catalogue_reference"] for x in sds["records"]})==73
assert sds["actual_SDS_documents_downloaded"]==0
assert all(x["SDS_downloaded"] is False and x["regulated_material_presence_verified"] is False for x in sds["records"])
assert importers["declared_regulatory_source_rows"]==303
assert importers["distinct_manufacturer_FEI_importer_registration_pairs"]==len(importers["records"])==4
assert all(x["actual_customs_importer_of_record_confirmed"] is False and
           x["product_specific_imports_confirmed"] is False for x in importers["records"])
assert len({x["importer_fda_registration_key"] for x in importers["records"]})==1
assert historical_composition["fda_k_number"]=="K061805"
assert len(historical_composition["direct_composition"])==4
assert all(x["material_id"] in ids for x in historical_composition["direct_composition"])
assert historical_composition["current_product_composition_verified"] is False
assert historical_composition["physical_shipment_verified"] is False
assert crosswalk["exact_fei_and_product_code_overlap_lines"]==len(crosswalk["links"])>=98
assert crosswalk["raw_confirmed_FDA_line_rows"]==len(import_lines["confirmed"])>=188
assert crosswalk["unique_product_imports_confirmed"]==0
assert all(x["evidence_grade"]=="D_company_commodity" and
           x["specific_commercial_product_import_verified"] is False for x in crosswalk["links"])
assert recent_composition["original_fda_510k"]=="K260214"
assert len(recent_composition["direct_composition"])==2
assert {x["material_id"] for x in recent_composition["direct_composition"]} == {
    "mat-bovine-factor-xa", "mat-chromogenic-substrate"}
assert all(x["material_id"] in ids for x in recent_composition["direct_composition"])
assert recent_composition["assay_analytes_not_ingredients"][0]["ingredient_presence_asserted"] is False
assert recent_composition["source_pdf_sha256"] == next(x["pdf_sha256"] for x in original_fda_docs["documents"] if x["k_number"]=="K260214")
assert original_fda_docs["verified_FDA_PDF_count"]>=28
assert refusal_evidence["direct_known_FEI_refusal_line_rows"]==len(refusal_evidence["records"])==2
assert refusal_evidence["name_only_review_rows"]==0
assert len(refusal_evidence["verified_source_archive_groups"])==4
assert len(refusal_evidence["blocked_archive_groups"])==2
assert all(x["source_zip_sha256"] and len(x["source_zip_sha256"])==64 for x in refusal_evidence["records"])
assert {x["manufacturer_fei"] for x in refusal_evidence["records"]} == {"3003565434","3009022753"}
assert len(candidate_feis["records"])==candidate_feis["additional_distinct_candidate_FEIs"]==5
assert sum(x["line_rows"] for x in candidate_feis["records"])==9
assert candidate_fda_current["candidate_FEIs"]==5
assert candidate_fda_current["candidate_current_registry_matches"]==0
assert archive_coverage["verified_month_count"]==len(archive_coverage["verified_months"])>=2
assert archive_coverage["required_month_count"]==len(archive_coverage["required_periods"])>=130
assert set(archive_coverage["verified_months"]) | set(archive_coverage["missing_or_failed_months"]) == set(archive_coverage["required_periods"])
assert not set(archive_coverage["verified_months"]) & set(archive_coverage["missing_or_failed_months"])
assert archive_coverage["partial"]==bool(archive_coverage["missing_or_failed_months"])
assert set(import_lines["summary"]["source_periods"])==set(archive_coverage["verified_months"])
assert len({x["evidence_id"] for x in import_lines["confirmed"]+import_lines["review"]})==len(import_lines["confirmed"])+len(import_lines["review"])
assert len(import_lines["confirmed"])==archive_coverage["aggregate_source_rows"]["confirmed_manufacturer_fei"]
expanded_candidates=load("data/regulated/stago_historical_fei_review.json")
assert set(expanded_candidates["source_periods"])==set(archive_coverage["verified_months"])
assert expanded_candidates["additional_distinct_candidate_FEIs"]==len(expanded_candidates["records"])
assert sum(x["line_rows"] for x in expanded_candidates["records"])==expanded_candidates["original_unresolved_candidate_name_lines"]
assert not {str(x["fei"]) for x in expanded_candidates["records"]}&feis
review_by_id={x["evidence_id"]:x for x in import_lines["review"]}
for x in expanded_candidates["records"]:
    assert x["line_rows"]==len(x["source_evidence_ids"])
    assert all(review_by_id[e]["match_type"]=="manufacturer_name_review" and str(review_by_id[e]["reported_manufacturer_fei"])==str(x["fei"]) for e in x["source_evidence_ids"])
assert len(import_lines["review"])==archive_coverage["aggregate_source_rows"].get("manufacturer_name_review",0)+archive_coverage["aggregate_source_rows"].get("filer_name_review",0)
assert sum(x["counts"]["source_rows_scanned"] for x in months)==archive_coverage["aggregate_source_rows"]["source_rows_scanned"]
assert "stago-k260214-2026" in {x["id"] for x in sources["sources"]}
assert "stago-historical-candidate-feis" in {x["id"] for x in sources["sources"]}
assert len(sources["sources"])>=25
for s in sources["sources"]:
    assert s["url"].startswith("https://")
    if s["status"] in ("not_ingested","pending_validation","pending_bulk_reconciliation"):
        assert s.get("source_rows") is None,("Incomplete source has fabricated count",s)
for s in months:
    assert all(m["crcValidated"] for m in s["source_members"])
    assert s["counts"]["source_rows_scanned"]==sum(x["rows_scanned"] for x in s["source_members"])
    assert s["counts"].get("confirmed_manufacturer_fei",0)==sum(x["confirmed_fei"] for x in s["source_members"])
    assert s["counts"]["total_matched_and_review_rows"]==sum(x["confirmed_fei"]+x["name_or_filer_review"] for x in s["source_members"])
    assert s["official_archive_url"].startswith("https://datadashboard.fda.gov/")
    assert all(len(x["sourceMemberCompressedSha256"])==64 for x in s["source_members"])

# Verified recovery reference datasets: no unsupported promotion.
charge=load("data/regulated/refusal_charge_reference.json")
assert charge["status"]=="verified_official_current_reference"
assert len(charge["source_sha256"])==64 and charge["source_rows"]>=287
assert set(charge["requested_charge_ids"])==set(charge["matched_charge_ids"])
assert not charge["unmatched_charge_ids"]
assert all(not r["historical_charge_text_verified"] for r in charge["records"])
assert {str(i) for row in refusal_evidence["records"] for i in re.findall(r"\d+",row["refusal_charge_ids"])}<=set(charge["matched_charge_ids"])
htsref=load("data/regulated/hts_reference.json")
assert htsref["status"]=="verified_current_export"
assert htsref["reference_rows"]==len(htsref["records"])
assert htsref["statistical_10_digit_rows"]==sum(len(r["digits"])==10 for r in htsref["records"])
assert all(not r["product_assignment_verified"] and not r["pga_flag_verified"] for r in htsref["records"])
assert len({r["digits"] for r in htsref["records"]})==len(htsref["records"])
assert all(len(s["source_sha256"])==64 for s in htsref["sources"])
dated=load("data/regulated/stago_catalogue_history.json")
assert dated["candidate_count"]==len(dated["records"])==sum(dated["by_status"].values())
assert len({(r["edition_id"],r["reference_number"]) for r in dated["records"]})==len(dated["records"])
assert all(not r["current_product_identity_verified"] and not r["ingredient_or_shipment_verified"] for r in dated["records"])
assert all(len(r["source_pdf_sha256"])==64 and r["source_page"]>0 for r in dated["records"])
expanded_registry=load("data/regulated/stago_candidate_registry_review.json")
assert expanded_registry["status"]=="verified_current_registry_check"
assert expanded_registry["candidate_FEIs"]==len(expanded_registry["records"])
assert expanded_registry["candidate_current_registry_matches"]==sum(bool(r["current_fda_registration_match_count"]) for r in expanded_registry["records"])
assert all(not r["group_ownership_and_current_operation_verified"] for r in expanded_registry["records"])
assert set(r["fei"] for r in expanded_registry["records"])<=set(r["fei"] for r in expanded_candidates["records"])
print("PASS: exact charge reference, official HTS nomenclature, dated catalogue observations and expanded FEI check")

page=(ROOT/"regulated-materials.html").read_text(encoding="utf-8")
script=(ROOT/"regulated-materials.js").read_text(encoding="utf-8")
assert "Regulated Materials &amp; Trade Exposure" in page
assert "regulated-materials.js" in page and "regulated-materials.css" in page
assert "data/regulated/source_registry.json" in script
for term in ("overview","company","products","materials","dea","animal","imports","timeline","sources","stago"):
    assert f'data-tab="{term}"' in page
assert "countryMap" in script and "hashchange" in script and "popstate" in script
assert "Manufacturer + FDA code overlaps" in script
assert "Evidence grade D" in script
assert "No verified commercial SKU or HTSUS assignment" in script
assert "Original FDA archive" in script
assert "K260214" in script and "bovine Factor Xa" in script
print(json.dumps({
    "facilities":len(fac["facilities"]),"known_feis":len(feis),
    "catalogue_references":len(catalogue["products"]),
    "UDI_device_ids":len(udi["records"]),
    "FDA_registered_product_combinations":len(reg["registered_products"]),
    "510k_records":len(reg["direct_510k"]),
    "regulated_material_references":len(mat["materials"]),
    "curated_evidence_relationships":len(evidence["evidence"]),
    "verified_archive_periods":[x["month"] for x in months],
    "verified_manufacturer_FEI_line_rows":sum(x["counts"].get("confirmed_manufacturer_fei",0) for x in months),
    "source_definitions":len(sources["sources"]),
    "FDA_importer_declared_rows":importers["declared_regulatory_source_rows"],
    "unique_registered_importer_pairs":len(importers["records"]),
    "hazardous_kit_SDS_index_rows":len(sds["records"]),
    "historical_verified_510k_reagent_components":len(historical_composition["direct_composition"]),
    "FDA_manufacturer_code_overlap_lines":len(crosswalk["links"]),
    "documented_K260214_2026_reagent_components":len(recent_composition["direct_composition"]),
    "historical_original_FDA_refusal_FEI_line_rows":len(refusal_evidence["records"]),
    "refusal_source_archives_verified":len(refusal_evidence["verified_source_archive_groups"]),
    "refusal_source_archives_blocked":len(refusal_evidence["blocked_archive_groups"]),
    "original_FDA_510k_PDFs_verified":original_fda_docs["verified_FDA_PDF_count"],
    "historical_additional_FEI_candidates":len(candidate_feis["records"]),
    "historical_FEI_candidates_registered_now":candidate_fda_current["candidate_current_registry_matches"],
    "verified_FDA_import_months":archive_coverage["verified_month_count"],
    "missing_FDA_import_months":len(archive_coverage["missing_or_failed_months"]),
    "status":"PASS"
},indent=2))

# Additional dated material-family evidence cannot become a current REF or shipment assertion.
family=load("data/regulated/stago_fda_family_material_evidence.json")
assert family["record_count"]==len(family["records"])>=4
assert family["source_documents"]==len({x["fda_k_number"] for x in family["records"]})
for row in family["records"]:
    assert set(row["material_ids"])<=ids
    assert set(row["associated_modern_catalogue_refs_review_only"])<=set(refs)
    assert row["source_pdf_sha256"]==next(x["pdf_sha256"] for x in original_fda_docs["documents"] if x["k_number"]==row["fda_k_number"])
    assert not any(row[k] for k in ("exact_current_REF_formulation_verified","physical_shipment_verified","biological_geographic_origin_verified","permit_or_exemption_verified"))
print("PASS: additional dated FDA family evidence and strict non-promotion")

archive=htsref["historical_archive_documents"]
assert archive["requested_chapter_documents"]==archive["verified_chapter_documents"]==len(archive["records"])==10
assert len({(x["release"],x["chapter"]) for x in archive["records"]})==10
for row in archive["records"]:
    assert row["status"]=="verified_dated_official_chapter_pdf" and len(row["source_sha256"])==64 and row["release_header_pages"]
    assert all(not x["rate_text_verified"] and not x["product_assignment_verified"] for x in row["records"])
print("PASS: historical original HTS archive provenance")

# Verified dated PDF source columns; strict independent current-edition crosscheck.
hist_rates=load("data/regulated/hts_normalized_history.json")
assert hist_rates["benchmark"]["status"]=="PASS"
assert not hist_rates["benchmark"]["mismatches"]
assert hist_rates["benchmark"]["pdf_statistical_codes"]==94
assert hist_rates["benchmark"]["duty_column_comparisons"]==282
assert hist_rates["complete_extracted_chapter_documents"]==hist_rates["requested_chapter_documents"]==10
assert hist_rates["release_count"]==len(hist_rates["releases"])==5
assert hist_rates["statistical_rows"]==sum(len(x["records"]) for x in hist_rates["releases"])==470
for release in hist_rates["releases"]:
    assert len(release["records"])==len({r["digits"] for r in release["records"]})==94
    for r in release["records"]:
        assert r["digits"]==re.sub(r"\D","",r["htsus"]) and len(r["digits"])==10
        assert all(r["published_duty_columns"][k] for k in ("general","other"))
        assert r["source_pdf_sha256"] in {s["sha256"] for s in release["source_documents"]}
        assert r["source_pdf_page"]>0 and r["historical_pdf_column_extraction_benchmarked"]
        assert r["rate_text_verified"]==(release["release"]=="2026HTSRev23")
        assert not r["product_assignment_verified"] and not r["applicable_duty_verified"]
assert dated["by_status"].get("source_page_unresolved",0)==0
assert byref["59022"]["product_name"]=="STA Compact Max3"
assert byref["86938"]["product_name"]=="ST Genesia - Research Use Only; not for use in diagnostic procedures"
assert all(r.get("source_block_review_completed") for r in dated["records"] if r["edition_id"]=="ca-2025" and r["reference_number"] in {"59004","59022","86938"})
assert "Completion gates" in script and "Dated tariff rate-column comparison" in script
print("PASS: 470 dated tariff source rows, 282 independent benchmark comparisons, and exact catalogue order blocks")
