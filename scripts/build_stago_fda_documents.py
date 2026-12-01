#!/usr/bin/env python3
"""Download publicly accessible official FDA 510(k) decision/summary PDFs.

Retains source SHA-256, exact K number, page count and *candidate* pages for
manual composition review, never text snippets that might include personal
regulatory correspondent details. Does NOT infer chemical composition from
PDF search hits. Missing/blocked PDFs remain unknown.
"""
from __future__ import annotations
import datetime as dt
import hashlib
import json
import pathlib
import re
import tempfile
import urllib.error
import urllib.request

try:
    import fitz
except ImportError as exc:
    raise SystemExit("Install PyMuPDF") from exc

ROOT=pathlib.Path(__file__).resolve().parents[1]
INPUT=ROOT/"data/stago/regulatory/510k.json"
OUT=ROOT/"data/stago/fda_documents"
PDF_BASE="https://www.accessdata.fda.gov/cdrh_docs/"
CUES=re.compile(r"\b(reagent\s+composition|kit\s+contents|composition\s+of\s+reagents|materials?\s+of\s+construction|chemical\s+components?|formulation|venom|barbital|phospholipid)\b",re.I)
MAX_BYTES=32*1024*1024
def source_for(number):
    if not re.fullmatch(r"K[0-9]{6}",number):raise ValueError("Invalid FDA K number "+number)
    return PDF_BASE+"pdf"+str(int(number[1:3]))+"/"+number+".pdf"
def pdf_info(item):
    record=item["record"]
    kn=record["k_number"].upper().strip()
    url=source_for(kn)
    row={"k_number":kn,"applicant":record.get("applicant"),"device_name":record.get("device_name"),
         "FDA_decision_date":record.get("decision_date"),"fda_product_code":record.get("product_code"),
         "source_pdf_url":url,"source_kind":"FDA original 510(k) PDF",
         "status":"pending","pdf_sha256":None,"candidate_composition_pages":[],
         "composition_confirmed_by_machine":False,
         "FDA_original_document_identity_verified":False}
    request=urllib.request.Request(url,headers={"User-Agent":"Pharm3r ImportDemo FDA source document audit","Accept":"application/pdf,*/*"})
    try:
        with tempfile.TemporaryDirectory() as temp:
            file=pathlib.Path(temp)/"original.pdf";sha=hashlib.sha256();size=0
            with urllib.request.urlopen(request,timeout=85) as response,file.open("wb") as output:
                if response.status!=200:raise RuntimeError("HTTP "+str(response.status))
                for block in iter(lambda:response.read(512*1024),b""):
                    size+=len(block)
                    if size>MAX_BYTES:raise ValueError("FDA PDF exceeds 32MiB limit")
                    sha.update(block);output.write(block)
            with file.open("rb") as f:
                if f.read(5)!=b"%PDF-":raise ValueError("FDA source did not return a PDF")
            doc=fitz.open(str(file))
            if not 1<=len(doc)<=300:raise ValueError("Suspicious PDF page count")
            pages=[];text=[]
            for i,page in enumerate(doc):
                s=page.get_text("text",sort=True) or ""
                if CUES.search(s):pages.append(i+1)
                text.append(s)
            normalized=re.sub(r"[^A-Z0-9]","",(" ".join(text)).upper())
            row.update({"pdf_sha256":sha.hexdigest(),"pdf_bytes":size,"pdf_pages":len(doc),
                        "candidate_composition_pages":pages[:25],
                        "FDA_original_document_identity_verified":kn in normalized,
                        "status":"verified_pdf_and_K_number" if kn in normalized else "downloaded_document_identity_review"})
    except urllib.error.HTTPError as e:
        row.update({"status":"not_accessible_http","failure_reason":"HTTP "+str(e.code)})
    except (urllib.error.URLError,TimeoutError,RuntimeError,ValueError,fitz.FileDataError) as e:
        row.update({"status":"source_error","failure_reason":type(e).__name__+": "+str(e)[:250]})
    return row
def main():
    source=json.loads(INPUT.read_text(encoding="utf-8"))["records"]
    unique={r["record"]["k_number"]:r for r in source if re.fullmatch(r"K[0-9]{6}",r["record"].get("k_number",""))}
    rows=[]
    for number in sorted(unique):
        item=pdf_info(unique[number]);rows.append(item)
        print(number,item["status"],item.get("pdf_pages"),item.get("failure_reason",""),flush=True)
    ok=sum(r["status"]=="verified_pdf_and_K_number" for r in rows)
    unresolved=[r["k_number"] for r in rows if r["status"]!="verified_pdf_and_K_number"]
    data={"as_of":dt.datetime.now(dt.timezone.utc).isoformat(),
          "source_kind":"FDA original official 510(k) public PDF source",
          "source_510k_records":len(source),"source_distinct_k_numbers":len(unique),
          "verified_FDA_PDF_count":ok,"unresolved_PDF_count":len(unresolved),
          "unresolved_K_numbers":unresolved,
          "reagent_composition_candidate_documents":sum(bool(r["candidate_composition_pages"]) for r in rows),
          "machine_confirmed_ingredient_relationship_count":0,
          "manual_source_verified_fda_composition_record":"K061805 — see data/regulated/stago_historical_fda_composition.json",
          "documents":rows,
          "limitations":[
              "A document containing the word composition does not prove a particular product ingredient.",
              "FDA K-number PDF could be missing/blocked or scanned OCR; absence of text is not evidence of no chemical.",
              "PDF includes original submission and/or clearance; applicant and modern product relationships are separate.",
              "Original FDA PDF content is linked, not republished.",
              "No SKU-specific customs import or modern SDS composition is inferred."]}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/"manifest.json").write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    if not ok:raise SystemExit("No original FDA 510(k) PDFs could be verified")
if __name__=="__main__":main()
