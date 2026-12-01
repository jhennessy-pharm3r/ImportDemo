#!/usr/bin/env python3
"""Produce full-cohort FDA manufacturer/product directories and lazy detail shards.

Input: four CRC-verified complete FDA WEEK-NN aggregate JSON files built with
build_fda_week.py. NO company-product edge is inferred from independent rankings
or from the 10,000 sampled browser rows.

Entity identity: FEI exact; missing FEI is an explicitly unresolved
name/country bucket, not a parent-company assertion.
"""
from __future__ import annotations
import argparse, collections, datetime as dt, hashlib, json, pathlib

EXPECTED_WEEKS=(40,41,42,43)
CATEGORIES={"55":"Pharmaceutical necessities","56":"Antibiotics","57":"Biologics",**{str(x):"Drug products" for x in range(60,67)}}

def shard(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[0]

def new_entity():
    return {"count":0,"origins":collections.Counter(),"dispositions":collections.Counter(),
            "weeks":collections.Counter(),"linked":collections.Counter()}

def make_indexes(weekly_files,main_file,output_dir):
    data=[json.loads(p.read_text(encoding="utf-8")) for p in weekly_files]
    byweek={x["metadata"]["sourceWeek"]:x for x in data}
    if set(byweek)!=set(EXPECTED_WEEKS) or len(byweek)!=4:
        raise ValueError("Must use complete October weekly sources W40-W43")
    main=json.loads(main_file.read_text(encoding="utf-8"))
    total=main["aggregate"]["fullCohortRows"]
    if not main["metadata"]["fullArchiveCrcValidated"]:
        raise ValueError("Main full-source bundle has no verified provenance")
    names=collections.defaultdict(collections.Counter)
    descriptions=collections.defaultdict(collections.Counter)
    companies=collections.defaultdict(new_entity)
    products=collections.defaultdict(new_entity)
    edges=collections.Counter()
    for week,d in sorted(byweek.items()):
        expected=d["metrics"]["includedRows"]
        if not d["metadata"]["crcValidated"] or d["metadata"]["sourceMonth"]!=10 or d["metadata"]["sourceYear"]!=2026:
            raise ValueError("Incorrect or unchecked FDA source week")
        identities=d.get("companyIdentities")
        links=d.get("companyProductLinks")
        if not isinstance(identities,list) or not isinstance(links,list):
            raise ValueError("Full manufacturer-product linkage was not built for week "+str(week))
        if sum(x["count"] for x in identities)!=expected or sum(x["count"] for x in links)!=expected:
            raise ValueError("Weekly manufacturer/product joins do not reconcile")
        for entry in identities:
            names[entry["companyId"]][(entry["name"],entry["country"])]+=entry["count"]
        for p in d["productCounts"]:
            descriptions[p["code"]][p["description"]]+=p["count"]
        for r in links:
            cid,code=r["companyId"],r["productCode"]
            count=r["count"]
            if count<1 or not code or not cid:
                raise ValueError("Malformed source intersection")
            key=(cid,code,r["origin"],r["disposition"],r["week"])
            edges[key]+=count
            c=companies[cid];p=products[code]
            c["count"]+=count;p["count"]+=count
            for entity,related in ((c,code),(p,cid)):
                entity["origins"][r["origin"]]+=count
                entity["dispositions"][r["disposition"]]+=count
                entity["weeks"][r["week"]]+=count
                entity["linked"][related]+=count
    if sum(edges.values())!=total:
        raise ValueError("Linked FDA cohort count does not equal verified published aggregate")
    if sum(x["count"] for x in companies.values())!=total or sum(x["count"] for x in products.values())!=total:
        raise ValueError("Company/product totals do not reconcile")
    expected_feis=main["aggregate"]["distinctManufacturerFeis"]
    real_feis=sum(1 for cid in companies if cid.startswith("FEI:"))
    if expected_feis!=real_feis:
        raise ValueError(f"Manufacturer FEI count mismatch {real_feis} != {expected_feis}")
    def ordered_pairs(c):
        return [{"value":k,"count":v} for k,v in c.most_common()]
    company_index=[]
    for cid,info in companies.items():
        aliases=names[cid]
        if not aliases or sum(aliases.values())!=info["count"]:
            raise ValueError("Company alias counts do not reconcile for "+cid)
        (name,country),_=aliases.most_common(1)[0]
        company_index.append({
            "id":cid,"fei":cid[4:] if cid.startswith("FEI:") else None,
            "name":name or "(name not provided)","reportedCountry":country or "Unknown",
            "identityStatus":"FEI exact" if cid.startswith("FEI:") else "Unresolved — no FEI",
            "alternateReportedNames":[{"name":n,"country":co,"count":v} for (n,co),v in aliases.most_common(15)],
            "count":info["count"],"productCodeCount":len(info["linked"]),
            "originCountryCount":len([k for k in info["origins"] if k!="Unknown"]),
            "topOrigins":ordered_pairs(info["origins"])[:6],
            "topProductCodes":ordered_pairs(info["linked"])[:6],
            "dispositions":dict(info["dispositions"]),
            "firstWeek":min(info["weeks"]),"lastWeek":max(info["weeks"]),
            "shard":shard(cid),
        })
    company_index.sort(key=lambda x:(-x["count"],x["name"].casefold(),x["id"]))
    product_index=[]
    for code,info in products.items():
        labels=descriptions[code]
        if not labels or sum(labels.values())!=info["count"]:
            raise ValueError("Product descriptions do not reconcile for "+code)
        product_index.append({
            "code":code,
            "description":labels.most_common(1)[0][0] or "(no FDA description)",
            "category":CATEGORIES.get(code[:2],"Unclassified FDA industry"),
            "alternateDescriptions":[{"description":desc,"count":n} for desc,n in labels.most_common(8)],
            "count":info["count"],"companyCount":len(info["linked"]),
            "feiCount":sum(1 for c in info["linked"] if c.startswith("FEI:")),
            "originCountryCount":len([k for k in info["origins"] if k!="Unknown"]),
            "topOrigins":ordered_pairs(info["origins"])[:6],
            "topCompanies":ordered_pairs(info["linked"])[:6],
            "dispositions":dict(info["dispositions"]),
            "firstWeek":min(info["weeks"]),"lastWeek":max(info["weeks"]),
            "shard":shard(code)
        })
    product_index.sort(key=lambda x:(-x["count"],x["code"]))
    bycompany={c:[] for c in "0123456789abcdef"}
    byproduct={c:[] for c in "0123456789abcdef"}
    for (cid,code,origin,disposition,week),n in sorted(edges.items()):
        record=[cid,code,origin,disposition,week,n]
        bycompany[shard(cid)].append(record)
        byproduct[shard(code)].append(record)
    output_dir.mkdir(parents=True,exist_ok=True)
    def write(rel,obj):
        path=output_dir/rel
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    write("companies.json",company_index)
    write("products.json",product_index)
    for suffix,rows in sorted(bycompany.items()):
        write(f"company-links/{suffix}.json",rows)
    for suffix,rows in sorted(byproduct.items()):
        write(f"product-links/{suffix}.json",rows)
    manifest={
        "schemaVersion":"1.0","createdAt":dt.datetime.now(dt.timezone.utc).isoformat(),
        "source":"U.S. FDA October 2026 public Import Shipment Details, W40-43",
        "sourceUrls":main["metadata"]["officialSourceUrls"],
        "selectedIndustries":"55,56,57,60-66",
        "coverage":"Complete 4-week archive selected FDA-code cohort; not unique shipments or exact marketed products",
        "totalFDAProductLineRecords":total,
        "uniqueFeis":real_feis,"unresolvedCompanyBuckets":len(companies)-real_feis,
        "companyEntities":len(companies),"fdaProductCodes":len(products),
        "observedCompanyProductOriginDispositionWeekGroups":len(edges),
        "edgeRowsReconciled":sum(edges.values()),
        "companyShardCount":16,"productShardCount":16,
        "relationshipMethod":"Observed within same FDA import Entry/DOC/Line source record; no manufacturer-to-actual-NDC inference",
        "companyIdentityMethod":"Manufacturer FEI exact. Missing FEIs grouped only by reported name/country and flagged unresolved.",
        "disclaimer":"FDA product codes are commodity classes, not commercial products, APIs, CAS or HTSUS. Company names are FDA-reported, not verified corporate parents."
    }
    write("manifest.json",manifest)
    print("INTELLIGENCE_SUMMARY",json.dumps(manifest,indent=2),flush=True)
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("weekly",nargs="+",type=pathlib.Path)
    p.add_argument("--main",type=pathlib.Path,default=pathlib.Path("data/fda_imports.json"))
    p.add_argument("--output-dir",type=pathlib.Path,default=pathlib.Path("data/intelligence"))
    a=p.parse_args()
    make_indexes(a.weekly,a.main,a.output_dir)

if __name__=="__main__":main()
