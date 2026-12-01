/* Section 232 pharmaceutical tariff SCREENING — not a customs determination.
 * Loads genuine 149-code amended BIS Annex I (Sep 23, 2026), with official
 * dated CBP Chapter 99 rules and latest USITC Revision 23 metadata.
 * Never maps an FDA product code, FEI or reported origin to a tariff code.
 */
(()=>{
"use strict";
const area=document.getElementById("tariff-checker");
if(!area)return;
const esc=v=>String(v??"").replace(/[&<>"']/g,x=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[x]));
let reference=null,ready=null;
const current=new Date("2026-12-01T12:00:00Z");
const countries={
 IN:"India",CN:"China",CA:"Canada",US:"United States",GB:"United Kingdom",
 DE:"Germany",IE:"Ireland",FR:"France",IT:"Italy",JP:"Japan",KR:"South Korea",
 CH:"Switzerland",LI:"Liechtenstein",MX:"Mexico",SG:"Singapore",TW:"Taiwan",
 AU:"Australia",BR:"Brazil",VN:"Vietnam",NL:"Netherlands"
};
const form=()=>'<div class="int-panel">'+
'<div class="int-kicker">U.S. customs / Section 232 pharmaceutical tariff</div>'+
'<h3>Check a verified HTSUS classification against the 2026 pharmaceutical annex</h3>'+
'<p>All inputs below are user-supplied scenario assumptions. The FDA shipment database does not contain customs tariff codes, declared patent status, company-specific approvals, or customs transaction values.</p>'+
'<div class="int-searchbox" style="padding:12px 0;border:0">'+
'<label style="flex:1;min-width:180px;font-size:12px;font-weight:700">Ten-digit U.S. HTSUS<br><input id="tariff-hts" placeholder="e.g., 3002.13.0010" aria-label="10-digit HTSUS classification"></label>'+
'<label style="flex:1;min-width:140px;font-size:12px;font-weight:700">Customs origin (ISO-2)<br><input id="tariff-origin" maxlength="2" placeholder="IN" aria-label="Customs origin two-letter country code" list="tariff-origins"><datalist id="tariff-origins">'+Object.entries(countries).map(([k,v])=>'<option value="'+esc(k)+'">'+esc(v)+'</option>').join("")+'</datalist></label>'+
'<label style="flex:1;min-width:160px;font-size:12px;font-weight:700">U.S. entry date<br><input type="date" id="tariff-entry-date" value="2026-12-01" aria-label="U.S. customs entry date"></label>'+
'<label style="flex:1;min-width:195px;font-size:12px;font-weight:700">Product/status for this scenario<br><select id="tariff-article-status" aria-label="Product status">'+
'<option value="unknown">Unknown — no classification</option>'+
'<option value="patented">Verified covered patented pharmaceutical / API / KSM</option>'+
'<option value="generic">Documented qualifying generic or biosimilar</option>'+
'<option value="research">Documented solely clinical trial, R&D or noncommercial use</option>'+
'<option value="other">Other / not established as patented or generic</option>'+
'</select></label></div>'+
'<div class="int-searchbox" style="padding:8px 0;border:0;gap:12px">'+
'<label style="font-size:12px;flex:1;min-width:200px"><strong>Annex III company status</strong><br><select id="tariff-annex3" style="margin-top:6px;width:100%"><option value="unknown">Not verified</option><option value="yes">User asserts product of Annex III-listed company</option><option value="no">User asserts not Annex III</option></select></label>'+
'<label style="font-size:12px;flex:1;min-width:200px"><input type="checkbox" id="tariff-verified" style="width:auto;min-width:0;flex:none;margin-right:7px">I have independently validated the supplied classification, customs origin and product attributes.</label>'+
'<button class="btn primary" id="tariff-check">Screen scenario</button></div>'+
'<div class="int-alert" id="tariff-context">No official HTS mapping is available from the FDA product-code dataset. Input a customs HTSUS code obtained from independent classification evidence.</div>'+
'<div id="tariff-result" style="margin-top:17px"></div></div>';
const rateRows=(r)=>'<div class="int-panel"><h3>Published Section 232 reference headings</h3><p>Rates are conditional; some are combined with Column 1 duty and others are additional only. This is not a legal determination of a particular import.</p>'+
'<div class="int-table"><table><thead><tr><th>Chapter 99</th><th>Conditional treatment</th><th>Required condition</th></tr></thead><tbody>'+
r.rules.map(x=>'<tr style="cursor:default"><td><strong>'+esc(x.chapter99)+'</strong></td><td>'+esc(x.conditionalRate)+'</td><td>'+esc(x.condition)+'</td></tr>').join("")+'</tbody></table></div>'+
'<p class="int-small" style="margin-top:10px">As of '+esc(r.verifiedAsOf)+' · Commerce annex effective '+esc(r.legalEffectiveDate)+' · USITC '+esc(r.htsRevision)+' published '+esc(r.htsRevisionPublished)+
' · '+r.annexI_count+' unique 10-digit Annex I HTSUS entries.</p></div>';
async function load(){
  if(reference)return reference;
  if(ready)return ready;
  ready=fetch("data/tariff_reference.json",{cache:"no-cache"}).then(r=>{
    if(!r.ok)throw Error("Tariff reference unavailable (HTTP "+r.status+")");
    return r.json();
  }).then(d=>{
    if(!d.annexI_count||!Array.isArray(d.annexI_codes)||d.annexI_codes.length!==d.annexI_count)throw Error("Published tariff reference failed integrity checks");
    reference=d;return d;
  }).catch(e=>{ready=null;throw e});
  return ready;
}
function scenario(){
  const raw=document.getElementById("tariff-hts").value.trim();
  const digits=raw.replace(/\D/g,"");
  const code=/^\d{10}$/.test(digits)?digits.slice(0,4)+"."+digits.slice(4,6)+"."+digits.slice(6):null;
  const origin=document.getElementById("tariff-origin").value.trim().toUpperCase();
  const date=document.getElementById("tariff-entry-date").value;
  const status=document.getElementById("tariff-article-status").value;
  const annex3=document.getElementById("tariff-annex3").value;
  const checked=document.getElementById("tariff-verified").checked;
  const listed=code&&reference.annexI_codes.includes(code);
  const in15=reference.countryGroups.fifteenPercentCombined.includes(origin);
  const r=[];let headline="",state="needs-review",provision="",treatment="",notes=[];
  if(!code){
    headline="HTSUS classification required";
    notes.push("Enter a valid independently determined 10-digit HTSUS code. FDA commodity codes are not HTS codes.");
  }else if(!date||isNaN(new Date(date+"T12:00:00Z"))){
    headline="Valid customs entry date required";
  }else if(!/^[A-Z]{2}$/.test(origin)){
    headline="Customs country of origin required";
  }else if(!listed){
    headline="No match to the amended September 2026 Annex I list";
    notes.push("This code is not in the 149 items extracted from the September 23 amendment. That does NOT establish zero duty or exemption; review the latest Chapter 99 notes, Annex IV and other applicable tariffs.");
  }else if(status==="unknown"){
    headline="HTSUS is in Annex I; pharmaceutical status is unresolved";
    notes.push("A listed HTSUS code does not establish whether the shipment is a patented finished drug, associated API, key starting material, qualifying generic or another article.");
  }else if(origin==="US"){
    headline="Conditional U.S.-origin pharmaceutical treatment";
    state="conditional";treatment="No additional Section 232 pharmaceutical duty for verified U.S.-origin products";
    notes.push("Validate origin under applicable customs law. FDA-reported origin is not sufficient evidence.");
  }else{
    const dateEarly=date<"2026-09-29";
    if(date<"2026-07-31"){
      headline="Section 232 pharmaceutical implementation not yet effective on this entry date";
      state="conditional";notes.push("Confirm whether any other duties applied on the historical entry date.");
    }else if(dateEarly&&annex3!=="yes"){
      headline="Historical Annex III company status must be documented";
      notes.push("Between July 31 and September 28, 2026, the pharmaceutical Section 232 provisions took effect for products of listed Annex III companies, not all other companies.");
    }else{
      state="conditional";
      if(status==="generic"){provision="9903.04.67";treatment="0% additional Section 232 (conditional qualifying generic/biosimilar)";}
      else if(status==="research"){provision="9903.04.70";treatment="0% additional Section 232 (solely qualifying clinical trial/R&D/noncommercial use)";}
      else if(status==="other"){provision="9903.04.69";treatment="0% additional Section 232 may apply to items neither covered patented nor qualifying generic (verify definitions)";}
      else if(origin==="GB"){provision="9903.04.63";treatment="0% additional Section 232, if qualifying U.K. product";}
      else if(in15){provision="9903.04.62";treatment="15% COMBINED Column 1 + Section 232, subject to lower applicable treatment";}
      else{provision="9903.04.60";treatment="100% COMBINED Column 1 + Section 232, absent lower applicable provision";}
      headline="Conditional U.S. pharmaceutical Section 232 scenario";
      notes.push("This is an illustrative rule screen, not an importer-specific or customs entry determination.");
      notes.push("Commerce-approved onshoring, MFN pricing, specialty eligibility, urgent-health approvals and other applicable tariff rules may change treatment.");
    }
  }
  if(code&&listed)notes.unshift("Official amended Annex I contains "+code+" (HTSUS nomenclature revision check separately where needed).");
  if(reference.htsRevisionLookupAvailable&&reference.htsDescriptions[code])notes.unshift("USITC HTS Revision 23 description: "+reference.htsDescriptions[code]);
  if(!checked)notes.unshift("Inputs are NOT independently verified. Do not use this conditional rate as a legal conclusion or financial calculation.");
  const style=state==="conditional"?"secondary":"neutral";
  return '<div class="int-panel" style="border-left:4px solid var(--terr)"><div class="int-kicker">'+esc(state==="conditional"?"Conditional regulation screen":"Missing evidence")+'</div>'+
    '<h3>'+esc(headline)+'</h3>'+
    (provision?'<p>Possible Chapter 99 heading: <strong>'+esc(provision)+'</strong></p>':'')+
    (treatment?'<div class="int-hero" style="padding:16px;margin:12px 0"><strong>'+esc(treatment)+'</strong></div>':'')+
    '<div class="int-list">'+notes.map(x=>'<div class="int-listentry"><span>'+esc(x)+'</span></div>').join("")+'</div>'+
    '<div class="int-actions"><a class="int-action" href="https://content.govdelivery.com/accounts/USDHSCBP/bulletins/42cf077" target="_blank" rel="noopener">CBP implementation instructions ↗</a>'+
    '<a class="int-action" href="https://www.usitc.gov/2026_hts_revision_23" target="_blank" rel="noopener">Current USITC revision ↗</a></div></div>';
}
async function init(){
  area.innerHTML='<div class="int-panel"><div class="int-skeleton">Loading official tariff classifications and dated customs rules…</div></div>';
  try{
    const r=await load();
    area.innerHTML=form()+rateRows(r);
    const hts=document.getElementById("tariff-hts");
    hts.addEventListener("change",()=>{document.getElementById("tariff-result").innerHTML=""});
    document.getElementById("tariff-check").addEventListener("click",()=>{document.getElementById("tariff-result").innerHTML=scenario()});
    prefillContext();
  }catch(e){area.innerHTML='<div class="int-alert">Unable to verify the published tariff reference: '+esc(e.message)+'. This page does not produce a tariff result without verified source data.</div>'}
}
function prefillContext(){
  const hash=location.hash.replace(/^#\/?/,"");
  if(!hash.startsWith("tariff?"))return;
  const query=new URLSearchParams(hash.slice("tariff?".length));
  const origin=query.get("origin")||"";
  const fda=query.get("fda")||"";
  const fei=query.get("fei")||"";
  if(origin&&/^[A-Za-z]{2}$/.test(origin))document.getElementById("tariff-origin").value=origin.toUpperCase();
  document.getElementById("tariff-context").innerHTML=
    '<strong>FDA source context (not customs classification): </strong>'+
    esc(fda?"FDA product code "+fda:fei?"FDA manufacturer FEI "+fei:"No specific product or manufacturer selected")+
    (origin?" · Reported origin "+esc(origin.toUpperCase()):"")+
    '<p style="margin:7px 0 0">We did <strong>not</strong> infer an HTSUS number, patent status or exemption from these FDA identifiers. Independently establish each missing field before assessing duty.</p>';
}
function navTariff(){
  if(location.hash.startsWith("#/tariff")){
    document.getElementById("nav-tariff")?.click();
    if(reference&&document.getElementById("tariff-origin"))prefillContext();
  }
}
document.addEventListener("click",e=>{
  if(!e.target.closest("#nav-tariff"))return;
  if(!location.hash.startsWith("#/tariff"))location.hash="#/tariff";
});
window.addEventListener("hashchange",navTariff);
window.addEventListener("pharm3r:filters",event=>{
  const f=event.detail||{};
  const input=document.getElementById("tariff-origin"),context=document.getElementById("tariff-context");
  if(!input||!context)return;
  const sourceOrigin=/^[A-Z]{2}$/.test(f.country||"")?f.country:"";
  if(sourceOrigin)input.value=sourceOrigin;
  document.getElementById("tariff-result").innerHTML="";
  const details=[];
  if(sourceOrigin)details.push("FDA-reported origin "+sourceOrigin+" (not yet a legally validated customs origin)");
  if(f.product)details.push("FDA product-code/description filter: "+f.product);
  if(f.manufacturer)details.push("Reported manufacturer filter: "+f.manufacturer);
  context.textContent=details.length?("Dashboard source-filter context: "+details.join(" · ")+". No HTSUS number, patent status or exemption is inferred from FDA data."):"No independent FDA-to-HTSUS correspondence is established; enter a separately validated customs classification.";
});
init();
if(location.hash.startsWith("#/tariff"))navTariff();
})();
