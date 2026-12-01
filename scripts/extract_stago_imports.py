#!/usr/bin/env python3
"""Extract Stago-related FDA import lines from unfiltered official shipment ZIP archives.

Usage:
 python scripts/extract_stago_imports.py --zip /path/Shipment-Details-2026-10.zip
 python scripts/extract_stago_imports.py --zip /path/Aug.zip --zip /path/Sep.zip --zip /path/Oct.zip

No industry or product-code filter is applied. Confirmed FEI matches are separated
from name-only review candidates. Input records are preserved as-is in output CSVs.
This script does NOT turn FDA codes into customs HTS classifications.
"""
import argparse
import collections
import csv
import hashlib
import io
import json
import pathlib
import re
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
FEI_FILE = ROOT / "data/stago/establishments.csv"
NAME_TOKENS = ("DIAGNOSTICA STAGO", "HEMOSONICS", "HEMO SONICS", "TCOAG",
               "DSRV", "BIOCYTEX", "AGRO BIO", "STAGO BIOCARE")
# Codes and roles are read from the source header: do not assume column positions.

def normalize(text):
    return " ".join(re.findall(r"[A-Z0-9]+", str(text or "").upper()))

def is_fei_column(name):
    n = normalize(name)
    return "FEI" in n.split() or "FDA ESTABLISHMENT IDENTIFIER" in n

def is_name_column(name):
    n = normalize(name)
    return any(term in n for term in ("MANUFACTURER", "IMPORTER", "SHIPPER", "CONSIGNEE",
                                      "FIRM", "ESTABLISHMENT", "DELIVERED", "COMPANY"))

def extract(zips, destination):
    with FEI_FILE.open(newline="", encoding="utf-8") as stream:
        seeds = list(csv.DictReader(stream))
    feis = {normalize(s["fei"]).replace(" ", ""): s["establishment_name"] for s in seeds}
    destination.mkdir(parents=True, exist_ok=True)
    audit = {"source_archive_sha256": {}, "source_csv_members": [],
             "source_rows_scanned": 0, "confirmed_fei_rows": 0,
             "name_review_rows": 0, "no_match_rows": 0, "seed_feis": feis,
             "methodology": "all FDA industries, exact FEI; name-only candidates separately",
             "tariff_status": "HTSUS not established by FDA product code"}
    handles = {}
    writers = {}
    try:
        for source in zips:
            h = hashlib.sha256()
            with source.open("rb") as raw:
                for chunk in iter(lambda: raw.read(1024*1024), b""):
                    h.update(chunk)
            audit["source_archive_sha256"][source.name] = h.hexdigest()
            with zipfile.ZipFile(source) as archive:
                for member in archive.infolist():
                    if not member.filename.lower().endswith(".csv"):
                        continue
                    member_audit = {"archive": source.name, "member": member.filename,
                                    "rows": 0, "confirmed_fei": 0, "name_review": 0,
                                    "headers": []}
                    with archive.open(member) as binary:
                        stream = io.TextIOWrapper(binary, encoding="utf-8-sig", errors="replace", newline="")
                        reader = csv.DictReader(stream)
                        fields = reader.fieldnames or []
                        member_audit["headers"] = fields
                        fei_cols = [f for f in fields if is_fei_column(f)]
                        name_cols = [f for f in fields if is_name_column(f) and not is_fei_column(f)]
                        if not fei_cols and not name_cols:
                            raise ValueError("No entity FEI/name fields found in " + member.filename)
                        columns = ["source_archive", "source_member", "match_type", "matched_feis",
                                   "matched_name_fields"] + fields
                        for row in reader:
                            member_audit["rows"] += 1
                            audit["source_rows_scanned"] += 1
                            matched_feis = []
                            for col in fei_cols:
                                for value in re.findall(r"[0-9]{7,10}", str(row.get(col) or "")):
                                    if value in feis:
                                        matched_feis.append(value)
                            matched_names = [col for col in name_cols
                                             if any(token in normalize(row.get(col)) for token in NAME_TOKENS)]
                            if matched_feis:
                                category = "confirmed_fei"
                            elif matched_names:
                                category = "name_review"
                            else:
                                audit["no_match_rows"] += 1
                                continue
                            if category not in writers:
                                output = destination / (category + ".csv")
                                handles[category] = output.open("w", newline="", encoding="utf-8")
                                writers[category] = csv.DictWriter(handles[category], fieldnames=columns,
                                                                    extrasaction="ignore")
                                writers[category].writeheader()
                            writers[category].writerow({
                                "source_archive": source.name, "source_member": member.filename,
                                "match_type": category, "matched_feis": ";".join(sorted(set(matched_feis))),
                                "matched_name_fields": ";".join(matched_names), **row
                            })
                            audit[category + "_rows"] += 1
                            member_audit[category] += 1
                    audit["source_csv_members"].append(member_audit)
    finally:
        for handle in handles.values():
            handle.close()
    (destination / "audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    return audit

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=pathlib.Path, action="append", required=True)
    parser.add_argument("--out", type=pathlib.Path, default=ROOT / "data/stago/extracted")
    args = parser.parse_args()
    for path in args.zip:
        if not path.is_file():
            parser.error("Source ZIP not found: " + str(path))
    result = extract(args.zip, args.out)
    print(json.dumps({key: result[key] for key in
                      ("source_rows_scanned", "confirmed_fei_rows", "name_review_rows",
                       "no_match_rows")}, indent=2))
