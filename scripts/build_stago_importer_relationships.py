#!/usr/bin/env python3
"""FDA official medical-device manufacturer-to-importer declarations for Stago.

Downloads all three FDA public relationship ZIPs plus the registration master.
Joins by registration KEY, preserving the reported relationship type and
original source. Declarations do not prove a physical import shipment.
"""
import csv
import datetime as dt
import hashlib
import io
import json
import pathlib
import re
import tempfile
import urllib.request
import zipfile

ROOT=pathlib.Path(__file__).resolve().parents[1]
REG=ROOT/"data/stago/regulatory/registrationlisting.json"
OUT=ROOT/"data/stago/importer_relationships"
HOST="https://www.accessdata.fda.gov/premarket/ftparea/"
SOURCES={
 "registration":"Registration.zip",
 "non_registered_importers":"Non_Reg_Imp_ID_by_Manu.zip",
 "manufacturers_identified_by_importers":"Manu_ID_by_Imp.zip",
 "registered_importers_identified_by_manufacturers":"Reg_Imp_ID_by_Manu.zip"
}
def normalized_key(v):return re.sub(r"[^a-z0-9]","",str(v).lower())
def get(r,*aliases):
    table={normalized_key(x):v.strip() if isinstance(v,str) else v for x,v in r.items() if x}
    for alias in aliases:
        if normalized_key(alias) in table:return table[normalized_key(alias)]
    return ""
def download(url,target):
    h=hashlib.sha256()
    req=urllib.request.Request(url,headers={"User-Agent":"Pharm3r ImportDemo official FDA registered importer relationships"})
    with urllib.request.urlopen(req,timeout=180) as res,target.open("wb") as f:
        if res.status!=200:raise RuntimeError("Source HTTP "+str(res.status))
        while True:
            piece=res.read(512*1024)
            if not piece:break
            f.write(piece);h.update(piece)
    return h.hexdigest(),target.stat().st_size
def iter_rows(file):
    csv.field_size_limit(16 * 1024 * 1024)
    with zipfile.ZipFile(file) as z:
        members=[x for x in z.infolist() if not x.is_dir() and
                 x.filename.lower().endswith((".txt",".csv",".psv"))]
        if not members:raise ValueError("Missing pipe-separated FDA text in "+str(file))
        for m in members:
            with z.open(m) as inp:
                header=inp.readline().decode("utf-8-sig","replace")
                delimiter="|" if "|" in header else "\t" if "\t" in header else "," if "," in header else None
                if delimiter is None:raise ValueError("No supported delimiter in FDA "+m.filename+": "+header[:250])
                # Need rewind for DictReader to own the header.
                inp.seek(0)
                reader=csv.DictReader(io.TextIOWrapper(inp,encoding="utf-8-sig",errors="replace",newline=""),delimiter=delimiter)
                if not reader.fieldnames or len(reader.fieldnames)<2:
                    raise ValueError("Unrecognized header "+m.filename)
                for row in reader:
                    yield m.filename, m.CRC, reader.fieldnames, row
def main():
    src=json.loads(REG.read_text(encoding="utf-8"))["records"]
    seed={}
    for x in src:
        info=x.get("record",{}).get("registration") or {}
        n=str(info.get("registration_number") or "").strip()
        if n:
            seed[n]={"fei":str(info.get("fei_number") or x.get("fei") or ""),
                     "name":info.get("name"),"country":info.get("iso_country_code")}
    if not seed:raise ValueError("No FDA Stago registration numbers available")
    known_feis={v["fei"] for v in seed.values() if v.get("fei")}
    OUT.mkdir(parents=True,exist_ok=True)
    archives={}
    matches={};reg_keys=set();registration_by_key={};fda_rows={}
    def fetch_source(kind):
        file_name=SOURCES[kind];url=HOST+file_name
        print("FDA_IMPORTER_SOURCE",kind,url,flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            file=pathlib.Path(tmp)/file_name
            sha,nbytes=download(url,file)
            count=0;sample_header=None;entries=0;found=[];sample_rows=[];related_name_rows=[];registration_values=[]
            for member,crc,header,row in iter_rows(file):
                if sample_header is None:sample_header=header
                count+=1
                if kind=="registration":
                    if len(sample_rows)<3:sample_rows.append({str(k):str(v)[:90] for k,v in row.items()})
                    if any(token in str(get(row,"Name")).upper() for token in ("STAGO","TCOAG","DSRV","HEMOSONICS","BIOCYTEX")) and len(related_name_rows)<60:
                        related_name_rows.append({str(k):str(v)[:200] for k,v in row.items()})
                    number=get(row,"Registration Number","RegistrationNumber")
                    key=get(row,"Registration Key","RegistrationKey","REG_KEY")
                    source_fei=get(row,"FEI_NUMBER","FEINumber")
                    if key:
                        registration_by_key[key]={"registration_key":key,"registration_number":number,
                            "establishment_name":get(row,"Name"),"establishment_country":get(row,"ISO Country Code","ISOCountryCode"),
                            "establishment_address":get(row,"Address Line 1","AddressLine1"),
                            "establishment_city":get(row,"City"),"source_fei_number":source_fei}
                    if key and source_fei and source_fei in known_feis:
                        reg_keys.add(key)
                        registration_by_key[key]["fei"]=source_fei
                        registration_by_key[key]["identity_evidence"]="direct_FDA_FEI_NUMBER"
                        found.append(registration_by_key[key])
                    elif key and number in seed and source_fei==seed[number]["fei"]:
                        reg_keys.add(key)
                        registration_by_key[key]["fei"]=source_fei
                        registration_by_key[key]["identity_evidence"]="FDA_registration_number_and_FEI_match"
                        found.append(registration_by_key[key])
                elif kind=="non_registered_importers":
                    key=get(row,"Establishment Registration Key","EstablishmentRegistrationKey","EST_REG_KEY","ESTABLISHMENT_REG_KEY")
                    if key in reg_keys:
                        found.append({"source_relationship_type":"non_registered_importer_identified_by_manufacturer",
                            "manufacturer_registration_key":key,
                            "manufacturer_fei":registration_by_key[key]["fei"],
                            "importer_name":get(row,"Business Name","BusinessName"),
                            "importer_country":get(row,"Country"),
                            "importer_address":get(row,"Address Line 1","AddressLine1"),
                            "importer_state":get(row,"State"),"source_file":file_name,"fda_record_id":get(row,"Importer Address ID","ImporterAddressID"),
                            "file_id":get(row,"File ID","FileID")})
                elif kind=="registered_importers_identified_by_manufacturers":
                    key=get(row,"Establishment Registration Key","EstablishmentRegistrationKey","EST_REG_KEY","ESTABLISHMENT_REG_KEY")
                    if key in reg_keys:
                        found.append({"source_relationship_type":"registered_importer_identified_by_manufacturer",
                          "manufacturer_registration_key":key,
                          "manufacturer_fei":registration_by_key[key]["fei"],
                          "importer_registration_key":get(row,"Importer Registration Key","ImporterRegistrationKey","IMPORTER_REG_KEY","IMP_REG_KEY"),
                          "file_id":get(row,"File ID","FileID"),"source_file":file_name})
                elif kind=="manufacturers_identified_by_importers":
                    manufacturer_key=get(row,"Manufacturer Registration Key","ManufacturerRegistrationKey","MANU_REG_KEY","MANUFACTURER_REG_KEY","MFR_REG_KEY")
                    if manufacturer_key in reg_keys:
                        found.append({"source_relationship_type":"manufacturer_identified_by_importer",
                          "manufacturer_registration_key":manufacturer_key,
                          "manufacturer_fei":registration_by_key[manufacturer_key]["fei"],
                          "importer_registration_key":get(row,"Registration Key","RegistrationKey","REG_KEY"),
                          "file_id":get(row,"File ID","FileID"),"source_file":file_name})
            archives[kind]={"source_url":url,"sha256":sha,"bytes":nbytes,
                "rows_processed":count,"matching_rows":len(found),"column_names":sample_header,
                "source_kind":kind,"source_sample_rows":sample_rows,
                "name_candidates_in_master":related_name_rows}
            matches[kind]=found
    fetch_source("registration")
    # Independently reconcile original FDA import-source manufacturer FEI/name
    # review candidates against current FDA REG_KEY/FEI_NUMBER master. This
    # is NOT a declaration that any candidate is currently in the Stago group.
    candidate_file=ROOT/"data/stago/facility_candidate_feis.json"
    candidate_source=json.loads(candidate_file.read_text(encoding="utf-8"))
    candidate_feis={x["fei"]:x for x in candidate_source["records"]}
    matches_by_fei={fei:[] for fei in candidate_feis}
    for value in registration_by_key.values():
        original_fei=str(value.get("source_fei_number") or "").strip()
        if original_fei in matches_by_fei:
            matches_by_fei[original_fei].append({
                "fda_registration_key":value.get("registration_key"),
                "registration_number":value.get("registration_number"),
                "reported_name":value.get("establishment_name"),
                "address_line_1":value.get("establishment_address"),
                "city":value.get("establishment_city"),
                "iso_country":value.get("establishment_country"),
                "fei":original_fei
            })
    candidate_report={
        "as_of":dt.datetime.now(dt.timezone.utc).isoformat(),
        "source":"FDA original Registration.zip REG_KEY/FEI_NUMBER source master",
        "source_url":archives["registration"]["source_url"],
        "source_zip_sha256":archives["registration"]["sha256"],
        "fda_registrations_scanned":archives["registration"]["rows_processed"],
        "candidate_FEIs":len(candidate_feis),
        "candidate_current_registry_matches":sum(bool(x) for x in matches_by_fei.values()),
        "records":[{"fei":fei,"source_reported_names":item["reported_names"],
            "original_fda_import_line_rows":item["line_rows"],
            "current_fda_registration_rows":matches_by_fei[fei],
            "current_fda_registration_match_count":len(matches_by_fei[fei]),
            "group_ownership_and_current_operation_verified":False}
            for fei,item in candidate_feis.items()],
        "limitations":["A current FDA REG_KEY listing is not proof of historic validity, physical site ownership, or imports.",
            "No exact current registration match means unobserved in this snapshot, not an invalid historical FDA manufacturer FEI.",
            "Candidate links remain name-review only until separately corroborated as group facilities."]}
    (OUT/"candidate_fei_reconciliation.json").write_text(json.dumps(candidate_report,indent=2)+"\n",encoding="utf-8")
    print("FDA candidate FEI current registration matches:",candidate_report["candidate_current_registry_matches"],
          "/",len(candidate_feis),flush=True)
    if not reg_keys:
        diagnostic={"status":"unresolved_registration_key_mapping",
          "seed_registration_numbers":list(seed),
          "registration_source_audit":archives.get("registration"),
          "fda_registration_column_fei_support":True,
          "safe_next_step":"Inspect actual FDA Registration.zip header and candidate rows; do not invent manufacturer-to-importer relationships."}
        (OUT/"discovery_diagnostic.json").write_text(json.dumps(diagnostic,indent=2)+"\n",encoding="utf-8")
        raise RuntimeError("FDA Stago registration key mapping unresolved; see discovery_diagnostic.json")
    for typ in ("non_registered_importers","registered_importers_identified_by_manufacturers","manufacturers_identified_by_importers"):
        fetch_source(typ)
    # Resolve registered importers by native registration key; these
    # may be unrelated companies and require direct registration master lookup.
    for typ in ("registered_importers_identified_by_manufacturers","manufacturers_identified_by_importers"):
        for relation in matches[typ]:
            importer_key=relation.get("importer_registration_key")
            importer=registration_by_key.get(importer_key)
            relation["importer_identity_status"]="fda_registration_key_confirmed" if importer else "registration_key_unresolved"
            if importer:
                relation["importer_name"]=importer["establishment_name"]
                relation["importer_registration_number"]=importer["registration_number"]
                relation["importer_country"]=importer["establishment_country"]
                relation["importer_city"]=importer["establishment_city"]
    observed=sum(len(matches[typ]) for typ in matches if typ!="registration")
    output={"as_of":dt.datetime.now(dt.timezone.utc).isoformat(),
        "source":"FDA official establishment registration / manufacturer-importer relationship ZIPs",
        "source_catalogue":"https://www.fda.gov/medical-devices/medical-device-establishment-registration-device-registration-and-listing/establishment-registration-and-medical-device-listing-files-download",
        "source_manifest":archives,
        "seed_fda_registration_numbers":len(seed),"matched_registration_keys":len(reg_keys),
        "confirmed_registration_key_matches":matches["registration"],
        "relationships":{k:v for k,v in matches.items() if k!="registration"},
        "relationship_rows":observed,
        "limitations":[
          "Declared relationships are NOT direct shipment or confirmed importer-of-record evidence",
          "Nonregistered importer names are reported by a manufacturer and require validation",
          "Registered importer is resolved to official FDA registration key if available; legal role and time validity require review",
          "Regulatory relationship may differ by product, file ID and reporting period",
          "Source snapshot does not independently provide a full relationship valid-time history",
          "No relationship to a DEA-controlled material or tariff is inferred"]}
    (OUT/"manifest.json").write_text(json.dumps({k:v for k,v in output.items() if k not in ("relationships","confirmed_registration_key_matches")},indent=2)+"\n",encoding="utf-8")
    (OUT/"relationships.json").write_text(json.dumps(output,indent=2)+"\n",encoding="utf-8")
    print("FDA registered Stago FEIs:",len(reg_keys),"FDA declared importer link rows:",observed,flush=True)
if __name__=="__main__":main()
