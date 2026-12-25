"""Source/data-only freeze for actual original signed/names worker profile."""
import hashlib,io,json,sys,tarfile,zipfile
from pathlib import Path
D=Path(__file__).resolve().parent;R=D.parent;W=R.parent;S=W/'hia-wave21-native-ingress-layout-joint/source';P=R/'wave21-current-cold/wave21-actual-complete.tar.gz';I=D/'inputs';I.mkdir()
def h(b):return hashlib.sha256(b).hexdigest()
def j(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
def read(p):return json.loads(p.read_bytes())
assert h(P.read_bytes())=='55bd9d77f811914f0a24f85d173072cbb393371a46891906b8294273124e0742'
base='classic.cold/qualification.evidence/';pins={};families={}
with tarfile.open(P) as t:
 def copy(n,dest):
  m=t.getmember(base+n);b=t.extractfile(m).read();p=I/dest;p.write_bytes(b);p.chmod(m.mode&0o777);pins[dest]={'sha256':h(b),'bytes':len(b),'mode':m.mode&0o777,'original_member':m.name};return b
 for n in ('B3.image.bin','native-observer.elf','modified-selfhost.hepta'):copy(n,n)
 for f in ('signed','names'):
  ref=f'independent-{f}-reference.json';copy(ref,ref)
  stem=f'phase-{f}-original'
  request=json.loads(copy(stem+'.request.json',stem+'.request.json'))
  report=json.loads(copy(stem+'.json',stem+'.json'))
  proc=json.loads(copy(stem+'.process.json',stem+'.process.json'))
  assert report['status']=='PASS' and proc['returncode']==0 and report['compiler_label']=='original' and report['family']==f
  assert h((I/(stem+'.json')).read_bytes())==proc['report_sha256']
  assert request['source_manifest_sha256']==report['source_manifest_sha256']=='7722745aa88f7085f8af325daee8b286724925d497f2aaee9db842a1e72a7d90'
  member=t.getmember(base+f'phase-runs/{f}-original.zip');raw=t.extractfile(member).read()
  assert h(raw)==proc['raw_artifacts']['archive_sha256']
  with zipfile.ZipFile(io.BytesIO(raw)) as z:
   m=z.read('HIA_ARCHIVE_MANIFEST.json');assert h(m)==proc['raw_artifacts']['manifest_sha256']
   manifest=json.loads(m);binary={k:v for k,v in manifest['files'].items() if k.endswith(('.bin','.o','.so','.hepta','.elf'))}
   for k,v in binary.items():
    b=z.read(k);assert h(b)==v['sha256'] and len(b)==v['bytes']
   j(I/(f+'-expected-binary-manifest.json'),binary)
  families[f]={'prior_source_manifest_sha256':report['source_manifest_sha256'],'prior_phase_request_sha256':h((I/(stem+'.request.json')).read_bytes()),'prior_phase_report_sha256':proc['report_sha256'],'prior_phase_archive_sha256':h(raw),'prior_reference_sha256':pins[ref]['sha256'],'prior_binary_artifact_count':len(binary),'prior_binary_bytes':sum(v['bytes'] for v in binary.values()),'prior_checks_total':len(report['checks']),'exact_expected_binary_manifest_sha256':h((I/(f+'-expected-binary-manifest.json')).read_bytes())}
for name in ('signed','names'):
 p=I/(name+'-expected-binary-manifest.json');pins[p.name]={'sha256':h(p.read_bytes()),'bytes':p.stat().st_size,'mode':p.stat().st_mode&0o777,'derived_from_exact_archive':'binary members independently rehashed'}
source_paths=['tools/qualify_hia_selfhost.py','tools/hia_selfhost_process_owner.py','tools/hia_selfhost_contract.py','tools/hia_selfhost_references.py','tools/hia_evidence_archive.py','tools/hia_selfhost_names.py','tools/hia_selfhost_signed_cases.py','hepta/hia_agent_assembly.py','hepta/hia_program.py','hepta/hia_program_runtime.py','examples/hia_bootstrap/selfhost.hepta','examples/hia_bootstrap/bytesum.hepta']
prereg={'status':'SOURCE_ONLY_FROZEN_NOT_EXECUTED','source_root_tree':'bd681547c4ae5c22ce911c5cc77cce1fdb72931d','original_manifest_sha256':'7722745aa88f7085f8af325daee8b286724925d497f2aaee9db842a1e72a7d90','original_manifest_count':5497,'original_archive_sha256':h(P.read_bytes()),'interpreter_sha256':'ffa91f4fb142089dcfe1b2b874ce8641ef1a6f55c2505b8a81ca687ed7b8e796','families_order':['signed','names'],'input_pins':pins,'families':families,'source_pins':{n:h((S/n).read_bytes()) for n in source_paths},'owner_qualification_seconds':180,'owner_cleanup_seconds':3,'worker_profile':'single fresh actual original worker script under cProfile wall diagnostic; true actual command and worker pid retained; original phase request/source before-after/independent fresh reference and all checks, original archive; separate process CPU self/children, no performance score','exact_quality':'fresh original independent reference payload byte-equal archive, source manifest full exact before and after, phase input SHA map and original checks exact, all native binary outputs and mode/hash manifest exact; preserve complete actual raw report/archive; profile artifacts outside phase raw dir','scope':'historical actual #2194 original worker same source and original B3 only; not current cold or cached qualification, no default or change to verifier/authority; no benchmark score','first_failure_policy':'preserve all actual partial/refusal and no retry'}
j(D/'prereg.json',prereg)
with zipfile.ZipFile(D/'frozen-inputs.zip','x',compression=zipfile.ZIP_DEFLATED) as z:
 for p in sorted(I.iterdir()):z.write(p,p.name)
with zipfile.ZipFile(D/'frozen-inputs.zip') as z:
 assert z.testzip() is None
 for p in I.iterdir():assert z.read(p.name)==p.read_bytes()
print(families,'prereg',h((D/'prereg.json').read_bytes()),'zip',h((D/'frozen-inputs.zip').read_bytes()),(D/'frozen-inputs.zip').stat().st_size)
