"""Source-only transformation of the original observer; never invokes a product."""
from pathlib import Path
import ast,difflib,hashlib,json,pprint
ROOT=Path(__file__).resolve().parent
old=(ROOT/'retained/observe_native_prepare.py').read_text()
source=old
cfg=json.loads((ROOT/'CONFIG.json').read_bytes())
def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def assign(name,value):
 global source
 tree=ast.parse(source)
 node=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets))
 oldpart=ast.get_source_segment(source,node)
 assert source.count(oldpart)==1
 source=source.replace(oldpart,name+' = '+pprint.pformat(value,sort_dicts=False,width=110),1)
def replace(a,b):
 global source
 assert source.count(a)==1,(a,source.count(a))
 source=source.replace(a,b,1)
for name in ('HEAD','TREE','SOURCE_COUNT','SOURCE_BYTES','NATIVE_AUTHORITY_COUNT','NATIVE_AUTHORITY_PIN','RUNNER_BRANCH'):
 assign(name,cfg[name])
assign('RUNNER_FILES',('.github/workflows/hia-current-core-native-prepare.yml','observe_native_prepare.py'))
replace("SUPPLIER = OUT / 'inputs'","RESTORED = Path('/home/runner/work/_temp/hia-authority-entry-fresh-preseed-normal-49740569038-1/evidence')\nSUPPLIER = RESTORED / 'inputs'")
replace("PRESEED = OUT / 'fresh-preseed'","PRESEED = RESTORED / 'fresh-preseed'\nPRESEED_HEAD = '1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0'\nCORE_COMPONENT_PROFILE = 'current-budgeted-core-components-v1'\nRETAINED_ARTIFACT = "+pprint.pformat(cfg['RETAINED_ARTIFACT'],sort_dicts=False,width=110))
replace('if OUT.exists() or TMP.exists():','if OUT.exists() or TMP.exists() or RESTORED.exists():')
replace('SUPPLIER.mkdir(mode=0o700)\n','')
replace("env.pop('HIA_ARTIFACT_TOKEN', None)","env.pop('HIA_ARTIFACT_TOKEN', None)\nenv.pop('GITHUB_TOKEN', None)\nenv.pop('GH_TOKEN', None)")
replace("'schema': 'hepta.audit.fresh-preseed-normal-preparation-actions.v1'","'schema': 'hepta.audit.current-core-retained-preseed-normal.v1'")
replace("'native_preparation_attempted': False, 'prior_preseed_execution_reused': False,","'native_preparation_attempted': False, 'prior_preseed_execution_reused': False,\n    'core_component_profile': CORE_COMPONENT_PROFILE, 'old_physical_identity_reused': False,")
start=source.index('if any(value is None for value in (HEAD')
end=source.index('if OUT.exists()',start)
source=source[:start]+source[end:]
main=source.index('\ntry:\n    setup_runner()')
start=source.index("    controlled = read_source_control()",main)
end=source.index("    report['native_preparation_attempted'] = True",start)
part=source[start:end]
state=part[part.index("    report['state_before']"):part.index('    actual =')]
auth=part[part.index("    authority_raw ="):part.index("    report['preseed_source_physical_before']")]
source=source[:start]+state+auth+"""    restore_preseed()
    fresh_seed = validate_retained_preseed()
    report['prior_preseed_execution_reused'] = True
    report['preseed_readback_not_a_new_qualification'] = True
"""+source[end:]
start=source.index("    require(type(BOUND_INPUTS['root_transport'])",main)
end=source.index("    runner_before = runner_snapshot",start)
source=source[:start]+source[end:]
replace("require(len(starts) == 2 and all(","require(len(starts) == 1 and all(")
replace("'the two original 600+3+3 process owner blocks differ'","'the original 600+3+3 preparation owner differs'")
replace("report['original_preseed_and_preparation_owner']","report['original_preparation_owner']")
replace("def validate_fresh_preseed():","def validate_retained_preseed():")
replace("owner_derivation['helper_source_head'] == HEAD","owner_derivation['helper_source_head'] == PRESEED_HEAD")
replace("report['fresh_preseed'] =","report['retained_preseed'] =")
replace("'whole_cold_qualified': False, 'prior_execution_reused': False","'whole_cold_qualified': False, 'prior_execution_reused': True, 'original_source_head': PRESEED_HEAD")
replace("report['fresh_preseed_passed'] = True","report['retained_preseed_original_pass_verified'] = True")
replace("'tools.hia_native_cold_prepare'","'tools.hia_current_core_native_prepare'")
replace("'--reference-vm-profile', REFERENCE_VM_PROFILE]","'--reference-vm-profile', REFERENCE_VM_PROFILE,\n        '--core-components-profile', CORE_COMPONENT_PROFILE]")
replace("    assert body['reference_vm_profile'] == REFERENCE_VM_PROFILE\n","    assert body['reference_vm_profile'] == REFERENCE_VM_PROFILE\n    assert body['core_component_profile'] == CORE_COMPONENT_PROFILE\n")
# Remove four former entry paths entirely; the fresh-preseed execution path is absent.
remove={'read_source_control','project_original_roots','run_fresh_preseed','download_bound_zip'}
tree=ast.parse(source)
for node in reversed(tree.body):
 if isinstance(node,ast.FunctionDef) and node.name in remove:
  part=ast.get_source_segment(source,node);assert source.count(part)==1;source=source.replace(part,'',1)
marker='\ntry:\n    setup_runner()'
replace(marker,'\n'+(ROOT/'restore_function.py.txt').read_text()+marker)
replace(old.split('"""',2)[1],"""Observe normal current-Core preparation using the original same-input preseed.

Only the normal prepare entry executes. Historical 61 calls are never repeated.
The complete original artifact is restored with original receipt bytes and paths,
then given new physical observations. Prior physical identity and cold/release/
installation qualification are not transferred.
""")
obsolete={'SOURCE_CONTROL_TEST_COUNT','ROOT_RECEIPT_PIN','SOURCE_CONTROL_HEAD','SOURCE_CONTROL_TREE','SOURCE_CONTROL_RUN','SOURCE_CONTROL_JOB','SOURCE_CONTROL_FILES','SOURCE_TEST_SELECTORS','BOUND_INPUTS'}
parsed=ast.parse(source)
assert not any(isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load) and n.id in obsolete for n in ast.walk(parsed))
for node in reversed(parsed.body):
 if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id in obsolete for t in node.targets):
  part=ast.get_source_segment(source,node);assert source.count(part)==1;source=source.replace(part,'',1)
out=ROOT/'runner';out.mkdir(exist_ok=True)
(out/'observe_native_prepare.py').write_text(source)
(ROOT/'SOURCE.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True),source.splitlines(True),fromfile='original/observe_native_prepare.py',tofile='candidate/observe_native_prepare.py')))
print(json.dumps(pin(source.encode())))
