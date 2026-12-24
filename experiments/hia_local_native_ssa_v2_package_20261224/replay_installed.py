from pathlib import Path
import os,sys,json,hashlib,copy,collections
from contextlib import ExitStack
from unittest.mock import patch
installed=Path(os.environ['HIA_SSA_INSTALLED'])
sys.path.insert(0,str(installed))
import hepta,types
assert Path(hepta.__file__).is_relative_to(installed) and sys.flags.isolated and sys.flags.no_site
assert os.environ['PATH']==''
fixture_root=Path(os.environ['HIA_SSA_FIXTURES'])
tests=types.ModuleType('tests');tests.__path__=[str(fixture_root/'tests')];sys.modules['tests']=tests
from hepta.hia_core_ssa_diagnostic_v2 import run_local_pure_cli, NativeCoreAdmissionSSA2
from tests.test_hia_agent_entry import fixture
from tests.test_hia_cli_native import entry_outcome,environment
from hepta.hia_agent_assembly import render_assembly
from hepta import hia_program as core,hia_agent_assembly as asm,hia_core_admission_native as ca,hia_assembly_core_native as ac,hia_assembly_renderer_native as ar,hia_native_helpers as helpers,hia_sha256_native as hs
from hepta.hia_cli_native import installed_cli
out=Path(os.environ['HIA_DOT_MULTI_OWNER_OUTPUT']);out.mkdir();root=fixture_root
fixed={
'cli':('/tmp/hia24d-current/1844-cli-full-original-pinned3144-sqlite3461/observations/qualified/manifest.json','1b2a4680387d752633cd5db7195c7f0f93b3a83bb90e8309098db04408b37169'),
'core':('/tmp/hia-core-ssa-1888/native-exp/build/manifest.json','a3069db6b72f45886fcf21ad4b0a008be5a0efe8ebcdb58b95e35ad867a05e2d'),
'parser':('/tmp/hia1888-historical-assembly-parser/manifest.json','5b7481c24a0ebdbbb17d8f33fcd5bd31d1e5a093a444cb7225fd10ca942933f3'),
'renderer':('/tmp/hia1888-historical-assembly-renderer/manifest.json','15ff791a65268dbf6baa9ba3aacaa65c1db6e09a617fea344c05a6c3b7a96df9'),
'sha256':(str(root.parent/'hia-source-map-identity-1860-hash/manifest.json'),'3b307d35f0789cc3fa8e9a2cce07a3a5ff5ec04c6e86608a1ee41ce06f27d30f')}
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for p,h in fixed.values():assert sha(p)==h
selector={'parser':ac.SELECTOR,'renderer':ar.SELECTOR,'sha256':'HEPTA_HIA_SHA256_MANIFEST'}
bundle=out/'bundle.json';bundle.write_text(json.dumps({'schema':helpers.SCHEMA,'target':helpers.TARGET,'abi':helpers.ABI,'helpers':[{'selector':selector[k],'manifest_path':fixed[k][0],'manifest_sha256':fixed[k][1]} for k in selector]},sort_keys=True)+'\n')
bundle_sha=sha(bundle)
doc=fixture();valid=json.dumps(doc).encode();assembly=render_assembly(doc)
bad=copy.deepcopy(doc);bad['functions'][0]['blocks'][0]['ops'][1]['args'][1]='missing'
bad_asm=assembly.replace('int.add.wrap(x,one)','int.add.wrap(x,missing)')
assert bad_asm!=assembly
for name,raw in [('valid.hia',valid),('valid.hepta',assembly.encode()),('bad.hia',json.dumps(bad).encode()),('bad.hepta',bad_asm.encode())]:(out/name).write_bytes(raw)
cases=[['verify','valid.hia'],['inspect','valid.hia'],['check-assembly','valid.hepta'],['import-assembly','valid.hepta'],['render-assembly','valid.hia'],['verify','bad.hia'],['check-assembly','bad.hepta'],['import-assembly','bad.hepta'],['render-assembly','bad.hia']]
rows=[]
def forbid(*a,**kw):raise AssertionError('original hosted semantic owner entered under explicit selected route')
for action,name in cases:
 argv=[action,str(out/name)]
 with patch.dict(os.environ,environment({'PATH':''}),clear=True):
  ref=entry_outcome(argv)
  cli_only=entry_outcome(argv, owner=installed_cli(fixed['cli'][0]))
 counts=collections.Counter()
 with patch.dict(os.environ,environment({'PATH':''}),clear=True),ExitStack() as stack:
  for mod,names in ((core,('_primitive_structure','_verify_function','_function_interfaces')),(asm,('_parse_assembly_document','_render_assembly_document'))):
   for attr in names:stack.enter_context(patch.object(mod,attr,side_effect=forbid))
  for cls,attr,label in ((NativeCoreAdmissionSSA2,'admit','core_admit'),(ac.NativeAssemblyCoreFrontend,'render_with_positions','parser_positions'),(ar.NativeAssemblyRenderer,'render','renderer'),(hs.NativeSha256,'digest','sha256')):
   fn=getattr(cls,attr)
   def counted(self,*a,_fn=fn,_label=label,**kw):counts[_label]+=1;return _fn(self,*a,**kw)
   stack.enter_context(patch.object(cls,attr,counted))
  import io
  from contextlib import redirect_stdout,redirect_stderr
  output,errors=io.StringIO(),io.StringIO()
  with redirect_stdout(output),redirect_stderr(errors):
   try:answer=('return',run_local_pure_cli(argv,cli_manifest=fixed['cli'][0],cli_sha256=fixed['cli'][1],helper_bundle=str(bundle),helper_sha256=bundle_sha,core_manifest=fixed['core'][0],core_sha256=fixed['core'][1]))
   except SystemExit as error:answer=('exit',error.code)
   except BaseException as error:answer=('error',type(error).__name__,str(error))
  candidate=(answer,output.getvalue(),errors.getvalue())
 rows.append({'action':action,'input':name,'reference_equals_cli_only':ref==cli_only,'reference_equals_pinned':ref==candidate,'reference':ref,'cli_only':cli_only,'candidate':candidate,'actual_native_calls':dict(counts)})
for p,h in fixed.values():assert sha(p)==h
assert sha(bundle)==bundle_sha
# The two standalone developer selectors are not registered helper contracts.
# Preserve evidence of refusal at the actual original binding before execution;
# never inject an unpinned selector into a live helper scope.
controls=[]
for env_name,pin in [('HEPTA_HIA_SOURCE_DIAGNOSTIC_SELECTION_MANIFEST','/workspace/scratch/686d2b155c4e/hia-source-diagnostic-1822-evidence-v2/manifest.json'),('HEPTA_HIA_SOURCE_MAP_IDENTITY_MANIFEST','/workspace/scratch/686d2b155c4e/hia-source-map-identity-1860-evidence/manifest.json')]:
 record=json.loads(bundle.read_text());record['helpers'].append({'selector':env_name,'manifest_path':pin,'manifest_sha256':sha(pin)})
 control=out/(env_name+'.json');control.write_text(json.dumps(record,sort_keys=True)+'\n')
 with patch.dict(os.environ,environment({'PATH':''}),clear=True):
  try:
   with helpers.native_helpers_scope(str(control),sha(control)):raise AssertionError('unknown helper unexpectedly selected')
  except ValueError as e:controls.append({'selector':env_name,'refused':True,'message':str(e),'bundle_sha256':sha(control)})
  else:raise AssertionError('unknown helper did not refuse')
with patch.dict(os.environ,environment({'PATH':''}),clear=True):
 for label,args,core_path,core_pin in [
  ('unallowed-action',['run','valid.hia'],*fixed['core']),
  ('unallowed-output',['render-assembly','valid.hia','--output','new.hepta'],*fixed['core']),
  ('option-input',['verify','--help'],*fixed['core']),
  ('old-v1-manifest',['verify',str(out/'valid.hia')],'/tmp/hia-core-admission-1888/old-build1844/manifest.json','a2548a173a6f747404e1236f5dc9ae8235282fe7e3b17de40a9567f29010f4a9'),
  ('wrong-v2-pin',['verify',str(out/'valid.hia')],fixed['core'][0],'0'*64)]:
  try:run_local_pure_cli(args,cli_manifest=fixed['cli'][0],cli_sha256=fixed['cli'][1],helper_bundle=str(bundle),helper_sha256=bundle_sha,core_manifest=core_path,core_sha256=core_pin)
  except ValueError as exc:controls.append({'selector':label,'refused':True,'message':str(exc)})
  else:raise AssertionError(label)
 # Distinct local wrapper must not accept other bundles or join existing scope.
 for label,mutate in (
   ('extra-core-v1',lambda d:d['helpers'].append({'selector':ca.SELECTOR,'manifest_path':'/tmp/hia-core-admission-1888/old-build1844/manifest.json','manifest_sha256':'a2548a173a6f747404e1236f5dc9ae8235282fe7e3b17de40a9567f29010f4a9'})),
   ('duplicate-role',lambda d:d['helpers'].__setitem__(1,d['helpers'][0])),
   ('unsupported-bundle-schema',lambda d:d.__setitem__('schema','hepta.hia.native-helpers.v4'))):
  bad_record=json.loads(bundle.read_text());mutate(bad_record)
  bad_bundle=out/(label+'.json');bad_bundle.write_text(json.dumps(bad_record))
  with patch.object(NativeCoreAdmissionSSA2,'__init__',side_effect=forbid):
   try:run_local_pure_cli(['verify',str(out/'valid.hia')],cli_manifest=fixed['cli'][0],cli_sha256=fixed['cli'][1],helper_bundle=str(bad_bundle),helper_sha256=sha(bad_bundle),core_manifest=fixed['core'][0],core_sha256=fixed['core'][1])
   except ValueError as exc:controls.append({'selector':label,'refused':True,'message':str(exc)})
   else:raise AssertionError(label)
 with helpers.native_helpers_scope():
  with patch.object(NativeCoreAdmissionSSA2,'__init__',side_effect=forbid):
   try:run_local_pure_cli(['verify',str(out/'valid.hia')],cli_manifest=fixed['cli'][0],cli_sha256=fixed['cli'][1],helper_bundle=str(bundle),helper_sha256=bundle_sha,core_manifest=fixed['core'][0],core_sha256=fixed['core'][1])
   except ValueError as exc:controls.append({'selector':'existing-helper-scope','refused':True,'message':str(exc)})
   else:raise AssertionError('existing-helper-scope')
 assert not helpers.native_helpers_scope_active() and ca._LOCAL_PURE_SSA_V2.get() is None
assert not any(name=='tools' or name.startswith('tools.') for name in sys.modules)
for name,module in sys.modules.items():
 if name=='hepta' or name.startswith('hepta.'):
  file=getattr(module,'__file__',None)
  if file:assert Path(file).is_relative_to(installed),(name,file)
success=all(x['reference_equals_cli_only'] and x['reference_equals_pinned'] for x in rows)
(out/'report.json').write_text(json.dumps({'schema':'hepta.hia.dot.1888.pure-cli-pinned-assembly-historical-owner.v1','source_commit':'93b90a8ec31ecfa0c1a95a1e2ff2e584f5b00ede','status':'PASS' if success else 'DIFFERENTIAL_FAIL','cases':rows,'prior_immutable_development_manifests':{k:v[1] for k,v in fixed.items()},'actual_pinned_bundle_sha256':bundle_sha,'unregistered_bundle_controls':controls,'current_cold_qualified':False,'default_route_changed':False,'actual_isolated_installed_package':True,'tools_module_imported':False},indent=2,sort_keys=True)+'\n')
print('cases',len(rows),'exact',sum(x['reference_equals_pinned'] for x in rows),'counts',dict(sum((collections.Counter(x['actual_native_calls']) for x in rows),collections.Counter())),'unregistered controls',len(controls))
raise SystemExit(0 if success else 1)
