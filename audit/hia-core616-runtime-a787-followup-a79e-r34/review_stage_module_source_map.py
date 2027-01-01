import ast, collections, hashlib, json, pathlib, subprocess
ROOT = pathlib.Path(__file__).parent
PACKET = pathlib.Path('/tmp/hia-core616-module-source-map-a79e-r1/FINAL_CANDIDATE_R1.json')
BASE = pathlib.Path('/tmp/hia-core616-root-static-source-r33')
JOINT = pathlib.Path('/tmp/hia-core-next-pair-a79e-r34')
sha = lambda b: hashlib.sha256(b).hexdigest()
blob = lambda b: hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def check(b, p):
    assert p == {'bytes':len(b),'sha256':sha(b),'git_blob':blob(b)}
def funcs(text):
    return {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(text).body
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
raw = PACKET.read_bytes()
assert len(raw)==3873348 and sha(raw)=='dd0bc98e453886a3ecc76d8c01d4c109c8d33aa4f53c07705dee16d896ff903f'
d = json.loads(raw)
assert d['base_commit']=='616daa53ec42f0e155ece0bd0d0af9f102ffdbbc'
assert len(d['files'])==6 and d['old_18_methods_unchanged']
spans = 0; changes = []
for f in d['files']:
    before=f['before_text'].encode(); after=f['after_text'].encode()
    check(before,f['before']);check(after,f['after'])
    assert (BASE/f['path']).read_bytes()==before
    v=before
    for s in f['spans']:
        check(v,s['before']); pos=s['byte_offset']; a=s['before_text'].encode();b=s['after_text'].encode()
        assert v[pos:pos+len(a)]==a
        v=v[:pos]+b+v[pos+len(a):];check(v,s['after']);spans+=1
    assert v==after
    for s in reversed(f['spans']):
        pos=s['byte_offset'];a=s['before_text'].encode();b=s['after_text'].encode()
        assert v[pos:pos+len(b)]==b
        v=v[:pos]+a+v[pos+len(b):];check(v,s['before'])
    assert v==before
    if f['path']=='hepta/cli.py':
        old,new=funcs(f['before_text']),funcs(f['after_text'])
        assert set(new)-set(old)=={'_module_source_map_main'}
        assert [k for k in old if old[k]!=new[k]]==['agent_capabilities','hia_main']
        old_entry=next(n for n in ast.parse(f['before_text']).body if isinstance(n,ast.FunctionDef) and n.name=='hia_main')
        new_entry=next(n for n in ast.parse(f['after_text']).body if isinstance(n,ast.FunctionDef) and n.name=='hia_main')
        assert ast.dump(ast.Module(body=old_entry.body[:2],type_ignores=[]))==ast.dump(ast.Module(body=new_entry.body[:2],type_ignores=[]))
    changes.append({'path':f['path'],'before':f['before'],'after':f['after'],'spans':len(f['spans'])})
assert spans==24
originals={}
for x in d['complete_small_originals']:
    b=x['utf8'].encode();check(b,{k:x[k] for k in ('bytes','sha256','git_blob')});originals[x['path']]=b
assert len(originals)==42
events=[json.loads(x) for x in originals['candidate-controls-r1/TEST_EVENTS.jsonl'].splitlines()]
counts=collections.Counter(x['kind'] for x in events)
assert counts['start']==172 and counts['success']==167 and counts['failure']==4
module=[x for x in events if 'tests.test_hia_module_source_map.' in x.get('id','')]
assert collections.Counter(x['kind'] for x in module)=={'start':35,'success':35,'stop':35}
assert len({x['id'] for x in module})==35
controls=d['candidate_controls']; assert not controls['aggregate_pass_claimed']
assert controls['natural_count']==185 and controls['not_started_count']==13 and controls['unfinished_count']==1
for f in d['files'][:3]:
    p=JOINT/f['path']; assert p.read_bytes()==f['before_text'].encode();p.write_bytes(f['after_text'].encode())
diff=subprocess.run(['git','--no-optional-locks','diff','--check'],cwd=JOINT,check=True,capture_output=True)
status=subprocess.run(['git','--no-optional-locks','status','--porcelain'],cwd=JOINT,check=True,capture_output=True,text=True).stdout
report={'schema':'hepta.audit.module-source-map.candidate-root.v1','packet_sha256':sha(raw),
 'base_commit':d['base_commit'],'files':changes,'forward_inverse_spans':spans,'complete_small_originals':42,
 'local_profile':d['local_profile'],'natural_events':dict(counts),'module_natural_methods':35,
 'module_methods_success_within_failed_185_gate':True,'aggregate_185_gate_passed':False,
 'official_author_commands':d['official_authors'],'root_staged_source_leaves':3,'copied_derived_leaves':0,
 'joint_diff_check_passed':True,'joint_git_status':status,'project_execution_by_this_review':0,
 'product_ref_mutations':0}
p=ROOT/'module-source-map-candidate-root-review.json';p.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'review':str(p),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes()),'staged_source':3,'status':status}))
