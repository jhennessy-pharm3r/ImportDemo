#!/usr/bin/env python3
"""Selected USITC IVD/instrument HTS release snapshots, never a product assignment."""
import concurrent.futures,datetime,hashlib,json,pathlib,re,urllib.request
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"reports/regulated/hts-snapshots.json"
RELEASES=[(2025,32,"2025-12-05"),(2026,3,"2026-02-11"),(2026,4,"2026-02-25"),(2026,20,"2026-09-28"),(2026,23,"2026-11-10")]
HEADINGS={"3822","9018","9027"}
def snapshot(release):
    y,rev,date=release
    url=f"https://www.usitc.gov/sites/default/files/tata/hts/hts_{y}_revision_{rev}_json.json"
    source={"release":f"{y} revision {rev}","publication_date":date,"url":url,"official_release_page":f"https://www.usitc.gov/{y}_hts_revision_{rev}"}
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"Pharm3r official HTS reference audit","Accept":"application/json,*/*"})
        with urllib.request.urlopen(req,timeout=120) as resp:
            raw=resp.read(30*1024*1024+1)
            status=resp.status
        if status!=200 or len(raw)>30*1024*1024:raise ValueError("Source response failed size/status")
        decoded=json.loads(raw.decode("utf-8-sig"))
        data=decoded if isinstance(decoded,list) else next((v for v in decoded.values() if isinstance(v,list)),[])
        if len(data)<10000:raise ValueError("Incomplete source")
        out=[];seen=set();parents={}
        for i,row in enumerate(data):
            if not isinstance(row,dict):continue
            code=str(row.get("htsno") or row.get("htsNo") or row.get("HTS Number") or "").strip()
            digits=re.sub(r"\D","",code)
            if digits[:4] not in HEADINGS or len(digits) not in {4,6,8,10}:continue
            if digits in seen:raise ValueError("Duplicate HTS code "+digits)
            seen.add(digits)
            desc=row.get("description") or row.get("Description")
            if not desc:raise ValueError("Missing official description "+digits)
            cols={k:row.get(k) or None for k in ("general","special","other")}
            if len(digits)==8:parents[digits]=(code,cols)
            parent=parents.get(digits[:8]) if len(digits)==10 else None
            out.append({"htsus":code,"digits":digits,"heading":digits[:4],"description":desc,"source_row_index":i,"indent":row.get("indent"),"unit":row.get("unit"),"footnotes":row.get("footnotes"),"published_duty_columns":cols,"parent_rate_hts8":parent[0] if parent else None,"parent_published_duty_columns":parent[1] if parent else None,"product_assignment_verified":False,"pga_flag_verified":False})
        if not all(any(x["heading"]==h and len(x["digits"])==10 for x in out) for h in HEADINGS):raise ValueError("Missing heading statistical lines")
        return {**source,"status":"verified_official_snapshot","http_status":status,"source_sha256":hashlib.sha256(raw).hexdigest(),"source_bytes":len(raw),"source_rows":len(data),"reference_rows":len(out),"statistical_10_digit_rows":sum(len(x["digits"])==10 for x in out),"records":out}
    except Exception as e:return {**source,"status":"blocked_or_validation_failed","error":type(e).__name__+": "+str(e)[:300],"http_status":getattr(e,"code",None),"records":[]}
def public_api():
    base="https://hts.usitc.gov/reststop"
    def get(url):
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Pharm3r official HTS reference audit","Accept":"application/json"}),timeout=60) as r:
            raw=r.read(8*1024*1024+1)
            if len(raw)>8*1024*1024:raise ValueError("Response too large")
            return raw,r.status
    out={"status":"blocked_or_validation_failed","sources":[]}
    try:
        raw,status=get(base+"/currentRelease")
        version=json.loads(raw.decode("utf-8-sig"))
        out["release_metadata"]=version
        out["release_metadata_sha256"]=hashlib.sha256(raw).hexdigest()
        if "23" not in json.dumps(version) or "2026" not in json.dumps(version):raise ValueError("Current release not identified as 2026 revision 23")
        for h in sorted(HEADINGS):
            url=base+f"/exportList?format=JSON&from={h}&to={h}&styles=false"
            raw,status=get(url);rows=json.loads(raw.decode("utf-8-sig"))
            if not isinstance(rows,list):raise ValueError("Expected JSON row array")
            selected=[]
            for i,row in enumerate(rows):
                digits=re.sub(r"\\D","",str(row.get("htsno") or ""))
                if digits.startswith(h) and len(digits) in {4,6,8,10}:
                    selected.append({"htsus":row.get("htsno"),"digits":digits,"description":row.get("description"),"general":row.get("general"),"special":row.get("special"),"other":row.get("other"),"source_row_index":i,"product_assignment_verified":False,"pga_flag_verified":False})
            if not any(len(x["digits"])==10 for x in selected):raise ValueError("No 10-digit records in "+h)
            out["sources"].append({"heading":h,"url":url,"http_status":status,"source_sha256":hashlib.sha256(raw).hexdigest(),"source_bytes":len(raw),"records":selected})
        out["status"]="verified_current_export"
    except Exception as e:
        out["error"]=type(e).__name__+": "+str(e)[:300]
        out["http_status"]=getattr(e,"code",None)
    return out

def main():
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:versions=list(pool.map(snapshot,RELEASES))
    api=public_api()
    print("USITC PUBLIC EXPORT",api["status"],api.get("error",""),flush=True)
    result={"current_public_api":api,"as_of":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"reference_snapshots_only","headings":sorted(HEADINGS),"versions":versions,"limitations":["Selected publication snapshots, not exhaustive effective-date legal tariff history.","Column 1 and 2 text does not establish Chapter 99 duties, special origin eligibility or payable duty.","No Stago SKU, FDA product code, shipment or ACE PGA flag is assigned an HTSUS code."]}
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
    for x in versions:print(x["release"],x["status"],x.get("reference_rows"),x.get("statistical_10_digit_rows"),x.get("error",""),flush=True)
    if not any(x["status"]=="verified_official_snapshot" for x in versions) and api.get("status")!="verified_current_export":raise SystemExit("No verified USITC snapshot or public API export")
if __name__=="__main__":main()
