#!/usr/bin/env python3
"""Vendor pinned BSD-2-Clause Leaflet 1.9.4 for keyless offline-capable maps."""
import datetime as dt,hashlib,json,pathlib,urllib.request
version="1.9.4"
assets={
  "leaflet.js":"https://unpkg.com/leaflet@1.9.4/dist/leaflet.js",
  "leaflet.css":"https://unpkg.com/leaflet@1.9.4/dist/leaflet.css",
  "LICENSE":"https://raw.githubusercontent.com/Leaflet/Leaflet/v1.9.4/LICENSE"
}
out=pathlib.Path("vendor/leaflet");out.mkdir(parents=True,exist_ok=True)
meta={"library":"Leaflet","version":version,"license":"BSD-2-Clause",
      "retrievedAt":dt.datetime.now(dt.timezone.utc).isoformat(),"sources":[]}
for name,url in assets.items():
  request=urllib.request.Request(url,headers={"User-Agent":"Pharm3r ImportDemo reproducible open source vendor"})
  with urllib.request.urlopen(request,timeout=60) as r:
    raw=r.read(800000)
    if r.status!=200:raise RuntimeError("Source not available: "+url)
  (out/name).write_bytes(raw)
  info={"name":name,"url":url,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
  meta["sources"].append(info)
  print("LEAFLET_VENDOR",info,flush=True)
assert (out/"leaflet.js").stat().st_size>100000
assert (out/"leaflet.css").stat().st_size>8000
(out/"source_manifest.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
