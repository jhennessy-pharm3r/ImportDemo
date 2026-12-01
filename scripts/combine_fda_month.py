#!/usr/bin/env python3
"""Combine the four CRC-verified FDA October 2026 weekly products into a
complete-period aggregate plus a bounded record-detail sample.

All aggregate KPI metrics are calculated over the complete selected FDA
commodity-code cohort in the source archive, NOT over the browser sample.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import pathlib


EXPECTED_WEEKS=(40,41,42,43)
MAX_BROWSER_PRODUCTS=250
MAX_BROWSER_MANUFACTURERS=250

def combine(paths):
    data=[json.loads(pathlib.Path(p).read_text(encoding="utf-8")) for p in paths]
    byweek={d["metadata"]["sourceWeek"]:d for d in data}
    if len(data)!=len(EXPECTED_WEEKS) or set(byweek)!=set(EXPECTED_WEEKS):
        raise ValueError(f"Require complete October 2026 W40-43, got {sorted(byweek)}")
    archive_urls={d["metadata"]["archiveUrl"] for d in data}
    archive_lengths={d["metadata"]["archiveTotalBytes"] for d in data}
    if len(archive_urls)!=1 or len(archive_lengths)!=1:
        raise ValueError("Weekly source lineage points at different monthly archives")
    if any(d["metadata"]["sourceMonth"]!=10 or d["metadata"]["sourceYear"]!=2026
           or not d["metadata"].get("crcValidated") for d in data):
        raise ValueError("Wrong month/year or unvalidated archive member")
    if any(d["metadata"]["archiveMemberCount"]!=len(EXPECTED_WEEKS) for d in data):
        raise ValueError("Unexpected official ZIP member count; must reassess period completeness")

    cells=collections.defaultdict(lambda:{"count":0,"feis":set()})
    products=collections.Counter();manufacturers=collections.Counter()
    dispositions=collections.Counter();days=collections.Counter()
    sum_source=sum(d["metrics"]["allSourceRows"] for d in data)
    sum_included=sum(d["metrics"]["includedRows"] for d in data)
    excluded54=sum(d["metrics"]["industry54ExcludedRows"] for d in data)
    rows=[];provenance=[]
    for week in sorted(byweek):
        d=byweek[week]
        for cell in d["cube"]:
            key=(cell["origin"],cell["category"],cell["disposition"],cell["week"])
            cells[key]["count"]+=cell["count"]
            cells[key]["feis"].update(cell["feis"])
        for x in d["productCounts"]:
            products[(x["code"],x["description"])]+=x["count"]
        for x in d["manufacturerCounts"]:
            manufacturers[(x["fei"],x["name"],x["country"])]+=x["count"]
        dispositions.update(d["rawDispositionCounts"])
        days.update(d["dayCounts"])
        rows.extend(d["rows"])
        provenance.append({
            **d["metadata"],
            "allSourceRows":d["metrics"]["allSourceRows"],
            "selectedIndustryRows":d["metrics"]["includedRows"],
            "industry54ExcludedRows":d["metrics"]["industry54ExcludedRows"],
            "publishedSampleRows":len(d["rows"])
        })
    cube=[{"origin":k[0],"category":k[1],"disposition":k[2],"week":k[3],
           "count":v["count"],"feis":sorted(v["feis"])}
          for k,v in sorted(cells.items())]
    if sum(v["count"] for v in cube)!=sum_included:
        raise ValueError("Aggregate cube does not reconcile to source full-period count")
    origins={c["origin"] for c in cube if c["origin"]!="Unknown"}
    feis=set()
    for c in cube:feis.update(c["feis"])
    expected_rows=sum(len(d["rows"]) for d in data)
    if len(rows)!=expected_rows:raise ValueError("Record sample mismatch")

    aggregate={
        "cube":cube,
        "productCounts":[{"code":k[0],"description":k[1],"count":v}
                        for k,v in products.most_common(MAX_BROWSER_PRODUCTS)],
        "manufacturerCounts":[{"fei":k[0],"name":k[1],"country":k[2],"count":v}
                              for k,v in manufacturers.most_common(MAX_BROWSER_MANUFACTURERS)],
        "rawDispositionCounts":dict(dispositions.most_common()),
        "dayCounts":dict(sorted(days.items())),
        "fullCohortRows":sum_included,
        "fullSourceRows":sum_source,
        "distinctOriginCountries":len(origins),
        "distinctManufacturerFeis":len(feis),
    }
    meta={
        "source":"FDA Import Shipment Details — all four complete weekly CSV members, October 2026",
        "officialSourceUrls":["https://datadashboard.fda.gov/content/sdata/shipment-data.json",
                              next(iter(archive_urls))],
        "year":2026,"month":10,
        "preparedAt":dt.datetime.now(dt.timezone.utc).isoformat(),
        "sourceFiles":provenance,
        "sourceRowCount":sum_source,
        "fullCohortRows":sum_included,
        "industry54ExcludedRows":excluded54,
        "publishedRows":len(rows),
        "sampled":True,
        "coverage":"COMPLETE October 2026 FDA archive (WEEK-40 through WEEK-43) for selected FDA product-code industries; sample detail rows only",
        "aggregateCountsScope":"Full archive for FDA industries 55, 56, 57, 60–66. No industry 54 due ambiguous non-drug codes",
        "rowSampleMethod":"Fixed-seed 2,500-row reservoir per complete weekly CSV; not a weight-adjusted representation of the full month",
        "limitations":"FDA entry/document/line activity does not equal unique shipments, trade value, CAS/HTS classification, or Section 232 tariff exposure. Some records have older arrival dates and October FDA action dates.",
        "fullArchiveCrcValidated":all(d["metadata"]["crcValidated"] for d in data),
        "uncompressedAndCompressedMemberSha256Provided":True,
    }
    return {"metadata":meta,"aggregate":aggregate,"rows":rows}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("files",nargs="+",type=pathlib.Path)
    p.add_argument("--output",type=pathlib.Path,required=True)
    args=p.parse_args()
    result=combine(args.files)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(result,separators=(",",":"),ensure_ascii=False),encoding="utf-8")
    m=result["metadata"]
    summary={k:m[k] for k in ("source","coverage","sourceRowCount","fullCohortRows","publishedRows","industry54ExcludedRows","fullArchiveCrcValidated")}
    summary.update({k:result["aggregate"][k] for k in ("distinctOriginCountries","distinctManufacturerFeis")})
    print("MONTH_RESULT",json.dumps(summary,indent=2),flush=True)
    print("OUTPUT_FILE",args.output,args.output.stat().st_size,flush=True)


if __name__=="__main__":main()
