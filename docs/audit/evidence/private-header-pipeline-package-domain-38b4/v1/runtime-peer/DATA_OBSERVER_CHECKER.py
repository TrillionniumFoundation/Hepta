from pathlib import Path
import ast,difflib,hashlib,json,stat
R=Path('/tmp/hia-private-header-pipeline-package-domain-001')
O=Path('/tmp/runtime-private-header-pipeline1919-001/package-peer-v1')
def pin(b):
 return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
old=(O/'RETAINED_DATA_OBSERVER.py').read_bytes()
new=(R/'observe_data_controls.py').read_bytes()
config_raw=(R/'INPUTS.json').read_bytes()
config=json.loads(config_raw)
edits=json.loads((R/'review/OBSERVER_EDITS.json').read_bytes())
a=old.decode()
for e in edits:
 assert a.count(e['before'])==1, e['before']
 a=a.replace(e['before'],e['after'])
assert a.encode()==new
b=new.decode()
for e in reversed(edits):
 assert b.count(e['after'])==1,e['after']
 b=b.replace(e['after'],e['before'])
assert b.encode()==old
def functions(raw):
 text=raw.decode()
 return {n.name:ast.get_source_segment(text,n).encode() for n in ast.parse(text).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
of,nf=functions(old),functions(new)
assert set(of)==set(nf)
unchanged=[n for n in of if of[n]==nf[n]]
assert set(unchanged)=={'pin','save','stamp','run','read_regular','snapshot'}
start=b' finally:\n  try:\n   after=snapshot(expected)'
stop=b' return 0 if result[\'status\']==\'PASS\' else 1'
tail_old=old[old.index(start):old.index(stop)]
tail_new=new[new.index(start):new.index(stop)]
assert tail_old==tail_new
expected=config['expected_sources']
assert len(expected)==299 and sum(r['bytes'] for r in expected.values())==7759379
actual={p.relative_to(R/'source').as_posix() for p in (R/'source').rglob('*') if not p.is_dir()}
assert actual==set(expected)
rows=[]
for name,row in sorted(expected.items()):
 p=R/'source'/name;s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
 data=p.read_bytes()
 assert {**pin(data),'mode':stat.S_IMODE(s.st_mode)}==row,name
 rows.append({'path':name,**row})
assert config['source_candidate']=='188b63b545d58d63db9e32061e982fd922ded3ed'
assert config['source_tree']=='74bf6f836d1ea6b94f4cef349d5264c8f8bd14ac'
assert config['expected_tests']==5 and config['process_timeout_seconds']==180 and config['cleanup_grace_seconds']==[3,3]
result={
 'schema':'hepta.runtime-peer.private-header-package-data-observer.v1',
 'status':'SOURCE_REVIEW_GO_FOR_ONE_FIVE_DATA_CONTROL_RUN',
 'source_head':config['source_candidate'],'source_tree':config['source_tree'],
 'source_parents':[config['source_base'],config['retained_actual_1918_source_parent']],
 'observer':pin(new),'retained_observer':pin(old),'inputs':pin(config_raw),'edits':pin((R/'review/OBSERVER_EDITS.json').read_bytes()),
 'forward_and_inverse_complete_bytes_equal':True,'literal_edits':len(edits),
 'unchanged_helpers':unchanged,'owner':pin(of['run']),'finally':pin(tail_old),
 'fresh_subset':{'files':len(rows),'bytes':sum(x['bytes'] for x in rows),'local_full_bytes_modes_equal_to_fixed_inputs':True,'all_inputs_match_public_tree':True,'full_tree_files':11463,'full_tree_bytes':714015403},
 'budgets':{'process_seconds':180,'cleanup_grace_seconds':[3,3],'expected_tests':5,'expected_skips':0},
 'checks':[
  'The data-test selector is exactly the five new explicit-profile data methods; no whole-source eight-method result is inferred.',
  'The 11 declared loaded modules are checked by exact physical path, byte count and SHA-256 after the original test run.',
  'The complete 299-file local source subset is pinned before and after; extra, missing, nonregular, linked, wrong-mode or changed files fail.',
  'The INPUTS, observer and interpreter are physically and bytewise reread in the unchanged finalization path.',
  'Original streams and process result are retained on success or failure; original 180+3+3 owner and residual-process checks are unchanged.',
  'The subset and complete Git-tree identities are distinct; no full physical checkout, executed-code attestation, native or installed qualification is claimed.'
 ],
 'project_modules_imported_by_peer':False,'tests_or_product_executed_by_peer':False,
 'data_control_result_pending':True,'native_or_installed_qualification':False,
}
raw=(json.dumps(result,indent=2,sort_keys=True)+'\n').encode()
(O/'DATA_OBSERVER_PEER.json').write_bytes(raw)
print(json.dumps({'report':pin(raw),'owner':result['owner'],'finally':result['finally'],'unchanged_helpers':unchanged,'local_inputs':len(rows),'bytes':sum(x['bytes'] for x in rows)},sort_keys=True))
