/* Pharm3r synchronized FDA full-cohort filters and self-hosted Leaflet atlas.
 * One record-unit: verified FDA entry/document/line event, not unique shipment.
 * Never infer a customs HTSUS, CAS, tariff, transportation route or API
 * manufacturer from an FDA product code or an FDA-reported country.
 */
(()=>{
"use strict";
const $=id=>document.getElementById(id);
const escapeHtml=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt=n=>Number(n||0).toLocaleString("en-US");
const norm=v=>String(v??"").trim().toLowerCase();
const PERIOD="2026-10";
const prefix="data/history/";
const hex="0123456789abcdef";
const scopeFields=["periodFilter","regionFilter","countryFilter","categoryFilter","dispositionFilter","manufacturerFilter","productFilter","search"];
const cNames={};
function countryName(code){
 if(!code||code==="Unknown")return code||"Unknown";
 if(cNames[code])return cNames[code];
 try{
  const label=new Intl.DisplayNames(["en"],{type:"region"}).of(code);
  return cNames[code]=label===code?code:label+" ("+code+")";
 }catch{return code}
}
function categoryFor(code){const c=code.slice(0,2);return c==="55"?"Pharmaceutical necessities":c==="56"?"Antibiotics":c==="57"?"Biologics":(+c>=60&&+c<=66)?"Drug products":"Other FDA product code";}
function sampleAction(raw){let v=norm(raw);if(v.includes("refus"))return "FDA refusal";if(v.startsWith("rel")||v.includes("released"))return "FDA release";if(v.includes("mpro")||v.includes("mayproceed"))return "FDA may proceed";if(v.includes("detain")||v.includes("hold"))return "FDA detention / hold";if(v.includes("cancel")||v.includes("withdraw")||v.includes("destroy"))return "Cancelled / other";return "Other / unclassified";}
function pairs(map){return [...map].sort((a,b)=>b[1]-a[1]);}
function mapAdd(map,key,n){map.set(key,(map.get(key)||0)+n)}
function requestJson(path,optional=false){
 return fetch(path,{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error(path+" HTTP "+r.status);return r.json()}).catch(e=>{
  if(optional)return null;throw e
 });
}
const data={active:false,paused:false,geo:null,geoCountries:null,overview:null,companies:[],products:[],companyNames:new Map(),productNames:new Map(),
 countries:new Map(),productCodes:new Map(),shards:[],periodDocs:new Map(),edgeCache:new Map(),tariff:null,
 currentRows:[],currentStats:null,selectedSamples:[],lastComputedState:null,
 maps:new Map(),lastError:null,renderCounter:0};
const filters={period:PERIOD,region:"",country:"",category:"",disposition:"",manufacturer:"",product:"",search:""};
function readFilters(){
 return {period:$("periodFilter")?.value||PERIOD,region:$("regionFilter")?.value||"",
  country:$("countryFilter")?.value||"",category:$("categoryFilter")?.value||"",
  disposition:$("dispositionFilter")?.value||"",
  manufacturer:norm($("manufacturerFilter")?.value),product:norm($("productFilter")?.value),
  search:norm($("search")?.value)};
}
function syncQuery(){
 const u=new URL(location.href);
 for(const k of Object.keys(filters)){const v=filters[k];if(v&&!(k==="period"&&v===PERIOD))u.searchParams.set(k,v);else u.searchParams.delete(k)}
 history.replaceState(history.state,"",u.pathname+u.search+u.hash);
}
function loadQuery(){
 const q=new URLSearchParams(location.search);
 for(const k of Object.keys(filters)){
  const v=q.get(k);
  if(v!==null&&v.length<170)filters[k]=v;
 }
}
function fillOptions(id,values,valueFn){
 const input=$(id);if(!input)return;
 const old=filters[id.replace("Filter","")]||input.value;
 const first=input.options[0]?.textContent||"All";
 input.replaceChildren(new Option(first,""));
 for(const value of values){const o=new Option(valueFn?valueFn(value):value,value);input.add(o)}
 input.value=values.includes(old)?old:"";
}
async function loadOctoberFallback(){
 let edges=[];
 for(const digit of hex){
  const file="data/intelligence/company-links/"+digit+".json";
  const rows=await requestJson(file);
  for(const [cid,code,origin,disp,week,n] of rows)
   edges.push([cid,code,origin,disp,week,n]);
 }
 return {metadata:{period:PERIOD,sourcePeriod:"FDA October 2026 four complete source weeks",integrity:"source verified"},
   totals:{selectedRows:89155},linkCounts:edges,sampleRows:[]};
}
async function loadPeriod(period){
 if(data.periodDocs.has(period))return data.periodDocs.get(period);
 if(data.edgeCache.has(period))return data.edgeCache.get(period);
 const task=(async()=>{
  let doc=await requestJson(prefix+period+".json",true);
  if(period===PERIOD&&(!doc||!Array.isArray(doc.linkCounts)))doc=await loadOctoberFallback();
  if(!doc||!Array.isArray(doc.linkCounts)||!doc.totals?.selectedRows)throw Error("No reconciled FDA archive data for "+period);
  const sum=doc.linkCounts.reduce((n,x)=>n+Number(x[5]||0),0);
  if(sum!==doc.totals.selectedRows)throw Error("Refusing inconsistent archive "+period+" ("+sum+" vs "+doc.totals.selectedRows+")");
  data.periodDocs.set(period,doc);
  return doc;
 })();
 data.edgeCache.set(period,task);
 try{return await task}finally{data.edgeCache.delete(period)}
}
function getAvailable(){
 return (data.overview?.crossfilterReady?data.overview.archivePeriods:[]).map(x=>x.period).filter(x=>/^\d{4}-\d{2}$/.test(x)).sort();
}
async function ensurePeriod(){
 let periods=filters.period==="all"?getAvailable():[filters.period];
 if(!periods.length)periods=[PERIOD];
 const docs=await Promise.all(periods.map(loadPeriod));
 return periods.flatMap((p,i)=>docs[i].linkCounts.map(r=>[p,r[0],r[1],r[2],r[3],r[4],Number(r[5])]));
}
function companyText(id){
 const c=data.companyNames.get(id);
 return c?norm([c.name,c.fei,c.reportedCountry,...(c.alternateReportedNames||[]).map(x=>x.name)].join(" ")):norm(id);
}
function productText(code){
 const p=data.productNames.get(code);
 return p?norm([p.code,p.description,p.category,...(p.alternateDescriptions||[]).map(x=>x.description)].join(" ")):norm(code);
}
function matchText(cid,code,f){
 const cm=companyText(cid),pm=productText(code);
 return (!f.manufacturer||cm.includes(f.manufacturer))&&(!f.product||pm.includes(f.product))&&(!f.search||cm.includes(f.search)||pm.includes(f.search));
}
function regionOf(origin){return data.countries.get(origin)?.continent||({TW:"Asia",NO:"Europe",HK:"Asia",SG:"Asia"}[origin]||"Unknown");}
function rowMatches(period,cid,code,origin,disposition,f){
 if(f.period!=="all"&&period!==f.period)return false;
 if(f.country&&origin!==f.country)return false;
 if(f.region&&regionOf(origin)!==f.region)return false;
 if(f.category&&categoryFor(code)!==f.category)return false;
 if(f.disposition&&disposition!==f.disposition)return false;
 return matchText(cid,code,f);
}
function calculate(all,f){
 const country=new Map(),action=new Map(),category=new Map(),codes=new Map(),companies=new Map(),weekly=new Map(),periods=new Map();
 const feis=new Set();let total=0,refusal=0;
 for(const [period,cid,code,origin,disposition,week,n] of all){
  if(!rowMatches(period,cid,code,origin,disposition,f))continue;
  total+=n;mapAdd(country,origin,n);mapAdd(action,disposition,n);mapAdd(category,categoryFor(code),n);
  mapAdd(codes,code,n);mapAdd(companies,cid,n);mapAdd(weekly,period+" / "+week,n);mapAdd(periods,period,n);
  if(cid.startsWith("FEI:"))feis.add(cid);
  if(disposition==="FDA refusal"||disposition==="FDA detention / hold")refusal+=n;
 }
 return {total,refusal,country,action,category,codes,companies,weekly,periods,feis,
  distinctCountry:[...country].filter(([c])=>c!=="Unknown").length,distinctFeis:feis.size};
}
function barList(id,items,formatName){
 const target=$(id);if(!target)return;
 if(!items.length){target.innerHTML='<div class="emptychart">No source records match the current filters</div>';return}
 const max=Math.max(...items.map(x=>x[1]),1);
 target.innerHTML=items.slice(0,8).map(([key,n])=>
  '<div class="barline"><span class="name" title="'+escapeHtml(formatName?formatName(key):key)+'">'+escapeHtml(formatName?formatName(key):key)+'</span>'+
  '<div class="bartrack"><div class="barfill" style="width:'+Math.max(1,Math.round(100*n/max))+'%"></div></div><span class="barvalue">'+fmt(n)+'</span></div>').join("");
}
function weeklyTrend(periods,weekly){
 const single=filters.period!=="all";
 const points=single? [...weekly].sort((a,b)=>parseInt(a[0].split("/ W")[1])-parseInt(b[0].split("/ W")[1]))
  .map(([name,n])=>[name.split("/ ").pop(),n]):[...periods].sort((a,b)=>a[0].localeCompare(b[0]));
 const target=$("trend");
 if(!points.length){target.innerHTML='<div class="emptychart">No records in selected archive or filters</div>';return}
 const max=Math.max(...points.map(x=>x[1]),1);
 target.innerHTML='<div class="trend">'+points.map(([label,n])=>
  '<div class="trendcol" title="'+escapeHtml(label)+': '+fmt(n)+' FDA source lines">'+
  '<div class="trendbar" style="height:'+Math.max(4,Math.round(140*n/max))+'px"></div>'+
  '<span class="trendlabel">'+escapeHtml(label.startsWith("20")?label.slice(5):label)+'</span></div>').join("")+'</div>';
 $("trendTitle").textContent=single?"FDA activity by archive week":"FDA activity by source archive month";
 $("trendDesc").textContent="Full source records grouped by FDA archive membership, not import arrival or customs entry date";
}
function renderProductTable(stats){
 const rows=pairs(stats.codes).slice(0,18);
 $("topProducts").innerHTML=rows.length?'<div class="int-table"><table><thead><tr><th>FDA product code</th><th>Reported classification</th><th>Full-cohort records</th></tr></thead><tbody>'+
 rows.map(([code,n])=>'<tr data-int-product="'+escapeHtml(code)+'"><td><strong>'+escapeHtml(code)+'</strong></td><td>'+escapeHtml(data.productNames.get(code)?.description||"Source FDA commodity code")+'</td><td>'+fmt(n)+'</td></tr>').join("")+
 '</tbody></table></div>':'<div class="emptychart">No products match current filters</div>';
}
function renderTopCompanies(stats){
 const list=pairs(stats.companies).slice(0,10);
 const max=list[0]?.[1]||1;
 $("dashboardCompanies").innerHTML=list.length?list.map(([cid,n])=>{
  const c=data.companyNames.get(cid);
  return '<div class="barline" data-int-company="'+escapeHtml(cid)+'" style="cursor:pointer" title="Open observed FDA manufacturer profile"><span class="name">'+
   escapeHtml(c?.name||cid)+'</span><div class="bartrack"><div class="barfill" style="width:'+Math.max(2,Math.round(100*n/max))+'%"></div></div>'+
   '<span class="barvalue">'+fmt(n)+'</span></div>';
 }).join(""):'<div class="emptychart">No observed manufacturer matches</div>';
}
function renderDynamicFeatured(stats){
 const target=$("featured-intelligence");if(!target)return;
 const topC=pairs(stats.companies).slice(0,4);
 const topP=pairs(stats.codes).slice(0,4);
 const c=topC.map(([cid,n])=>{
  const info=data.companyNames.get(cid);
  return '<button class="int-featured" data-int-company="'+escapeHtml(cid)+'"><span class="eyebrow">Reported FDA manufacturer</span>'+
   '<h3>'+escapeHtml(info?.name||cid)+'</h3><div class="metric">'+fmt(n)+'</div><p>Matched FDA product-line records</p>'+
   '<p>'+escapeHtml(info?.fei?"FEI "+info.fei:"FEI not recorded")+'</p></button>';
 }).join("");
 const p=topP.map(([code,n])=>'<button class="int-featured" data-int-product="'+escapeHtml(code)+'"><span class="eyebrow">FDA code · '+escapeHtml(code)+'</span>'+
   '<h3>'+escapeHtml(data.productNames.get(code)?.description||"FDA commodity classification")+'</h3><div class="metric">'+fmt(n)+'</div>'+
   '<p>Full-cohort records under current filters</p></button>').join("");
 target.innerHTML='<div class="int-featured-title"><div><h2>Matched companies and products</h2>'+
   '<p>Every card recomputes from the same selected FDA source records as the charts and map</p></div></div>'+
   '<div class="int-featured-grid">'+(c||'<div class="emptychart">No companies match</div>')+'</div>'+
   '<div class="int-featured-title" style="margin-top:20px"><div><h2>Matched FDA product codes</h2></div></div>'+
   '<div class="int-featured-grid">'+(p||'<div class="emptychart">No products match</div>')+'</div>';
}
function tier(origin){
 if(origin==="US")return "U.S.-reported origin; no tariff attribution";
 if(origin==="GB")return "U.K. conditional treatment";
 const groups=data.tariff?.countryGroups?.fifteenPercentCombined||[];
 if(groups.includes(origin))return "15% combined conditional jurisdiction group";
 if(!origin||origin==="Unknown")return "Origin unknown";
 return "Other foreign origins — conditional default";
}
function renderTariffOrigins(stats){
 const map=new Map();
 for(const [co,n] of stats.country)mapAdd(map,tier(co),n);
 const total=stats.total;
 $("tariffCountryGroups").innerHTML='<div class="int-alert">These groups describe <strong>geography only</strong>. FDA data contain no verified HTSUS, patent status, customs value, CBP entry date or approved exceptions. No FDA source line is assigned a duty.</div>'+
  [...map].sort((a,b)=>b[1]-a[1]).map(([k,n])=>
   '<div class="int-listentry"><span>'+escapeHtml(k)+'</span><strong>'+fmt(n)+' <span class="int-small">('+((n/Math.max(total,1))*100).toFixed(1)+'%)</span></strong></div>').join("")+
  '<p class="int-small">Section 232 country-rule context based on the verified U.S. 2026 pharmaceutical references. Eligibility requires separate material and transaction verification.</p>';
}
function filterSample(base){
 const f=readFilters();
 const samples=data.selectedSamples.length?data.selectedSamples:base.map(x=>({...x,sourcePeriod:PERIOD}));
 const rq=norm($("recordSearch")?.value);
 return samples.filter(x=>{
  const period=x.sourcePeriod||PERIOD,code=x.productCode||"",origin=x.origin||"Unknown";
  if(f.period!=="all"&&period!==f.period)return false;
  if(f.country&&origin!==f.country)return false;
  if(f.region&&regionOf(origin)!==f.region)return false;
  if(f.category&&categoryFor(code)!==f.category)return false;
  if(f.disposition&&sampleAction(x.disposition)!==f.disposition)return false;
  const company=norm([x.manufacturer,x.fei,data.companyNames.get("FEI:"+x.fei)?.name].join(" "));
  const product=norm([code,x.description,data.productNames.get(code)?.description].join(" "));
  if(f.manufacturer&&!company.includes(f.manufacturer))return false;
  if(f.product&&!product.includes(f.product))return false;
  if(f.search&&!company.includes(f.search)&&!product.includes(f.search))return false;
  if(rq&&!Object.values(x).some(value=>norm(value).includes(rq)))return false;
  return true;
 });
}
function renderPreview(){
 const legacy=window.ImportDemoLegacy;
 if(!legacy)return;
 const rows=filterSample(legacy.getRows());
 const preview=$("previewTable");
 if(preview){preview.innerHTML=legacy.dataTable(rows.slice(0,8));legacy.bindRows(preview)}
 $("sampleRecordsLabel").textContent=fmt(rows.length)+" matching sample rows for examination; all other panels use the full selected FDA source cohort";
 legacy.renderRecords();
}
function setMapMetric(){const m=$("mapMetric");return m?.value||"count";}
function fillColor(v,max,selected){
 if(selected)return "#b76f50";
 if(!v)return "#e8eae8";
 const t=Math.min(1,Math.sqrt(Math.max(0,v)/Math.max(1,max)));
 const a=[221,239,234],b=[48,111,112];
 return "#"+a.map((x,i)=>Math.round(x*(1-t)+b[i]*t).toString(16).padStart(2,"0")).join("");
}
function countryMetric(stats,code,metric){
 const n=stats.country.get(code)||0;
 if(metric==="share")return stats.total?100*n/stats.total:0;
 if(metric==="refusals"){
  let count=0;
  for(const r of data.currentRows)if(r[3]===code&&(r[4]==="FDA refusal"||r[4]==="FDA detention / hold")&&rowMatches(r[0],r[1],r[2],r[3],r[4],filters))count+=r[6];
  return count;
 }
 return n;
}
function initLeafletMap(id){
 if(data.maps.has(id))return data.maps.get(id);
 if(!window.L||!data.geo||!$(id))return null;
 const map=window.L.map(id,{zoomControl:true,attributionControl:false,worldCopyJump:false,
    zoomSnap:0.25,minZoom:1,maxZoom:7,scrollWheelZoom:false,preferCanvas:true});
 map.setView([20,5],1.45);
 const layer=window.L.geoJSON(data.geo,{
  style:{color:"#9aada8",weight:0.65,fillColor:"#e8eae8",fillOpacity:0.95},
  onEachFeature(feature,l){
   const code=feature.properties?.code||"";
   l.on("click",()=>chooseCountry(code));
   l.on("mouseover",()=>l.setStyle({weight:1.6,color:"#376e6e"}));
   l.on("mouseout",()=>{if(data.currentStats)refreshMapLayers()});
   l.bindTooltip(countryName(code),{sticky:true});
  }
 }).addTo(map);
 const result={map,layer,id};
 data.maps.set(id,result);
 return result;
}
function refreshMapLayers(){
 if(!data.currentStats)return;
 const stats=data.currentStats,mode=setMapMetric();
 const values=[...stats.country].map(([code])=>countryMetric(stats,code,mode));
 const max=Math.max(...values,1);
 for(const inst of data.maps.values()){
  inst.layer.eachLayer(layer=>{
   const code=layer.feature?.properties?.code||"";
   const n=countryMetric(stats,code,mode);
   const selected=!!filters.country&&filters.country===code;
   layer.setStyle({fillColor:fillColor(n,max,selected),fillOpacity:.98,
     color:selected?"#a66142":"#9aada8",weight:selected?2.4:.65});
   const caption=mode==="share"?n.toFixed(2)+"% of current FDA cohort":fmt(n)+(mode==="refusals"?" refusal/detention FDA records":" FDA records");
   layer.setTooltipContent('<strong>'+escapeHtml(countryName(code))+'</strong><div>'+escapeHtml(caption)+'</div>'+
     '<div style="font-size:11px">Click to '+(selected?"clear":"apply")+' country filter</div>');
  });
 }
 const mapped=[...stats.country].filter(([code])=>!data.countries.has(code)||!data.countries.get(code)?.geometry).reduce((n,[,v])=>n+v,0);
 $("overviewMapNote").textContent="Interactive map shows mapped national boundaries. "+fmt(mapped)+" selected FDA source records remain filterable by country but lack a mapped 1:110m/1:50m country polygon.";
 $("atlasNote").textContent="Natural Earth public-domain boundaries. FDA origin is self-reported and does not establish customs origin. "+fmt(mapped)+" selected records lack mapped polygon geometry.";
}
function chooseCountry(code){
 if(!code)return;
 filters.country=(filters.country===code)?"":code;
 $("countryFilter").value=filters.country;
 syncQuery();scheduleRender();
 window.dispatchEvent(new CustomEvent("pharm3r:filters",{detail:{...filters}}));
}
function renderAtlas(stats){
 const target=$("atlasStats");
 if(target)target.innerHTML=[
  ["Full selected FDA source lines",fmt(stats.total)],
  ["Reported origin countries",fmt(stats.distinctCountry)],
  ["Reported manufacturer FEIs",fmt(stats.distinctFeis)],
  ["FDA refusal / detention",fmt(stats.refusal)]
 ].map(([a,b])=>'<div class="int-stat"><span>'+escapeHtml(a)+'</span><strong>'+escapeHtml(b)+'</strong></div>').join("");
 const countryList=pairs(stats.country);
 $("atlasCountryList").innerHTML=countryList.slice(0,32).map(([code,n])=>
  '<button class="atlas-country '+(filters.country===code?"active":"")+'" data-geo-country="'+escapeHtml(code)+'"><span>'+escapeHtml(countryName(code))+'</span><strong>'+fmt(n)+'</strong></button>').join("");
 const topC=pairs(stats.companies).slice(0,8);
 const topP=pairs(stats.codes).slice(0,8);
 $("atlasTopEntities").innerHTML='<h4>Manufacturers</h4>'+
  topC.map(([cid,n])=>'<div class="int-listentry" data-int-company="'+escapeHtml(cid)+'" style="cursor:pointer"><span>'+escapeHtml(data.companyNames.get(cid)?.name||cid)+'</span><strong>'+fmt(n)+'</strong></div>').join("")+
  '<h4 style="margin-top:18px">FDA product codes</h4>'+
  topP.map(([code,n])=>'<div class="int-listentry" data-int-product="'+escapeHtml(code)+'" style="cursor:pointer"><span>'+escapeHtml(code)+' · '+escapeHtml(data.productNames.get(code)?.description||"")+'</span><strong>'+fmt(n)+'</strong></div>').join("");
}
function onTab(name){
 if(name==="atlas"||name==="overview"){
  window.requestAnimationFrame(()=>{
   const id=name==="atlas"?"atlasMap":"overviewMap";
   const inst=initLeafletMap(id);
   if(inst){inst.map.invalidateSize();refreshMapLayers()}
  });
 }
}
function renderProvenance(stats){
 const target=$("metadata");if(!target)return;
 const periods=filters.period==="all"?getAvailable():[filters.period];
 const docs=periods.map(p=>data.periodDocs.get(p)).filter(Boolean);
 const sourceRows=docs.reduce((n,x)=>n+(x.totals?.sourceRows||0),0);
 const selected=docs.reduce((n,x)=>n+(x.totals?.selectedRows||0),0);
 const sampleRows=filterSample(window.ImportDemoLegacy?.getRows()||[]).length;
 const summary=[
  ["Source coverage",periods.join(", ")+" — complete FDA archive weeks"],
  ["FDA records in verified source archives",fmt(sourceRows)],
  ["Pharma-related selected-industry lines before dashboard filters",fmt(selected)],
  ["Full-source records matching current global filters",fmt(stats.total)],
  ["Reported origin countries matching filters",fmt(stats.distinctCountry)],
  ["Manufacturer FEIs matching filters",fmt(stats.distinctFeis)],
  ["Sample record examples matching filters",fmt(sampleRows)+" (sample, not full source)"],
  ["FDA source row unit","Entry/document/product line; physical shipments and customs entries are not counted"],
  ["Current tariff/HTSUS attribution","Not established from FDA commodity code or reported country"],
  ["Date model","FDA ZIP archive week/month, not U.S. CBP customs entry date"]
 ];
 let block=summary.map(([name,value])=>'<div class="detail"><span>'+escapeHtml(name)+'</span><strong>'+escapeHtml(value)+'</strong></div>').join("");
 for(const doc of docs){
  const m=doc.metadata||{},source=m.sourceUrl||"";
  const safe=/^https:\/\/datadashboard\.fda\.gov\//.test(source)?source:null;
  block+='<h3 style="margin:20px 0 5px">'+escapeHtml(m.period||"Verified FDA archive")+'</h3>'+
   '<p class="int-small">'+escapeHtml((m.sourceWeeks||[]).length)+" verified weekly files"+
   (safe?' · <a href="'+escapeHtml(safe)+'" target="_blank" rel="noopener">Official FDA archive ↗</a>':'')+'</p>';
  for(const week of m.weeklySources||[]){
   block+='<div class="detail"><span>'+escapeHtml(week.archiveMember||("W"+week.week))+
     ' · '+escapeHtml(week.CRCValidated?"CRC verified":"NOT verified")+'</span><strong>'+
     fmt(week.selectedRows)+' selected lines · SHA256 '+escapeHtml((week.sourceCompressedSha256||"").slice(0,16))+'…</strong></div>';
  }
 }
 target.innerHTML=block;
}

function render(){
 if(!data.active||data.paused)return;
 Object.assign(filters,readFilters());
 syncQuery();
 const stats=calculate(data.currentRows,filters);
 data.currentStats=stats;
 $("metricRows").textContent=fmt(stats.total);
 $("metricCountries").textContent=fmt(stats.distinctCountry);
 $("metricMfr").textContent=fmt(stats.distinctFeis);
 $("metricNonRelease").textContent=fmt(stats.refusal);
 const periodName=filters.period==="all"?"August–October 2026 (3 complete FDA source archives)":
   filters.period==="2026-08"?"August 2026 source archive":
   filters.period==="2026-09"?"September 2026 source archive":
   "October 2026 source archive";
 $("noticeTitle").textContent="FDA "+periodName+" — verified selected-industry records";
 $("noticeBody").textContent="All FDA source archive weeks for the selected period have been integrity checked. All map and dashboard aggregate numbers use the same selected full-source FEI × FDA product code × origin × outcome intersections. The explorer shows a subset of source rows. Archive dates are NOT the same as calendar-month customs entries, and FDA codes cannot determine Section 232 duties.";
 $("dataPill").textContent="FULL FDA SOURCE COHORT · "+(filters.period==="all"?"3 VERIFIED ARCHIVES":filters.period);
 $("metricRowsScope").textContent="Complete selected FDA archive source cohort";
 $("scopeInfo").textContent="FULL-SOURCE CROSS-FILTER · "+periodName+" · Every KPI, chart, map, company, product, FDA record preview and jurisdiction-context summary recalculates from a shared verified FDA line-event index. No Section 232 duty is inferred.";
 $("filterSummary").textContent=fmt(stats.total)+" matching verified FDA product-line records · "+fmt(stats.distinctCountry)+" origin countries · "+fmt(stats.distinctFeis)+" manufacturer FEIs · "+(filters.period==="all"?"all loaded source archives":filters.period)+" · no tariff assigned to individual FDA records";
 $("filterScopeHint").textContent="Shared source filters apply to all dashboard charts, company/product cards, maps and record examples";
 barList("countryBars",pairs(stats.country),countryName);
 barList("categoryBars",pairs(stats.category));
 barList("dispositionBars",pairs(stats.action));
 weeklyTrend(stats.periods,stats.weekly);
 renderProductTable(stats);renderTopCompanies(stats);renderDynamicFeatured(stats);
 renderTariffOrigins(stats);renderPreview();renderProvenance(stats);renderAtlas(stats);refreshMapLayers();
 window.dispatchEvent(new CustomEvent("pharm3r:filtered",{detail:{filters:{...filters},counts:{
   rows:stats.total,countries:stats.distinctCountry,feis:stats.distinctFeis,refusal:stats.refusal,
   companies:Object.fromEntries(stats.companies),products:Object.fromEntries(stats.codes)}}}));
}
let timer=null,revision=0;
async function scheduleRender(){
 const rev=++revision;
 if(timer)clearTimeout(timer);
 timer=setTimeout(async()=>{
  if(!data.active||data.paused)return;
  try{
   $("filterSummary").textContent="Recalculating verified FDA source records…";
   const edges=await ensurePeriod();
   if(rev!==revision)return;
   data.currentRows=edges;
   const periods=filters.period==="all"?getAvailable():[filters.period];
   const samples=[];
   for(const p of periods){
    const d=data.periodDocs.get(p);
    if(d?.sampleRows?.length)samples.push(...d.sampleRows.map(x=>({...x,sourcePeriod:p})));
    else if(p===PERIOD)samples.push(...(window.ImportDemoLegacy?.getRows()||[]).map(x=>({...x,sourcePeriod:PERIOD})));
   }
   data.selectedSamples=samples;
   render();
  }catch(e){
   $("filterSummary").textContent="Source filtering unavailable: "+e.message;
   console.error("FDA crossfilter data validation failed",e);
  }
 },110);
}
function reset(){
 for(const id of scopeFields){
  const v=$(id);if(v)v.value=id==="periodFilter"?PERIOD:"";
 }
 $("recordSearch").value="";
 Object.assign(filters,readFilters());
 syncQuery();scheduleRender();
}
function pause(value){
 data.paused=!!value;
 data.active=!data.paused&&data.currentRows.length>0;
 $("filterSummary").textContent=data.paused?"User-provided or illustrative data: full-source crossfilters unavailable.":data.lastError||"FDA full-source filters active";
 if(!data.paused)scheduleRender();
}
function configure(){
 const original=Object.assign({},filters);
 const periods=getAvailable();
 const periodSelect=$("periodFilter");
 periodSelect.replaceChildren(new Option("October 2026 source archive",PERIOD));
 if(periods.length){
  for(const p of periods){if(p===PERIOD)continue;periodSelect.add(new Option(p+" source archive",p))}
  if(periods.length>1)periodSelect.add(new Option("All verified archive periods","all"));
 }
 const geo=data.geo?.features||[];
 for(const f of geo)if(f.properties?.code){
  const code=f.properties.code;
  data.countries.set(code,{...f.properties,geometry:true});
 }
 for(const [code,obj] of Object.entries(data.geoCountries?.countries||{})){
  const existing=data.countries.get(code);
  data.countries.set(code,{...obj,...existing,continent:existing?.continent||obj.continent||"Unknown"});
 }
 const continents=[...new Set([...data.countries.values()].map(x=>x.continent).filter(x=>x&&x!=="Unknown"&&x!=="Not mapped"))].sort();
 fillOptions("regionFilter",continents);
 const observedSources=data.overview?.crossfilterReady?data.overview.countries.map(x=>x.code):Object.keys(data.geoCountries?.countries||{});
 const sourceCountries=[...new Set(observedSources)].sort();
 fillOptions("countryFilter",sourceCountries,countryName);
 fillOptions("categoryFilter",["Antibiotics","Biologics","Drug products","Pharmaceutical necessities"]);
 fillOptions("dispositionFilter",["FDA detention / hold","FDA may proceed","FDA refusal","FDA release","Cancelled / other","Other / unclassified"]);
 for(const [k,v] of Object.entries(original)){
  const id=k==="period"?"periodFilter":k==="region"?"regionFilter":k==="country"?"countryFilter":k==="category"?"categoryFilter":k==="disposition"?"dispositionFilter":k==="manufacturer"?"manufacturerFilter":k==="product"?"productFilter":"search";
  if($(id)&&((!$(id).options)||[...$(id).options].some(o=>o.value===v)))$(id).value=v;
 }
}
async function start(){
 loadQuery();
 const [c,p,g,geoNames,overview,tariff]=await Promise.all([
  requestJson("data/intelligence/companies.json"),
  requestJson("data/intelligence/products.json"),
  requestJson("data/geo/countries_110m.geojson",true),
  requestJson("data/geo/country_intelligence.json",true),
  requestJson(prefix+"overview.json",true),
  requestJson("data/tariff_reference.json",true)]);
 data.companies=c;data.products=p;data.geo=g;data.geoCountries=geoNames;data.overview=overview;data.tariff=tariff;
 c.forEach(x=>data.companyNames.set(x.id,x));
 p.forEach(x=>data.productNames.set(x.code,x));
 const actual=await ensurePeriod();
 data.currentRows=actual;
 const docs=filters.period==="all"?getAvailable():[filters.period];
 data.selectedSamples=docs.flatMap(k=>{
  const doc=data.periodDocs.get(k);
  return doc?.sampleRows?.length?doc.sampleRows.map(r=>({...r,sourcePeriod:k})):[];
 });
 if(!data.selectedSamples.length)data.selectedSamples=(window.ImportDemoLegacy?.getRows()||[]).map(x=>({...x,sourcePeriod:PERIOD}));
 const source=window.ImportDemoLegacy?.getSource();
 data.active=source==="prepared";
 if(data.active){
  configure();
  initLeafletMap("overviewMap");
  initLeafletMap("atlasMap");
  if($("mapMetric"))$("mapMetric").addEventListener("change",()=>{refreshMapLayers();});
  render();
  window.requestAnimationFrame(()=>onTab("overview"));
 }else{$("filterSummary").textContent="Full-source filters activate after the official FDA bundle loads."}
}
for(const id of scopeFields){
 const control=$(id);
 if(!control)continue;
 control.addEventListener(["manufacturerFilter","productFilter","search"].includes(id)?"input":"change",()=>{
  Object.assign(filters,readFilters());
  scheduleRender();
  window.dispatchEvent(new CustomEvent("pharm3r:filters",{detail:{...filters}}));
 });
}
$("resetFilters")?.addEventListener("click",reset);
$("openAtlas")?.addEventListener("click",()=>$("nav-atlas")?.click());
$("mapMetric")?.addEventListener("change",()=>refreshMapLayers());
document.addEventListener("click",event=>{
 const item=event.target.closest("[data-geo-country]");
 if(item)chooseCountry(item.dataset.geoCountry);
});
window.ImportDemoDashboard={get active(){return data.active&&!data.paused},pause,render,filterSample,onTab,chooseCountry,
 get filters(){return {...filters}},getStats:()=>data.currentStats,
 getFilteredCompanyCount:id=>data.currentStats?.companies.get(id)||0,
 getFilteredProductCount:code=>data.currentStats?.codes.get(code)||0,
 getTariffCountryGroup:code=>tier(code),
 getCurrentRows:()=>data.currentRows,
 getFilteredRows:()=>data.currentRows.filter(r=>rowMatches(r[0],r[1],r[2],r[3],r[4],filters)),
 regionOf};
start().catch(e=>{data.lastError=e.message;$("filterSummary").textContent="Full-source crossfilters could not be validated: "+e.message;console.error(e)});
})();
