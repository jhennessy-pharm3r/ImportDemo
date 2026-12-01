#!/usr/bin/env python3
"""Fresh-download retry for CRC-failed official archives. Never disable CRC validation."""
import datetime as dt,json,pathlib,tempfile,time,zipfile
import build_stago_historical as build
from publish_stago_history import validate_checkpoint
ROOT=pathlib.Path(__file__).resolve().parents[1]
MONTH="2021-07"
REPORT=ROOT/"reports/regulated/fda-archive-crc-retry-2021-07.json"
OUT=ROOT/"data/stago/history_checkpoints"/(MONTH+".json")
def main():
    available=build.period_manifest()
    feis={str(x["fei"]) for x in json.loads(build.REGISTRY.read_text())["facilities"] if x.get("fei")}
    report={"as_of":dt.datetime.now(dt.timezone.utc).isoformat(),"month":MONTH,"url":available[MONTH]["url"],"status":"original_archive_not_verified","attempts":[]}
    try:
        for n in range(1,4):
            a={"attempt":n,"archive_sha256":None,"archive_bytes":None}
            report["attempts"].append(a)
            try:
                with tempfile.TemporaryDirectory() as temp:
                    path=pathlib.Path(temp)/"source.zip"
                    sha,size,headers=build.download(available[MONTH]["url"],path)
                    a.update(archive_sha256=sha,archive_bytes=size,download_headers=headers)
                    result=build.scan_archive(MONTH,available[MONTH],path,sha,size,headers,feis)
                    validate_checkpoint(result)
                OUT.parent.mkdir(parents=True,exist_ok=True)
                OUT.write_text(json.dumps(result,ensure_ascii=False,separators=(",",":"))+"\n")
                a.update(status="verified_whole_zip_and_member_crc",counts=result["counts"])
                report["status"]="verified_original_archive_after_retry"
                break
            except (zipfile.BadZipFile,ValueError,OSError,RuntimeError) as e:
                a.update(status="source_or_validation_failed",error=type(e).__name__+": "+str(e)[:400])
                print("CRC RETRY",n,a,flush=True)
                # Identical bytes with the same CRC failure on independent complete
                # downloads establish persistent source failure; further retries add no evidence.
                if n>=2 and a["archive_sha256"] and a["archive_sha256"]==report["attempts"][-2]["archive_sha256"] and a.get("error")==report["attempts"][-2].get("error"):
                    report["status"]="persistent_original_source_crc_failure"
                    break
                time.sleep(5)
    finally:
        REPORT.parent.mkdir(parents=True,exist_ok=True)
        REPORT.write_text(json.dumps(report,indent=2)+"\n")
    print("CRC RETRY RESULT",report["status"],flush=True)
    if report["status"]!="verified_original_archive_after_retry":raise SystemExit("Original source CRC or validation failure remains")
if __name__=="__main__":main()
