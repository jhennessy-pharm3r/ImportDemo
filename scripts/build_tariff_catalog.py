#!/usr/bin/env python3
"""Generate detailed, dated U.S. pharmaceutical Section 232 tariff reference.

- Verified 149 amended Annex I 10-digit HTSUS entries, USITC Rev 23.
- Include exact official description, tariff chapter, 6-digit HS prefix,
  Column 1 general/special and Column 2 *reference text* where available.
- Combine with complete FDA geographic observations for jurisdiction-only
  scenarios (NOT classified shipments, customs origin or duty estimates).
- Extract and verify the official Commerce specialty-jurisdiction statement.
"""
from __future__ import annotations
import collections,datetime as dt,hashlib,json,pathlib,re,urllib.request

ROOT=pathlib.Path(__file__).resolve().parents[1]
TARIFF=ROOT/"data/tariff_reference.json"
USITC="https://www.usitc.gov/sites/default/files/tata/hts/hts_2026_revision_23_json.json"
COMMERCE="https://www.govinfo.gov/content/pkg/FR-2026-09-23/html/2026-19498.htm"
CBP="https://content.govdelivery.com/accounts/USDHSCBP/bulletins/42cf077"

def request(url,limit=30000000):
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (Pharm3r ImportDemo official 2026 source verification)","Accept":"application/json,text/html,*/*"})
    with urllib.request.urlopen(req,timeout=110) as r:
        if r.status!=200:raise ValueError("Official source HTTP "+str(r.status))
        raw=r.read(limit+1)
        if len(raw)>limit:raise ValueError("Unexpected source size")
        return raw
def normhts(value):
    digits=re.sub(r"\D","",str(value or ""))
    return digits[:4]+"."+digits[4:6]+"."+digits[6:] if len(digits)==10 else ""
def getrow(row,key):
    val=row.get(key)
    if val is None:return None
    if isinstance(val,str):return val.strip() or None
    if isinstance(val,list):return ", ".join(str(x) for x in val) or None
    if isinstance(val,dict):return val
    return str(val)[:150]
def readjson(path):return json.loads(path.read_text(encoding="utf-8"))
def name(iso):
    names={"US":"United States","GB":"United Kingdom","IN":"India","CN":"China","CA":"Canada",
      "DE":"Germany","IE":"Ireland","JP":"Japan","KR":"South Korea","CH":"Switzerland",
      "LI":"Liechtenstein","TW":"Taiwan"}
    return names.get(iso,iso)
def policy(iso,reference):
    groups=reference["countryGroups"]
    if iso=="US":band="U.S.-reported origin — customs origin review required"
    elif iso in groups["unitedKingdom"]:band="UK — conditional 0% additional Section 232"
    elif iso in groups["fifteenPercentCombined"]:band="Qualified origin — conditional 15% combined Column 1 + Section 232"
    elif not iso or iso=="Unknown":band="No country-of-origin evidence"
    else:band="Other origin — conditional standard patented-article rule"
    return {"band":band,
            "fifteenPercentJurisdiction":iso in groups["fifteenPercentCombined"],
            "specialtyEligibleJurisdiction":iso in groups["specialtyEligibleJurisdictions"],
            "unitedKingdom":iso in groups["unitedKingdom"],
            "scopeCaveat":"Country only. These rules do not establish FDA product code→HTSUS or shipment duty."}

def main():
    reference=readjson(TARIFF)
    codes=reference["annexI_codes"]
    if len(codes)!=149 or len(set(codes))!=149:raise ValueError("Expected amended official 149-code Annex I list")
    htsraw=request(USITC)
    decoded=json.loads(htsraw.decode("utf-8-sig"))
    rows=decoded if isinstance(decoded,list) else next((v for v in decoded.values() if isinstance(v,list)),[])
    if not rows:raise ValueError("Official USITC HTS rows missing")
    seen={}
    for row in rows:
        if not isinstance(row,dict):continue
        key=normhts(row.get("htsno") or row.get("htsNo") or row.get("HTS Number"))
        if key and key in codes:
            if key in seen:raise ValueError("Duplicate exact HTS line "+key)
            seen[key]=row
    if set(seen)!=set(codes):raise ValueError("Official Rev23 HTS mismatch "+str(set(codes)-set(seen)))
    catalog=[]
    for code in codes:
        row=seen[code]
        description=getrow(row,"description") or getrow(row,"Description")
        if not description:raise ValueError("Missing official HTS description "+code)
        duty={"column1General":getrow(row,"general"),
              "column1Special":getrow(row,"special"),
              "column2":getrow(row,"other"),
              "unit":getrow(row,"unit")}
        # The USITC non-Chapter 99 duty columns are nomenclature/reference
        # values, NOT actual rates applicable after all supplementary tariffs.
        catalog.append({"htsus":code,"description":description,
           "chapter":code[:2],"hs6":code[:7],"hts8":code[:10],
           "heading":code[:4],"tariffColumns":duty,
           "source":"U.S. International Trade Commission, 2026 Revision 23, 2026-11-10",
           "section232Scope":"Listed in Commerce amended Annex I, 2026-09-23",
           "notMaterialIdentifier":True})
    official_commerce=request(COMMERCE)
    official_cbp=request(CBP)
    text=official_commerce.decode("utf-8","replace")
    for expected in ("nuclear medicines","animal health","antibody drug conjugates","fertility drugs"):
        if expected not in text.lower():raise ValueError("Commerce source does not contain specialty type "+expected)
    categories=[
      {"id":"orphan","name":"Drugs where all approved indications are orphan-designated"},
      {"id":"nuclear","name":"Nuclear medicines"},
      {"id":"plasma","name":"Plasma-derived therapies"},
      {"id":"fertility","name":"Fertility drugs"},
      {"id":"cell","name":"Cell therapies"},
      {"id":"gene","name":"Gene therapies"},
      {"id":"adc","name":"Antibody-drug conjugates"},
      {"id":"cbrn","name":"Chemical, biological, radiological and nuclear countermeasures"},
      {"id":"animal","name":"Animal health products"}]
    requests=[
      {"key":"legalName","label":"Applicant legal entity, address and authorized contact"},
      {"key":"htsus","label":"Ten-digit HTSUS classification, if possible"},
      {"key":"product","label":"Product name/brand or IND number and active ingredient(s)"},
      {"key":"category","label":"Specialty category and rationale"},
      {"key":"origin","label":"Country of origin and country of export, separately"},
      {"key":"importer","label":"Importer(s) of record, name and IOR number"},
      {"key":"manufacturer","label":"Actual manufacturer name and address"},
      {"key":"healthNeed","label":"Urgent U.S. health need rationale: alternatives, U.S. patient population and availability"}]
    history=readjson(ROOT/"data/history/overview.json")
    if not history.get("crossfilterReady") or len(history["archivePeriods"])!=3:raise ValueError("Verified FDA three-source-period data missing")
    observed=[]
    allcount=0;classes=collections.Counter();specialty=collections.Counter()
    for c in history["countries"]:
        iso=c["code"];n=c["total"];allcount+=n
        group=policy(iso,reference)
        classes[group["band"]]+=n
        specialty["jurisdiction on eligibility list" if group["specialtyEligibleJurisdiction"] else "jurisdiction not on eligibility list"]+=n
        observed.append({"code":iso,"countryName":name(iso),"observedFdaProductLineRows":n,
          "byArchivePeriod":c["counts"],**group})
    if allcount!=291602:raise ValueError("Global 2026 FDA selected source counts do not reconcile")
    # Do not sum jurisdiction groups with specialty eligibility—they overlap.
    dataset={"schemaVersion":"1.0","generatedAt":dt.datetime.now(dt.timezone.utc).isoformat(),
        "regulatoryScope":"U.S. pharmaceutical Section 232 (HTSUS Chapter 99 / 9903.04.60–9903.04.70)",
        "htsRevision":"2026 Revision 23","htsPublished":"2026-11-10",
        "sourceProvenance":{"usitc":{"url":USITC,"sha256":hashlib.sha256(htsraw).hexdigest()},
            "commerce":{"url":COMMERCE,"sha256":hashlib.sha256(official_commerce).hexdigest()},
            "cbp":{"url":CBP,"sha256":hashlib.sha256(official_cbp).hexdigest()}},
        "coverage":{"amendedAnnexICodeCount":len(catalog),
            "chapter29Codes":sum(c["chapter"]=="29" for c in catalog),
            "chapter30Codes":sum(c["chapter"]=="30" for c in catalog),
            "specialtyEligibleJurisdictions":len(reference["countryGroups"]["specialtyEligibleJurisdictions"]),
            "preferentialCombinedFifteenPercentJurisdictions":len(reference["countryGroups"]["fifteenPercentCombined"]),
            "fdaSourceArchivePeriods":[p["period"] for p in history["archivePeriods"]],
            "fdaSourceProductLineRows":allcount,
            "observedFdaOriginCountries":len(observed)},
        "specialtyProducts":categories,
        "urgentHealthNeedApplicationFields":requests,
        "rules":[{"id":r["chapter99"],"conditionalRate":r["conditionalRate"],"condition":r["condition"]}
                 for r in reference["rules"]],
        "effectiveDates":[
            {"date":"2026-04-02","event":"Presidential Proclamation 11020 issued"},
            {"date":"2026-07-31","event":"Pharmaceutical Section 232 duty for specifically listed Annex III companies; other companies' goods reported under transitional Chapter 99 classification"},
            {"date":"2026-09-23","event":"Commerce specialty-drug and technical correction notice published"},
            {"date":"2026-09-29","event":"General pharmaceutical Section 232 implementation for other companies; transitional 9903.04.61 no longer in effect"},
            {"date":"2029-01-20","event":"Specified 9903.04.65 MFN/onshoring exception expiry"},
            {"date":"2030-04-02","event":"Specified onshoring-plan 9903.04.64 rate increase"}],
        "classificationCatalogue":catalog,
        "observedCountryContext":observed,
        "countryGroupCounts":dict(classes),
        "specialtyCountryCounts":dict(specialty),
        "interpretationRules":[
            "HTSUS Chapter 29/30 classifications are customs nomenclature, not ingredient CAS, UNII, FDA product codes or NDC.",
            "Country groups use FDA-reported origin, NOT customs-law country-of-origin evidence.",
            "No FDA import line was linked to a 10-digit HTSUS code; no row has been assigned any Section 232 rate.",
            "Column 1 duty text from the USITC schedule is separate from additional Section 232 measures and cannot be added without entry-level classification and rule analysis.",
            "15% and 100% Section 232 treatments are stated as combined Column 1 plus Section 232; 0% additional Section 232 does NOT mean no ordinary duty or other tariffs.",
            "Specialty eligible *jurisdiction* is not a product exemption; product category and agreement/urgent-health approval require proof.",
            "FDA source periods are public ZIP archive months, not U.S. customs entry dates or shipment values."
        ]}
    out=ROOT/"data/tariff_catalog.json"
    out.write_text(json.dumps(dataset,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    print("OFFICIAL_TARIFF_DETAIL_RESULT",json.dumps({
      "scope":dataset["regulatoryScope"],"coverage":dataset["coverage"],
      "countryGroupCounts":dataset["countryGroupCounts"],
      "sourceHashes":{k:v["sha256"] for k,v in dataset["sourceProvenance"].items()},
      "codesWithGeneralRate":sum(bool(c["tariffColumns"]["column1General"]) for c in catalog),
      "rowsWithUnits":sum(bool(c["tariffColumns"]["unit"]) for c in catalog)},indent=2),flush=True)
if __name__=="__main__":main()
