#!/usr/bin/env python3
"""Retrieve official 2026 pharmaceutical Section 232 HTS reference data.

Sources:
- BIS/Commerce 91 FR 60360 (2026-09-23), Annex I amended HTS codes.
- USITC 2026 HTS Revision 23 (2026-11-10), current tariff nomenclature.
- CBP CSMS 70054007 (2026-09-28), Chapter 99 implementation.

This is a classification LOOKUP and conditional guidance registry, NOT a
material-to-HTS crosswalk and NOT a CBP duty assessment.
"""
from __future__ import annotations
import argparse,datetime as dt,hashlib,html.parser,json,pathlib,re,urllib.request

COMMERCE="https://www.govinfo.gov/content/pkg/FR-2026-09-23/html/2026-19498.htm"
USITC="https://www.usitc.gov/sites/default/files/tata/hts/hts_2026_revision_23_json.json"
USITC_REVISION="https://www.usitc.gov/2026_hts_revision_23"
CBP="https://content.govdelivery.com/accounts/USDHSCBP/bulletins/42cf077"
WHITEHOUSE="https://www.whitehouse.gov/presidential-actions/2026/04/adjusting-imports-of-pharmaceuticals-and-pharmaceutical-ingredients-into-the-united-states/"
SOURCE_DATE="2026-12-01"

EU="AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split()
TIER_15=EU+["JP","KR","CH","LI"]
SPECIAL=EU+"AR BD KH EC SV GT IN ID JP JO MY MK KR CH LI TW TH GB VN".split()

def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (Pharm3r ImportDemo official-reference integrity check)","Accept":"text/html,application/json,*/*"})
    with urllib.request.urlopen(req,timeout=90) as r:
        if r.status!=200:raise RuntimeError("Source HTTP "+str(r.status))
        return r.read(30_000_000)

class TextExtractor(html.parser.HTMLParser):
    def __init__(self):super().__init__();self.fragments=[]
    def handle_data(self,data):self.fragments.append(data)
    def text(self):return " ".join(self.fragments)

def parse_codes(body):
    doc=TextExtractor();doc.feed(body.decode("utf-8","replace"))
    text=doc.text()
    start=text.find("2918.99.3000")
    stop=text.find("3004.90.9276",start)
    if start<0 or stop<start:raise ValueError("Official 2026 Annex I markers missing")
    raw=text[start:stop+len("3004.90.9276")]
    codes=re.findall(r"(?<!\d)((?:29|30)\d{2}\.\d{2}\.\d{4})(?!\d)",raw)
    if len(codes)!=len(set(codes)):raise ValueError("Duplicated HTS codes in Annex I source")
    if not 125<=len(codes)<=190:raise ValueError(f"Unexpected Annex I scope {len(codes)}")
    for x in ("2918.99.3000","3002.13.0010","3004.90.9276"):
        if x not in codes:raise ValueError("Expected exact official item missing "+x)
    return sorted(set(codes))

def hts_description(rows,code):
    target=code.replace(".","")
    # Some USITC rows are 8-digit classification parent headings.
    out=[]
    for r in rows:
        raw=str(r.get("htsno","") or r.get("htsNo","") or r.get("HTS Number","") or "").strip()
        if raw.replace(".","").replace(" ","")==target:
            description=r.get("description","") or r.get("Description","") or ""
            if description:out.append(str(description).strip())
    return out[0] if out else ""

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=pathlib.Path,default=pathlib.Path("data/tariff_reference.json"))
    a=p.parse_args()
    original=fetch(COMMERCE)
    codes=parse_codes(original)
    rev_error=None;revision_codes=set();descriptions={}
    revision_source_sha=None;revision_checked=False
    try:
        rev=fetch(USITC)
        revision_source_sha=hashlib.sha256(rev).hexdigest()
        decoded=json.loads(rev.decode("utf-8-sig"))
        if isinstance(decoded,list):rows=decoded
        elif isinstance(decoded,dict):
            rows=next((v for v in decoded.values() if isinstance(v,list)),[])
        else:rows=[]
        if not rows or not isinstance(rows[0],dict):
            raise ValueError("Unable to locate USITC tariff row list")
        print("USITC_JSON_SAMPLE",json.dumps({"rootType":type(decoded).__name__,"rootKeys":list(decoded.keys())[:15] if isinstance(decoded,dict) else [],"rowCount":len(rows),"firstRows":rows[:3]},ensure_ascii=False)[:4000],flush=True)
        for r in rows:
            x=str(r.get("htsno","") or r.get("htsNo","") or r.get("HTS Number","") or "").strip()
            if re.fullmatch(r"\d{4}\.\d{2}\.\d{4}",x):
                revision_codes.add(x)
        if not revision_codes:raise ValueError("USITC revision JSON lacks 10-digit rows")
        for code in codes:
            des=hts_description(rows,code)
            if des:descriptions[code]=des
        revision_checked=True
    except Exception as e:
        rev_error=str(type(e).__name__)+": "+str(e)
    reference={
        "schemaVersion":"1.0",
        "verifiedAsOf":SOURCE_DATE,
        "legalScope":"U.S. pharmaceutical Section 232 — selected 10-digit HTSUS from Annex I updated 2026-09-23",
        "legalEffectiveDate":"2026-09-29",
        "annexIIIEffectiveDate":"2026-07-31",
        "annexI_codes":codes,
        "annexI_count":len(codes),
        "annexI_source_sha256":hashlib.sha256(original).hexdigest(),
        "htsRevision":"2026 Revision 23",
        "htsRevisionPublished":"2026-11-10",
        "htsRevisionLookupAvailable":revision_checked,
        "htsRevisionSourceSha256":revision_source_sha,
        "htsDescriptions":descriptions,
        "htsListedInRevision23Count":sum(c in revision_codes for c in codes) if revision_checked else None,
        "htsSourceError":rev_error,
        "sources":[
            {"name":"U.S. Department of Commerce / BIS — Federal Register 91 FR 60360","url":COMMERCE,"published":"2026-09-23","role":"Exact amended Annex I code set and defined exemptions"},
            {"name":"CBP CSMS 70054007","url":CBP,"published":"2026-09-28","role":"Chapter 99 headings, rates, conditions and entry instructions"},
            {"name":"USITC HTS Revision 23","url":USITC_REVISION,"published":"2026-11-10","role":"Latest published HTS nomenclature (not a replacement for 91 FR 60360)"},
            {"name":"White House Proclamation 11020","url":WHITEHOUSE,"published":"2026-04-02","role":"Legal authority and effective dates"}],
        "countryGroups":{
            "fifteenPercentCombined":sorted(set(TIER_15)),
            "specialtyEligibleJurisdictions":sorted(set(SPECIAL)),
            "unitedKingdom":["GB"]},
        "rules":[
            {"chapter99":"9903.04.60","conditionalRate":"100% combined Column 1 and Section 232","condition":"Covered patented pharmaceutical or associated API/KSM; no lower applicable heading"},
            {"chapter99":"9903.04.62","conditionalRate":"15% combined Column 1 and Section 232","condition":"Qualifying product of EU, Japan, South Korea, Switzerland, or Liechtenstein"},
            {"chapter99":"9903.04.63","conditionalRate":"0% additional Section 232","condition":"Qualifying product of United Kingdom"},
            {"chapter99":"9903.04.64","conditionalRate":"20% additional Section 232 until 2030-04-02, conditional","condition":"Commerce-approved qualifying company onshoring plan"},
            {"chapter99":"9903.04.65","conditionalRate":"0% additional Section 232 until 2029-01-20, conditional","condition":"Qualifying company onshoring plan plus MFN pricing agreement"},
            {"chapter99":"9903.04.66","conditionalRate":"0% additional Section 232, conditional","condition":"Specific specialty product and eligible jurisdiction or urgent U.S. health need approval"},
            {"chapter99":"9903.04.67","conditionalRate":"0% additional Section 232, conditional","condition":"Generic or biosimilar products and associated qualifying ingredients"},
            {"chapter99":"9903.04.68","conditionalRate":"0% additional Section 232, conditional","condition":"Applicable U.S.-origin pharmaceutical product with API packaged in dosage form"},
            {"chapter99":"9903.04.69","conditionalRate":"0% additional Section 232, conditional","condition":"Listed HTS code but neither defined patented nor generic pharmaceutical article"},
            {"chapter99":"9903.04.70","conditionalRate":"0% additional Section 232, conditional","condition":"Solely clinical trial, R&D or other noncommercial use"}],
        "limitations":[
            "FDA product codes are not customs HTSUS codes, so the import records cannot be assigned tariffs automatically.",
            "Annex I classification match alone does not establish patent status, intent, company agreements or liability.",
            "Chapter 99 preferential categories require specific evidence; national origin alone does not qualify a product for specialty relief.",
            "Combined rates and additional Section 232 rates are not interchangeable and other applicable duties are excluded.",
            "Company-specific exceptions, trade agreements and urgent-health approvals cannot be inferred from public manufacturer name."
        ],
    }
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(reference,indent=2,ensure_ascii=False),encoding="utf-8")
    print("TARIFF_SOURCE_RESULT",json.dumps({
      "annexI_codes":len(codes),"officialHtmlSha256":reference["annexI_source_sha256"],
      "usitcRevision23Downloaded":revision_checked,"usitcRowsMatchingScope":reference["htsListedInRevision23Count"],
      "descriptionCoverage":len(descriptions),"usitcError":rev_error,
      "output":str(a.output)
    },indent=2),flush=True)

if __name__=="__main__":main()
