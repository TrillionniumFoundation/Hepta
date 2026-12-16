"""Bind the retained three-stage package observer by exact literal changes."""
from pathlib import Path
import ast,difflib,hashlib,json,subprocess
ROOT=Path(__file__).resolve().parent
OLD=Path('/tmp/hia-current-core-pipeline-package-normal-001/observer/observe_normal.py')
OUT=ROOT/'observer-v2'
def pin(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def save(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
def functions(b):
 lines=b.splitlines(keepends=True)
 return {n.name:b''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(b).body if isinstance(n,ast.FunctionDef)}
OUT.mkdir(exist_ok=False)
old=OLD.read_bytes();assert pin(old)['git_blob']=='1f9e78e9baae6ad2a45336e907fb29d3f8b5e0bb'
preflight=json.loads((ROOT/'input-recovery-001/SOURCE_PREFLIGHT.json').read_bytes())
recovery=json.loads((ROOT/'input-recovery-001/RECOVERY.json').read_bytes())
assert preflight['status']=='FIXED_INPUT_COMPLETE_READ_PASS' and recovery['status']=='FIXED_SOURCE_GIT_RECOVERED'
index=(ROOT/'input-recovery-001/INPUT_TREE.json').read_bytes();assert pin(index)==preflight['input_index']
old_pin='{"bytes":2358370,"sha256":"e399d3939f24882fd4b6227090a0100181587f10678f4a07b5cb303616faea93","git_blob":"3d7e1260053a03fae67d3bc21f821a36e453861a"}'
edits=[('5851ea5204d12190c0ca5df701148313b8c89951','33ef0d377ebc55139013836de906d718ae2c94f9',1),
       ('d49631cbd321252e44278184564a51c81e5e48e6','2f6bc4dfebfdb50f9b3bc49fe64f85a000786f9a',1),
       ('SOURCE_COUNT = 11446','SOURCE_COUNT = 11463',1),('SOURCE_BYTES = 713342496','SOURCE_BYTES = 714015979',1),
       (old_pin,json.dumps(pin(index),separators=(',',':')),1),
       ('hepta.current-core-pipeline-package-normal-author.v1','hepta.private-header-core-pipeline-package-normal-author.v1',1),
       ('tests.test_hia_current_core_pipeline_package_domain.CurrentCorePipelinePackageSourceTests',
        'tests.test_hia_private_header_core_pipeline_package_domain.PrivateHeaderCorePipelinePackageSourceTests',2)]
text=old.decode()
for before,after,count in edits:
 assert text.count(before)==count,(before,text.count(before));text=text.replace(before,after)
new=text.encode();reverse=text
for before,after,count in reversed(edits):
 assert reverse.count(after)==count;reverse=reverse.replace(after,before)
assert reverse.encode()==old
helpers=['pin','save','stamp','snapshot','capture','changed','run']
f0,f1=functions(old),functions(new)
assert set(f0)==set(f1) and all(f0[n]==f1[n] for n in helpers)
# This checks the actual generated unittest script as data, never executing it.
main=next(n for n in ast.parse(new).body if isinstance(n,ast.FunctionDef) and n.name=='main')
test_assign=next(n for n in ast.walk(main) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='test_code' for t in n.targets))
test_text=ast.literal_eval(test_assign.value);test_tree=ast.parse(test_text)
strings=[n.value for n in ast.walk(test_tree) if isinstance(n,ast.Constant) and isinstance(n.value,str)]
assert '\n' in strings and '\\n' not in strings
assert edits[-1][1] in strings
(OUT/'observe_normal.py').write_bytes(new)
diff=''.join(difflib.unified_diff(old.decode().splitlines(keepends=True),text.splitlines(keepends=True),fromfile='retained1918/observe_normal.py',tofile='bound1919/observe_normal.py'))
(OUT/'SOURCE.diff').write_text(diff)
save(OUT/'EDITS.json',[dict(before=b,after=a,count=n) for b,a,n in edits])
commit=subprocess.run(['git','-C',str(ROOT/'source'),'cat-file','commit',preflight['source_head']],check=True,capture_output=True,timeout=15).stdout
assert hashlib.sha1(b'commit '+str(len(commit)).encode()+b'\0'+commit).hexdigest()==preflight['source_head']
(ROOT/'input-recovery-001/SOURCE_COMMIT.raw').write_bytes(commit)
binding=dict(schema='hepta.private-header-pipeline-package-bound-observer.v1',status='SOURCE_BOUND_NOT_EXECUTED',
 source_head=preflight['source_head'],source_tree=preflight['source_tree'],source_files=11463,source_bytes=714015979,
 original_normal_prepare_run=49834292719,original_normal_prepare_status='SUCCESS; independent complete original data readback',
 source_delta=preflight['source_delta'],retained_observer=pin(old),observer=pin(new),index=pin(index),
 complete_literal_forward_inverse=True,literal_replacements=len(edits),functions_exact=helpers,
 owner_full=pin(f1['run']),source_preflight=pin((ROOT/'input-recovery-001/SOURCE_PREFLIGHT.json').read_bytes()),
 recovered_git=recovery,source_commit_raw=pin(commit),history_preflight={k:v for k,v in preflight.items() if k.startswith('history_') or k.startswith('old_endpoint')},
 stages=['generate','check','controls'],stage_seconds=[180,180,180],term_seconds=3,kill_seconds=3,
 whole_source_selector=edits[-1][1],required_methods=8,required_skips=0,tests_json_real_lf_preserved=True,
 native_vm_install_worker_calls_requested=0,old_qualification_inherited=False,
 source_scope='complete newly recovered physical source; original normal prepare and old package results retain their subjects',
 diff=pin(diff.encode()),product_calls_performed=0)
save(OUT/'BINDING.json',binding)
print(json.dumps({k:binding[k] for k in ['source_head','source_tree','observer','owner_full','index','diff','whole_source_selector']},sort_keys=True))
