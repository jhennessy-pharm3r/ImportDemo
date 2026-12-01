#!/usr/bin/env python3
"""Prepare FDA import-entry CSV exports as provenance-carrying static JSON.

No data is downloaded or fabricated. Supply files obtained from official FDA
Import Entry Search or monthly Shipment Details, and retain those originals.

Usage:
  python scripts/prepare_fda.py exports/*.csv --output data/fda_imports.json
  python scripts/prepare_fda.py exports/2026-01.zip --max-rows 25000
"""
from __future__ import annotations
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import pathlib
import zipfile

ALIASES = {
    "shipmentId": ["shipmentid", "entrydocline", "entrynumber", "shipmentnumber", "entryid", "entryno"],
    "arrivalDate": ["arrivaldate", "arrivedate", "dateofarrival"],
    "submissionDate": ["submissiondate", "entrydate"],
    "origin": ["countryoforigin", "origincountry", "countryorigin"],
    "productCode": ["productcode", "fdaproductcode"],
    "description": ["productcodedescription", "productdescription", "commoditydescription"],
    "category": ["productcategory", "category"],
    "manufacturer": ["manufacturerlegalname", "manufacturername", "manufacturerfirmname"],
    "fei": ["manufacturerfeinumber", "manufacturerfei", "manufacturerregistrationnumber"],
    "disposition": ["finaldisposition", "disposition", "finaldispositionstatus", "finaldispositionactivitydescription"],
    "dispositionDate": ["finaldispositiondate", "finaldispositionactivitydate"],
    "port": ["portofentrydivision", "portofentrydistrctabrvtn", "portofentry"],
    "manufacturerCountry": ["manufacturercountry", "manufacturerisocountrycode"],
    "filer": ["filerlegalname", "filername"],
}
SOURCES = [
    "https://datadashboard.fda.gov/oii/cd/impentry-table.htm",
    "https://datadashboard.fda.gov/oii/cd/imports-shipment-details.htm",
]


def normalized_key(name: str) -> str:
    return "".join(c.lower() for c in name if c.isascii() and c.isalnum())


def open_csv_streams(path: pathlib.Path):
    """Yield file label and UTF-8 decoded text; ZIP member identity retained."""
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            for member in z.namelist():
                if member.lower().endswith((".csv", ".txt")) and not member.endswith("/"):
                    with z.open(member) as stream:
                        yield path.name + "::" + member, io.TextIOWrapper(stream, encoding="utf-8-sig", errors="replace", newline="")
    else:
        with path.open(encoding="utf-8-sig", errors="replace", newline="") as stream:
            yield path.name, stream


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", nargs="+", type=pathlib.Path)
    p.add_argument("--output", type=pathlib.Path, default=pathlib.Path("data/fda_imports.json"))
    p.add_argument("--max-rows", type=int, default=50000,
                   help="Maximum rows included in browser JSON; all input rows still validated")
    p.add_argument("--source-exported-at", default="Unknown",
                   help="When the source file was exported from FDA (ISO date)")
    a = p.parse_args()
    if a.max_rows < 1:
        p.error("--max-rows must be positive")

    kept, total, rejected, dupes = [], 0, 0, 0
    inputs, seen = [], set()
    for path in a.inputs:
        if not path.is_file():
            p.error(f"Missing source file: {path}")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        stats = {"file": path.name, "sha256": digest, "bytes": path.stat().st_size, "sourceRows": 0, "validRows": 0}
        for label, stream in open_csv_streams(path):
            reader = csv.DictReader(stream)
            if not reader.fieldnames:
                continue
            fieldmap = {k: next((f for f in reader.fieldnames if normalized_key(f) in vals), None)
                        for k, vals in ALIASES.items()}
            if not any(fieldmap[k] for k in ("shipmentId", "productCode", "origin")):
                raise ValueError(f"Unsupported schema in {label}: {reader.fieldnames[:30]}")
            for raw in reader:
                total += 1
                stats["sourceRows"] += 1
                row = {k: str(raw.get(src, "") or "").strip() if src else "" for k, src in fieldmap.items()}
                if not any(row.get(k) for k in ("shipmentId", "productCode", "origin")):
                    rejected += 1
                    continue
                stats["validRows"] += 1
                # Duplicate *source records* across split exports only; repeated
                # shipment IDs across product lines are retained deliberately.
                fingerprint = tuple(row.values())
                if fingerprint in seen:
                    dupes += 1
                    continue
                seen.add(fingerprint)
                if len(kept) < a.max_rows:
                    kept.append(row)
        inputs.append(stats)

    if not total:
        raise ValueError("No source rows read")
    metadata = {
        "source": "FDA public import-entry / shipment data (user-provided extracts)",
        "officialSourceUrls": SOURCES,
        "sourceExportedAt": a.source_exported_at,
        "preparedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
        "sourceFiles": inputs,
        "totalInputRows": total,
        "validInputRows": total - rejected,
        "rejectedRows": rejected,
        "exactDuplicateRows": dupes,
        "uniqueAcceptedRows": len(seen),
        "publishedRows": len(kept),
        "truncated": len(kept) < len(seen),
        "sampling": "First accepted unique rows in input file order; not a random sample",
        "limitations": "FDA import data do not establish Section 232 tariffs, CAS identities or export-control classification.",
    }
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps({"metadata": metadata, "rows": kept},
                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps(metadata, indent=2))
    print(f"Wrote {a.output} ({a.output.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
