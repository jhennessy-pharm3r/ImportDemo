#!/usr/bin/env python3
"""Deploy the reviewed Pages artifact using GitHub's documented Pages REST API.

The standard deploy-pages action failed to find an uploaded artifact in its
runner-local artifact-service listing while the official REST list returned it.
Use the exact current-run artifact ID from the REST list. The same protected
github-pages environment, pages:write permission and Actions OIDC are required.
Never print credentials, OIDC tokens, or deployment payloads.
"""
import json
import os
import re
import time
import urllib.error
import urllib.request

API=os.environ["GITHUB_API_URL"].rstrip("/")
REPO=os.environ["GITHUB_REPOSITORY"]
SHA=os.environ["GITHUB_SHA"]
RUN=int(os.environ["GITHUB_RUN_ID"])
TOKEN=os.environ["GH_TOKEN"]
ROOT=f"{API}/repos/{REPO}"
ARTIFACT="github-pages"
FINAL_ERRORS={"deployment_failed","deployment_perms_error","deployment_content_failed","deployment_cancelled","deployment_lost","failed","cancelled"}

def request(url, token, body=None):
    headers={"Accept":"application/vnd.github+json","Authorization":"Bearer "+token,"X-GitHub-Api-Version":"2022-11-28","User-Agent":"ImportDemo verified Pages publisher"}
    payload=None
    if body is not None:
        payload=json.dumps(body).encode()
        headers["Content-Type"]="application/json"
    req=urllib.request.Request(url,data=payload,headers=headers)
    with urllib.request.urlopen(req,timeout=45) as response:
        return json.load(response)

def list_verified_artifact():
    for n in range(1,21):
        try:
            d=request(f"{ROOT}/actions/runs/{RUN}/artifacts?per_page=100",TOKEN)
            matches=[a for a in d.get("artifacts",[]) if a.get("name")==ARTIFACT and not a.get("expired")]
            if len(matches)>1:raise RuntimeError("Ambiguous Pages artifact in current workflow run")
            if matches:
                a=matches[0]
                meta=a.get("workflow_run") or {}
                if int(meta.get("id",-1))!=RUN or meta.get("head_sha")!=SHA or meta.get("head_branch")!="main":
                    raise RuntimeError("Artifact lineage does not match current main release")
                if not 0<int(a["size_in_bytes"])<1024**3:raise RuntimeError("Pages artifact size outside expected boundary")
                print("Verified current-run Pages artifact:",int(a["id"]),"bytes:",a["size_in_bytes"],flush=True)
                return int(a["id"])
        except urllib.error.HTTPError as e:
            if e.code not in (404,429,500,502,503,504):raise RuntimeError(f"Artifact lookup failed: HTTP {e.code}") from None
        print("Waiting for current-run artifact index, attempt",n,flush=True)
        time.sleep(3)
    raise RuntimeError("No verified current-run Pages artifact found")

def main():
    if os.environ["GITHUB_REF"]!="refs/heads/main" or not re.fullmatch(r"[a-f0-9]{40}",SHA):
        raise RuntimeError("Production deployment requires main and an exact commit SHA")
    artifact_id=list_verified_artifact()
    # GitHub Actions issues this token for the authorized environment; do not log it.
    oidc_url=os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"]
    oidc=request(oidc_url,os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"])["value"]
    if not oidc:raise RuntimeError("Actions OIDC token unavailable")
    try:
        deployment=request(f"{ROOT}/pages/deployments",TOKEN,{"artifact_id":artifact_id,"pages_build_version":SHA,"oidc_token":oidc,"environment":"github-pages"})
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Pages create deployment failed: HTTP {e.code}; request ID {e.headers.get('x-github-request-id','unknown')}") from None
    finally:
        del oidc
    did=str(deployment.get("id") or SHA)
    if not re.fullmatch(r"[A-Za-z0-9_-]+",did):raise RuntimeError("Invalid deployment identifier")
    page=deployment.get("page_url","")
    print("Created Pages deployment",did,"for",SHA,flush=True)
    for attempt in range(1,121):
        try:
            status=request(f"{ROOT}/pages/deployments/{did}",TOKEN).get("status")
            print("Pages deployment status:",status,flush=True)
            if status=="succeed":
                with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf-8") as out:
                    if page and "\n" not in page and "\r" not in page:out.write("page_url="+page+"\n")
                    out.write("status=succeed\n")
                return
            if status in FINAL_ERRORS:raise RuntimeError(f"Pages deployment failed: {status}")
        except urllib.error.HTTPError as e:
            if e.code not in (404,429,500,502,503,504):raise RuntimeError(f"Pages status check failed: HTTP {e.code}") from None
            print("Temporary status HTTP",e.code,flush=True)
        time.sleep(5)
    raise RuntimeError("Pages deployment status did not reach succeed within bounded polling")

if __name__=="__main__":
    main()
