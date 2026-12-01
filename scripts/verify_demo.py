#!/usr/bin/env python3
"""No-dependency checks for static demo and FDA normalization."""
import ast
import pathlib
import tempfile
import csv
import json
import subprocess
import sys

root=pathlib.Path(__file__).resolve().parents[1]
html=(root/"index.html").read_text(encoding="utf-8")
for required in ("ILLUSTRATIVE DATA","No shipment records loaded","Shipment explorer","FDA final disposition mix","No legal, tariff","fileInput"):
    assert required in html, required
assert html.count("<script>")==1
assert html.count("</script>")==1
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
print("PASS: static dashboard markers, Python syntax, FDA CSV normalization, exact duplicate handling and source metadata")
