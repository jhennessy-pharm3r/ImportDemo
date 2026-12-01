/* Pharm3r Company & Product Intelligence.
 * Full FDA W40-43 source intersections, never inferred from sampled rows.
 * Profiles describe FDA-reported identities and commodity codes, NOT a
 * confirmed NDA/NDC, API manufacturer or corporate ownership relationship.
 */
(()=>{
"use strict";
const base="data/intelligence/";
const el=id=>document.getElementById(id);
const esc=v=>String(v??"").replace(/[&<>"']/g,ch=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch]));
const num=n=>Number(n||0).toLocaleString("en-US");
const fname="https://datadashboard.fda.gov/oii/cd/imports-shipment-details.htm";
const productBuilder="https://www.fda.gov/industry/import-program-tools/product-codes-and-product-code-builder";
const names={};
const country=c=>{if(!c||c==="Unknown")return "Unknown";if(names[c])return names[c];try{const n=new Intl.DisplayNames(["en"],{type:"region"}).of(c);return names[c]=n===c?c:n+" ("+c+")"}catch(e){return c}};
let companies=[],products=[],manifest=null,loaded=false,loading=null,routing=false,masterLoaded=false;
let officialLabels=null,labelPromise=null;
let companyFilter="",productFilter="",companyPage=0,productPage=0,companyCountry="",productCat="";
const companyMap=new Map(),productMap=new Map(),cache=new Map();
const size=28;
function url(path){location.hash="#/"+path}
async function getJson(path){
  const response=await fetch(base+path,{cache:"no-cache"});
  if(!response.ok)throw Error(path+" returned HTTP "+response.status);
  return response.json();
}
async function ensure(){
 if(loaded)return;
 if(loading)return loading;
 const baseline=Promise.all([getJson("manifest.json"),getJson("companies.json"),getJson("products.json")]);
 const master=Promise.all([
  fetch("data/history/overview.json",{cache:"no-cache"}).then(r=>r.ok?r.json():null),
  fetch("data/history/master_manifest.json",{cache:"no-cache"}).then(r=>r.ok?r.json():null),
  fetch("data/history/master_companies.json",{cache:"no-cache"}).then(r=>r.ok?r.json():null),
  fetch("data/history/master_products.json",{cache:"no-cache"}).then(r=>r.ok?r.json():null)
 ]).then(([overview,m,c,p])=>{
  if(!overview?.crossfilterReady||!m||!Array.isArray(c)||!Array.isArray(p))return null;
  const count=overview.archivePeriods.reduce((n,x)=>n+x.selectedRows,0);
  if(m.selectedFdaProductLineRows!==count||c.length!==overview.distinctCompanyIdentities||p.length!==overview.distinctFdaCodes)
   throw Error("Longitudinal company/product source manifest mismatches verified FDA archives");
  if(c.reduce((n,x)=>n+x.count,0)!==count||p.reduce((n,x)=>n+x.count,0)!==count)
   throw Error("Longitudinal company/product row totals fail reconciliation");
  if(new Set(c.map(x=>x.id)).size!==c.length||new Set(p.map(x=>x.code)).size!==p.length)
   throw Error("Duplicate source identities in verified longitudinal directory");
  return {manifest:m,companies:c,products:p};
 }).catch(e=>{console.warn("Longitudinal directory unavailable; keeping verified October index",e.message);return null});
 loading=Promise.all([baseline,master]).then(([old,longitudinal])=>{
   const [m,c,p]=old;
   if(!m.totalFDAProductLineRecords||!Array.isArray(c)||!Array.isArray(p))
    throw Error("Invalid October verified FDA intelligence index");
   if(longitudinal){
    manifest={...longitudinal.manifest,
      totalFDAProductLineRecords:longitudinal.manifest.selectedFdaProductLineRows,
      uniqueFeis:longitudinal.manifest.manufacturerFeis};
    companies=longitudinal.companies;products=longitudinal.products;masterLoaded=true;
   }else{manifest=m;companies=c;products=p;masterLoaded=false}
   companyMap.clear();productMap.clear();
   companies.forEach(x=>companyMap.set(x.id,x));
   products.forEach(x=>productMap.set(x.code,x));
   loaded=true;
 }).catch(err=>{loading=null;throw err});
 return loading;
}
function stat(label,value){return '<div class="int-stat"><span>'+esc(label)+'</span><strong>'+esc(value)+'</strong></div>'}
function tag(label,style=""){return '<span class="int-tag '+style+'">'+esc(label)+'</span>'}
function heading(title,subtitle){return '<div class="int-hero"><div><div class="int-kicker">FDA Import Intelligence / Aug–Oct 2026</div><h2>'+esc(title)+'</h2><p>'+esc(subtitle)+'</p></div>'+tag("Official FDA source","")+'</div>'}
function breadcrumb(kind,slug){
  return '<div class="int-breadcrumb"><button data-back="'+esc(kind)+'">← Back to '+(kind==="companies"?"company directory":"product directory")+'</button><span>/</span><span>'+esc(slug)+'</span></div>';
}
function bars(obj,pretty,limit=8){
  const list=Object.entries(obj||{}).sort((a,b)=>b[1]-a[1]).slice(0,limit);
  if(!list.length)return '<div class="int-skeleton">No reported source observations</div>';
  const top=list[0][1]||1;
  return list.map(([k,n])=>'<div class="barline"><span class="name" title="'+esc(pretty(k))+'">'+esc(pretty(k))+'</span><div class="bartrack"><div class="barfill" style="width:'+Math.max(2,Math.round(100*n/top))+'%"></div></div><span class="barvalue">'+num(n)+'</span></div>').join("");
}
function group(edges,ix){const counts=new Map();edges.forEach(x=>counts.set(x[ix],(counts.get(x[ix])||0)+x[5]));return [...counts.entries()].sort((a,b)=>b[1]-a[1])}
function intoObj(pairs){return Object.fromEntries(pairs)}
function linksTable(headers,rows,attr){
  if(!rows.length)return '<div class="int-skeleton">No associations in verified FDA cohort</div>';
  return '<div class="int-table"><table><thead><tr>'+headers.map(x=>'<th>'+esc(x)+'</th>').join("")+'</tr></thead><tbody>'+
    rows.map(x=>'<tr '+(attr?attr(x):'')+'>'+x.cells.map(v=>'<td>'+v+'</td>').join("")+'</tr>').join("")+'</tbody></table></div>';
}
function pager(id,total,page,kind){
  if(total<=size)return "";
  const pages=Math.ceil(total/size);
  return '<div class="int-pager"><span>'+num(total)+' matching entries · page '+(page+1)+' of '+pages+'</span><div><button data-pager="'+kind+'" data-delta="-1" '+(page===0?'disabled':'')+'>Previous</button> <button data-pager="'+kind+'" data-delta="1" '+(page>=pages-1?'disabled':'')+'>Next</button></div></div>';
}
function directory(kind){
  const companiesView=kind==="companies",where=el("int-"+kind),all=companiesView?companies:products,filter=companiesView?companyFilter:productFilter,cat=companiesView?companyCountry:productCat;
  const page=companiesView?companyPage:productPage;
  const shared=window.ImportDemoDashboard?.active?window.ImportDemoDashboard.getStats():null;
  const selectedTotal=x=>shared?(companiesView?(shared.companies.get(x.id)||0):(shared.codes.get(x.code)||0)):x.count;
  const filtered=all.filter(x=>{
    if(shared&&!selectedTotal(x))return false;
    const hay=companiesView?([x.name,x.fei,...(x.alternateReportedNames||[]).map(a=>a.name)].join(" ").toLowerCase()):([x.code,x.description,x.category,...(x.alternateDescriptions||[]).map(a=>a.description)].join(" ").toLowerCase());
    return (!filter||hay.includes(filter.toLowerCase()))&&(!cat||(companiesView?x.reportedCountry===cat:x.category===cat));
  });
  if(shared)filtered.sort((a,b)=>selectedTotal(b)-selectedTotal(a));
  const fixedPage=Math.max(0,Math.min(page,Math.ceil(filtered.length/size)-1));
  if(companiesView)companyPage=fixedPage;else productPage=fixedPage;
  const options=companiesView?[...new Set(companies.map(x=>x.reportedCountry))].sort():[...new Set(products.map(x=>x.category))].sort();
  const opt='<option value="">'+(companiesView?"All reported manufacturer countries":"All FDA industry categories")+'</option>'+options.map(x=>'<option value="'+esc(x)+'" '+(x===cat?'selected':'')+'>'+esc(companiesView?country(x):x)+'</option>').join("");
  const visible=filtered.slice(fixedPage*size,(fixedPage+1)*size);
  const rows=visible.map(x=>{
    if(companiesView)return {id:x.id,cells:[
       '<strong>'+esc(x.name)+'</strong><div class="int-small">'+esc(x.identityStatus)+'</div>',
       esc(x.fei||'Unresolved'),esc(country(x.reportedCountry)),
       '<strong>'+num(selectedTotal(x))+'</strong>',num(x.productCodeCount),tag("View profile")]
    };
    return {id:x.code,cells:[
      '<strong>'+esc(x.code)+'</strong>',esc(x.description),esc(x.category),
      '<strong>'+num(selectedTotal(x))+'</strong>',num(x.feiCount),tag("View profile")]
    };
  });
  const note=(shared?"GLOBAL FILTERS ACTIVE: This directory and all visible counts are narrowed to the same source records as the map and dashboard. ":"")+(companiesView?"Every indexed FEI and separately flagged no-FEI identity is represented. Legal parents and subsidiary relationships are NOT inferred.":"FDA product codes are commodity classifications, not confirmed NDC products or API identities.");
  const table=linksTable(companiesView?["FDA manufacturer","FEI","Country","FDA lines","Codes","Detail"]:["FDA code","Reported description","Category","FDA lines","FEIs","Detail"],rows,
       x=>'data-int-'+(companiesView?'company':'product')+'="'+esc(x.id)+'"');
  where.innerHTML=heading(companiesView?"Company intelligence":"Product-code intelligence",
    companiesView?"Investigate FDA-reported manufacturers, facilities and product-code intersections.":"Trace FDA product classifications to the manufacturers and countries observed in the same original records.")+
    '<div class="int-wrap"><div class="int-stats">'+
    stat(companiesView?"Matched manufacturer identities":"Matched FDA product codes",num(filtered.length))+
    stat("FDA product-line observations",num(shared?shared.total:manifest.totalFDAProductLineRecords))+
    stat(companiesView?"FEIs with observed activity":"Observed manufacturer FEIs",num(shared?shared.distinctFeis:manifest.uniqueFeis))+
    stat("Source integrity",shared?(window.ImportDemoDashboard.filters.period==="all"?"Verified FDA periods":window.ImportDemoDashboard.filters.period):"4 verified weeks")+
    '</div><div class="int-alert">'+esc(note)+'</div>'+
    '<div class="int-searchbox"><input type="search" id="int-query-'+kind+'" value="'+esc(filter)+'" placeholder="'+(companiesView?"Search manufacturer, alias or FEI":"Search code, product description or category")+'" aria-label="Search '+kind+'"><select id="int-filter-'+kind+'" aria-label="Filter '+kind+'">'+opt+'</select><span class="int-count">'+num(filtered.length)+' matches</span></div>'+
    table+pager(kind,filtered.length,fixedPage,kind)+'</div>';
  el("int-query-"+kind).addEventListener("input",e=>{
    if(companiesView){companyFilter=e.target.value;companyPage=0}else{productFilter=e.target.value;productPage=0}directory(kind);
    const input=el("int-query-"+kind);input.focus();input.setSelectionRange(input.value.length,input.value.length);
  });
  el("int-filter-"+kind).addEventListener("change",e=>{if(companiesView){companyCountry=e.target.value;companyPage=0}else{productCat=e.target.value;productPage=0}directory(kind)});
}
async function shardFor(kind,id){
  const obj=kind==="companies"?companyMap.get(id):productMap.get(id);
  if(!obj)throw Error("Profile identity not found in verified cohort");
  const name=(kind==="companies"?"company-links/":"product-links/")+obj.shard+".json";
  if(!cache.has(name))cache.set(name,getJson(name).catch(e=>{cache.delete(name);throw e}));
  const records=await cache.get(name);
  return records.filter(x=>x[kind==="companies"?0:1]===id);
}
function evidences(){
 return '<div class="int-panel"><h3>Regulatory data and verification</h3><p>These are direct observations from FDA import entry/product-line records. Relationships to NDA, NDC, CAS, API supplier, ultimate parent and customs HTS have not been established by this source.</p><div class="int-source">'+
 '<a href="'+fname+'" target="_blank" rel="noopener">FDA original monthly Shipment Details</a><br>'+
 '<a href="https://datadashboard.fda.gov/oii/cd/impentry-table.htm" target="_blank" rel="noopener">FDA entry-level search</a><br>'+
 '<a href="'+productBuilder+'" target="_blank" rel="noopener">FDA Product Code Builder and classification guidance</a><br>'+
 '<a href="https://www.fda.gov/drugs/drug-approvals-and-databases/drug-establishments-current-registration-site-decrs" target="_blank" rel="noopener">FDA establishment registration (additional research)</a><br>'+
 '<a href="https://www.accessdata.fda.gov/scripts/cder/daf/" target="_blank" rel="noopener">FDA Drugs@FDA (application research)</a>'+
 '</div><div class="int-alert" style="margin-top:15px">Source quality: exact reported FEI and FDA commodity-code intersections; not confirmed manufacturer-to-marketed-product, patent, material source or corporate ownership.</div></div>';
}
async function loadLabels(){
 if(officialLabels)return officialLabels;
 if(!labelPromise)labelPromise=fetch("data/marketed_product_examples.json",{cache:"no-cache"}).then(r=>{
   if(!r.ok)throw Error("Official label example data not available");
   return r.json();
 }).then(data=>{
   if(data.source?.includes("DailyMed")&&Array.isArray(data.records))return officialLabels=data.records;
   throw Error("Unexpected label source schema");
 }).catch(()=>officialLabels=[]);
 return labelPromise;
}
function labelPanel(list){
 if(!list.length)return "";
 const items=list.map(p=>
  '<div class="int-panel" style="background:#fbfcfa"><div class="int-kicker">Independent DailyMed SPL label evidence</div>'+
  '<h3>'+esc(p.name)+'</h3><p>'+esc(p.labelRole)+' · '+esc(p.labelCategory)+' · '+esc(p.form)+'</p>'+
  '<div class="int-stats" style="grid-template-columns:repeat(2,minmax(0,1fr))">'+
  stat("Product NDC",esc(p.productNdc))+stat("Approval/marketing identifier",esc(p.application))+'</div>'+
  '<p style="margin-top:12px"><strong>Active ingredients and official identifiers</strong></p>'+
  '<div class="int-list">'+(p.ingredients||[]).map(x=>'<div class="int-listentry"><span><strong>'+esc(x.name)+'</strong><span class="int-small"> · UNII '+esc(x.unii||"Not provided")+'</span></span><span>'+esc(x.strength||"")+'</span></div>').join("")+'</div>'+
  '<p style="margin-top:12px">SPL Set ID: '+esc(p.setid)+' · Label effective '+esc(p.effectiveDate)+'</p>'+
  '<div class="int-alert"><strong>Relationship limitation:</strong> '+esc(p.companyMatch)+
  ' This label does not identify which FDA import line, if any, represents the marketed product.</div>'+
  '<div class="int-actions"><a class="int-action" href="'+esc(p.url)+'" target="_blank" rel="noopener">View official DailyMed label ↗</a></div></div>').join("");
 return '<div class="int-panel"><h3>Documented marketed-product examples</h3>'+
 '<p>Separate official SPL evidence enriches the company or ingredient story. These are <strong>not</strong> verified import-line-to-NDC joins or proof of the physical manufacturing site.</p>'+
 '<div class="int-grid">'+items+'</div></div>';
}
/* Derive each profile from precisely the same globally filtered full-source rows
 * as every other dashboard widget. When no shared filter engine is present,
 * fall back to the October source shard and validate it against October only.
 * Historical-only identifiers have no October shard, which is expected.
 */
function tariffJurisdictionPanel(originPairs){
 const controller=window.ImportDemoDashboard;
 const source=originPairs.slice(0,12);
 if(!source.length)return '<div class="int-panel"><h3>Conditional U.S. Section 232 country screening</h3><p>No FDA-reported source country matches these global filters.</p></div>';
 const total=originPairs.reduce((n,x)=>n+x[1],0);
 const entries=source.map(([code,n])=>{
  const band=controller?.getTariffCountryGroup?controller.getTariffCountryGroup(code):"Policy jurisdiction not evaluated";
  return '<tr style="cursor:default"><td><strong>'+esc(country(code))+'</strong></td>'+
   '<td>'+num(n)+'</td><td>'+esc(band)+'</td></tr>';
 }).join("");
 return '<div class="int-panel" style="margin-top:17px"><h3>Conditional U.S. Section 232 country-policy screening</h3>'+
  '<p>This table joins the <strong>observed FDA-reported origin countries</strong> for this selected company or FDA product-code classification to published country-jurisdiction policy groups. It does not match any FDA row to a ten-digit HTSUS, patented product or a tariff exemption.</p>'+
  '<div class="int-table"><table><thead><tr><th>FDA-reported origin</th><th>Matched FDA lines</th><th>Conditional jurisdiction context</th></tr></thead>'+
  '<tbody>'+entries+'</tbody></table></div>'+
  '<div class="int-alert" style="margin-top:12px">'+num(total)+' relevant FDA source-line observations in the current filters. No dollar value, customs entry date or legal origin determination is available. An independent HTSUS and eligibility review is required; none of these policy bands is an assigned duty rate.</div>'+
  '<div class="int-actions"><button class="int-action" data-int-route="tariff">Review official 2026 pharmaceutical tariff rules →</button></div></div>';
}
async function profileLinks(kind,id,item){
 const controller=window.ImportDemoDashboard;
 if(controller?.active){
  const ix=kind==="companies"?1:2;
  const links=controller.getFilteredRows().filter(r=>r[ix]===id)
   .map(r=>[r[1],r[2],r[3],r[4],r[0]+" "+r[5],r[6]]);
  const observed=links.reduce((n,r)=>n+r[5],0);
  const expected=kind==="companies"?controller.getFilteredCompanyCount(id):controller.getFilteredProductCount(id);
  if(observed!==expected)throw Error("Filtered source crosswalk and profile counts do not reconcile");
  return {edges:links,controller,shared:true};
 }
 const expected=masterLoaded?(item.periodCounts?.["2026-10"]||0):item.count;
 if(!expected)return {edges:[],controller,shared:false};
 const links=await shardFor(kind,id);
 const actual=links.reduce((n,r)=>n+r[5],0);
 if(actual!==expected)throw Error("Historical company/product identity does not reconcile with October source shard");
 return {edges:links,controller,shared:false};
}
async function companyProfile(id){
  const c=companyMap.get(id);if(!c){el("int-companies").innerHTML='<div class="int-alert">Company not found in selected FDA cohort.</div>';return}
  el("int-companies").innerHTML='<div class="int-skeleton">Loading verified company-to-FDA product relationships…</div>';
  const [source,examples]=await Promise.all([profileLinks("companies",id,c),loadLabels()]);
  const scoped=source.edges,controller=source.controller;
  const scopedTotal=scoped.reduce((n,r)=>n+r[5],0);
  const productCounts=group(scoped,1),origins=group(scoped,2),dispositions=group(scoped,3),weeks=group(scoped,4);
  const rows=productCounts.map(([code,n])=>{const p=productMap.get(code);return {id:code,cells:[
     '<strong>'+esc(code)+'</strong>',esc(p?.description||"Unverified FDA code"),
     esc(p?.category||"Not classified"),'<strong>'+num(n)+'</strong>',tag("Open code profile")]
  }});
  const alt=(c.alternateReportedNames||[]).map(x=>'<div class="int-listentry"><span>'+esc(x.name||'Name not reported')+' <span class="int-small">('+esc(x.country||'unknown country')+')</span></span><strong>'+num(x.count)+'</strong></div>').join("");
  el("int-companies").innerHTML='<div class="int-wrap">'+breadcrumb("companies",c.name)+
    '<div class="int-hero"><div><div class="int-kicker">Company / FDA manufacturer identity</div><h2>'+esc(c.name)+'</h2>'+
    '<p>Reported manufacturer country: '+esc(country(c.reportedCountry))+' · '+esc(c.fei?'FDA Manufacturer FEI '+c.fei:'FEI not provided')+
    '</p><div class="int-small">Record scope: '+esc(controller?.active?"CURRENT GLOBAL FILTERS ("+controller.filters.period+")":"October 2026 selected FDA archive")+'. Verified FDA manufacturer identity; not a corporate-parent profile.</div></div>'+
    tag(c.identityStatus,c.fei?'':'secondary')+'</div>'+
    '<div class="int-stats">'+stat("Matched FDA product-line records",num(scopedTotal))+stat("Matched FDA product codes",num(productCounts.length))+
    stat("Reported origin countries",num(origins.filter(x=>x[0]!=="Unknown").length))+stat("Manufacturer identifier",esc(c.fei||"Not available"))+'</div>'+
    '<div class="int-actions"><button class="int-action" data-int-route="products">Explore all FDA product codes</button><button class="int-action" data-tariff-company="'+esc(id)+'">Screen U.S. tariff rules →</button></div>'+
    '<div class="int-grid"><div class="int-panel"><h3>FDA product-code portfolio</h3><p>Verified, globally filtered company × FDA code intersections; not a list of approved commercial products.</p>'+
    linksTable(["FDA code","Source description","FDA industry","Records","Open"],rows,x=>'data-int-product="'+esc(x.id)+'"')+'</div>'+
    '<div class="int-panel"><h3>Observed source countries</h3><p>FDA-reported country of origin, not validated customs origin or the location of this manufacturer.</p>'+
    bars(intoObj(origins),country,10)+'</div></div>'+
    tariffJurisdictionPanel(origins)+
    '<div class="int-grid"><div class="int-panel"><h3>FDA disposition actions</h3><p>FDA outcomes are distinct from CBP customs duties or legal shipment restrictions.</p>'+bars(intoObj(dispositions),x=>x,9)+'</div>'+
    '<div class="int-panel"><h3>Reported aliases and site identities</h3><p>Names linked to this exact FEI in the archive; ownership and facility roles need separate validation.</p>'+alt+
    '<p style="margin-top:14px">Observed weekly periods: '+esc(weeks.map(x=>x[0]).sort().join(", "))+'</p></div></div>'+
    labelPanel(examples.filter(x=>x.companyId===id))+
    '<div id="company-registry-panel" data-company-id="'+esc(id)+'" class="int-wrap"><div class="int-skeleton">Loading separate FDA NDC, approvals and recall evidence…</div></div>'+
    evidences()+'</div>';
  window.dispatchEvent(new CustomEvent('pharm3r:company-profile-rendered',{detail:{companyId:id}}));
}
async function productProfile(code){
  const p=productMap.get(code);if(!p){el("int-products").innerHTML='<div class="int-alert">FDA product code not found in verified cohort.</div>';return}
  el("int-products").innerHTML='<div class="int-skeleton">Loading FDA product-to-manufacturer intersections…</div>';
  const [source,examples]=await Promise.all([profileLinks("products",code,p),loadLabels()]);
  const scoped=source.edges,controller=source.controller;
  const scopedTotal=scoped.reduce((n,r)=>n+r[5],0);
  const companiesList=group(scoped,0),origins=group(scoped,2),dispositions=group(scoped,3),weeks=group(scoped,4);
  const rows=companiesList.map(([id,n])=>{const c=companyMap.get(id);return {id,cells:[
    '<strong>'+esc(c?.name||"Unresolved manufacturer")+'</strong>',esc(c?.fei||"FEI not provided"),
    esc(country(c?.reportedCountry||"Unknown")),'<strong>'+num(n)+'</strong>',tag("View company")]
  }});
  const aliases=(p.alternateDescriptions||[]).map(x=>'<div class="int-listentry"><span>'+esc(x.description)+'</span><strong>'+num(x.count)+'</strong></div>').join("");
  el("int-products").innerHTML='<div class="int-wrap">'+breadcrumb("products",code)+
    '<div class="int-hero"><div><div class="int-kicker">FDA commodity / product code</div><h2>'+esc(code)+' — '+esc(p.description)+'</h2>'+
    '<p>'+esc(p.category)+' · Observed in FDA import entry-line records</p>'+
    '<div class="int-small">This is an FDA classification, not a specific NDA/NDC, API, CAS or HTSUS code. '+esc(controller?.active?"Counts reflect the current global source filters ("+controller.filters.period+").":"October 2026 source scope.")+'</div></div>'+
    tag("Source-verified FDA code")+'</div>'+
    '<div class="int-stats">'+stat("Matched FDA product-line records",num(scopedTotal))+
    stat("Matched manufacturer identities",num(companiesList.length))+
    stat("Matched manufacturers with FEI",num(companiesList.filter(([id])=>id.startsWith("FEI:")).length))+
    stat("Reported source countries",num(origins.filter(x=>x[0]!=="Unknown").length))+'</div>'+
    (code==="65NCY64"?'<div class="int-alert"><strong>Potential specialty-pharmaceutical review:</strong> Commerce\&#39;s September 23, 2026 notice identifies nuclear medicines among possible specialty treatment categories. This FDA radioactive-agent code does not itself prove product qualification or any tariff exemption. See the <a href="https://www.govinfo.gov/content/pkg/FR-2026-09-23/html/2026-19498.htm" target="_blank" rel="noopener">official Commerce definition</a>.</div>':'')+
    '<div class="int-actions"><button class="int-action" data-tariff-product="'+esc(code)+'">Review U.S. tariff rules →</button>'+
    '<a class="int-action" href="'+productBuilder+'" target="_blank" rel="noopener">FDA code definitions ↗</a></div>'+
    '<div class="int-grid"><div class="int-panel"><h3>Companies reporting this FDA classification</h3>'+
    '<p>Actual, globally filtered same-row FDA manufacturer FEI × FDA product-code observations. October source integrity verified; historical archive records shown only when fully validated.</p>'+
    linksTable(["Manufacturer as reported","FEI","Country","Records","Open"],rows,x=>'data-int-company="'+esc(x.id)+'"')+'</div>'+
    '<div class="int-panel"><h3>Observed country of origin</h3><p>These origin values describe FDA import lines, not physical shipping routes.</p>'+
    bars(intoObj(origins),country,10)+'</div></div>'+
    tariffJurisdictionPanel(origins)+
    '<div class="int-grid"><div class="int-panel"><h3>FDA processing outcomes</h3><p>Not customs, tariffs or material export-control decisions.</p>'+
    bars(intoObj(dispositions),x=>x,9)+'</div>'+
    '<div class="int-panel"><h3>Official description variants</h3><p>As reported in the FDA source for this single code.</p>'+aliases+
    '<p style="margin-top:14px">Observed source periods: '+esc(weeks.map(x=>x[0]).sort().join(", "))+'</p></div></div>'+
    labelPanel(examples.filter(x=>x.fdaCodeHint===code))+evidences()+'</div>';
}
async function route(){
  const hash=decodeURIComponent(location.hash.replace(/^#\/?/,""));
  if(!/^(companies|products|company\/|product\/)/.test(hash))return;
  const parts=hash.split("/"),profile=parts.length>1;
  const kind=parts[0]==="company"?"companies":parts[0]==="product"?"products":parts[0];
  routing=true;
  const button=el("nav-"+kind);
  button?.click();
  routing=false;
  const area=el("int-"+kind);
  area.innerHTML='<div class="int-skeleton">Loading source-verified FDA intelligence…</div>';
  try{
    await ensure();
    if(decodeURIComponent(location.hash.replace(/^#\/?/,""))!==hash)return;
    if(profile){
      if(kind==="companies")await companyProfile(parts.slice(1).join("/"));
      else await productProfile(parts.slice(1).join("/"));
    }else directory(kind);
  }catch(e){
    area.innerHTML='<div class="int-alert"><strong>Unable to load verified data.</strong> '+esc(e.message)+
      '. This section cannot be represented as complete until the source index is published.</div>';
  }
}
["companies","products"].forEach(kind=>{
  el("nav-"+kind)?.addEventListener("click",()=>{if(!routing)url(kind)});
});
document.addEventListener("click",event=>{
  const t=event.target.closest("[data-int-company],[data-int-product],[data-back],[data-pager],[data-int-route],[data-tariff-company],[data-tariff-product]");
  if(!t)return;
  if(t.dataset.intCompany){url("company/"+encodeURIComponent(t.dataset.intCompany));return}
  if(t.dataset.intProduct){url("product/"+encodeURIComponent(t.dataset.intProduct));return}
  if(t.dataset.back){url(t.dataset.back);return}
  if(t.dataset.intRoute){url(t.dataset.intRoute);return}
  if(t.dataset.pager){
    const kind=t.dataset.pager,delta=Number(t.dataset.delta)||0;
    if(kind==="companies")companyPage=Math.max(0,companyPage+delta);
    else productPage=Math.max(0,productPage+delta);
    directory(kind);el("int-"+kind).scrollIntoView({block:"start"});return;
  }
  if(t.dataset.tariffCompany){
    const c=companyMap.get(t.dataset.tariffCompany);
    const origin=c?.topOrigins?.[0]?.value||"";
    url("tariff?origin="+encodeURIComponent(origin)+"&fei="+encodeURIComponent(c?.fei||""));
    return;
  }
  if(t.dataset.tariffProduct){
    const p=productMap.get(t.dataset.tariffProduct),origin=p?.topOrigins?.[0]?.value||"";
    url("tariff?origin="+encodeURIComponent(origin)+"&fda="+encodeURIComponent(p?.code||""));
    return;
  }
});
async function renderFeatured(){
 const target=el("featured-intelligence");
 if(!target)return;
 try{
  const response=await fetch(base+"featured.json",{cache:"no-cache"});
  if(!response.ok)throw Error("No featured source records");
  const f=await response.json();
  if(!Array.isArray(f.companyExamples)||!Array.isArray(f.productCodeExamples))return;
  const cs=f.companyExamples.slice(0,4).map(c=>
    '<button class="int-featured" data-int-company="'+esc(c.id)+'"><span class="eyebrow">Manufacturer · FEI '+esc(c.fei)+'</span>'+
    '<h3>'+esc(c.name)+'</h3><div class="metric">'+num(c.count)+'</div>'+
    '<p>FDA product-line records · '+num(c.productCodeCount)+' observed product codes</p>'+
    '<p>Top observed code: '+esc(c.topCodes?.[0]?.code||"No code")+'</p></button>').join("");
  const ps=f.productCodeExamples.slice(0,4).map(p=>
    '<button class="int-featured" data-int-product="'+esc(p.code)+'"><span class="eyebrow">FDA product code · '+esc(p.code)+'</span>'+
    '<h3>'+esc(p.description)+'</h3><div class="metric">'+num(p.count)+'</div>'+
    '<p>FDA product-line records · '+num(p.companyCount)+' reported manufacturer identities</p>'+
    '<p>FDA commodity category, not a specific NDC product</p></button>').join("");
  target.innerHTML='<div class="int-featured-title"><div><h2>Company and product intelligence</h2>'+
    '<p>Real FDA observations from the complete verified archive — select a card for full-source evidence</p></div>'+
    '<span class="int-tag">Observed source links</span></div>'+
    '<div class="int-featured-grid">'+cs+'</div>'+
    '<div class="int-featured-title" style="margin-top:20px"><div><h2>FDA product-code spotlights</h2>'+
    '<p>Source classifications, not specific branded drugs or HTS codes</p></div></div>'+
    '<div class="int-featured-grid">'+ps+'</div>';
 }catch(e){target.innerHTML="";}
}
renderFeatured();

window.addEventListener("pharm3r:filtered",()=>{
 if(/^#\/(?:companies|company\/|products|product\/)/.test(location.hash))route();
});
window.addEventListener("hashchange",route);
if(/^#\/(?:companies|company\/|products|product\/)/.test(location.hash))route();
})();
