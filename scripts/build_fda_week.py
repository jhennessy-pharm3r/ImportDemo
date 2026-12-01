#!/usr/bin/env python3
"""Validate and aggregate a complete weekly CSV member from FDA's official
monthly Shipment Details ZIP via HTTP ranges.

The extraction verifies the entire compressed member (CRC-32, size, SHA-256).
It aggregates every source row and publishes a deterministic reservoir sample
of matching lines, rather than loading gigabytes into the website.

Monthly ZIP files include all FDA-regulated commodities. This report screens
FDA industries 55, 56, 57 and 60-66 only; it does not classify a material's
CAS number, HTSUS code or Section 232 liability. Industry 54 is ambiguous
(food/dietary supplement vs drug) and is excluded pending a verified
program-code crosswalk.
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import hashlib
import json
import pathlib
import random
import re
import struct
import tempfile
import urllib.request
import zlib

from fda_zip_range import get_json, get_range, locate_entries, HOST, MANIFEST


CATEGORIES = {
    "55": "Pharmaceutical necessities",
    "56": "Antibiotics",
    "57": "Biologics",
    **{f"{x:02d}":"Drug products" for x in range(60,67)}
}
COLUMNS = {
    "shipmentId": "Entry/DOC/Line",
    "arrivalDate": "Arrival Date",
    "submissionDate": "Submission Date",
    "origin": "Country Of Origin",
    "productCode": "Product Code",
    "description": "Product Code Description",
    "manufacturer": "Manufacturer Legal Name",
    "fei": "Manufacturer FEI Number",
    "manufacturerCountry": "Manufacturer ISO Country Code",
    "filer": "Filer Legal Name",
    "disposition": "Final Disposition Activity Description",
    "dispositionDate": "Final Disposition Activity Date",
    "port": "Port of Entry Distrct Abrvtn",
}
REQUIRED = [
    "Entry/DOC/Line", "Country Of Origin", "Product Code",
    "Product Code Description", "Manufacturer FEI Number",
    "Final Disposition Activity Description", "Final Disposition Activity Date",
]


def iso_date(value: str) -> str:
    x=(value or "").strip()[:10].replace("/","-")
    return x if re.fullmatch(r"\d{4}-\d{2}-\d{2}",x) else ""


def status(value: str) -> str:
    v=(value or "").lower().strip()
    if "refus" in v: return "FDA refusal"
    if v.startswith("rel") or "released" in v: return "FDA release"
    if "mpro" in v or "may proceed" in v: return "FDA may proceed"
    if "detain" in v or "hold" in v: return "FDA detention / hold"
    if "cancel" in v or "withdraw" in v or "destroy" in v: return "Cancelled / other"
    return "Other / unclassified"


def stream_member(url: str, member: dict, dest: pathlib.Path):
    """Download only one complete compressed ZIP member; stream and verify."""
    if member["method"]!=8:raise ValueError("Only DEFLATE ZIP members supported")
    off=member["localOffset"]
    header,first,archive_size=get_range(url,start=off,end=off+511)
    if first!=off or header[:4]!=b"PK\x03\x04":raise ValueError("Invalid local ZIP header")
    local=struct.unpack_from("<IHHHHHIIIHH",header)
    nlen,elen=local[-2],local[-1]
    if 30+nlen+elen>len(header):
        header,first,archive_size=get_range(url,start=off,end=off+30+nlen+elen-1)
    name=header[30:30+nlen].decode("utf-8" if local[2]&2048 else "cp437","replace")
    if name!=member["name"]:raise ValueError(f"Member identity mismatch {name!r}")
    start=off+30+nlen+elen
    end=start+member["compressedBytes"]-1
    if end>=archive_size:raise ValueError("Member compressed range exceeds archive")
    req=urllib.request.Request(url,headers={
        "User-Agent":"Mozilla/5.0 (Pharm3rImportDemo verified source extraction)",
        "Range":f"bytes={start}-{end}"
    })
    inflater=zlib.decompressobj(-15)
    digest_compressed=hashlib.sha256()
    digest_uncompressed=hashlib.sha256()
    crc=0;read_count=0;output_count=0
    with urllib.request.urlopen(req,timeout=180) as response, dest.open("wb") as out:
        if response.status!=206:raise RuntimeError("Expected FDA HTTP 206; got "+str(response.status))
        content_range=response.headers.get("Content-Range","")
        if content_range!=f"bytes {start}-{end}/{archive_size}":
            raise RuntimeError("Unexpected content range "+content_range)
        while True:
            chunk=response.read(512*1024)
            if not chunk:break
            read_count+=len(chunk)
            digest_compressed.update(chunk)
            decoded=inflater.decompress(chunk)
            out.write(decoded)
            digest_uncompressed.update(decoded)
            crc=zlib.crc32(decoded,crc)
            output_count+=len(decoded)
        extra=inflater.flush()
        if extra:
            out.write(extra);digest_uncompressed.update(extra)
            crc=zlib.crc32(extra,crc);output_count+=len(extra)
    if read_count!=member["compressedBytes"] or not inflater.eof or inflater.unused_data:
        raise ValueError("Incomplete or invalid compressed source member")
    if output_count!=member["uncompressedBytes"] or crc!=member["crc32"]:
        raise ValueError(f"FDA ZIP integrity failure (size {output_count}, CRC {crc})")
    return {
        "archiveMember": name,
        "sourceMemberCompressedSha256":digest_compressed.hexdigest(),
        "sourceMemberUncompressedSha256":digest_uncompressed.hexdigest(),
        "compressedBytes":read_count,
        "decompressedBytes":output_count,
        "sourceMemberCrc32":f"{crc:08x}",
        "crcValidated":True,
        "httpContentRange":f"bytes {start}-{end}/{archive_size}",
    }


def aggregate(path: pathlib.Path, year: int, month: int, week: int, sample_n: int):
    source_total=0;included=0;ambiguous54=0;missing_core=0
    cube=collections.defaultdict(lambda: {"count":0,"feis":set()})
    products=collections.Counter()
    manufacturers=collections.Counter()
    company_product_links=collections.Counter()
    company_identities=collections.Counter()
    missing_fei_rows=0
    dispositions_raw=collections.Counter()
    days=collections.Counter()
    reservoir=[]
    rng=random.Random((year*100+month)*100+week)
    first_date=None;last_date=None
    with path.open("r",encoding="utf-8-sig",errors="replace",newline="") as fh:
        reader=csv.DictReader(fh)
        if not reader.fieldnames or not all(key in reader.fieldnames for key in REQUIRED):
            raise ValueError(f"FDA weekly source schema mismatch: {reader.fieldnames}")
        for raw in reader:
            source_total+=1
            p=(raw.get("Product Code") or "").strip()
            industry=p[:2]
            if industry=="54":
                ambiguous54+=1
                continue
            category=CATEGORIES.get(industry)
            if not category: continue
            included+=1
            row={key: (raw.get(col) or "").strip() for key,col in COLUMNS.items()}
            row["category"]=category
            row["arrivalDate"]=iso_date(row["arrivalDate"])
            row["submissionDate"]=iso_date(row["submissionDate"])
            row["dispositionDate"]=iso_date(row["dispositionDate"])
            row["sourceWeek"]=f"W{week}"
            origin=row["origin"] or "Unknown"
            stat=status(row["disposition"])
            fei=row["fei"]
            if not p or not row["shipmentId"]:
                missing_core+=1
            cell=cube[(origin,category,stat,f"W{week}")]
            cell["count"]+=1
            if fei:cell["feis"].add(fei)
            products[(p,row["description"])]+=1
            manufacturers[(fei,row["manufacturer"],row["manufacturerCountry"])]+=1
            # Stable FEI identity. Unverified firms without FEIs remain separate,
            # explicitly non-FEI buckets and are never assumed to be a legal parent.
            identity_seed=(row["manufacturer"].strip().casefold()+"|"+row["manufacturerCountry"]).encode("utf-8")
            company_key="FEI:"+fei if fei else "NO_FEI:"+hashlib.sha256(identity_seed).hexdigest()[:16]
            if not fei:missing_fei_rows+=1
            company_identities[(company_key,row["manufacturer"],row["manufacturerCountry"])]+=1
            company_product_links[(company_key,p,origin,stat,f"W{week}")]+=1
            dispositions_raw[row["disposition"] or "Unknown"]+=1
            day=row["dispositionDate"]
            if day:
                days[day]+=1
                if first_date is None or day<first_date:first_date=day
                if last_date is None or day>last_date:last_date=day
            if len(reservoir)<sample_n:reservoir.append(row)
            else:
                slot=rng.randrange(included)
                if slot<sample_n:reservoir[slot]=row
            if source_total%1000000==0:
                print(f"PROGRESS WEEK-{week}: read {source_total:,} FDA rows, matched {included:,}",flush=True)
    data={
        "metrics":{"allSourceRows":source_total,"includedRows":included,
                   "industry54ExcludedRows":ambiguous54,"includedMissingIdentity":missing_core,
                   "missingManufacturerFeiRows":missing_fei_rows,
                   "sampleRecords":len(reservoir),"firstDispositionDate":first_date,
                   "lastDispositionDate":last_date},
        "cube":[{"origin":origin,"category":category,"disposition":disp,"week":w,
                 "count":v["count"],"feis":sorted(v["feis"])}
                for (origin,category,disp,w),v in sorted(cube.items())],
        "productCounts":[{"code":k[0],"description":k[1],"count":v}
                         for k,v in products.most_common()],
        "manufacturerCounts":[{"fei":k[0],"name":k[1],"country":k[2],"count":v}
                              for k,v in manufacturers.most_common()],
        # Full-cohort intersections, NOT inferred from the browser sample.
        # Each link is an observed FDA entry/document/line event group.
        "companyProductLinks":[{"companyId":k[0],"productCode":k[1],"origin":k[2],
                                "disposition":k[3],"week":k[4],"count":n}
                               for k,n in sorted(company_product_links.items())],
        "companyIdentities":[{"companyId":k[0],"name":k[1],"country":k[2],"count":n}
                             for k,n in sorted(company_identities.items())],
        "rawDispositionCounts":dict(dispositions_raw.most_common()),
        "dayCounts":dict(sorted(days.items())),
        "rows":reservoir,
    }
    if source_total<=0 or included<=0 or sum(x["count"] for x in data["cube"])!=included:
        raise ValueError("Invalid weekly source row counts")
    if sum(x["count"] for x in data["companyProductLinks"])!=included or sum(x["count"] for x in data["companyIdentities"])!=included:
        raise ValueError("Invalid weekly source row counts")
    return data


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--year",type=int,default=2026)
    p.add_argument("--month",type=int,default=10)
    p.add_argument("--week",type=int,required=True)
    p.add_argument("--sample-rows",type=int,default=2500)
    p.add_argument("--output",type=pathlib.Path,required=True)
    args=p.parse_args()
    archive=f"/content/sdata/Shipment-Details-{args.year}-{args.month:02d}.zip"
    manifest=get_json(MANIFEST)
    selected=[x for y in manifest["data"] for x in y["months"] if x.get("url")==archive]
    if len(selected)!=1:raise RuntimeError("FDA manifest does not contain unique expected monthly archive")
    url=HOST+archive
    archive_info=locate_entries(url)
    found=[x for x in archive_info["members"] if re.fullmatch(rf"WEEK\s*-\s*{args.week}\.csv", x["name"], flags=re.IGNORECASE)]
    if len(found)!=1:raise ValueError(f"Expected exactly one week {args.week} CSV member; observed {[x['name'] for x in archive_info['members']}]}")
    with tempfile.TemporaryDirectory() as tmp:
        outfile=pathlib.Path(tmp)/f"week-{args.week}.csv"
        evidence=stream_member(url,found[0],outfile)
        result=aggregate(outfile,args.year,args.month,args.week,args.sample_rows)
    result["metadata"]={
        "source":"U.S. FDA Import Shipment Details",
        "officialManifestUrl":MANIFEST,
        "archiveUrl":url,
        "archiveTitle":selected[0]["title"],
        "archiveTotalBytes":archive_info["archiveBytes"],
        "archiveMemberCount":len(archive_info["members"]),
        "sourceWeek":args.week,
        "sourceYear":args.year,
        "sourceMonth":args.month,
        "preparedAt":dt.datetime.now(dt.timezone.utc).isoformat(),
        **evidence,
        "scope":"FULL weekly ZIP member checked by CRC32, compressed and uncompressed SHA256",
        "limitations":"FDA product-code industries are broad categories, not CAS or HTSUS. Row count is FDA entry/document/line events, not customs imports, volume, or paid duties. Industry 54 excluded as ambiguous."
    }
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,separators=(",",":"),ensure_ascii=False),encoding="utf-8")
    print("WEEK_RESULT",json.dumps({"file":str(args.output),**result["metrics"],"source":result["metadata"],"cubeCells":len(result["cube"])},indent=2),flush=True)


if __name__=="__main__":
    main()
