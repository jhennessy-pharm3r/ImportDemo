#!/usr/bin/env python3
"""Extract FDA import refusal report line records for Stago-group FEIs/names (2002+).

Only exact MANUFACTURER FEI values prove manufacturer-identity association.
Name-only matches are REVIEW ONLY. FDA refusal lines are not all imports.
No refusal-rate denominator, actual CBP importer, HTSUS or tariff is inferred.
"""
from __future__ import annotations
import argparse
import collections
import csv
import datetime as dt
import hashlib
import io
import json
import pathlib
import re
import tempfile
import urllib.error
import urllib.request
import zipfile

ROOT=pathlib.Path(__file__).resolve().parents[1]
REGISTRY=ROOT/"data/stago/facility_registry.json"
BASE="https://www.accessdata.fda.gov/scripts/importrefusals/downloads/"
SOURCES={
 "2002-2006":"Import_Refusal_2002-2006.zip",
 "2007-2010":"Import_Refusal_2007-2010.zip",
 "2011-2013":"Import_Refusal_2011-2013.zip",
 "2014-2018":"Import_Refusal_2014-2018.zip",
 "2019-2023":"Import_Refusal_2019-2023.zip",
 "2024-present":"Import_Refusal_2024-present.zip"}
ALIASES=("DIAGNOSTICA STAGO","STAGO DIAGNOSIS TECHNOLOGY","BEIJING STAGO",
 "TCOAG","T COAG","HEMOSONICS","HEMO SONICS","DSRV INC",
 "BIOCYTEX","AGRO BIO","THROMBINOSCOPE","SYNAPSE RESEARCH INSTITUTE",
 "STAGO BIOCARE","STAGO BNL","STAGO ITALIA","STAGO DEUTSCHLAND",
 "STAGO BRASIL","STAGO INDIA")
def norm(s):return " ".join(re.findall(r"[A-Z0-9]+",str(s or "").upper()))
ALIASES=tuple(norm(s) for s in ALIASES)
def normalkey(s):return "".join(re.findall(r"[A-Z0-9]+",str(s or "").upper()))
def candidate(s):
    text=norm(s)
    return bool(text and any(text==v or text.startswith(v+" ") for v in ALIASES))
def columns(headers):
    def one(*keys):
        wanted=set(keys)
        return next((h for h in headers if normalkey(h) in wanted),None)
    return {
      "manufacturer_fei":one("MANUFACTURERFEI","MANUFACTURERFEINUMBER","MFRFEI","MFRFEINUMBER","FEINUMBER","MFGFIRMFEINUM","MFGFIRMFEINUMBER"),
      "manufacturer_name":one("MANUFACTURERNAME","MFRNAME","MANUFACTURERLEGALNAME","FIRMNAME","LGLNAME"),
      "shipper_name":one("SHIPPERNAME","SHIPPERLEGALNAME"),
      "importer_name":one("IMPORTERNAME","IMPORTERLEGALNAME"),
      "entry_number":one("ENTRYNUM","ENTRYNUMBER","ENTRYNUMBR"),
      "doc_number":one("RFRNCDOCID","DOCID","DOCUMENTNUMBER"),
      "line_number":one("LINENUM","LINENUMBER"),
      "line_suffix":one("LINESFXID","LINESUFFIXID"),
      "refusal_date":one("REFUSALDATE","DATEOFREFUSAL","REFUSALDT","REFDATE"),
      "product_code":one("PRODUCTCODE"),
      "product_description":one("PRDCTCODEDESCTEXT","PRODUCTCODEDESCRIPTION","PRODUCTDESCRIPTION"),
      "refusal_charges":one("REFUSALCHARGES","CHARGES"),
      "reported_country":one("ISOCNTRYCODE","MANUFACTURERCOUNTRY","COUNTRYCODE")}
def download(url,file):
    request=urllib.request.Request(url,headers={"User-Agent":"Pharm3r Stago FDA refusal source research/1.0","Accept":"application/zip,*/*"})
    digest=hashlib.sha256()
    with urllib.request.urlopen(request,timeout=120) as stream,file.open("wb") as output:
        if stream.status!=200:raise ValueError("Expected HTTP 200, got "+str(stream.status))
        while True:
            piece=stream.read(1024*1024)
            if not piece:break
            digest.update(piece);output.write(piece)
    return digest.hexdigest()
def process(key,output,identities):
    url=BASE+SOURCES[key]
    result={"archive_group":key,"source_url":url,"source_status":"pending",
            "source_rows":0,"matched_lines":0,"match_types":{},
            "members":[],"source_zip_sha256":None}
    output.mkdir(parents=True,exist_ok=True)
    matched=collections.Counter()
    with tempfile.TemporaryDirectory() as tmp:
        file=pathlib.Path(tmp)/"source.zip"
        try:
            try:
                result["source_zip_sha256"]=download(url,file)
            except urllib.error.HTTPError as exc:
                if exc.code!=404:raise
                alternate="https://www.accessdata.fda.gov/scripts/ImportRefusals/downloads/"+SOURCES[key]
                result["alternate_official_url_attempted"]=alternate
                result["source_zip_sha256"]=download(alternate,file)
                result["source_url"]=alternate
            with zipfile.ZipFile(file) as archive, (output/(key+".jsonl")).open("w",encoding="utf-8") as sink:
                for entry in archive.infolist():
                    if not entry.filename.lower().endswith(".csv"):
                        continue
                    if "CHARGE" in normalkey(entry.filename):
                        continue
                    if entry.file_size<1:continue
                    r={"filename":entry.filename,"source_rows":0,"matched_lines":0,"zip_member_crc32":f"{entry.CRC:08x}"}
                    with archive.open(entry) as binary:
                        csv.field_size_limit(16*1024*1024)
                        reader=csv.DictReader(io.TextIOWrapper(binary,encoding="utf-8-sig",errors="replace",newline=""))
                        cols=columns(reader.fieldnames or [])
                        r["fieldnames"]=reader.fieldnames
                        r["column_mapping"]=cols
                        if not cols["manufacturer_fei"] and not cols["manufacturer_name"]:
                            raise ValueError("Missing manufacturer identity columns in "+entry.filename+": "+str(reader.fieldnames))
                        r["fieldnames"]=reader.fieldnames
                        r["column_mapping"]=cols
                        for rownumber,row in enumerate(reader,start=2):
                            r["source_rows"]+=1;result["source_rows"]+=1
                            fei=str(row.get(cols["manufacturer_fei"]) or "").strip() if cols["manufacturer_fei"] else ""
                            name=str(row.get(cols["manufacturer_name"]) or "").strip() if cols["manufacturer_name"] else ""
                            shipper=str(row.get(cols["shipper_name"]) or "").strip() if cols["shipper_name"] else ""
                            importer=str(row.get(cols["importer_name"]) or "").strip() if cols["importer_name"] else ""
                            if fei in identities:match="confirmed_manufacturer_fei"
                            elif candidate(name):match="manufacturer_name_review"
                            elif candidate(shipper):match="shipper_name_review"
                            elif candidate(importer):match="importer_name_review"
                            else:continue
                            matched[match]+=1
                            r["matched_lines"]+=1;result["matched_lines"]+=1
                            sink.write(json.dumps({"source_group":key,"zip_member":entry.filename,
                                   "source_row":rownumber,"match_type":match,
                                   "matched_facility_id":identities.get(fei),
                                   "reported_manufacturer_fei":fei or None,
                                   "source_record":row},ensure_ascii=False,separators=(",",":"))+"\n")
                    result["members"].append(r)
        except (urllib.error.URLError,zipfile.BadZipFile,ValueError,OSError,csv.Error) as e:
            # Blockers are recorded; don't call a failed source "zero refusals".
            result["source_status"]="blocked"
            result["error"]=type(e).__name__+": "+str(e)[:320]
            return result
    result["match_types"]=dict(matched)
    result["source_status"]="verified"
    out=output/(key+".jsonl")
    h=hashlib.sha256()
    with out.open("rb") as binary:
        for buf in iter(lambda:binary.read(1024*1024),b""):h.update(buf)
    result["matched_rows_sha256"]=h.hexdigest()
    return result
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--groups",nargs="*",choices=sorted(SOURCES),default=list(SOURCES))
    p.add_argument("--out",type=pathlib.Path,default=ROOT/"data/stago/refusals")
    a=p.parse_args()
    x=json.loads(REGISTRY.read_text(encoding="utf-8"))
    ids={str(f["fei"]).strip():f["id"] for f in x["facilities"] if f.get("fei")}
    results=[]
    for key in a.groups:
        r=process(key,a.out,ids);results.append(r)
        print(key,r["source_status"],"rows",r["source_rows"],
              "matched",r["matched_lines"],r.get("error",""),flush=True)
    summary={"generated_at":dt.datetime.now(dt.timezone.utc).isoformat(),
             "source_portal":"https://www.accessdata.fda.gov/scripts/importrefusals/index.cfm",
             "records":results,
             "verified_groups":sum(x["source_status"]=="verified" for x in results),
             "blocked_groups":sum(x["source_status"]=="blocked" for x in results),
             "matches_confirmed_fei":sum(x["match_types"].get("confirmed_manufacturer_fei",0) for x in results),
             "matches_name_review":sum(x["matched_lines"]-x["match_types"].get("confirmed_manufacturer_fei",0) for x in results),
             "important":"A blocked or unavailable source is NOT zero refusals. A refusal-rate percentage requires matched same-period import denominator."}
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/"manifest.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    if not summary["verified_groups"]:
        raise SystemExit("No official refusal group successfully verified")
if __name__=="__main__":main()
