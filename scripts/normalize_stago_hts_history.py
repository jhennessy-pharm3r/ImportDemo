#!/usr/bin/env python3
"""Extract published duty columns and statistical suffixes from pinned official USITC chapter PDFs.

The left code column and statistical suffix column identify rows. Column 1 general,
special and column 2 text are read from their own horizontal bands before the next
row. Verify the full current edition against the independent official JSON export
before allowing any historical reference rows into the app. This is reference text,
not a legal rate calculation, Chapter 99 determination, or Stago classification.
"""
import collections,datetime as dt,hashlib,json,pathlib,re,urllib.request
import fitz
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"reports/regulated/hts-normalized-history-audit.json"
HEADINGS={"3822","9018","9027"}
COLUMNS={"general":(376,444),"special":(444,521),"other":(521,590)}
def load(p):return json.loads((ROOT/p).read_text(encoding="utf-8"))
def digest(b):return hashlib.sha256(b).hexdigest()
def norm(v):return re.sub(r"\s+","",str(v or ""))
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Pharm3r official source verification","Accept":"application/pdf,*/*"}),timeout=120) as res:
        raw=res.read(40*1024*1024+1)
        assert res.status==200 and 0<len(raw)<=40*1024*1024 and raw.startswith(b"%PDF-")
        return raw
def ordered(ws):return sorted(ws,key=lambda w:(round(w[1]/2),w[0]))
def extract(a):
    raw=fetch(a["source_url"])
    assert digest(raw)==a["source_sha256"],"Original source changed since verified hash"
    rows=[];parents=[];checked=[];unknown=[]
    with fitz.open(stream=raw,filetype="pdf") as doc:
        for pi,p in enumerate(doc,1):
            ws=[w for w in p.get_text("words") if 93<w[1]<760]
            anchors=sorted([w for w in ws if 40<=w[0]<91 and re.fullmatch(r"\d{4}(?:\.\d{2}){0,2}",w[4])],key=lambda w:w[1])
            if not any(w[4].replace(".","")[:4] in HEADINGS and len(w[4].replace(".",""))==8 for w in anchors):continue
            assert abs(p.rect.width-612)<1 and abs(p.rect.height-792)<1, "Unexpected PDF page geometry"
            hw=p.get_text("words");assert all(any(w[4]==term and lo<=w[0]<hi and 65<w[1]<93 for w in hw) for term,lo,hi in [("General",376,444),("Special",444,521),("2",521,590)]),"Official tariff column headings do not match expected geometry"
            checked.append(pi)
            suff=sorted([w for w in ws if 91<=w[0]<110 and re.fullmatch(r"\d{2}",w[4])],key=lambda w:w[1])
            for i,w in enumerate(anchors):
                digits=w[4].replace(".","")
                if len(digits)!=8 or digits[:4] not in HEADINGS:continue
                start=w[1]-1;end=anchors[i+1][1]-1 if i+1<len(anchors) else 760
                children=[s for s in suff if start<=s[1]<end]
                stop=next((s[1]-1 for s in children if s[1]>w[1]+2),end)
                colwords={k:ordered([v for v in ws if lo<=v[0]<hi and start<=v[1]<stop]) for k,(lo,hi) in COLUMNS.items()}
                cols={k:" ".join(v[4] for v in values) or None for k,values in colwords.items()}
                # Do not fabricate a rate if the published row is ambiguous or lacks the general/other columns.
                if not cols["general"] or not cols["other"] or not children:
                    unknown.append({"hts8":w[4],"page":pi,"reason":"Missing suffix or printed general/other text","raw_duty_columns":cols});continue
                parent={"hts8":w[4],"digits":digits,"source_page":pi,"published_duty_columns":cols,"source_coordinates":{"anchor_y":round(w[1],2),"rate_region_y_end":round(stop,2),"column_bounds":COLUMNS}}
                parents.append(parent)
                for j,s in enumerate(children):
                    child_end=(children[j+1][1]-1 if j+1<len(children) else end)
                    # Description is an excerpt bounded by code/suffix, not a full heading hierarchy.
                    descwords=ordered([v for v in ws if 110<=v[0]<337 and s[1]-1<=v[1]<child_end])
                    desc=" ".join(re.sub(r"\.{3,}","",v[4]) for v in descwords).strip()
                    units=ordered([v for v in ws if 337<=v[0]<376 and s[1]-1<=v[1]<child_end])
                    rows.append({"htsus":w[4]+"."+s[4],"digits":digits+s[4],"heading":digits[:4],"hts8":w[4],"statistical_suffix":s[4],"description_excerpt":desc,"unit_excerpt":" ".join(re.sub(r"\.{3,}","",v[4]) for v in units).strip(),"published_duty_columns":cols,"source_pdf_page":pi,"source_url":a["source_url"],"source_pdf_sha256":digest(raw),"source_code_row_y":round(s[1],2),"rate_text_verified":False,"product_assignment_verified":False,"applicable_duty_verified":False})
    assert len({r["digits"] for r in rows})==len(rows),"Duplicate statistical code within chapter"
    return {"release":a["release"],"release_title":a["release_title"],"release_start_date":a["release_start_date"],"release_end_date":a["release_end_date"],"chapter":a["chapter"],"source_url":a["source_url"],"source_pdf_sha256":digest(raw),"source_bytes":len(raw),"checked_table_pages":checked,"unresolved_parent_rows":unknown,"parent_count":len(parents),"statistical_rows":len(rows),"parents":parents,"records":rows,"status":"extracted_pending_current_crosscheck"}
def main():
    h=load("data/regulated/hts_reference.json")
    docs=h["historical_archive_documents"]["records"]
    results=[]
    for a in docs:
        try:results.append(extract(a))
        except Exception as e:results.append({"release":a["release"],"chapter":a["chapter"],"source_url":a["source_url"],"status":"blocked_or_validation_failed","error":str(e)[:400],"records":[]})
    cur=[r for x in results if x["release"]=="2026HTSRev23" for r in x["records"]]
    exp={r["digits"]:r for r in h["records"] if len(r["digits"])==10}
    actual={r["digits"]:r for r in cur}
    mismatches=[]
    for code,e in exp.items():
        if code not in actual:mismatches.append({"digits":code,"issue":"missing_current_pdf_code"});continue
        r=actual[code];own=e.get("published_duty_columns") or {};parent=e.get("parent_published_duty_columns") or {}
        for col in COLUMNS:
            if norm(r["published_duty_columns"][col])!=norm(own.get(col) or parent.get(col)):mismatches.append({"digits":code,"column":col,"pdf":r["published_duty_columns"][col],"official_json":own.get(col) or parent.get(col)})
    for code in sorted(set(actual)-set(exp)):mismatches.append({"digits":code,"issue":"unexpected_current_pdf_code"})
    benchmark={"current_release":"2026HTSRev23","official_json_statistical_codes":len(exp),"pdf_statistical_codes":len(cur),"duty_column_comparisons":len(exp)*3,"mismatches":mismatches,"status":"PASS" if not mismatches and len(cur)==len(exp) and len(exp)>=94 else "FAIL"}
    if benchmark["status"]=="PASS":
        for a in results:
            if a["status"]!="extracted_pending_current_crosscheck":continue
            if not a["records"] or a["unresolved_parent_rows"]:a["status"]="partial_or_ambiguous_pdf_rows"
            else:a["status"]="published_columns_extracted_current_layout_benchmarked"
            # Historical rows remain machine-extracted and source-linked, not independently validated against historical JSON.
            for r in a["records"]:
                r["rate_text_verified"]=a["release"]=="2026HTSRev23"
                r["historical_pdf_column_extraction_benchmarked"]=True
    report={"as_of":dt.datetime.now(dt.timezone.utc).isoformat(),"benchmark":benchmark,"requested_chapter_documents":len(docs),"complete_extracted_chapter_documents":sum(a["status"]=="published_columns_extracted_current_layout_benchmarked" for a in results),"statistical_rows":sum(len(a["records"]) for a in results),"records":results,"limitations":"Published duty column text extracted from pinned dated official PDFs. All current codes and 3 duty columns are independently benchmarked against official JSON; historical editions are source-linked machine extraction, not independently cross-checked against historical structured files. Selected five editions only; no product classification, customs origin, Chapter 99 applicability, duty calculation or legal determination."}
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print("BENCHMARK",json.dumps(benchmark),flush=True)
    for a in results:print(a["release"],a["chapter"],a["status"],len(a["records"]),a.get("error"),a.get("unresolved_parent_rows"),flush=True)
    assert benchmark["status"]=="PASS","Current independent benchmark failed; no historical rate publication"
    assert report["complete_extracted_chapter_documents"]==len(docs),"One or more dated chapter extractions incomplete"
if __name__=="__main__":main()
