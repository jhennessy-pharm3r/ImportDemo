#!/usr/bin/env python3
"""Reject partial, incorrectly joined or mutually inconsistent FDA histories."""
import json,pathlib,re,collections
root=pathlib.Path(__file__).resolve().parents[1]
history=root/"data/history"
overview=json.loads((history/"overview.json").read_text(encoding="utf-8"))
periods=["2026-08","2026-09","2026-10"]
assert [x["period"] for x in overview["archivePeriods"]]==periods
expected_weeks={"2026-08":list(range(31,36)),"2026-09":list(range(36,40)),"2026-10":list(range(40,44))}
for period in periods:
    d=json.loads((history/(period+".json")).read_text(encoding="utf-8"))
    m=d["metadata"];t=d["totals"];weeks=m["sourceWeeks"]
    assert sorted(weeks)==expected_weeks[period],(period,weeks)
    assert len(m["weeklySources"])==len(weeks)
    assert set(x["week"] for x in m["weeklySources"])==set(weeks)
    assert all(x["CRCValidated"] and len(x["sourceCompressedSha256"])==64 and len(x["sourceUncompressedSha256"])==64 for x in m["weeklySources"])
    assert sum(x["sourceRows"] for x in m["weeklySources"])==t["sourceRows"]
    assert sum(x["selectedRows"] for x in m["weeklySources"])==t["selectedRows"]
    for key in ("origins","categories","actions","companyCounts","productCounts"):
        assert sum(d[key].values())==t["selectedRows"],(period,key)
    assert sum(link[5] for link in d["linkCounts"])==t["selectedRows"],(period,"crossfilter intersections")
    assert all(len(link)==6 for link in d["linkCounts"])
    for key in ("companyCodeCounts","originCodeCounts","originCompanyCounts"):
        assert sum(x[2] for x in d[key])==t["selectedRows"],(period,key)
    assert sum(1 for key in d["companyCounts"] if key.startswith("FEI:"))==t["FEIs"]
    print("PASS verified",period,"source",t["sourceRows"],"selected",t["selectedRows"],"FEIs",t["FEIs"])
d=json.loads((root/"data/fda_imports.json").read_text(encoding="utf-8"))
assert json.loads((history/"2026-10.json").read_text())["totals"]["selectedRows"]==d["aggregate"]["fullCohortRows"]==89155
assert sum(x["total"] for x in overview["countries"])==sum(p["selectedRows"] for p in overview["archivePeriods"])
print("PASS: all source integrity, period scope and full-cohort company/product/country joins")
