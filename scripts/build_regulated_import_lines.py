#!/usr/bin/env python3
"""Normalize verified FDA original Stago entry/DOC/product line evidence.

Input is the compressed, SHA-256-validated complete-member extraction, not the
pharmaceutical-only historical ImportDemo cube. Exact original manufacturer
FEI matches and name-only review candidates never share evidence status.
No product SKU, imported material, customs HTSUS or tariff is invented.
"""
import collections
import datetime as dt
import gzip
import hashlib
import json
import pathlib

ROOT=pathlib.Path(__file__).resolve().parents[1]
SOURCE=ROOT/"data/stago/historical"
OUT=ROOT/"data/regulated"
PERIODS=("2016-01","2026-10")
KEYS=("Entry/DOC/Line","Manufacturer FEI Number","Manufacturer Legal Name",
      "Product Code","Product Code Description","Country Of Origin",
      "Arrival Date","Submission Date","Final Disposition Activity Description",
      "Final Disposition Activity Date","Manufacturer ISO Country Code",
      "Filer Legal Name","Port of Entry Distrct Abrvtn")
def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1<<20),b""):h.update(block)
    return h.hexdigest()
def main():
    confirmed=[];review=[];audits=[]
    by_origin=collections.Counter()
    by_fei=collections.Counter();by_code=collections.Counter()
    total_source_rows=0;by_month=collections.Counter()
    for month in PERIODS:
        manifest=json.loads((SOURCE/(month+".json")).read_text(encoding="utf-8"))
        gz=SOURCE/(month+".jsonl.gz")
        assert gz.exists(),f"Missing source-backed original FDA extraction {month}"
        assert digest(gz)==manifest["compressed_rows_sha256"],f"SHA mismatch {month}"
        assert all(x["crcValidated"] for x in manifest["source_members"])
        source_count=0;types=collections.Counter()
        with gzip.open(gz,"rt",encoding="utf-8") as f:
            for line in f:
                if not line.strip():continue
                item=json.loads(line);raw=item["record"]
                assert item["source_archive_period"]==month
                status=item["match_type"]
                assert status in ("confirmed_manufacturer_fei","manufacturer_name_review","filer_name_review")
                source_count+=1;types[status]+=1
                site_fei=(raw.get("Manufacturer FEI Number") or "").strip()
                key=":".join([month,item["source_member"],str(item["source_csv_line"])])
                normalized={"evidence_id":"FDA-STAGO-"+hashlib.sha256(key.encode()).hexdigest()[:16],
                    "archive_month":month,"source_archive_url":manifest["official_archive_url"],
                    "source_member":item["source_member"],"original_row_number":item["source_csv_line"],
                    "fda_entry_doc_line":raw.get("Entry/DOC/Line") or None,
                    "reported_manufacturer_fei":site_fei or None,
                    "reported_manufacturer_name":raw.get("Manufacturer Legal Name") or None,
                    "reported_fda_product_code":raw.get("Product Code") or None,
                    "fda_product_code_description":raw.get("Product Code Description") or None,
                    "reported_origin_country":raw.get("Country Of Origin") or None,
                    "manufacturer_iso_country":raw.get("Manufacturer ISO Country Code") or None,
                    "arrival_date":raw.get("Arrival Date") or None,
                    "submission_date":raw.get("Submission Date") or None,
                    "fda_disposition":raw.get("Final Disposition Activity Description") or None,
                    "disposition_date":raw.get("Final Disposition Activity Date") or None,
                    "reported_filer_name":raw.get("Filer Legal Name") or None,
                    "port_district":raw.get("Port of Entry Distrct Abrvtn") or None,
                    "match_type":status,
                    "evidence_grade":"D_company_commodity_line" if status=="confirmed_manufacturer_fei" else "name_review_only",
                    "declared_manufacturer_only":True,
                    "actual_importer_of_record_verified":False,
                    "specific_commercial_product_verified":False,
                    "material_contents_verified":False,
                    "legal_htsus_ten_digit":None,
                    "applicable_tariff_rate":None,
                    "custody_source":"Original official FDA monthly Shipment Details CSV"}
                if status=="confirmed_manufacturer_fei":
                    assert site_fei, "Confirmed FEI match without original source FEI"
                    confirmed.append(normalized)
                    by_origin[(month,normalized["reported_origin_country"] or "unknown")]+=1
                    by_fei[(month,site_fei)]+=1
                    by_code[(month,normalized["reported_fda_product_code"] or "unknown")]+=1
                    by_month[month]+=1
                else:
                    review.append(normalized)
        count=manifest["counts"]
        assert types.get("confirmed_manufacturer_fei",0)==count["confirmed_manufacturer_fei"]
        assert source_count==count["total_matched_and_review_rows"]
        assert count.get("manufacturer_name_review",0)==types.get("manufacturer_name_review",0)
        audits.append({"archive_month":month,"official_source":manifest["official_archive_url"],
            "original_all_industries_csv_rows_scanned":count["source_rows_scanned"],
            "candidate_raw_line_rows":source_count,"confirmed_fei_line_rows":types.get("confirmed_manufacturer_fei",0),
            "name_review_line_rows":source_count-types.get("confirmed_manufacturer_fei",0),
            "source_zip_member_crc32_validated":True,
            "published_gzip_sha256":manifest["compressed_rows_sha256"]})
        total_source_rows+=count["source_rows_scanned"]
    ids=[r["evidence_id"] for r in confirmed+review]
    assert len(ids)==len(set(ids)),"Source month + CSV row number identity must be unique"
    # The source may contain multiple document/disposition events per entry ID,
    # so never deduplicate solely by Entry/DOC/Line.
    summary={"schema_version":1,"generated_at":dt.datetime.now(dt.timezone.utc).isoformat(),
      "source_type":"FDA_original_all_industry_entry_document_product_line",
      "source_periods":list(PERIODS),"available_official_months":130,
      "full_history_complete":False,"source_all_industry_rows_scanned":total_source_rows,
      "observed_confirmed_manufacturer_fei_line_rows":len(confirmed),
      "separate_name_review_line_rows":len(review),
      "verified_product_level_import_links":0,
      "verified_material_level_import_links":0,
      "verified_customs_htsus_links":0,
      "limitations":["Not all source months were processed","FDA line count does not equal unique shipments",
        "FDA declared manufacturer FEI is not importer of record",
        "Country of Origin is an FDA field not independently verified customs origin",
        "FDA product code does not prove imported SKU, exact ingredient, or HTSUS classification",
        "A confirmed manufacturer+FDA category remains D-level association, never A-level direct SKU"],
      "archive_audits":audits,
      "by_reported_origin":[{"month":a,"country":b,"line_rows":n} for (a,b),n in sorted(by_origin.items())],
      "by_manufacturer_fei":[{"month":a,"fei":b,"line_rows":n} for (a,b),n in sorted(by_fei.items())],
      "by_fda_product_code":[{"month":a,"fda_product_code":b,"line_rows":n} for (a,b),n in sorted(by_code.items())]}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/"stago_import_lines.json").write_text(json.dumps({"summary":summary,"confirmed":confirmed,"review":review},
                        ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (OUT/"stago_import_audit.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Full original FDA rows scanned:",total_source_rows,
          "verified manufacturer FEI line rows:",len(confirmed),
          "separate name/filer review:",len(review),flush=True)
if __name__=="__main__":main()
