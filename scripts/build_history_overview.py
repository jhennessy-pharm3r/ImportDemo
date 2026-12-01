#!/usr/bin/env python3
"""Build 2026 FDA archive-period summary and geographic index.

Country filters operate on the *full* FDA selected-industry source cohort.
No percentages are computed from a sample or assumed customs classification.
"""
import collections,datetime as dt,json,pathlib
root=pathlib.Path(__file__).resolve().parents[1]
history=root/"data/history"
archives={}
for p in sorted(history.glob("2026-??.json")):
    o=json.loads(p.read_text(encoding="utf-8"))
    archives[o["metadata"]["period"]]=o
expected=["2026-08","2026-09","2026-10"]
if sorted(archives)!=expected:raise ValueError(f"Expected verified archives {expected}, found {sorted(archives)}")
countries=collections.defaultdict(dict)
periods=[];all_code=set();all_companies=set()
for period,d in sorted(archives.items()):
    meta=d["metadata"];t=d["totals"]
    assert sum(d["origins"].values())==t["selectedRows"]
    assert sum(d["categories"].values())==t["selectedRows"]
    assert sum(d["actions"].values())==t["selectedRows"]
    assert sum(d["companyCounts"].values())==t["selectedRows"]
    assert sum(d["productCounts"].values())==t["selectedRows"]
    assert sum(x[2] for x in d["originCodeCounts"])==t["selectedRows"]
    assert sum(x[2] for x in d["originCompanyCounts"])==t["selectedRows"]
    periods.append({"period":period,"year":meta["year"],"month":meta["month"],"weeks":meta["sourceWeeks"],
        "sourceRows":t["sourceRows"],"selectedRows":t["selectedRows"],"countries":t["countries"],
        "companies":t["companies"],"FEIs":t["FEIs"],"fdaCodes":t["fdaCodes"],
        "sourceUrl":meta["sourceUrl"],"weekCount":len(meta["sourceWeeks"]),
        "dataFile":"data/history/"+period+".json"})
    all_code.update(d["productCounts"])
    all_companies.update(d["companyCounts"])
    for origin,n in d["origins"].items():
        countries[origin][period]=n
country_list=[{"code":k,"counts":v,"total":sum(v.values())}
              for k,v in sorted(countries.items(),key=lambda x:-sum(x[1].values()))]
overview={"source":"FDA Import Shipment Details: three complete monthly source archives",
 "crossfilterReady":all(isinstance(d.get("linkCounts"),list) and sum(x[5] for x in d["linkCounts"])==d["totals"]["selectedRows"] for d in archives.values()),
 "generatedAt":dt.datetime.now(dt.timezone.utc).isoformat(),
 "archivePeriods":periods,"countries":country_list,
 "distinctCompanyIdentities":len(all_companies),"distinctFdaCodes":len(all_code),
 "countryCount":len([x for x in countries if x!="Unknown"]),
 "latestCompleteArchive":"2026-10",
 "scope":"Source ZIP publication archives; not calendar-month import arrivals; all metrics FDA product-line rows for industries 55, 56, 57, 60-66",
 "dataWarnings":["FDA product codes are NOT HTSUS classifications","FDA origin is not verified CBP customs origin",
                 "FDA source period may include arrival dates outside the archive month",
                 "No customs trade value or import volume measures are supplied",
                 "Regulatory tariff comparison needs an independently validated HTS classification and eligibility evidence"]}
out=history/"overview.json"
out.write_text(json.dumps(overview,separators=(",",":"),ensure_ascii=False),encoding="utf-8")
print("HISTORY_OVERVIEW",json.dumps({k:overview[k] for k in ("latestCompleteArchive","countryCount","distinctCompanyIdentities","distinctFdaCodes")},indent=2))
print("HISTORY_PERIODS",json.dumps(periods,indent=2))
