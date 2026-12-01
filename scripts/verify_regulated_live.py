#!/usr/bin/env python3
"""Verify GitHub Pages serves byte-identical committed Regulated Materials assets.

Only public URLs are fetched. No tokens, credentials, secret data, or
browser bypass. This is a deployed-asset smoke test, not a visual browser QA.
"""
import datetime as dt
import hashlib
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

ROOT=pathlib.Path(__file__).resolve().parents[1]
WEB="https://jhennessy-pharm3r.github.io/ImportDemo/"
PATHS=[
  "index.html",
  "stago.html",
  "regulated-materials.html",
  "regulated-materials.js",
  "regulated-relationships.js",
  "regulated-materials.css",
  "data/stago/udi/catalogue.json",
  "data/stago/catalogues/product_master.json",
  "data/stago/historical/coverage.json",
  "data/stago/refusals/public_evidence.json",
  "data/regulated/source_registry.json",
  "data/regulated/stago_regulatory_site_evidence.json",
  "data/regulated/regulatory_rules.json",
  "data/regulated/source_expansion_status.json",
  "data/regulated/refusal_charge_reference.json",
  "data/regulated/hts_reference.json",
  "data/regulated/hts_normalized_history.json",
  "data/regulated/stago_catalogue_history.json",
  "data/regulated/stago_historical_fei_review.json",
  "data/regulated/stago_candidate_registry_review.json",
  "data/regulated/materials_reference.json",
  "data/regulated/stago_recent_fda_composition.json",
  "data/regulated/stago_fda_family_material_evidence.json",
  "data/regulated/stago_import_lines.json",
  "data/regulated/stago_import_audit.json",
  "data/regulated/stago_fda_code_crosswalk.json",
]
REPORT=ROOT/"reports/qa/regulated_live_smoke.json"
def sha(data):return hashlib.sha256(data).hexdigest()
def check_asset(path):
    local=ROOT/path
    original=local.read_bytes()
    localsha=sha(original)
    url=WEB+path
    request=urllib.request.Request(url+"?qa="+localsha[:12],
        headers={"User-Agent":"Pharm3r-ImportDemo-live-deployment-verification",
                 "Cache-Control":"no-cache","Accept":"*/*"})
    row={"path":path,"url":url,"local_sha256":localsha,"local_bytes":len(original),
         "remote_sha256":None,"remote_bytes":None,"http_status":None,
         "match":False}
    try:
        with urllib.request.urlopen(request,timeout=18) as response:
            chunk=response.read()
            row.update({"http_status":response.status,
                "remote_sha256":sha(chunk),"remote_bytes":len(chunk),
                "match":response.status==200 and sha(chunk)==localsha})
    except urllib.error.HTTPError as err:
        row.update({"http_status":err.code,"error":"HTTP "+str(err.code)})
    except (urllib.error.URLError,TimeoutError,OSError) as err:
        row.update({"error":type(err).__name__+": "+str(err)[:180]})
    return row
def main():
    for path in PATHS:
        assert (ROOT/path).is_file(),"Deployment expected input file missing: "+path
    attempts=[]
    result=None
    for count in range(1,7):
        start=dt.datetime.now(dt.timezone.utc).isoformat()
        checked=[check_asset(path) for path in PATHS]
        matched=sum(x["match"] for x in checked)
        print(f"PUBLIC_DEPLOYMENT_SMOKE attempt {count}: {matched}/{len(checked)} matched",flush=True)
        for x in checked:
            if not x["match"]:
                print("MISMATCH",x["path"],x.get("http_status"),x.get("error",""),flush=True)
        attempts.append({"attempt":count,"checked_at_utc":start,"matched":matched,
                         "total":len(checked)})
        result=checked
        if matched==len(PATHS):break
        if count<6:time.sleep(18)
    output={
      "status":"PASS" if all(x["match"] for x in result) else "FAIL",
      "checked_at_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
      "public_site":WEB,
      "check_type":"HTTP 200 and exact content SHA-256 comparison against checked-out main branch",
      "expected_asset_count":len(PATHS),"matching_asset_count":sum(x["match"] for x in result),
      "attempts":attempts,"assets":result,
      "limits":["A byte-identical production asset does not prove browser rendering or that historical imports are complete.",
                "No assumed zero response for inaccessible URLs.",
                "Automated source QA and real Playwright visual checks are separate release gates."]}
    REPORT.parent.mkdir(parents=True,exist_ok=True)
    REPORT.write_text(json.dumps(output,indent=2)+"\n",encoding="utf-8")
    if output["status"]!="PASS":raise SystemExit("Live GitHub Pages asset integrity verification FAILED")
    print("LIVE GITHUB PAGES VERIFIED PASS:",len(PATHS),"byte-identical assets")
if __name__=="__main__":main()
