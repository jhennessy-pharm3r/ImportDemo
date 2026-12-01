"use strict";
(() => {
  const paths={
    facilities:"data/stago/facility_registry.json",
    candidateFeis:"data/regulated/stago_historical_fei_review.json",
    candidateRegistry:"data/regulated/stago_candidate_registry_review.json",
    catalogueHistory:"data/regulated/stago_catalogue_history.json",
    chargeReference:"data/regulated/refusal_charge_reference.json",
    htsReference:"data/regulated/hts_reference.json",
    htsHistory:"data/regulated/hts_normalized_history.json",
    history:"data/stago/corporate_history.json",
    products:"data/stago/regulatory/product_index.json",
    udi:"data/stago/udi/catalogue.json",
    catalog:"data/stago/catalogues/product_master.json",
    sds:"data/stago/sds/index.json",
    materials:"data/regulated/materials_reference.json",
    materialEvidence:"data/regulated/stago_product_material_evidence.json",
    historicalComposition:"data/regulated/stago_historical_fda_composition.json",
    recentComposition:"data/regulated/stago_recent_fda_composition.json",
    familyComposition:"data/regulated/stago_fda_family_material_evidence.json",
    sources:"data/regulated/source_registry.json",
    siteEvidence:"data/regulated/stago_regulatory_site_evidence.json",
    rules:"data/regulated/regulatory_rules.json",
    sourceExpansion:"data/regulated/source_expansion_status.json",
    import2016:"data/stago/historical/2016-01.json",
    import2026:"data/stago/historical/2026-10.json",
    importLines:"data/regulated/stago_import_lines.json",
    crosswalk:"data/regulated/stago_fda_code_crosswalk.json",
    coverage:"data/stago/historical/coverage.json",
    importer:"data/stago/importer_relationships/normalized.json",
    refusals:"data/stago/refusals/public_evidence.json",
    geodata:"data/geo/countries_110m.geojson",
    recalls:"data/stago/published/recall.json",
    enforcement:"data/stago/published/enforcement.json"
  };
  const data={},errors={};
  const $=id=>document.getElementById(id);
  const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const num=x=>x===null||x===undefined?"Not measured":Number(x).toLocaleString("en-US");
  const text=v=>String(v??"");
  const allowedTabs=new Set(["overview","company","products","materials","dea","animal","imports","timeline","sources","stago"]);
  const params=new URLSearchParams(location.search);
  const state={tab:"overview",q:params.get("q")||"",country:params.get("country")||"",
    category:params.get("category")||"",evidence:params.get("evidence")||"",
    product:params.get("product")||"",page:0};
  let leafletMap=null, mapRenderHandle=null, mapInvalidateHandle=null;
  function severity(status) {
    if(!status)return "unknown";
    if(/pending|potential|review|blocked|candidate|unresolved|requires|incomplete|failed|partial|not_|unverified|conflict/.test(status))return "review";
    if(/verified|documented_presence|confirmed|complete/.test(status))return "";
    return "unknown";
  }
  const pill=(label,level)=>'<span class="pill '+esc(level===undefined?severity(label):level)+'">'+esc(String(label).replace(/_/g," "))+'</span>';
  const sourceLink=(url,label="Source")=>url?'<a href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">'+esc(label)+'</a>':"Source unavailable";
  const card=(title,body,subtitle)=>'<section class="card"><div class="header-line"><div><h2>'+esc(title)+'</h2>'+(subtitle?'<p>'+esc(subtitle)+'</p>':'')+'</div></div>'+body+'</section>';
  const kpi=(label,value,foot)=>'<div class="stat"><div class="caps">'+esc(label)+'</div><b>'+esc(value)+'</b><small>'+esc(foot||"")+'</small></div>';
  const table=(heads,rows,empty="No verified records match these filters.")=>
    '<div class="scroll"><table class="table"><thead><tr>'+heads.map(h=>'<th>'+esc(h)+'</th>').join("")+
    '</tr></thead><tbody>'+(rows.length?rows.join(""):'<tr><td colspan="'+heads.length+'" class="empty">'+esc(empty)+'</td></tr>')+'</tbody></table></div>';
  const normal=s=>text(s).trim().toLowerCase();
  const contains=(fields)=>!state.q||fields.some(x=>normal(x).includes(normal(state.q)));
  const matchCountry=(v)=>!state.country || text(v).toUpperCase()===state.country;
  const all=(key)=>data[key]||{};
  const list=(key,prop)=>Array.isArray(all(key)[prop])?all(key)[prop]:[];
  let graph=null,lastScopeKey=null,lastScope=null;
  function scope(){
    const key=JSON.stringify([state.q,state.country,state.category,state.evidence,state.product]);
    if(key!==lastScopeKey){lastScope=graph.resolve(state);lastScopeKey=key;}
    return lastScope;
  }
  const locations=()=>scope().facilities;
  const catalogue=()=>scope().catalogue;
  const devices=()=>scope().udi;
  const mats=()=>scope().materials;
  const evid=()=>scope().evidence;
  function counts() {
    const docs=evid();
    return {facilities:locations().length,products:catalogue().length,udi:devices().length,
      materials:mats().length,documented:docs.filter(e=>e.evidence_status.startsWith("documented")).length,
      potential:docs.filter(e=>!e.evidence_status.startsWith("documented")).length};
  }
  function restoreURL(){
    const p=new URLSearchParams(location.search);
    state.q=p.get("q")||"";state.country=p.get("country")||"";
    state.category=p.get("category")||"";state.evidence=p.get("evidence")||"";
    state.product=p.get("product")||"";state.page=0;
    for(const k of ["q","country","category","evidence"]){if($(k))$(k).value=state[k];}
    render();
  }
  function pushURL(replace=false){
    const q=new URLSearchParams();
    for(const k of ["q","country","category","evidence","product"]){if(state[k])q.set(k,state[k]);}
    const url=location.pathname+(q.toString()?"?"+q:"")+location.hash;
    history[replace?"replaceState":"pushState"]({}, "",url);
  }
  function heading(title,subtitle){$("heading").textContent=title;$("subtitle").textContent=subtitle;}
  function statusArea(){
    const v=counts();
    return '<section class="kpis">'+kpi("Catalogue product references",num(v.products),"2024/2025 original manufacturer PDFs")+
     kpi("FDA UDI records",num(v.udi),"Distinct labeler device IDs")+
     kpi("Group locations",num(v.facilities),v.facilities===0&&scope().productFilter?"Facility relationship not established":"Source-linked addresses; not physical factory proof")+
     kpi("Material evidence items",num(v.documented+v.potential),num(v.documented)+" documented; "+num(v.potential)+" require review")+'</section>';
  }
  function renderOverview(){
    const cov=all("coverage");
    const confirmed=directLines().length;
    const sourceCount=list("sources","sources").length;
    const sdsCount=all("sds").unique_catalogue_references;
    const narrative='<div class="card-pad"><h3>What the records establish</h3><ul class="simple-list">'+
      '<li>Current registered devices, 510(k), UDI identifiers and manufacturer catalogue references describe different product identities.</li>'+
      '<li>One Stago product is explicitly described as containing <strong>human plasma</strong> in a commercial product catalogue. Venom and heparin references require contextual review.</li>'+
      '<li>Only '+num(confirmed)+' manufacturer-FEI FDA entry/document/product lines are verified across the selected verified archive records; '+num(cov.verified_month_count)+' of '+num(cov.required_month_count)+' advertised months are verified.</li>'+
      '<li>Material regulatory classifications alone do not prove shipping permits, HTS classification or noncompliance.</li>'+
      '</ul><div class="details"><strong>Audit boundary</strong><p class="small">Original FDA monthly coverage: '+esc(cov.release_gate||"See the coverage manifest.")+'</p>'+
      '<p class="small">'+sourceLink("https://datadashboard.fda.gov/oii/cd/imports-shipment-details.htm","FDA monthly source portal")+'</p></div></div>';
    return statusArea()+'<section class="twocol">'+card("Global group footprint",
      '<div id="countryMap"></div><div class="map-caption">Colored countries indicate source-linked Stago site addresses only; country polygons are not locations of individual factories or shipment routes. Click a country to filter.</div>',
      "Country selection updates location and origin-specific views")+
      card("Evidence chain and safeguards",narrative,"Why an FDA code is not a chemical composition or tariff code")+
      '</section><section class="twocol equal">'+
      card("Current source baseline",
        '<div class="card-pad"><div class="summary-facts"><div><b>'+num(all("products").counts?.distinct_fei_proprietary_name_code_k_combinations)+'</b><small>FEI–registered product combinations</small></div>'+
        '<div><b>'+num(all("products").counts?.matched_510k_records)+'</b><small>Direct applicant 510(k) matches</small></div>'+
        '<div><b>'+num(all("udi").matched_distinct_record_keys)+'</b><small>FDA UDI labeler records</small></div>'+
        '<div><b>'+num(sourceCount)+'</b><small>Source inventory entries</small></div></div>'+
        '<p class="small muted">Reference counts are drawn from source extracts and are not additive distinct commercial product counts.</p></div>')+
      card("Priority unresolved evidence",
        '<div class="card-pad"><ul class="simple-list">'+
        '<li>Manufacturer IFU and SDS composition for Barbital, venom, human/animal plasma and reagents.</li>'+
        '<li>Product-specific DEA exemption and APHIS/wildlife applicability.</li>'+
        '<li>Reliable importer-to-product or bill-of-lading identifiers.</li>'+
        '<li>Ten-digit HTSUS classification and customs origin by actual imported product.</li>'+
        '<li>Remaining historical FDA import archive and refusal coverage.</li></ul></div>')+
      '</section>';
  }
  function facilityRows(){
    return locations().map(f=>'<tr><td><strong>'+esc(f.name)+'</strong><small>'+esc(f.address)+'</small></td>'+
      '<td>'+pill(f.country,"")+'<small>'+esc((f.roles||[]).join(", "))+'</small></td>'+
      '<td>'+(f.fei?'<strong>'+esc(f.fei)+'</strong>':pill("FEI not verified","review"))+
      '<small>'+esc(f.evidence_class)+'</small>'+sourceLink(f.source_url,"Source")+'</td></tr>');
  }
  function getImporterRows(){
    const rows=list("importer","records");
    return rows.filter(x=>matchCountry(x.manufacturer_country) &&
        (scope().relatedFeis.has(String(x.manufacturer_fei))||(!state.product&&!state.category&&!state.evidence&&contains([x.manufacturer_fei,x.manufacturer_name,x.importer_registered_name,x.importer_registration_number,x.manufacturer_country])))).map(r=>
      '<tr><td><strong>'+esc(r.importer_registered_name||"Name unresolved")+'</strong>'+
      '<small>FDA importer registration '+esc(r.importer_registration_number||"")+'</small></td>'+
      '<td>'+esc(r.manufacturer_fei||"")+'<small>'+esc(r.manufacturer_name||"")+' · '+esc(r.manufacturer_country||"")+'</small></td><td>'+
      pill("FDA declared relationship","")+
      '<small>'+num(Object.values(r.source_rows_by_relation_type||{}).reduce((a,b)=>a+b,0))+' source declaration rows</small>'+
      '<small>Not customs importer-of-record evidence</small></td></tr>');
  }
  function candidateFeiRows(){
    const registryByFEI=Object.fromEntries(list("candidateRegistry","records").map(x=>[x.fei,x]));
    return list("candidateFeis","records")
      .filter(x=>(!state.country||(x.reported_manufacturer_countries||[]).includes(state.country))&&
        contains([x.fei,...(x.reported_names||[]),...(x.reported_manufacturer_countries||[]),...(x.reported_fda_product_codes||[])]))
      .map(x=>'<tr><td><strong>'+esc((x.reported_names||[]).join("; "))+'</strong><small>FEI '+esc(x.fei)+'</small></td>'+
        '<td>'+esc((x.reported_manufacturer_countries||[]).join(", "))+'<small>'+
          esc((x.observed_archive_months||[]).join(", "))+' · '+num(x.line_rows)+' FDA source lines</small></td>'+
        '<td>'+pill("Group/site identity review","review")+
          '<small>2026 FDA registration-master FEI matches: '+
          (registryByFEI[x.fei]?num(registryByFEI[x.fei].current_fda_registration_match_count):"Not checked")+'</small>'+
          '<small>Not added to confirmed FEI imports or site count</small></td></tr>');
  }
  function renderCompany(){
    const rows=facilityRows(),d=all("importer"),s=scope();
    const legalHistory=list("history","events").filter(x=>!s.productFilter||s.facilities.some(f=>String(f.name).toLowerCase().includes(String(x.entity).toLowerCase())||String(x.entity).toLowerCase().includes(String(f.name).toLowerCase())));
    const apps=new Set([...s.registered.map(x=>x.k_number),...s.udi.flatMap(x=>(x.premarket_submissions||[]).map(y=>y.submission_number))].filter(Boolean));
    return statusArea()+card("Company 360 | selected evidence scope",'<div class="card-pad"><div class="summary-facts"><div><b>'+num(s.facilities.length)+'</b><small>Facility address records</small></div><div><b>'+num(apps.size)+'</b><small>Linked application identifiers</small></div><div><b>'+num(s.direct.length)+'</b><small>Exact-FEI FDA line observations</small></div><div><b>'+num(s.siteEvidence.length)+'</b><small>Dated independent declared-site records</small></div></div><p class="small">No counts imply a specific customs shipment, physical factory count, or current authorization.</p></div>',"All values are source-typed and scoped to active relationship filters")+'<section class="twocol">'+
      card("Facility geography",
        '<div id="countryMap"></div><div class="map-caption">Country-polygons only, no inferred routes. '+num(rows.length)+' source-linked addresses currently visible.</div>',
        "Group footprint by reported country")+
      card("Legal entity relationship caution",
        '<div class="card-pad"><p>Original FEIs, an additional historical FDA recalling-firm FEI, and company-site directory addresses are separate evidence classes. A shared location does not establish one legal entity.</p>'+
        '<p>DSRV, Tcoag and HemoSonics corporate histories have valid-time implications; predecessor records should not automatically roll up to Stago.</p>'+
        '<p><a href="stago.html">View complete Stago facility case study</a></p></div>')+'</section>'+
      '<section style="margin:14px 0">'+card("Registered and associated facility addresses",
         table(["Legal or site name","Country / roles","FDA FEI and source",],rows,"Facility relationship not established for the selected records."),"Nine user-supplied FEIs + one historical recall FEI; other locations are candidates")+'</section>'+
      card("Dated corporate events",table(["Year","Legal entity","Event / source"],legalHistory.map(x=>'<tr><td>'+esc(x.year)+'</td><td>'+esc(x.entity)+'</td><td>'+esc(x.event)+' · '+sourceLink(x.source,"Source")+'</td></tr>')),"Date-qualified events; ownership before or after event not automatically inferred")+
      '<section style="margin:14px 0">'+card("Historical additional FEIs — separate reconciliation queue",
          table(["FDA-reported manufacturer","Manufacturer country / period","Evidence boundary"],candidateFeiRows()),
          "Manufacturer-name candidate FEIs from all reconciled months. Current registry checks are shown only where independently performed; group identity and site remain unverified.")+'</section>'+
      '<section style="margin:14px 0">'+card("Manufacturer–importer declarations",
         table(["Reported importer","Linked manufacturer FEI","Evidence"],getImporterRows(),
           "No FDA importer declaration rows match this manufacturer country/name selection.")+
         '<div class="card-pad small muted">Declared FDA parties are not independently verified importers of record for a specific shipment. '+sourceLink("https://www.fda.gov/medical-devices/medical-device-establishment-registration-device-registration-and-listing/establishment-registration-and-medical-device-listing-files-download","Official relationship files")+'</div>',
         d.distinct_manufacturer_FEI_importer_registration_pairs===undefined?"Source extraction pending":num(d.distinct_manufacturer_FEI_importer_registration_pairs)+" unique manufacturer-FEI/registered importer pairs from "+num(d.declared_regulatory_source_rows)+" source rows — no confirmed customs shipments")+'</section>';
  }
  function productButton(r){
    return '<button class="btn" data-product="'+esc(r.reference_number)+'">Detail</button>';
  }
  function renderProductDetail(){
    if(!state.product)return '<div class="card-pad small muted">Select a catalogue reference to inspect its evidence chain and source page.</div>';
    const item=catalogue().find(x=>x.reference_number===state.product);
    if(!item)return '<div class="card-pad">Selected catalogue reference not found in this source version.</div>';
    const ev=list("materialEvidence","evidence").filter(x=>x.product_reference===item.reference_number);
    const sds=list("sds","records").filter(x=>x.catalogue_reference===item.reference_number);
    const relatedUdi=graph.catToUdi.get(item.reference_number)||[];
    const relatedReg=graph.catToReg.get(item.reference_number)||[];
    const siteRecords=(graph.siteByRef.get(item.reference_number)||[]).filter(x=>!state.country||x.facility_country===state.country);
    const historic=all("historicalComposition");
    const familyLink=(historic.associated_modern_catalogue_refs_review_only||[]).includes(item.reference_number);
    const familyHtml=familyLink?'<div class="details"><strong>FDA historical product-family composition (2006)</strong><p class="small">'+sourceLink(historic.source_pdf_url+"#page="+historic.source_pdf_page_number,"K061805 original PDF")+' · no current exact-SKU composition assertion</p>'+(historic.direct_composition||[]).map(x=>'<p class="small"><strong>'+esc(x.material_name)+'</strong> · '+esc(x.role)+'<br>'+esc(x.notes)+'</p>').join("")+'</div>':"";
    const datedHistory=list("catalogueHistory","records").filter(x=>x.reference_number===item.reference_number);
    const datedHtml=datedHistory.length?'<div class="details"><strong>Dated market catalogue observations</strong>'+datedHistory.map(x=>'<p class="small">'+esc(x.jurisdiction)+' '+esc(x.source_year)+' · '+esc(x.product_name)+' · '+pill(x.review_status)+' · '+sourceLink(x.source_url+"#page="+x.source_page,"Original source")+'</p>').join("")+'<p class="small muted">Same REF is not sufficient to establish unchanged composition or commercial identity.</p></div>':"";
    const notesHtml=list("siteEvidence","composition_notes").filter(x=>x.reference_number===item.reference_number).map(x=>'<div class="details"><strong>Dated formulation description in '+esc(x.jurisdiction)+'</strong><p class="small">'+esc(x.note)+'</p>'+sourceLink(x.source_url+"#page="+x.source_pdf_page,"Original evidence")+'</div>').join("");
    const siteHtml=siteRecords.map(x=>'<p class="small"><strong>'+esc(x.declared_site_address)+'</strong> · '+esc(x.jurisdiction)+' · '+esc(x.decision_date)+' · '+sourceLink(x.source_url+"#page="+x.source_pdf_page,"DRAP decision page "+x.source_pdf_page)+'</p><p class="tiny">'+esc(x.limitations)+' '+esc(x.decision_condition)+'</p>').join("");
    const modelRecords=list("siteEvidence","udi_model_evidence").filter(x=>x.reference_number===item.reference_number);
    const modelHtml=modelRecords.map(x=>'<p class="small">'+sourceLink(x.source_url,"AccessGUDID "+x.device_identifier)+' · exact model '+esc(x.reference_number)+'</p>').join("");
    const pieces=ev.map(x=>'<div class="evidence '+(x.evidence_status.startsWith("documented")?"":"review")+'"><strong>'+esc(x.product_name)+'</strong>'+pill(x.evidence_status)+
      '<p>'+esc(x.analyst_reason||"")+'</p><p class="tiny">Source: '+esc(x.source_page_label||"")+ " • "+sourceLink(x.source_url,"Original catalogue")+'</p></div>').join("");
    return '<div class="card-pad"><h3>'+esc(item.product_name)+'</h3><div class="summary-facts">'+
      '<div><small>Manufacturer catalogue reference</small><b>'+esc(item.reference_number)+'</b></div>'+
      '<div><small>Publication edition</small><b>'+esc(item.source_year)+'</b></div></div>'+
      '<p class="small">Original manufacturer document, PDF page '+num(item.source_page)+': '+sourceLink(item.source_catalogue_url+"#page="+item.source_page,"View evidence page")+'</p>'+
      '<div class="details"><strong>UDI and registered product relationships</strong>'+
      '<p class="small">Exact REF or normalized name matches; labeler and listing roles do not prove physical manufacturing or shipment.</p>'+
      (relatedUdi.length?relatedUdi.map(x=>'<p class="small">'+esc(x.record.device_identifier)+' • '+esc(x.basis)+' • '+esc((x.record.premarket_submissions||[]).map(s=>s.submission_number).join(", "))+' • '+sourceLink(x.record.source_endpoint,"FDA UDI source")+'</p>').join(""):'<p class="small">UDI relationship not established.</p>')+
      (relatedReg.length?relatedReg.map(x=>'<p class="small">'+esc(x.record.registered_establishment)+' • FEI '+esc(x.record.manufacturer_fei)+' • '+esc(x.record.k_number||"No linked application")+' • '+esc(x.basis)+(x.applicationCorroborated?" • UDI application corroborates":"")+'</p>').join(""):'<p class="small">Facility relationship not established.</p>')+modelHtml+'</div>'+
      '<div class="details"><strong>Declared manufacturing site (independent regulator)</strong>'+(siteHtml||'<p class="small">No exact-reference independent site decision reviewed.</p>')+'</div>'+familyHtml+notesHtml+datedHtml+familyCompositionHtml(familyMaterialRows(null,item.reference_number))+
      '<p class="small">Matched material evidence: '+num(ev.length)+'. No verified import line or HTSUS classification is linked to this commercial reference.</p>'+
      (sds.length?'<div class="details"><strong>Manufacturer SDS inventory: listed</strong><p>'+num(sds.length)+' dated source-list record(s) mark this kit for SDS lookup. Individual SDS PDFs and their formulation data are not yet downloaded.</p>'+
      sds.map(x=>'<p class="small">'+esc(x.source_list_revision_date)+' · '+sourceLink(x.source_pdf_url+"#page="+x.source_pdf_page,"SDS inventory reference")+'</p>').join("")+'</div>':
      '<p class="small">No matching record in the two reviewed manufacturer SDS inventory lists; that does not prove an SDS is unnecessary.</p>')+
      (pieces||'<div class="details"><strong>Composition not established</strong><p>No reviewed IFU/SDS evidence for this product reference. It is not evidence that regulated materials are absent.</p></div>')+'</div>';
  }
  function historicalCatalogueRows(){
    const ref=state.product;
    const linked=new Set(catalogue().map(x=>x.reference_number));
    return list("catalogueHistory","records").filter(x=>(!ref||x.reference_number===ref)&&
      (!state.country&&!state.category&&!state.evidence||linked.has(x.reference_number))&&
      contains([x.reference_number,x.product_name,x.jurisdiction,x.source_year,x.review_status,"Stago"]));
  }
  function historicalCatalogueTable(){
    const rows=historicalCatalogueRows();
    return card("Dated catalogue observations",'<div class="card-pad"><p class="small"><strong>'+num(rows.length)+'</strong> edition-specific observations in the current text/product scope. Market edition is not the manufacturing country. Source-page corroboration does not establish current commercial identity.</p><details><summary>Inspect dated references and review status</summary>'+
      table(["Edition / REF","Original product name","Source-page evidence"],rows.map(x=>'<tr><td><strong>'+esc(x.jurisdiction)+' '+esc(x.source_year)+'</strong><small>'+esc(x.reference_number)+'</small></td><td>'+esc(x.product_name)+'</td><td>'+pill(x.review_status,x.review_status.includes("corroborated")?"":"review")+'<small>'+sourceLink(x.source_url+"#page="+x.source_page,"Original page "+x.source_page)+'</small></td></tr>'))+'</details></div>',
      "Original PDFs independently re-downloaded and SHA-256 matched; conflict records remain separate");
  }
  function chargeDetails(record){
    const ids=(String(record.refusal_charge_ids||"").match(/\d+/g)||[]);
    const index=new Map(list("chargeReference","records").map(x=>[x.charge_id,x]));
    return ids.map(id=>{
      const hit=index.get(id);
      if(!hit)return '<small>Charge '+esc(id)+' — definition not verified</small>';
      return hit.official_reference_rows.map(x=>'<details class="charge-definition"><summary>'+esc(x.official_fields.CHRG_CODE)+' ('+esc(id)+')</summary><p class="small">'+esc(x.official_fields.CHRG_STMNT_TEXT)+'</p><small>'+esc(x.official_fields.SCTN_NAME)+' · '+sourceLink(all("chargeReference").url,"Current FDA dictionary")+'</small></details>').join("");
    }).join("");
  }
  function htsReferenceCard(){
    const d=all("htsReference");
    const rows=list("htsReference","records").filter(x=>x.digits.length===10);
    return card("Official USITC statistical classifications — reference only",'<div class="card-pad"><p>'+esc(d.version_label||"Release not verified")+' · '+num(rows.length)+' ten-digit statistical references in headings 3822, 9018 and 9027.</p><p class="small muted">The published general/special/other columns are reference text, not actual applicable duty. No product, material, customs origin or shipment has been assigned these classifications. Historical snapshots remain incomplete.</p><details><summary>Inspect official tariff nomenclature and duty columns</summary>'+
      table(["HTSUS / description","Published general","Published special / other"],rows.map(x=>{const own=x.published_duty_columns||{},parent=x.parent_published_duty_columns||{};return '<tr><td><strong>'+esc(x.htsus)+'</strong>'+esc(x.description)+'</td><td>'+esc(own.general||parent.general||"Not stated")+(own.general?"":parent.general?'<small>Parent '+esc(x.parent_rate_hts8)+'</small>':"")+'</td><td>'+esc(own.special||parent.special||"Not stated")+'<small>'+esc(own.other||parent.other||"Not stated")+'</small></td></tr>'}))+'</details><p class="small">'+sourceLink(d.export_diagnostic?.url,"Original USITC export")+'</p></div>',
      "Classification screen only — not a legal tariff or PGA determination");
  }
  function archivedHtsCard(){
    const h=all("htsReference").historical_archive_documents||{};
    const rows=(h.records||[]).filter(x=>x.status==="verified_dated_official_chapter_pdf");
    return card("Original historical HTS archive documents",'<div class="card-pad"><p><strong>'+num(rows.length)+' / '+num(h.requested_chapter_documents)+'</strong> selected chapter PDFs downloaded, hashed and matched to their exact release headers.</p><p class="small muted">Selected dated duty columns are available in the comparison above. Full history, additional duties and shipment-specific applicability remain unverified.</p><details><summary>Inspect historical tariff source pages</summary>'+table(["Edition / period","Chapter","Original classification pages"],rows.map(x=>'<tr><td><strong>'+esc(x.release_title)+'</strong><small>'+esc(x.release_start_date||"")+" – "+esc(x.release_end_date||"Current")+'</small></td><td>'+esc(x.chapter)+'<small>'+num(x.pages)+' PDF pages</small></td><td>'+sourceLink(x.source_url,"Original official PDF")+'<small>'+num(x.reference_records)+' native code markers</small><small>'+esc((x.records||[]).filter(y=>["3822","9018","9027"].includes(y.digits)).map(y=>y.htsus+": PDF pages "+y.source_pdf_pages.join(", ")).join(" · "))+'</small></td></tr>'))+'</details><p class="small">'+sourceLink(h.source_release_list_url,"Official release inventory")+'</p></div>',"Five dated editions; source-level verification only");
  }
  function normalizedHtsHistoryCard(){
    const h=all("htsHistory"), releases=h.releases||[];
    const bm=h.benchmark||{};
    return card("Dated tariff rate-column comparison",'<div class="card-pad"><div class="summary-facts"><div><b>'+num(h.statistical_rows)+'</b><small>Dated ten-digit source observations</small></div><div><b>'+num(h.complete_extracted_chapter_documents)+' / '+num(h.requested_chapter_documents)+'</b><small>Selected original chapter tables extracted</small></div><div><b>'+esc(bm.status||"Not measured")+'</b><small>Current official JSON benchmark</small></div><div><b>'+num(bm.duty_column_comparisons)+'</b><small>Current duty-column comparisons</small></div></div><p class="small muted">Five selected editions, not the full tariff history. Columns reproduce published reference text; not a determination of payable duty, origin, Chapter 99, or a Stago shipment classification.</p>'+releases.map(rel=>{
      const rows=(rel.records||[]).filter(x=>contains([x.htsus,x.description_excerpt,rel.release_title]));
      return '<details><summary>'+esc(rel.release_title)+' · '+num(rows.length)+' statistical codes</summary>'+table(["HTSUS / source description excerpt","General / special / column 2","Official source"],rows.map(x=>'<tr><td><strong>'+esc(x.htsus)+'</strong><small>'+esc(x.description_excerpt)+'</small></td><td>'+esc(x.published_duty_columns.general||"Not stated")+'<small>Special: '+esc(x.published_duty_columns.special||"Not stated")+'</small><small>Column 2: '+esc(x.published_duty_columns.other||"Not stated")+'</small></td><td>'+sourceLink(x.source_url+"#page="+x.source_pdf_page,"Original PDF page "+x.source_pdf_page)+'<small>'+pill(x.rate_text_verified?"Current JSON crosschecked":"Historical PDF extraction",x.rate_text_verified?"":"review")+'</small></td></tr>'))+'</details>';
    }).join("")+'</div>',"Native code/suffix and duty columns, with original release and source-page provenance");
  }
  function completionGatesCard(){
    const c=all("coverage"),d=all("catalogueHistory"),h=all("htsHistory"),r=all("candidateRegistry"),f=all("candidateFeis"),rr=all("refusals");
    const whole=c.whole_zip_sha256_month_count||0, required=c.required_month_count||0, periods=c.verified_month_count||0;
    const stateOf=(condition)=>condition?"Complete":"Open";
    const gates=[
      ["Historical FDA archive extraction",stateOf(required>0&&whole===required),num(whole)+" / "+num(required)+" original whole-ZIP hashes; "+num(periods)+" reconciled months","https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46703825803"],
      ["Historical FEI identity review","Open",num(r.candidate_FEIs)+" current FDA FEI checks of "+num(f.additional_distinct_candidate_FEIs)+" candidates; "+num(r.candidate_current_registry_matches)+" current matches. Historical identity/ownership remains unresolved.",r.url],
      ["Refusal charge dictionary",stateOf(list("chargeReference","unmatched_charge_ids").length===0&&list("chargeReference","records").length>0),num(list("chargeReference","records").length)+" exact charge IDs matched; not an archived dictionary.",all("chargeReference").url],
      ["Historical refusal archives",stateOf((rr.blocked_archive_groups||[]).length===0&&(rr.verified_source_archive_groups||[]).length>=6),num((rr.verified_source_archive_groups||[]).length)+" source groups verified; "+num((rr.blocked_archive_groups||[]).length)+" unavailable. No missing period treated as zero.",rr.source_portal],
      ["Current tariff reference",stateOf(h.benchmark?.status==="PASS"),num(h.benchmark?.pdf_statistical_codes)+" current statistical codes; "+num(h.benchmark?.duty_column_comparisons)+" independent comparisons.",all("htsReference").export_diagnostic?.url],
      ["Five selected dated tariff editions",stateOf(h.complete_extracted_chapter_documents===10&&h.benchmark?.status==="PASS"),num(h.statistical_rows)+" original dated published rate-column observations; selected editions only.","https://www.usitc.gov/harmonized_tariff_information/hts/archive/list"],
      ["Full historical tariff model / Chapter 99","Open","Selected official columns are available. Historical additional-duty rules, customs origin and specific entry facts still required.","https://hts.usitc.gov/"],
      ["Dated catalogue source-page extraction",stateOf((d.by_status?.source_page_unresolved||0)===0&&d.candidate_count>0),num(d.candidate_count)+" dated observations; "+num(d.by_status?.source_page_unresolved||0)+" unresolved extractions; no current identity inferred.","https://github.com/jhennessy-pharm3r/ImportDemo/blob/main/reports/regulated/final-source-gate-audit.json"],
      ["Dated product identity / name variations","Open",num(d.by_status?.name_conflict_review||0)+" source-backed name observations require historical identity/formulation reconciliation. Names preserved by edition.","https://github.com/jhennessy-pharm3r/ImportDemo/pull/5"],
      ["Original product-specific IFU / SDS","Blocked","Public form navigation failed; no individual original product document verified. Hazardous-kit index is not an SDS.","https://ifu.stago.com/detail/"],
      ["Shipment-to-SKU and regulated-material applicability","Open","No verified commercial SKU/physical shipment join or product-specific permit, exemption, exact species/origin and legal tariff determination.","https://github.com/jhennessy-pharm3r/ImportDemo/pull/5"]
    ];
    const complete=gates.filter(x=>x[1]==="Complete").length;
    const percent=required?100*whole/required:0;
    return card("Completion gates — measured evidence",'<div class="card-pad"><div class="gate-top"><div><b>'+num(complete)+' of '+num(gates.length)+'</b><small>Explicit evidence gates completed</small></div><div><b>'+num(whole)+' / '+num(required)+'</b><small>Whole-archive checks</small></div></div><div class="gate-progress" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="'+Math.round(percent)+'"><div style="width:'+Math.max(0,Math.min(100,percent))+'%"></div></div><p class="small muted">Global source-coverage status; not altered by product or country filters. A blocked source is not a zero count or a finding of noncompliance.</p></div>'+table(["Completion gate","Status","Measured result / source"],gates.map(x=>'<tr><td><strong>'+esc(x[0])+'</strong></td><td>'+pill(x[1],x[1]==="Complete"?"":"review")+'</td><td>'+esc(x[2])+'<small>'+sourceLink(x[3],"Evidence / workstream")+'</small></td></tr>')),"Completion requires measured source evidence, not the existence of an ingestion script");
  }
  function renderProducts(){
    const a=catalogue();
    const rows=a.slice(state.page*75,(state.page+1)*75).map(p=>
      '<tr><td><strong>'+esc(p.product_name)+'</strong><small>Catalogue '+esc(p.source_year)+', page '+esc(p.source_page)+'</small></td>'+
      '<td>'+pill(p.reference_number,"")+'</td><td>'+sourceLink(p.source_catalogue_url+"#page="+p.source_page,"Original PDF")+' '+productButton(p)+'</td></tr>');
    const totalPages=Math.max(1,Math.ceil(a.length/75));
    const udiRows=devices().slice(0,90).map(r=>
      '<tr><td><strong>'+esc(r.brand_name||"Brand not provided")+'</strong><small>'+esc(r.company_name||"")+'</small></td>'+
      '<td>'+esc(r.device_identifier||"Not provided")+'<small>'+esc(r.version_model_number||"")+'</small></td>'+
      '<td>'+esc((r.product_codes||[]).join(", "))+'<small>labeler ≠ manufacturing site</small></td></tr>');
    const sdsRows=scope().sds.slice(0,110).map(x=>
      '<tr><td><strong>'+esc(x.kit_designation)+'</strong><small>'+esc(x.company_source_label)+'</small></td>'+
      '<td>'+pill(x.catalogue_reference,"")+'<small>'+esc(x.source_list_revision_date)+'</small></td>'+
      '<td>'+pill("SDS list source confirmed","review")+'<small>Ingredient not assessed</small>'+
      sourceLink(x.source_pdf_url+"#page="+x.source_pdf_page,"Original list")+'</td></tr>');
    const regRows=scope().registered.slice(0,75).map(x=>
      '<tr><td><strong>'+esc(x.proprietary_name)+'</strong><small>'+esc(x.registered_establishment||"")+'</small></td>'+
      '<td>'+esc(x.manufacturer_fei)+'</td><td>'+esc(x.fda_product_code)+'<small>'+esc(x.k_number||"No linked clearance")+'</small></td></tr>');
    return statusArea()+'<section class="twocol">'+
      card("Manufacturer catalogue",
        table(["Product name","Catalogue reference","Original source / details"],rows)+
        '<div class="card-pad"><button class="btn" data-page="-1" '+(state.page===0?"disabled":"")+'>Previous</button> <span class="small muted">Page '+(state.page+1)+' / '+totalPages+' • '+num(a.length)+' selected references</span> <button class="btn" data-page="1" '+(state.page+1>=totalPages?"disabled":"")+'>Next</button></div>',
        "Stago US 2024/2025 official product reference data; no formulation inference")+
      card("Product detail / evidence",renderProductDetail(),
        "A full catalogue or UDI reference is not a shipment-level product match")+'</section>'+
      '<section class="twocol equal">'+
      card("FDA UDI labeler products",table(["Brand / labeler","Device identifier / model","FDA product code"],udiRows),
        "Showing up to 90 rows; "+num(devices().length)+" matching identifiers")+
      card("FDA registered device listing rows",table(["Registered proprietary name","Reported manufacturer FEI","FDA product code"],regRows),
        "Showing up to 75 rows; full distinct combinations available: "+num(list("products","registered_products").length))+'</section>'+
      '<section style="margin:14px 0">'+card("Manufacturer hazardous-kit SDS discovery queue",
        table(["Kit designation","Reference and list date","Document status"],sdsRows),
        num(all("sds").unique_catalogue_references)+" unique references across two dated list PDFs; individual SDSs downloaded: 0")+'</section>'+historicalCatalogueTable();
  }
  function materialEvidenceRows(m){
    const rows=list("materialEvidence","evidence").filter(x=>x.material_id===m.id);
    if(!rows.length)return '<div class="details">No directly established link to a Stago commercial product in the reviewed evidence.</div>';
    return rows.map(x=>'<div class="evidence '+(x.evidence_status.startsWith("documented")?"":"review")+'"><strong>'+
      esc(x.product_name)+' ('+esc(x.product_reference)+')</strong>'+pill(x.evidence_status)+
      '<p>'+esc(x.analyst_reason)+'</p><p class="tiny">'+sourceLink(x.source_url,"Manufacturer source")+
      ' · '+esc(x.source_page_label||"")+'</p></div>').join("");
  }
  function familyMaterialRows(materialId, reference){
    const matchingRefs=new Set(catalogue().map(x=>x.reference_number));
    const matchingMaterials=new Set(mats().map(x=>x.id));
    return list("familyComposition","records").filter(x=>{
      if(materialId&&!x.material_ids.includes(materialId))return false;
      if(reference)return x.associated_modern_catalogue_refs_review_only.includes(reference);
      if(state.product&&!x.associated_modern_catalogue_refs_review_only.includes(state.product))return false;
      if((state.country||state.category||state.evidence)&&!x.associated_modern_catalogue_refs_review_only.some(ref=>matchingRefs.has(ref))&&!(state.category&&!state.country&&!state.evidence&&x.material_ids.some(id=>matchingMaterials.has(id))))return false;
      const matNames=x.material_ids.map(id=>list("materials","materials").find(m=>m.id===id)?.name||id);
      return contains([x.fda_k_number,x.product_family,x.applicant,...x.associated_modern_catalogue_refs_review_only,...matNames]);
    });
  }
  function familyCompositionHtml(rows){
    return rows.map(x=>'<div class="evidence"><strong>'+esc(x.product_family)+' · '+esc(x.fda_k_number)+'</strong>'+pill("Dated subject-device family")+'<p>'+esc(x.description)+'</p><p class="small muted">'+esc(x.limitations)+'</p><p class="small">'+sourceLink(x.source_url+"#page="+x.source_pdf_page,"Original FDA source, page "+x.source_pdf_page)+'</p></div>').join("");
  }
  function familyCompositionCard(){
    return card("Additional source-reviewed FDA product-family compositions",'<div class="card-pad">'+(familyCompositionHtml(familyMaterialRows())||'<p class="small muted">No dated family composition records match the selected scope.</p>')+'</div>',"No exact current SKU formulation, species-level taxon, country of biological origin, permit or physical shipment established");
  }
  function renderMaterials(){
    const selected=mats();
    return statusArea()+
      '<section class="twocol"><section class="card"><div class="header-line"><div><h2>Material master</h2><p>'+
      num(selected.length)+' visible source-qualified material or taxonomic reference records. Inclusion does not imply product use.</p></div></div>'+
      '<div class="scroll">'+selected.map(m=>'<div class="term-card" data-material="'+esc(m.id)+'">'+
      '<strong>'+esc(m.name)+'</strong><div class="small muted">'+esc((m.categories||[]).join(" • "))+'</div>'+
      '<div style="margin-top:7px">'+pill(m.product_link_status)+'</div></div>').join("")+'</div></section>'+
      card("Material evidence and rule context",
      '<div class="card-pad" id="materialDetail"><p>Select a material to view explicit product evidence, candidate relationships, agency authority and limitations.</p>'+
      '<p>Example: barbital is a DEA-listed substance, but there is currently no verified evidence in this pilot establishing it is present in a specific Stago product.</p></div>',
      "Multiple classifications can apply, independently and conditionally")+'</section>'+familyCompositionCard();
  }
  function materialDetail(id){
    const m=list("materials","materials").find(x=>x.id===id);if(!m)return;
    const rule=m.regulatory||{};
    const h=all("historicalComposition");
    const hparts=(h.direct_composition||[]).filter(x=>x.material_id===m.id);
    const recent=all("recentComposition");
    const recentParts=(recent.direct_composition||[]).filter(x=>x.material_id===m.id);
    const area=$("materialDetail");if(!area)return;
    area.innerHTML='<h3>'+esc(m.name)+'</h3><p>'+pill(m.product_link_status)+'</p>'+
      '<div class="details"><strong>Classification</strong><p>'+esc((m.categories||[]).join("; "))+'</p>'+
      '<p class="small">Biological species: '+esc(m.species||"Unresolved")+'</p>'+
      '<p class="small">Legal authority: '+esc(rule.authority||"Not yet determined")+'; applicability: '+
      esc(rule.applicability||"Requires product- and jurisdiction-specific evaluation")+'</p>'+
      '<p>'+sourceLink(m.source,"Source/reference")+'</p></div><h3 style="margin-top:17px">Product relationships</h3>'+
      materialEvidenceRows(m)+familyCompositionHtml(familyMaterialRows(m.id))+
      (hparts.length?'<div class="evidence"><strong>FDA-confirmed historical 2006 reagent component</strong><p>'+esc(hparts[0].notes)+'</p><p>'+sourceLink(h.source_pdf_url+"#page="+h.source_pdf_page_number,"FDA K061805 composition")+'; current SKU composition and species remain unverified.</p></div>':"")+
      (recentParts.length?'<div class="evidence"><strong>FDA-confirmed 2026 STA Liquid Anti-Xa reagent component</strong><p>'+esc(recentParts[0].note)+'</p><p class="small">'+sourceLink(recent.source_pdf_url+"#page="+recent.source_pdf_page_number,"K260214 FDA original kit composition")+'</p><p class="small">Actual geographic origin, commercial SKU, imports and APHIS permit applicability unresolved.</p></div>':"");
  }
  function renderDEA(){
    const s=list("materials","materials").filter(x=>(x.categories||[]).some(t=>/dea|chemical|hazard/.test(t)));
    return '<section class="kpis">'+kpi("Verified Stago product–barbital links","Not established","Do not interpret as confirmation of zero use")+
      kpi("Barbital federal schedule","IV","DEA code 2145")+
      kpi("Exempt preparation matches","Not established","Product and supplier specific")+
      kpi("Official DEA schedule list","2026","Legal interpretation requires actual preparation")+'</section>'+
      '<section class="twocol">'+card("Barbital — verified substance-level classification",
      '<div class="card-pad"><h3>Schedule IV, code 2145</h3><p>Barbital is listed under 21 CFR §1308.14(c)(3). Applicable salts and a preparation’s exact formulation must be assessed independently; scheduling alone is not a determination about a Stago product.</p>'+
      '<p>'+sourceLink("https://www.ecfr.gov/current/title-21/chapter-II/part-1308/section-1308.14","Current 21 CFR §1308.14")+'</p>'+
      '<div class="details"><strong>Exemption rule</strong><p>Search the product-, manufacturer- and preparation-specific DEA exempt chemical preparations list. An exemption for a different manufacturer or formulation cannot be borrowed.</p>'+
      '<p>'+sourceLink("https://www.deadiversion.usdoj.gov/schedules/exempt/exempt_chemlist.pdf","DEA exempt preparations list, Apr 2026")+'</p></div></div>')+
      card("Review queue: materials, not violations",'<div class="card-pad">'+s.map(m=>
        '<div class="evidence review"><strong>'+esc(m.name)+'</strong>'+pill(m.product_link_status)+
        '<p class="small">'+esc(m.regulatory?.applicability||"Material-specific agency analysis is outstanding")+'</p>'+
        sourceLink(m.source,"Official reference")+'</div>').join("")+'</div>',
        "Chemical hazards, DEA schedules and commercial formulation must be separately evaluated")+'</section>';
  }
  function renderAnimal(){
    const sel=list("materials","materials").filter(m=>m.type==="biological"&&(m.categories||[]).some(x=>/origin|venom|animal|wildlife|species|human|plasma/.test(x)));
    const evidence=sel.map(m=>'<tr><td><strong>'+esc(m.name)+'</strong><small>'+esc(m.species||"Species not established")+'</small></td><td>'+
      pill(m.product_link_status)+'</td><td>'+sourceLink(m.source,"Evidence / guidance")+'</td></tr>');
    return '<section class="kpis">'+kpi("Human-plasma evidence",num(familyMaterialRows("mat-human-plasma").length)+" dated families","Separate from the direct Pool Norm catalogue evidence")+
      kpi("Confirmed wildlife species used","Not established","Assay method ≠ species or source")+
      kpi("Species-level permits","Requires review","APHIS / USFWS / CITES conditional tests")+
      kpi("Protected species matches","Not established","No validated product + species + listing-date linkage")+'</section>'+
      '<section class="twocol">'+card("Biological and animal-origin materials",
       table(["Reference material / species","Product evidence","Source"],evidence),
       "Candidate references are not verified product compositions")+
       card("Agency applicability conditions",'<div class="card-pad">'+
       '<h3>APHIS animal-derived materials</h3><p>Review species, material form, source country, processing, intended use and whether a kit is finished versus bulk.</p>'+
       '<p>'+sourceLink("https://www.aphis.usda.gov/animal-product-import","USDA APHIS animal-product import requirements")+'</p>'+
       '<h3>USFWS / CITES wildlife rules</h3><p>A venom-based assay is not, by itself, evidence of imported wildlife, a CITES-listed species or a protected wildlife shipment.</p>'+
       '<p>'+sourceLink("https://trade.cites.org/","CITES trade records")+' · '+sourceLink("https://www.fws.gov/program/office-of-law-enforcement/information-importers-exporters","USFWS imports/exports")+'</p>'+
       '<div class="details"><strong>2006 FDA composition verified</strong><p>K061805 explicitly lists Russell\'s viper venom in the Staclot dRVV reagent family. Exact taxon, provenance and 2025 product formulation remain unverified. '+sourceLink('https://www.accessdata.fda.gov/cdrh_docs/pdf6/K061805.pdf#page=2','FDA 510(k) composition table')+'</p></div>'+ 
       '<div class="details"><strong>2026 FDA source: bovine Factor Xa</strong><p>K260214 explicitly identifies reagent 2 as bovine Factor Xa, and reagent 1 as synthetic chromogenic substrate. Heparin is the patient plasma analyte, not a reagent ingredient. Bovine country/tissue origin and APHIS requirements remain unverified. '+
       sourceLink("https://www.accessdata.fda.gov/cdrh_docs/pdf26/K260214.pdf#page=7","Original FDA kit composition table")+'</p></div>'+
       '<div class="details"><strong>Other case review required</strong><p>Reptilase enzyme source and other bovine/porcine candidate materials require IFU/SDS or supplier documents.</p></div></div>')+'</section>'+familyCompositionCard();
  }
  const directLines=()=>scope().direct;
  const reviewLines=()=>scope().review;
  function importOverviewRows(){
    const entries=(all("coverage").archive_audits||[]).map(x=>x.manifest);
    if(!entries.length)entries.push(...[all("import2016"),all("import2026")].filter(d=>d.month));
    const confirmed=directLines(),review=reviewLines();
    return entries.map(d=>'<tr><td><strong>'+esc(d.month)+'</strong><small>'+num(d.counts?.source_rows_scanned)+' source rows scanned (unfiltered month)</small></td>'+
      '<td><strong>'+num(confirmed.filter(x=>x.archive_month===d.month).length)+'</strong><small>Exact manufacturer FEI; active country/text filters</small></td>'+
      '<td>'+num(review.filter(x=>x.archive_month===d.month).length)+
      '<small>Name/filer review candidates, not confirmed</small></td>'+
      '<td>'+sourceLink(d.official_archive_url,"Original FDA ZIP")+'</td></tr>');
  }
  function originSummary(){
    const grouped=new Map();
    for(const record of [...directLines(),...reviewLines()]){
      const key=(record.archive_month||"")+'|'+(record.reported_origin_country||"Unknown");
      const prior=grouped.get(key)||{country:record.reported_origin_country||"Unknown",month:record.archive_month,count:0};
      prior.count+=1;grouped.set(key,prior);
    }
    const rows=[...grouped.values()].sort((a,b)=>b.count-a.count);
    return table(["FDA reported origin","Archive month","Matched and review lines"],rows.map(x=>
       '<tr><td>'+esc(x.country)+'</td><td>'+esc(x.month)+'</td><td>'+num(x.count)+'</td></tr>'),
       "No source line origin matches for selected country.");
  }
  function codesSummary(){
    const grouped=new Map();
    for(const r of [...directLines(),...reviewLines()]){
      const code=r.reported_fda_product_code||"Unknown",key=r.archive_month+'|'+code;
      const prior=grouped.get(key)||{month:r.archive_month,code,count:0};
      prior.count+=1;grouped.set(key,prior);
    }
    return [...grouped.values()].sort((a,b)=>b.count-a.count).slice(0,45).map(v=>'<tr><td><strong>'+esc(v.code)+'</strong><small>FDA product code, not HTSUS</small></td>'+
        '<td>'+esc(v.month)+'</td><td>'+num(v.count)+'</td></tr>');
  }
  function renderImports(){
    const d=all("coverage"),complete=d.verified_month_count;
    const filtersActive=!!(state.country||state.q||state.product||state.category||state.evidence);
    const selected=directLines(),selectedReview=reviewLines();
    const linkIds=new Set(selected.map(x=>x.evidence_id));
    const overlapCount=list("crosswalk","links").filter(x=>linkIds.has(x.original_fda_entry_evidence_id)).length;
    const refused=list("refusals","records").filter(x=>matchCountry(x.manufacturer_country)&&contains([x.establishment_name,x.manufacturer_fei,x.product_description,x.product_code,x.date,x.entry_number]));
    const blocked=all("refusals").blocked_archive_groups||[];
    return '<section class="kpis">'+kpi("Official monthly archive periods",num(d.required_month_count),(d.required_periods||[]).slice(0,1)[0]+" to "+(d.required_periods||[]).slice(-1)[0])+
      kpi("Complete multi-month audit",complete===undefined?"In progress":num(complete)+" / "+num(d.required_month_count),"Do not imply full history if any month is missing")+
      kpi("Manufacturer + FDA code overlaps",num(overlapCount),"Evidence grade D; country and text filters, not SKU imports")+
      kpi("HTSUS customs classification","Unverified","FDA product code is not 10-digit HTSUS")+'</section>'+
      '<section style="margin:14px 0">'+card("Verified source-period import cohort",table(
      ["FDA archive","Manufacturer FEI lines","Unreviewed name candidates","Source"],importOverviewRows()),
      "Full all-industry scans for verified months, not a unique physical shipment count")+'</section>'+
      '<section class="twocol equal">'+card("Countries reported in matched FDA lines",originSummary(),
      "Totals include FEI-confirmed and name-only candidates, separately identified in monthly audit")+
      card("FDA product codes in matched lines",table(["FDA code","Source month","Lines"],codesSummary()),
      "No verified commercial SKU or HTSUS assignment")+'</section>'+
      '<section class="twocol equal">'+card("Potential HTS heading screening",
        '<div class="card-pad"><p><strong>3822</strong> · prepared laboratory/diagnostic reagents</p>'+
        '<p><strong>9027</strong> · instruments for physical or chemical analysis, where fitting</p>'+
        '<p><strong>9018</strong> · medical equipment, where legally applicable</p>'+
        '<p class="small muted">Illustrative classification headings only. Ten-digit code, origin, export location, transaction date, statutory exclusions, other duties and customs declarations are unknown for Stago lines.</p>'+
        '<p>'+sourceLink("https://hts.usitc.gov/","USITC official tariff schedule")+'</p></div>')+
      card("Evidence grades for product-to-import relationships",
        '<div class="card-pad"><p><strong>'+num(overlapCount)+'</strong> source lines overlap a current FDA registered device code under the same FEI; <strong>zero</strong> identify a specific imported SKU. This is grade D, not grade A or C.</p><ul class="simple-list"><li><strong>A:</strong> directly identified commercial SKU in a shipment — none verified.</li>'+
        '<li><strong>B:</strong> direct imported material and reliable company link — none verified.</li>'+
        '<li><strong>C:</strong> strong family-level evidence — requires shipper/product corroboration.</li>'+
        '<li><strong>D:</strong> company/commodity-level FEI association — original FDA code matches only.</li>'+
        '<li><strong>E:</strong> product-material exposure with no verified shipment — annotated separately.</li></ul></div>')+'</section>'+
      '<section style="margin:14px 0">'+card("Historical FDA import refusal evidence",
        table(["FDA refusal date / establishment","Refused FDA product line","Official archive evidence"],
          refused.map(r=>'<tr><td><strong>'+esc(r.date)+'</strong><small>'+esc(r.establishment_name)+'</small>'+
            '<small>Manufacturer FEI '+esc(r.manufacturer_fei)+'</small></td><td>'+
            '<strong>'+esc(r.product_description)+'</strong><small>FDA '+esc(r.product_code)+'</small>'+
            '<small>Original charge identifiers: '+esc(r.refusal_charge_ids)+'</small>'+chargeDetails(r)+'</td><td>'+
            sourceLink(r.source_zip_url,"Original FDA archive")+'<small>Entry '+esc(r.entry_number)+
            '; document '+esc(r.document_id)+'; line '+esc(r.line_number)+'</small></td></tr>'),
          "No source-verified refused lines match selected country/text filters. Missing archives are not zero refusals.")+
          '<div class="card-pad small muted">'+num(all("refusals").verified_source_archive_groups?.length||0)+
          ' archive groups successfully scanned (2002 onwards); '+num(blocked.length)+' source archive groups blocked'+
          (blocked.length?' — '+blocked.map(x=>esc(x.period)).join(", "):"")+
          '. Direct FDA refusal records are not a refusal rate: no corresponding same-period denominator has been established.</div>',
          "Exact manufacturer-FEI final refusal lines, current FDA dictionary mapping, and unresolved historical gaps")+'</section>'+htsReferenceCard()+normalizedHtsHistoryCard()+archivedHtsCard();
  }
  function timelineRows(){
    const base=list("history","events").map(e=>({date:String(e.year),name:e.entity,description:e.event,type:"corporate",source:e.source}));
    const apps=list("products","direct_510k").map(e=>({date:e.decision_date,name:e.applicant,
      description:(e.k_number||"")+" · "+(e.device_name||""),type:"FDA 510(k)",source:e.source_url}));
    const recalls=list("recalls","records").map(x=>x.record||{}).map(r=>({date:r.event_date_initiated||"",
      name:r.recalling_firm,description:(r.product_res_number||"")+" · "+(r.product_description||"").slice(0,100),
      type:"FDA device recall",source:"https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfres/res.cfm"}));
    const refusals=list("refusals","records").filter(x=>matchCountry(x.manufacturer_country))
      .map(x=>({date:x.date,name:x.establishment_name,description:x.product_description+" (FDA product "+x.product_code+")",
        type:"FDA import refusal",source:x.source_zip_url}));
    return [...base,...apps,...recalls,...refusals].filter(x=>contains([x.date,x.name,x.description,x.type]))
      .sort((a,b)=>b.date.localeCompare(a.date)).slice(0,160);
  }
  function renderTimeline(){
    const allRows=timelineRows();const perPage=20;const pages=Math.max(1,Math.ceil(allRows.length/perPage));state.page=Math.min(state.page,pages-1);const a=allRows.slice(state.page*perPage,(state.page+1)*perPage);
    return '<section class="card"><div class="header-line"><div><h2>Corporate & FDA regulatory timeline</h2><p>Acquisition dates define company ownership; 510(k) and recalls relate to products, not historical ownership without independent evidence.</p></div></div>'+
      '<div class="card-pad">'+a.map(x=>'<div class="event"><div class="date">'+esc(x.date)+'</div><div><strong>'+
      esc(x.name||"")+'</strong> '+pill(x.type,x.type==="corporate"?"":"review")+'<p class="small">'+esc(x.description)+'</p>'+
      sourceLink(x.source,"Original source")+'</div></div>').join("")+'<div class="pagination"><button class="btn" data-page="-1" '+(state.page===0?'disabled':'')+'>Previous</button> <span class="small">Page '+(state.page+1)+' / '+pages+' · '+num(allRows.length)+' events</span> <button class="btn" data-page="1" '+(state.page>=pages-1?'disabled':'')+'>Next</button></div></div></section>';
  }
  function regulatoryCards(view){
    const rows=list("rules","records").filter(x=>x.view===view);
    return rows.length?card("Official conditional regulatory guidance",rows.map(x=>'<div class="card-pad"><strong>'+esc(x.title)+'</strong><p class="small">'+esc(x.source_period)+' · '+sourceLink(x.source_url,"Official source")+'</p><p class="small">'+esc(x.required_facts)+'</p><p class="small muted">'+esc(x.limitations)+'</p></div>').join(""),"Reference guidance; no automatic classification or compliance determination"):"";
  }
  function renderSources(){
    const rows=list("sources","sources").filter(s=>contains([s.name,s.authority,s.source_period,s.status]))
      .map(s=>'<tr><td><strong>'+esc(s.name)+'</strong><small>'+esc(s.authority||"")+'</small></td>'+
      '<td>'+pill(s.status)+'<small>'+esc(s.source_period||"")+'</small></td>'+
      '<td>'+num(s.source_rows)+'</td><td>'+num(s.matched_rows)+'</td>'+
      '<td>'+sourceLink(s.url,"Official source")+'<small>'+esc(s.limitations||"")+'</small></td></tr>');
    const missing=all("coverage")?.missing_or_failed_months;
    const blockers=all("refusals").blocked_archive_groups||[];
    return completionGatesCard()+'<section class="kpis">'+kpi("Registered source definitions",num(list("sources","sources").length),"Explicit implementation stages")+
      kpi("FDA multi-month archive status",all("coverage")?.verified_month_count===undefined?"Incomplete":num(all("coverage").verified_month_count)+" / "+num(all("coverage").required_month_count),"CI outputs, not script existence")+
      kpi("Unverified monthly archives",missing?.length===undefined?"Not measured":num(missing.length),"No inferred zeros for missing periods")+
      kpi("Historical refusal source blockers",all("refusals")?.records?" "+num(blockers.length):"Not measured","Access failures remain distinct from zero refusals")+'</section>'+
      card("Independent product-site decisions and conflicts",table(["REF","Product / jurisdiction","Declared site / role","Decision evidence"],list("siteEvidence","records").filter(x=>contains([x.reference_number,x.product_name,x.declared_site_address])).map(x=>'<tr><td>'+esc(x.reference_number)+'</td><td>'+esc(x.product_name)+'<small>'+esc(x.jurisdiction)+'</small></td><td>'+esc(x.declared_site_address)+'<small>Declared manufacturing site, not a verified shipment</small></td><td>'+sourceLink(x.source_url+"#page="+x.source_pdf_page,"Decision page "+x.source_pdf_page)+'<small>'+esc(x.decision_condition)+'</small></td></tr>')),"Original PDF SHA-256 verified; conflicting references quarantined: "+list("siteEvidence","conflicts").map(x=>x.reference_number).join(", "))+card("Evidence workbench: latest measured source attempts",table(["Source","Measured status","Result / original source"],list("sourceExpansion","sources").map(x=>'<tr><td>'+esc(x.id)+'</td><td>'+pill(x.status)+'</td><td>'+esc(x.reason||x.limitations||("Original bytes: "+num(x.source_bytes||0)))+'<small>'+sourceLink(x.url,"Official source")+'</small></td></tr>')),"Actual document audit, not script-existence status")+card("Source coverage, measured records and blockers",table(["Source","Status / vintage","Source rows","Matched rows","Original evidence"],rows),
        "No source is called complete without an actual ingestion output")+
      '<section class="twocol equal" style="margin-top:14px">'+
      card("Validation rules",'<div class="card-pad"><ul class="simple-list">'+
      '<li>Source SHA-256 and original ZIP/CRC matching when available</li>'+
      '<li>Exact FEI on original FDA source versus name-only quarantine</li>'+
      '<li>Original product catalogue document page and revision</li>'+
      '<li>Separate commercial product/ingredient/analyte roles</li>'+
      '<li>Distinct customs HTSUS, FDA commodity code and legal rate</li>'+
      '<li>Unknown source/missing permit never treated as a violation</li></ul></div>')+
      card("Outstanding source limitations",'<div class="card-pad"><p>Source materials under review include Stago IFUs and SDSs, historical FDA importer files, complete FDA historical archive, DEA exempt preparations, APHIS and USFWS/CITES historical status.</p>'+
      '<p>Registered importer relationships are declared regulatory roles, not equivalent to a transaction-specific importer-of-record.</p>'+
      '<p>'+sourceLink("https://github.com/jhennessy-pharm3r/ImportDemo/pull/5","Follow verified extraction work")+'</p></div>')+'</section>';
  }
  function renderStago(){
    const matsList=scope().evidence;
    const documented=matsList.filter(x=>x.evidence_status.startsWith("documented"));
    return statusArea()+'<section class="twocol">'+
      card("What Stago makes",'<div class="card-pad"><p>Stago manufactures coagulation diagnostic instruments and reagents. The source-backed case study combines the group facility directory, FDA device listings, direct 510(k) applicants, manufacturer catalogues and UDI-labelled commercial products.</p>'+
      '<div class="summary-facts"><div><b>'+num(scope().facilities.length)+'</b><small>source-linked site/address rows</small></div>'+
      '<div><b>'+num(scope().catalogue.length)+'</b><small>distinct catalogue references</small></div>'+
      '<div><b>'+num(list("products","direct_510k").length)+'</b><small>direct applicant-name 510(k) records</small></div>'+
      '<div><b>'+num(scope().udi.length)+'</b><small>UDI labeler identifiers</small></div></div>'+
      '<p>'+sourceLink("stago.html","Full Stago facilities and FDA product viewer")+'</p></div>')+
      card("Regulated-material evidence under review",
        '<div class="card-pad">'+matsList.map(e=>'<div class="evidence '+(e.evidence_status.startsWith("documented")?"":"review")+'"><strong>'+
        esc(e.product_name)+'</strong><span class="small"> Catalogue '+esc(e.product_reference)+'</span><p>'+esc(e.analyst_reason)+'</p>'+
        pill(e.evidence_status)+'</div>').join("")+'</div>',
        "Only explicit formulation disclosures establish contents; method and analyte references are not composition")+'</section>'+
      '<section class="twocol equal">'+card("Trade theory corrected",'<div class="card-pad"><p>Stago primarily operates in IVD devices and diagnostic reagents. The prior pharma-only tariff screening does not establish legal duties for this product mix.</p>'+
      '<p>Device, reagent, and component-specific 10-digit HTS classification plus customs transaction details remain required.</p></div>')+
      card("Case study evidence gaps",'<div class="card-pad"><p>Validated IFU/SDS compositions, exact DEA exemption applicability, venom species and source, manufacturer-to-importer identity, direct imported SKU and historical tariff classification remain incomplete.</p>'+
      '<p><strong>Historical FDA confirmation:</strong> K061805 (2006) describes Russell\'s viper venom, phospholipids, calcium and heparin inhibitor as reagent components. Source species and current commercial SKU composition are unresolved. '+sourceLink('https://www.accessdata.fda.gov/cdrh_docs/pdf6/K061805.pdf#page=2','Original FDA document')+'</p>'+ 
      '<p><strong>Recent FDA confirmation:</strong> K260214 (September 2026) identifies bovine Factor Xa in reagent 2 and a synthetic chromogenic substrate in reagent 1 for STA Liquid Anti-Xa; heparin is the analyte, not an asserted kit ingredient. Country and actual imported supply unresolved. '+
      sourceLink("https://www.accessdata.fda.gov/cdrh_docs/pdf26/K260214.pdf#page=7","K260214 FDA original")+'</p>'+
      '<p><strong>Compliance status:</strong> No noncompliance is inferred from these missing datasets.</p></div>')+'</section>';
  }
  const views={
    overview:["Regulated materials overview","Verified evidence, source quality and conditional trade exposure.",renderOverview],
    company:["Company regulatory exposure","Corporate footprint, manufacturing identities and FDA importer declarations.",renderCompany],
    products:["Product & reagent explorer","Original catalogue references, FDA registered devices and UDI labeler identifiers.",renderProducts],
    materials:["Materials explorer","Human, animal, wildlife, hazardous and DEA reference records with evidence roles.",renderMaterials],
    dea:["DEA & regulated chemicals","Separate a scheduled substance from a documented commercial formulation or exemption.",renderDEA],
    animal:["Animal & wildlife materials","Species, assay principles, human origin and conditional import requirements.",renderAnimal],
    imports:["Imports & tariff exposure","Verified FDA source lines, geography and legal customs-classification gaps.",renderImports],
    timeline:["Corporate & regulatory timeline","Source-linked clearances, corporate events and recalled products.",renderTimeline],
    sources:["Data quality & provenance","Downloaded versus reviewed sources, date coverage and known blockers.",renderSources],
    stago:["Diagnostica Stago case study","Integrated product, site, material and international supply-chain evidence.",renderStago]
  };
  function render(){
    if(mapRenderHandle!==null){clearTimeout(mapRenderHandle);mapRenderHandle=null;}
    if(mapInvalidateHandle!==null){clearTimeout(mapInvalidateHandle);mapInvalidateHandle=null;}
    if(leafletMap){leafletMap.remove();leafletMap=null;}
    const h=location.hash.match(/^#\/([a-z-]+)/);
    state.tab=h&&allowedTabs.has(h[1])?h[1]:"overview";
    const entry=views[state.tab];heading(entry[0],entry[1]);
    for(const el of document.querySelectorAll("[data-tab]"))el.classList.toggle("active",el.dataset.tab===state.tab);
    state.page=state.page||0;
    $("tab-view").innerHTML=entry[2]()+regulatoryCards(state.tab);
    if($("countryMap")) mapRenderHandle=setTimeout(()=>{mapRenderHandle=null;renderMap();},40);
  }
  function renderMap(){
    const target=$("countryMap"),geo=all("geodata");
    if(!target||!geo.features||!window.L||leafletMap)return;
    const map=L.map(target,{zoomControl:true,worldCopyJump:false}).setView([24,5],1);
    leafletMap=map;
    const counts={};for(const f of locations())counts[f.country]=(counts[f.country]||0)+1;
    L.geoJSON(geo,{style:f=>{
      const n=counts[f.properties?.code]||0,active=state.country&&f.properties?.code===state.country;
      return {color:active?"#a85e47":"#c3d2cc",weight:active?2:0.65,
        fillColor:active?"#b7775d":n?"#528781":"#ecf2ee",fillOpacity:active?0.88:n?0.76:0.45};
    },onEachFeature:(f,layer)=>{
      const code=f.properties?.code||"",n=counts[code]||0;
      layer.bindTooltip(esc(f.properties?.name||code)+": "+n+" source-linked addresses");
      layer.on("click",()=>{if(!n&&state.country!==code)return;state.country=state.country===code?"":code;
        $("country").value=state.country;pushURL();render();});
    }}).addTo(map);
    L.control.scale({imperial:false}).addTo(map);
    mapInvalidateHandle=setTimeout(()=>{
      mapInvalidateHandle=null;
      if(leafletMap===map && map._loaded)map.invalidateSize();
    },70);
  }
  function options(){
    const countries=[...new Set(list("facilities","facilities").map(x=>x.country).concat(
      list("importLines","confirmed").concat(list("importLines","review")).map(r=>r.reported_origin_country)))].filter(Boolean).sort();
    $("country").innerHTML='<option value="">All countries</option>'+countries.map(x=>'<option value="'+esc(x)+'">'+esc(x)+'</option>').join("");
    const cats=[...new Set(list("materials","materials").flatMap(x=>x.categories||[]))].sort();
    $("category").innerHTML='<option value="">All material classes</option>'+cats.map(x=>'<option value="'+esc(x)+'">'+esc(x.replace(/_/g," "))+'</option>').join("");
    for(const id of ["q","country","category","evidence"])$(id).value=state[id];
  }
  function exportScope(format){
    const s=scope(), data={schema_version:1,filters:{q:state.q,country:state.country,category:state.category,evidence:state.evidence,product:state.product},source_coverage:all("coverage").release_gate,catalogue:s.catalogue,registered_listings:s.registered,udi_labelers:s.udi,facility_addresses:s.facilities,material_evidence:s.evidence,sds_inventory:s.sds,declared_manufacturing_sites:s.siteEvidence,exact_fei_contextual_import_lines:s.direct,name_only_review:s.review,historical_catalogue_observations:historicalCatalogueRows(),dated_fda_family_composition:familyMaterialRows()};
    let content=JSON.stringify(data,null,2),mime="application/json",extension="json";
    if(format==="csv"){const cols=["record_type","record_identifier","role","record_json"];const csv=x=>'"'+String(x??"").replace(/^[=+@\-\t\r]/,"'function bind(){").replace(/"/g,'""')+'"';const groups=Object.entries(data).filter(([k,v])=>Array.isArray(v));content=[cols.join(","),...groups.flatMap(([k,v])=>v.map(x=>[k,x.reference_number||x.device_identifier||x.evidence_id||x.id||x.fei||x.k_number||x.catalogue_reference||"",x.role||x.evidence_role||x.relationship_grade||k,JSON.stringify(x)].map(csv).join(",")))].join("\r\n");mime="text/csv;charset=utf-8";extension="csv";}
    const url=URL.createObjectURL(new Blob([content],{type:mime}));const a=document.createElement("a");a.href=url;a.download="pharm3r-regulated-evidence."+extension;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  function bind(){
    $("export-csv").addEventListener("click",()=>exportScope("csv"));
    $("export-json").addEventListener("click",()=>exportScope("json"));
    document.querySelectorAll("[data-tab]").forEach(a=>a.addEventListener("click",()=>{state.page=0;pushURL(true);}));
    for(const id of ["country","category","evidence"]){
      $(id).addEventListener("change",()=>{state[id]=$(id).value;state.page=0;pushURL();render();});
    }
    let keyDebounce;
    $("q").addEventListener("input",()=>{state.q=$("q").value;state.product="";state.page=0;
      clearTimeout(keyDebounce);keyDebounce=setTimeout(()=>{pushURL(true);render();$("q").focus();},160);});
    $("clear").addEventListener("click",()=>{
      state.q="";state.country="";state.category="";state.evidence="";state.product="";state.page=0;
      for(const id of ["q","country","category","evidence"])$(id).value="";
      pushURL();render();});
    $("share").addEventListener("click",async()=>{
      try{await navigator.clipboard.writeText(location.href);$("share").textContent="Link copied";}
      catch { prompt("Copy this link",location.href); }
      setTimeout(()=>$("share").textContent="Copy filtered link",1700);
    });
    $("tab-view").addEventListener("click",e=>{
      const product=e.target.closest("[data-product]");
      if(product){state.product=product.dataset.product;pushURL();render();return;}
      const page=e.target.closest("[data-page]");
      if(page){state.page=Math.max(0,state.page+Number(page.dataset.page));render();return;}
      const mat=e.target.closest("[data-material]");
      if(mat){materialDetail(mat.dataset.material);}
    });
    window.addEventListener("hashchange",()=>{state.page=0;render();});
    window.addEventListener("popstate",restoreURL);
  }
  async function fetchJson(path,required=false){
    try{
      const res=await fetch(path,{cache:"no-cache"});
      if(!res.ok)throw new Error("HTTP "+res.status+" "+path);
      const obj=await res.json();return obj;
    }catch(e){errors[path]=String(e);if(required)throw e;return null;}
  }
  async function start(){
    try{
      const fields=Object.entries(paths);
      await Promise.all(fields.map(async ([id,path])=>{
        const required=["facilities","products","udi","materials","materialEvidence","sources","catalog"].includes(id);
        data[id]=await fetchJson(path,required);
      }));
      graph=RegulatedRelationships.build(data);options();bind();render();
    }catch(err){
      $("tab-view").innerHTML='<div class="sourcing"><strong>Required source file failed to load</strong><p>'+
        esc(String(err.message||err))+'</p><p>The module cannot claim verified output until its required data are published.</p></div>';
      console.error("Regulated materials source failure",err,errors);
    }
  }
  start();
})();
