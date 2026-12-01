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
const form=()=>'<section class="int-panel tariff-screen-card" aria-labelledby="tariff-scenario-title">'+
'<div class="tariff-heading"><div class="int-kicker">2026 U.S. customs screening / Section 232</div>'+
'<h3 id="tariff-scenario-title">Screen a verified pharmaceutical HTSUS classification</h3>'+
'<p>Enter independent customs evidence to evaluate a conditional regulatory scenario. FDA import lines do not provide HTSUS classifications, patent status, or CBP transaction values.</p></div>'+
'<div class="tariff-field-grid">'+
'<label class="tariff-field"><span>Ten-digit U.S. HTSUS</span><input id="tariff-hts" placeholder="3002.13.0010" inputmode="numeric" autocomplete="off" aria-label="10-digit HTSUS classification">'+
'<small>Use a verified customs classification</small></label>'+
'<label class="tariff-field"><span>Customs origin (ISO-2)</span><input id="tariff-origin" maxlength="2" placeholder="IN" autocapitalize="characters" aria-label="Customs origin two-letter country code" list="tariff-origins"><datalist id="tariff-origins">'+Object.entries(countries).map(([k,v])=>'<option value="'+esc(k)+'">'+esc(v)+'</option>').join("")+'</datalist>'+
'<small>Not necessarily the FDA-reported origin</small></label>'+
'<label class="tariff-field"><span>U.S. customs entry date</span><input type="date" id="tariff-entry-date" value="2026-12-01" aria-label="U.S. customs entry date"><small>Applicable effective-date rules</small></label>'+
'<label class="tariff-field tariff-status-field"><span>Product status / intended use</span><select id="tariff-article-status" aria-label="Product status">'+
'<option value="unknown">Unknown — not yet classified</option>'+
'<option value="patented">Verified covered patented pharmaceutical / API / KSM</option>'+
'<option value="generic">Documented qualifying generic or biosimilar</option>'+
'<option value="research">Solely qualifying clinical trial, R&D or noncommercial use</option>'+
'<option value="other">Other / not established as patented or generic</option>'+
'</select><small>Status must be independently established</small></label></div>'+
'<div class="tariff-bottom-grid">'+
'<label class="tariff-field tariff-annex-field"><span>Annex III company status</span><select id="tariff-annex3" aria-label="Annex III company status">'+
'<option value="unknown">Not independently verified</option><option value="yes">User asserts product of Annex III-listed company</option>'+
'<option value="no">User asserts not Annex III</option></select></label>'+
'<label class="tariff-confirm"><input type="checkbox" id="tariff-verified"><span>I independently validated the HTSUS classification, customs origin, and product attributes.</span></label>'+
'<button class="btn primary tariff-submit" id="tariff-check" type="button">Screen scenario</button></div>'+
'<div class="int-alert tariff-source-context" id="tariff-context">No official HTS mapping is available from the FDA product-code dataset. Enter an independently verified customs HTSUS classification to screen the rule.</div>'+
'<div id="tariff-result" class="tariff-result" aria-live="polite"></div>'+
'</section>';
const rateRows=r=>'<section class="int-panel tariff-reference-card" aria-labelledby="tariff-reference-heading">'+
'<div class="tariff-reference-head"><div><div class="int-kicker">Regulatory reference / U.S. Chapter 99</div>'+
'<h3 id="tariff-reference-heading">Published Section 232 reference headings</h3>'+
'<p>Rates depend on product eligibility, date, jurisdiction, and applicable exemptions. These are not assigned duties for FDA import records.</p></div>'+
'<span class="int-tag">Source-verified rules</span></div>'+
'<div class="int-table tariff-rule-table"><table><thead><tr><th>Chapter 99</th><th>Conditional treatment</th><th>Required condition / evidence</th></tr></thead><tbody>'+
r.rules.map(x=>'<tr><td><strong>'+esc(x.chapter99)+'</strong></td><td>'+esc(x.conditionalRate)+'</td><td>'+esc(x.condition)+'</td></tr>').join("")+'</tbody></table></div>'+
'<p class="int-small tariff-reference-note">Verified as of '+esc(r.verifiedAsOf)+' · Commerce annex effective '+esc(r.legalEffectiveDate)+
' · '+esc(r.htsRevision)+' published '+esc(r.htsRevisionPublished)+
' · '+r.annexI_count+' unique ten-digit Annex I HTSUS entries</p></section>';
const ribbon=r=>'<div class="tariff-stat-grid" aria-label="Verified regulatory reference coverage">'+
'<div class="tariff-stat"><span>Annex I coverage</span><strong>'+r.annexI_count+'</strong><small>Official ten-digit HTSUS entries</small></div>'+
'<div class="tariff-stat"><span>HTS reference version</span><strong>Rev. 23</strong><small>USITC · '+esc(r.htsRevisionPublished)+'</small></div>'+
'<div class="tariff-stat"><span>Screening status</span><strong>Conditional</strong><small>Customs liability not established from FDA data</small></div>'+
'</div>';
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
  return '<div class="int-panel tariff-scenario-result" style="border-left:4px solid var(--terr)"><div class="int-kicker">'+esc(state==="conditional"?"Conditional regulation screen":"Missing evidence")+'</div>'+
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
    area.innerHTML=ribbon(r)+form()+rateRows(r);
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
