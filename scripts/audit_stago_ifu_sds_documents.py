#!/usr/bin/env python3
"""Verify public IFU/SDS PDF bytes and document identity separately from formulation."""
import collections,datetime,hashlib,json,os,pathlib,re
import fitz
ROOT=pathlib.Path(__file__).resolve().parents[1]
REPORT=ROOT/"reports/regulated/ifu-sds-public-search.json"
OUT=ROOT/"reports/regulated/ifu-sds-verified-documents.json"
TEMP=pathlib.Path(os.environ.get("STAGO_DOC_TEMP","/tmp/stago-public-documents"))
def main():
    d=json.loads(REPORT.read_text())
    rows=[]
    for r in d["documents"]:
        if not r.get("source_sha256"):continue
        try:
            raw=(TEMP/(r["source_sha256"]+".pdf")).read_bytes()
            assert hashlib.sha256(raw).hexdigest()==r["source_sha256"]
            with fitz.open(stream=raw,filetype="pdf") as doc:
                pages=[p.get_text() for p in doc]
            ref=r["reference_number"]
            ref_pages=[i+1 for i,t in enumerate(pages) if re.search(r"(?<![A-Za-z0-9])"+re.escape(ref)+r"(?![A-Za-z0-9])",t,re.I)]
            title="\n".join(pages[:2])
            kind="SDS" if re.search(r"safety data sheet|fiche de données de sécurité|sicherheitsdatenblatt",title,re.I) else "IFU_candidate" if re.search(r"instructions for use|intended use|reagents",title,re.I) else "unclassified"
            manufacturer=bool(re.search(r"\bstago\b|\bbiocytex\b",title,re.I))
            status="source_ref_and_manufacturer_corroborated" if ref_pages and manufacturer and kind!="unclassified" else "document_identity_review"
            rows.append({**r,"document_type":kind,"pages":len(pages),"text_pages":sum(bool(t.strip()) for t in pages),"ref_present_on_pages":ref_pages,"manufacturer_text_present":manufacturer,"document_status":status,
               "product_document_identity_verified":False,"composition_review_completed":False,"ingredient_or_shipment_verified":False,
               "limitations":"Machine reference/brand/document-type corroboration only; market, revision, exact preparation and manual identity/ingredient review are separate."})
        except Exception as e:
            rows.append({**r,"document_status":"pdf_validation_failed","error":str(e)[:300]})
    report={"as_of":datetime.datetime.now(datetime.timezone.utc).isoformat(),"source":d["source"],"market":"US","search_status":d["status"],"references_requested":len(d["requested_references"]),"references_attempted":d["references_attempted"],"unique_original_pdfs_downloaded":d["original_pdfs_downloaded"],"candidate_document_observations":len(rows),"by_status":dict(collections.Counter(x["document_status"] for x in rows)),"records":rows,"actual_product_specific_documents_manually_verified":0,"limitation":"No product-specific composition, current formulation, permit, exemption or shipment asserted from a PDF download alone."}
    OUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print("STAGO DOCUMENT AUDIT",report["references_attempted"],report["unique_original_pdfs_downloaded"],report["by_status"])
    if not rows:raise SystemExit("No original product PDF obtained; inspect source search report")
if __name__=="__main__":main()
