#!/usr/bin/env python3
"""Synthetic archive fixture solely for regression testing. Never published."""
import hashlib,json,pathlib,tempfile,zipfile
from build_stago_historical import scan_archive
from publish_stago_history import validate_checkpoint
with tempfile.TemporaryDirectory() as tmp:
    p=pathlib.Path(tmp)/"fixture.zip"
    with zipfile.ZipFile(p,"w",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("WEEK - 1.csv","Entry/DOC/Line,Product Code,Country Of Origin,Manufacturer FEI Number,Manufacturer Legal Name,Filer Legal Name\nA,81GIR,FR,2245451,Diagnostica Stago Inc,Example Logistics LLC\nB,81GIR,FR,999,Diagnostica Stago SAS,Person Name\nC,81GIR,FR,998,Other Company,Other Filer\nD,81GIR,FR\n")
        z.writestr("README.txt","test only")
    raw=p.read_bytes()
    d=scan_archive("2016-01",{"url":"https://datadashboard.fda.gov/content/sdata/Shipment-Details-2016-01.zip"},p,hashlib.sha256(raw).hexdigest(),len(raw),{},{"2245451"})
    assert d["counts"]["source_rows_scanned"]==4
    assert d["counts"]["rows_accepted"]==3
    assert d["counts"]["rows_rejected"]==1
    assert len(d["confirmed"])==len(d["review"])==1
    assert d["review"][0]["reported_filer_name"] is None
    assert d["confirmed"][0]["reported_filer_name"]=="Example Logistics LLC"
    validate_checkpoint(d)
    d["confirmed"][0]["specific_commercial_product_verified"]=True
    try:
        validate_checkpoint(d)
    except AssertionError:
        pass
    else:
        raise AssertionError("Unsupported shipment promotion was accepted")
print("PASS: complete fixture ZIP integrity, row and rejection reconciliation, privacy and negative evidence test")
