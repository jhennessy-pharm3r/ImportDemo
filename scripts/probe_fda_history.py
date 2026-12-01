#!/usr/bin/env python3
"""Inventory available official FDA monthly shipment ZIP archives without bulk download.

Reads FDA's primary manifest, then authenticates ZIP central directories with
byte-range requests. This is source inventory only, not complete ingestion.
"""
from __future__ import annotations
import argparse,datetime as dt,json,pathlib
from fda_zip_range import get_json,locate_entries,MANIFEST,HOST

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--year",type=int,default=2026)
    p.add_argument("--months",default="6,7,8,9,10,11")
    p.add_argument("--output",type=pathlib.Path,default=pathlib.Path("data/history/source_inventory.json"))
    a=p.parse_args()
    wanted={int(x) for x in a.months.split(",")}
    manifest=get_json(MANIFEST)
    itemlist=[x for y in manifest["data"] for x in y["months"] if "url" in x]
    records=[]
    for m in sorted(wanted):
        archive=f"/content/sdata/Shipment-Details-{a.year}-{m:02d}.zip"
        matches=[x for x in itemlist if x.get("url")==archive]
        result={"year":a.year,"month":m,"archive":HOST+archive,"listedInManifest":len(matches)==1,
                "status":"not listed","fileCount":0,"members":[]}
        if matches:
            result["manifestTitle"]=matches[0].get("title")
            result["manifestSize"]=matches[0].get("size")
            try:
                info=locate_entries(HOST+archive)
                result["members"]=info["members"]
                result["status"]="central directory verified"
                result["fileCount"]=len(info["members"])
                result["archiveBytes"]=info["archiveBytes"]
                result["totalUncompressedBytes"]=sum(x["uncompressedBytes"] for x in info["members"])
                weeks=[x["name"] for x in info["members"]]
                if not weeks or any(not (x.startswith("WEEK-") and x.endswith(".csv")) for x in weeks):
                    result["status"]="unexpected member format"
            except Exception as e:
                result["status"]="probe failed";result["error"]=str(e)
        print("FDA_MONTH_INVENTORY",json.dumps({k:v for k,v in result.items() if k!="members"},ensure_ascii=False),flush=True)
        records.append(result)
    out={"source":MANIFEST,"probedAt":dt.datetime.now(dt.timezone.utc).isoformat(),"year":a.year,"months":records,
         "note":"Archive membership/vintage only; no ingestion implied. A ZIP member's stated week number is not a calendar month."}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(out,indent=2),encoding="utf-8")
    print("INVENTORY_WRITTEN",a.output,flush=True)

if __name__=="__main__":main()
