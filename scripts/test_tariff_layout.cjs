/* Visual and functional regression checks for Section 232 desktop layout.
 * Layout tests deliberately separate presentation from the conditional legal
 * screen; no FDA records are assigned customs duty rates.
 */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const {chromium}=require("playwright");
const base=process.env.TEST_URL||"http://127.0.0.1:8765/";
async function main(){
 const browser=await chromium.launch({headless:true});
 const page=await browser.newPage({viewport:{width:1600,height:1000},deviceScaleFactor:1});
 const errors=[];
 page.on("pageerror",e=>errors.push(e.message));
 page.on("console",m=>{if(m.type()==="error")errors.push("console: "+m.text())});
 fs.mkdirSync("screenshots",{recursive:true});
 const views=[{width:1600,height:1000,columns:4,sources:3},{width:1440,height:900,columns:4,sources:3},{width:1280,height:900,columns:2,sources:3},{width:1024,height:900,columns:2,sources:2},{width:768,height:900,columns:2,sources:2},{width:390,height:844,columns:1,sources:1}];
 for(const view of views){
  await page.setViewportSize(view);
  const response=await page.goto(base+"#/tariff",{waitUntil:"domcontentloaded",timeout:60000});
  if(response)assert.equal(response.status(),200);
  else assert.equal(new URL(page.url()).hash,"#/tariff","Hash-only navigation must preserve the tariff route");
  await page.locator("#tariff-hts").waitFor({state:"visible",timeout:60000});
  await page.locator("#tariff-reference-heading").waitFor({state:"visible",timeout:60000});
  const measured=await page.evaluate(()=>{
   const rect=id=>{const r=document.querySelector(id).getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,right:r.right,bottom:r.bottom}};
   return {
    docWidth:document.documentElement.scrollWidth,
    viewport:innerWidth,
    page:rect("#view-tariff"),
    inputGrid:rect(".tariff-field-grid"),
    fields:[...document.querySelectorAll(".tariff-field-grid>.tariff-field")].map(x=>({x:x.getBoundingClientRect().x,y:x.getBoundingClientRect().y,width:x.getBoundingClientRect().width})),
    screen:rect(".tariff-screen-card"),
    reference:rect(".tariff-reference-card"),
    verify:rect(".tariff-confirm"),
    action:rect("#tariff-check"),
    statCount:document.querySelectorAll(".tariff-stat-grid>.tariff-stat").length,
    sourceCards:[...document.querySelectorAll(".tariff-sourcegrid>.sourcecard")].map(x=>({x:x.getBoundingClientRect().x,y:x.getBoundingClientRect().y,width:x.getBoundingClientRect().width,height:x.getBoundingClientRect().height,bottom:x.getBoundingClientRect().bottom})),
    gridColumns:getComputedStyle(document.querySelector(".tariff-field-grid")).gridTemplateColumns.split(" ").filter(Boolean).length,
    sourceGridColumns:getComputedStyle(document.querySelector(".tariff-sourcegrid")).gridTemplateColumns.split(" ").filter(Boolean).length,
    fieldInputSizes:[...document.querySelectorAll(".tariff-field-grid input,.tariff-field-grid select")].map(x=>({width:x.getBoundingClientRect().width,parent:x.parentElement.getBoundingClientRect().width})),
   };
  });
  assert.ok(measured.docWidth<=view.width+2,"Page has horizontal overflow at "+view.width+"px: "+JSON.stringify(measured));
  assert.equal(measured.gridColumns,view.columns,"Tariff field column count at "+view.width);
  assert.equal(measured.statCount,3);
  assert.equal(measured.sourceCards.length,5);
  assert.ok(measured.screen.width>0&&measured.reference.width>0);
  for(const el of measured.fieldInputSizes)assert.ok(el.width>140&&el.width<=el.parent+2,"Tariff input clipping at "+view.width);
  if(view.width>=1440){
   assert.ok(measured.page.width>1000,"Tariff page constrained to the old 970px column at "+view.width);
   assert.ok(measured.fields.every(v=>Math.abs(v.y-measured.fields[0].y)<5),"Desktop tariff input row not aligned");
   assert.ok(measured.sourceCards.slice(0,3).every(v=>Math.abs(v.y-measured.sourceCards[0].y)<5),"Desktop source cards row 1 misaligned");
   assert.ok(measured.sourceCards[3].y>measured.sourceCards[0].bottom-4,"Source references should show balanced second row");
   assert.ok(Math.abs(measured.sourceCards[3].y-measured.sourceCards[4].y)<5,"Source references row 2 misaligned");
  }
  if(view.width<=760){
   assert.ok(measured.fields[1].y>measured.fields[0].y,"Mobile tariff controls must stack vertically");
   assert.ok(measured.sourceCards[1].y>measured.sourceCards[0].y,"Mobile references must stack vertically");
  }
  if([1600,1024,390].includes(view.width)){
   await page.screenshot({path:"screenshots/tariff-"+view.width+"px.png",fullPage:true});
  }
  console.log("PASS tariff responsive layout",view.width,measured.page.width,view.columns+" control columns");
 }
 await page.setViewportSize({width:1600,height:1000});
 await page.goto(base+"#/tariff",{waitUntil:"domcontentloaded"});
 await page.locator("#tariff-hts").waitFor();
 await page.locator("#tariff-hts").fill("3002.13.0010");
 await page.locator("#tariff-origin").fill("IN");
 await page.locator("#tariff-entry-date").fill("2026-12-01");
 await page.locator("#tariff-article-status").selectOption("patented");
 await page.locator("#tariff-verified").check();
 await page.locator("#tariff-check").click();
 assert.match(await page.locator("#tariff-result").textContent(),/100% COMBINED/);
 await page.locator("#tariff-origin").fill("IE");
 await page.locator("#tariff-check").click();
 assert.match(await page.locator("#tariff-result").textContent(),/15% COMBINED/);
 await page.locator("#tariff-origin").fill("GB");
 await page.locator("#tariff-check").click();
 assert.match(await page.locator("#tariff-result").textContent(),/0% additional Section 232/);
 await page.locator("#tariff-hts").fill("");
 await page.locator("#tariff-check").click();
 assert.match(await page.locator("#tariff-result").textContent(),/HTSUS classification required/);
 await page.screenshot({path:"screenshots/tariff-1600px-validated-screen.png",fullPage:true});
 assert.deepEqual(errors,[],"Uncaught browser exceptions or script failures");
 console.log("PASS: tariff desktop and mobile layouts, input alignment, page overflow and original scenario treatments");
 await browser.close();
}
main().catch(e=>{console.error(e.stack||e);process.exit(1)});
