/* Official U.S. pharmaceutical Section 232 reference + FDA geographic context.
 * Verified HTS rows from USITC Revision 23; every country count comes from
 * full-source FDA origin data, never an NDC/CAS/HTSUS/CBP-entry join.
 */
(()=>{
"use strict";
const host=document.getElementById("tariff-intelligence");
if(!host)return;
const esc=v=>String(v??"").replace(/[&<>"']/g,t=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;',"'" :"&#39;"}[t]));
const fmt=n=>Number(n||0).toLocaleString("en-US");
let catalog=null,search="",chapter="all",limit=30,countrySearch="",sortMode="count",initPromise=null;
function matrix(){
 const stats=window.ImportDemoDashboard?.active?window.ImportDemoDashboard.getStats():null;
 const filtered=stats?.country;
 const raw=catalog.observedCountryContext;
 return raw.map(r=>({...r,visibleFdaRows:filtered?filtered.get(r.code)||0:r.observedFdaProductLineRows}))
   .filter(r=>r.visibleFdaRows>0);
}
function measured(){
 const country=matrix(),count=country.reduce((a,b)=>a+b.visibleFdaRows,0);
 const byband=new Map();
 for(const c of country)byband.set(c.band,(byband.get(c.band)||0)+c.visibleFdaRows);
 return {country,count,byband};
}
function stat(label,value,note){return '<div class="hts-metric"><small>'+esc(label)+'</small><strong>'+esc(value)+'</strong><small>'+esc(note)+'</small></div>'}
function htsRows(){
 const terms=search.toLowerCase().trim();
 return catalog.classificationCatalogue.filter(x=>
 (chapter==="all"||x.chapter===chapter)&&
 (!terms||[x.htsus,x.description,x.hs6,x.tariffColumns.column1General].join(" ").toLowerCase().includes(terms)));
}
function sourceMetrics(){
 const c=catalog.coverage;
 return '<div class="hts-metrics">'+stat("2026 amended Annex I",c.amendedAnnexICodeCount,"Verified ten-digit HTSUS items")+
 stat("HTS Chapter 29",c.chapter29Codes,"Chemicals; not a CAS crosswalk")+
 stat("HTS Chapter 30",c.chapter30Codes,"Pharmaceutical tariff classifications")+
 stat("Specialty-jurisdiction list",c.specialtyEligibleJurisdictions,"Requires qualifying specialty product")+'</div>';
}
function htsTable(){
 const list=htsRows(),rows=list.slice(0,limit);
 return '<section class="int-panel"><div class="int-kicker">Official USITC nomenclature · 2026 Revision 23</div>'+
 '<h3>Search all 149 amended pharmaceutical HTS classifications</h3>'+
 '<p>The listed codes are <strong>customs tariff classifications</strong>, not FDA product codes, NDCs, drug substances or CAS numbers. General and special Column 1 duty text does not establish the final customs rate after Section 232 or other programs.</p>'+
 '<div class="hts-controls"><input id="hts-query" value="'+esc(search)+'" type="search" autocomplete="off" placeholder="Search HTSUS, six-digit HS, drug or chemical description" aria-label="Search official 2026 HTS classifications">'+
 '<select id="hts-chapter" aria-label="Tariff chapter"><option value="all">All 149 amended classifications</option>'+
 '<option value="29" '+(chapter==="29"?"selected":"")+'>Chapter 29 · organic chemicals</option>'+
 '<option value="30" '+(chapter==="30"?"selected":"")+'>Chapter 30 · pharmaceutical products</option></select>'+
 '<select id="hts-limit" aria-label="Number of tariff classifications shown"><option value="30" '+(limit===30?"selected":"")+'>First 30 entries</option>'+
 '<option value="75" '+(limit===75?"selected":"")+'>First 75 entries</option>'+
 '<option value="149" '+(limit===149?"selected":"")+'>All matching entries</option></select>'+
 '</div><div class="hts-count">'+fmt(list.length)+' official matches · click a code to insert it into the tariff screening form without assuming product eligibility.</div>'+
 '<div class="hts-table"><table><thead><tr><th>HTSUS</th><th>Official description</th><th>HS6</th><th>Column 1 general</th><th>Column 1 special</th><th>Column 2</th></tr></thead>'+
 '<tbody>'+rows.map(x=>'<tr data-hts-select="'+esc(x.htsus)+'"><td><strong>'+esc(x.htsus)+'</strong></td>'+
 '<td>'+esc(x.description)+'</td><td>'+esc(x.hs6)+'</td>'+
 '<td>'+esc(x.tariffColumns.column1General||"Unspecified at this line")+'</td>'+
 '<td>'+esc(x.tariffColumns.column1Special||"See tariff notes")+'</td>'+
 '<td>'+esc(x.tariffColumns.column2||"See tariff notes")+'</td></tr>').join("")+
 '</tbody></table></div>'+
 '<div class="hts-subtle">Classification must be validated for the actual material or finished drug. The appropriate tariff may depend on the parent heading, legal notes, origin, material composition, intended use, and entry date. Reference source: <a href="https://hts.usitc.gov/" target="_blank" rel="noopener">USITC HTS 2026 Revision 23</a>.</div></section>';
}
function countryPanel(){
 const {country,count,byband}=measured();
 const groups=[...byband].sort((a,b)=>b[1]-a[1]);
 const filtered=country.filter(x=>
 !countrySearch||[x.code,x.countryName,x.band].join(" ").toLowerCase().includes(countrySearch.toLowerCase())
 ).sort((a,b)=>sortMode==="name"?a.code.localeCompare(b.code):b.visibleFdaRows-a.visibleFdaRows);
 const eligible=country.reduce((n,x)=>n+(x.specialtyEligibleJurisdiction?x.visibleFdaRows:0),0);
 return '<div class="hts-grid"><section class="int-panel"><div class="int-kicker">FDA-reported origin ↔ U.S. regulatory jurisdiction</div>'+
 '<h3>Country exposure context — all selected source records</h3>'+
 '<p>These are FDA product-line observations, not shipments classified to HTSUS. Country bands are conditional for independently confirmed covered products; the U.S. origin is FDA-reported rather than legally validated CBP origin.</p>'+
 '<div class="hts-metrics" style="grid-template-columns:repeat(2,minmax(0,1fr));margin:13px 0">'+
 stat("FDA observations in current filters",fmt(count),"Not customs entry value or volume")+
 stat("Origins on specialty jurisdiction list",fmt(eligible),"Not products granted specialty tariff relief")+'</div>'+
 '<div class="hts-controls"><input type="search" id="hts-country-query" value="'+esc(countrySearch)+'" placeholder="Search country / tier" aria-label="Find FDA origin country">'+
 '<select id="hts-country-sort" aria-label="Sort country reference"><option value="count" '+(sortMode==="count"?"selected":"")+'>By FDA records</option>'+
 '<option value="name" '+(sortMode==="name"?"selected":"")+'>By country code</option></select>'+
 '<button id="hts-export-country" type="button">Export country screening CSV</button></div>'+
 '<div class="int-table hts-country-table"><table><thead><tr><th>Origin</th><th>FDA records</th><th>Conditional U.S. Section 232 jurisdiction</th><th>Specialty list</th></tr></thead><tbody>'+
 filtered.map(x=>'<tr data-country-tariff="'+esc(x.code)+'"><td><strong>'+esc(x.countryName)+' ('+esc(x.code)+')</strong></td>'+
 '<td>'+fmt(x.visibleFdaRows)+'</td><td>'+esc(x.band)+'</td>'+
 '<td>'+(x.specialtyEligibleJurisdiction?'<span class="int-tag">Listed jurisdiction</span>':'<span class="int-tag neutral">Not listed</span>')+'</td></tr>').join("")+
 '</tbody></table></div><p class="hts-subtle">Click a country to apply the same origin filter to the map, metrics, company and FDA product-code dashboards. This does not validate customs origin or tariff liability.</p></section>'+
 '<section class="int-panel"><div class="int-kicker">Scope of possible specialty treatment</div>'+
 '<h3>46 listed jurisdictions ≠ automatic zero duty</h3>'+
 '<p>Commerce permits potentially favorable Section 232 treatment only when the product/ingredient meets an enumerated specialty category and other conditions are met. Urgent U.S. health need requests require a separate Commerce decision and supporting records.</p>'+
 groups.map(([band,n])=>'<div class="int-listentry"><span>'+esc(band)+'</span><strong>'+fmt(n)+' ('+(count?((n/count)*100).toFixed(1):"0.0")+'%)</strong></div>').join("")+
 '<p class="hts-subtle">All origin groups are mutually exclusive here. Specialty-jurisdiction eligibility overlaps these groups and must not be summed with them.</p>'+
 '<h4 style="margin-top:20px">Nine statutory specialty product families</h4><div class="hts-specialty-list">'+
 catalog.specialtyProducts.map(x=>'<div class="hts-specialty">'+esc(x.name)+'</div>').join("")+'</div>'+
 '</section></div>';
}
function regulatoryGuide(){
 return '<section class="int-panel"><div class="int-kicker">Required classification evidence and procedure</div>'+
 '<h3>What is required for a defensible Section 232 determination?</h3>'+
 '<p>A covered HTS heading plus FDA commodity-code description is insufficient. The following information comes from Commerce’s September 23, 2026 urgent-health-need procedure.</p>'+
 '<div class="hts-guide">'+catalog.urgentHealthNeedApplicationFields.map((x,i)=>
 '<div class="hts-guide-item"><span class="hts-guide-num">'+(i+1)+'</span><div>'+esc(x.label)+'</div></div>').join("")+'</div>'+
 '<div class="int-alert" style="margin-top:18px"><strong>Evidence gap:</strong> The FDA shipment dashboard does not supply a verified customs HTSUS, declared value, entry date, shipment-specific patented/generic status, approved onshoring/MFN agreement or Commerce urgent-health-need approval. Accordingly, no duty rate has been assigned to any FDA source line.</div>'+
 '<p class="hts-provenance">Official sources: <a href="'+esc(catalog.sourceProvenance.commerce.url)+'" target="_blank" rel="noopener">Commerce 91 FR 60360</a> · '+
 '<a href="'+esc(catalog.sourceProvenance.cbp.url)+'" target="_blank" rel="noopener">CBP 70054007</a> · '+
 '<a href="https://www.usitc.gov/2026_hts_revision_23" target="_blank" rel="noopener">USITC HTS 2026 Revision 23</a>. '+
 'Raw source SHA-256 checksums and publish dates are retained in <code>data/tariff_catalog.json</code>.</p></section>';
}
function html(){
 return sourceMetrics()+htsTable()+countryPanel()+regulatoryGuide();
}
function controls(){
 const input=host.querySelector("#hts-query");
 input?.addEventListener("input",e=>{
  search=e.target.value;
  const newTable=document.createElement("div");newTable.innerHTML=htsTable();
  host.querySelector(".hts-table")?.closest(".int-panel")?.replaceWith(newTable.firstElementChild);
  controls();const u=host.querySelector("#hts-query");u?.focus();u?.setSelectionRange(u.value.length,u.value.length);
 });
 host.querySelector("#hts-chapter")?.addEventListener("change",e=>{chapter=e.target.value;render()});
 host.querySelector("#hts-limit")?.addEventListener("change",e=>{limit=Number(e.target.value)||30;render()});
 host.querySelector("#hts-country-query")?.addEventListener("input",e=>{
  countrySearch=e.target.value;
  const v=host.querySelector(".hts-grid");const wrap=document.createElement("div");wrap.innerHTML=countryPanel();
  v?.replaceWith(wrap.firstElementChild);
  controls();const q=host.querySelector("#hts-country-query");q?.focus();q?.setSelectionRange(q.value.length,q.value.length);
 });
 host.querySelector("#hts-country-sort")?.addEventListener("change",e=>{sortMode=e.target.value;render()});
 host.querySelector("#hts-export-country")?.addEventListener("click",downloadCountryCsv);
 host.querySelectorAll("[data-hts-select]").forEach(row=>row.addEventListener("click",()=>{
  const code=row.dataset.htsSelect,field=document.getElementById("tariff-hts");
  if(field){field.value=code;document.getElementById("tariff-result").innerHTML="";field.scrollIntoView({block:"center",behavior:"smooth"});field.focus()}
 }));
 host.querySelectorAll("[data-country-tariff]").forEach(row=>row.addEventListener("click",()=>{
  const iso=row.dataset.countryTariff;
  const controller=window.ImportDemoDashboard;
  if(controller?.active){controller.chooseCountry(iso)}
  const input=document.getElementById("tariff-origin");
  if(input)input.value=iso;
 }));
}
function downloadCountryCsv(){
 const rows=matrix().sort((a,b)=>b.visibleFdaRows-a.visibleFdaRows);
 const headings=["FDA reported origin","Name","Full-source filtered FDA lines","Conditional Section 232 origin group","15% jurisdiction","UK origin","Specialty listed jurisdiction","Caveat"];
 const csv=(v)=>'"'+String(v??"").replaceAll('"','""')+'"';
 const lines=[headings.map(csv).join(",")];
 for(const x of rows)lines.push([x.code,x.countryName,x.visibleFdaRows,x.band,x.fifteenPercentJurisdiction,x.unitedKingdom,x.specialtyEligibleJurisdiction,x.scopeCaveat].map(csv).join(","));
 const blob=new Blob(["\ufeff"+lines.join("\r\n")],{type:"text/csv;charset=utf-8"});
 const u=URL.createObjectURL(blob),a=document.createElement("a");
 a.href=u;a.download="FDA_Section232_Country_Screening_2026-12-01.csv";a.click();
 setTimeout(()=>URL.revokeObjectURL(u),1000);
}
function render(){
 if(!catalog)return;
 host.innerHTML=html();controls();
}
async function init(){
 host.innerHTML='<div class="int-skeleton">Loading source-validated Section 232 HTSUS classifications, FDA country comparisons, and Commerce specialty rules…</div>';
 try{
  const r=await fetch("data/tariff_catalog.json",{cache:"no-cache"});
  if(!r.ok)throw Error("Official tariff detail not available HTTP "+r.status);
  const d=await r.json();
  if(d.coverage.amendedAnnexICodeCount!==149||d.classificationCatalogue?.length!==149||
     d.coverage.fdaSourceProductLineRows!==291602||d.coverage.observedFdaOriginCountries!==137)
    throw Error("Official tariff catalogue and FDA source totals failed reconciliation");
  catalog=d;
  const keyword=sessionStorage.getItem("importdemo_tariff_keyword");
  if(keyword){search=keyword;sessionStorage.removeItem("importdemo_tariff_keyword")}
  render();
 }catch(e){host.innerHTML='<div class="int-alert">Official tariff enrichment has not passed source validation: '+esc(e.message)+'. Existing tariff screening remains available separately.</div>'}
}
window.addEventListener("pharm3r:filtered",()=>{if(catalog)render()});
window.addEventListener("hashchange",()=>{if(location.hash.startsWith("#/tariff")&&catalog)render()});
init();
})();
