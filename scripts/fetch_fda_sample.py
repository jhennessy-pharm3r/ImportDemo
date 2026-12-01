#!/usr/bin/env python3
"""Create a *partial, nonrepresentative* pharmaceutical demo from the official FDA
October 2026 monthly shipment ZIP using HTTP byte ranges.

Only reads the first member, WEEK-43.csv, and an initial compressed prefix.
This MUST NOT be interpreted as the monthly universe or prevalence rates.
No random sampling, extrapolation or estimated population counts.
"""
import csv, datetime, hashlib, io, json, pathlib, struct, urllib.request, zlib

SOURCE_URL="https://datadashboard.fda.gov/content/sdata/Shipment-Details-2026-10.zip"
MANIFEST="https://datadashboard.fda.gov/content/sdata/shipment-data.json"
BYTES_TO_FETCH=16*1024*1024
ROW_CAP=2000
EXPECTED_MEMBER="WEEK-43.csv"
FIELDS={
    "shipmentId":"Entry/DOC/Line",
    "arrivalDate":"Arrival Date",
    "submissionDate":"Submission Date",
    "origin":"Country Of Origin",
    "productCode":"Product Code",
    "description":"Product Code Description",
    "category":None,
    "manufacturer":"Manufacturer Legal Name",
    "fei":"Manufacturer FEI Number",
    "manufacturerCountry":"Manufacturer ISO Country Code",
    "filer":"Filer Legal Name",
    "disposition":"Final Disposition Activity Description",
    "dispositionDate":"Final Disposition Activity Date",
    "port":"Port of Entry Distrct Abrvtn",
}

def pharma_type(product_code):
    c=(product_code or "").strip()
    industry=c[:2]
    if industry=="57":return "Biologics"
    if industry=="55":return "Pharmaceutical necessities"
    if industry=="56":return "Antibiotics"
    if industry in {"60","61","62","63","64","65","66"}:return "Drugs"
    if industry=="54" and len(c)>3 and c[3].upper() in "DEFGI":
        return "Drug-classed code 54"
    return ""

def main():
    with urllib.request.urlopen(urllib.request.Request(MANIFEST,headers={"User-Agent":"Mozilla/5.0"}),timeout=30) as r:
        manifest=json.load(r)
    matched=[m for y in manifest["data"] for m in y["months"] if m.get("url")=="/content/sdata/Shipment-Details-2026-10.zip"]
    if len(matched)!=1:raise RuntimeError("Official FDA manifest does not match expected source archive")
    req=urllib.request.Request(SOURCE_URL,headers={
        "User-Agent":"Mozilla/5.0 (compatible; Pharm3rImportDemo/0.1)",
        "Range":f"bytes=0-{BYTES_TO_FETCH-1}"
    })
    with urllib.request.urlopen(req,timeout=120) as r:
        status=r.status
        content_range=r.headers.get("Content-Range","")
        prefix=r.read(BYTES_TO_FETCH)
    if status!=206 or not content_range.startswith("bytes 0-"):
        raise RuntimeError("FDA did not honor requested byte range; refusing unexpected full download")
    if prefix[:4]!=b"PK\x03\x04":raise ValueError("Expected ZIP local file header")
    header=struct.unpack_from("<IHHHHHIIIHH",prefix)
    _,version,flags,method,tim,day,crc,compressed,uncompressed,nlen,elen=header
    member=prefix[30:30+nlen].decode("utf-8","replace")
    if member!=EXPECTED_MEMBER or method!=8:raise ValueError(f"Unexpected source ZIP structure {member} method {method}")
    start=30+nlen+elen
    inflater=zlib.decompressobj(-15)
    # Streaming deflate decompression prevents unbounded memory use.
    chunks=[]
    output_bytes=0
    for idx in range(start,len(prefix),65536):
        block=prefix[idx:idx+65536]
        # Bound decompressed prefix to at most 80MB.
        remaining=80*1024*1024-output_bytes
        if remaining<=0:break
        out=inflater.decompress(block,remaining)
        chunks.append(out);output_bytes+=len(out)
    content=b"".join(chunks)
    # Discard incomplete last record. FDA's observed raw data uses one CSV row per line.
    last=content.rfind(b"\n")
    if last<0:raise ValueError("Could not find complete CSV lines")
    content=content[:last+1]
    reader=csv.DictReader(io.StringIO(content.decode("utf-8-sig","replace"),newline=""))
    required=["Entry/DOC/Line","Country Of Origin","Product Code","Manufacturer FEI Number","Final Disposition Activity Description"]
    if not all(k in reader.fieldnames for k in required):
        raise ValueError(f"Unexpected FDA source columns: {reader.fieldnames}")
    rows=[];total=0;pharma=0;seen=set()
    for raw in reader:
        total+=1
        cat=pharma_type(raw.get("Product Code",""))
        if not cat:continue
        pharma+=1
        row={field:(str(raw.get(name,"") or "").strip() if name else cat) for field,name in FIELDS.items()}
        key=(row["shipmentId"],row["productCode"],row["manufacturer"],row["disposition"],row["dispositionDate"])
        if key in seen:continue
        seen.add(key)
        if len(rows)<ROW_CAP:rows.append(row)
    if not rows:raise ValueError("No drug/biologics product codes found in observed FDA range")
    sha=hashlib.sha256(prefix).hexdigest()
    metadata={
       "source":"Official FDA October 2026 monthly ZIP — WEEK-43.csv partial byte-range demonstration",
       "officialSourceUrls":[MANIFEST,SOURCE_URL],
       "sourceExportedAt":"FDA archive October 2026, checked "+datetime.datetime.now(datetime.timezone.utc).date().isoformat(),
       "preparedAt":datetime.datetime.now(datetime.timezone.utc).isoformat(),
       "sourceArchive":"Shipment-Details-2026-10.zip",
       "archiveMember":member,
       "downloadedByteRange":content_range,
       "partialArchiveRangeSha256":sha,
       "rangeBytesRead":len(prefix),
       "decompressedPrefixBytes":output_bytes,
       "completeCsvRowsInspected":total,
       "drugBiologicRowsInPrefix":pharma,
       "publishedRows":len(rows),
       "restrictedToFdaIndustries":"55, 56, 57, 60-66 and selected 54 drug subclasses; FDA product codes are NOT HTS codes",
       "coverage":"PARTIAL ONLY: first member and first 16 MiB compressed archive prefix; not full week/month, not unbiased sample",
       "truncated":True,
       "sampling":"Source-order first 2,000 qualifying unique product rows from initial compressed range. NOT representative.",
       "limitations":"Do not interpret shares/counts as U.S. monthly totals or as Section 232 tariff/dual-use exposure. FDA MPro status is not equivalent to legal admission."
    }
    output=pathlib.Path("data/fda_partial_sample.json")
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps({"metadata":metadata,"rows":rows},ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    print(json.dumps(metadata,indent=2),flush=True)
    print("WROTE",output,output.stat().st_size,flush=True)

if __name__=="__main__":
    main()
