/* Browser smoke tests for the deployed FDA cohort dashboard.
   Uses real, published static HTML/JSON. Does not assert trade liability.
*/
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {chromium}=require('playwright');

async function main(){
 const browser=await chromium.launch({headless:true});
 const errors=[];
 const page=await browser.newPage({viewport:{width:1600,height:960},deviceScaleFactor:1});
 page.on('pageerror',e=>errors.push(String(e)));
 page.on('console',msg=>{if(msg.type()==='error')errors.push('console: '+msg.text())});
 const url='https://jhennessy-pharm3r.github.io/ImportDemo/';
 const response=await page.goto(url,{waitUntil:'domcontentloaded',timeout:60000});
 assert.equal(response.status(),200,'Site must return HTTP 200');
 await page.waitForFunction(()=>document.querySelector('#metricRows')?.textContent==='89,155',null,{timeout:60000});
 const text=async id=>(await page.locator(id).textContent()).trim();
 assert.equal(await text('#metricRows'),'89,155');
 assert.equal(await text('#metricCountries'),'107');
 assert.equal(await text('#metricMfr'),'8,868');
 assert.match(await text('#dataPill'),/FULL FDA SOURCE COHORT/);
 assert.match(await text('#scopeInfo'),/FULL-ARCHIVE COUNTS/);
 assert.ok((await page.locator('#previewTable tbody tr').count())>0);
 fs.mkdirSync('screenshots',{recursive:true});
 await page.screenshot({path:'screenshots/importdemo-overview-desktop.png',fullPage:true});
 await page.locator('#countryFilter').selectOption('IN');
 await page.waitForFunction(()=>document.querySelector('#metricRows')?.textContent==='18,157');
 assert.equal(await text('#metricRows'),'18,157');
 await page.locator('#resetFilters').click();
 assert.equal(await text('#metricRows'),'89,155');
 await page.locator('#nav-records').click();
 assert.equal(await page.locator('#view-records').isVisible(),true);
 assert.ok((await page.locator('#recordTable tbody tr').count())>0,'Explorer should show sample detail records');
 await page.locator('#nav-tariff').click();
 assert.equal(await page.locator('#view-tariff').isVisible(),true);
 assert.match(await page.locator('#view-tariff').textContent(),/HTSUS/);
 await page.locator('#nav-overview').click();
 await page.setViewportSize({width:390,height:850});
 await page.screenshot({path:'screenshots/importdemo-overview-mobile.png',fullPage:true});
 assert.equal(await page.locator('#metricRows').textContent(),'89,155');
 if(errors.length)throw new Error('Browser errors: '+errors.join(' | '));
 console.log('PASS: live report, full FDA data, 107 countries, 8868 FEIs, India filter, explorer, tariff view, desktop and mobile screenshots');
 await browser.close();
}
main().catch(e=>{console.error(e.stack||e);process.exit(1)});
