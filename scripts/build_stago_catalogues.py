#!/usr/bin/env python3
"""Ingest source-verified Stago US commercial catalogues (2024, 2025).

Public product reference facts only are persisted; original manufacturer
PDFs are hashed, parsed, and discarded (no complete PDF republished).
This is a product catalogue, not an ingredients or imported goods assertion.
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
except ImportError as exc:
    raise SystemExit("Install PyMuPDF (pip install pymupdf)") from exc

ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"data/stago/catalogues"
SOURCES={
 "2025": "https://www.stago-us.com/sites/stago_us/files/2025-03/2025%20DSI%20Product%20Catalog%20-%20NA_PROM_24_0112.pdf",
 "2024": "https://www.stago-us.com/sites/stago_us/files/2024-04/US_Product_Catalog.pdf",
}
# Catalogue reference numbers are often 5 digits, but include -US and
# other suffixes. Keep only product-name lines that can be reconciled.
REF=re.compile(r"^(?P<ref>(?:[0-9]{4,6}[A-Za-z0-9-]{0,7}|[0-9]{5}-[0-9]))\s+(?P<name>.+)$")
PRODUCT_WORD=re.compile(r"^(STA\b|STA[- ]|ST\s?Genesia\b|Staclot|Asserachrom|Liatest|Hepato|Hemosonics|Tcoag|Trini|Control|Calibrator|Reagent|Stago|Stachrom|ST\b|TGA\b|CAT\b)",re.I)
NOISE=("TO ORDER","TO ORDERING","CUSTOMER","PRODUCT CATALOG","SYSTEMS","DIGITAL SOLUTIONS","REAGENTS",
       "CAT. NO.","PRODUCT NAME","PRODUCT DESCRIPTION","PACK.","STAGO USA")
def clean(s):
    return " ".join(str(s or "").replace("\u2022"," ").replace("\n"," ").split()).strip()
def download(url,file):
    h=hashlib.sha256()
    req=urllib.request.Request(url,headers={"User-Agent":"Pharm3r ImportDemo Stago official catalogue research"})
    with urllib.request.urlopen(req,timeout=120) as resp,file.open("wb") as dst:
        if resp.status!=200:raise ValueError("Unexpected source HTTP "+str(resp.status))
        for part in iter(lambda:resp.read(1024*1024),b""):
            dst.write(part);h.update(part)
    with file.open("rb") as src:
        if src.read(5)!=b"%PDF-":raise ValueError("Official catalogue did not return a PDF")
    return h.hexdigest(),file.stat().st_size
def valid_ref_and_name(ref,name):
    ref=clean(ref);name=clean(name)
    if not ref or not name:return False
    if not re.fullmatch(r"[0-9]{4,6}(?:[A-Z0-9-]{0,7})?",ref.upper()):return False
    if len(name)<4 or len(name)>220:return False
    if any(name.upper().startswith(w) for w in NOISE):return False
    return bool(PRODUCT_WORD.search(name) or re.match(r"^[A-Z][a-z]+(?: [A-Z][a-z]+){1,4}",name))
def from_tables(page):
    result=[]
    if not hasattr(page,"find_tables"):return result
    try:tables=page.find_tables()
    except Exception:return result
    for table in tables.tables:
        try:rows=table.extract()
        except Exception:continue
        for row in rows:
            if not row or len(row)<2:continue
            ref=clean(row[0])
            product_cell=str(row[1] or "")
            # The first PDF cell line is the commercial name; subsequent
            # lines in the SAME cell are descriptions/analytes, NOT part of SKU.
            name=clean(product_cell.splitlines()[0]).split("\u2022")[0]
            if valid_ref_and_name(ref,name):
                result.append({"reference_number":ref,
                               "product_name":name[:180],
                               "extraction_method":"pymupdf_table",
                               "source_row_cells":len(row),
                               "detailed_product_row":bool(len(row)>=4 and "\n" in product_cell)})
    return result
def from_text(page):
    result=[]
    lines=[clean(x) for x in page.get_text("text",sort=True).splitlines() if clean(x)]
    for i,line in enumerate(lines):
        m=REF.match(line)
        if m and valid_ref_and_name(m["ref"],m["name"]):
            result.append({"reference_number":m["ref"],"product_name":m["name"][:180],
                           "extraction_method":"pymupdf_text"})
        if re.fullmatch(r"[0-9]{4,6}[A-Za-z0-9-]{0,7}",line) and i+1<len(lines):
            title=lines[i+1]
            if valid_ref_and_name(line,title):
                result.append({"reference_number":line,"product_name":title[:180],
                               "extraction_method":"pymupdf_text_next_line"})
    return result
def page_kind(text):
    s=text.upper()
    for marker,label in [("RESEARCH PRODUCTS","Research"),
                         ("CALIBRATORS & CONTROLS","Calibrators and controls"),
                         ("SCREENING TESTS","Screening assays"),
                         ("THROMBOPHILIA","Thrombophilia"),
                         ("REAGENTS","Reagents"),
                         ("SOLUTIONS & DISPOSABLES","Solutions and disposables"),
                         ("SYSTEMS","Instruments and systems")]:
        if marker in s:return label
    return "Other"
def extract(version,url):
    with tempfile.TemporaryDirectory() as temp:
        file=pathlib.Path(temp)/"source.pdf"
        sha,nbytes=download(url,file)
        doc=fitz.open(str(file))
        rows=[];pages_with_products=0;table_count=0;text_count=0
        for page_idx,page in enumerate(doc):
            category=page_kind(page.get_text("text",sort=True))
            table=from_tables(page)
            fallback=from_text(page)
            selected=table or fallback
            if table:table_count+=len(table)
            else:text_count+=len(fallback)
            if selected:pages_with_products+=1
            for item in selected:
                item.update({"source_year":int(version),"source_catalogue_url":url,
                     "source_pdf_sha256":sha,"source_page":page_idx+1,
                     "jurisdiction":"US",
                     "regulatory_ingredient_composition_status":"not_determined",
                     "import_shipment_link_status":"not_verified"})
                rows.append(item)
        unique={};ambiguities=[]
        for item in rows:
            key=item["reference_number"].upper()
            if key not in unique:
                unique[key]=item
            else:
                prior=unique[key]
                rank=lambda x: (1 if x.get("detailed_product_row") else 0,
                                1 if x.get("extraction_method")=="pymupdf_table" else 0)
                if rank(item)>rank(prior):unique[key]=item
                elif rank(item)==rank(prior) and item["product_name"]!=prior["product_name"]:
                    ambiguities.append({"ref":key,"first":prior["product_name"],"other":item["product_name"],
                                        "pages":[prior["source_page"],item["source_page"]]})
        records=sorted(unique.values(),key=lambda x:(x["reference_number"],x["product_name"]))
        return {"version":int(version),"source_url":url,"source_pdf_sha256":sha,
                "source_pdf_bytes":nbytes,"pages_scanned":len(doc),
                "pages_with_detected_product_refs":pages_with_products,
                "raw_product_reference_candidates":len(rows),
                "unique_product_reference_name_pairs":len(records),
                "table_parse_candidate_rows":table_count,
                "fallback_text_candidate_rows":text_count,
                "ambiguous_top_rank_product_name_rows":ambiguities[:60],
                "extraction_limitations":"Automatic detection can miss or misread catalog rows; validate against source pages before asserting full product catalogue coverage",
                "products":records}
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    results=[];combined={}
    for year,url in SOURCES.items():
        try:
            result=extract(year,url)
            if not result["products"]:raise ValueError("PDF source parsed but no verifiable reference/name pairs")
            (OUT/("stago_us_"+year+".json")).write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
            results.append({k:v for k,v in result.items() if k!="products"}|{"status":"verified_parsed"})
            for p in result["products"]:
                k=p["reference_number"]
                current=combined.get(k)
                if not current or p["source_year"]>current["source_year"]:
                    combined[k]=p
            print("CATALOGUE",year,"pages",result["pages_scanned"],"products",len(result["products"]),flush=True)
        except Exception as e:
            results.append({"version":int(year),"source_url":url,"status":"blocked",
                "reason":type(e).__name__+": "+str(e)[:280]})
            print("CATALOGUE BLOCKER",year,str(e)[:280],flush=True)
    unique=sorted(combined.values(),key=lambda x:x["reference_number"])
    summary={"as_of":dt.datetime.now(dt.timezone.utc).isoformat(),
             "sources":results,"distinct_latest_reference_numbers":len(unique),
             "products":unique,
             "limitations":["Products with a reference may change composition between editions",
               "Catalogue inclusion is neither proof of import nor an HTSUS/DEA/APHIS permit determination",
               "If there are duplicate reference codes with different names, version-specific source records control"]}
    (OUT/"product_master.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    (OUT/"manifest.json").write_text(json.dumps({k:v for k,v in summary.items() if k!="products"},indent=2)+"\n",encoding="utf-8")
    if not unique:raise SystemExit("No verified Stago public catalogue extracted")
if __name__=="__main__":main()
