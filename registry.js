/* Open-source FDA NDC, Drugs@FDA and Orange Book enrichment.
 * Exact legal-name matches are explicitly separate evidence; never call an
 * NDC labeler an FDA import FEI's proven physical manufacturer.
 */
(()=>{
"use strict";
const el=id=>document.getElementById(id);
const esc=v=>String(v??"").replace(/[&<>"']/g,x=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[x]));
const fmt=v=>Number(v||0).toLocaleString("en-US");
const norm=v=>String(v??"").toLowerCase().trim();
const base="data/registries/";
let loaded=null,manifest=null,companyData=null,index=[],page=0,query="",mode="all",activeId=null;
let appsPromise=null,orangePromise=null,routeLock=false;
const cache=new Map(),pageSize=40;
const sourceNdc="https://open.fda.gov/apis/drug/ndc/";
const sourceApps="https://open.fda.gov/apis/drug/drugsfda/";
const sourceOrange="https://www.fda.gov/drugs/drug-approvals-and-databases/orange-book-data-files";
const sourceRecalls="https://open.fda.gov/apis/drug/enforcement/";
async function get(path){
 const response=await fetch(base+path,{cache:"no-cache"});
 if(!response.ok)throw Error(path+": HTTP "+response.status);
 return response.json();
}
async function ensure(){
 if(loaded)return loaded;
 loaded=Promise.all([get("manifest.json"),get("companies.json"),get("ndc_index.json")])
  .then(([m,c,i])=>{
   if(m.counts.ndcProductNameMatched!==i.length)throw Error("NDC index fails official source reconciliation");
   if(!m.meta?.sources?.ndc?.zipSHA256)throw Error("Missing original FDA source hash");
   manifest=m;companyData=c;index=i;
   return true;
  }).catch(e=>{loaded=null;throw e});
 return loaded;
}
function rowMatches(x){
 if(query){
  const terms=[x.productNdc,x.brandName,x.genericName,x.labelerName,x.application,...(x.ingredientNames||[])].join(" ").toLowerCase();
  if(!terms.includes(query.toLowerCase()))return false;
 }
 if(mode==="approved"&&!x.drugsFdaConfirmedApplication)return false;
 if(mode==="orange"&&!x.orangeBookApplicationListed)return false;
 if(mode==="unverified"&&x.drugsFdaConfirmedApplication)return false;
 // Global FDA source filters select the *manufacturer identities* represented
 // in that source cohort, never individual NDC shipment products.
 const controller=window.ImportDemoDashboard;
 if(controller?.active){
  const stats=controller.getStats();
  if(stats?.companies && !stats.companies.has(x.companyId))return false;
 }
 return true;
}
function note(){
 return '<div class="int-alert"><strong>Independent FDA source relationship:</strong> This product is listed in the FDA NDC Directory under a labeler whose normalized legal name exactly matches one FDA import manufacturer identity in the three-month archive. It does <strong>not</strong> prove a specific FDA import line equals this NDC, that an FEI physically manufactured the item, its tariff heading, its patent coverage, or the ingredient country of origin. An NDC listing alone is not FDA approval.</div>';
}
function rowDir(x){
 return '<tr data-ndc-view="'+esc(x.productNdc)+'" style="cursor:pointer"><td><strong>'+esc(x.brandName||x.genericName||"Unnamed drug")+'</strong>'+
  '<div class="int-small">'+esc(x.genericName||"")+'</div></td><td>'+esc(x.productNdc)+'</td>'+
  '<td>'+esc(x.labelerName)+'</td><td>'+esc(x.marketingCategory)+'</td>'+
  '<td>'+ (x.drugsFdaConfirmedApplication?'<span class="int-tag">Application verified</span>':'<span class="int-tag neutral">Unverified approval status</span>')+'</td></tr>';
}
function stat(label,val){return '<div class="int-stat"><span>'+esc(label)+'</span><strong>'+esc(val)+'</strong></div>'}
function directory(){
 const target=el("ndc-browser");
 if(!target)return;
 const match=index.filter(rowMatches);
 const pages=Math.max(1,Math.ceil(match.length/pageSize));
 page=Math.max(0,Math.min(page,pages-1));
 const windowed=match.slice(page*pageSize,(page+1)*pageSize);
 const controller=window.ImportDemoDashboard;
 const filtered=controller?.active?controller.getStats()?.companies?.size:null;
 target.innerHTML='<div class="int-hero"><div><div class="int-kicker">FDA marketed product registry / independent source evidence</div>'+
 '<h2>Marketed Drugs & NDC Products</h2><p>Cross-check marketed-drug listings, labeler identities, active ingredients and FDA application records, with original source provenance.</p></div><span class="int-tag">openFDA · '+esc(manifest.meta.manifestAsOf)+'</span></div>'+
 '<div class="int-wrap">'+
 '<div class="int-stats">'+stat("Source NDC entries",fmt(manifest.counts.ndcSourceRecords))+
 stat("Name-matched NDC products",fmt(manifest.counts.ndcProductNameMatched))+
 stat("Independent FDA companies",fmt(manifest.counts.companyNameMatched))+
 stat("Listed application IDs verified",fmt(manifest.counts.matchedNdcApplications))+'</div>'+
 note()+
 '<div class="int-searchbox"><input type="search" id="ndc-query" aria-label="Search FDA NDC products" value="'+esc(query)+'" placeholder="Search brand, ingredient, NDC, labeler or application">'+
 '<select id="ndc-status" aria-label="Drug regulatory source status">'+
 '<option value="all" '+(mode==="all"?"selected":"")+'>All reported NDC entries</option>'+
 '<option value="approved" '+(mode==="approved"?"selected":"")+'>Exact Drugs@FDA application match</option>'+
 '<option value="orange" '+(mode==="orange"?"selected":"")+'>Orange Book application source match</option>'+
 '<option value="unverified" '+(mode==="unverified"?"selected":"")+'>No Drugs@FDA application match</option>'+
 '</select><span class="int-count">'+fmt(match.length)+' matching listed drugs</span></div>'+
 (controller?.active?'<p class="int-small">Global FDA source filters are applied only to matching manufacturer identities ('+fmt(filtered)+' currently observed), not to a presumed NDC-to-shipment link.</p>':'')+
 '<div class="int-table"><table><thead><tr><th>Listed drug</th><th>Product NDC</th><th>FDA-reported labeler</th><th>Marketing category</th><th>Independent approval evidence</th></tr></thead><tbody>'+
 (windowed.map(rowDir).join("")||'<tr><td colspan="5">No independently listed marketed products match these filters.</td></tr>')+
 '</tbody></table></div>'+
 '<div class="int-pager"><span>'+fmt(match.length)+' name-matched NDC listings · page '+(page+1)+' of '+pages+'</span><div>'+
 '<button id="ndc-prev" '+(page===0?"disabled":"")+'>Previous</button> <button id="ndc-next" '+(page>=pages-1?"disabled":"")+'>Next</button></div></div>'+
 '<p class="int-small">Sources: <a href="'+sourceNdc+'" target="_blank" rel="noopener">FDA NDC Directory</a> · <a href="'+sourceApps+'" target="_blank" rel="noopener">Drugs@FDA</a> · <a href="'+sourceOrange+'" target="_blank" rel="noopener">Orange Book</a>. Source ZIP SHA-256 and export dates are recorded in the project data.</p></div>';
 el("ndc-query").addEventListener("input",e=>{query=e.target.value;page=0;directory();const c=el("ndc-query");c.focus();c.setSelectionRange(c.value.length,c.value.length)});
 el("ndc-status").addEventListener("change",e=>{mode=e.target.value;page=0;directory()});
 el("ndc-prev")?.addEventListener("click",()=>{page--;directory()});
 el("ndc-next")?.addEventListener("click",()=>{page++;directory()});
}
async function detailFor(idx){
 const path="company-products/"+idx.companyShard+".json";
 if(!cache.has(path))cache.set(path,get(path));
 const data=await cache.get(path);
 return (data[idx.companyId]||[]).find(r=>r.productNdc===idx.productNdc);
}
async function approvalFor(id){
 if(!id)return {approved:null,orange:null};
 if(!appsPromise)appsPromise=get("drugsfda_applications.json");
 if(!orangePromise)orangePromise=get("orangebook_applications.json");
 const [apps,orange]=await Promise.all([appsPromise,orangePromise]);
 return {approved:apps[id],orange:orange[id]};
}
function ingredientRows(ings){
 return (ings||[]).map(x=>'<div class="int-listentry"><span><strong>'+esc(x.name)+'</strong></span><strong>'+esc(x.strength)+'</strong></div>').join("")||
  '<div class="int-small">Ingredients not provided in this source row.</div>';
}
async function showProduct(ndc){
 const target=el("ndc-browser");
 const idx=index.find(x=>x.productNdc===ndc);
 if(!idx){target.innerHTML='<div class="int-alert">This NDC was not in the independently name-matched FDA listing cohort.</div>';return}
 target.innerHTML='<div class="int-skeleton">Loading official NDC product and application evidence…</div>';
 const [item,app]=await Promise.all([detailFor(idx),approvalFor(idx.application)]);
 if(!item)throw Error("Official FDA NDC index and company shard do not reconcile");
 const drugsfda=app.approved,orange=app.orange;
 const sourceLink="https://api.fda.gov/drug/ndc.json?search=product_ndc%3A%22"+encodeURIComponent(ndc)+"%22%26limit=1";
 target.innerHTML='<div class="int-wrap"><div class="int-breadcrumb"><button id="ndc-back">← NDC directory</button><span> / '+esc(ndc)+'</span></div>'+
 '<div class="int-hero"><div><div class="int-kicker">Official FDA product listing · separate from import line data</div>'+
 '<h2>'+esc(item.brandName||item.genericName||item.productNdc)+'</h2>'+
 '<p>'+esc(item.genericName||"")+' · '+esc(item.dosageForm||"Dosage form not listed")+' · '+esc(item.labelerName)+'</p></div><span class="int-tag">Product NDC '+esc(item.productNdc)+'</span></div>'+
 '<div class="int-stats">'+stat("Product NDC",item.productNdc)+stat("Application",item.application||"Unlinked")+
 stat("Drugs@FDA match",drugsfda?"Exact application":"Not established")+
 stat("Orange Book match",orange?"Exact application":"Not established")+'</div>'+
 note()+
 '<div class="int-grid"><div class="int-panel"><h3>Drug identity and ingredients</h3>'+
 '<p>From original NDC labeler-submitted product listing. Labeler need not be physical producer.</p>'+
 ingredientRows(item.activeIngredients)+
 '<div class="int-listentry"><span>Marketing category</span><strong>'+esc(item.marketingCategory)+'</strong></div>'+
 '<div class="int-listentry"><span>Reported marketing start</span><strong>'+esc(item.marketingStart||"Not provided")+'</strong></div>'+
 '<div class="int-listentry"><span>Routes</span><strong>'+esc((item.route||[]).join(", ")||"Not reported")+'</strong></div>'+
 '<div class="int-listentry"><span>Packages</span><strong>'+esc((item.packaging||[]).slice(0,8).join(", ")||"None listed")+'</strong></div></div>'+
 '<div class="int-panel"><h3>Exact Drugs@FDA application evidence</h3>'+
 (drugsfda?'<p>Separate FDA application record (not a confirmation of import-line identity).</p>'+
 '<div class="int-listentry"><span>Application sponsor</span><strong>'+esc(drugsfda.sponsorName)+'</strong></div>'+
 '<div class="int-listentry"><span>Application products</span><strong>'+fmt(drugsfda.products?.length)+'</strong></div>'+
 (drugsfda.products||[]).slice(0,5).map(x=>'<div class="int-listentry"><span>'+esc(x.brandName)+' '+esc(x.productNumber)+'</span><strong>'+esc(x.marketingStatus)+'</strong></div>').join(""):
 '<div class="int-alert">No exact application identifier was established in the FDA Drugs@FDA export; NDC marketing status is not evidence of approval.</div>')+
 '<p style="margin-top:12px">Orange Book: '+esc(orange?"Matching approved-drug application appears in independent source":"No matching application record in current linked Orange Book source")+'</p>'+
 (orange?orange.slice(0,4).map(x=>'<div class="int-listentry"><span>'+esc(x.tradeName||x.ingredient||x.productNumber)+'</span><strong>'+esc((x.therapeuticEquivalenceCodes||[]).join(", ")||"No TE code")+'</strong></div>').join(""):'')+
 '</div></div>'+
 '<div class="int-panel"><h3>Regulatory, patent and customs limitations</h3>'+
 '<p>The Orange Book may report patent and exclusivity information for specific application products; the presence or absence of a listed patent is not a Section 232 patent-status ruling, and never classifies the NDC ingredient to an HTS code. The FDA NDC Directory excludes many APIs, animal products, non-finished and in-process drugs.</p>'+
 '<div class="int-actions"><button class="int-action" id="ndc-open-company">Open matched FDA company profile →</button>'+
 '<button class="int-action" id="ndc-find-hts">Search related HTS description terms →</button>'+
 '<a class="int-action" href="'+sourceNdc+'" target="_blank" rel="noopener">Original FDA NDC directory ↗</a></div></div></div>';
 el("ndc-back").addEventListener("click",()=>{location.hash="#/ndc"});
 el("ndc-open-company").addEventListener("click",()=>{location.hash="#/company/"+encodeURIComponent(item.matchedFdaImportCompanyId)});
 el("ndc-find-hts").addEventListener("click",()=>{
   sessionStorage.setItem("importdemo_tariff_keyword",(item.activeIngredients?.[0]?.name||item.genericName||"").slice(0,90));
   location.hash="#/tariff";
 });
}
async function companyPanel(cid){
 const panel=el("company-registry-panel");
 if(!panel||panel.dataset.companyId!==cid)return;
 try{
  await ensure();
  const company=companyData[cid];
  if(!company){panel.innerHTML='<div class="int-panel"><h3>Independent drug registry enrichment</h3><p>No unique exact labeler/recalling-firm name association was identified in these FDA registry datasets. This is not evidence that this firm lacks marketed products or recalls.</p></div>';return}
  const ndcs=(company.labelerNdcs||[]).map(id=>index.find(x=>x.productNdc===id)).filter(Boolean);
  const tops=ndcs.slice(0,18);
  panel.innerHTML='<div class="int-panel"><div class="int-kicker">FDA NDC · Drugs@FDA · Orange Book · Enforcement</div>'+
   '<h3>Independent drug-product and regulatory evidence</h3>'+
   '<p>FDA NDC labeler or recall firm names matched exactly to this FDA-import manufacturer identity. <strong>Not a proven FEI-to-NDC, import shipment-to-product, company-parent, or physical manufacturing relationship.</strong></p>'+
   '<div class="int-stats">'+stat("NDC-listed products",company.ndcProductCount)+
   stat("Approval application IDs",Object.keys(company.applicationCounts||{}).length)+
   stat("Name-matched recall reports",company.recallReportCount)+
   stat("Verified FDA source exports",4)+'</div>'+
   (tops.length?'<div class="int-table" style="margin-top:14px"><table><thead><tr><th>Listed drug</th><th>NDC</th><th>Ingredient</th><th>Source</th></tr></thead><tbody>'+
    tops.map(x=>'<tr data-ndc-view="'+esc(x.productNdc)+'"><td><strong>'+esc(x.brandName||x.genericName||"Unnamed")+'</strong></td><td>'+esc(x.productNdc)+'</td><td>'+esc((x.ingredientNames||[]).slice(0,3).join("; "))+'</td><td>'+esc(x.drugsFdaConfirmedApplication?"NDC + Drugs@FDA":"NDC listing only")+'</td></tr>').join("")+
    '</tbody></table></div>':'<p>No unique NDC labeler-name matches established.</p>')+
   (company.recallReports?.length?'<h4 style="margin-top:20px">Most recent independently name-matched drug recall reports</h4>'+
    '<div class="int-list">'+company.recallReports.slice(0,5).map(x=>
    '<div class="int-listentry"><span><strong>'+esc(x.recallNumber)+'</strong> · '+esc(x.classification)+' · '+esc(x.recallInitiationDate)+
    '<div class="int-small">'+esc(x.reason)+'</div></span></div>').join("")+'</div>':'')+
   '<p class="int-small">Complete original FDA source ZIP SHA-256 and records counts are retained in data/registries/manifest.json. Source name matches are not facility-specific enforcement findings.</p>'+
   '</div>';
 }catch(e){panel.innerHTML='<div class="int-alert">Independent FDA registry evidence could not be loaded: '+esc(e.message)+'</div>'}
}
async function route(){
 const path=decodeURIComponent(location.hash.replace(/^#\/?/,""));
 if(!/^ndc(?:\/|$)/.test(path))return;
 const target=el("ndc-browser");if(!target)return;
 routeLock=true;el("nav-ndc")?.click();routeLock=false;
 target.innerHTML='<div class="int-skeleton">Loading official FDA NDC and application registry indexes…</div>';
 try{await ensure();if(!location.hash.startsWith("#/ndc"))return;
  const split=path.split("/");
  if(split.length===1)directory();else await showProduct(split.slice(1).join("/"));
 }catch(e){target.innerHTML='<div class="int-alert">Unable to verify the NDC source index: '+esc(e.message)+'</div>'}
}
el("nav-ndc")?.addEventListener("click",()=>{if(!routeLock)location.hash="#/ndc"});
document.addEventListener("click",e=>{
 const t=e.target.closest("[data-ndc-view]");
 if(t)location.hash="#/ndc/"+encodeURIComponent(t.dataset.ndcView);
});
window.addEventListener("pharm3r:company-profile-rendered",e=>companyPanel(e.detail.companyId));
window.addEventListener("pharm3r:filtered",()=>{if(location.hash.startsWith("#/ndc")&&manifest)route()});
window.addEventListener("hashchange",route);
if(location.hash.startsWith("#/ndc"))route();
})();
