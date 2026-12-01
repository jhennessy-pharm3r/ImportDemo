import fs from "node:fs/promises";
import path from "node:path";
import {chromium} from "playwright";
import crypto from "node:crypto";
const source="https://www.accessdata.fda.gov/scripts/ImportRefusals/ir_index.cfm";
const dir=process.env.FDA_IRR_TEMP;
const out="reports/regulated/legacy-refusal-recovery-controls.json";
await fs.mkdir(dir,{recursive:true});await fs.mkdir(path.dirname(out),{recursive:true});
const report={as_of:new Date().toISOString(),source,status:"public_legacy_archive_controls_not_verified",pages:[],downloads:[],errors:[]};
const browser=await chromium.launch({headless:true,args:["--no-sandbox"]});
const page=await browser.newPage({acceptDownloads:true});
const allowed=u=>{try{return new URL(u).protocol==="https:"&&/^(www\.)?accessdata\.fda\.gov$/.test(new URL(u).hostname)}catch{return false}};
async function snapshot(){
  const links=[];
  for(const fr of page.frames()){
    if(!allowed(fr.url()))continue;
    const a=await fr.locator("a:visible,button:visible,input[type=submit]:visible").evaluateAll(es=>es.map(e=>({text:(e.innerText||e.value||"").trim(),href:e.href||null,tag:e.tagName})).filter(x=>x.text&&x.text.length<180));
    links.push({frame:fr.url(),controls:a.slice(0,180),body:(await fr.locator("body").innerText().catch(()=>"")).slice(0,8000)});
  }
  report.pages.push({url:page.url(),frames:links});return links;
}
try{
  let response=await page.goto(source,{waitUntil:"domcontentloaded",timeout:45000});
  if(!response||response.status()!==200||!allowed(page.url()))throw Error("Official legacy page unavailable");
  await page.waitForTimeout(900);
  let snap=await snapshot();
  if(snap.some(x=>/captcha|sign in to continue|verify you are human|access denied/i.test(x.body)))throw Error("Public site restriction; no access bypass");
  // Navigate only through a visible public data structure or download link.
  for(const fr of page.frames()){
    if(!allowed(fr.url()))continue;
    const link=fr.getByRole("link",{name:/data file structure|data files|download.*data/i}).filter({visible:true});
    if(await link.count()===1){
      await link.click({timeout:12000});
      await page.waitForTimeout(1000);
      await snapshot();
      break;
    }
  }
  for(const period of ["2014-2018","2019-2023"]){
    const [lo,hi]=period.split("-");
    const matcher=new RegExp(lo+"\\s*(?:through|to|[-–])\\s*"+hi+"|"+lo+"through"+hi,"i");
    let attempted=false;
    for(const fr of page.frames()){
      if(!allowed(fr.url()))continue;
      const target=fr.locator("a:visible,button:visible").filter({hasText:matcher});
      if(await target.count()!==1)continue;
      const text=(await target.innerText()).trim();
      if(!matcher.test(text))continue;
      const href=await target.evaluate(e=>e.href||null);
      attempted=true;
      const row={period,visible_control:text,href,status:"download_not_verified"};
      report.downloads.push(row);
      try{
        const downloadPromise=page.waitForEvent("download",{timeout:45000});
        await target.click({timeout:12000});
        const dl=await downloadPromise;
        if(!allowed(dl.url()))throw Error("Download redirected outside official FDA source");
        const filename=path.join(dir,period+".zip");
        await dl.saveAs(filename);
        const raw=await fs.readFile(filename);
        if(raw.length<1000||raw.length>150*1024*1024||raw.subarray(0,2).toString()!=="PK")throw Error("Unexpected public archive bytes");
        Object.assign(row,{status:"public_archive_downloaded_pending_validation",source_url:dl.url(),source_sha256:crypto.createHash("sha256").update(raw).digest("hex"),source_bytes:raw.length,suggested_filename:dl.suggestedFilename()});
      }catch(e){row.error=String(e).slice(0,350)}
      break;
    }
    if(!attempted)report.downloads.push({period,status:"no_unambiguous_visible_archive_control"});
  }
  report.status=report.downloads.some(x=>x.status==="public_archive_downloaded_pending_validation")?"public_original_archive_downloaded":"public_legacy_controls_audited_no_archive";
}catch(e){report.errors.push(String(e).slice(0,500))}
finally{await browser.close();await fs.writeFile(out,JSON.stringify(report,null,2)+"\n");console.log("FDA LEGACY PORTAL",report.status,report.downloads,report.errors)}
