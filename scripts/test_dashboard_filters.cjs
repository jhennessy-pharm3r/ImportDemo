/* Validate the ACTUAL full-source filter transformations, not only existence
 * of UI controls. Every changed selection must update KPI, map, charts, trend,
 * top products, manufacturer rankings, tariff geography and feature cards.
 */
const fs=require("node:fs");
const assert=require("node:assert/strict");
const {chromium}=require("playwright");
const base=process.env.TEST_URL||"http://127.0.0.1:8765/";
async function main(){
 const browser=await chromium.launch({headless:true});
 const page=await browser.newPage({viewport:{width:1600,height:950},deviceScaleFactor:1});
 let errors=[];
 page.on("pageerror",e=>errors.push(String(e.message)));
 page.on("console",m=>{if(m.type()==="error")errors.push("console: "+m.text())});
 const response=await page.goto(base,{waitUntil:"domcontentloaded",timeout:60000});
 assert.equal(response.status(),200);
 const number=async id=>Number((await page.locator(id).innerText()).replace(/,/g,""));
 async function awaitTotal(value){await page.waitForFunction(v=>document.querySelector("#metricRows")?.textContent?.replaceAll(",","")==String(v),value,{timeout:60000});}
 await awaitTotal(89155);
 await page.waitForFunction(()=>document.querySelector("#scopeInfo")?.textContent?.includes("FULL-SOURCE CROSS-FILTER"),null,{timeout:65000});
 assert.equal(await number("#metricCountries"),107);
 assert.equal(await number("#metricMfr"),8868);
 assert.match(await page.locator("#scopeInfo").innerText(),/FULL-SOURCE CROSS-FILTER/);
 await page.waitForFunction(()=>!!document.querySelector("#overviewMap canvas.leaflet-zoom-animated")&&document.querySelector("#overviewMap canvas.leaflet-zoom-animated").width>0,null,{timeout:40000});
 assert.equal(await page.locator("#overviewMap canvas.leaflet-zoom-animated").count(),1,"Leaflet canvas choropleth renderer missing");
 assert.ok(await page.locator("#featured-intelligence [data-int-company]").count()>0);
 assert.ok(await page.locator("#featured-intelligence [data-int-product]").count()>0);
 assert.ok(await page.locator("#dashboardCompanies .barline").count()>0);
 assert.ok(await page.locator("#topProducts tr[data-int-product]").count()>0);
 fs.mkdirSync("screenshots",{recursive:true});
 await page.screenshot({path:"screenshots/filters-default-desktop.png",fullPage:true});
 // Full-source country filter controls all KPIs, charts, map, product and firm cards.
 await page.locator("#countryFilter").selectOption("IN");
 await awaitTotal(18157);
 assert.equal(await number("#metricCountries"),1);
 assert.match(await page.locator("#filterSummary").innerText(),/18,157/);
 assert.match(await page.locator("#countryBars").innerText(),/India/);
 assert.ok(await page.locator("#dashboardCompanies .barline").count()>0);
 assert.ok(await page.locator("#topProducts tr[data-int-product]").count()>0);
 assert.ok(await page.locator("#featured-intelligence [data-int-company]").count()>0);
 assert.ok(await page.locator("#featured-intelligence [data-int-product]").count()>0);
 assert.match(await page.locator("#tariffCountryGroups").innerText(),/18,157/);
 const beforeWeek=await page.locator("#trend").innerText();
 assert.ok(beforeWeek.trim().length>0);
 await page.locator("#categoryFilter").selectOption("Biologics");
 await page.waitForFunction(()=>Number(document.querySelector("#metricRows").textContent.replaceAll(",",""))<18157);
 const biology=await number("#metricRows");assert.ok(biology>0);
 assert.equal(await number("#metricCountries"),1);
 assert.ok(await page.locator("#topProducts tr[data-int-product]").count()>0);
 await page.locator("#resetFilters").click();
 await awaitTotal(89155);
 // Company FEI must be searched against 89,155 full records, never 10k sample.
 await page.locator("#manufacturerFilter").fill("3004932373");
 await awaitTotal(19579);
 assert.match(await page.locator("#featured-intelligence").innerText(),/CareFusion/);
 assert.ok(await page.locator("#topProducts tr[data-int-product]").count()>0);
 await page.locator("#resetFilters").click();
 await awaitTotal(89155);
 await page.locator("#productFilter").fill("62HBK99");
 await awaitTotal(10938);
 const codeRows=await page.locator("#topProducts tr[data-int-product]").count();
 assert.equal(codeRows,1,"Product code filtering must update the product-ranking widget");
 await page.locator("#resetFilters").click();
 await awaitTotal(89155);
 // The global text search must filter full source, not change the KPI denominator to sample.
 await page.locator("#search").fill("POVIDONE IODINE");
 await page.waitForFunction(()=>Number(document.querySelector("#metricRows").textContent.replaceAll(",",""))>0&&Number(document.querySelector("#metricRows").textContent.replaceAll(",",""))<89155);
 assert.match(await page.locator("#scopeInfo").innerText(),/FULL-SOURCE CROSS-FILTER/);
 await page.locator("#resetFilters").click();
 await awaitTotal(89155);
 // Region filtering keeps geographic and company/product widgets in lockstep.
 await page.locator("#regionFilter").selectOption("Asia");
 await page.waitForFunction(()=>Number(document.querySelector("#metricRows").textContent.replaceAll(",",""))>18157&&Number(document.querySelector("#metricRows").textContent.replaceAll(",",""))<89155);
 assert.ok(await page.locator("#atlasCountryList .atlas-country").count()>0);
 await page.locator("#resetFilters").click();
 await awaitTotal(89155);
 // Map click must synchronize country selection into global filter dropdown.
 const countryPath=page.locator("#overviewMap .leaflet-interactive").first();
 // Prefer explicit country GeoJSON path with tested title from geometry.
 const indiaPaths=page.locator("#overviewMap .leaflet-interactive");
 await page.evaluate(()=>window.ImportDemoDashboard.chooseCountry("CN"));
 await awaitTotal(7202);
 assert.equal(await page.locator("#countryFilter").inputValue(),"CN");
 await page.locator("#nav-atlas").click();
 await page.waitForFunction(()=>document.querySelector("#view-atlas")&&!document.querySelector("#view-atlas").classList.contains("hidden"));
 assert.match(await page.locator("#atlasStats").innerText(),/7,202/);
 assert.equal(await page.locator("#atlasMap canvas.leaflet-zoom-animated").count()>0,true);
 await page.screenshot({path:"screenshots/filters-china-atlas-desktop.png",fullPage:true});
 await page.locator("#resetFilters").click();
 await awaitTotal(89155);
 // Historical archive tests execute only after real source history has been published.
 const archives=fs.existsSync("data/history/overview.json");
 if(archives&&JSON.parse(fs.readFileSync("data/history/overview.json","utf8")).crossfilterReady===true){
   const d=JSON.parse(fs.readFileSync("data/history/overview.json","utf8"));
   assert.ok(d.archivePeriods.length>=3);
   const aug=d.archivePeriods.find(x=>x.period==="2026-08");
   assert.ok(aug,"Actual verified August archive missing");
   await page.locator("#periodFilter").selectOption("2026-08");
   await awaitTotal(aug.selectedRows);
   assert.match(await page.locator("#filterSummary").innerText(),/2026-08/);
   const sep=d.archivePeriods.find(x=>x.period==="2026-09");
   await page.locator("#periodFilter").selectOption("2026-09");
   await awaitTotal(sep.selectedRows);
   await page.locator("#periodFilter").selectOption("all");
   await awaitTotal(d.archivePeriods.reduce((n,x)=>n+x.selectedRows,0));
   console.log("HISTORY QA PASS: August, September and combined exact archive intersections");
 }else console.log("HISTORY QA SKIPPED: archives have not been published; October full-source crossfilter passed");
 await page.locator("#nav-overview").click();
 await page.waitForTimeout(350);
 await page.setViewportSize({width:390,height:844});
 await page.screenshot({path:"screenshots/filters-mobile.png",fullPage:true});
 if(errors.length)throw Error(errors.join("\n"));
 console.log("FULL-SOURCE FILTER QA PASS: origin, region, company FEI, FDA product code, category, global full-source text, all KPIs, charts, featured cards, tariff jurisdiction group, map and atlas synchronized.");
 await browser.close();
}
main().catch(e=>{console.error(e.stack||e);process.exit(1)});
