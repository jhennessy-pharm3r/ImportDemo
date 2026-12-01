#!/usr/bin/env python3
"""Create self-hosted Natural Earth 110m country geometry and full FDA
origin × company × product counts. The geometry is public-domain Natural Earth.
Never infer an HTSUS, CAS, shipping route, supplier relationship, or duty
from FDA product code or reported country.
"""
import collections,datetime as dt,hashlib,json,pathlib,urllib.request
root=pathlib.Path(__file__).resolve().parents[1]
url="https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson"
request=urllib.request.Request(url,headers={"User-Agent":"Pharm3r Import Intelligence source audit"})
with urllib.request.urlopen(request,timeout=90) as r:
    raw=r.read(12_000_000)
    assert r.status==200
digest=hashlib.sha256(raw).hexdigest()
original=json.loads(raw)
features=[];lookup={}
for f in original["features"]:
    p=f["properties"]
    iso=p.get("ISO_A2") or p.get("WB_A2") or ""
    if len(iso)!=2 or not iso.isalpha():
        alt=p.get("WB_A2") or p.get("ISO_A2_EH") or ""
        iso=alt if len(alt)==2 and alt.isalpha() else ""
    if not iso:continue
    feature={"type":"Feature","properties":{
        "code":iso.upper(),"name":p.get("ADMIN") or p.get("NAME_EN") or p.get("NAME") or iso,
        "continent":p.get("CONTINENT") or "Other",
        "region":p.get("REGION_UN") or "Other",
        "subregion":p.get("SUBREGION") or "Other"
    },"geometry":f.get("geometry")}
    features.append(feature)
    lookup[iso.upper()]=feature["properties"]
if len(features)<160:raise RuntimeError("Natural Earth 110m country coverage unexpectedly small")
# Natural Earth 110m omits several important small jurisdictions. Supplement
# missing ISO2 countries from its larger 50m public-domain distribution.
url50="https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson"
with urllib.request.urlopen(urllib.request.Request(url50,headers={"User-Agent":"Pharm3r Import Intelligence source audit"}),timeout=90) as response:
    raw50=response.read(20000000)
    if response.status!=200:raise RuntimeError("Secondary map geometry unavailable")
digest50=hashlib.sha256(raw50).hexdigest()
for specimen in json.loads(raw50)["features"]:
    pp=specimen["properties"]
    label=str(pp.get("ADMIN") or pp.get("NAME_EN") or pp.get("NAME") or "").lower()
    if "taiwan" in label or "norway" in label or "svalbard" in label:
        print("SOURCE_GEO_COUNTRY_DEBUG",label,{k:pp.get(k) for k in ["ISO_A2","WB_A2","ISO_A2_EH","ADMIN","NAME","SOVEREIGNT","CONTINENT"]},flush=True)
supplemented=[]
for candidate in json.loads(raw50)["features"]:
    p=candidate["properties"]
    iso=p.get("ISO_A2") or ""
    if len(iso)!=2 or not iso.isalpha():
        iso=p.get("WB_A2") or p.get("ISO_A2_EH") or ""
    if len(iso)!=2 or not iso.isalpha() or iso.upper() in lookup:continue
    iso=iso.upper()
    feature={"type":"Feature","properties":{
        "code":iso,"name":p.get("ADMIN") or p.get("NAME_EN") or p.get("NAME") or iso,
        "continent":p.get("CONTINENT") or "Other",
        "region":p.get("REGION_UN") or "Other",
        "subregion":p.get("SUBREGION") or "Other",
        "geometrySource":"Natural Earth 1:50m supplement"
    },"geometry":candidate.get("geometry")}
    if not feature["geometry"]:continue
    features.append(feature)
    lookup[iso]=feature["properties"]
    supplemented.append(iso)

data=json.loads((root/"data/fda_imports.json").read_text(encoding="utf-8"))
sample_count=data["aggregate"]["fullCohortRows"]
companies=json.loads((root/"data/intelligence/companies.json").read_text(encoding="utf-8"))
products=json.loads((root/"data/intelligence/products.json").read_text(encoding="utf-8"))
cp={x["id"]:x for x in companies};pp={x["code"]:x for x in products}
countries=collections.defaultdict(lambda:{
    "rows":0,"companies":collections.Counter(),"products":collections.Counter(),
    "dispositions":collections.Counter(),"categories":collections.Counter()})
for ch in "0123456789abcdef":
    file=root/f"data/intelligence/company-links/{ch}.json"
    for cid,code,origin,disp,week,n in json.loads(file.read_text(encoding="utf-8")):
        c=countries[origin];c["rows"]+=n;c["companies"][cid]+=n;c["products"][code]+=n
        c["dispositions"][disp]+=n;c["categories"][pp[code]["category"]]+=n
assert sum(x["rows"] for x in countries.values())==sample_count
output={};unmapped=[]
for iso,c in sorted(countries.items()):
    country=lookup.get(iso)
    if country is None and c["rows"]>0:unmapped.append({"code":iso,"records":c["rows"]})
    output[iso]={
        "code":iso,"countryName":country["name"] if country else iso,
        "continent":country["continent"] if country else "Not mapped",
        "region":country["region"] if country else "Not mapped",
        "rows":c["rows"],"companyCount":len(c["companies"]),
        "productCodeCount":len(c["products"]),
        "dispositions":dict(c["dispositions"]),
        "categories":dict(c["categories"]),
        "companies":[[cid,n] for cid,n in c["companies"].most_common()],
        "products":[[code,n] for code,n in c["products"].most_common()]
    }
out=root/"data/geo";out.mkdir(parents=True,exist_ok=True)
geo={"type":"FeatureCollection","features":features,"metadata":{
    "source":url,"sourceSHA256":digest,"supplementUrl":url50,"supplementSHA256":digest50,
    "supplementedCountryCodes":sorted(supplemented),"downloadedAt":dt.datetime.now(dt.timezone.utc).isoformat(),
    "license":"Natural Earth public domain","boundaryModel":"Natural Earth 1:110m administrative boundaries, approximate; territorial disputes not resolved"
}}
(out/"countries_110m.geojson").write_text(json.dumps(geo,separators=(",",":"),ensure_ascii=False),encoding="utf-8")
audit={"source":"FDA October 2026 full verified selected-industry cohort",
    "sourceRows":sample_count,"countryCodes":len(output),
    "mappedCountryCodes":len(output)-len(unmapped),
    "unmappedCountries":unmapped,"countryRowsReconciled":sum(x["rows"] for x in output.values()),
    "method":"Direct original FEI×FDA-code×FDA-origin intersections, no inferred product identity",
    "tariffDisclaimer":"Country reference may indicate conditional Section 232 jurisdictions only. No HTS classification or applicability can be inferred."}
(out/"country_intelligence.json").write_text(json.dumps({"metadata":audit,"countries":output},separators=(",",":"),ensure_ascii=False),encoding="utf-8")
print("GEO_RESULT",json.dumps({"boundaryFeatures":len(features),"originalGeoSHA256":digest,**audit},indent=2),flush=True)
