#!/usr/bin/env python3
"""Reconcile company and FDA commodity-code directories across verified 2026
Aug/Sep/Oct source archives. Complete source intersections, never 10k samples.
"""
from __future__ import annotations
import argparse,collections,datetime as dt,hashlib,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
PERIODS=("2026-08","2026-09","2026-10")
CATEGORIES={"55":"Pharmaceutical necessities","56":"Antibiotics","57":"Biologics",**{str(x):"Drug products" for x in range(60,67)}}
def ordered(counter,limit=8):return [{"value":k,"count":n} for k,n in counter.most_common(limit)]
def value_obj():return {"total":0,"periods":collections.Counter(),"origins":collections.Counter(),
                         "actions":collections.Counter(),"codes":collections.Counter(),
                         "companies":collections.Counter(),"weeks":set()}
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weekly-dir",type=pathlib.Path,default=pathlib.Path("week-data"))
    parser.add_argument("--output-dir",type=pathlib.Path,default=pathlib.Path("data/history"))
    a=parser.parse_args()
    overview=json.loads((ROOT/"data/history/overview.json").read_text(encoding="utf-8"))
    if overview.get("crossfilterReady") is not True:raise ValueError("Required verified full-source crossfilters missing")
    oct_companies=json.loads((ROOT/"data/intelligence/companies.json").read_text(encoding="utf-8"))
    oct_products=json.loads((ROOT/"data/intelligence/products.json").read_text(encoding="utf-8"))
    original_companies={x["id"]:x for x in oct_companies}
    original_products={x["code"]:x for x in oct_products}
    identities=collections.defaultdict(value_obj);codeidx=collections.defaultdict(value_obj)
    names=collections.defaultdict(collections.Counter)
    descriptions=collections.defaultdict(collections.Counter)
    for period in PERIODS:
        doc=json.loads((ROOT/"data/history"/(period+".json")).read_text(encoding="utf-8"))
        if sum(r[5] for r in doc["linkCounts"])!=doc["totals"]["selectedRows"]:
            raise ValueError("Invalid source links "+period)
        for cid,d in doc["manufacturerNames"].items():
            names[cid][(d["name"],d["reportedCountry"])]+=doc["companyCounts"].get(cid,0)
        for cid,code,origin,action,week,n in doc["linkCounts"]:
            c=identities[cid];p=codeidx[code]
            c["total"]+=n;p["total"]+=n
            c["periods"][period]+=n;p["periods"][period]+=n
            c["origins"][origin]+=n;p["origins"][origin]+=n
            c["actions"][action]+=n;p["actions"][action]+=n
            c["codes"][code]+=n;p["companies"][cid]+=n
            c["weeks"].add(period+"/"+week);p["weeks"].add(period+"/"+week)
    # Recover original unabridged FDA product-code descriptions from the 9
    # separately validated weekly aggregates, not unrelated reference sources.
    for path in sorted(a.weekly_dir.glob("month-*-week-*.json")):
        week=json.loads(path.read_text(encoding="utf-8"))
        if not week["metadata"].get("crcValidated"):raise ValueError("Unvalidated FDA week "+path.name)
        if (week["metadata"]["sourceYear"],week["metadata"]["sourceMonth"]) not in ((2026,8),(2026,9)):continue
        for row in week["productCounts"]:
            descriptions[row["code"]][row["description"]]+=row["count"]
    for row in oct_products:
        for desc in row.get("alternateDescriptions") or [{"description":row["description"],"count":row["count"]}]:
            descriptions[row["code"]][desc["description"]]+=desc["count"]
    companies=[]
    for cid,stats in identities.items():
        v=names.get(cid,collections.Counter())
        if not v:
            o=original_companies.get(cid)
            if o:v[(o["name"],o["reportedCountry"])]+=o["count"]
        (name,manufacturer_country),_=v.most_common(1)[0] if v else (("(name unavailable)","Unknown"),0)
        periods=dict(sorted(stats["periods"].items()))
        entry={"id":cid,"fei":cid[4:] if cid.startswith("FEI:") else None,
               "name":name or "(name not supplied)","reportedCountry":manufacturer_country or "Unknown",
               "identityStatus":"FEI exact" if cid.startswith("FEI:") else "Unresolved — no FEI",
               "alternateReportedNames":[{"name":n,"country":co,"count":k} for (n,co),k in v.most_common(10)],
               "count":stats["total"],"periodCounts":periods,
               "productCodeCount":len(stats["codes"]),"originCountryCount":sum(x!="Unknown" for x in stats["origins"]),
               "topOrigins":ordered(stats["origins"]),"topProductCodes":ordered(stats["codes"]),
               "dispositions":dict(stats["actions"]),"firstWeek":min(stats["weeks"]),"lastWeek":max(stats["weeks"]),
               "shard":hashlib.sha256(cid.encode()).hexdigest()[0],"masterSource":"2026-08 through 2026-10"}
        companies.append(entry)
    companies.sort(key=lambda x:(-x["count"],x["name"],x["id"]))
    products=[]
    for code,stats in codeidx.items():
        desc=descriptions.get(code,collections.Counter())
        default=original_products.get(code,{}).get("description") or "FDA product code (description not in source label index)"
        description=desc.most_common(1)[0][0] if desc else default
        products.append({"code":code,"description":description or default,
             "category":CATEGORIES.get(code[:2],"Other FDA commodity category"),
             "alternateDescriptions":[{"description":k,"count":n} for k,n in desc.most_common(8)],
             "count":stats["total"],"periodCounts":dict(sorted(stats["periods"].items())),
             "companyCount":len(stats["companies"]),"feiCount":sum(x.startswith("FEI:") for x in stats["companies"]),
             "originCountryCount":sum(x!="Unknown" for x in stats["origins"]),
             "topOrigins":ordered(stats["origins"]),"topCompanies":ordered(stats["companies"]),
             "dispositions":dict(stats["actions"]),"firstWeek":min(stats["weeks"]),"lastWeek":max(stats["weeks"]),
             "shard":hashlib.sha256(code.encode()).hexdigest()[0],"masterSource":"2026-08 through 2026-10"})
    products.sort(key=lambda x:(-x["count"],x["code"]))
    totals=sum(x["selectedRows"] for x in overview["archivePeriods"])
    if sum(x["count"] for x in companies)!=totals or sum(x["count"] for x in products)!=totals:
        raise ValueError("FDA company/product 3-month master row totals don't reconcile")
    if len(companies)!=overview["distinctCompanyIdentities"] or len(products)!=overview["distinctFdaCodes"]:
        raise ValueError("FDA company/product 3-month unique identifiers don't reconcile")
    a.output_dir.mkdir(parents=True,exist_ok=True)
    def write(name,obj):
        (a.output_dir/name).write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    write("master_companies.json",companies)
    write("master_products.json",products)
    metadata={"source":"FDA complete weekly ZIP source intersections, three archive periods",
              "periods":list(PERIODS),"selectedFdaProductLineRows":totals,
              "companyIdentities":len(companies),"manufacturerFeis":sum(c["fei"] is not None for c in companies),
              "fdaProductCodes":len(products),
              "derivedFrom":"data/history/2026-08.json, 2026-09.json, 2026-10.json; validated original FDA weekly archive label descriptions",
              "preparedAt":dt.datetime.now(dt.timezone.utc).isoformat(),
              "limitation":"FDA codes are commodity categories, not NDC/HTS/CAS. FEI identities are not legal ultimate-parent companies. Source archives are not calendar-month customs entries."}
    write("master_manifest.json",metadata)
    print("THREE_MONTH_MASTER",json.dumps(metadata,indent=2),flush=True)
if __name__=="__main__":main()
