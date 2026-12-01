#!/usr/bin/env python3
"""Acquire source layout, exact FDA FEI registry evidence, and dated tariff data.
Do not infer absence from an inaccessible source or assign legal duties to shipments."""
import csv,collections,datetime as dt,hashlib,io,json,pathlib,re,urllib.request,zipfile,concurrent.futures
import fitz
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"reports/regulated/final-source-gate-audit.json"
def load(p):return json.loads((ROOT/p).read_text(encoding="utf-8"))
def digest(b):return hashlib.sha256(b).hexdigest()
def get(url,limit=100*1024*1024):
    req=urllib.request.Request(url,headers={"User-Agent":"Pharm3r official public evidence verification","Accept":"*/*"})
    with urllib.request.urlopen(req,timeout=90) as r:
        data=r.read(limit+1)
        if r.status!=200 or len(data)>limit:raise ValueError("Unexpected source size/status")
        return data
def guard(fn,*args):
    try:return fn(*args)
    except Exception as e:return {"status":"blocked_or_validation_failed","error":type(e).__name__+": "+str(e)[:400],"http_status":getattr(e,"code",None)}
def key(s):return re.sub(r"[^a-z0-9]","",str(s or "").lower())
def fda_fei():
    url="https://www.accessdata.fda.gov/premarket/ftparea/Registration.zip"
    c=load("data/regulated/stago_historical_fei_review.json")
    candidates={x["fei"]:x for x in c["records"]}
    raw=get(url,200*1024*1024);by=collections.defaultdict(list);members=[];n=0
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert not z.testzip()
        for m in z.infolist():
            if m.is_dir() or not m.filename.lower().endswith((".txt",".csv",".psv")):continue
            b=z.read(m);s=b.decode("utf-8-sig",errors="replace")
            delim=max(("|",",","\t",";"),key=s.splitlines()[0].count)
            rd=csv.DictReader(io.StringIO(s),delimiter=delim)
            fields={key(k):k for k in rd.fieldnames or []}
            if "feinumber" not in fields:continue
            local=0
            for i,row in enumerate(rd,2):
                local+=1
                fei=str(row.get(fields["feinumber"]) or "").strip()
                if fei in candidates:by[fei].append({"source_member":m.filename,"source_csv_row":i,"fei":fei,"official_fields":{k:v for k,v in row.items() if k}})
            n+=local;members.append({"member":m.filename,"rows":local,"columns":rd.fieldnames,"sha256":digest(b),"crc32":f"{m.CRC:08x}"})
    assert n>=10000
    return {"status":"verified_current_registry_check","url":url,"source_zip_sha256":digest(raw),"source_bytes":len(raw),"fda_registrations_scanned":n,"source_members":members,"candidate_FEIs":len(candidates),"candidate_current_registry_matches":sum(bool(by[k]) for k in candidates),"candidate_source_periods":c["source_periods"],"records":[{"fei":k,"source_reported_names":v["reported_names"],"original_fda_import_line_rows":v["line_rows"],"current_fda_registration_rows":by[k],"current_fda_registration_match_count":len(by[k]),"group_ownership_and_current_operation_verified":False} for k,v in sorted(candidates.items())],"limitations":"Exact current FEI matches are separate from historic legal identity, ownership and operation. Missing current matches are not proof of historical absence."}
def catalog():
    d=load("data/regulated/stago_catalogue_history.json");rows=[x for x in d["records"] if x["review_status"]=="source_page_unresolved"]
    out=[]
    for u in sorted({x["source_url"] for x in rows}):
        raw=get(u,40*1024*1024)
        with fitz.open(stream=raw,filetype="pdf") as doc:
            for r in [x for x in rows if x["source_url"]==u]:
                assert digest(raw)==r["source_pdf_sha256"]
                p=doc[r["source_page"]-1]
                words=p.get_text("words")
                matches=[w for w in words if r["reference_number"] in w[4]]
                blocks=[{"bbox":[round(x,2) for x in b[:4]],"text":b[4][:1200]} for b in p.get_text("blocks") if b[6]==0 and (r["reference_number"] in b[4] or any(abs(b[1]-w[1])<65 for w in matches))]
                out.append({"edition_id":r["edition_id"],"reference_number":r["reference_number"],"source_url":u,"source_sha256":digest(raw),"source_page":r["source_page"],"reference_word_matches":[list(w[:5]) for w in matches],"blocks":blocks,"page_text":p.get_text()[:16000],"prior_extracted_name":r["product_name"],"status":"source_page_text_recovered_needs_review"})
    return {"status":"original_source_pages_recovered","records":out,"count":len(out)}
def layout():
    d=load("data/regulated/hts_reference.json");out=[]
    for a in [x for x in d["historical_archive_documents"]["records"] if x["release"]=="2026HTSRev23"]:
        raw=get(a["source_url"],40*1024*1024);assert digest(raw)==a["source_sha256"]
        with fitz.open(stream=raw,filetype="pdf") as doc:
            pages=sorted({p for x in a["records"] if x["digits"] in ("3822","9018","9027") for p in x["source_pdf_pages"] if p>3})
            for i in pages:
                p=doc[i-1];words=p.get_text("words")
                if not words:continue
                # Native words with exact x/y positions expose official printed tariff columns.
                out.append({"release":a["release"],"chapter":a["chapter"],"page":i,"source_sha256":digest(raw),"width":p.rect.width,"height":p.rect.height,"words":[[round(w[0],1),round(w[1],1),round(w[2],1),round(w[3],1),w[4],w[5],w[6]] for w in words],"text":p.get_text()})
    return {"status":"native_source_layout_recovered","records":out}
def structured(release):
    y,rev=re.fullmatch(r"(\d{4})HTSRev(\d+)",release).groups()
    base=f"https://www.usitc.gov/sites/default/files/tata/hts/hts_{y}_revision_{rev}"
    attempts=[]
    for suffix,fmt in [("_json.json","json"),("_csv.csv","csv")]:
        u=base+suffix
        try:
            raw=get(u,60*1024*1024)
            if fmt=="json":
                d=json.loads(raw.decode("utf-8-sig"))
                rows=d if isinstance(d,list) else next((v for v in d.values() if isinstance(v,list)),[])
            else:rows=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
            if len(rows)<10000:raise ValueError("Incomplete full structured source")
            out=[];seen=set();parents={}
            for i,row in enumerate(rows):
                a={key(k):v for k,v in row.items() if k}
                code=str(a.get("htsno") or a.get("htsnumber") or a.get("htsus") or "").strip();digits=re.sub(r"\D","",code)
                if digits[:4] not in ("3822","9018","9027") or len(digits) not in (4,6,8,10):continue
                if digits in seen:raise ValueError("Duplicate selected code")
                seen.add(digits)
                desc=a.get("description") or a.get("articledescription")
                if not desc:raise ValueError("Missing description")
                cols={k:a.get(k) or a.get(k+"rateofduty") or None for k in ("general","special","other")}
                if len(digits)==8:parents[digits]=(code,cols)
                p=parents.get(digits[:8]) if len(digits)==10 else None
                out.append({"htsus":code,"digits":digits,"description":desc,"source_row_index":i,"published_duty_columns":cols,"parent_rate_hts8":p[0] if p else None,"parent_published_duty_columns":p[1] if p else None,"product_assignment_verified":False,"applicable_duty_verified":False})
            if not all(any(x["digits"].startswith(h) and len(x["digits"])==10 for x in out) for h in ("3822","9018","9027")):raise ValueError("Selected statistical headings missing")
            if sum(bool((x["published_duty_columns"] or {}).get("general")) for x in out)<15:raise ValueError("General duty columns not recovered")
            return {"release":release,"status":"structured_official_archive_validated","url":u,"format":fmt,"source_sha256":digest(raw),"source_bytes":len(raw),"source_rows":len(rows),"records":out,"attempts":attempts}
        except Exception as e:attempts.append({"url":u,"format":fmt,"status":"blocked_or_validation_failed","error":type(e).__name__+": "+str(e)[:300],"http_status":getattr(e,"code",None)})
    return {"release":release,"status":"structured_archive_unavailable","attempts":attempts,"records":[]}
def main():
    tasks={"candidate_registry":(fda_fei,),"catalogue":(catalog,),"tariff_layout":(layout,)}
    for release in ("2025HTSRev32","2026HTSRev3","2026HTSRev4","2026HTSRev20","2026HTSRev23"):tasks[release]=(structured,release)
    result={"as_of":dt.datetime.now(dt.timezone.utc).isoformat(),"official_archive_index":"https://www.usitc.gov/harmonized_tariff_information/hts/archive/list"}
    # Native PDF work is serial; other requests bounded.
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        futures={k:pool.submit(guard,*v) for k,v in tasks.items() if k not in ("catalogue","tariff_layout")}
        result["catalogue"]=guard(catalog);result["tariff_layout"]=guard(layout)
        for k,v in futures.items():result[k]=v.result()
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
    for k,v in result.items():
        if isinstance(v,dict):print(k,v.get("status"),len(v.get("records",[])),v.get("error",""),flush=True)
if __name__=="__main__":main()
