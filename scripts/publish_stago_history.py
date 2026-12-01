#!/usr/bin/env python3
"""Validate checkpoints and extend (never zero out) the compact published cohort."""
import argparse
import collections
import datetime as dt
import hashlib
import json
import pathlib
import re

ROOT=pathlib.Path(__file__).resolve().parents[1]
HIST=ROOT/"data/stago/historical"
CHECK=ROOT/"data/stago/history_checkpoints"
OUT=ROOT/"data/regulated"

def read(path):return json.loads(path.read_text(encoding="utf-8"))
def write(path,obj):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    tmp.replace(path)

def validate_checkpoint(d):
    assert re.fullmatch(r"\d{4}-\d{2}",d["month"])
    assert d["official_archive_url"]=="https://datadashboard.fda.gov/content/sdata/Shipment-Details-"+d["month"]+".zip"
    assert d["archive_bytes"]>0 and re.fullmatch("[a-f0-9]{64}",d["archive_sha256"])
    members=d["source_members"];count=d["counts"]
    assert members and len({m["member"] for m in members})==len(members)
    assert all(m["crcValidated"] and re.fullmatch("[a-f0-9]{64}",m["sourceMemberCompressedSha256"]) and re.fullmatch("[a-f0-9]{64}",m["sourceMemberUncompressedSha256"]) for m in members)
    assert sum(m["rows_scanned"] for m in members)==count["source_rows_scanned"]
    assert sum(m["rows_accepted"] for m in members)==count["rows_accepted"]
    assert sum(m["rows_rejected"] for m in members)==count["rows_rejected"]
    assert count["source_rows_scanned"]==count["rows_accepted"]+count["rows_rejected"]
    assert count["rows_accepted"]==count["unmatched"]+count["total_matched_and_review_rows"]
    assert sum(m["confirmed_fei"] for m in members)==len(d["confirmed"])==count["confirmed_manufacturer_fei"]
    assert sum(m["name_or_filer_review"] for m in members)==len(d["review"])==count["manufacturer_name_review"]+count["filer_name_review"]
    assert count["total_matched_and_review_rows"]==len(d["confirmed"])+len(d["review"])
    rows=d["confirmed"]+d["review"]
    assert len({x["evidence_id"] for x in rows})==len(rows)
    for row in rows:
        assert row["archive_month"]==d["month"] and row["source_archive_url"]==d["official_archive_url"]
        assert row["source_member"] in {m["member"] for m in members}
        assert row["evidence_id"]=="FDA-STAGO-"+hashlib.sha256(":".join([d["month"],row["source_member"],str(row["original_row_number"])]).encode()).hexdigest()[:16]
        assert not row["specific_commercial_product_verified"] and not row["actual_importer_of_record_verified"] and not row["material_contents_verified"]
        assert row["legal_htsus_ten_digit"] is None and row["applicable_tariff_rate"] is None
    assert all(x["match_type"]=="confirmed_manufacturer_fei" for x in d["confirmed"])
    assert all(x["match_type"] in {"manufacturer_name_review","filer_name_review"} for x in d["review"])
    return d

def build_candidate_review(review, known, verified):
    groups=collections.defaultdict(list)
    invalid=0
    for row in review:
        # A filer-name hit is not evidence of manufacturer identity.
        if row["match_type"]!="manufacturer_name_review":continue
        fei=str(row.get("reported_manufacturer_fei") or "").strip()
        if not re.fullmatch(r"[0-9]{7,10}",fei):
            invalid+=1
            continue
        if fei not in known:groups[fei].append(row)
    records=[]
    for fei,rows in sorted(groups.items()):
        distinct=lambda key:sorted({str(r[key]) for r in rows if r.get(key)})
        records.append({"fei":fei,"reported_names":distinct("reported_manufacturer_name"),
            "reported_manufacturer_countries":distinct("manufacturer_iso_country"),
            "reported_fda_origin_countries":distinct("reported_origin_country"),
            "observed_archive_months":distinct("archive_month"),
            "reported_fda_product_codes":distinct("reported_fda_product_code"),
            "source_evidence_ids":distinct("evidence_id"),
            "line_rows":len(rows),"relationship_status":"manufacturer_name_review_only",
            "physical_address_status":"not_verified","group_ownership_at_record_date_verified":False})
    return {"as_of":dt.date.today().isoformat(),"source_periods":verified,
        "scope":"Manufacturer-name review rows only; filer-only matches excluded. No promotion into known FEI observations.",
        "additional_distinct_candidate_FEIs":len(records),
        "original_unresolved_candidate_name_lines":sum(x["line_rows"] for x in records),
        "manufacturer_name_rows_without_valid_fei":invalid,"records":records}

def aggregate(periods):
    coverage=read(HIST/"coverage.json")
    periods=sorted(set(periods)|set(coverage["required_periods"]))
    old=read(OUT/"stago_import_lines.json")
    grouped={}
    for p in coverage["verified_months"]:
        grouped[p]={"manifest":next((x["manifest"] for x in coverage.get("archive_audits",[]) if x["month"]==p),None) or read(HIST/(p+".json")),
            "confirmed":[x for x in old["confirmed"] if x["archive_month"]==p],
            "review":[x for x in old["review"] if x["archive_month"]==p]}
    for file in sorted(CHECK.glob("*.json")):
        d=validate_checkpoint(read(file));p=d["month"]
        assert p in periods and file.stem==p
        if p in grouped:
            previous=grouped[p]
            # Source revisions must be separately reconciled rather than silently deleting evidence.
            for category in ("confirmed","review"):
                assert {x["evidence_id"] for x in previous[category]} <= {x["evidence_id"] for x in d[category]}, f"Prior evidence changed in {p}; review source revision"
        grouped[p]={"manifest":{k:v for k,v in d.items() if k not in ("confirmed","review")},"confirmed":d["confirmed"],"review":d["review"]}
    assert set(coverage["verified_months"]) <= set(grouped)
    confirmed=[];review=[];audits=[];total=collections.Counter()
    for p,g in sorted(grouped.items()):
        m=g["manifest"];c=m["counts"]
        assert len(g["confirmed"])==c.get("confirmed_manufacturer_fei",0)
        assert len(g["review"])==c.get("manufacturer_name_review",0)+c.get("filer_name_review",0)
        confirmed.extend(g["confirmed"]);review.extend(g["review"])
        total.update({k:c.get(k,0) for k in ("source_rows_scanned","confirmed_manufacturer_fei","manufacturer_name_review","filer_name_review")})
        audits.append({"month":p,"manifest":m})
    assert len({x["evidence_id"] for x in confirmed+review})==len(confirmed)+len(review)
    full_zip=[x["month"] for x in audits if x["manifest"].get("archive_sha256")]
    verified=sorted(grouped)
    missing=sorted(set(periods)-set(verified))
    new=dict(coverage,as_of=dt.date.today().isoformat(),required_periods=periods,required_month_count=len(periods),
        verified_months=verified,verified_month_count=len(verified),missing_or_failed_months=missing,partial=bool(missing),
        aggregate_source_rows=dict(total),source_rows_fully_scanned_in_verified_months=total["source_rows_scanned"],
        whole_zip_sha256_months=full_zip,whole_zip_sha256_month_count=len(full_zip),
        archive_audits=audits,status="complete_whole_zip_verified" if not missing and len(full_zip)==len(periods) else "partial_verified_from_original_FDA_official_monthly_archives",
        release_gate=f"{len(verified)}/{len(periods)} months with verified member CRCs; {len(full_zip)} with full ZIP SHA-256. Missing periods are unknown, not zero.")
    summary=dict(old["summary"],generated_at=dt.datetime.now(dt.timezone.utc).isoformat(),source_periods=verified,available_official_months=len(periods),
        full_history_complete=not missing and len(full_zip)==len(periods),source_all_industry_rows_scanned=total["source_rows_scanned"],observed_confirmed_manufacturer_fei_line_rows=len(confirmed),separate_name_review_line_rows=len(review),
        archive_audits=[{"archive_month":x["month"],"official_source":x["manifest"]["official_archive_url"],"original_all_industries_csv_rows_scanned":x["manifest"]["counts"]["source_rows_scanned"],"confirmed_fei_line_rows":x["manifest"]["counts"].get("confirmed_manufacturer_fei",0),"name_review_line_rows":x["manifest"]["counts"].get("manufacturer_name_review",0)+x["manifest"]["counts"].get("filer_name_review",0),"source_zip_member_crc32_validated":True,"archive_sha256":x["manifest"].get("archive_sha256"),"published_gzip_sha256":x["manifest"].get("compressed_rows_sha256")} for x in audits])
    for key,field,label in [("by_reported_origin","reported_origin_country","country"),("by_manufacturer_fei","reported_manufacturer_fei","fei"),("by_fda_product_code","reported_fda_product_code","fda_product_code")]:
        counts=collections.Counter((x["archive_month"],x.get(field) or "unknown") for x in confirmed)
        summary[key]=[{"month":m,label:v,"line_rows":n} for (m,v),n in sorted(counts.items())]
    # Keep previously reviewed code mappings; new rows join only exact FEI and an
    # original five-character FDA device import code whose suffix is a known listing code.
    cross=read(OUT/"stago_fda_code_crosswalk.json")
    existing={x["original_fda_entry_evidence_id"]:x for x in cross["links"]}
    reg=read(ROOT/"data/stago/regulatory/product_index.json")["registered_products"]
    index=collections.defaultdict(list)
    for row in reg:index[(str(row["manufacturer_fei"]),row["fda_product_code"])].append(row)
    links=[];by_month=collections.defaultdict(lambda:{"matched":0,"unmatched":0})
    for row in confirmed:
        ident=row["evidence_id"];code=row.get("reported_fda_product_code") or "";fei=row.get("reported_manufacturer_fei")
        candidates=index.get((fei,code[2:]),[]) if re.fullmatch(r"(?:7[3-9]|8[0-9])[A-Z]{3}",code) else []
        if ident in existing:
            link=existing[ident]
        elif candidates:
            link={"original_fda_entry_evidence_id":ident,"archive_month":row["archive_month"],"reported_manufacturer_fei":fei,
                "source_fda_import_product_code":code,"verified_device_classification_code":code[2:],
                "associated_current_registered_product_names":sorted({x["proprietary_name"] for x in candidates}),
                "total_registration_product_candidates":len(candidates),"mapping_status":"FEI_and_device_product_code_overlap_only",
                "evidence_grade":"D_company_commodity","specific_commercial_product_import_verified":False,
                "reason":"Exact declared FEI and FDA listing code suffix only; current listing not proof of historical SKU or physical shipment."}
        else:link=None
        by_month[row["archive_month"]]["matched" if link else "unmatched"]+=1
        if link:links.append(link)
    cross.update(as_of=dt.date.today().isoformat(),scope="Verified source months; current FEI/listing-code context only",raw_confirmed_FDA_line_rows=len(confirmed),
        exact_fei_and_product_code_overlap_lines=len(links),original_line_rows_with_no_current_listing_code_match=len(confirmed)-len(links),
        joined_candidate_product_rows=sum(x["total_registration_product_candidates"] for x in links),by_month=dict(by_month),links=links)
    sources=read(OUT/"source_registry.json")
    extra=[x for x in audits if x["month"] not in ("2016-01","2026-10")]
    for s in sources["sources"]:
        if s["id"]=="fda-ship-other":
            s.update(status="verified" if not missing else "partial_verified" if extra else "pending_bulk_reconciliation",
                source_rows=sum(x["manifest"]["counts"]["source_rows_scanned"] for x in extra) if extra else None,
                matched_rows=sum(x["manifest"]["counts"].get("confirmed_manufacturer_fei",0) for x in extra) if extra else None,
                source_period=f"{len(extra)} additional verified periods; {len(missing)} missing; no missing months counted as zero")
    known={str(x["fei"]) for x in read(ROOT/"data/stago/facility_registry.json")["facilities"] if x.get("fei")}
    candidates=build_candidate_review(review,known,verified)
    for s in sources["sources"]:
        if s["id"]=="stago-historical-candidate-feis":
            s.update(name="Historical additional FDA manufacturer FEIs — identity review",
                source_period=f"{len(verified)} reconciled archive months",
                source_rows=candidates["original_unresolved_candidate_name_lines"],
                matched_rows=candidates["additional_distinct_candidate_FEIs"],
                evidence_role="Manufacturer-name review observations grouped by reported FEI, not confirmed group sites",
                limitations="Current registry check covers only the separately documented checked FEIs. Unchecked IDs remain unknown. Name review is never included in confirmed group-FEI lines.")
    assert sum(x["line_rows"] for x in candidates["records"])==candidates["original_unresolved_candidate_name_lines"]
    # All validation precedes publication; git commits these files as one transaction.
    write(OUT/"stago_historical_fei_review.json",candidates)
    write(HIST/"coverage.json",new)
    write(ROOT/"data/stago/archive_availability.json",{"count":len(periods),"earliest":min(periods),"latest":max(periods),"periods":periods})
    write(OUT/"stago_import_lines.json",{"summary":summary,"confirmed":confirmed,"review":review})
    write(OUT/"stago_import_audit.json",summary)
    write(OUT/"stago_fda_code_crosswalk.json",cross)
    write(OUT/"source_registry.json",sources)
    print("RECONCILED",len(verified),"/",len(periods),"months",len(full_zip),"whole ZIP hashes",dict(total),flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--validate",type=pathlib.Path)
    parser.add_argument("--periods-json")
    args=parser.parse_args()
    if args.validate:
        validate_checkpoint(read(args.validate))
        print("CHECKPOINT VERIFIED",args.validate)
    else:
        aggregate(json.loads(args.periods_json) if args.periods_json else read(ROOT/"data/stago/archive_availability.json")["periods"])
