#!/usr/bin/env python3
"""Validate Stago facility provenance and prevent inferred FDA-import associations."""
import json
import pathlib
import sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
facility=json.loads((ROOT/"data/stago/facility_registry.json").read_text(encoding="utf-8"))
timeline=json.loads((ROOT/"data/stago/corporate_history.json").read_text(encoding="utf-8"))
seed=ROOT/"data/stago/establishments.csv"
import csv
with seed.open(newline="",encoding="utf-8") as fd:
    original=list(csv.DictReader(fd))
ids=set()
unique_feis=set()
for row in facility["facilities"]:
    assert row["id"] not in ids, row["id"]
    ids.add(row["id"])
    assert row["name"] and row["address"] and row["country"]
    assert row.get("import_activity_confirmed") is False, row["name"]
    if row.get("fei"):
        unique_feis.add(row["fei"])
    else:
        assert row["source_url"] and row["source_url"].startswith("https://"), row
assert len(original)==9
assert len(unique_feis)>=9
assert "3005261996" in unique_feis, "Historical FDA recall Tcoag US FEI missing"
assert {x["fei"] for x in original} <= unique_feis
assert len(facility["facilities"]) >= 41
assert any(x["year"]==2009 and "DSRV" in x["entity"] for x in timeline["events"])
assert any(x["year"]==2010 and "Tcoag" in x["entity"] for x in timeline["events"])
assert any(x["year"]==2017 and "HemoSonics" in x["entity"] for x in timeline["events"])
sys.path.insert(0,str(ROOT/"scripts"))
from build_stago_historical import name_candidate
assert name_candidate("Diagnostica Stago SAS")
assert name_candidate("Tcoag Ireland Limited")
assert not name_candidate("Synapse Software Inc")
assert not name_candidate("Stago" + "nated")
print("STAGO REGISTRY VERIFIED:",len(ids),"site-address records,",len(unique_feis),"seed FEIs")
