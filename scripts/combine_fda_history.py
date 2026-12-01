#!/usr/bin/env python3
"""Reconcile one FDA shipment archive month from all complete verified weekly ZIP
members. Supports historical month/week naming variation and no sample-based KPIs.
Each archive is a *publication/source-file period*, NOT calendar-month arrivals.
"""
from __future__ import annotations
import argparse,collections,datetime as dt,json,pathlib,re

def combine(year,month,files):
    items=[json.loads(p.read_text(encoding="utf-8")) for p in files]
    weeks={}
    origin=collections.Counter();categories=collections.Counter();actions=collections.Counter()
    products=collections.Counter();company=collections.Counter()
    companycode=collections.Counter();originproduct=collections.Counter();origincompany=collections.Counter()
    intersections=collections.Counter()
    sampled=[]
    manufacturer_names=collections.defaultdict(collections.Counter)
    rec=0;total=0;industry54=0;missingfei=0
    sources=[]
    for d in items:
        meta=d["metadata"];m=d["metrics"]
        assert meta["sourceYear"]==year and meta["sourceMonth"]==month, "Source month mismatch"
        assert meta["crcValidated"] and len(meta["sourceMemberCompressedSha256"])==64
        w=int(meta["sourceWeek"])
        assert w not in weeks, "Duplicated source week"
        assert re.fullmatch(r"WEEK\s*-\s*"+str(w)+r"\.csv",meta["archiveMember"],flags=re.I)
        weeks[w]=True
        rec+=m["allSourceRows"];total+=m["includedRows"]
        industry54+=m["industry54ExcludedRows"];missingfei+=m["missingManufacturerFeiRows"]
        for c in d["cube"]:
            n=int(c["count"]);origin[c["origin"]]+=n;categories[c["category"]]+=n;actions[c["disposition"]]+=n
        for prod in d["productCounts"]:products[prod["code"]]+=int(prod["count"])
        for identity in d["companyIdentities"]:
            manufacturer_names[identity["companyId"]][(identity["name"],identity["country"])]+=int(identity["count"])
        for link in d["companyProductLinks"]:
            n=int(link["count"]);cid=link["companyId"];code=link["productCode"];country=link["origin"]
            company[cid]+=n;companycode[(cid,code)]+=n;originproduct[(country,code)]+=n;origincompany[(country,cid)]+=n
            intersections[(cid,code,country,link["disposition"],str(link["week"]))]+=n
        for row in d.get("rows",[]):
            row["sourcePeriod"]=f"{year}-{month:02d}"
            sampled.append(row)
        sources.append({"week":w,"archiveMember":meta["archiveMember"],
            "sourceRows":m["allSourceRows"],"selectedRows":m["includedRows"],
            "sourceCompressedSha256":meta["sourceMemberCompressedSha256"],
            "sourceUncompressedSha256":meta["sourceMemberUncompressedSha256"],
            "CRC32":meta["sourceMemberCrc32"],"CRCValidated":meta["crcValidated"],
            "compressedBytes":meta["compressedBytes"],"uncompressedBytes":meta["decompressedBytes"]})
    assert sources and len(sources)==len(weeks)
    assert sum(origin.values())==total==sum(categories.values())==sum(actions.values())
    assert sum(products.values())==total==sum(company.values())==sum(companycode.values())==sum(originproduct.values())==sum(origincompany.values())==sum(intersections.values())
    assert sum(sum(x.values()) for x in manufacturer_names.values())==total
    expected=sorted(weeks)
    if expected!=list(range(expected[0],expected[-1]+1)):
        raise ValueError(f"Missing weekly source member: {expected}")
    return {
        "metadata":{"year":year,"month":month,"period":f"{year}-{month:02d}",
           "periodType":"FDA monthly ZIP archive (complete weekly source members, not a calendar import period)",
           "sourceUrl":f"https://datadashboard.fda.gov/content/sdata/Shipment-Details-{year}-{month:02d}.zip",
           "manifestUrl":"https://datadashboard.fda.gov/content/sdata/shipment-data.json",
           "generatedAt":dt.datetime.now(dt.timezone.utc).isoformat(),
           "sourceWeeks":expected,"weeklySources":sorted(sources,key=lambda x:x["week"]),
           "totalSourceRows":rec,"selectedFdaIndustryRows":total,
           "excludedIndustry54Rows":industry54,"missingFeiRows":missingfei,
           "sourceCohort":"FDA product-code industries 55, 56, 57 and 60-66; not exact API, NDC, CAS, HTSUS",
           "integrity":"Every complete ZIP member CRC32 and compressed/uncompressed SHA-256 validated",
           "warnings":"Archive date is not customs entry date, arrival date or FDA action date. No product-specific Section 232 duties can be calculated from FDA code."},
        "totals":{"sourceRows":rec,"selectedRows":total,
                  "countries":len([x for x in origin if x!="Unknown"]),
                  "companies":len(company),"FEIs":sum(1 for x in company if x.startswith("FEI:")),
                  "fdaCodes":len(products)},
        "origins":dict(origin.most_common()),
        "categories":dict(categories.most_common()),
        "actions":dict(actions.most_common()),
        "productCounts":dict(products.most_common()),
        "companyCounts":dict(company.most_common()),
        "manufacturerNames":{cid:{"name":cnt.most_common(1)[0][0][0],
              "reportedCountry":cnt.most_common(1)[0][0][1]} for cid,cnt in manufacturer_names.items()},
        "companyCodeCounts":[[cid,code,n] for (cid,code),n in sorted(companycode.items())],
        "originCodeCounts":[[co,code,n] for (co,code),n in sorted(originproduct.items())],
        "originCompanyCounts":[[co,cid,n] for (co,cid),n in sorted(origincompany.items())],
        "linkCounts":[[cid,code,origin,action,week,n] for (cid,code,origin,action,week),n in sorted(intersections.items())],
        "sampleRows":sampled,
    }

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--year",type=int,default=2026)
    p.add_argument("--month",type=int,required=True)
    p.add_argument("weekly",nargs="+",type=pathlib.Path)
    p.add_argument("--output",type=pathlib.Path,required=True)
    a=p.parse_args()
    result=combine(a.year,a.month,a.weekly)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,separators=(",",":"),ensure_ascii=False),encoding="utf-8")
    print("FDA_HISTORY_MONTH",json.dumps(result["totals"],indent=2),flush=True)
    print("FDA_ARCHIVE_PERIOD",result["metadata"]["period"],result["metadata"]["sourceWeeks"],flush=True)
    print("OUTPUT",a.output,a.output.stat().st_size,flush=True)
if __name__=="__main__":main()
