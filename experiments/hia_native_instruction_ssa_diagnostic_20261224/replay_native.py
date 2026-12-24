from pathlib import Path
import os,sys,json,hashlib,copy,collections
from contextlib import ExitStack
from unittest.mock import patch
from tests.test_hia_agent_entry import fixture
from tests.test_hia_cli_native import entry_outcome,environment
from hepta.hia_agent_assembly import render_assembly
from hepta import hia_program as core,hia_source_map as sm,hia_core_admission_native as ca,hia_source_diagnostic_selection_native as ds,hia_source_map_identity_native as si,hia_sha256_native as hs
from native_ssa_v2 import NativeCoreAdmissionSSA2, selected_development_image
build=Path(os.environ['HIA_SSA_NATIVE_BUILD'])
native_manifest=build/'manifest.json'
native_source=build/'core-admission-ssa-v2.hepta'
native_pin='a3069db6b72f45886fcf21ad4b0a008be5a0efe8ebcdb58b95e35ad867a05e2d'
def native_select(path):
    if Path(path)!=native_manifest:
        raise ValueError("unexpected explicit development manifest")
    return selected_development_image(native_manifest,native_source,native_pin)
out=Path(os.environ['HIA_DOT_MULTI_OWNER_OUTPUT']);out.mkdir();root=Path.cwd()
fixed={
'cli':('/tmp/hia24d-current/1844-cli-full-original-pinned3144-sqlite3461/observations/qualified/manifest.json','1b2a4680387d752633cd5db7195c7f0f93b3a83bb90e8309098db04408b37169'),
'core':(str(native_manifest),native_pin),
'diagnostic':(str(root.parent/'hia-source-diagnostic-1822-evidence-v2/manifest.json'),'1e87ef80a73bd3fbcd3fdea9efc18be1c99c27c955b587836f548f62a9a9bd99'),
'identity':(str(root.parent/'hia-source-map-identity-1860-evidence/manifest.json'),'d12626f3945bb8fc6c2842c824f2e9a1dff0b052f49d373337c2fe8bc0ffd06b'),
'sha256':(str(root.parent/'hia-source-map-identity-1860-hash/manifest.json'),'3b307d35f0789cc3fa8e9a2cce07a3a5ff5ec04c6e86608a1ee41ce06f27d30f')}
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for p,h in fixed.values():assert sha(p)==h
doc=fixture();valid=json.dumps(doc).encode();asm=render_assembly(doc)
bad=copy.deepcopy(doc);bad['functions'][0]['blocks'][0]['ops'][1]['args'][1]='missing'
bad_asm=asm.replace('int.add.wrap(x,one)','int.add.wrap(x,missing)')
assert bad_asm!=asm
for name,raw in [('valid.hia',valid),('valid.hepta',asm.encode()),('bad.hia',json.dumps(bad).encode()),('bad.hepta',bad_asm.encode())]:(out/name).write_bytes(raw)
cases=[['verify',str(out/'valid.hia')],['inspect',str(out/'valid.hia')],['check-assembly',str(out/'valid.hepta')],['import-assembly',str(out/'valid.hepta')],['verify',str(out/'bad.hia')],['check-assembly',str(out/'bad.hepta')],['import-assembly',str(out/'bad.hepta')]]
env={'HEPTA_HIA_CORE_ADMISSION_MANIFEST':fixed['core'][0],'HEPTA_HIA_SOURCE_DIAGNOSTIC_SELECTION_MANIFEST':fixed['diagnostic'][0],'HEPTA_HIA_SOURCE_MAP_IDENTITY_MANIFEST':fixed['identity'][0],'HEPTA_HIA_SHA256_MANIFEST':fixed['sha256'][0]}
rows=[]
def forbid(*a,**kw):raise AssertionError('original hosted semantic owner entered under explicit selected route')
for argv in cases:
 with patch.dict(os.environ,environment({'PATH':''}),clear=True):
  ref=entry_outcome(argv)
  cli_only=entry_outcome(argv,Path(fixed['cli'][0]))
 counts=collections.Counter()
 with patch.dict(os.environ,environment({'PATH':'',**env}),clear=True),ExitStack() as stack:
  stack.enter_context(patch.object(ca,'installed_core_admission',native_select))
  for mod,names in ((core,('_primitive_structure','_verify_function','_function_interfaces')),(sm,('_source_name_reference','_source_map_document_reference','_locate_diagnostic_reference')),(hs,('_foreign_sha256',))):
   for name in names:stack.enter_context(patch.object(mod,name,side_effect=forbid))
  for cls,n,name in ((NativeCoreAdmissionSSA2,'admit','core_native_admit'),(ds.NativeDiagnosticSelection,'indices','diagnostic_native_indices'),(si.NativeSourceMapIdentity,'metadata','identity_native_metadata'),(hs.NativeSha256,'digest','sha256_native_digest')):
   fn=getattr(cls,n)
   def counted(self,*a,_fn=fn,_name=name,**kw):counts[_name]+=1;return _fn(self,*a,**kw)
   stack.enter_context(patch.object(cls,n,counted))
  candidate=entry_outcome(argv,Path(fixed['cli'][0]))
 rows.append({'action':argv[0],'input':Path(argv[1]).name,'default_equals_cli_only':ref==cli_only,'reference_equals_multi_owner':ref==candidate,'reference':ref,'cli_only':cli_only,'multi_owner':candidate,'actual_native_calls':dict(counts)})
for p,h in fixed.values():assert sha(p)==h
# No assertion about equals before raw rows are written.
success=all(x['default_equals_cli_only'] and x['reference_equals_multi_owner'] for x in rows)
(out/'report.json').write_text(json.dumps({'schema':'hepta.hia.dot.1888.pure-cli-explicit-multiple-historical-owner-diagnostic.v1','source_commit':'93b90a8ec31ecfa0c1a95a1e2ff2e584f5b00ede','status':'PASS' if success else 'DIFFERENTIAL_FAIL','cases':rows,'prior_immutable_development_manifests':{k:v[1] for k,v in fixed.items()},'current_cold_qualified':False,'candidate_admitted':False,'explicit_test_only_native_loader':True,'default_route_changed':False,'whole_native_delivery_qualified':False},indent=2,sort_keys=True)+'\n')
print('cases',len(rows),'exact',sum(x['reference_equals_multi_owner'] for x in rows),'counts',dict(sum((collections.Counter(x['actual_native_calls']) for x in rows),collections.Counter())))
raise SystemExit(0 if success else 1)
