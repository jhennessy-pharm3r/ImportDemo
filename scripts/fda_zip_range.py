#!/usr/bin/env python3
"""Inspect official FDA monthly shipment ZIP central directory using HTTP byte ranges.
Does not download or extract the full archive.
"""
import argparse
import json
import re
import struct
import urllib.request

MANIFEST="https://datadashboard.fda.gov/content/sdata/shipment-data.json"
HOST="https://datadashboard.fda.gov"


def get_json(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (Pharm3rImportDemo source validation)"}),timeout=40) as r:
        return json.load(r)


def get_range(url,start=None,end=None,suffix=None):
    if suffix is not None:
        val=f"bytes=-{suffix}"
    else:
        val=f"bytes={start}-{end}"
    request=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (Pharm3rImportDemo source validation)","Range":val})
    with urllib.request.urlopen(request,timeout=90) as r:
        if r.status!=206: raise RuntimeError("Expected HTTP 206, received "+str(r.status))
        cr=r.headers.get("Content-Range","")
        if not re.fullmatch(r"bytes \d+-\d+/\d+",cr):
            raise RuntimeError("Invalid Content-Range "+cr)
        body=r.read()
    a,b,total=[int(x) for x in re.findall(r"\d+",cr)]
    if len(body)!=b-a+1: raise ValueError("Truncated HTTP range")
    return body,a,total


def locate_entries(url):
    tail,start,total=get_range(url,suffix=131072)
    pos=tail.rfind(b"PK\x05\x06")
    if pos<0:raise ValueError("ZIP end-of-central-directory not found in last 128KiB")
    sig,disk,cd_disk,entries_on_disk,entry_count,cd_size,cd_offset,comment_len=struct.unpack_from("<IHHHHIIH",tail,pos)
    if disk or cd_disk or entries_on_disk!=entry_count or cd_size==0xffffffff or cd_offset==0xffffffff:
        raise ValueError("Multidisk or ZIP64 archive requires a different parser")
    if cd_offset+cd_size>total:
        raise ValueError("Central directory out of file bounds")
    if cd_offset>=start and cd_offset+cd_size<=start+len(tail):
        cd=tail[cd_offset-start:cd_offset-start+cd_size]
    else:
        cd,actual,n=get_range(url,start=cd_offset,end=cd_offset+cd_size-1)
        if actual!=cd_offset or n!=total:raise ValueError("Central directory range inconsistent")
    out=[];cursor=0
    for _ in range(entry_count):
        if cd[cursor:cursor+4]!=b"PK\x01\x02":raise ValueError(f"Invalid central directory signature at {cursor}")
        fields=struct.unpack_from("<IHHHHHHIIIHHHHHII",cd,cursor)
        sig,ver_made,ver_needed,flags,method,time,date,crc32,compressed,uncompressed,nlen,elen,clen,diskno,internal,external,offset=fields
        raw=cd[cursor+46:cursor+46+nlen]
        name=raw.decode("utf-8" if flags & 2048 else "cp437","replace")
        out.append({"name":name,"compressedBytes":compressed,"uncompressedBytes":uncompressed,
                    "localOffset":offset,"method":method,"flags":flags,"crc32":crc32})
        cursor+=46+nlen+elen+clen
    if cursor!=len(cd):raise ValueError("Central directory extra bytes")
    return {"url":url,"archiveBytes":total,"members":out}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--year",type=int,default=2026);p.add_argument("--month",type=int,default=10)
    args=p.parse_args()
    manifest=get_json(MANIFEST)
    expected=f"/content/sdata/Shipment-Details-{args.year}-{args.month:02d}.zip"
    items=[m for y in manifest["data"] for m in y["months"] if m.get("url")==expected]
    if len(items)!=1:raise ValueError(f"Manifest contains {len(items)} matches for {expected}")
    result=locate_entries(HOST+expected)
    result["manifestTitle"]=items[0]["title"]
    result["manifestSize"]=items[0]["size"]
    print(json.dumps(result,indent=2))


if __name__=="__main__":main()
