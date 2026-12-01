#!/usr/bin/env python3
"""All-industry historic FDA shipment archive matching by Stago manufacturer FEI.

Name-only and filer-only results remain review candidates. FDA lines are NOT
unique shipments, customs entries, proven importers or tariff classifications.
"""
import argparse
import collections
import csv
import datetime as dt
import hashlib
import json
import pathlib
import re
import tempfile
from build_fda_week import stream_member
from fda_zip_range import get_json, locate_entries, MANIFEST, HOST

ROOT=pathlib.Path(__file__).resolve().parents[1]
REGISTRY=ROOT/"data/stago/facility_registry.json"
ALIASES=[
 "DIAGNOSTICA STAGO", "STAGO DIAGNOSIS TECHNOLOGY", "BEIJING STAGO DIAGNOSIS TRADING",
 "STAGO DIAGNOSIS TRADING", "STAGO BRASIL", "STAGO BNL", "STAGO BIOCARE",
 "STAGO OSTERREICH", "STAGO DEUTSCHLAND", "STAGO ITALIA", "STAGO PORTUGAL",
 "STAGO INDIA", "STAGO CANADA", "STAGO CH", "STAGO TURKIYE", "STAGO KSA",
 "DIAGNOSTICA STAGO UK", "STAGO AUSTRALIA", "HEMOSONICS", "HEMO SONICS",
 "TCOAG", "T COAG", "DSRV INC", "BIOCYTEX", "AGRO BIO",
 "THROMBINOSCOPE", "SYNAPSE RESEARCH INSTITUTE", "DIAGDEV", "ARTEION"]
REQUIRED=("Entry/DOC/Line","Product Code","Country Of Origin","Manufacturer FEI Number")
def norm(x):return " ".join(re.findall(r"[A-Z0-9]+",str(x or "").upper()))
ALIASES=tuple(norm(x) for x in ALIASES)
def name_candidate(value):
    n=norm(value)
    return bool(n and any(n==alias or n.startswith(alias+" ") for alias in ALIASES))
def period_manifest():
    data=get_json(MANIFEST)
    periods={}
    for group in data.get("data",[]):
        for m in group.get("months",[]):
            path=m.get("url","")
            found=re.fullmatch(r"/content/sdata/Shipment-Details-([0-9]{4})-([0-9]{2})\.zip",path)
            if found:
                key=found[1]+"-"+found[2]
                if key in periods:raise ValueError("Duplicate FDA month "+key)
                periods[key]={"url":HOST+path,"title":m.get("title"),"size":m.get("size")}
    if not periods:raise ValueError("No FDA archives in official shipment manifest")
    return dict(sorted(periods.items()))
def scan(month,info,outdir):
    facilities=json.loads(REGISTRY.read_text(encoding="utf-8"))["facilities"]
    feis={str(f["fei"]):f["id"] for f in facilities if f.get("fei")}
    archive=locate_entries(info["url"])
    members=[m for m in archive["members"] if m["name"].lower().endswith(".csv")]
    if not members:raise ValueError("No CSV members in "+month)
    outdir.mkdir(parents=True,exist_ok=True)
    output=outdir/(month+".jsonl")
    counts=collections.Counter()
    by_code=collections.Counter();by_origin=collections.Counter()
    by_fei=collections.Counter();by_firm=collections.Counter()
    by_outcome=collections.Counter();provenance=[]
    with output.open("w",encoding="utf-8") as writer:
        for m in members:
            with tempfile.TemporaryDirectory() as temp:
                file=pathlib.Path(temp)/"official.csv"
                evidence=stream_member(info["url"],m,file)
                evidence["rows_scanned"]=0;evidence["confirmed_fei"]=0
                evidence["name_or_filer_review"]=0
                with file.open("r",encoding="utf-8-sig",errors="replace",newline="") as fh:
                    reader=csv.DictReader(fh)
                    missing=set(REQUIRED)-set(reader.fieldnames or [])
                    if missing:raise ValueError("FDA schema mismatch "+month+":"+str(missing))
                    for rownum,row in enumerate(reader,start=2):
                        counts["source_rows_scanned"]+=1
                        evidence["rows_scanned"]+=1
                        fei=str(row.get("Manufacturer FEI Number") or "").strip()
                        firm=row.get("Manufacturer Legal Name") or ""
                        filer=row.get("Filer Legal Name") or ""
                        if fei in feis:
                            match="confirmed_manufacturer_fei"
                        elif name_candidate(firm):
                            match="manufacturer_name_review"
                        elif name_candidate(filer):
                            match="filer_name_review"
                        else:
                            continue
                        counts[match]+=1
                        counts["total_matched_and_review_rows"]+=1
                        if match=="confirmed_manufacturer_fei":evidence["confirmed_fei"]+=1
                        else:evidence["name_or_filer_review"]+=1
                        by_fei[fei or "(missing)"]+=1
                        by_firm[firm or "(missing)"]+=1
                        by_code[row.get("Product Code") or "(missing)"]+=1
                        by_origin[row.get("Country Of Origin") or "(missing)"]+=1
                        by_outcome[row.get("Final Disposition Activity Description") or "(missing)"]+=1
                        writer.write(json.dumps({
                            "source_archive_period":month,
                            "source_url":info["url"],
                            "source_member":m["name"],"source_csv_line":rownum,
                            "match_type":match,"matched_manufacturer_fei":fei or None,
                            "seed_facility_id":feis.get(fei),"record":row
                        },ensure_ascii=False,separators=(",",":"))+"\n")
                provenance.append({"member":m["name"],**evidence})
    digest=hashlib.sha256()
    with output.open("rb") as source:
        for part in iter(lambda:source.read(1024*1024),b""):digest.update(part)
    summary={"month":month,"official_archive_url":info["url"],
             "manifest_title":info["title"],"archive_bytes":archive["archiveBytes"],
             "processed_at_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
             "source_members":provenance,"counts":dict(counts),
             "by_manufacturer_fei":dict(by_fei),"by_manufacturer_name":dict(by_firm),
             "by_fda_product_code":dict(by_code),"by_reported_origin":dict(by_origin),
             "by_fda_disposition":dict(by_outcome),
             "raw_record_file":output.name,"raw_record_sha256":digest.hexdigest(),
             "limitations":["FDA manufacturer FEI is a declared manufacturer, not the importer of record",
               "Filer is a document filer, not necessarily importer",
               "Name-only results require human review",
               "FDA codes and country of origin are not legal customs classification or duty"]}
    (outdir/(month+".json")).write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return summary
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--discover",action="store_true")
    p.add_argument("--year",type=int,default=2026)
    p.add_argument("--month",type=int,default=10)
    p.add_argument("--out",type=pathlib.Path,default=ROOT/"data/stago/historical")
    a=p.parse_args()
    available=period_manifest()
    if a.discover:
        print(json.dumps({"count":len(available),"earliest":min(available),
                          "latest":max(available),"periods":list(available)},indent=2));return
    key=f"{a.year:04d}-{a.month:02d}"
    if key not in available:
        raise SystemExit(key+" absent in FDA manifest; available "+min(available)+".."+max(available))
    summary=scan(key,available[key],a.out)
    print(json.dumps({"month":key,"counts":summary["counts"],
                      "members_processed":len(summary["source_members"])},indent=2))
if __name__=="__main__":main()
