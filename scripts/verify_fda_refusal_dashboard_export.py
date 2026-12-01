#!/usr/bin/env python3
"""Validate the official public FDA dashboard file only when browser download succeeded.
Keep separate from legacy refusal archives; never add incompatible source counts."""
import csv,collections,datetime as dt,hashlib,io,json,os,pathlib,re,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
REPORT=ROOT/"reports/regulated/refusal-dashboard-attempt.json"
OUT=ROOT/"reports/regulated/refusal-dashboard-observations.json"
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def norm(x):return re.sub(r"[^a-z0-9]","",str(x).lower())
def main():
    a=read(REPORT)
    report={"as_of":dt.datetime.now(dt.timezone.utc).isoformat(),"source":a["source"],"status":"blocked_or_validation_failed","source_attempt":a}
    try:
        if a["status"]!="public_export_downloaded_pending_schema_validation":raise ValueError(a.get("error","Public export not downloaded"))
        raw=pathlib.Path(os.environ["REFUSAL_TEMP_FILE"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==a["download"]["sha256"]
        if zipfile.is_zipfile(io.BytesIO(raw)):
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                if z.testzip():raise ValueError("ZIP CRC failed")
                candidates=[(m.filename,z.read(m)) for m in z.infolist() if m.filename.lower().endswith(".csv")]
        else:candidates=[(a["download"]["filename"],raw)]
        known={str(x["fei"]) for x in read(ROOT/"data/stago/facility_registry.json")["facilities"] if x.get("fei")}
        members=[];found=[];total=0
        for filename,data in candidates:
            text=data.decode("utf-8-sig",errors="strict")
            if text[:200].lower().lstrip().startswith(("<html","<!doctype")):raise ValueError("Download contains HTML rather than dataset")
            first=text.splitlines()[0]
            delim=max((",", "\t","|"),key=first.count)
            if first.count(delim)==0:continue
            reader=csv.DictReader(io.StringIO(text),delimiter=delim)
            headers={norm(x):x for x in reader.fieldnames or []}
            def field(*aliases):return next((headers[norm(x)] for x in aliases if norm(x) in headers),None)
            fei=field("Manufacturer FEI Number","Manufacturer FEI","MFG_FIRM_FEI_NUM","Firm FEI","FEI Number","FEI")
            date=field("Refusal Date","Date of Refusal","REFUSAL_DATE","Date")
            code=field("Product Code","PRODUCT_CODE","FDA Product Code")
            name=field("Manufacturer Legal Name","Manufacturer Name","Establishment Name","LGL_NAME","Firm Name")
            entry=field("Entry Number","Entry Num","Entry No","Entry/DOC/Line","Entry/DOC/Line/Suffix")
            doc=field("Document ID","Reference Document ID","RFRNC_DOC_ID","Document Number","DOC")
            line=field("Line Number","Line Num","LINE_NUM","Line")
            suffix=field("Line Suffix","LINE_SFX_ID","Suffix")
            description=field("Product Description","Product Code Description","PRDCT_CODE_DESC_TEXT")
            charge=field("Refusal Charges","Charge","Charge Code","Refusal Charge","Charge Description")
            country=field("Manufacturer Country","Country","Country/Area","ISO_CNTRY_CODE","Establishment Country")
            members.append({"member":filename,"columns":list(headers.values()),"sha256":hashlib.sha256(data).hexdigest(),"required_schema_verified":bool(fei and date and code)})
            if not all([fei,date,code]):continue
            n=0
            for i,row in enumerate(reader,2):
                n+=1
                def val(k):return str(row.get(k) or "").strip() if k else None
                if val(fei) in known:
                    found.append({"source_member":filename,"source_row_number":i,"manufacturer_fei":val(fei),"refusal_date":val(date),"fda_product_code":val(code),"reported_establishment_name":val(name),"reported_establishment_country":val(country),"entry_number_or_entry_line":val(entry),"document_id":val(doc),"line_number":val(line),"line_suffix":val(suffix),"product_description":val(description),"reported_charge":val(charge),"same_line_as_legacy_archive_verified":False,"specific_commercial_sku_verified":False})
            members[-1]["source_rows"]=n;total+=n
        if total<10000:raise ValueError("Required full dashboard schema or full-dataset row threshold not satisfied")
        report.update(status="public_export_validated",source_rows_scanned=total,source_members=members,exact_known_fei_observations=len(found),records=found,limitations="Original dashboard export only. Separate source from legacy archive; overlap/entry line identity requires explicit reconciliation. No refusal-rate denominator or SKU link established.")
    except Exception as e:
        report["error"]=type(e).__name__+": "+str(e)[:700]
        report["source_rows_scanned"]=None
        report["exact_known_fei_observations"]=None
    OUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print("REFUSAL_DASHBOARD_VALIDATION",report["status"],report.get("source_rows_scanned"),report.get("exact_known_fei_observations"),report.get("error"),flush=True)
    if report["status"]!="public_export_validated":raise SystemExit("Official public dashboard export not verified")
if __name__=="__main__":main()
