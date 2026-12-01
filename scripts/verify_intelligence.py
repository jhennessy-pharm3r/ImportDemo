#!/usr/bin/env python3
"""Integrity tests for full-cohort company and FDA product-code indexes."""
import collections,hashlib,json,pathlib

root=pathlib.Path(__file__).resolve().parents[1]
out=root/"data/intelligence"
fda=json.loads((root/"data/fda_imports.json").read_text(encoding="utf-8"))
manifest=json.loads((out/"manifest.json").read_text(encoding="utf-8"))
companies=json.loads((out/"companies.json").read_text(encoding="utf-8"))
products=json.loads((out/"products.json").read_text(encoding="utf-8"))
assert manifest["totalFDAProductLineRecords"]==fda["aggregate"]["fullCohortRows"]
assert manifest["uniqueFeis"]==fda["aggregate"]["distinctManufacturerFeis"]
assert len(companies)==manifest["companyEntities"] and len(products)==manifest["fdaProductCodes"]
assert sum(x["count"] for x in companies)==manifest["totalFDAProductLineRecords"]
assert sum(x["count"] for x in products)==manifest["totalFDAProductLineRecords"]
assert len({x["id"] for x in companies})==len(companies)
assert len({x["code"] for x in products})==len(products)
assert all(x["shard"]==hashlib.sha256(x["id"].encode()).hexdigest()[0] for x in companies)
assert all(x["shard"]==hashlib.sha256(x["code"].encode()).hexdigest()[0] for x in products)
for folder in ("company-links","product-links"):
    total=0;edges=0
    row_by_company=collections.Counter()
    row_by_product=collections.Counter()
    for hexchar in "0123456789abcdef":
        path=out/folder/(hexchar+".json")
        assert path.is_file(),str(path)
        records=json.loads(path.read_text(encoding="utf-8"))
        for r in records:
            assert len(r)==6 and isinstance(r[5],int) and r[5]>0
            key=r[0] if folder=="company-links" else r[1]
            assert hashlib.sha256(key.encode()).hexdigest()[0]==hexchar
            total+=r[5];edges+=1
            row_by_company[r[0]]+=r[5];row_by_product[r[1]]+=r[5]
    assert total==manifest["totalFDAProductLineRecords"],f"{folder}: {total}"
    assert edges==manifest["observedCompanyProductOriginDispositionWeekGroups"],f"{folder}: {edges}"
    assert row_by_company==collections.Counter({c["id"]:c["count"] for c in companies})
    assert row_by_product==collections.Counter({p["code"]:p["count"] for p in products})
carefusion=[x for x in companies if x["fei"]=="3004932373"]
assert len(carefusion)==1 and carefusion[0]["count"]==19579
code=[x for x in products if x["code"]=="62HBK99"]
assert len(code)==1 and code[0]["count"]==10938
labels=json.loads((root/"data/marketed_product_examples.json").read_text(encoding="utf-8"))
assert labels["source"].startswith("U.S. National Library")
known_ids={c["id"] for c in companies}
known_codes={p["code"] for p in products}
for record in labels["records"]:
    assert record["companyId"] in known_ids
    assert record["fdaCodeHint"] in known_codes
    assert record["productNdc"] and record["ingredients"]
    assert record["url"].startswith("https://dailymed.nlm.nih.gov/")
    assert record["companyMatch"] and any(w in record["companyMatch"].lower() for w in ("not", "neither", "unverified"))
assert any(r["productNdc"]=="65174-880" and r["application"]=="NDA021305" for r in labels["records"])
print("PASS: company/product indexes, 32 shards, all source intersections, no sample-derived edges")
print("COMPANY_PRODUCT_VERIFIED",json.dumps({k:manifest[k] for k in ("totalFDAProductLineRecords","uniqueFeis","companyEntities","fdaProductCodes","observedCompanyProductOriginDispositionWeekGroups")}))
