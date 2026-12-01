#!/usr/bin/env python3
"""Reopen the actual US catalogue, verify the previously observed extraction error
against the original bytes, and capture exact order blocks for review."""
import hashlib,json,pathlib,urllib.request,fitz
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"reports/regulated/us-catalogue-order-block-audit.json"
d=json.loads((ROOT/"data/stago/catalogues/product_master.json").read_text())
rows=[r for r in d["products"] if r["reference_number"] in ("59022","86938")]
out=[]
for url in sorted({r["source_catalogue_url"] for r in rows}):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Pharm3r original catalogue review"}),timeout=90) as r:raw=r.read(30*1024*1024+1)
    assert len(raw)<=30*1024*1024
    sha=hashlib.sha256(raw).hexdigest()
    with fitz.open(stream=raw,filetype="pdf") as doc:
        for row in [r for r in rows if r["source_catalogue_url"]==url]:
            assert sha==row["source_pdf_sha256"]
            p=doc[row["source_page"]-1];blocks=[{"bbox":list(b[:4]),"text":b[4]} for b in p.get_text("blocks") if b[6]==0 and row["reference_number"] in b[4]]
            assert blocks
            out.append({"reference_number":row["reference_number"],"source_url":url,"source_sha256":sha,"source_page":row["source_page"],"prior_name":row["product_name"],"order_blocks":blocks})
OUT.write_text(json.dumps({"status":"original_us_order_blocks_recovered","records":out},indent=2,ensure_ascii=False)+"\n")
for x in out:print(x["reference_number"],x["order_blocks"],flush=True)
