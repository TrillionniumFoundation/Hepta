"""Detached source module/public/declared import reference to exact prior physical ABI evidence."""
import argparse,copy,gzip,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
TARGET='x86_64-unknown-linux-gnu';ABI_HEAD='0835ce808745800d5eee459e85677302842e4745';ABI_TREE='d850b986057def541a2129cb326d3b4387e9753f';ABI_RAW='2c8cd95a8407ed0f9e6c7fe48210bc13c9e70f79f4367883633ef0bd91bebe3a'
RUNTIME_HEAD='82c9f58f4578b5c0a279a75c953c8d56133175ed';RUNTIME_TREE='7b93131ca0a369498568ae1bdb269627490265e1';RUNTIME_INDEX='508cea421abf98ea99306e60f77907c5931b94a2a8994fe84d21377e9ba8e303';RUNTIME_REPORT='36d4258026a50ce53d2dbd2faf8726096a52e5157d6176782168b561ab7ca6c7'
STOCK_FILES={'hepta/hia_module_interface.py':'e4c0da8f38f9a0058320261b51660d744b6d4a46dce410d2edebad59619d067f','hepta/hia_program.py':'67c71705496427272407f63549798963b74ac8d32ec2251e04f146859aa34ddd','tests/test_hia_module_interface.py':'848dca3a7d8647d841edbcdf3038044b3ea8c0da72e7d5852f51f3b9bb136c6f','tests/test_hia_core_module_graph_native.py':'5968aa881f42b0f38cc2559b37dbdafeb3a0b74dbb6eeea9b2040ce0219ba0a5'}
UNIFIED_FILES={'unified.py':'f0ed9397c775d4a4b621b0a6a7fe04234e46a826180fff63e3f01835994aa0b2','semantic.py':'c89cda515db5d107ffa24037a7fb0e247eea32d9cc4a0463e36191b923aa19a2'}
ABI_FILES={'manifest_v2.py':'783d4ae30ef5cd586d7107000accb696e4b3714439521bbb66eb0a776d12772f','manifest.json.gz':'e1985f589dd5d8e73dc0c90c6d4a755d851efe0a81106d4815a4f0bd1df6000f','selector_v2.hepta':'37c413a9bb2000713e4901bd9be9b336e4d7b42c3fb0a8a45bc6a23c7878db4f','actual/PUBLIC_REPORT.json.gz':'72c701c110de9cc57579b254c7d0f052b338a5706aa17b9670f05d186ffb86a2'}
# Exact published module evidence manifest identity inserted after actual stock build.
MANIFEST_SHA='211da45560381cdb7ffffebe693331bbfdc9e67c888f171a2d3cc790183885f5'
def req(x,m):
 if not x:raise ValueError(m)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(canonical(x))
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def limbs(h):
 req(type(h)==str and len(h)==64 and all(c in '0123456789abcdef' for c in h),'exact hex digest');return [int(h[i:i+16],16) for i in (0,16,32,48)]
def loadgz(path,expected,expected_blob=None):
 b=Path(path).read_bytes();raw=gzip.decompress(b);req(sha(raw)==expected and (expected_blob is None or blob(b)==expected_blob),'exact prior raw/gzip identity');return json.loads(raw)
def key(rid,mid,physical_target):
 req(type(rid)==int and 1<=rid<=116 and type(mid)==int and 1<=mid<=42 and physical_target in ('x64_sysv_native','a64_aapcs_qemu_guest'),'exact detached row/module/physical target')
 return rid|(mid<<8)|(1<<16)|((1 if physical_target=='x64_sysv_native' else 2)<<18)
def load_abi(path):
 path=Path(path)
 for f,h in ABI_FILES.items():req(sha((path/f).read_bytes())==h,'exact Hepta ABI v2 file '+f)
 spec=importlib.util.spec_from_file_location('abi_v2_exact',path/'manifest_v2.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 req(m.MANIFEST_SHA==ABI_RAW,'exact ABI v2 raw manifest');x=m.load_manifest(path/'manifest.json.gz');return x
def build(core,unified,kernel_map,abi_path,runtime_index,runtime_report,reports):
 core,unified=map(Path,(core,unified));g=lambda *args:subprocess.check_output(['git','-C',str(core),*args]).decode().strip()
 req(g('rev-parse','HEAD')==CORE and g('rev-parse','HEAD^{tree}')==TREE and not g('status','--short'),'exact clean stock')
 for path,h in STOCK_FILES.items():req(sha((core/path).read_bytes())==h,'exact stock module validation source '+path)
 for path,h in UNIFIED_FILES.items():req(sha((unified/path).read_bytes())==h,'exact #1766 numeric input '+path)
 sys.path[:0]=[str(core.resolve()),str(unified.resolve())]
 from unified import load_modules,lower
 from hepta.hia_core_api import describe_module_interface,validate_module_interface
 from hepta.hia_module_interface import _interface,_adapt_typed,ModuleInterfaceRejected,module_interface_profile
 from tests.test_hia_core_module_graph_native import project
 abi=load_abi(abi_path);ri=loadgz(runtime_index,RUNTIME_INDEX,'209ff212a936fa0f04d0c081bccd2c1902a583c0');rr=loadgz(runtime_report,RUNTIME_REPORT,'55803ff8762ec70853ceb62173055328c94d8643')
 req(ri['hepta_abi_commit']==ABI_HEAD and ri['hepta_abi_manifest_sha256']==ABI_RAW and rr['bridge_index_sha256']==RUNTIME_INDEX and rr['status']=='DETACHED_OFFLINE_SOURCE_NATIVE_ABI_RECEIPT_PROJECTION_ACTUAL_PASS' and not rr['registered_or_installed'] and not rr['ordinary_admission'] and len(rr['exact_selected_receipt_bindings'])==116,'exact prior runtime offline evidence')
 rb={b['route_id']:b for b in ri['bindings']};actual={b['row']:b for b in rr['exact_selected_receipt_bindings']};req(set(rb)==set(actual)==set(range(1,117)),'exact runtime row set')
 refs={r['family']:r['prior_report'] for r in abi['rows']};req(set(refs)==set(reports),'exact physical report families')
 prior={f:loadgz(reports[f],ref['raw_sha256'],ref['git_blob']) for f,ref in refs.items()}
 mods=load_modules({k:Path(v).resolve() for k,v in json.loads(Path(kernel_map).read_bytes()).items()})
 bycore={}
 for r in abi['rows']:
  f=r['family'];p=prior[f]['reports'][r['fixture']];short='x64' if r['target']=='x64_sysv_native' else 'a64';t=p['targets'][short]
  req(sha(p['unified_typed_source'].encode())==r['source_sha256'] and digest(p['raw_projection'])==r['raw_projection_sha256'] and digest(t)==r['target_evidence_sha256'] and rb[r['id']]['contract_sha256']==r['contract_sha256'] and rb[r['id']]['raw_projection_sha256']==r['raw_projection_sha256'] and rb[r['id']]['target_evidence_sha256']==r['target_evidence_sha256'] and actual[r['id']]['raw_projection_sha256']==r['raw_projection_sha256'] and actual[r['id']]['physical_receipt_sha256']==r['target_evidence_sha256'] and actual[r['id']]['source_candidate']==rb[r['id']]['source_candidate'] and actual[r['id']]['native_stages']=={'abi_native':1,'source_native':1},'exact ABI row and original runtime actual receipt relation')
  q={'source':p['unified_typed_source'],'raw':p['raw_projection']}
  if r['raw_core_sha256'] in bycore:req(q==bycore[r['raw_core_sha256']],'same actual raw Core source and projection identity')
  else:bycore[r['raw_core_sha256']]=q
 req(len(bycore)==42,'exact distinct raw numeric source modules')
 modules=[];programs={};controls={}
 def reject(label,fn,substring):
  try:fn()
  except (ValueError,TypeError) as e:
   req(substring in str(e),'unexpected stock refusal '+label+': '+str(e));return str(e)
  raise ValueError('stock module gate unexpectedly accepted '+label)
 def mutate(interface,field,value):
  d=copy.deepcopy(interface);d['exports'][0][field]=value;return d
 for core_sha,q in sorted(bycore.items()):
  ast,gen,checked,meta=lower(q['source'].encode(),mods);req(meta==q['raw'] and checked.sha256==core_sha and sha(gen)==meta['generated_source_sha256'],'exact original raw source/Core projection')
  mid=len(modules)+1;exports=meta['exports'];raw=checked.canonical_bytes;interface=describe_module_interface(raw,exports=exports,targets=[TARGET]);receipt=validate_module_interface(raw,interface)
  req(receipt['status']=='VERIFIED_INTERFACE' and receipt['core_sha256']==core_sha and receipt['interface']==interface and receipt['whole_core_admission_checked'] and not receipt['backend_refinement_proved'] and not receipt['execution_authority_granted'] and interface['imports']==[] and [e['symbol'] for e in interface['exports']]==exports,'stock exact closed public source interface')
  # Detached import declarations derive from provider export signatures, not resolver output.
  references=[]
  for e in interface['exports']:
   i=dict(e);i['alias']='abi_ref_'+e['symbol'];i['namespace']=interface['namespace']
   references.append({'provider_core_sha256':core_sha,'provider_interface_sha256':receipt['interface_sha256'],'provider_public_symbol':e['symbol'],'provider_signature_sha256':digest(e),'import_contract':i})
  consumer={'schema':interface['schema'],'namespace':'detached_abi_consumer','core_schema':interface['core_schema'],'targets':[TARGET],'imports':[r['import_contract'] for r in references],'exports':[]}
  req(_interface(consumer)==consumer,'actual original stock import signature shape normalizes exactly')
  co={'open_import_not_resolved':reject('open imports',lambda:validate_module_interface(raw,consumer),'open imports require native workspace linking'),
      'a64_stock_interface_target_refused':reject('A64 stock target',lambda:describe_module_interface(raw,exports=exports,targets=['aarch64-unknown-linux-gnu']),'E_HIA_MODULE_TARGET'),
      'ordinary_fp_type_refused':reject('FP primitive',lambda:validate_module_interface(raw,mutate(interface,'params',['f32']+interface['exports'][0]['params'][1:])),'signature type is outside primitive Core'),
      'ordinary_vector_type_refused':reject('vector primitive',lambda:validate_module_interface(raw,mutate(interface,'params',['vec2f64']+interface['exports'][0]['params'][1:])),'signature type is outside primitive Core'),
      'effect_change_refused':reject('changed effect',lambda:validate_module_interface(raw,mutate(interface,'effects',[] if interface['exports'][0]['effects'] else ['trap'])),'E_HIA_MODULE_CONTRACT'),
      'result_change_refused':reject('changed result',lambda:validate_module_interface(raw,mutate(interface,'results',['u32'])),'E_HIA_MODULE_CONTRACT'),
      'loan_position_refused':reject('invalid loan',lambda:validate_module_interface(raw,mutate(interface,'return_loans',[0])),'nonloan result requires a null return_loans entry'),
      'public_symbol_refused':reject('missing symbol',lambda:validate_module_interface(raw,mutate(interface,'symbol','missing_public_symbol')),'export is absent from admitted Core')}
  oldp=interface['exports'][0]['params'];changed=['u32' if oldp[0]=='u64' else 'u64',*oldp[1:]];co['primitive_parameter_change_refused']=reject('valid primitive wrong param',lambda:validate_module_interface(raw,mutate(interface,'params',changed)),'E_HIA_MODULE_CONTRACT')
  other=copy.deepcopy(consumer);other['imports'][0]['return_loans']=[0];co['import_loan_shape_refused']=reject('invalid import loan',lambda:_interface(other),'nonloan result requires a null return_loans entry')
  md={'module_id':mid,'namespace':interface['namespace'],'core_sha256':core_sha,'generated_source_sha256':meta['generated_source_sha256'],'original_typed_source_sha256':sha(q['source'].encode()),'semantic_source_parameters':[list(v) for v in ast['params']],'semantic_source_returns':ast['returns'],'raw_projection_sha256':digest(meta),'stock_interface':interface,'stock_interface_sha256':receipt['interface_sha256'],'stock_validation_receipt':receipt,'public_exports':interface['exports'],'actual_closed_imports':[],'detached_import_references':references,'detached_import_declaration':consumer,'native_import_resolution_qualified':False,'logical_module_stock_target':TARGET,'stock_refusals':co,'ordinary_physical_typed_admission':False,'execution_authority_granted':False}
  md['module_contract_sha256']=digest(md);modules.append(md);programs[mid]=raw;controls[mid]=co
 # Existing exact stock pure u32 project fixture, unchanged typed wrapper framing only.
 fixture=project();lib=fixture['modules'][1];app=fixture['modules'][0];provider=describe_module_interface(lib['core'],exports=lib['exports'],targets=[TARGET]);lib_receipt=validate_module_interface(lib['core'],provider);sig=provider['exports'][0];app_interface={'schema':provider['schema'],'namespace':'app','core_schema':app['core']['schema'],'targets':[TARGET],'imports':[dict(sig,alias='use',namespace='lib')],'exports':[dict(sig,symbol='work')]}
 wrapper={'schema':'hepta.hia.module-workspace.v1','target':TARGET,'entry':'app','modules':[{'core':app['core'],'interface':app_interface},{'core':lib['core'],'interface':provider}]}
 legacy,contracts,raw=_adapt_typed(wrapper,TARGET);req(legacy==fixture and contracts==[app_interface,provider] and lib_receipt['status']=='VERIFIED_INTERFACE','real existing stock pure fixture framing exact')
 fixture_evidence={'source_fixture_sha256':digest(fixture),'closed_provider_receipt':lib_receipt,'open_import_contract':app_interface['imports'][0],'typed_wrapper_sha256':sha(raw),'legacy_projection_sha256':digest(legacy),'stock_original_framing_equal':True,'native_import_resolution_qualified':False,'stock_open_import_refusal':reject('real fixture open import',lambda:validate_module_interface(app['core'],app_interface),'open imports require native workspace linking')}
 # A compatibility record deliberately is not a content identity. Verify this with
 # actual stock validation for one distinct pair per identical signature group.
 groups={};same_descriptor=[]
 for m in modules:groups.setdefault(m['stock_interface_sha256'],[]).append(m)
 for h,group in groups.items():
  if len(group)>1:
   a,b=group[:2];req(a['core_sha256']!=b['core_sha256'] and a['stock_interface']==b['stock_interface'],'same signature different numeric Core');r=validate_module_interface(programs[b['module_id']],a['stock_interface']);req(r['status']=='VERIFIED_INTERFACE' and r['core_sha256']==b['core_sha256'],'stock signature compatibility is not content identity')
   same_descriptor.append({'first':a['module_id'],'second':b['module_id'],'stock_interface_sha256':h,'stock_compatibility_receipt_sha256':digest(r),'same_module_descriptor_distinct_Core':True})
 lookup={m['core_sha256']:m for m in modules};rows=[]
 for a in abi['rows']:
  m=lookup[a['raw_core_sha256']];b=rb[a['id']];r=actual[a['id']]
  row={'id':a['id'],'key':key(a['id'],m['module_id'],a['target']),'module_id':m['module_id'],'module_namespace':m['namespace'],'module_contract_sha256':m['module_contract_sha256'],'source_sha256':m['original_typed_source_sha256'],'raw_core_sha256':m['core_sha256'],'raw_source_sha256':m['generated_source_sha256'],'stock_interface_sha256':m['stock_interface_sha256'],'public_exports':m['public_exports'],'declared_import_references':m['detached_import_references'],'logical_module_stock_target':TARGET,'actual_closed_imports':[],'native_import_resolution_qualified':False,'abi_route_id':a['id'],'abi_contract_sha256':a['contract_sha256'],'physical_target_scope':a['target'],'physical_family':a['family'],'physical_argument_shapes':a['argument_shapes'],'physical_result_shape':a['result_shape'],'physical_arity':a.get('physical_arity',len(a['argument_shapes'])),'semantic_source_arity':len(m['semantic_source_parameters']),'semantic_source_parameters':m['semantic_source_parameters'],'semantic_source_returns':m['semantic_source_returns'],'raw_input_words':a['raw_input_words'],'raw_output_words':a['raw_output_words'],'selected_physical_indices':a.get('selected_physical_indices'),'runtime_source_candidate':b['source_candidate'],'runtime_relation_sha256':digest(b),'runtime_actual_receipt_binding_sha256':digest(r),'physical_target_evidence_sha256':a['target_evidence_sha256'],'physical_prior_report':a['prior_report'],'ordinary_admission':False,'installed':False,'execution_authority_granted':False}
  row['contract_sha256']=digest(row);rows.append(row)
 req(len(rows)==116 and len({r['key'] for r in rows})==116 and len({r['contract_sha256'] for r in rows})==116,'exact detached module/ABI row set')
 x={'schema':'hia.detached.module-interface-physical-abi-evidence.v1','core':CORE,'tree':TREE,'ABI_commit':ABI_HEAD,'ABI_tree':ABI_TREE,'ABI_manifest_sha256':ABI_RAW,'Runtime_commit':RUNTIME_HEAD,'Runtime_tree':RUNTIME_TREE,'Runtime_bridge_index_sha256':RUNTIME_INDEX,'Runtime_terminal_report_sha256':RUNTIME_REPORT,'stock_interface_profile':module_interface_profile(),'stock_fixture_evidence':fixture_evidence,'stock_same_descriptor_distinct_module_pairs':same_descriptor,'modules':modules,'rows':rows,'scope':'actual closed stock primitive module signatures + detached unresolved import-reference contract + prior physical ABI receipt; no native graph resolution or execution authority'}
 return x
def load_manifest(path):
 raw=gzip.decompress(Path(path).read_bytes());req(sha(raw)==MANIFEST_SHA,'exact immutable module/ABI manifest');x=json.loads(raw);req(len(x['modules'])==42 and len(x['rows'])==116,'exact manifest row sizes')
 modules={m['module_id']:m for m in x['modules']}
 for i,m in enumerate(x['modules'],1):
  d=dict(m);h=d.pop('module_contract_sha256');req(m['module_id']==i and digest(d)==h and m['actual_closed_imports']==[] and not m['native_import_resolution_qualified'] and not m['execution_authority_granted'],'exact closed module evidence identity')
 for i,r in enumerate(x['rows'],1):
  d=dict(r);h=d.pop('contract_sha256');m=modules[r['module_id']];req(r['id']==i and r['key']==key(i,r['module_id'],r['physical_target_scope']) and digest(d)==h and r['module_contract_sha256']==m['module_contract_sha256'] and r['stock_interface_sha256']==m['stock_interface_sha256'] and r['raw_core_sha256']==m['core_sha256'] and r['declared_import_references']==m['detached_import_references'] and not r['execution_authority_granted'] and not r['native_import_resolution_qualified'],'exact detached module row identity')
 return x
def source(m):
 lines=['hia-asm.v1 hepta.hia.program.v8 module_abi_evidence_selector','exports(select_exact)','fn select_exact(k:u64,d0:u64,d1:u64,d2:u64,d3:u64) -> (u64) effects() entry(start)','block start(k:u64,d0:u64,d1:u64,d2:u64,d3:u64)','  zero:u64 = const() {"value":0}'];last='zero'
 for r in m['rows']:
  i=r['id'];vals=[r['key'],*limbs(r['contract_sha256'])];tests=[]
  for j,(a,v) in enumerate(zip(('k','d0','d1','d2','d3'),vals)):
   c=f'c{i}_{j}';t=f'm{i}_{j}';lines += [f'  {c}:u64 = const() {{"value":{v}}}',f'  {t}:bool = compare.eq({a},{c})'];tests.append(t)
  m0=tests[0]
  for j,v in enumerate(tests[1:]):
   n=f'b{i}_{j}';lines.append(f'  {n}:bool = bool.and({m0},{v})');m0=n
  lines += [f'  rid{i}:u64 = const() {{"value":{i}}}',f'  s{i}:u64 = select({m0},rid{i},{last})'];last=f's{i}'
 return ('\n'.join(lines+['  ret('+last+')','end'])+'\n').encode()
