#!/usr/bin/env python3
"""No-dependency checks for static demo and FDA normalization."""
import ast
import pathlib
import tempfile
import csv
import json
import subprocess
import sys
import shutil

root=pathlib.Path(__file__).resolve().parents[1]
html=(root/"index.html").read_text(encoding="utf-8")
for required in ("ILLUSTRATIVE DATA","No FDA records loaded","Shipment explorer","FDA final disposition mix","No legal, tariff","fileInput"):
    assert required in html, required
assert html.count("<script>")==1
assert html.count("</script>")==7  # one inline app + six deferred mapping, profile, registry, tariff modules
assert 'src="intelligence.js"' in html and 'src="tariff.js"' in html
assert 'src="registry.js"' in html and 'src="tariff-enrichment.js"' in html
assert 'id="view-ndc"' in html and 'id="tariff-intelligence"' in html
if shutil.which("node"):
    with tempfile.NamedTemporaryFile(mode="w",suffix=".js",encoding="utf-8",delete=False) as js_file:
        js_file.write(html.split("<script>",1)[1].split("</script>",1)[0])
        js_path=pathlib.Path(js_file.name)
    try:
        subprocess.run(["node","--check",str(js_path)],check=True,capture_output=True,text=True)
    finally:
        js_path.unlink(missing_ok=True)
ast.parse((root/"scripts/prepare_fda.py").read_text())
with tempfile.TemporaryDirectory() as temp:
    t=pathlib.Path(temp)
    sample=t/"fda.csv"
    with sample.open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=["Shipment ID","Arrival Date","Country of Origin","Product Code","Manufacturer Legal Name","Manufacturer FEI Number","Final Disposition"])
        writer.writeheader()
        writer.writerow({"Shipment ID":"S1","Arrival Date":"2026-10-31","Country of Origin":"India","Product Code":"54A","Manufacturer Legal Name":"Test firm","Manufacturer FEI Number":"1234","Final Disposition":"May proceed"})
        writer.writerow({"Shipment ID":"S1","Arrival Date":"2026-10-31","Country of Origin":"India","Product Code":"54A","Manufacturer Legal Name":"Test firm","Manufacturer FEI Number":"1234","Final Disposition":"May proceed"})
        writer.writerow({"Shipment ID":"S1","Arrival Date":"2026-10-31","Country of Origin":"India","Product Code":"54B","Manufacturer Legal Name":"Test firm","Manufacturer FEI Number":"1234","Final Disposition":"May proceed"})
    out=t/"out.json"
    subprocess.run([sys.executable,str(root/"scripts/prepare_fda.py"),str(sample),"--output",str(out)],check=True,capture_output=True,text=True)
    doc=json.loads(out.read_text())
    assert len(doc["rows"])==2, "Must deduplicate identical records but preserve separate product lines"
    assert doc["metadata"]["exactDuplicateRows"]==1
    assert doc["rows"][0]["origin"]=="India"
    assert doc["rows"][1]["productCode"]=="54B"
bundled=root/"data/fda_imports.json"
if bundled.exists():
    d=json.loads(bundled.read_text(encoding="utf-8"))
    assert isinstance(d.get("rows"),list) and len(d["rows"])>0
    if "aggregate" in d:
        assert d["metadata"].get("fullArchiveCrcValidated") is True
        assert len(d["metadata"].get("sourceFiles",[]))==4
        a=d["aggregate"]
        assert a["fullCohortRows"]==sum(x["count"] for x in a["cube"])
        assert a["distinctManufacturerFeis"]==len({fei for cell in a["cube"] for fei in cell["feis"]})
        assert len(d["rows"])<=10000
print("PASS: dashboard syntax, FDA CSV normalization, provenance and aggregate reconciliation")
