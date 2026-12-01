#!/usr/bin/env python3
"""Audit original legacy refusal archive groups, including newly discovered candidate FEIs.
Keep exact known-FEI, candidate-FEI and name-only observations distinct."""
import collections,csv,datetime as dt,hashlib,io,json,os,pathlib,re,urllib.request,zipfile,concurrent.futures
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"reports/regulated/legacy-refusal-candidate-audit.json"
TEMP=pathlib.Path(os.environ["FDA_IRR_TEMP"])
GROUPS=["2002-2006","2007-2010","2011-2013","2014-2018","2019-2023","2024-present"]
def load(p):return json.loads((ROOT/p).read_text(encoding="utf-8"))
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(x):return re.sub(r"[^a-z0-9]","",str(x or "").lower())
def source(group):
    control=load("reports/regulated/legacy-refusal-recovery-controls.json")
    matches=[r for r in control["downloads"] if r["period"]==group and r["status"]=="public_archive_downloaded_pending_validation"]
    if matches:
        row=matches[0];raw=(TEMP/(group+".zip")).read_bytes()
        assert sha(raw)==row["source_sha256"]
        return raw,row["source_url"],"visible_public_archive_control"
    url="https://www.accessdata.fda.gov/scripts/importrefusals/downloads/Import_Refusal_"+group+".zip"
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Pharm3r public FDA archive verification","Accept":"*/*"}),timeout=120) as res:
        raw=res.read(150*1024*1024+1)
        assert res.status==200 and 0<len(raw)<=150*1024*1024
    return raw,url,"published_legacy_archive_url"
def audit(group,known,candidates):
    result={"period":group,"status":"blocked_or_validation_failed","source_rows":None,"known_fei_rows":None,"candidate_fei_rows":None,"records":[]}
    try:
        raw,url,method=source(group);assert raw.startswith(b"PK")
        rows=[];members=[];n=0;date_min=None;date_max=None
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            assert not z.testzip()
            for m in z.infolist():
                if not m.filename.lower().endswith(".csv"):continue
                b=z.read(m);text=b.decode("utf-8-sig",errors="replace")
                if not text.strip():continue
                sep=max(("|",",","\t",";"),key=text.splitlines()[0].count)
                rd=csv.DictReader(io.StringIO(text),delimiter=sep)
                fields={norm(k):k for k in rd.fieldnames or []}
                def col(*names):return next((fields[norm(k)] for k in names if norm(k) in fields),None)
                fei=col("MFG_FIRM_FEI_NUM","Manufacturer FEI","FEI Number");date=col("REFUSAL_DATE","Refusal Date");code=col("PRODUCT_CODE","Product Code")
                if not all([fei,date,code]):continue
                name=col("LGL_NAME","Manufacturer Legal Name");country=col("ISO_CNTRY_CODE","Country");address=[k for k in rd.fieldnames if any(t in norm(k) for t in ("address","addr","city","state","postal","zip"))]
                entry=col("ENTRY_NUM","Entry Number");document=col("RFRNC_DOC_ID","Document ID");line=col("LINE_NUM","Line Number");suffix=col("LINE_SFX_ID","Line Suffix");charge=col("REFUSAL_CHARGES","Refusal Charges");desc=col("PRDCT_CODE_DESC_TEXT","Product Description")
                local=0
                for i,r in enumerate(rd,2):
                    local+=1;n+=1
                    def val(k):return str(r.get(k) or "").strip() if k else None
                    d=val(date)
                    if d:
                        if date_min is None or d<date_min:date_min=d
                        if date_max is None or d>date_max:date_max=d
                    ident=val(fei)
                    if ident not in known and ident not in candidates:continue
                    rows.append({"source_archive_group":group,"source_member":m.filename,"source_csv_row":i,"manufacturer_fei":ident,"reported_manufacturer_name":val(name),"reported_manufacturer_country":val(country),"reported_address_fields":{k:val(k) for k in address},"refusal_date_raw":d,"fda_product_code":val(code),"product_description":val(desc),"entry_number":val(entry),"document_id":val(document),"line_number":val(line),"line_suffix":val(suffix),"refusal_charge_ids":val(charge),"match_type":"exact_known_manufacturer_fei" if ident in known else "exact_historical_candidate_fei","historical_group_ownership_verified":False,"specific_commercial_sku_verified":False})
                members.append({"name":m.filename,"rows":local,"sha256":sha(b),"crc32":f"{m.CRC:08x}","columns":rd.fieldnames})
        if n<1000:raise ValueError("Source refusal schema or row coverage not verified")
        result.update(status="verified_original_legacy_archive",source_url=url,source_method=method,source_sha256=sha(raw),source_bytes=len(raw),source_rows=n,source_members=members,raw_date_min_lexical=date_min,raw_date_max_lexical=date_max,known_fei_rows=sum(x["match_type"]=="exact_known_manufacturer_fei" for x in rows),candidate_fei_rows=sum(x["match_type"]=="exact_historical_candidate_fei" for x in rows),records=rows)
    except Exception as e:result.update(error=type(e).__name__+": "+str(e)[:350],http_status=getattr(e,"code",None))
    return result
def main():
    known={str(x["fei"]) for x in load("data/stago/facility_registry.json")["facilities"] if x.get("fei")}
    c=load("data/regulated/stago_historical_fei_review.json");candidates={str(x["fei"]) for x in c["records"]}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda g:audit(g,known,candidates),GROUPS))
    report={"as_of":dt.datetime.now(dt.timezone.utc).isoformat(),"requested_groups":GROUPS,"verified_groups":[x["period"] for x in results if x["status"]=="verified_original_legacy_archive"],"blocked_groups":[x["period"] for x in results if x["status"]!="verified_original_legacy_archive"],"candidate_FEIs_screened":len(candidates),"candidate_FEI_scope":sorted(candidates),"source_periods":c["source_periods"],"known_FEI_observations":sum(x["known_fei_rows"] or 0 for x in results),"candidate_FEI_observations":sum(x["candidate_fei_rows"] or 0 for x in results),"records":results,"limits":"Original refused entry-line records, not rates or physical shipments. Exact candidate FEI matches give dated declared manufacturer name/address evidence, not historical ownership. Missing groups are unknown, not zero."}
    OUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    for x in results:print("REFUSAL",x["period"],x["status"],x["source_rows"],x["known_fei_rows"],x["candidate_fei_rows"],x.get("error"),flush=True)
if __name__=="__main__":main()
