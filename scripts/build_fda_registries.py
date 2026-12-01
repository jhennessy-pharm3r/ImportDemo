#!/usr/bin/env python3
"""Download and independently normalize complete official openFDA drug registries.

Matches FDA importer FEI directory company *names* to NDC *labeler names*
only when normalized legal names are exact and unambiguous. This is a
cross-source name relationship, not a verified FEI↔NDC, factory or physical
shipment relationship. Exact NDC application numbers may be joined to
official Drugs@FDA approvals and Orange Book application metadata.
"""
from __future__ import annotations
import collections, datetime as dt, hashlib, io, json, pathlib, re, tempfile, urllib.request, zipfile
from contextlib import closing

ROOT=pathlib.Path(__file__).resolve().parents[1]
OUTPUT=ROOT/"data/registries"
DOWNLOAD_MANIFEST="https://api.fda.gov/download.json"
ENDPOINTS=("ndc","drugsfda","orangebook","enforcement")
UA="Pharm3r ImportDemo 2026 official FDA source registry build"

def open_url(url):
    req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":"application/json,*/*"})
    return urllib.request.urlopen(req,timeout=150)
def normal(name):
    return " ".join(re.findall(r"[A-Z0-9]+",str(name or "").upper())).strip()
def app_id(value):
    val=normal(value).replace(" ","")
    found=re.match(r"^(NDA|ANDA|BLA)(\d{1,7})$",val)
    if found:return found[1]+found[2].zfill(6)
    return val if len(val)>3 else ""
def trim(value,maxlen=160):
    if isinstance(value,(str,int,float)):
        return str(value).strip()[:maxlen]
    return ""
def download_json(url,expected_records):
    if not url.startswith("https://download.open.fda.gov/"):raise ValueError("Not official download distribution")
    checksum=hashlib.sha256()
    with tempfile.TemporaryFile() as tmp:
        with closing(open_url(url)) as r:
            if r.status!=200:raise ValueError("Official download failed "+str(r.status))
            while True:
                block=r.read(1<<20)
                if not block:break
                checksum.update(block)
                tmp.write(block)
        tmp.seek(0)
        with zipfile.ZipFile(tmp) as archive:
            if len(archive.infolist())!=1:raise ValueError("Expected one canonical FDA JSON member")
            entry=archive.infolist()[0]
            if entry.file_size>650000000:raise ValueError("Unexpected JSON member size")
            damaged=archive.testzip()
            if damaged:raise ValueError("FDA official ZIP CRC failure "+damaged)
            raw=archive.read(entry)
    source=json.loads(raw)
    if not isinstance(source.get("results"),list):raise ValueError("No FDA result list")
    records=source["results"]
    if expected_records is not None and len(records)!=expected_records:
        raise ValueError("FDA download count not matching official manifest "+str(len(records))+" != "+str(expected_records))
    return records,{"url":url,"zipSHA256":checksum.hexdigest(),"jsonMemberName":entry.filename,
         "uncompressedBytes":entry.file_size,"zipCRC32":format(entry.CRC,"08x"),"records":len(records),
         "meta":source.get("meta",{})}

def main():
    OUTPUT.mkdir(parents=True,exist_ok=True)
    with closing(open_url(DOWNLOAD_MANIFEST)) as r:
        raw=r.read(3000000)
        if r.status!=200:raise ValueError("Official openFDA downloads manifest unreachable")
    directory=json.loads(raw)
    specs={}
    for kind in ENDPOINTS:
        data=directory["results"]["drug"][kind]
        if len(data.get("partitions",[]))!=1:raise ValueError("Complete FDA source has multiple partitions "+kind)
        specs[kind]={"exportDate":data.get("export_date"),
          "reportedTotal":data.get("total_records"),
          "partition":data["partitions"][0]}
    companies=json.loads((ROOT/"data/history/master_companies.json").read_text(encoding="utf-8"))
    if len(companies)<18000:raise ValueError("Verified three-month company directory unavailable")
    byname=collections.defaultdict(set)
    for company in companies:
        cid=company["id"]
        aliases=[company["name"]]+[x.get("name") for x in company.get("alternateReportedNames",[])]
        for name in aliases:
            key=normal(name)
            if len(key)>=3 and key!="UNKNOWN" and key!="NOT REPORTED":byname[key].add(cid)
    source_index={}
    data={}
    for kind,info in specs.items():
        part=info["partition"]
        print("OPENFDA_SOURCE_DOWNLOAD",kind,part["file"],flush=True)
        result,origin=download_json(part["file"],int(info["reportedTotal"]))
        origin["exportDate"]=info["exportDate"]
        source_index[kind]=origin
        data[kind]=result
        print("OPENFDA_SOURCE_VALIDATED",kind,len(result),origin["zipSHA256"],flush=True)

    drugapp={}
    for row in data["drugsfda"]:
        key=app_id(row.get("application_number"))
        if not key:continue
        products=[]
        for p in (row.get("products") or [])[:40]:
            products.append({"productNumber":trim(p.get("product_number"),20),
             "brandName":trim(p.get("brand_name")),
             "activeIngredients":[{"name":trim(z.get("name"),120),"strength":trim(z.get("strength"),80)} for z in (p.get("active_ingredients") or [])[:12] if isinstance(z,dict)],
             "dosageForm":trim(p.get("dosage_form"),90),
             "route":trim(p.get("route"),90),"marketingStatus":trim(p.get("marketing_status"),80),
             "referenceDrug":trim(p.get("reference_drug"),16)})
        drugapp[key]={"application":key,"sponsorName":trim(row.get("sponsor_name")),
            "products":products,
            "submissionCount":len(row.get("submissions") or [])}
    orange=collections.defaultdict(list)
    orange_products_with_application=0
    orange_product_rows=0
    for row in data["orangebook"]:
        # openFDA Orange Book is keyed by a product record that contains a
        # nested "products" array. A top-level application_number is not
        # part of the actual 2026 dataset schema.
        for item in (row.get("products") or []):
            if not isinstance(item,dict):continue
            orange_product_rows+=1
            number=trim(item.get("application_number"),30)
            typ=trim(item.get("application_type"),20).upper()
            if number.isdigit() and typ in ("A","N"):
                key=("ANDA" if typ=="A" else "NDA")+number.zfill(6)
            else:key=app_id(number)
            if not key:continue
            orange_products_with_application+=1
            patents=row.get("patents") or []
            exclusivities=row.get("exclusivity") or []
            entry={"application":key,
              "productNumber":trim(row.get("product_number") or item.get("product_number"),20),
              "ingredient":trim(item.get("ingredient"),200),
              "tradeName":trim(item.get("trade_name"),150),
              "applicant":trim(item.get("applicant") or item.get("applicant_full_name"),200),
              "therapeuticEquivalenceCodes":[trim(v,30) for v in (item.get("therapeutic_equivalence_codes") or [])[:12]],
              "referenceListedDrug":trim(item.get("reference_listed_drug") or item.get("rld"),16),
              "referenceStandard":trim(item.get("reference_standard") or item.get("rs"),16),
              "approvalDate":trim(row.get("approval_date"),35),
              "listedPatentRowCount":len(patents),
              "listedExclusivityRowCount":len(exclusivities),
              "source":"Official FDA Orange Book product record (nested application number)"}
            orange[key].append({k:v for k,v in entry.items() if v or isinstance(v,(int,list))})
    print("ORANGEBOOK_APPLICATION_PROBE",json.dumps({
      "sourceRows":len(data["orangebook"]),"nestedProducts":orange_product_rows,
      "productRowsWithApplication":orange_products_with_application,
      "distinctNdaAndaApplications":len(orange),
      "firstRowKeys":sorted(data["orangebook"][0].keys()) if data["orangebook"] else []}),flush=True)

    company_products=collections.defaultdict(list)
    product_rows={}
    status=collections.Counter()
    all_ndc=len(data["ndc"])
    all_named_labelers=set()
    seen_ids=set()
    for row in data["ndc"]:
        labeler=trim(row.get("labeler_name"),250)
        named=normal(labeler)
        if named:all_named_labelers.add(named)
        matched=byname.get(named,set())
        if not matched:continue
        if len(matched)!=1:
            status["ambiguous_labeler_name"]+=1
            continue
        cid=next(iter(matched))
        ndc=trim(row.get("product_ndc"),40)
        if not ndc or ndc in seen_ids:continue
        seen_ids.add(ndc)
        application=app_id(row.get("application_number"))
        active=[{"name":trim(x.get("name"),120),"strength":trim(x.get("strength"),100)}
                for x in (row.get("active_ingredients") or [])[:18] if isinstance(x,dict)]
        item={"productNdc":ndc,"brandName":trim(row.get("brand_name")),
           "genericName":trim(row.get("generic_name")),
           "labelerName":labeler,
           "matchedFdaImportCompanyId":cid,
           "evidence":"Exact normalized name between independently reported FDA manufacturer and FDA NDC labeler; not FEI-to-NDC or physical supplier verification",
           "dosageForm":trim(row.get("dosage_form"),110),
           "route":[trim(v) for v in (row.get("route") or [])[:8]],
           "productType":trim(row.get("product_type"),90),
           "marketingCategory":trim(row.get("marketing_category"),90),
           "marketingStart":trim(row.get("marketing_start_date"),20),
           "marketingEnd":trim(row.get("marketing_end_date"),20),
           "application":application,
           "activeIngredients":active,
           "splId":trim(row.get("spl_id"),64),
           "packaging":[trim(p.get("package_ndc"),50) for p in (row.get("packaging") or [])[:12] if isinstance(p,dict)],
           "ndcSource":"openFDA drug NDC Directory"}
        if application in drugapp:item["drugsFdaConfirmedApplication"]=True
        if application in orange:item["orangeBookApplicationListed"]=True
        product_rows[ndc]=item
        company_products[cid].append(ndc)
        status["matched_ndc_products"]+=1
    # Match FDA drug recall records by name to a UNIQUE FDA reported company
    # name. This does not attribute the recall to the exact FEI or to all NDCs.
    recalls=collections.defaultdict(list)
    all_recall_rows=0;matched_recall_rows=0
    for row in data["enforcement"]:
        all_recall_rows+=1
        key=normal(row.get("recalling_firm"))
        candidates=byname.get(key,set())
        if len(candidates)!=1:continue
        cid=next(iter(candidates));matched_recall_rows+=1
        entry={"recallNumber":trim(row.get("recall_number"),60),
          "recallingFirm":trim(row.get("recalling_firm"),160),
          "reason":trim(row.get("reason_for_recall"),350),
          "classification":trim(row.get("classification"),30),
          "eventId":trim(row.get("event_id"),45),
          "reportDate":trim(row.get("report_date"),20),
          "recallInitiationDate":trim(row.get("recall_initiation_date"),20),
          "status":trim(row.get("status"),60),
          "productDescription":trim(row.get("product_description"),240),
          "evidence":"Exact normalized FDA enforcement recalling-firm name matching an FDA-reported import manufacturer name; facility/product-level link not established"}
        recalls[cid].append(entry)
    for cid in recalls:recalls[cid].sort(key=lambda x:x.get("reportDate") or "",reverse=True)

    # Filter companion Drugs@FDA and Orange Book to applications actually
    # referenced by linked NDC products. No patent or biologic status inferred.
    used_apps={r.get("application") for r in product_rows.values() if r.get("application")}
    app_detail={k:drugapp[k] for k in used_apps if k in drugapp}
    orange_detail={k:orange[k][:40] for k in used_apps if k in orange}
    company_index={}
    for cid,ndcs in company_products.items():
        ingredients=collections.Counter()
        applications=collections.Counter()
        brands=collections.Counter()
        for ndc in ndcs:
            item=product_rows[ndc]
            if item["application"]:applications[item["application"]]+=1
            if item["brandName"]:brands[item["brandName"]]+=1
            for ing in item["activeIngredients"]:
                if ing["name"]:ingredients[ing["name"]]+=1
        company_index[cid]={"companyId":cid,"matchMethod":"Unique exact normalized FDA name across source systems",
          "labelerNdcs":sorted(ndcs),"ndcProductCount":len(ndcs),
          "applicationCounts":dict(applications.most_common(25)),
          "mostReportedBrands":[{"name":n,"count":v} for n,v in brands.most_common(12)],
          "mostReportedIngredients":[{"name":n,"count":v} for n,v in ingredients.most_common(20)],
          "recallReportCount":len(recalls.get(cid,[])),
          "recallReports":recalls.get(cid,[])[:20],
          "evidenceLimitations":"Company NDC listing and recall data are linked by legal NAME only; neither company FEI nor imported FDA product-line identity is joined."}
    # Some recall-only matches do not have NDC labeler matches.
    for cid,entries in recalls.items():
        if cid in company_index:continue
        company_index[cid]={"companyId":cid,"matchMethod":"Exact normalized FDA recall recalling_firm name only",
           "labelerNdcs":[],"ndcProductCount":0,"applicationCounts":{},
           "mostReportedBrands":[],"mostReportedIngredients":[],"recallReportCount":len(entries),
           "recallReports":entries[:20],
           "evidenceLimitations":"Recalling-firm name evidence alone; no shipment, NDC or FEI location linkage."}

    output={
      "meta":{"schemaVersion":"1","generatedAt":dt.datetime.now(dt.timezone.utc).isoformat(),
          "manifestUrl":DOWNLOAD_MANIFEST,
          "manifestSHA256":hashlib.sha256(raw).hexdigest(),
          "manifestAsOf":directory.get("meta",{}).get("last_updated"),
          "sources":source_index,
          "matchingMethod":"Exact normalized name, unique FDA import company identity; not FEI-to-NDC",
          "legalLimits":"NDC listing does not constitute product approval or proof of physical manufacture; Drugs@FDA application join exact; Orange Book rows are not product-specific patent determinations; recall name matches are not facility/product-specific"},
      "counts":{"ndcSourceRecords":all_ndc,"allNdcLabelers":len(all_named_labelers),
         "ndcProductNameMatched":len(product_rows),"companyNameMatched":len(company_products),
         "companyRecallNameMatched":len(recalls),"recallReportsNameMatched":matched_recall_rows,
         "recallSourceRecords":all_recall_rows,"approvalApplicationRecords":len(drugapp),
         "orangeBookSourceRecords":len(data["orangebook"]),"matchedNdcApplications":len(app_detail),
         "matchedOrangeBookApplications":len(orange_detail),"orangeBookDistinctApplications":len(orange),
         "ambiguousNdcLabelerMatches":status["ambiguous_labeler_name"]}}
    def write(name,obj):
        (OUTPUT/name).write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    write("manifest.json",output)
    write("companies.json",company_index)
    write("ndc_products.json",product_rows)
    write("drugsfda_applications.json",app_detail)
    write("orangebook_applications.json",orange_detail)
    # Export an independently searchable, compact marketed-product catalogue;
    # products are linked to import companies by exact *labeler name* only.
    ndc_index=[]
    shard_map={k:{} for k in "0123456789abcdef"}
    for cid,ndcs in company_products.items():
        shard=hashlib.sha256(cid.encode("utf-8")).hexdigest()[0]
        shard_map[shard][cid]=[product_rows[ndc] for ndc in sorted(ndcs)]
        for ndc in ndcs:
            row=product_rows[ndc]
            ndc_index.append({"productNdc":ndc,
              "brandName":row["brandName"],"genericName":row["genericName"],
              "labelerName":row["labelerName"],"companyId":cid,
              "application":row["application"],
              "marketingCategory":row["marketingCategory"],
              "dosageForm":row["dosageForm"],
              "ingredientNames":[x["name"] for x in row["activeIngredients"] if x["name"]],
              "drugsFdaConfirmedApplication":bool(row.get("drugsFdaConfirmedApplication")),
              "orangeBookApplicationListed":bool(row.get("orangeBookApplicationListed")),
              "companyShard":shard})
    ndc_index.sort(key=lambda x:(x["brandName"].lower(),x["genericName"].lower(),x["productNdc"]))
    write("ndc_index.json",ndc_index)
    OUTPUT.joinpath("company-products").mkdir(exist_ok=True)
    for shard,contents in shard_map.items():
        (OUTPUT/"company-products"/(shard+".json")).write_text(
          json.dumps(contents,separators=(",",":"),ensure_ascii=False),encoding="utf-8")
    assert len(ndc_index)==len(product_rows)
    assert sum(len(ndcs) for c in shard_map.values() for ndcs in c.values())==len(product_rows)
    print("FDA_REGISTRY_RESULT",json.dumps(output,indent=2),flush=True)
    assert all(x["ndcProductCount"]==len(x["labelerNdcs"]) for x in company_index.values())
    assert len(product_rows)==sum(x["ndcProductCount"] for x in company_index.values())
    assert len(product_rows)>150, "Unexpectedly few exact official NDC-to-import labeler-name matches"
if __name__=="__main__":main()
