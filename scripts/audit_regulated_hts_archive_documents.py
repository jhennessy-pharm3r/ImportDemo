#!/usr/bin/env python3
"""Official archive chapter PDFs, verified against dated release headers and release list.
No guessed duty values, current-vs-historical substitution or product classification."""
import collections,concurrent.futures,datetime as dt,hashlib,json,pathlib,re,urllib.parse,urllib.request
import fitz
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"reports/regulated/hts-archived-chapter-audit.json"
BASE="https://hts.usitc.gov/reststop"
REQUESTED=["2025HTSRev32","2026HTSRev3","2026HTSRev4","2026HTSRev20","2026HTSRev23"]
CHAPTERS={"38":["3822"],"90":["9018","9027"]}
def fetch(url,limit):
    req=urllib.request.Request(url,headers={"User-Agent":"Pharm3r historical tariff public source verification","Accept":"*/*"})
    with urllib.request.urlopen(req,timeout=90) as r:
        raw=r.read(limit+1)
        if r.status!=200 or len(raw)>limit:raise ValueError("Unexpected source HTTP status or size")
        return raw,r.status
def audit(item):
    release,chapter=item
    name=release["name"]
    url=BASE+"/file?"+urllib.parse.urlencode({"filename":"Chapter "+chapter,"release":name})
    result={"release":name,"release_title":release["title"],"release_start_date":release.get("releaseStartDate"),"release_end_date":release.get("releaseEndDate"),"chapter":chapter,"source_url":url,"status":"blocked_or_validation_failed","records":[]}
    try:
        raw,http=fetch(url,35*1024*1024)
        if not raw.startswith(b"%PDF-"):raise ValueError("Source did not return a PDF")
        with fitz.open(stream=raw,filetype="pdf") as doc:
            texts=[p.get_text() for p in doc]
        year,rev=re.fullmatch(r"(\d{4})HTSRev(\d+)",name).groups()
        marker=re.compile(r"Revision\s+"+rev+r"\s*\(\s*"+year+r"\s*\)",re.I)
        pages_with_release=[i+1 for i,t in enumerate(texts) if marker.search(t)]
        if not pages_with_release:raise ValueError("Original PDF running header does not verify requested revision")
        codepages=collections.defaultdict(set)
        for i,t in enumerate(texts,1):
            for rawcode in re.findall(r"(?<!\d)(?:38|90)\d{2}(?:\.\d{2}){0,3}(?!\d)",t):
                digits=re.sub(r"\D","",rawcode)
                if digits[:4] in CHAPTERS[chapter] and len(digits) in (4,6,8,10):
                    codepages[rawcode].add(i)
        if not all(any(re.sub(r"\D","",code).startswith(h) for code in codepages) for h in CHAPTERS[chapter]):raise ValueError("Required headings missing from archive PDF")
        result.update(status="verified_dated_official_chapter_pdf",http_status=http,source_bytes=len(raw),source_sha256=hashlib.sha256(raw).hexdigest(),pages=len(texts),release_header_pages=pages_with_release,records=[{"htsus":code,"digits":re.sub(r"\D","",code),"source_pdf_pages":sorted(pages),"rate_text_verified":False,"product_assignment_verified":False} for code,pages in sorted(codepages.items())])
        result["reference_records"]=len(result["records"])
    except Exception as e:
        result["error"]=type(e).__name__+": "+str(e)[:400]
        result["http_status"]=getattr(e,"code",None)
    return result
def main():
    raw,_=fetch(BASE+"/releaseList",8*1024*1024)
    release_list=json.loads(raw.decode("utf-8-sig"))
    releases=[{k:r.get(k) for k in ("name","description","title","status","target","releaseStartDate","releaseEndDate")} for r in release_list if r.get("name") and r.get("status") in ("archive","current")]
    index={r["name"]:r for r in releases}
    missing=[r for r in REQUESTED if r not in index]
    tasks=[(index[r],c) for r in REQUESTED if r in index for c in CHAPTERS]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:records=list(pool.map(audit,tasks))
    report={"as_of":dt.datetime.now(dt.timezone.utc).isoformat(),"source_release_list_url":BASE+"/releaseList","release_list_source_sha256":hashlib.sha256(raw).hexdigest(),"published_release_count":len(releases),"release_inventory":[r for r in releases if re.match(r"^(?:201[6-9]|202[0-6])",r["name"])],"requested_release_ids":REQUESTED,"missing_release_ids":missing,"requested_chapter_documents":len(REQUESTED)*len(CHAPTERS),"verified_chapter_documents":sum(r["status"]=="verified_dated_official_chapter_pdf" for r in records),"records":records,"limitations":"Official historical chapter document and native code/page markers, not normalized historical tariff rate tables. Additional duties, origin conditions and legal effect require original release notes and applicable Chapter 99; no Stago product or shipment classification."}
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    for r in records:print(r["release"],r["chapter"],r["status"],r.get("reference_records"),r.get("error",""),flush=True)
    print("ARCHIVE DOCUMENTS",report["verified_chapter_documents"],"/",report["requested_chapter_documents"])
    if missing or report["verified_chapter_documents"]!=report["requested_chapter_documents"]:raise SystemExit("Historical chapter coverage incomplete")
if __name__=="__main__":main()
