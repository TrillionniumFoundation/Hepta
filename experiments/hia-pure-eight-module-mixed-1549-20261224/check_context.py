"""Offline exact observation projection, NOT an import resolver or execution gate."""
import argparse,copy,gzip,hashlib,json
from pathlib import Path
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
TARGET='x86_64-unknown-linux-gnu'
PIN={
 '1856_manifest':'211da45560381cdb7ffffebe693331bbfdc9e67c888f171a2d3cc790183885f5',
 '1856_report':'dc039de79ff767fe1bc3ec0d3332d34daaa547a5fdffd1653948f525b7650e3e',
 '1863':'9c712dce359e1a3790ed8e16a8d9459819b428467c32d2932370c53ebe64674d',
 '1871':'89bb232887a9a856f9080218d2b37d3cb2e0a4f743df668eb326d8c6bbfaca9e',
 'eight':'865f0c57b626151592e8af2ec0ae897b21490ccf40f337352d618f4ab14a36f8'}
def req(x,m):
 if not x:raise ValueError(m)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(canonical(x))
def load(path,pin):
 b=gzip.decompress(path.read_bytes());req(sha(b)==PIN[pin],'exact immutable historical/current source observation '+pin);return json.loads(b)
def signature(row):return {k:row[k] for k in ('params','results','effects','return_loans')}
def closed_rows(m,r):
 req(m['core']==r['core']==CORE and m['tree']==r['tree']==TREE and r['manifest_sha256']==PIN['1856_manifest'] and len(m['modules'])==r['modules']==42 and len(m['rows'])==r['ABI_rows']==116,'exact #1856 source and inventory')
 req(r['module_native_import_resolution_qualified'] is False and r['execution_authority_granted'] is False and r['installed'] is False and r['ordinary_admission'] is False,'closed reference cannot become native graph authority')
 modules={x['module_id']:x for x in m['modules']};out=[]
 for row in m['rows']:
  module=modules[row['module_id']];req(row['raw_core_sha256']==module['core_sha256'] and row['stock_interface_sha256']==module['stock_interface_sha256']==digest(module['stock_interface']) and row['module_contract_sha256']==module['module_contract_sha256'],'exact constituent source/stock interface')
  req(row['logical_module_stock_target']==TARGET and row['actual_closed_imports']==module['actual_closed_imports']==[] and row['native_import_resolution_qualified'] is False and row['execution_authority_granted'] is False and row['installed'] is False,'closed source observation')
  req(row['declared_import_references']==module['detached_import_references'],'exact historical detached references')
  for idx,ref in enumerate(row['declared_import_references']):
   c=ref['import_contract'];exports=[e for e in module['public_exports'] if e['symbol']==ref['provider_public_symbol']]
   req(len(exports)==1 and signature(exports[0])==signature(c) and ref['provider_signature_sha256']==digest(exports[0]) and ref['provider_core_sha256']==module['core_sha256'] and ref['provider_interface_sha256']==module['stock_interface_sha256'],'exact closed-provider signature and source')
   out.append({'id':f"1856:{row['id']}:{idx}",'kind':'detached_closed_reference','stock_core':CORE,'target':TARGET,'receipt_sha256':PIN['1856_report'],'manifest_sha256':PIN['1856_manifest'],'provider_core_content_sha256':ref['provider_core_sha256'],'provider_interface_sha256':ref['provider_interface_sha256'],'provider_namespace':c['namespace'],'symbol':c['symbol'],'signature_sha256':ref['provider_signature_sha256'],'signature_hash_kind':'named_public_export_descriptor','logical_signature_sha256':digest(signature(c)),'logical_signature':signature(c),'physical_scope_evidence_sha256':row['physical_target_evidence_sha256'],'physical_scope':row['physical_target_scope'],'consumer_namespace':module['detached_import_declaration']['namespace'],'alias':c['alias'],'native_graph_resolution_observed':False,'execution_authority_granted':False})
 return out
def graph_rows(r,label):
 req(r['stock_core']==CORE and r['stock_tree']==TREE and r['execution_authority_granted'] is False and r['ordinary_installed'] is False,'pure graph observation only')
 w=r['source_workspace'];tw=r['actual_typed_workspace'];lr=r['actual_stock_typed_link']
 req(digest(w)==r['source_workspace_sha256'] and digest(tw)==r['typed_workspace_sha256'] and lr['target']==tw['target']==TARGET and lr['status']=='VERIFIED_UNPUBLISHED' and lr['claims']['native_graph_resolution_used'] and not lr['claims']['execution_authority_granted'] and not lr['claims']['fallback_used'],'exact graph source projection')
 req(lr['linked_core_sha256']==r['linked_core']['sha256']==digest(r['linked_core_document']) and lr['graph']['native_image_sha256']==r['original_graph_image']['sha256'] and lr['interfaces']==[x['interface'] for x in tw['modules']],'exact original linked Core and graph/interface identity')
 modules={x['interface']['namespace']:x for x in tw['modules']};out=[]
 for idx,row in enumerate(lr['imports']):
  c=modules[row['namespace']];p=modules[row['provider_namespace']]
  imports=[i for i in c['interface']['imports'] if i['alias']==row['alias']]
  exports=[e for e in p['interface']['exports'] if e['symbol']==row['symbol']]
  req(len(imports)==len(exports)==1 and imports[0]['namespace']==row['provider_namespace'] and imports[0]['symbol']==row['symbol'] and signature(imports[0])==signature(exports[0]) and row['signature_sha256']==digest(signature(exports[0])),'exact actual graph import and provider interface')
  source_index=row['native_function_index'];fn=r['linked_core_document']['functions'][source_index];gn=lr['graph']['function_names'][source_index]
  req(fn['name']==row['linked_name']==gn['linked_name'] and gn['source_name']==row['symbol'] and w['modules'][gn['module_index']]['core']==p['core'] and [x['type'] for x in fn['params']]==exports[0]['params'] and fn['returns']==exports[0]['results'] and fn['effects']==[] and exports[0]['return_loans']==[None],'exact linked primitive source and no effects/loan')
  # Identity of open module source bytes, not falsely labelled standalone admitted Core.
  out.append({'id':label+':'+str(idx),'kind':'actual_pure_graph_import','stock_core':CORE,'target':TARGET,'receipt_sha256':PIN[label],'workspace_source_sha256':r['source_workspace_sha256'],'typed_workspace_sha256':r['typed_workspace_sha256'],'linked_core_sha256':r['linked_core']['sha256'],'graph_image_sha256':r['original_graph_image']['sha256'],'provider_module_source_document_sha256':digest(p['core']),'provider_interface_sha256':digest(p['interface']),'provider_namespace':row['provider_namespace'],'symbol':row['symbol'],'signature_sha256':row['signature_sha256'],'signature_hash_kind':'primitive_call_signature','logical_signature_sha256':digest(signature(exports[0])),'logical_signature':signature(exports[0]),'consumer_namespace':row['namespace'],'alias':row['alias'],'native_function_index':source_index,'linked_name':row['linked_name'],'native_graph_resolution_observed':True,'execution_authority_granted':False})
 return out
def query(index,request):
 # Exact context identity only. No dispatch, installation or permission semantics.
 if type(request) is not dict or set(request)!={'id','kind','target','receipt_sha256','row_sha256','signature_sha256','signature_hash_kind'} or any(type(x) is not str for x in request.values()):return None
 row=index.get(request['id'])
 if row is None:return None
 expected={k:row[k] for k in ('id','kind','target','receipt_sha256','signature_sha256','signature_hash_kind')};expected['row_sha256']=digest(row)
 if request!=expected:return None
 return copy.deepcopy(row)
def main():
 p=argparse.ArgumentParser();p.add_argument('--manifest1856',type=Path,required=True);p.add_argument('--report1856',type=Path,required=True);p.add_argument('--report1863',type=Path,required=True);p.add_argument('--report1871',type=Path,required=True);p.add_argument('--report-eight',type=Path,required=True);a=p.parse_args()
 m=load(a.manifest1856,'1856_manifest');r=load(a.report1856,'1856_report');rows=closed_rows(m,r)
 g=[load(a.report1863,'1863'),load(a.report1871,'1871'),load(a.report_eight,'eight')]
 req([len(x['source_workspace']['modules']) for x in g]==[2,4,8] and len({x['original_graph_image']['sha256'] for x in g})==1 and len({x['original_graph_source']['sha256'] for x in g})==1 and len({x['stock_seed']['sha256'] for x in g})==1,'same exact original graph source/image/seed, no scope widening')
 req(len({x['linked_core']['sha256'] for x in g})==3 and all('open imports require native workspace linking' in x['original_refusals']['closed_validator_open_import']['error'] for x in g),'distinct linked Core and original closed refusal preserved')
 for report,label,count in zip(g,('1863','1871','eight'),(1,6,13)):
  z=graph_rows(report,label);req(len(z)==count,'actual graph reference count');rows.extend(z)
 req(len(rows)==180 and len({r['id'] for r in rows})==180,'complete contextual source rows')
 index={r['id']:r for r in rows};controls={};positive=0
 def request(row):return {**{k:row[k] for k in ('id','kind','target','receipt_sha256','signature_sha256','signature_hash_kind')},'row_sha256':digest(row)}
 for row in rows:
  q=request(row);req(query(index,q)==row and not query(index,q)['execution_authority_granted'],'exact contextual observation query');positive+=1
  for field,bad in [('kind','actual_pure_graph_import' if row['kind']=='detached_closed_reference' else 'detached_closed_reference'),('target','aarch64-unknown-linux-gnu'),('signature_sha256','0'*64),('signature_hash_kind','other'),('receipt_sha256','0'*64),('row_sha256','0'*64)]:
   mut={**q,field:bad};req(query(index,mut) is None,'mutated '+field);controls[field]=controls.get(field,0)+1
  req(query(index,{**q,'execution_authority_granted':True}) is None,'authority field refusal');controls['authority_injection']=controls.get('authority_injection',0)+1
  for other in rows:
   if other['id']==row['id']:continue
   req(query(index,{**q,'id':other['id']}) is None,'cross-context id refusal');controls['cross_context_id']=controls.get('cross_context_id',0)+1
 # Same logical signature is intentionally not identity; exact previous u32
 # signature occurs in all three actual graph receipts.
 old,new=[x for x in rows if x['id']=='1863:0'][0],[x for x in rows if x['id']=='eight:0'][0]
 req(old['signature_sha256']==new['signature_sha256'] and old['receipt_sha256']!=new['receipt_sha256'] and old['linked_core_sha256']!=new['linked_core_sha256'],'same primitive signature does not transfer graph receipt')
 print(json.dumps({'status':'OFFLINE_CONTEXTUAL_SOURCE_OBSERVATION_PASS','stock_core':CORE,'stock_tree':TREE,'input_pins':PIN,'actual_closed_reference_rows':160,'actual_pure_graph_import_rows':20,'actual_graph_by_receipt':{'1863':1,'1871':6,'eight':13},'exact_positive_queries':positive,'negative_queries':controls,'rows':rows,'rows_sha256':digest(rows),'execution_authority_granted':False,'scope':'historical closed module reference and finite actual pure graph observation only; not original native import admission, source resolution, service, or execution authorization'},sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
