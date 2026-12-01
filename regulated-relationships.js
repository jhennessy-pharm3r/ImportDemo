/* Evidence-preserving, bounded joins for Regulated Materials.
 * Names match only after punctuation/trademark normalization; a name match is not
 * a manufacturer assertion. Application/code-only matches never establish a SKU.
 */
(function(root,factory){
  const api=factory();
  if(typeof module==="object"&&module.exports)module.exports=api;
  else root.RegulatedRelationships=api;
})(typeof globalThis!=="undefined"?globalThis:this,function(){
  "use strict";
  const str=x=>String(x??"").trim();
  const norm=x=>str(x).toLowerCase().replace(/[®™]/g,"").replace(/[^a-z0-9]+/g,"");
  const match=(a,b)=>!!norm(a)&&norm(a)===norm(b);
  const has=(xs,x)=>xs.includes(x);
  const array=(data,k,p)=>Array.isArray(data[k]?.[p])?data[k][p]:[];
  const fei=r=>str(r.manufacturer_fei??r.reported_manufacturer_fei??r.fei);
  const country=(v,c)=>!c||str(v).toUpperCase()===c;
  function build(data){
    const catalogue=array(data,"catalog","products"),udi=array(data,"udi","records"),
      registered=array(data,"products","registered_products"),facilities=array(data,"facilities","facilities"),
      materials=array(data,"materials","materials"),evidence=array(data,"materialEvidence","evidence"),
      sds=array(data,"sds","records"),direct=array(data,"importLines","confirmed"),
      review=array(data,"importLines","review"),crosswalk=array(data,"crosswalk","links"),siteEvidence=array(data,"siteEvidence","records"),modelEvidence=array(data,"siteEvidence","udi_model_evidence");
    const siteByRef=new Map();
    for(const x of siteEvidence){if(x.role!=="declared_manufacturing_site"||!facilities.some(f=>f.id===x.facility_id))continue;if(!siteByRef.has(x.reference_number))siteByRef.set(x.reference_number,[]);siteByRef.get(x.reference_number).push(x);}
    const modelMatch=(x,p)=>modelEvidence.some(m=>m.reference_number===p.reference_number&&m.device_identifier===x.device_identifier);
    const catToUdi=new Map(),catToReg=new Map(),udiToCat=new Map(),regToCat=new Map();
    for(const p of catalogue){
      const u=udi.filter(x=>str(x.catalog_number)===p.reference_number || modelMatch(x,p) || match(x.brand_name,p.product_name))
        .map(x=>({record:x,basis:str(x.catalog_number)===p.reference_number?"exact catalogue REF":modelMatch(x,p)?"exact AccessGUDID version/model identifier":"exact normalized brand name"}));
      const regs=registered.filter(x=>match(x.proprietary_name,p.product_name))
        .map(x=>({record:x,basis:"exact normalized registered proprietary name",
          applicationCorroborated:!!x.k_number&&u.some(y=>(y.record.premarket_submissions||[]).some(s=>s.submission_number===x.k_number))}));
      catToUdi.set(p.reference_number,u);catToReg.set(p.reference_number,regs);
      for(const x of u){if(!udiToCat.has(x.record))udiToCat.set(x.record,[]);udiToCat.get(x.record).push(p);}
      for(const x of regs){if(!regToCat.has(x.record))regToCat.set(x.record,[]);regToCat.get(x.record).push(p);}
    }
    const evidenceByRef=new Map();
    for(const e of evidence){if(!evidenceByRef.has(e.product_reference))evidenceByRef.set(e.product_reference,[]);evidenceByRef.get(e.product_reference).push(e);}
    const matById=new Map(materials.map(x=>[x.id,x]));
    function resolve(state){
      const q=norm(state.q),c=str(state.country).toUpperCase(),cat=state.category||"",grade=state.evidence||"";
      const group=["stago","diagnosticastago","stagogroup"].includes(q);
      const contains=xs=>!q||group||xs.some(v=>norm(v).includes(q));
      const evidenceOK=e=>(!cat||has(matById.get(e.material_id)?.categories||[],cat))&&
        (!grade||(grade==="documented"?e.evidence_status.startsWith("documented"):
          grade==="potential"?/candidate|potential|analyte/.test(e.evidence_status):false));
      const materialOK=m=>(!cat||has(m.categories||[],cat))&&(!grade||(
        grade==="reference"?/none_verified|assay_analyte|product_name_only/.test(m.product_link_status||""):
        grade==="documented"?/direct_product_evidence|documented_component/.test(m.product_link_status||""):
        /potential|unresolved|only/.test(m.product_link_status||"")));
      const productFilter=!!(q&&!group||state.product||cat||grade);
      const refSeeds=new Set(),matSeeds=new Set();
      const facSeeds=facilities.filter(f=>country(f.country,c)&&contains([f.name,f.address,f.fei,...(f.roles||[]),f.country]));
      const explicitFeis=new Set(facSeeds.map(fei).filter(Boolean));
      const regSeeds=registered.filter(x=>contains([x.proprietary_name,x.manufacturer_fei,x.fda_product_code,x.k_number]));
      const udiSeeds=udi.filter(x=>contains([x.brand_name,x.company_name,x.device_identifier,x.catalog_number,x.version_model_number,...(x.product_codes||[]),...(x.premarket_submissions||[]).map(y=>y.submission_number)]));
      const evSeeds=evidence.filter(e=>evidenceOK(e)&&contains([e.product_reference,e.product_name,e.short_supporting_text,e.material_id,e.analyst_reason]));
      for(const m of materials){if(materialOK(m)&&contains([m.name,m.id,...(m.categories||[]),...(m.synonyms||[])]))matSeeds.add(m.id);}
      for(const p of catalogue){if(contains([p.reference_number,p.product_name]))refSeeds.add(p.reference_number);}
      for(const u of udiSeeds)for(const p of udiToCat.get(u)||[])refSeeds.add(p.reference_number);
      for(const r of regSeeds)for(const p of regToCat.get(r)||[])refSeeds.add(p.reference_number);
      for(const e of evidence)if(evidenceOK(e)&&(evSeeds.includes(e)||matSeeds.has(e.material_id)))refSeeds.add(e.product_reference);
      if(q&&!group&&explicitFeis.size)for(const r of registered)if(explicitFeis.has(fei(r)))for(const p of regToCat.get(r)||[])refSeeds.add(p.reference_number);
      const refs=new Set(catalogue.filter(p=>{
        const k=p.reference_number;
        if(state.product&&state.product!==k)return false;
        if(!refSeeds.has(k)&&!state.product)return false;
        if((cat||grade)&&!(evidenceByRef.get(k)||[]).some(evidenceOK))return false;
        if(c&&!(catToReg.get(k)||[]).some(x=>country(x.record.manufacturer_country,c))&&!(siteByRef.get(k)||[]).some(x=>country(x.facility_country,c)))return false;
        return true;
      }).map(p=>p.reference_number));
      const relatedReg=new Set([...refs].flatMap(k=>(catToReg.get(k)||[]).map(x=>x.record)));
      const relatedUdi=new Set([...refs].flatMap(k=>(catToUdi.get(k)||[]).map(x=>x.record)));
      const rset=new Set(registered.filter(x=>country(x.manufacturer_country,c)&&(
        relatedReg.has(x)||(!state.product&&!cat&&!grade&&(regSeeds.includes(x)||(q&&!group&&explicitFeis.has(fei(x))))))));
      const uset=new Set(udi.filter(x=>relatedUdi.has(x)||(!c&&!state.product&&!cat&&!grade&&udiSeeds.includes(x))));
      const relatedFeis=new Set([...rset].map(fei).filter(Boolean));
      const scopedSites=siteEvidence.filter(x=>(!productFilter||refs.has(x.reference_number))&&country(x.facility_country,c));
      const siteIds=new Set(scopedSites.map(x=>x.facility_id));
      const fset=new Set(facilities.filter(f=>country(f.country,c)&&(relatedFeis.has(fei(f))||siteIds.has(f.id)||
        (!state.product&&!cat&&!grade&&facSeeds.includes(f)))));
      const es=evidence.filter(e=>refs.has(e.product_reference)&&evidenceOK(e));
      const mids=new Set(es.map(e=>e.material_id));
      const ms=materials.filter(m=>materialOK(m)&&(mids.has(m.id)||(!state.product&&!c&&matSeeds.has(m.id))));
      const s=sds.filter(x=>refs.has(x.catalogue_reference)||(!c&&!state.product&&!cat&&!grade&&contains([x.catalogue_reference,x.kit_designation])));
      // No traversal from product through facility to all shipments. The product
      // selection can show only contextual FEI+FDA-code crosswalk evidence with
      // the exact registered name; it never upgrades the source to SKU evidence.
      const relatedNamesByFei=new Map();
      for(const x of rset){const k=fei(x)+"|"+x.fda_product_code;if(!relatedNamesByFei.has(k))relatedNamesByFei.set(k,new Set());relatedNamesByFei.get(k).add(norm(x.proprietary_name));}
      const contextual=new Set(crosswalk.filter(x=>{
        const names=relatedNamesByFei.get(str(x.reported_manufacturer_fei)+"|"+x.verified_device_classification_code);
        return names&&(x.associated_current_registered_product_names||[]).some(n=>names.has(norm(n)));
      }).map(x=>x.original_fda_entry_evidence_id));
      const lineMatches=x=>contains([x.reported_manufacturer_name,x.reported_manufacturer_fei,x.reported_fda_product_code,x.fda_product_code_description,x.fda_entry_doc_line,x.reported_origin_country,x.archive_month]);
      const restrict=!!(state.product||cat||grade);
      const dl=direct.filter(x=>country(x.reported_origin_country,c)&&(
        contextual.has(x.evidence_id)||(!restrict&&(lineMatches(x)||(q&&!group&&explicitFeis.has(fei(x)))))));
      const rl=review.filter(x=>!restrict&&country(x.reported_origin_country,c)&&lineMatches(x));
      return {catalogue:catalogue.filter(x=>refs.has(x.reference_number)),registered:[...rset],udi:[...uset],
        facilities:[...fset],materials:ms,evidence:es,sds:s,direct:dl,review:rl,
        relatedFeis,productFilter,siteEvidence:scopedSites,contextualLineIds:contextual};
    }
    return {resolve,catToUdi,catToReg,siteByRef};
  }
  return {build,norm};
});
