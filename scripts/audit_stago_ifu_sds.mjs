import {chromium} from "playwright";
import fs from "node:fs/promises";
import path from "node:path";
import crypto from "node:crypto";
const source="https://ifu.stago.com/detail/";
const out="reports/regulated/ifu-sds-public-search.json";
const dir=process.env.STAGO_DOC_TEMP||"/tmp/stago-public-documents";
const priority=["00339","00333","00334","00311US","00322US","01139","00896","00539","00311","00322"];
const sds=JSON.parse(await fs.readFile("data/stago/sds/index.json","utf8"));
const refs=[...new Set([...priority,...sds.records.map(r=>r.catalogue_reference)])];
const report={as_of:new Date().toISOString(),source,scope:"US public country/REF search; bounded requests; no login or access bypass",requested_references:refs,attempts:[],documents:[],status:"not_verified"};
await fs.mkdir(dir,{recursive:true});
await fs.mkdir(path.dirname(out),{recursive:true});
const browser=await chromium.launch({headless:true,args:["--no-sandbox"]});
const page=await browser.newPage({acceptDownloads:true});
function diagnostic(p){return p.locator("select,input,button").evaluateAll(es=>es.map(e=>({tag:e.tagName,type:e.getAttribute("type"),name:e.getAttribute("name"),id:e.id,placeholder:e.getAttribute("placeholder"),value:e.tagName==="INPUT"&&e.type!=="hidden"?e.value:undefined,text:e.tagName==="BUTTON"?e.innerText:undefined,visible:!!(e.offsetWidth||e.offsetHeight||e.getClientRects().length),options:e.tagName==="SELECT"?Array.from(e.options).map(o=>({value:o.value,text:o.textContent.trim()})):undefined})).filter(x=>x.visible))}
try{
  const response=await page.goto(source,{waitUntil:"domcontentloaded",timeout:60000});
  if(!response||response.status()!==200||new URL(page.url()).hostname!=="ifu.stago.com")throw Error("Official portal unavailable");
  await page.waitForTimeout(1200);
  report.controls=await diagnostic(page);
  const select=page.locator("select:visible").first();
  if(await select.count()){
    const options=await select.locator("option").evaluateAll(es=>es.map(e=>({value:e.value,text:e.textContent.trim()})));
    const us=options.find(x=>/^(US|USA|United States(?: of America)?|Etats-Unis|États-Unis)$/i.test(x.text)||/^(US|USA)$/i.test(x.value));
    if(!us)throw Error("US country option not found");
    report.selected_country=us;
    await select.selectOption(us.value);
  }else{
    const button=page.getByRole("button",{name:/select your country/i});
    if(await button.count()!==1)throw Error("Public country menu not found");
    await button.click({timeout:10000});
    await page.waitForTimeout(350);
    const items=await page.locator("a:visible,button:visible,li:visible,[role=option]:visible").evaluateAll(es=>es.map(e=>({tag:e.tagName,role:e.getAttribute("role"),text:e.innerText.trim(),dataValue:e.getAttribute("data-value")})).filter(x=>x.text.length<90&&x.text.length>0));
    report.country_menu_choices=items.filter(x=>/united states|^US$|^USA$|états-unis|etats-unis/i.test(x.text));
    const exact=/^(US|USA|United States(?: of America)?|États-Unis|Etats-Unis)(?:\s*\(English\))?$/i;
    const target=page.getByText(exact,{exact:true}).filter({visible:true});
    if(await target.count()!==1)throw Error("US custom country choice missing or ambiguous: "+JSON.stringify(report.country_menu_choices));
    const selected=(await target.innerText()).trim();
    await target.click({timeout:10000});
    report.selected_country={text:selected,control:"custom public menu"};
  }
  await page.waitForTimeout(850);
  report.post_country_controls=await diagnostic(page);
  const visibleInputs=page.locator('input:visible:not([type=hidden]):not([type=submit]):not([type=button]):not([type=checkbox]):not([type=radio]):not([type=password])');
  if(await visibleInputs.count()!==1)throw Error("Unambiguous public reference input not found; inspect measured controls");
  const input=visibleInputs.first();
  const submit=page.locator('input[type=submit]:visible,button[type=submit]:visible').first();
  const beforeLinks=new Set(await page.locator("a[href]").evaluateAll(es=>es.map(e=>e.href)));
  for(const ref of refs){
    const a={reference_number:ref,market:"US",status:"not_verified",documents:[]};
    report.attempts.push(a);
    try{
      await input.fill(ref);
      if(await submit.count()&&await submit.isEnabled())await submit.click({timeout:10000});else await input.press("Enter");
      await page.waitForLoadState("domcontentloaded",{timeout:15000}).catch(()=>{});
      await page.waitForTimeout(1600);
      const body=(await page.locator("body").innerText()).slice(0,9000);
      if(/captcha|verify you are human|access denied|sign in to continue|too many requests/i.test(body)){a.status="access_restriction";report.stop_reason="Portal access restriction encountered; no bypass";break;}
      const links=await page.locator("a[href]:visible").evaluateAll(es=>es.map(e=>({href:e.href,label:e.innerText.trim(),title:e.getAttribute("title")||""})));
      const results=links.filter(x=>!beforeLinks.has(x.href)&&/^https:\/\/(?:ifu\.stago\.com|www\.stago\.com|www\.stago-us\.com)\//i.test(x.href)&&(/\.pdf(?:[?#]|$)/i.test(x.href)||/\b(?:IFU|SDS|MSDS|instructions for use|safety data sheet)\b/i.test(x.label+" "+x.title)));
      a.result_links=results.slice(0,20);
      if(!results.length){a.status="no_public_document_link_observed";a.result_message=body.split("\n").filter(x=>/no result|not found|no document|e-code first|lot number|enter.*code|select.*country/i.test(x)).slice(0,4);a.page_url=page.url();a.visible_link_labels=links.filter(x=>x.label&&x.label.length<120).map(x=>({label:x.label,href:x.href})).slice(0,25);continue;}
      for(const link of results.slice(0,8)){
        const doc={reference_number:ref,market:"US",source_url:link.href,source_label:link.label,document_status:"candidate_link_not_verified",product_document_identity_verified:false,ingredient_or_shipment_verified:false};
        try{
          const resp=await page.request.get(link.href,{timeout:30000,failOnStatusCode:false,maxRedirects:3});
          const mime=resp.headers()["content-type"]||"";
          const buffer=await resp.body();
          doc.http_status=resp.status();doc.final_url=resp.url();doc.content_type=mime;
          if(!resp.ok()||!/^https:\/\/(?:ifu\.stago\.com|www\.stago\.com|www\.stago-us\.com)\//i.test(resp.url())||buffer.length>25*1024*1024||buffer.subarray(0,5).toString()!=="%PDF-"){doc.document_status="source_not_verified_pdf";continue;}
          const sha=crypto.createHash("sha256").update(buffer).digest("hex");
          await fs.writeFile(path.join(dir,sha+".pdf"),buffer);
          Object.assign(doc,{source_sha256:sha,source_bytes:buffer.length,document_status:"public_pdf_downloaded_hashed_pending_identity"});
        }catch(err){doc.error=String(err).slice(0,300);}
        finally{a.documents.push(doc);report.documents.push(doc);}
      }
      a.status=a.documents.some(x=>x.source_sha256)?"public_pdf_downloaded_pending_identity":"links_observed_no_valid_pdf";
    }catch(err){a.status="public_search_failed";a.error=String(err).slice(0,300);if(/strict mode|Target page|Timeout|not visible/i.test(a.error)){report.stop_reason="Public form navigation changed; bounded stop";break;}}
    await page.waitForTimeout(700);
  }
  report.status=report.documents.some(x=>x.source_sha256)?"public_document_candidates_downloaded":"public_search_audited_no_verified_document";
}catch(err){report.error=String(err).slice(0,600);report.status="public_search_blocked_or_ambiguous";}
finally{
  await browser.close();
  report.references_attempted=report.attempts.length;
  report.original_pdfs_downloaded=new Set(report.documents.filter(x=>x.source_sha256).map(x=>x.source_sha256)).size;
  await fs.writeFile(out,JSON.stringify(report,null,2)+"\n");
  console.log("STAGO PUBLIC SEARCH",report.status,"attempted",report.references_attempted,"PDFs",report.original_pdfs_downloaded,report.error||report.stop_reason||"");
}
