#!/usr/bin/env python3
"""Source-audited FDA UDI catalogue for Stago-group labeler names (not shipments).

Queries official openFDA /device/udi.json by explicit company-name phrases and
independently verifies that returned company_name matches an approved alias.
The FDA UDI data are labeler submissions and are NOT source evidence of actual
factory manufacturing, shipping, customs classification or Stago imports.
"""
from __future__ import annotations
import argparse
import collections
import datetime as dt
import hashlib
import json
import pathlib
import re
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"data/stago/udi"
API="https://api.fda.gov/device/udi.json"
QUERIES=("DIAGNOSTICA STAGO","HEMOSONICS","TCOAG","DSRV","BIOCYTEX",
         "AGRO BIO","STAGO BIOCARE","STAGO DIAGNOSIS TECHNOLOGY")
ALIASES=tuple(" ".join(re.findall(r"[A-Z0-9]+",x)) for x in QUERIES)
def normalize(x):return " ".join(re.findall(r"[A-Z0-9]+",str(x or "").upper()))
def company_match(n):
    v=normalize(n)
    return bool(v and any(v==a or v.startswith(a+" ") for a in ALIASES))
def fetch(params):
    url=API+"?"+urllib.parse.urlencode(params)
    request=urllib.request.Request(url,headers={"User-Agent":"Pharm3r Stago UDI source audit","Accept":"application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request,timeout=75) as response:
                body=response.read()
                return url,json.loads(body),hashlib.sha256(body).hexdigest()
        except urllib.error.HTTPError as exc:
            if exc.code==404:return url,{"meta":{"results":{"total":0}},"results":[]},None
            if exc.code not in (429,500,502,503) or attempt==3:raise
            time.sleep(2*(attempt+1))
def extract_record(r):
    identifiers=r.get("identifiers") or []
    if isinstance(identifiers,dict):identifiers=identifiers.get("identifier") or []
    if isinstance(identifiers,dict):identifiers=[identifiers]
    primary=next((x.get("id") or x.get("device_id") for x in identifiers if
                   str(x.get("type") or x.get("id_type") or x.get("deviceIdType") or "").lower()=="primary"),None)
    product_codes=r.get("product_codes") or []
    codes=[x.get("code") if isinstance(x,dict) else str(x) for x in product_codes]
    gmdn=r.get("gmdn_terms") or []
    return {"public_device_record_key":r.get("public_device_record_key"),
       "device_identifier":primary or r.get("primary_di"),
       "company_name":r.get("company_name"),"duns_number":r.get("duns_number"),
       "brand_name":r.get("brand_name"),"version_model_number":r.get("version_model_number"),
       "catalog_number":r.get("catalog_number"),"device_description":r.get("device_description"),
       "device_count":r.get("device_count"),"product_codes":list(filter(None,codes)),
       "gmdn_terms":gmdn,
       "premarket_submissions":r.get("premarket_submissions") or [],
       "device_publish_date":r.get("device_publish_date"),
       "device_commercial_distribution_status":r.get("device_commercial_distribution_status"),
       "record_status":r.get("public_version_status"),
       "record_source":"FDA openFDA UDI labeler registration",
       "source_endpoint":API,
       "import_shipment_confirmed":False}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=pathlib.Path,default=OUT)
    ap.add_argument("--limit",type=int,default=1000)
    a=ap.parse_args()
    if a.limit<1 or a.limit>1000:ap.error("limit must be 1..1000")
    a.out.mkdir(parents=True,exist_ok=True)
    summaries=[];all_rows={};failed=[];source_queries=0;source_result_rows=0
    for query in QUERIES:
        skip=0;query_count=0;total=None;pages=[]
        try:
            while True:
                params={"search":'company_name:"'+query+'"',"limit":a.limit,"skip":skip}
                url,resp,body_sha=fetch(params);source_queries+=1
                if total is None:total=int(resp.get("meta",{}).get("results",{}).get("total",0))
                rows=resp.get("results",[])
                if not isinstance(rows,list):raise ValueError("Unexpected FDA UDI payload for "+url)
                source_result_rows+=len(rows);query_count+=len(rows)
                accepted=0
                for row in rows:
                    if not company_match(row.get("company_name")):continue
                    rec=extract_record(row)
                    identity=rec["public_device_record_key"] or rec["device_identifier"]
                    if not identity:
                        identity=hashlib.sha256(json.dumps(rec,sort_keys=True).encode()).hexdigest()
                    all_rows[str(identity)]=rec;accepted+=1
                pages.append({"url":url,"response_sha256":body_sha,"returned":len(rows),"accepted_alias_rows":accepted})
                skip+=len(rows)
                if not rows or skip>=total:break
                if skip>=25000:
                    raise ValueError("FDA UDI pagination 25,000 result cap reached for "+query+
                                     "; full bulk download required for completeness")
            summaries.append({"query":query,"total_reported":total,"returned":query_count,
                              "source_pages":pages,"status":"verified"})
            print(query,"total",total,"returned",query_count,"matched cumulative",len(all_rows),flush=True)
        except (urllib.error.URLError,ValueError,TimeoutError) as exc:
            failed.append({"query":query,"reason":type(exc).__name__+": "+str(exc)[:300]})
            summaries.append({"query":query,"total_reported":total,"returned":query_count,
                              "source_pages":pages,"status":"blocked"})
            print(query,"BLOCKED",str(exc)[:200],flush=True)
    rows=sorted(all_rows.values(),key=lambda r:(r["company_name"] or "",r["brand_name"] or "",r["version_model_number"] or ""))
    by_company=collections.Counter(r.get("company_name") for r in rows)
    inventory={"source":"FDA openFDA device UDI","generated_at":dt.datetime.now(dt.timezone.utc).isoformat(),
       "matched_distinct_record_keys":len(rows),"source_api_requests":source_queries,
       "source_rows_returned_including_query_overlap":source_result_rows,
       "sources":summaries,"blockers":failed,"by_labeler_company":dict(by_company),
       "evidence_limitations":["UDI device submission is not proof of an imported shipment",
           "UDI labeler company is not necessarily the physical manufacturer, distributor or importer of record",
           "Do not infer customs tariff or country of origin from FDA UDI product codes",
           "Search queries and their pagination limit the completeness of this catalogue"],
       "records":rows}
    blob=json.dumps(inventory,ensure_ascii=False,separators=(",",":"))+"\n"
    (a.out/"catalogue.json").write_text(blob,encoding="utf-8")
    (a.out/"manifest.json").write_text(json.dumps({k:v for k,v in inventory.items() if k!="records"},indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    if not rows and failed:raise SystemExit("No verified UDI records; source blocked")
    print("UDI catalogue accepted:",len(rows),"labeler-associated devices")
if __name__=="__main__":main()
