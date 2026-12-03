from pathlib import Path
import hashlib, importlib.util, json, os, shutil, sys, zipfile

BASE=Path('/tmp/u15-source-failures-readback-a0c846c577cc')
REVIEW=BASE/'source-review'
OUT=REVIEW/'component'
OUT.mkdir(mode=0o700)
ROOT=OUT/'source'
ROOT.mkdir(mode=0o700)
OLD=Path('/tmp/hia-selfhost-state-reads-b1359/source')
V3=Path('/tmp/unified-source-u15-v3-readback-a0c846c577cc')
rows=json.loads(Path('/tmp/unified-u15-original-git-tree-a0c846c577cc.json').read_bytes())
table={r['path']:r for r in rows}
stage=json.loads((V3/'development-artifacts/first-preparation/examples/hia_bootstrap/cold_build_plans/build-plan.json').read_bytes())['stages'][0]
def blob(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':blob(raw)}
ledger=[]
selected={
 'examples/hia_bootstrap/seed_front_bulk/core_admission.hepta':'c978101737dad661535db5068ef274165494e311',
 'examples/hia_bootstrap/seed_front_bulk/json_canonical.hepta':'fc578a66ee9ec9c1155bff29b57ffe3dd70fce67',
}
for entry in stage['bindings']:
 if entry['kind']!=1:continue
 name=entry['source']
 if name in selected:raw=(V3/'changed-source'/name).read_bytes();expected=selected[name]
 elif name.endswith('/seed_cold_endian_shift_backend.hepta'):raw=(REVIEW/'missing-backend.hepta').read_bytes();expected=table[name]['sha']
 else:raw=(OLD/name).read_bytes();expected=table[name]['sha']
 assert blob(raw)==expected,name
 p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);p.chmod(0o400)
 ledger.append({'path':name,'f_u15_git_blob':expected,**pin(raw)})
for name,expected in [('tools/generate_hia_cold_qualification_plan.py','9155e4051ea4f44834e28ef3dcd006c5dd0fa8ab'),('tools/hia_cold_qualification_plan_parts.py','6e5efc9050e2540ec34a369998d5561dac576e9b')]:
 raw=(OLD/name).read_bytes();assert blob(raw)==expected
 p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);p.chmod(0o400);ledger.append({'path':name,**pin(raw)})
name='tools/generate_hia_cold_toolchain_build.py';raw=(REVIEW/'after'/name).read_bytes();p=ROOT/name;p.write_bytes(raw);p.chmod(0o400);ledger.append({'path':name,**pin(raw),'scope':'explicit candidate source-history author'})
sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location('candidate_toolchain',ROOT/name);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
build=m.Build(ROOT);m.stage_semantic(build);assert len(build.stages)==1
actual=build.stages[0];assert actual.bindings==stage['bindings'];assert actual.publications==stage['publications'];raw=actual.p.pack();(OUT/'stage0.hiacases').write_bytes(raw)
plan_rows=actual.p.describe();(OUT/'stage0-describe.json').write_text(json.dumps(plan_rows,indent=2)+'\n')
assert all(sum(x['label']==label for x in plan_rows)==1 for label in ('bootstrap-generic-filter-entire-image-equality','bootstrap-v1-entire-image-equality','bootstrap-assembly-entire-image-equality','bootstrap-projector-entire-image-equality'))
assert sum(x['label'].endswith(':complete-current-source-identity') for x in plan_rows)==2
assert sum(x['label'].endswith(':complete-historical-source-identity') for x in plan_rows)==2
z=zipfile.ZipFile(BASE/'derivation/original-artifact.zip')
roots=OUT/'bootstrap';roots.mkdir(mode=0o700)
q=json.loads(z.read('build/qualification.json'))
for row in q['bootstrap']:
 raw=z.read('build/bootstrap/'+row['name']);assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256'];p=roots/row['name'];p.write_bytes(raw);p.chmod(0o500);ledger.append({'path':'bootstrap/'+row['name'],**pin(raw),'source_artifact':15780831471})
for name in ('tmp-seed-word','tmp-seed-cold-bulk-word'):
 raw=z.read('build/toolchain/build-evidence/s0/'+name);p=roots/name;p.write_bytes(raw);p.chmod(0o500);ledger.append({'path':'bootstrap/'+name,**pin(raw),'source_artifact':15780831471})
result={'schema':'hepta.current-frontend-history.component-preparation.v1','source_head':'7bf01686d70bf33a8b573bc88cfc08ab7de711d8','original_stage0_nodes':stage['nodes'],'candidate_stage0_nodes':len(plan_rows),'stage0':pin((OUT/'stage0.hiacases').read_bytes()),'bindings':actual.bindings,'publications':actual.publications,'same_original_source_bindings_and_publications':True,'all_four_stage0_original_image_comparisons_retained':True,'files':ledger,'whole_cold_qualified':False,'native_executed':False}
(OUT/'preparation.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('bindings','publications','files')}))
