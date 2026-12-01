#!/usr/bin/env python3
"""Independent recovery of public FDA charge definitions and candidate FEI registration.
No source unavailable is interpreted as zero; historical membership is not inferred."""
import collections,csv,datetime as dt,hashlib,io,json,pathlib,re,urllib.request,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"reports/regulated/gate-recovery.json"
CHARGES="https://datadashboard.fda.gov/oii/download/ACT_SECTION_CHARGES.csv"
REG="https://www.accessdata.fda.gov/premarket/ftparea/Registration.zip"
def load(p):return json.loads((ROOT/p).read_text(encoding="utf-8"))
def fetch(url,limit=150*1024*1024):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Pharm3r public regulatory evidence audit"}),timeout=120) as r:
        raw=r.read(limit+1)
        if r.status!=200 or len(raw)>limit:raise ValueError("Unexpected source HTTP/size")
        return raw,r.status
def norm(x):return re.sub(r"[^a-z0-9]","",str(x).lower())
def values(row):return {norm(k):str(v or "").strip() for k,v in row.items() if k}
def table(text):
    first=text.splitlines()[0]
    delim=max(("|",",","\t",";"),key=first.count)
    if first.count(delim)==0:raise ValueError("Unrecognized source delimiter")
    return csv.DictReader(io.StringIO(text),delimiter=delim)
def charges():
    raw,http=fetch(CHARGES,20*1024*1024)
    reader=table(raw.decode("utf-8-sig",errors="strict"))
    fields=reader.fieldnames or []
    ids={str(i) for x in load("data/stago/refusals/public_evidence.json")["records"] for i in re.findall(r"\d+",x["refusal_charge_ids"])}
    key=next((k for k in fields if norm(k)=="ascid"),None)
    if key is None:raise ValueError("ASC_ID missing: "+str(fields))
    rows=list(reader)
    index=collections.defaultdict(list)
    for i,row in enumerate(rows,2):
        ident=str(row.get(key) or "").strip()
        if ident in ids:
            index[ident].append({"source_csv_row":i,"official_fields":{k:v for k,v in row.items() if k}})
    return {"status":"verified_official_current_reference","url":CHARGES,"source_sha256":hashlib.sha256(raw).hexdigest(),"source_bytes":len(raw),"source_rows":len(rows),"source_columns":fields,"requested_charge_ids":sorted(ids),"matched_charge_ids":sorted(index),"unmatched_charge_ids":sorted(ids-set(index)),"records": [{"charge_id":k,"official_reference_rows":v,"historical_charge_text_verified":False} for k,v in sorted(index.items())],"limitations":"Current FDA dictionary, not an archived version at the refusal date. No independent finding of violation."}
def registry():
    candidates=load("data/regulated/stago_historical_fei_review.json")
    ids={x["fei"]:x for x in candidates["records"]}
    raw,http=fetch(REG)
    by=collections.defaultdict(list);count=0;members=[]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        bad=z.testzip()
        if bad:raise ValueError("CRC failure "+bad)
        for m in z.infolist():
            if m.is_dir() or not m.filename.lower().endswith((".txt",".csv",".psv")):continue
            data=z.read(m)
            reader=table(data.decode("utf-8-sig",errors="replace"))
            fields=reader.fieldnames or []
            if "feinumber" not in {norm(k) for k in fields}:continue
            local=0
            for i,row in enumerate(reader,2):
                local+=1;count+=1
                a=values(row);fei=a.get("feinumber","")
                if fei in ids:
                    by[fei].append({"source_member":m.filename,"source_csv_row":i,"fei":fei,"registration_key":a.get("regkey") or a.get("registrationkey"),"registration_number":a.get("registrationnumber"),"reported_name":a.get("name"),"address_line_1":a.get("addressline1"),"city":a.get("city"),"iso_country":a.get("isocountrycode")})
            members.append({"member":m.filename,"rows":local,"columns":fields,"crc32":f"{m.CRC:08x}","sha256":hashlib.sha256(data).hexdigest()})
    if count<10000:raise ValueError("Unexpected registration row count "+str(count))
    return {"status":"verified_current_registry_check","url":REG,"source_zip_sha256":hashlib.sha256(raw).hexdigest(),"source_bytes":len(raw),"fda_registrations_scanned":count,"source_members":members,"candidate_FEIs":len(ids),"candidate_current_registry_matches":sum(bool(by[k]) for k in ids),"candidate_source_periods":candidates.get("source_periods"),"records":[{"fei":k,"source_reported_names":v["reported_names"],"original_fda_import_line_rows":v["line_rows"],"current_fda_registration_rows":by[k],"current_fda_registration_match_count":len(by[k]),"group_ownership_and_current_operation_verified":False} for k,v in sorted(ids.items())],"limitations":"Exact current FDA FEI match, if observed, does not establish group ownership, site history, or that a prior shipment belonged to Stago."}
def safe(fn,url):
    try:return fn()
    except Exception as e:return {"status":"blocked_or_validation_failed","url":url,"error":type(e).__name__+": "+str(e)[:500],"http_status":getattr(e,"code",None)}
def main():
    results={"as_of":dt.datetime.now(dt.timezone.utc).isoformat(),"refusal_charge_reference":safe(charges,CHARGES),"candidate_fei_registry_check":safe(registry,REG)}
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(results,indent=2,ensure_ascii=False)+"\n")
    for key,d in results.items():
        if isinstance(d,dict):print(key,d["status"],d.get("matched_charge_ids"),d.get("candidate_FEIs"),d.get("candidate_current_registry_matches"),d.get("error"),flush=True)
    if any(d["status"]=="blocked_or_validation_failed" for d in results.values() if isinstance(d,dict)):raise SystemExit("One or more external source checks blocked; see measured report")
if __name__=="__main__":main()
