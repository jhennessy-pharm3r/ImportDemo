#!/usr/bin/env python3
"""Source-verified Stago group FDA device registration, premarket and recall research.

Use only exact FEI/site or direct filing-party name. Never match 510(k) via
openfda.fei_number harmonization, which can include unrelated entities.
Requires: pip install ijson
"""
from __future__ import annotations
import collections
import datetime as dt
import hashlib
import json
import pathlib
import re
import tempfile
import urllib.request
import zipfile

try:
    import ijson
except ImportError as exc:
    raise SystemExit("Install pip package ijson for streaming FDA records") from exc

ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"data/stago/regulatory"
MANIFEST="https://api.fda.gov/download.json"
SOURCES=("registrationlisting","510k","pma","recall","enforcement","classification")
ALIASES=("DIAGNOSTICA STAGO","STAGO DIAGNOSIS TECHNOLOGY","STAGO DIAGNOSIS TRADING",
         "STAGO BIOCARE","STAGO BRASIL","STAGO BNL","STAGO DEUTSCHLAND",
         "STAGO CH","STAGO PORTUGAL","STAGO ITALIA","STAGO INDIA",
         "STAGO KSA","STAGO TURKIYE","STAGO OSTERREICH",
         "HEMOSONICS","HEMO SONICS","DSRV INC","TCOAG","T COAG",
         "BIOCYTEX","AGRO BIO","THROMBINOSCOPE","SYNAPSE RESEARCH INSTITUTE",
         "DIAGDEV","ARTEION")
def norm(x):return " ".join(re.findall(r"[A-Z0-9]+",str(x or "").upper()))
ALIASES=tuple(norm(x) for x in ALIASES)
def company_match(value):
    x=norm(value)
    return bool(x and any(x==a or x.startswith(a+" ") for a in ALIASES))
def download(url,target):
    if not url.startswith("https://download.open.fda.gov/"):
        raise ValueError("Unexpected bulk FDA URL: "+url)
    h=hashlib.sha256()
    request=urllib.request.Request(url,headers={"User-Agent":"Pharm3r Stago source-verified regulatory extraction"})
    with urllib.request.urlopen(request,timeout=180) as response,target.open("wb") as output:
        if response.status!=200:raise ValueError("Unexpected HTTP "+str(response.status))
        for chunk in iter(lambda:response.read(1024*1024),b""):
            h.update(chunk);output.write(chunk)
    return h.hexdigest(),target.stat().st_size
def source_records(zip_path):
    with zipfile.ZipFile(zip_path) as zipped:
        names=[n for n in zipped.namelist() if n.endswith(".json")]
        if not names:raise ValueError("No JSON member in "+str(zip_path))
        for name in names:
            with zipped.open(name) as source:
                for record in ijson.items(source,"results.item"):
                    yield name,record
def classify(kind,r,known_feis):
    if kind=="registrationlisting":
        registration=r.get("registration") or {}
        fei=str(registration.get("fei_number") or "").strip()
        name=registration.get("name","")
        oo=registration.get("owner_operator") or {}
        owner=oo.get("firm_name","")
        if fei in known_feis:return "confirmed_registration_fei",fei
        if company_match(name):return "registration_name_review",fei
        if company_match(owner):return "owner_operator_name_review",fei
        return "",fei
    if kind in ("510k","pma"):
        if company_match(r.get("applicant","")):
            return "direct_applicant_name_review",""
    if kind in ("recall","enforcement"):
        name=r.get("recalling_firm") or r.get("firm_name") or ""
        if company_match(name):return "direct_recalling_firm_name_review",""
    return "",""
def main():
    reg=json.loads((ROOT/"data/stago/facility_registry.json").read_text(encoding="utf-8"))
    known_feis={str(f["fei"]):f["id"] for f in reg["facilities"] if f.get("fei")}
    request=urllib.request.Request(MANIFEST,headers={"User-Agent":"Pharm3r Stago FDA regulatory integrity build"})
    with urllib.request.urlopen(request,timeout=80) as response:
        manifest=json.load(response)
    OUT.mkdir(parents=True,exist_ok=True)
    audit={"generated_at":dt.datetime.now(dt.timezone.utc).isoformat(),
           "source_manifest":MANIFEST,
           "source_manifest_last_updated":manifest.get("meta",{}).get("last_updated"),
           "sources":{},"possible_new_feis":[],
           "limitations":[
               "FEI and establishment names are direct source data, not verified ownership",
               "A current FDA registration snapshot does not preserve every historical registration state",
               "510k/PMA are matched only by direct applicant, never by harmonized openfda FEI arrays",
               "FDA product codes in matched listings may have other unrelated manufacturers",
               "A recall by a firm is not automatically attributable to every factory under that firm",
               "Device listings and clearances do not establish imports or customs tariff classifications"]}
    codes=set();new_ids={};all_records={}
    for kind in SOURCES:
        feed=manifest["results"]["device"][kind]
        count=0;found=[];parts=[]
        if kind=="classification":
            # Interpret only FDA codes linked to independently matched records.
            pass
        for p in feed["partitions"]:
            url=p["file"]
            with tempfile.TemporaryDirectory() as temp:
                file=pathlib.Path(temp)/"source.zip"
                sha,nbytes=download(url,file)
                scanned=0;part_matches=0
                for json_name,r in source_records(file):
                    scanned+=1
                    if kind=="classification":
                        code=str(r.get("product_code") or "").strip().upper()
                        match="matched_code_reference" if code in codes else ""
                        fei=""
                    else:
                        match,fei=classify(kind,r,known_feis)
                    if not match:continue
                    part_matches+=1
                    ref={"type":match,"source_part":url,"source_json_member":json_name,
                         "fei":fei or None,"record":r}
                    found.append(ref)
                    if kind=="registrationlisting" and fei and fei not in known_feis and match.endswith("_review"):
                        x=r.get("registration") or {}
                        new_ids[fei]={"fei":fei,"name":x.get("name"),"city":x.get("city"),
                                      "country":x.get("iso_country_code"),
                                      "reason":match,"evidence_source":url}
                    if kind=="recall" and match=="direct_recalling_firm_name_review":
                        recall_fei=str(r.get("firm_fei_number") or "").strip()
                        if recall_fei and recall_fei not in known_feis:
                            new_ids[recall_fei]={
                                "fei":recall_fei,"name":r.get("recalling_firm"),
                                "address":r.get("address_1"),"city":r.get("city"),
                                "state":r.get("state"),"postal_code":r.get("postal_code"),
                                "reason":"historical_fda_recall_firm; NOT current registration",
                                "recall_event_id":r.get("res_event_number"),
                                "recall_initiated":r.get("event_date_initiated"),
                                "evidence_source":url}
                    if kind=="registrationlisting":
                        for x in r.get("products",[]):
                            if isinstance(x,dict) and x.get("product_code"):
                                codes.add(x["product_code"].upper())
                    elif kind in ("510k","pma","recall","enforcement"):
                        code=r.get("product_code")
                        if code:codes.add(str(code).upper())
                if scanned!=int(p["records"]):
                    raise ValueError(f"{kind} records mismatch {scanned} != {p['records']}")
                count+=scanned
                parts.append({"file":url,"zip_sha256":sha,"zip_bytes":nbytes,
                              "source_records":scanned,"matched":part_matches,
                              "expected_records":p["records"]})
        if count!=int(feed["total_records"]):
            raise ValueError(f"{kind} total mismatch {count} != {feed['total_records']}")
        all_records[kind]=found
        (OUT/(kind+".json")).write_text(json.dumps({
            "source":kind,"source_export_date":feed.get("export_date"),
            "matched_rows":len(found),"records":found},
            ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
        audit["sources"][kind]={"source_export_date":feed.get("export_date"),
            "total_records_scanned":count,"matched_rows":len(found),"parts":parts}
        print(kind,"scanned",count,"matched",len(found),flush=True)
    audit["possible_new_feis"]=list(new_ids.values())
    audit["matched_device_codes"]=sorted(codes)
    (OUT/"manifest.json").write_text(json.dumps(audit,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("Stago regulatory enrichment complete; possible additional FEIs:",len(new_ids))
if __name__=="__main__":main()
