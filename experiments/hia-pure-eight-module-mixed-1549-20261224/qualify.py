"""Original stock pure u32/u64 eight-module functional graph/contract/direct machine route.
No alternative build, resource/loan semantics in user modules, or installed owner."""
import argparse,copy,ctypes,gzip,hashlib,json,os,random,shutil,struct,subprocess,sys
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
 from hepta.hia_core_module_graph_native import SOURCE,NativeCoreModuleGraph,link_workspace as legacy_link,CoreModuleRejected,encode_workspace,WORKSPACE_SCHEMA,RESULT,NONE
 from hepta.hia_module_interface import TARGET,ModuleInterfaceRejected
 from hepta.hia_program_runtime import execute_program
 from hepta.hia_program_selfhost import _sealed_executable
 from hepta.native_mapping_identity import verify_loaded_symbols
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_native import emit_program_machine
 from tools.qualify_hia_selfhost import build_seed,compile_stage,CAPACITY
 from tools.check_hia_agent_schema_sources import _require_source_scope
 from tests.test_hia_program import b,c,f,i,m,ret
 _require_source_scope();out.mkdir(mode=0o700)
 # Eight modules, mixed primitive signature but no resource/effect/loan.
 # app.mix calls app.work32 forward and a64.mix64(u32,u64)->u64.
 def fn(name,typ,ops,result,params=None):
  params=params or [('a',typ)]
  return f(name,params,[typ],[],[b('entry',params,ops,ret(result))])
 def call(alias,out,typ,*args):return i('call',list(args) or ['a'],[(out,typ)],function=alias)
 def add(out,x,y,typ):return i('int.add.wrap',[x,y],[(out,typ)])
 def sub(out,x,y,typ):return i('int.sub.wrap',[x,y],[(out,typ)])
 def cast(out,x):return i('int.cast',[x],[(out,'u64')],mode='wrap')
 def module(name,functions,exports,imports):
  core=m(*functions);core['module']=name;core['schema']='hepta.hia.program.v8'
  return {'core':core,'exports':exports,'imports':[{'alias':a,'module':n,'symbol':s} for a,n,s in imports]}
 U='u32';V='u64'
 workspace={'schema':WORKSPACE_SCHEMA,'entry':'app','modules':[
  module('app',[fn('mix',V,[call('work32','small',U,'a'),call('mix64','x',V,'small','b'),call('join64','y',V,'b'),add('r','x','y',V)],'r',[('a',U),('b',V)]),
                fn('work32',U,[call('scale32','x',U),call('adjust32','y',U),add('r','x','y',U)],'r'),
                fn('work64',V,[call('scale64','x',V),call('join64','y',V),add('r','x','y',V)],'r')],
        ['mix','work32','work64'],[('scale32','a32','scale32'),('adjust32','b32','adjust32'),('scale64','a64','scale64'),('join64','c64','join64'),('mix64','a64','mix64')]),
  module('a32',[fn('scale32',U,[call('base','x',U),call('plus3','r',U,'x')],'r'),
                 fn('plus3',U,[c('v',U,3),add('r','a','v',U)],'r')],['scale32'],[('base','l32','twice')]),
  module('b32',[fn('adjust32',U,[call('bias','x',U),call('scale','y',U),add('r','x','y',U)],'r')],['adjust32'],[('bias','l32','bias'),('scale','a32','scale32')]),
  module('l32',[fn('twice',U,[add('r','a','a',U)],'r'),fn('bias',U,[c('v',U,5),add('r','a','v',U)],'r')],['twice','bias'],[]),
  module('a64',[fn('scale64',V,[call('base','x',V),call('plus7','r',V,'x')],'r'),
                 fn('mix64',V,[cast('wide','a'),call('scale64','x',V,'b'),add('r','wide','x',V)],'r',[('a',U),('b',V)]),
                 fn('plus7',V,[c('v',V,7),add('r','a','v',V)],'r')],['scale64','mix64'],[('base','l64','twice')]),
  module('b64',[fn('adjust64',V,[call('bias','x',V),call('scale','y',V),add('r','x','y',V)],'r')],['adjust64'],[('bias','l64','bias'),('scale','a64','scale64')]),
  module('c64',[fn('join64',V,[call('adjust','x',V),call('twice','y',V),sub('r','x','y',V)],'r')],['join64'],[('adjust','b64','adjust64'),('twice','l64','twice')]),
  module('l64',[fn('twice',V,[add('r','a','a',V)],'r'),fn('bias',V,[c('v',V,11),add('r','a','v',V)],'r')],['twice','bias'],[])]}
 for mod in workspace['modules']:
  for f in mod['core']['functions']:
   req(f['effects']==[] and f['returns'] in ([U],[V]) and all(p['type'] in (U,V) for p in f['params']),'pure source fixture')
   req(all(op['op'] in ('const','int.add.wrap','int.sub.wrap','int.cast','call') for b in f['blocks'] for op in b['ops']),'pure source operations')
 (out/'original-workspace.json').write_bytes(canonical(workspace))
 closed=[]
 for mi in (3,7):
  provider=workspace['modules'][mi]['core'];signature=describe_module_interface(provider,exports=['twice','bias'],targets=[TARGET]);r=validate_module_interface(provider,signature);req(r['status']=='VERIFIED_INTERFACE' and not r['execution_authority_granted'],'original pure leaf stock closed interface');closed.append(r)
 # Original stock seed test route, exactly as tests/test_hia_module_interface.py.
 # Do not choose another seed or run any fallback if original gate refuses.
 seed,sreceipt=build_seed(out);seed_bytes=seed.read_bytes();gsource=SOURCE.read_bytes();req(sreceipt['seed_only'] and sreceipt['source_sha256'] and CAPACITY==1048576,'original seed and capacity')
 graph,greceipt=compile_stage(out,'interface-graph',seed,gsource,image_format='seed-shared');gb=graph.read_bytes();req(greceipt['produced_sha256']==sha(gb) and greceipt['source_unchanged'] and greceipt['forbidden_compiler_modules_loaded']==[] and greceipt['format']=='seed-shared','actual original seed graph compiler receipt');print('STOCK GRAPH BUILT',len(gb),sha(gb),flush=True)
 native=NativeCoreModuleGraph(gb,sha(gb))
 # Independent complete result reference slots, no host graph resolution.
 packet,*_=encode_workspace(workspace);graph_bytes=native.run(packet)
 header=struct.unpack_from('<8Q',graph_bytes);req(header==(RESULT,8,15,13,18,13,0,0),'original result header')
 vals=struct.unpack_from('<52Q',graph_bytes,64)
 order=list(vals[:8]);req(sorted(order)==list(range(8)) and all(order.index(provider)<order.index(consumer) for consumer,provider in [(0,1),(0,2),(0,4),(0,6),(1,3),(2,3),(2,1),(4,7),(5,7),(5,4),(6,5),(6,7)]),'actual native topological provider order')
 req(vals[8:21]==(3,5,8,12,9,6,7,3,13,14,8,11,13) and vals[21:39]==(1,9,12,3,5,8,12,6,4,7,3,13,10,8,14,8,11,13) and vals[39:]==(0,1,2)+((NONE,)*10),'exact independent import/call/export reference indexes')
 (out/'graph-input.bin').write_bytes(packet);(out/'graph-result.bin').write_bytes(graph_bytes)
 # Same original graph invocation and contract adapter as the stock test.
 with patch.object(native,'run',wraps=native.run) as run:
  wrapper,adapt=adapt_workspace_interfaces(workspace,native=native,target=TARGET);req(run.call_count==1,'one actual stock graph adaptation')
 req(adapt['contracts_inferred_from_actual_providers'] is True,'actual import contract inferred from graph')
 # Independently prescribed logical primitive signature by provider.
 def sig(n,s):
  params=[U,V] if (n,s) in [('a64','mix64'),('app','mix')] else [U if n in ('a32','b32','l32') or (n,s)==('app','work32') else V]
  return {'params':params,'results':[U if params==[U] else V],'effects':[],'return_loans':[None]}
 for original,typed in zip(workspace['modules'],wrapper['modules']):
  iface=typed['interface'];ns=original['core']['module']
  req(iface['namespace']==ns and iface['targets']==[TARGET],'exact module target')
  req(iface['imports']==[{'alias':r['alias'],'namespace':r['module'],'symbol':r['symbol'],**sig(r['module'],r['symbol'])} for r in original['imports']],'independent exact required import signatures')
  req(iface['exports']==[{'symbol':n,**sig(ns,n)} for n in original['exports']],'independent exact required export signatures')
 with patch.object(native,'run',wraps=native.run) as run:
  checked,link=link_module_workspace(wrapper,native=native,target=TARGET,include_provenance=True);req(run.call_count==1,'one actual graph typed link')
 req(set(checked.as_dict()['exports'])=={'mix','work32','work64'} and link['status']=='VERIFIED_UNPUBLISHED' and link['claims']['native_graph_resolution_used'] and link['claims']['whole_core_admission_checked'] and link['claims']['declared_module_contracts_checked'] and not link['claims']['fallback_used'] and not link['claims']['execution_authority_granted'],'exact original stock native graph/whole-Core link')
 expected_refs=[('app','scale32','a32','scale32',3),('app','adjust32','b32','adjust32',5),('app','scale64','a64','scale64',8),('app','join64','c64','join64',12),('app','mix64','a64','mix64',9),('a32','base','l32','twice',6),('b32','bias','l32','bias',7),('b32','scale','a32','scale32',3),('a64','base','l64','twice',13),('b64','bias','l64','bias',14),('b64','scale','a64','scale64',8),('c64','adjust','b64','adjust64',11),('c64','twice','l64','twice',13)]
 expected_imports=[{'namespace':n,'alias':a,'provider_namespace':pn,'symbol':s,'native_function_index':i,'linked_name':'f'+str(i),'signature_sha256':digest(sig(pn,s))} for n,a,pn,s,i in expected_refs]
 req(link['imports']==expected_imports and link['graph']['module_order']==order,'exact actual mixed-width import targets and signatures')
 origin=link['structural_origin'];req(origin['workspace_input_sha256']==link['workspace_input_sha256'] and origin['native_graph_input_sha256']==sha(packet) and origin['native_graph_result_sha256']==sha(graph_bytes) and len(origin['calls'])==18,'eighteen actual source-to-Core call origins')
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
 lib=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW)
 funcs={name:getattr(lib,name) for name in ('mix','work32','work64')}
 funcs['mix'].argtypes=[ctypes.c_uint32,ctypes.c_uint64];funcs['mix'].restype=ctypes.c_uint64
 funcs['work32'].argtypes=[ctypes.c_uint32];funcs['work32'].restype=ctypes.c_uint32
 funcs['work64'].argtypes=[ctypes.c_uint64];funcs['work64'].restype=ctypes.c_uint64
 verify_loaded_symbols(fd,funcs)
 rng=random.Random(0x4849414d49584544);M=(1<<32)-1;N=(1<<64)-1
 edges32=[0,1,3,5,7,40,41,42,0x7fffffff,0x80000000,0xfffffff8,0xfffffff9,0xfffffffe,M]
 edges64=[0,1,3,5,7,40,41,42,0xffffffff,0x100000000,0x7fffffffffffffff,0x8000000000000000,0xfffffffffffffff8,N]
 pairs=[(a,b) for a in edges32 for b in edges64]+[(rng.getrandbits(32),rng.getrandbits(64)) for _ in range(4096)];h=hashlib.sha256();vmh=hashlib.sha256()
 for name in ('mix','work32','work64'):
  for j,(a,b) in enumerate(pairs):
   if name=='mix':args=[a,b];expected=(((5*a+11)&M)+3*b+25)&N
   elif name=='work32':args=[a];expected=(5*a+11)&M
   else:args=[b];expected=(3*b+25)&N
   actual=funcs[name](*args);req(actual==expected,'actual pure machine output '+name);h.update(name.encode()+a.to_bytes(4,'little')+b.to_bytes(8,'little')+actual.to_bytes(8,'little'))
   if j<128:
    rr=execute_program(checked,name,args);req(rr['status']=='returned' and rr['result']==expected,'stock VM pure reference '+name);vmh.update(name.encode()+a.to_bytes(4,'little')+b.to_bytes(8,'little')+rr['result'].to_bytes(8,'little'))
 verify_loaded_symbols(fd,funcs);req(os.pread(fd,len(data)+1,0)==data and (out/'modules.so').read_bytes()==data,'actual loaded exact bytes unchanged')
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
 bad=copy.deepcopy(workspace);bad['modules'][7]['imports']=[{'alias':'back','module':'app','symbol':'mix'}]
 with patch.object(native,'run',wraps=native.run) as run:
  controls['cycle']={'error':reject('cycle',lambda:legacy_link(bad,native=native),CoreModuleRejected,'cycle'),'native_graph_calls':run.call_count};req(run.call_count==1,'original cyclic graph refusal')
 bad=copy.deepcopy(workspace);bad['modules'][2]['core']['functions'][0]['blocks'][0]['ops'][0]['attrs']['function']='missing'
 with patch.object(native,'run',wraps=native.run) as run:
  controls['unresolved_call']={'error':reject('unresolved call',lambda:legacy_link(bad,native=native),CoreModuleRejected,'unresolved call'),'native_graph_calls':run.call_count};req(run.call_count==1,'original unresolved call refusal')
 _require_source_scope();req(not git('status','--short'),'stock untouched')
 # Sanitize public report recursively by retaining stable output identities,
 # not absolute local filenames, runner paths, or private filesystem metadata.
 def clean(value):
  if isinstance(value,dict):return {k:clean(v) for k,v in value.items() if k not in ('path','produced_image','artifact_path','output','cwd','python','command','commands','toolchain','runner_path')}
  if isinstance(value,list):return [clean(v) for v in value]
  if isinstance(value,str) and ('/workspace/' in value or '/home/' in value or str(out) in value):return '<private-local-path>'
  return value
 public={'status':'ACTUAL_ORIGINAL_STOCK_PURE_EIGHT_MODULE_MIXED_LINK_MACHINE_PASS','stock_core':CORE,'stock_tree':TREE,'fixture':'independent eight-module mixed-width DAG in original stock workspace schema','source_workspace':workspace,'source_workspace_sha256':digest(workspace),'pure_provider_stock_interface':closed,'actual_typed_workspace':wrapper,'typed_workspace_sha256':digest(wrapper),'stock_seed':pin(seed_bytes),'stock_seed_source_sha256':sreceipt['source_sha256'],'original_graph_source':pin(gsource),'original_graph_image':pin(gb),'original_graph_compiler_receipt':clean(greceipt),'actual_stock_adapter':clean(adapt),'actual_stock_typed_link':clean(link),'actual_stock_legacy_link':clean(legacy),'graph_packet':pin(packet),'graph_result':pin(graph_bytes),'linked_core':pin(checked.canonical_bytes),'linked_core_document':checked.as_dict(),'builds':clean(builds),'actual_native_calls':3*len(pairs),'actual_native_transcript_sha256':h.hexdigest(),'actual_stock_VM_calls':384,'actual_stock_VM_transcript_sha256':vmh.hexdigest(),'original_refusals':controls,'ordinary_installed':False,'execution_authority_granted':False,'scope':'one exact pure u32/u64 eight-module original stock functional graph and direct backend test, explicit private seed only; not general selfhost, resource/effect module, owner or installed route'}
 raw=canonical(public);req(b'/workspace/' not in raw and b'/home/' not in raw,'private paths');(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));print('PASS',3*len(pairs),384,sha(raw),flush=True)
if __name__=='__main__':main()
