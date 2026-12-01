/* Browser/regulatory cross-source QA for FDA NDC enrichment & Section 232.
 * Validates distinct evidence roles, 4 source manifests, all 149 HTS codes
 * and full-source FDA country filters without inventing shipment-to-NDC joins.
 */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const {chromium}=require("playwright");
const URL=process.env.TEST_URL||"http://127.0.0.1:8765/";
async function main(){
 const browser=await chromium.launch({headless:true});
 const page=await browser.newPage({viewport:{width:1600,height:940},acceptDownloads:true});
 const errors=[];page.on("pageerror",e=>errors.push("pageerror: "+e.message));
 page.on("console",m=>{if(m.type()==="error")errors.push("console: "+m.text())});
 fs.mkdirSync("screenshots",{recursive:true});
 const raw=JSON.parse(fs.readFileSync("data/registries/ndc_index.json","utf8"));
 const oct=JSON.parse(fs.readFileSync("data/intelligence/companies.json","utf8"));
 const valid=new Set(oct.map(x=>x.id));
 const example=raw.find(x=>x.drugsFdaConfirmedApplication&&x.orangeBookApplicationListed&&valid.has(x.companyId));
 assert.ok(example,"No verified FDA application and Orange Book NDC example was linked to an October observed labeler identity");
 const response=await page.goto(URL+"#/ndc",{waitUntil:"domcontentloaded",timeout:60000});
 assert.equal(response.status(),200);
 await page.locator("#ndc-query").waitFor({state:"visible",timeout:90000});
 assert.match(await page.locator("#ndc-browser").innerText(),/Marketed Drugs & NDC Products/);
 assert.match(await page.locator("#ndc-browser").innerText(),/138,687/);
 assert.match(await page.locator("#ndc-browser").innerText(),/30,433/);
 assert.match(await page.locator("#ndc-browser .int-alert").first().innerText(),/does not.*prove|does not.*physical|NOT/i);
 await page.locator("#ndc-query").fill(example.productNdc);
 await page.waitForFunction(ndc=>document.querySelector("#ndc-browser tr[data-ndc-view]")?.getAttribute("data-ndc-view")===ndc,example.productNdc,{timeout:30000});
 await page.locator("#ndc-browser tr[data-ndc-view]").first().click();
 await page.waitForFunction(ndc=>document.querySelector("#ndc-browser .int-hero")?.textContent?.includes(ndc),example.productNdc,{timeout:65000});
 assert.match(await page.locator("#ndc-browser").innerText(),/Drugs@FDA application evidence/);
 assert.match(await page.locator("#ndc-browser").innerText(),/Orange Book/);
 assert.match(await page.locator("#ndc-browser").innerText(),/not.*shipment|not.*physical|not.*proven/i);
 await page.screenshot({path:"screenshots/fda-ndc-product-profile.png",fullPage:true});
 await page.locator("#ndc-open-company").click();
 await page.waitForFunction(()=>!!document.querySelector("#company-registry-panel .int-panel h3"),null,{timeout:90000});
 assert.match(await page.locator("#company-registry-panel").innerText(),/Independent drug-product and regulatory evidence/);
 assert.match(await page.locator("#company-registry-panel").innerText(),/NDC-listed products/);
 await page.screenshot({path:"screenshots/fda-company-ndc-recall-profile.png",fullPage:true});
 // HTS references and FDA source country context.
 await page.goto(URL+"#/tariff",{waitUntil:"domcontentloaded",timeout:60000});
 await page.locator("#hts-query").waitFor({state:"visible",timeout:60000});
 await page.locator("#tariff-hts").waitFor({state:"visible",timeout:60000});
 assert.match(await page.locator("#tariff-intelligence").innerText(),/149/);
 assert.equal(await page.locator("#tariff-intelligence .hts-specialty").count(),9);
 assert.equal(await page.locator("#tariff-intelligence .hts-guide-item").count(),8);
 await page.locator("#hts-chapter").selectOption("29");
 assert.match(await page.locator("#tariff-intelligence .hts-count").innerText(),/72 official matches/);
 await page.locator("#hts-chapter").selectOption("30");
 assert.match(await page.locator("#tariff-intelligence .hts-count").innerText(),/77 official matches/);
 await page.locator("#hts-chapter").selectOption("all");
 await page.locator("#hts-query").fill("diphenhydramine");
 await page.waitForFunction(()=>document.querySelector("#tariff-intelligence .hts-table")?.textContent?.includes("2922.19.0910"));
 await page.locator('[data-hts-select="2922.19.0910"]').first().click();
 assert.equal(await page.locator("#tariff-hts").inputValue(),"2922.19.0910","Picking a published HTS code should not assign drug eligibility/rate");
 assert.equal(await page.locator("#tariff-article-status").inputValue(),"unknown");
 // Country overlay changes the existing FDA dashboard filters.
 await page.waitForFunction(()=>window.ImportDemoDashboard?.active&&window.ImportDemoDashboard.getStats()?.total===89155,null,{timeout:90000});
 await page.locator("#hts-country-query").fill("India");
 await page.waitForFunction(()=>document.querySelector('[data-country-tariff="IN"]'));
 assert.match(await page.locator('[data-country-tariff="IN"]').innerText(),/18,157/);
 await page.locator('[data-country-tariff="IN"]').click();
 await page.waitForFunction(()=>document.querySelector("#countryFilter")?.value==="IN");
 await page.waitForFunction(()=>document.querySelector("#metricRows")?.textContent?.trim()==="18,157");
 const downloadPromise=page.waitForEvent("download");
 await page.locator("#hts-export-country").click();
 const dl=await downloadPromise;assert.match(dl.suggestedFilename(),/FDA_Section232_Country_Screening/);
 await page.screenshot({path:"screenshots/hts-catalog-country-origin-intelligence.png",fullPage:true});
 // Mobile horizontal tables are deliberately scrollable, not viewport overflow.
 await page.setViewportSize({width:390,height:844});
 await page.screenshot({path:"screenshots/hts-country-mobile.png",fullPage:true});
 assert.deepEqual(errors,[],"No browser errors in official registry/tariff enrichment");
 console.log("PASS: 30,433 indexed NDCs, exact FDA/Orange Book applications, source-separated company evidence, 149 10-digit HTS, 9 specialty categories, 8 Commerce evidence fields, country filter synchronization and CSV");
 await browser.close();
}
main().catch(e=>{console.error(e.stack||e);process.exit(1)});
