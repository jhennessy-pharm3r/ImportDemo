#!/usr/bin/env python3
"""Generate audited featured company and FDA-code cards from full-cohort indexes.
Not a marketing list, product ownership assertion, or parent-company rollup.
"""
import json, pathlib
root=pathlib.Path(__file__).resolve().parents[1]
directory=root/"data/intelligence"
companies=json.loads((directory/"companies.json").read_text(encoding="utf-8"))
products=json.loads((directory/"products.json").read_text(encoding="utf-8"))
cm={x["fei"]:x for x in companies if x["fei"]}
pm={x["code"]:x for x in products}
company_feis=["3004932373","3011508621","3003173295","3009003838"]
product_codes=["62HBK99","62FAL34","65NCY64","61LBK14"]
featured={"source":"Full FDA October 2026 selected-industry import cohort (W40-43)",
 "sourceUrl":"https://datadashboard.fda.gov/oii/cd/imports-shipment-details.htm",
 "companyExamples":[],"productCodeExamples":[],
 "limitations":"Companies are exact FDA-reported manufacturer FEIs; product codes are FDA commodity classes, not NDC or specific products."}
for fei in company_feis:
    c=cm.get(fei)
    if not c:raise ValueError("Missing expected manufacturer FEI "+fei)
    codes=[{"code":entry["value"],"count":entry["count"],"description":pm[entry["value"]]["description"]}
           for entry in c["topProductCodes"][:3] if entry["value"] in pm]
    featured["companyExamples"].append({"id":c["id"],"name":c["name"],"fei":fei,
        "count":c["count"],"reportedCountry":c["reportedCountry"],"productCodeCount":c["productCodeCount"],"topCodes":codes})
for code in product_codes:
    p=pm.get(code)
    if not p:raise ValueError("Missing expected FDA product code "+code)
    names=[{"id":entry["value"],"name":next((c["name"] for c in companies if c["id"]==entry["value"]),"Unresolved"),"count":entry["count"]}
           for entry in p["topCompanies"][:3]]
    featured["productCodeExamples"].append({"code":code,"description":p["description"],
        "count":p["count"],"companyCount":p["companyCount"],"category":p["category"],"topCompanies":names})
path=directory/"featured.json"
path.write_text(json.dumps(featured,indent=2,ensure_ascii=False),encoding="utf-8")
print("FEATURED_VERIFIED",json.dumps(featured,indent=2),flush=True)
