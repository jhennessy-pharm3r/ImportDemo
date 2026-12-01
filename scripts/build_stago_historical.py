#!/usr/bin/env python3
"""Download the complete official FDA ZIP, reconcile every CSV row and retain only
the documented, public-facing matched-line schema. No source ZIP is committed."""
import argparse
import collections
import csv
import datetime as dt
import hashlib
import io
import json
import pathlib
import re
import struct
import sys
import tempfile
import time
import urllib.request
import zipfile
from fda_zip_range import get_json, MANIFEST, HOST

ROOT = pathlib.Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "data/stago/facility_registry.json"
MAX_ARCHIVE_BYTES = 8 * 1024**3
REQUIRED = ("Entry/DOC/Line", "Product Code", "Country Of Origin",
            "Manufacturer FEI Number", "Manufacturer Legal Name")
ALIASES=[
 "DIAGNOSTICA STAGO", "STAGO DIAGNOSIS TECHNOLOGY", "BEIJING STAGO DIAGNOSIS TRADING",
 "STAGO DIAGNOSIS TRADING", "STAGO BRASIL", "STAGO BNL", "STAGO BIOCARE",
 "STAGO OSTERREICH", "STAGO DEUTSCHLAND", "STAGO ITALIA", "STAGO PORTUGAL",
 "STAGO INDIA", "STAGO CANADA", "STAGO CH", "STAGO TURKIYE", "STAGO KSA",
 "DIAGNOSTICA STAGO UK", "STAGO AUSTRALIA", "HEMOSONICS", "HEMO SONICS",
 "TCOAG", "T COAG", "DSRV INC", "BIOCYTEX", "AGRO BIO",
 "THROMBINOSCOPE", "SYNAPSE RESEARCH INSTITUTE", "DIAGDEV", "ARTEION"]

def norm(value):
    return " ".join(re.findall(r"[A-Z0-9]+", str(value or "").upper()))

ALIASES = tuple(norm(x) for x in ALIASES)

def name_candidate(value):
    value = norm(value)
    return bool(value and any(value == alias or value.startswith(alias + " ") for alias in ALIASES))

def retry(action):
    for attempt in range(3):
        try:
            return action()
        except (OSError, RuntimeError, ValueError) as exc:
            print(f"Source attempt {attempt+1}/3: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
            if attempt == 2:
                raise
            time.sleep(3 * (2**attempt))

def period_manifest():
    data = retry(lambda: get_json(MANIFEST))
    periods = {}
    for group in data.get("data", []):
        for month in group.get("months", []):
            path = month.get("url", "")
            found = re.fullmatch(r"/content/sdata/Shipment-Details-([0-9]{4})-([0-9]{2})\.zip", path)
            if found:
                key = found[1] + "-" + found[2]
                if key in periods:
                    raise ValueError("Duplicate FDA month " + key)
                periods[key] = {"url": HOST + path, "title": month.get("title"), "size": month.get("size")}
    if not periods:
        raise ValueError("No FDA archives in official shipment manifest")
    return dict(sorted(periods.items()))

def download(url, path):
    def attempt():
        digest = hashlib.sha256()
        size = 0
        request = urllib.request.Request(url, headers={"User-Agent":"Pharm3rImportDemo verified public FDA source", "Accept-Encoding":"identity"})
        with urllib.request.urlopen(request, timeout=180) as response, path.open("wb") as out:
            if response.status != 200 or not response.geturl().startswith(HOST + "/"):
                raise ValueError(f"Unexpected FDA archive response: {response.status} {response.geturl()}")
            length = response.headers.get("Content-Length")
            headers = {key:response.headers.get(key) for key in ("Content-Length","Content-Type","ETag","Last-Modified")}
            if length and int(length) > MAX_ARCHIVE_BYTES:
                raise ValueError("FDA archive exceeds configured storage limit")
            for block in iter(lambda: response.read(1024*1024), b""):
                size += len(block)
                if size > MAX_ARCHIVE_BYTES:
                    raise ValueError("FDA archive exceeds configured storage limit")
                digest.update(block)
                out.write(block)
            if length and size != int(length):
                raise ValueError(f"FDA archive truncated: {size} vs {length}")
        if not zipfile.is_zipfile(path):
            raise ValueError("FDA response was not a valid ZIP")
        return digest.hexdigest(), size, headers
    return retry(attempt)

class HashReader(io.RawIOBase):
    def __init__(self, source):
        self.source = source
        self.digest = hashlib.sha256()
        self.count = 0
    def readable(self):
        return True
    def readinto(self, buffer):
        chunk = self.source.read(len(buffer))
        self.digest.update(chunk)
        self.count += len(chunk)
        buffer[:len(chunk)] = chunk
        return len(chunk)

def compressed_hash(path, info):
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        fh.seek(info.header_offset)
        header = fh.read(30)
        if header[:4] != b"PK\x03\x04":
            raise ValueError("Invalid local ZIP member header")
        name_len, extra_len = struct.unpack_from("<HH", header, 26)
        fh.seek(name_len + extra_len, 1)
        remaining = info.compress_size
        while remaining:
            block = fh.read(min(remaining, 1024*1024))
            if not block:
                raise ValueError("Compressed member truncated")
            digest.update(block)
            remaining -= len(block)
    return digest.hexdigest()

FIELDS = {
    "fda_entry_doc_line":"Entry/DOC/Line", "reported_manufacturer_fei":"Manufacturer FEI Number",
    "reported_manufacturer_name":"Manufacturer Legal Name", "reported_fda_product_code":"Product Code",
    "fda_product_code_description":"Product Code Description", "reported_origin_country":"Country Of Origin",
    "manufacturer_iso_country":"Manufacturer ISO Country Code", "arrival_date":"Arrival Date",
    "submission_date":"Submission Date", "fda_disposition":"Final Disposition Activity Description",
    "disposition_date":"Final Disposition Activity Date", "port_district":"Port of Entry Distrct Abrvtn",
}
def normalize_row(month, url, member, row_number, row, status):
    key = ":".join([month, member, str(row_number)])
    obj = {k:(str(row.get(v) or "").strip() or None) for k,v in FIELDS.items()}
    # The original publicly available file can contain individual filer names.
    # Publish only clearly marked business entities, not person/contact fields.
    filer = str(row.get("Filer Legal Name") or "").strip()
    corporate = bool(re.search(r"\b(INC|LLC|LTD|LIMITED|CORP|CORPORATION|GMBH|SAS|PLC|BV|COMPANY|CO|LOGISTICS|BROKERAGE)\b", filer, re.I))
    obj.update({"evidence_id":"FDA-STAGO-"+hashlib.sha256(key.encode()).hexdigest()[:16],
        "archive_month":month,"source_archive_url":url,"source_member":member,
        "original_row_number":row_number,"reported_filer_name":filer if corporate else None,
        "match_type":status,"evidence_grade":"D_company_commodity_line" if status=="confirmed_manufacturer_fei" else "name_review_only",
        "declared_manufacturer_only":True,"actual_importer_of_record_verified":False,
        "specific_commercial_product_verified":False,"material_contents_verified":False,
        "legal_htsus_ten_digit":None,"applicable_tariff_rate":None,
        "group_membership_at_record_date":"not_independently_established",
        "custody_source":"Original official FDA monthly Shipment Details CSV"})
    return obj

def scan_archive(month, info, path, archive_sha, archive_bytes, headers, feis):
    csv.field_size_limit(4*1024*1024)
    members = []
    confirmed, review = [], []
    totals = collections.Counter()
    with zipfile.ZipFile(path) as archive:
        infos = [m for m in archive.infolist() if not m.is_dir()]
        if len({m.filename for m in infos}) != len(infos):
            raise ValueError("Duplicate archive member identity")
        if not any(m.filename.lower().endswith(".csv") for m in infos):
            raise ValueError("No CSV members")
        for m in infos:
            counts = collections.Counter()
            with archive.open(m) as raw:
                reader = HashReader(raw)
                if m.filename.lower().endswith(".csv"):
                    with io.TextIOWrapper(io.BufferedReader(reader), encoding="utf-8-sig", errors="replace", newline="") as text:
                        rows = csv.DictReader(text)
                        if not set(REQUIRED) <= set(rows.fieldnames or []):
                            raise ValueError(f"FDA schema mismatch {month} {m.filename}: {rows.fieldnames}")
                        for rownum,row in enumerate(rows,start=2):
                            counts["rows_scanned"] += 1
                            if None in row or any(row.get(k) is None for k in REQUIRED):
                                counts["rows_rejected"] += 1
                                continue
                            counts["rows_accepted"] += 1
                            fei = str(row.get("Manufacturer FEI Number") or "").strip()
                            if fei in feis:
                                status = "confirmed_manufacturer_fei"
                            elif name_candidate(row.get("Manufacturer Legal Name")):
                                status = "manufacturer_name_review"
                            elif name_candidate(row.get("Filer Legal Name")):
                                status = "filer_name_review"
                            else:
                                counts["unmatched"] += 1
                                continue
                            counts[status] += 1
                            record = normalize_row(month,info["url"],m.filename,rownum,row,status)
                            (confirmed if status=="confirmed_manufacturer_fei" else review).append(record)
                else:
                    # Verify CRC of ancillary members without exposing their contents.
                    while reader.read(1024*1024):
                        pass
                if reader.count != m.file_size:
                    raise ValueError("Uncompressed member size mismatch")
            # Reading the complete ZipExtFile checks the CRC against the central directory.
            members.append({"member":m.filename,"archiveMember":m.filename,
                "sourceMemberCompressedSha256":compressed_hash(path,m),
                "sourceMemberUncompressedSha256":reader.digest.hexdigest(),
                "compressedBytes":m.compress_size,"decompressedBytes":m.file_size,
                "sourceMemberCrc32":f"{m.CRC:08x}","crcValidated":True,
                "rows_scanned":counts["rows_scanned"],"rows_accepted":counts["rows_accepted"],
                "rows_rejected":counts["rows_rejected"],"unmatched":counts["unmatched"],
                "confirmed_fei":counts["confirmed_manufacturer_fei"],
                "name_or_filer_review":counts["manufacturer_name_review"]+counts["filer_name_review"]})
            totals.update(counts)
            print("VERIFIED MEMBER", month, m.filename, dict(counts), flush=True)
    unique = {row["evidence_id"] for row in confirmed+review}
    if len(unique) != len(confirmed)+len(review):
        raise ValueError("Duplicate source row identities")
    count = {"source_rows_scanned":totals["rows_scanned"],"rows_accepted":totals["rows_accepted"],
        "rows_rejected":totals["rows_rejected"],"unmatched":totals["unmatched"],
        "confirmed_manufacturer_fei":len(confirmed),
        "manufacturer_name_review":totals["manufacturer_name_review"],"filer_name_review":totals["filer_name_review"],
        "total_matched_and_review_rows":len(confirmed)+len(review),"duplicate_source_ids":0}
    if count["source_rows_scanned"] != count["rows_accepted"]+count["rows_rejected"]:
        raise ValueError("Source row reconciliation failed")
    if count["rows_accepted"] != count["unmatched"]+len(confirmed)+len(review):
        raise ValueError("Match reconciliation failed")
    return {"month":month,"official_archive_url":info["url"],"manifest_title":info.get("title"),
        "archive_bytes":archive_bytes,"archive_sha256":archive_sha,"download_headers":headers,
        "processed_at_utc":dt.datetime.now(dt.timezone.utc).isoformat(),"source_members":members,
        "counts":count,"confirmed":confirmed,"review":review,
        "publication_status":"full ZIP SHA-256 and all member CRCs verified; matched rows only"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--discover", action="store_true")
    p.add_argument("--month")
    p.add_argument("--out", type=pathlib.Path, default=ROOT/"data/stago/history_checkpoints")
    a=p.parse_args()
    available=period_manifest()
    if a.discover:
        print(json.dumps({"count":len(available),"earliest":min(available),"latest":max(available),"periods":list(available)}))
        return
    if a.month not in available:
        raise SystemExit(f"Missing requested FDA archive {a.month}")
    feis={str(x["fei"]) for x in json.loads(REGISTRY.read_text())["facilities"] if x.get("fei")}
    with tempfile.TemporaryDirectory() as temp:
        archive=pathlib.Path(temp)/"source.zip"
        sha,size,headers=download(available[a.month]["url"],archive)
        result=scan_archive(a.month,available[a.month],archive,sha,size,headers,feis)
    a.out.mkdir(parents=True,exist_ok=True)
    target=a.out/(a.month+".json")
    tmp=target.with_suffix(".tmp")
    tmp.write_text(json.dumps(result,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    tmp.replace(target)
    print("VERIFIED ARCHIVE",a.month,result["counts"],sha,flush=True)

if __name__=="__main__":
    main()
