#!/usr/bin/env python3
"""Bounded audit of additional original public sources; never republish source PDFs.
Candidate catalogue names are not promoted to verified global SKU identities."""
from __future__ import annotations
import concurrent.futures
import datetime as dt
import hashlib
import json
import pathlib
import re
import tempfile
import urllib.request
import urllib.error
from html.parser import HTMLParser
import fitz
from stago_catalogue_parser import extract

ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"reports/regulated/source-expansion"
OUT.mkdir(parents=True,exist_ok=True)
SITES=json.loads((ROOT/"data/regulated/stago_regulatory_site_evidence.json").read_text())
def request(url,limit=70*1024*1024):
    req=urllib.request.Request(url,headers={"User-Agent":"Pharm3r ImportDemo official public source evidence audit"})
    with urllib.request.urlopen(req,timeout=100) as res:
        content=res.read(limit+1)
        if len(content)>limit:raise ValueError("source exceeds explicit audit size cap")
        return content,res.status,res.geturl(),res.headers.get("Content-Type")
def normal(t):return re.sub(r"[^a-z0-9]","",t.lower())
def pdf_audit(kind,url):
    raw,status,final,ctype=request(url)
    if not raw.startswith(b"%PDF-"):raise ValueError("source response is not PDF")
    sha=hashlib.sha256(raw).hexdigest()
    with fitz.open(stream=raw,filetype="pdf") as doc:
        pages=[p.get_text() for p in doc]
    a={"id":kind,"url":url,"final_url":final,"http_status":status,"source_sha256":sha,"source_bytes":len(raw),"pages":len(pages),"text_pages":sum(bool(p.strip()) for p in pages),"status":"downloaded_hashed_text_audited"}
    if kind=="drap":
        verified=[]
        for row in SITES["records"]:
            n=row["source_pdf_page"]-1
            region=" ".join(pages[max(0,n-1):min(len(pages),n+2)])
            marker=row["reference_number"]
            address=normal("Rue Constantin Pecqueur")
            ref_match=bool(re.search(r"(?<![0-9])"+re.escape(marker)+r"(?![0-9])",region))
            address_match=address in normal(region)
            verified.append({"id":row["id"],"reference_number":marker,"page":n+1,"ref_present_near_page":ref_match,"declared_address_present_near_page":address_match})
        a["row_checks"]=verified
        a["rows_passing_bounded_text_check"]=sum(x["ref_present_near_page"] and x["declared_address_present_near_page"] for x in verified)
        a["limitations"]="Nearby text markers corroborate source identity, not independent semantic re-review of each relationship."
    elif kind=="dea":
        aliases=["stago","tcoag","biocytex","diagnostica stago"]
        a["manufacturer_name_screen"]={alias:[i+1 for i,t in enumerate(pages) if alias in t.lower()] for alias in aliases}
        a["limitations"]="Name-screen only; scanned text, other legal names, formulations and exemptions after list cutoff may be missed. No product-specific exemption determination."
    elif kind=="pool-norm":
        a["pool_norm_name_pages"]=[i+1 for i,t in enumerate(pages) if "pool norm" in t.lower()]
        a["human_plasma_context_pages"]=[i+1 for i,t in enumerate(pages) if "plasma" in t.lower() and ("human" in t.lower() or "donor" in t.lower())]
    return a
def catalogue(kind,year,jurisdiction,url):
    result=extract(str(year),url)
    for row in result["products"]:
        row["jurisdiction"]=jurisdiction
        row["verification_status"]="machine_extracted_candidate_review_required"
    result["jurisdiction"]=jurisdiction
    result["status"]="candidate_extraction_complete_not_verified_master"
    result["id"]=kind
    (OUT/(kind+".json")).write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
    return {k:v for k,v in result.items() if k!="products"}
class PublicLinks(HTMLParser):
    def __init__(self):super().__init__();self.links=[];self.forms=[]
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=="form":self.forms.append({k:d.get(k) for k in ["action","method"]})
        if tag=="a" and d.get("href"):self.links.append(d["href"])
def portal():
    url="https://ifu.stago.com/detail/"
    raw,status,final,ctype=request(url,5*1024*1024)
    p=PublicLinks();p.feed(raw.decode("utf-8","replace"))
    return {"id":"ifu-sds-portal","url":url,"final_url":final,"http_status":status,"source_sha256":hashlib.sha256(raw).hexdigest(),"status":"public_landing_page_audited","public_forms":p.forms,"public_pdf_links":[u for u in p.links if ".pdf" in u.lower()],"individual_IFU_SDS_verified":0,"limitations":"Public landing page only. No inferred hidden endpoints, access bypass or product-level document match."}
def refusal(kind,url):
    raw,status,final,ctype=request(url,150*1024*1024)
    import io,zipfile
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        bad=z.testzip()
        if bad:raise ValueError("CRC error "+bad)
        members=[{"name":i.filename,"size":i.file_size,"crc32":f"{i.CRC:08x}"} for i in z.infolist()]
    return {"id":kind,"url":url,"final_url":final,"http_status":status,"source_bytes":len(raw),"source_sha256":hashlib.sha256(raw).hexdigest(),"status":"downloaded_crc_verified_pending_normalization","members":members}
def safe(kind,url,fn,*args):
    try:return fn(*args)
    except Exception as e:
        return {"id":kind,"url":url,"status":"blocked_or_validation_failed","reason":type(e).__name__+": "+str(e)[:350],"http_status":getattr(e,"code",None)}
def main():
    tasks=[]
    for kind,url in [("drap","https://www.dra.gov.pk/wp-content/uploads/2025/08/document.pdf"),("dea","https://www.deadiversion.usdoj.gov/schedules/exempt/exempt_chemlist.pdf"),("pool-norm","https://www.accessdata.fda.gov/cdrh_docs/pdf14/K142132.pdf")]:
        tasks.append((kind,url,pdf_audit,kind,url))
    for kind,year,jurisdiction,url in [
       ("us-2019",2019,"US","https://www.stago-us.com/sites/stago_us/files/2022-12/2019_USProduct_Catalog_lowres.pdf"),
       ("ca-2022",2022,"CA","https://webca.stago.com/sites/stago_ca/files/2022-12/Catalogue-Stago-English-2022.pdf"),
       ("ca-2025",2025,"CA","https://webca.stago.com/sites/stago_ca/files/2025-04/SCL%20Product%20Catalog_0.pdf"),
       ("it-2022",2022,"IT","https://webit.stago.com/sites/stago_it/files/2023-01/Catalogue-Stago-EN-2022.pdf")]:
        tasks.append((kind,url,catalogue,kind,year,jurisdiction,url))
    for group in ["2014-2018","2019-2023"]:
        url="https://www.accessdata.fda.gov/scripts/importrefusals/downloads/Import_Refusal_"+group+".zip"
        tasks.append(("refusals-"+group,url,refusal,"refusals-"+group,url))
    tasks.append(("ifu-sds-portal","https://ifu.stago.com/detail/",portal))
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        results=list(pool.map(lambda t:safe(*t),tasks))
    report={"as_of":dt.datetime.now(dt.timezone.utc).isoformat(),"status":"partial_audit_results","sources":results,"limitations":"Candidate catalogue extractions are separate jurisdiction/date records, not additions to verified product master. Original PDFs and ZIPs not committed. No undocumented permit, tariff or shipment relationship inferred."}
    (OUT/"manifest.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    for x in results:print(x["id"],x["status"],x.get("rows_passing_bounded_text_check",x.get("unique_product_reference_name_pairs",x.get("reason",""))),flush=True)
if __name__=="__main__":main()
