#!/usr/bin/env python3
"""Create October-compatible longitudinal FDA period data from existing verified
full-cohort company/product relationship shards. No downloaded rows re-created.
"""
import collections,datetime as dt,json,pathlib
root=pathlib.Path(__file__).resolve().parents[1]
main=json.loads((root/"data/fda_imports.json").read_text())
companies=json.loads((root/"data/intelligence/companies.json").read_text())
products=json.loads((root/"data/intelligence/products.json").read_text())
origin_code=collections.Counter();origin_company=collections.Counter();company_code=collections.Counter()
intersections=collections.Counter()
for shard in "0123456789abcdef":
    for cid,code,origin,status,week,count in json.loads((root/f"data/intelligence/company-links/{shard}.json").read_text()):
        origin_code[(origin,code)]+=count
        origin_company[(origin,cid)]+=count
        company_code[(cid,code)]+=count
        intersections[(cid,code,origin,status,week)]+=count
expected=main["aggregate"]["fullCohortRows"]
assert sum(company_code.values())==expected
assert sum(origin_code.values())==expected==sum(origin_company.values())
raw=main["aggregate"]
origin=collections.Counter()
category=collections.Counter()
actions=collections.Counter()
for cell in raw["cube"]:
    origin[cell["origin"]]+=cell["count"];category[cell["category"]]+=cell["count"];actions[cell["disposition"]]+=cell["count"]
m=main["metadata"]
doc={
 "metadata":{"year":2026,"month":10,"period":"2026-10",
   "periodType":"FDA October archive of four complete weekly files, NOT calendar-month U.S. customs entries",
   "sourceUrl":m["officialSourceUrls"][-1],"manifestUrl":m["officialSourceUrls"][0],
   "generatedAt":dt.datetime.now(dt.timezone.utc).isoformat(),
   "sourceWeeks":[x["sourceWeek"] for x in m["sourceFiles"]],
   "weeklySources":[{"week":x["sourceWeek"],"archiveMember":x["archiveMember"],
                    "sourceRows":x["allSourceRows"],"selectedRows":x["selectedIndustryRows"],
                    "sourceCompressedSha256":x["sourceMemberCompressedSha256"],
                    "sourceUncompressedSha256":x["sourceMemberUncompressedSha256"],
                    "CRC32":x["sourceMemberCrc32"],"CRCValidated":x["crcValidated"]} for x in m["sourceFiles"]],
   "totalSourceRows":m["sourceRowCount"],"selectedFdaIndustryRows":expected,
   "excludedIndustry54Rows":m["industry54ExcludedRows"],"sourceCohort":"FDA product-code industries 55, 56, 57 and 60-66",
   "integrity":"Full FDA source validated in previous complete-source workflow",
   "warnings":"FDA product codes are not HTSUS, CAS, exact drugs or APIs"},
 "totals":{"sourceRows":m["sourceRowCount"],"selectedRows":expected,
           "countries":raw["distinctOriginCountries"],
           "companies":len(companies),"FEIs":raw["distinctManufacturerFeis"],
           "fdaCodes":len(products)},
 "origins":dict(origin.most_common()),"categories":dict(category.most_common()),
 "actions":dict(actions.most_common()),
 "productCounts":{p["code"]:p["count"] for p in products},
 "companyCounts":{c["id"]:c["count"] for c in companies},
 "manufacturerNames":{c["id"]:{"name":c["name"],"reportedCountry":c["reportedCountry"]} for c in companies},
 "companyCodeCounts":[[cid,code,n] for (cid,code),n in sorted(company_code.items())],
 "originCodeCounts":[[co,code,n] for (co,code),n in sorted(origin_code.items())],
 "originCompanyCounts":[[co,cid,n] for (co,cid),n in sorted(origin_company.items())],
 "linkCounts":[[cid,code,co,action,week,n] for (cid,code,co,action,week),n in sorted(intersections.items())],
 "sampleRows":[{**row,"sourcePeriod":"2026-10"} for row in main["rows"]],
}
path=root/"data/history/2026-10.json";path.parent.mkdir(exist_ok=True,parents=True)
path.write_text(json.dumps(doc,separators=(",",":"),ensure_ascii=False),encoding="utf-8")
print("OCTOBER_COMPATIBLE",json.dumps(doc["totals"]))
