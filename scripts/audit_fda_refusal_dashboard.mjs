import {chromium} from "playwright";
import fs from "node:fs/promises";
import path from "node:path";
import crypto from "node:crypto";
const source="https://datadashboard.fda.gov/oii/cd/imprefusals.htm";
const out="reports/regulated/refusal-dashboard-attempt.json";
const target=process.env.REFUSAL_TEMP_FILE;
const report={source,as_of:new Date().toISOString(),status:"not_verified",source_coverage_claim:"FDA publishes refusals from 2016-10-01 onward on the dashboard; this attempt does not establish coverage before that date",steps:[],download:null};
await fs.mkdir(path.dirname(out),{recursive:true});
const browser=await chromium.launch({headless:true,args:["--no-sandbox"]});
try{
  const p=await browser.newPage({acceptDownloads:true});
  let res=await p.goto(source,{waitUntil:"domcontentloaded",timeout:60000});
  report.steps.push({step:"public_dashboard_navigation",http_status:res?.status(),url:p.url()});
  if(!res||res.status()!==200||new URL(p.url()).hostname!=="datadashboard.fda.gov")throw new Error("Public FDA dashboard did not return HTTP 200");
  const visibleLink=p.getByText("Download Dataset",{exact:true}).filter({visible:true}).first();
  await visibleLink.waitFor({state:"visible",timeout:45000});
  const link=visibleLink.evaluate(e=>({tag:e.tagName,href:e.closest("a")?.getAttribute("href")||null}));
  report.steps.push({step:"public_download_control",control:await link});
  await visibleLink.click({timeout:15000});
  const entire=p.getByText("Entire Dataset",{exact:true}).filter({visible:true}).first();
  await entire.waitFor({state:"visible",timeout:15000});
  report.steps.push({step:"public_entire_dataset_control",control:await entire.evaluate(e=>({tag:e.tagName,href:e.closest("a")?.getAttribute("href")||null}))});
  const waiter=p.waitForEvent("download",{timeout:180000});
  await entire.click({timeout:15000});
  const dl=await waiter;
  const file=await dl.path();
  const st=await fs.stat(file);
  if(st.size<1000||st.size>512*1024*1024)throw new Error("Unexpected public file size");
  const raw=await fs.readFile(file);
  const sha=crypto.createHash("sha256").update(raw).digest("hex");
  await dl.saveAs(target);
  report.download={filename:dl.suggestedFilename(),bytes:st.size,sha256:sha,source_download_url:dl.url()};
  report.status="public_export_downloaded_pending_schema_validation";
}catch(e){
  report.status="public_export_not_verified";
  report.error=String(e).slice(0,600);
}finally{
  await browser.close();
  await fs.writeFile(out,JSON.stringify(report,null,2)+"\n");
  console.log("FDA_REFUSAL_PUBLIC_EXPORT",JSON.stringify(report));
}
