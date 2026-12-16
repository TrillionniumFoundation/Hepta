"""Bind existing source/data inputs for the ordinary assembly component chain."""
import difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
VM=Path('/workspace/scratch/38b49c2e4241/root-vm-word-001')
def pin(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def save(path,raw,mode=0o600):
    assert not path.exists();path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);path.chmod(mode);assert path.read_bytes()==raw
def row(path):return dict(path=str(path),**pin(path.read_bytes()))
for name,sha in [('observation_io.py','e05f32426fd720e2141bb1f918d1bfe2aa29ed3e'),('hia_selfhost_process_owner.py','6f600ab75894859b9840c0311cc8891a67b6c53a')]:
    raw=(VM/name).read_bytes();assert pin(raw)['git_blob']==sha;save(HERE/name,raw)
original=(VM/'component_runner.py').read_text();assert pin(original.encode())['git_blob']=='3a57f26b25e0df48c3c67553f5c823b8d1185729'
patches=[
 ('def native_call(label, image, arguments, payload, output, result):',
  'def native_call(label, image, arguments, payload, output, result, expected_returncode=0):\n    if type(expected_returncode) is not int or expected_returncode not in (0, 2):\n        raise ValueError("only original compiler acceptance/refusal statuses are admitted")'),
 ('        "timed_out": False, "returncode": None, "root_reaped": False,',
  '        "expected_returncode": expected_returncode,\n        "timed_out": False, "returncode": None, "root_reaped": False,'),
 ('            if row["timed_out"] or proc.returncode != 0:',
  '            if row["timed_out"] or proc.returncode != expected_returncode:')]
changed=original
for before,after in patches:
    assert changed.count(before)==1;changed=changed.replace(before,after,1)
inverse=changed
for before,after in reversed(patches):
    assert inverse.count(after)==1;inverse=inverse.replace(after,before,1)
assert inverse==original
save(HERE/'component_runner.py',changed.encode())
save(HERE/'COMPONENT_RUNNER.diff',''.join(difflib.unified_diff(original.splitlines(True),changed.splitlines(True),fromfile='retained-component-runner',tofile='original-returncode-bound-successor')).encode())
originals=HERE/'originals'
actual=json.loads((originals/'READBACK.json').read_bytes())
loans=json.loads((originals/'LOAN_READBACK.json').read_bytes())
assert actual['source_head']==loans['source_head']=='27cf72205df9af0c740f13c1f54acc078ee2b0df'
inputs={}
for key,name in [('assembly','bootstrap-assembly.elf'),('projector','projector.elf'),('word_backend','word-backend.elf'),('cold_backend','cold-bulk-word-backend.elf'),('packer','assembly-packer.elf')]:
    p=HERE/'images'/key;raw=(originals/'s0'/name).read_bytes();assert raw[:4]==b'\x7fELF';save(p,raw,0o500);inputs[key]=row(p)
render=BASE/'assembly-scalar-edge-candidate-001/render-data-001/attempt005'
for key,path in [('old_hia',originals/'s0/original-admission.hepta'),('new_hia',render/'candidate-bulk.hepta'),
 ('old_core',originals/'s0/original-admission.core.json'),('new_core',render/'candidate-bulk.core.json'),
 ('old_projected',originals/'s0/original-admission.projected.bin'),
 ('old_bootstrap_frame',originals/'s0/original-bootstrap.frame'),('old_cold_frame',originals/'s0/original-cold.frame'),
 ('old_bootstrap_image',originals/'s0/original-bootstrap-assembly.elf'),('old_cold_image',originals/'s0/original-cold-assembly.elf')]:inputs[key]=row(path)
assert inputs['old_hia']['git_blob']=='2c6457f8d1b00129286bd30fbbcd469010aa39a6'
assert inputs['new_hia']['git_blob']=='e0aec2383eab2c7986b90f50859b209f21438b20'
assert inputs['new_core']['git_blob']=='8913ce13601275bbb90f35fc0e7c89366a6ee42b'
fragments={}
for kind in ('bootstrap','cold'):
    fragments[kind]=[]
    for i in range(9):
        key=kind+'_front_'+str(i);inputs[key]=row(originals/'s0'/(kind+'-front-'+str(i)+'.flat'));fragments[kind].append(key)
cases=actual['groups']['reference-capacity']['cases']+loans['cases']
assert len(cases)==16
for case in cases:
    key=case['id']
    for suffix,original in [('input',case['input']),('stdout',case['streams']['stdout']),('stderr',case['streams']['stderr'])]:
        inputs[key+'_'+suffix]=row(Path(original['path']));assert all(inputs[key+'_'+suffix][k]==original[k] for k in ('bytes','sha256','git_blob'))
    assert case['streams']['stderr']['bytes']==0
proofs={}
for key,path in [('source_render',render/'RESULT.json'),('originals',originals/'READBACK.json'),('loans',originals/'LOAN_READBACK.json'),
 ('normal_author',Path('/workspace/scratch/38b49c2e4241/root-vm-current-profile-001/source/tools/generate_hia_cold_toolchain_build.py')),
 ('candidate_author',BASE/'assembly-scalar-edge-candidate-001/candidate-v3/generate_hia_core_admission.py'),
 ('baseline_author',BASE/'assembly-scalar-edge-candidate-001/cursor-baseline-v3/generate_hia_core_admission.py'),
 ('bulk_author',BASE/'assembly-scalar-edge-candidate-001/candidate/generate_hia_seed_front_bulk.py')]:proofs[key]=row(path)
config={'schema':'hepta.scalar-edge-normal-assembly-inputs.v1','source_head':actual['source_head'],
 'original_construct_run':49670329044,'original_cold_run':49697254040,
 'build_calls':12,'comparison_calls':32,'total_calls':44,'call_seconds':20,'qualification_seconds':180,'cleanup_seconds':3,
 'input_provenance':'Actual original stage0 source/core/projected/backend/packer/fragments and all original capacity/loan receipts; unchanged fragments are reused as fixed inputs, not recompiled qualifications.',
 'fragments':fragments,'inputs':inputs,'source_proofs':proofs,
 'code':{name:row(HERE/name) for name in ('observation_io.py','hia_selfhost_process_owner.py','component_runner.py')},
 'cases':[{'id':c['id'],'argv':c['argv'],'returncode':c['original_returncode'],'original_run_node':c['run_node']} for c in cases],
 'selected_resource_scope':'All twelve actual reference-loan assembly cases with resource jump/branch transfers: six accepted, six rejected; the unrelated swap-only resource corpus is not executed.',
 'candidate_integrated':False,'whole_cold_qualified':False,'installed_entry_executed':False}
raw=(json.dumps(config,indent=2,sort_keys=True)+'\n').encode();save(HERE/'INPUTS.json',raw)
print(json.dumps({'inputs':len(inputs),'source_proofs':len(proofs),'configuration':pin(raw),'runner':pin(changed.encode()),'diff':pin((HERE/'COMPONENT_RUNNER.diff').read_bytes()),'native_calls':0}))
