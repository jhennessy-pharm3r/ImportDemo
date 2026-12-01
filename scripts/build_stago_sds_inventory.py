#!/usr/bin/env python3
"""Index official Stago SDS-listed hazardous diagnostic kits from dated PDF lists.

This is a document-discovery dataset, not an SDS ingredient database. A listed
product is not presumed to contain a specific chemical, venom or regulated
biological material. No SDS itself is invented or treated as downloaded.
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

try:
    import fitz
except ImportError as e:
    raise SystemExit("pymupdf is required for SDS list PDF source extraction") from e

ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"data/stago/sds"
SOURCES=[
    {"id":"stago_2025","company":"Stago","date":"2025-12-16",
     "url":"https://ifu.stago.com/fileadmin/user_upload/10-Stago_Corporate/IFU___SDS/LIST1_FDS_MSDS_EUROPE_EN_20251216.pdf"},
    {"id":"biocytex_2023","company":"BioCytex","date":"2023-04-27",
     "url":"https://ifu.stago.com/fileadmin/user_upload/10-Stago_Corporate/IFU___SDS/LIST1_FDS_MSDS_EUROPE_EN_20230427.pdf"}
]
NUMBER=re.compile(r"(?<![A-Z0-9])(\d{4,6}(?:US)?)(?![A-Z0-9])",re.I)
ENTRY=re.compile(r"^\s*(?P<refs>\d{4,6}(?:US)?(?:\s*(?:[/,&]|\band\b|-)\s*\d{4,6}(?:US)?)*)\s+(?P<name>.+)$",re.I)
def clean(s):
    return " ".join(str(s or "").replace("\u00a0"," ").split()).strip()
def valid(ref,product):
    if len(product)<4 or len(product)>180:return False
    if re.search(r"^(Kits labelled|Catalog number|Version Date|Significant changes|Page|Kit designation)",product,re.I):return False
    return bool(NUMBER.fullmatch(ref.upper()) and re.search(r"[A-Za-z]",product))
def download(url,file):
    digest=hashlib.sha256()
    request=urllib.request.Request(url,headers={"User-Agent":"Pharm3r ImportDemo public Stago SDS document discovery"})
    with urllib.request.urlopen(request,timeout=100) as response,file.open("wb") as out:
        if response.status!=200:raise RuntimeError("HTTP "+str(response.status))
        for block in iter(lambda:response.read(1<<20),b""):
            digest.update(block);out.write(block)
    if file.open("rb").read(5)!=b"%PDF-":raise ValueError("SDS list did not download as PDF")
    return digest.hexdigest(),file.stat().st_size
def extract(source):
    with tempfile.TemporaryDirectory() as tmp:
        file=pathlib.Path(tmp)/"index.pdf"
        sha,nbytes=download(source["url"],file)
        pdf=fitz.open(str(file));rows=[];seen=set();candidate_lines=0
        for i,page in enumerate(pdf):
            text=page.get_text("text",sort=True)
            for line in text.splitlines():
                s=clean(line)
                match=ENTRY.match(s)
                if not match:continue
                candidate_lines+=1
                refs=NUMBER.findall(match["refs"])
                name=clean(match["name"])
                for ref in refs:
                    if not valid(ref,name):continue
                    key=(ref.upper(),name.upper())
                    if key in seen:continue
                    seen.add(key)
                    rows.append({"document_source_id":source["id"],"company_source_label":source["company"],
                       "catalogue_reference":ref.upper(),"kit_designation":name,"source_list_revision_date":source["date"],
                       "source_pdf_url":source["url"],"source_pdf_sha256":sha,"source_pdf_page":i+1,
                       "evidence_type":"manufacturer_hazardous_kit_SDS_inventory",
                       "specific_SDS_url":None,"SDS_downloaded":False,
                       "substance_composition_extracted":False,"CAS":None,
                       "regulated_material_presence_verified":False})
        if not rows:raise ValueError("Could not parse any product references from original PDF")
        return {"source":source,"pdf_sha256":sha,"pdf_bytes":nbytes,"pdf_pages":len(pdf),
                "candidate_source_lines":candidate_lines,"index_rows":len(rows),"records":rows,
                "limitation":"Product catalogue refs and hazard-list status only; ingredient and legal status require original SDS PDF"}
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    entries=[];manifest=[]
    for s in SOURCES:
        try:
            v=extract(s)
            manifest.append({k:x for k,x in v.items() if k!="records"}|{"status":"source_pdf_verified"})
            entries.extend(v["records"])
            print("FDA-material-review document queue",s["id"],"SDS list rows",v["index_rows"],flush=True)
        except Exception as e:
            manifest.append({"source":s,"status":"blocked","error":type(e).__name__+": "+str(e)[:250]})
            print("SDS LIST BLOCKER",s["id"],str(e)[:200],flush=True)
    index={"generated_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
           "source_list_count":len(SOURCES),"verified_list_count":sum(x["status"]=="source_pdf_verified" for x in manifest),
           "source_lists":manifest,"total_index_rows":len(entries),
           "unique_catalogue_references":len({x["catalogue_reference"] for x in entries}),
           "actual_SDS_documents_downloaded":0,"verified_ingredient_relationships_from_SDS":0,
           "evidence_limitations":[
              "Source is a manufacturer SDS-required kit list, not the individual SDSs.",
              "No Stago product is asserted to contain barbital, sodium azide, snake venom or animal products solely from this list.",
              "Not every SDS-required kit is necessarily actively imported to the US.",
              "The Stago and BioCytex directories can overlap and are different revisions."],
           "records":entries}
    (OUT/"index.json").write_text(json.dumps(index,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    (OUT/"manifest.json").write_text(json.dumps({k:v for k,v in index.items() if k!="records"},indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    if not entries:raise SystemExit("No valid official manufacturer SDS inventory")
if __name__=="__main__":main()
