"""Original stock pure u32 two-module functional graph/contract/direct machine route.
No alternative build, resource/loan semantics in user modules, or installed owner."""
import argparse,copy,ctypes,gzip,hashlib,json,os,random,shutil,subprocess,sys
from pathlib import Path
from unittest.mock import patch
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
HERE=Path(__file__).resolve().parent
STOCK_PINS={'hepta/hia_module_interface.py':'e4c0da8f38f9a0058320261b51660d744b6d4a46dce410d2edebad59619d067f','tests/test_hia_module_interface.py':'848dca3a7d8647d841edbcdf3038044b3ea8c0da72e7d5852f51f3b9bb136c6f','tests/test_hia_core_module_graph_native.py':'5968aa881f42b0f38cc2559b37dbdafeb3a0b74dbb6eeea9b2040ce0219ba0a5'}
def req(x,m):
 if not x:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def digest(x):return sha(canonical(x))
def pin(b):return {'bytes':len(b),'sha256':sha(b)}
def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();root=a.hepta.resolve();out=a.output.resolve()
 req(not out.exists() and not out.is_relative_to(root) and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'fresh isolated output disk floor')
 def git(*v):return subprocess.check_output(['git','-C',str(root),*v]).decode().strip()
 req(git('rev-parse','HEAD')==CORE and git('rev-parse','HEAD^{tree}')==TREE and not git('status','--short'),'exact clean original stock')
 for f,h in STOCK_PINS.items():req(sha((root/f).read_bytes())==h,'exact original source owner '+f)
 sys.path.insert(0,str(root))
 from hepta.hia_core_api import adapt_workspace_interfaces,build_module_workspace,link_module_workspace,describe_module_interface,validate_module_interface
 from hepta.hia_core_module_graph_native import SOURCE,NativeCoreModuleGraph,link_workspace as legacy_link,CoreModuleRejected
 from hepta.hia_module_interface import TARGET,ModuleInterfaceRejected
 from hepta.hia_program_runtime import execute_program
 from hepta.hia_program_selfhost import _sealed_executable
 from hepta.native_mapping_identity import verify_loaded_symbols
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_native import emit_program_machine
 from tools.qualify_hia_selfhost import build_seed,compile_stage,CAPACITY
 from tools.check_hia_agent_schema_sources import _require_source_scope
 from tests.test_hia_core_module_graph_native import project
 _require_source_scope();out.mkdir(mode=0o700)
 # Take the exact original stock fixture. It consists solely of u32 arithmetic,
 # local SSA and statically resolved pure call; no resource/effect/loan op.
 workspace=project(increment=7);req(workspace['entry']=='app' and len(workspace['modules'])==2,'exact original fixture shape')
 for mod in workspace['modules']:
  for f in mod['core']['functions']:
   req(f['effects']==[] and f['returns']==['u32'] and all(p['type']=='u32' for p in f['params']),'pure source fixture')
   req(all(op['op'] in ('const','int.add.wrap','call') for b in f['blocks'] for op in b['ops']),'pure original source operations')
 (out/'original-workspace.json').write_bytes(canonical(workspace))
 provider=workspace['modules'][1]['core'];signature=describe_module_interface(provider,exports=['work'],targets=[TARGET]);closed=validate_module_interface(provider,signature);req(closed['status']=='VERIFIED_INTERFACE' and not closed['execution_authority_granted'],'original pure provider stock closed interface')
 # Original stock seed test route, exactly as tests/test_hia_module_interface.py.
 # Do not choose another seed or run any fallback if original gate refuses.
 seed,sreceipt=build_seed(out);seed_bytes=seed.read_bytes();gsource=SOURCE.read_bytes();req(sreceipt['seed_only'] and sreceipt['source_sha256'] and CAPACITY==1048576,'original seed and capacity')
 graph,greceipt=compile_stage(out,'interface-graph',seed,gsource,image_format='seed-shared');gb=graph.read_bytes();req(greceipt['produced_sha256']==sha(gb) and greceipt['source_unchanged'] and greceipt['forbidden_compiler_modules_loaded']==[] and greceipt['format']=='seed-shared','actual original seed graph compiler receipt');print('STOCK GRAPH BUILT',len(gb),sha(gb),flush=True)
 native=NativeCoreModuleGraph(gb,sha(gb))
 # Same original graph invocation and contract adapter as the stock test.
 with patch.object(native,'run',wraps=native.run) as run:
  wrapper,adapt=adapt_workspace_interfaces(workspace,native=native,target=TARGET);req(run.call_count==1,'one actual stock graph adaptation')
 req(adapt['contracts_inferred_from_actual_providers'] is True,'actual import contract inferred from graph')
 with patch.object(native,'run',wraps=native.run) as run:
  checked,link=link_module_workspace(wrapper,native=native,target=TARGET);req(run.call_count==1,'one actual graph typed link')
 req(checked.as_dict()['exports']==['work'] and link['status']=='VERIFIED_UNPUBLISHED' and link['claims']['native_graph_resolution_used'] and link['claims']['whole_core_admission_checked'] and link['claims']['declared_module_contracts_checked'] and not link['claims']['fallback_used'] and not link['claims']['execution_authority_granted'],'exact original stock native graph/whole-Core link')
 req(len(link['imports'])==1 and link['imports'][0]['namespace']=='app' and link['imports'][0]['alias']=='use' and link['imports'][0]['provider_namespace']=='lib' and link['imports'][0]['symbol']=='work' and link['imports'][0]['native_function_index']==1 and link['imports'][0]['linked_name']=='f1' and link['graph']['module_order']==[1,0],'exact actual import target')
 with patch.object(native,'run',wraps=native.run) as run:
  old,legacy=legacy_link(workspace,native=native);req(run.call_count==1,'one actual legacy graph')
 req(old.canonical_bytes==checked.canonical_bytes and link['legacy_workspace_sha256']==legacy['workspace_sha256'],'exact typed vs legacy linked Core')
 (out/'typed-workspace.json').write_bytes(canonical(wrapper));(out/'linked-core.json').write_bytes(checked.canonical_bytes)
 # Validate actual original graph input/output identity by same adapter/link
 # and direct stock build APIs (no separate owner or loader installation).
 builds={}
 for kind,suffix in [('object','.o'),('shared','.so')]:
  path=out/('modules'+suffix)
  with patch.object(native,'run',wraps=native.run) as run:
   report=build_module_workspace(wrapper,path,native=native,target=TARGET,kind=kind);req(run.call_count==1,'one actual native graph per stock build')
  data=path.read_bytes();req(report['interfaces']['linked_core_sha256']==checked.sha256==report['native']['core_sha256'] and report['binding']['artifact_sha256']==sha(data) and not report['claims']['backend_refinement_proved'] and not report['claims']['generated_program_executed'] and not report['claims']['MCP_available'],'exact public direct build binding')
  if kind=='object':req(report['native']['toolchain'] is None and emit_program_machine(checked,target=TARGET).object_bytes==data,'exact stock direct machine object; no linker for object')
  builds[kind]=report
 # Independent bounded pure arithmetic observer on the actual shared link,
 # with immutable sealed loaded symbol identity and exact original artifact.
 data=(out/'modules.so').read_bytes();fd,_=_sealed_executable(data);req(os.pread(fd,len(data)+1,0)==data,'exact sealed linked shared')
 lib=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);f=lib.work;f.argtypes=[ctypes.c_uint32];f.restype=ctypes.c_uint32;verify_loaded_symbols(fd,{'work':f})
 rng=random.Random(0x4849414d4f4437);values=[0,1,6,7,40,41,42,0x7fffffff,0x80000000,0xfffffff8,0xfffffff9,0xfffffffe,0xffffffff]+[rng.getrandbits(32) for _ in range(4096)];h=hashlib.sha256();vmh=hashlib.sha256()
 for v in values:
  expected=(v+7)&0xffffffff;actual=f(v);req(actual==expected,'actual pure machine output');h.update(v.to_bytes(4,'little')+actual.to_bytes(4,'little'))
 for v in values[:128]:
  r=execute_program(checked,'work',[v]);req(r['status']=='returned' and r['result']==(v+7)&0xffffffff,'stock VM pure reference');vmh.update(v.to_bytes(4,'little')+r['result'].to_bytes(4,'little'))
 verify_loaded_symbols(fd,{'work':f});req(os.pread(fd,len(data)+1,0)==data and (out/'modules.so').read_bytes()==data,'actual loaded exact bytes unchanged')
 # Original refusal controls; no fallback or publication.
 controls={}
 def reject(label,call,error_type,expected):
  try:call()
  except error_type as e:req(expected in str(e),'unexpected original refusal '+label);return str(e)
  raise ValueError('original gate unexpectedly accepted '+label)
 bad=copy.deepcopy(wrapper);bad['modules'][0]['interface']['imports'][0]['params']=['u64'];never=out/'never-contract.o'
 with patch.object(native,'run',wraps=native.run) as run:
  controls['import_type_mismatch']={'error':reject('contract mismatch',lambda:build_module_workspace(bad,never,native=native,target=TARGET),ModuleInterfaceRejected,'E_HIA_MODULE_CONTRACT'),'native_graph_calls':run.call_count};req(run.call_count==1 and not never.exists(),'original typed import rejection before emit')
 never=out/'never-target.o'
 with patch.object(native,'run',wraps=native.run) as run:
  controls['unsupported_target']={'error':reject('target mismatch',lambda:build_module_workspace(wrapper,never,native=native,target='aarch64-unknown-linux-gnu'),ModuleInterfaceRejected,'E_HIA_MODULE_TARGET'),'native_graph_calls':run.call_count};req(run.call_count==0 and not never.exists(),'original target rejection before graph/emission')
 bad=copy.deepcopy(wrapper);bad['modules'][1]['interface']['exports']=[];never=out/'never-private.o'
 with patch.object(native,'run',wraps=native.run) as run:
  controls['private_provider']={'error':reject('private provider',lambda:build_module_workspace(bad,never,native=native,target=TARGET),CoreModuleRejected,'imported function is private'),'native_graph_calls':run.call_count};req(run.call_count==1 and not never.exists(),'original graph visibility refusal')
 with patch.object(native,'run',wraps=native.run) as run:
  controls['closed_validator_open_import']={'error':reject('closed validator open imports',lambda:validate_module_interface(workspace['modules'][0]['core'],wrapper['modules'][0]['interface']),ModuleInterfaceRejected,'open imports require native workspace linking'),'native_graph_calls':run.call_count};req(run.call_count==0,'closed module gate unchanged')
 _require_source_scope();req(not git('status','--short'),'stock untouched')
 # Sanitize public report recursively by retaining stable output identities,
 # not absolute local filenames, runner paths, or private filesystem metadata.
 def clean(value):
  if isinstance(value,dict):return {k:clean(v) for k,v in value.items() if k not in ('path','produced_image','artifact_path','output','cwd','python','command','commands','toolchain','runner_path')}
  if isinstance(value,list):return [clean(v) for v in value]
  if isinstance(value,str) and ('/workspace/' in value or '/home/' in value or str(out) in value):return '<private-local-path>'
  return value
 public={'status':'ACTUAL_ORIGINAL_STOCK_PURE_TWO_MODULE_IMPORT_LINK_MACHINE_PASS','stock_core':CORE,'stock_tree':TREE,'fixture':'exact stock tests.test_hia_core_module_graph_native.project(increment=7)','source_workspace':workspace,'source_workspace_sha256':digest(workspace),'pure_provider_stock_interface':closed,'actual_typed_workspace':wrapper,'typed_workspace_sha256':digest(wrapper),'stock_seed':pin(seed_bytes),'stock_seed_source_sha256':sreceipt['source_sha256'],'original_graph_source':pin(gsource),'original_graph_image':pin(gb),'original_graph_compiler_receipt':clean(greceipt),'actual_stock_adapter':clean(adapt),'actual_stock_typed_link':clean(link),'actual_stock_legacy_link':clean(legacy),'linked_core':pin(checked.canonical_bytes),'linked_core_document':checked.as_dict(),'builds':clean(builds),'actual_native_calls':len(values),'actual_native_transcript_sha256':h.hexdigest(),'actual_stock_VM_calls':128,'actual_stock_VM_transcript_sha256':vmh.hexdigest(),'original_refusals':controls,'ordinary_installed':False,'execution_authority_granted':False,'scope':'one exact pure u32 two-module original stock functional graph and direct backend test, explicit private seed only; not general selfhost, resource/effect module, owner or installed route'}
 raw=canonical(public);req(b'/workspace/' not in raw and b'/home/' not in raw,'private paths');(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));print('PASS',len(values),128,sha(raw),flush=True)
if __name__=='__main__':main()
