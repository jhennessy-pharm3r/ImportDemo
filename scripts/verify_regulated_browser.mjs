import assert from "node:assert/strict";
import fs from "node:fs/promises";
import { chromium } from "playwright";

/** Source-backed browser verification of the standalone Regulated Materials module. */
const base = process.env.DEMO_BASE_URL || "http://127.0.0.1:8000/";
const out = process.env.DEMO_QA_DIR || "qa-regulated-materials";
await fs.mkdir(out, { recursive: true });
const browser = await chromium.launch({ headless: true, args: ["--no-sandbox"] });
const issues = [], findings = [];
try {
  const page = await browser.newPage({viewport: {width: 1440,height: 900}, deviceScaleFactor: 1});
  page.on("pageerror", error => issues.push("JS: "+error.message));
  page.on("console", msg => { if(msg.type()==="error")issues.push("Console: "+msg.text()); });
  await page.goto(base+"regulated-materials.html#/overview",{waitUntil:"domcontentloaded",timeout:60000});
  await page.locator(".stat").first().waitFor({timeout:45000});
  const heading = await page.locator("#heading").innerText();
  assert.match(heading,/Regulated materials overview/i);
  const counts = await page.locator(".stat b").allInnerTexts();
  assert.ok(counts.some(x=>/[0-9]/.test(x)),"No verified counts in overview");
  await page.locator("#countryMap").waitFor({state:"visible",timeout:20000});
  const map = page.locator("#countryMap .leaflet-overlay-pane svg path").first();
  await map.waitFor({state:"attached",timeout:20000});
  const countryPathCount=await page.locator("#countryMap .leaflet-overlay-pane svg path").count();
  assert.ok(countryPathCount>=20, "Expected actual rendered Leaflet country SVG paths");
  await page.screenshot({path:out+"/overview-desktop.png",fullPage:true});
  findings.push({view:"overview",kpis:counts,has_map:true});
  await page.locator('a[data-tab="products"]').click();
  await page.waitForURL(/#\/products/,{timeout:10000});
  await page.locator("#q").fill("00339");
  await page.waitForTimeout(400);
  assert.match(await page.locator("#tab-view").innerText(),/DRVV Screen 2/i);
  await page.locator('button[data-product="00339"]').first().click();
  assert.match(await page.locator("#tab-view").innerText(),/Manufacturer catalogue reference/i);
  assert.match(await page.locator("#tab-view").innerText(),/00339/);
  await page.screenshot({path:out+"/products-drillthrough.png",fullPage:true});
  findings.push({view:"products",filter:"00339",detail:"verified commercial catalogue reference"});
  assert.match(await page.locator("#tab-view").innerText(),/Taverny/i);
  assert.match(await page.locator("#tab-view").innerText(),/AccessGUDID/i);
  await page.locator('a[data-tab="company"]').click();
  assert.equal(new URL(page.url()).searchParams.get("product"),"00339");
  assert.match(await page.locator("#tab-view").innerText(),/Taverny/i);
  const downloadPromise=page.waitForEvent("download");
  await page.locator("#export-json").click();
  const download=await downloadPromise;
  const exported=JSON.parse(await fs.readFile(await download.path(),"utf8"));
  assert.equal(exported.filters.product,"00339");
  assert.ok(exported.declared_manufacturing_sites.some(x=>x.reference_number==="00339"));
  assert.ok(exported.exact_fei_contextual_import_lines.every(x=>!x.specific_commercial_product_verified));
  const csvPromise=page.waitForEvent("download");await page.locator("#export-csv").click();
  const csv=await csvPromise;assert.match(await fs.readFile(await csv.path(),"utf8"),/record_type,record_identifier,role,record_json/);
  await page.locator("#clear").click();
  assert.equal(new URL(page.url()).searchParams.get("product"),null);
  findings.push({view:"company",persistent_product_filter:true,filtered_csv_and_json_export:true});
  await page.locator('a[data-tab="materials"]').click();
  await page.waitForURL(/#\/materials/,{timeout:10000});
  await page.locator('[data-material="mat-human-plasma"]').click();
  assert.match(await page.locator("#materialDetail").innerText(),/Pool Norm/i);
  await page.screenshot({path:out+"/materials-evidence.png",fullPage:true});
  findings.push({view:"materials",human_plasma_source_record:true});
  await page.locator('a[data-tab="dea"]').click();
  assert.match(await page.locator("#tab-view").innerText(),/Barbital/i);
  assert.match(await page.locator("#tab-view").innerText(),/2145/i);
  await page.screenshot({path:out+"/dea-regulatory.png",fullPage:true});
  await page.locator('a[data-tab="imports"]').click();
  const t=await page.locator("#tab-view").innerText();
  assert.match(t,/2016-01/);assert.match(t,/2026-10/);
  assert.match(t,/not verified|none verified|unverified/i);
  await page.screenshot({path:out+"/imports-audit.png",fullPage:true});
  await page.locator('a[data-tab="company"]').click();
  await page.locator("#country").selectOption("FR");
  assert.match(new URL(page.url()).search,/country=FR/);
  const tabletxt=await page.locator("#tab-view").innerText();
  assert.match(tabletxt,/Taverny/i);
  const current=page.url();
  await page.goBack();
  assert.notEqual(page.url(),current,"Browser back failed to navigate filter selection");
  findings.push({view:"company",countryFilter:"FR",url_state:true,back_navigation:true});
  await page.locator('a[data-tab="timeline"]').click();
  assert.ok(await page.locator(".event").count()<=20);
  if(await page.locator('[data-page="1"]').isEnabled()){await page.locator('[data-page="1"]').click();assert.match(await page.locator(".pagination").innerText(),/Page 2/);}
  findings.push({view:"timeline",pagination:true});
  await page.locator('a[data-tab="sources"]').click();
  assert.match(await page.locator("#tab-view").innerText(),/source coverage/i);
  await page.screenshot({path:out+"/source-coverage.png",fullPage:true});
  findings.push({view:"sources",source_quality_table:true});
  const routes=["overview","company","products","materials","dea","animal","imports","timeline","sources","stago"];
  await page.locator("#clear").click();
  for(const width of [1440,768,390]){
    await page.setViewportSize({width,height:900});
    for(const route of routes){
      await page.locator('a[data-tab="'+route+'"]').click();
      await page.waitForURL("**#/"+route);
      await page.waitForTimeout(180);
      const state=await page.evaluate(()=>({overflow:document.documentElement.scrollWidth-innerWidth,text:document.querySelector("#tab-view")?.innerText?.length||0}));
      assert.ok(state.text>100,route+" blank at "+width);
      assert.ok(state.overflow<=4,route+" overflow "+state.overflow+"px at "+width);
      await page.screenshot({path:out+"/"+route+"-"+width+".png",fullPage:true});
      findings.push({view:route,viewport:width,horizontal_overflow_px:state.overflow});
    }
  }
  const mobile = await browser.newPage({viewport:{width:390,height:844},deviceScaleFactor:1,isMobile:true,hasTouch:true});
  mobile.on("pageerror",e=>issues.push("Mobile JS: "+e.message));
  await mobile.goto(base+"regulated-materials.html#/overview",{waitUntil:"domcontentloaded",timeout:60000});
  await mobile.locator(".stat").first().waitFor({timeout:45000});
  await mobile.screenshot({path:out+"/overview-mobile.png",fullPage:true});
  const overflow=await mobile.evaluate(()=>document.documentElement.scrollWidth-window.innerWidth);
  assert.ok(overflow<=4, "Mobile horizontal overflow "+overflow+"px");
  findings.push({view:"mobile",horizontal_overflow_px:overflow});
  await mobile.close();
  await page.close();
  const scriptIssues=issues.filter(x=>x.startsWith("JS:")||x.startsWith("Mobile JS:")||x.startsWith("Console:"));
  assert.equal(scriptIssues.length,0,"JavaScript errors: "+scriptIssues.join("; ").slice(0,1500));
  const report={status:"PASS",base,at:new Date().toISOString(),findings,issues,screenshots:[
    "overview-desktop.png","products-drillthrough.png","materials-evidence.png",
    "dea-regulatory.png","imports-audit.png","source-coverage.png","overview-mobile.png"]};
  await fs.writeFile(out+"/report.json",JSON.stringify(report,null,2));
  console.log(JSON.stringify(report,null,2));
}catch(error){
  const report={status:"FAIL",message:String(error),issues,findings};
  await fs.writeFile(out+"/report.json",JSON.stringify(report,null,2));
  throw error;
}finally{await browser.close();}
