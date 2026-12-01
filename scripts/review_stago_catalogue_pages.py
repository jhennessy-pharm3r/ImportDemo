#!/usr/bin/env python3
"""Verify dated catalogue REF/name source-page observations and reconcile conflicts.
Retains all candidates; no global master overwrite or ingredient/transaction inference."""
import collections,datetime as dt,hashlib,json,pathlib,re,tempfile,unicodedata
import fitz
from stago_catalogue_parser import download,from_tables,from_text
ROOT=pathlib.Path(__file__).resolve().parents[1]
DIR=ROOT/"reports/regulated/source-expansion"
OUT=ROOT/"reports/regulated/catalogue-page-review.json"
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def norm(v):return re.sub(r"[^a-z0-9]","",unicodedata.normalize("NFKC",str(v or "")).lower().replace("®","").replace("™",""))
def main():
    editions=[read(DIR/(name+".json")) for name in ("us-2019","ca-2022","ca-2025","it-2022")]
    current=read(ROOT/"data/stago/catalogues/product_master.json")["products"]
    current_by_ref={x["reference_number"].upper():x for x in current}
    names=collections.defaultdict(set)
    for d in editions:
        for x in d["products"]:names[x["reference_number"].upper()].add(norm(x["product_name"]))
    for x in current:names[x["reference_number"].upper()].add(norm(x["product_name"]))
    results=[];summaries=[]
    for d in editions:
        with tempfile.TemporaryDirectory() as tmp:
            f=pathlib.Path(tmp)/"source.pdf"
            sha,size=download(d["source_url"],f)
            if sha!=d["source_pdf_sha256"]:raise ValueError("Original PDF revision changed: "+d["id"])
            conflicts={x["ref"].upper() for x in d.get("ambiguous_top_rank_product_name_rows",[])}
            with fitz.open(f) as doc:
                pages={}
                for x in d["products"]:
                    page=x["source_page"]
                    assert 1<=page<=len(doc)
                    if page not in pages:
                        p=doc[page-1];pages[page]=(norm(p.get_text()),from_tables(p),from_text(p))
                    txt,tables,texts=pages[page];ref=x["reference_number"];name=x["product_name"];refkey=ref.upper()
                    exact=lambda row:row["reference_number"].upper()==refkey and norm(row["product_name"])==norm(name)
                    tab=any(exact(row) for row in tables)
                    adjacent=any(exact(row) for row in texts)
                    markers=norm(ref) in txt and norm(name) in txt
                    cross=names[refkey]
                    prior=current_by_ref.get(refkey)
                    conflict=(refkey in conflicts or len(cross)>1)
                    status=("name_conflict_review" if conflict else
                            "source_table_pair_corroborated" if tab else
                            "source_text_pair_corroborated" if adjacent and markers else
                            "source_markers_only_review" if markers else "source_page_unresolved")
                    results.append({"edition_id":d["id"],"jurisdiction":d["jurisdiction"],"source_year":d["version"],"reference_number":ref,"product_name":name,"source_url":d["source_url"],"source_pdf_sha256":sha,"source_page":page,"source_table_pair_match":tab,"source_text_pair_match":adjacent,"source_page_markers_present":markers,"within_edition_name_conflict":refkey in conflicts,"cross_edition_distinct_normalized_names":len(cross),"current_us_master_exact_ref_name_match":bool(prior and norm(prior["product_name"])==norm(name)),"review_status":status,"manual_visual_review_completed":False,"current_product_identity_verified":False,"ingredient_or_shipment_verified":False})
            subset=[x for x in results if x["edition_id"]==d["id"]]
            summaries.append({"edition_id":d["id"],"source_url":d["source_url"],"source_pdf_sha256":sha,"source_bytes":size,"source_pages":len(pages),"candidate_count":len(subset),"by_status":dict(collections.Counter(x["review_status"] for x in subset))})
    assert len(results)==sum(len(d["products"]) for d in editions)==556
    assert len({(x["edition_id"],x["reference_number"]) for x in results})==len(results)
    report={"as_of":dt.datetime.now(dt.timezone.utc).isoformat(),"candidate_count":len(results),"distinct_reference_strings":len({x["reference_number"].upper() for x in results}),"by_status":dict(collections.Counter(x["review_status"] for x in results)),"current_us_master_exact_ref_name_matches":sum(x["current_us_master_exact_ref_name_match"] for x in results),"editions":summaries,"records":results,"limitations":"Original hash and source-page checks are machine corroboration, not independent visual verification of every row. Conflicts are quarantined; no overseas or historical REF promoted to the current US master."}
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print("CATALOGUE PAGE AUDIT",report["candidate_count"],report["by_status"],"current US REF+name matches",report["current_us_master_exact_ref_name_matches"],flush=True)
if __name__=="__main__":main()
