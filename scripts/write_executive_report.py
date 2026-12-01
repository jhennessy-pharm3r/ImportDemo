#!/usr/bin/env python3
"""Write a reproducible non-legal FDA import intelligence executive memo.
Use ONLY reconciled full-cohort aggregate counts and government citations.
No inference of HTSUS, CAS identity, tariff rate, cost or legal exposure.
"""
from __future__ import annotations
import argparse
import collections
import json
import pathlib

COUNTRIES={
 "IN":"India","CA":"Canada","US":"United States","CN":"China",
 "DE":"Germany","FR":"France","IE":"Ireland","IT":"Italy",
 "MX":"Mexico","GB":"United Kingdom","JP":"Japan","CH":"Switzerland",
 "KR":"South Korea","SG":"Singapore","TW":"Taiwan","VN":"Vietnam",
 "BR":"Brazil","ES":"Spain","BE":"Belgium","NL":"Netherlands",
 "DK":"Denmark","IL":"Israel","PL":"Poland","AT":"Austria",
 "GT":"Guatemala","TH":"Thailand","BD":"Bangladesh","ID":"Indonesia",
 "MY":"Malaysia","PK":"Pakistan","TR":"Türkiye","AU":"Australia",
 "SE":"Sweden","NO":"Norway","FI":"Finland","HU":"Hungary",
 "CZ":"Czechia","ZA":"South Africa","EG":"Egypt","AR":"Argentina"
}

def table(headers,rows):
    def clean(v):return str(v).replace("|","/").replace("\n"," ")
    output=["| "+" | ".join(map(clean,headers))+" |",
            "| "+" | ".join(["---"]*len(headers))+" |"]
    output.extend("| "+" | ".join(clean(x) for x in row)+" |" for row in rows)
    return "\n".join(output)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",type=pathlib.Path,default=pathlib.Path("data/fda_imports.json"))
    p.add_argument("--output",type=pathlib.Path,default=pathlib.Path("reports/FDA_Import_Executive_Report_2026-10.md"))
    args=p.parse_args()
    doc=json.loads(args.input.read_text(encoding="utf-8"))
    m=doc["metadata"];a=doc["aggregate"]
    assert m["fullArchiveCrcValidated"] and len(m["sourceFiles"])==4
    cells=a["cube"]
    assert sum(x["count"] for x in cells)==a["fullCohortRows"]==m["fullCohortRows"]
    total=a["fullCohortRows"]

    def counter(key):
        out=collections.Counter()
        for x in cells:out[x[key]]+=x["count"]
        return out
    def percent(n):return f"{n/total*100:.1f}%"
    origins=counter("origin");cats=counter("category");disps=counter("disposition");weeks=counter("week")
    country_rows=[(COUNTRIES.get(k,k)+" ("+k+")",f"{v:,}",percent(v))
                  for k,v in origins.most_common(15)]
    cat_rows=[(k,f"{v:,}",percent(v)) for k,v in cats.most_common()]
    disposition_rows=[(k,f"{v:,}",percent(v)) for k,v in disps.most_common()]
    weekly_rows=[(k,f"{v:,}",percent(v)) for k,v in sorted(weeks.items())]
    manufacturers=a["manufacturerCounts"][:15]
    mfr_rows=[(x["name"] or "(name not provided)",x["fei"] or "—",x["country"] or "—",f"{x['count']:,}") for x in manufacturers]
    product_rows=[(x["code"],x["description"],f"{x['count']:,}") for x in a["productCounts"][:15]]
    days=sorted(a["dayCounts"])
    source_rows=[(x["archiveMember"],f"{x['allSourceRows']:,}",
                  f"{x['selectedIndustryRows']:,}","Pass" if x["crcValidated"] else "FAIL",
                  x["sourceMemberCompressedSha256"][:16]+"…") for x in sorted(m["sourceFiles"],key=lambda x:x["sourceWeek"])]

    report="\n\n".join([
        "# Pharm3r | Preliminary U.S. FDA Import Intelligence Report",
        "**FDA October 2026 source archive**  |  **Prepared December 1, 2026**  |  **Public regulatory data**",
        "## Executive findings\n\nThe full official monthly ZIP was processed from all four weekly CSV members. "
        "The report examines FDA entry/document/line records in product-code industries associated with drug manufacturing, "
        "antibiotics, biologics and pharmaceutical necessities. It does not classify legally controlled exports, patented drugs, specific APIs or tariff liability.",
        table(("Measure","Result"),[
            ("All FDA source records scanned",f"{m['sourceRowCount']:,}"),
            ("Selected FDA-industry product-line records",f"{total:,}"),
            ("Distinct reported origin countries or territories",f"{a['distinctOriginCountries']:,}"),
            ("Distinct manufacturer FEIs",f"{a['distinctManufacturerFeis']:,}"),
            ("Industry 54 source rows excluded pending program-level classification",f"{m['industry54ExcludedRows']:,}"),
            ("Record-level sample published for exploration",f"{m['publishedRows']:,}"),
            ("Fully verified weekly source files",f"{len(m['sourceFiles'])} / 4"),
        ]),
        "## Reported origin countries\n\nCounts represent FDA lines in the selected industry-code cohort. "
        "This is not a breakdown of imports by value or quantity; U.S.-origin FDA lines may appear.",
        table(("FDA-reported origin","FDA lines","Share of selected cohort"),country_rows),
        "## FDA commodity categories\n\nThese are **broad FDA industry groups**, not CAS-identified materials. "
        "Pharmaceutical necessities may include non-drug articles.",
        table(("FDA category","FDA lines","Share of selected cohort"),cat_rows),
        "## FDA action types\n\nFDA may-proceed, release, refusal and hold are FDA processing events; "
        "they are **not CBP tariff decisions**, customs clearance rates, or a causal finding about supplier quality.",
        table(("FDA action category","FDA lines","Share of selected cohort"),disposition_rows),
        "## Source week distribution\n\nSource-file weeks cross month boundaries. "
        f"Among the selected-industry records with an action date, the observed date span is {days[0] if days else 'unknown'} to {days[-1] if days else 'unknown'}. "
        "Do not interpret these weekly counts as arrival-month import volume.",
        table(("Source file week","FDA lines","Share"),weekly_rows),
        "## Most frequent reported manufacturers\n\nReported names and FEIs are unnormalized FDA source identities; "
        "these are **not** ultimate-parent company rollups. This ranking reflects line frequency, not import value.",
        table(("Manufacturer as reported","FEI","Reported manufacturer country","FDA lines"),mfr_rows),
        "## Most frequent FDA product codes\n\nThese classifications are **not HTSUS tariff codes** and do not establish API, CAS or patent status.",
        table(("FDA code","Reported product description","FDA lines"),product_rows),
        "## Source audit and reproducibility\n\nThe monthly ZIP was indexed through the FDA public shipment manifest. "
        "Each complete weekly compressed member was fetched and validated using ZIP CRC32, uncompressed size, and compressed/uncompressed SHA-256 digests. "
        "The per-week selected-cohort counts sum to the published month aggregate.",
        table(("Source member","All FDA lines","Selected industry lines","Integrity","Compressed SHA-256 prefix"),source_rows),
        "Official source: https://datadashboard.fda.gov/content/sdata/Shipment-Details-2026-10.zip\n\n"
        "Manifest: https://datadashboard.fda.gov/content/sdata/shipment-data.json\n\n"
        "Dataset and full member digests: [data/fda_imports.json](../data/fda_imports.json)",
        "## U.S. Section 232 tariff context\n\n"
        "Proclamation 11020 (April 2, 2026) and its September 2026 Commerce/CBP implementation notices cover specified patented pharmaceuticals, "
        "related active pharmaceutical ingredients and key starting materials, subject to multiple product, company, country and use-based conditions. "
        "The FDA import database does not contain sufficient customs information to assign a covered HTSUS heading or a legally valid rate.\n\n"
        "- [Proclamation 11020, Federal Register](https://www.govinfo.gov/content/pkg/FR-2026-04-09/html/2026-06956.htm)\n"
        "- [September 23, 2026 Commerce implementing guidance](https://www.govinfo.gov/content/pkg/FR-2026-09-23/html/2026-19498.htm)\n"
        "- [September 28, 2026 CBP customs guidance](https://content.govdelivery.com/accounts/USDHSCBP/bulletins/42cf077)",
        "## Pharm3r opportunity and next data joins\n\n"
        "The observed manufacturer FEIs and FDA product codes can be linked to Pharm3r facility, company and pharmaceutical product intelligence, "
        "subject to entity-resolution and regulatory evidence validation. A credible assessment of the partner's **600+ materials across 49 countries** "
        "requires the actual material inventory, CAS/UNII identifiers, manufacturer/supplier linkage, the origin-to-destination flow matrix, "
        "verified HTSUS classification, applicable export-control lists, customs transaction facts and exemption documentation.",
        "## Limitations\n\n"
        "- Complete **October FDA source archive**, not an exhaustive enumeration of customs entries or a count of all physical shipments in October.\n"
        "- Categories come from FDA product-code prefixes; industry 54 is excluded because drug status is ambiguous.\n"
        "- Counts and percentage shares are within the **89,155-line selected-industry cohort** and must not be generalized to all U.S. imports.\n"
        "- Individual explorer records are a 10,000-line stratified-by-week reservoir sample; percentage figures above use **full-cohort counts**, not that sample.\n"
        "- A may-proceed or refusal record does not establish final tariff treatment, legal export restrictions or an insurer's loss exposure.\n"
        "- This work is preliminary supply-chain intelligence, not a legal, customs, export-licensing or insurance underwriting determination.",
    ])
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(report+"\n",encoding="utf-8")
    print("REPORT_WRITTEN",args.output,args.output.stat().st_size)
    print("TOP_COUNTRIES",origins.most_common(12))
    print("FDA_ACTIONS",disps.most_common())
    print("CATEGORIES",cats.most_common())
    print("WEEKS",sorted(weeks.items()))


if __name__=="__main__":main()
