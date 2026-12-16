"""Read all frozen experiment bytes and prove exact retained harness transformations; no products."""
from pathlib import Path
import ast,hashlib,json,stat,time
P=Path(__file__).resolve().parent;H=P/'native-audit-v1';start=time.monotonic_ns()
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def check(path,row):
 s=path.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and not path.is_symlink() and not s.st_mode&0o022
 b=path.read_bytes();assert pin(b)=={k:row[k] for k in ('bytes','sha256','git_blob')}
 if 'mode' in row:assert stat.S_IMODE(s.st_mode)==row['mode']
 return b
old=json.loads((P/'audit-original/module-build/INPUTS.json').read_bytes())
c=json.loads((H/'INPUTS.json').read_bytes());manifest=json.loads((H/'OBSERVER_FILES.json').read_bytes())
assert set(manifest['files'])=={'INPUTS.json','prepare_observer_inputs.py','observation_io.py','component_phase.py','observe_module_build.py','HOST_INTERPRETER.json'}
for name,row in manifest['files'].items():check(H/name,row)
sources={p.relative_to(H/'source').as_posix():p for p in sorted((H/'source').rglob('*')) if p.is_file()}
assert set(sources)==set(c['source_files']) and len(sources)==155
for name,row in c['source_files'].items():check(sources[name],row)
for name,row in old['source_files'].items():assert c['source_files'][name]==row
assert len(old['source_files'])==147 and len(c['producer_files'])==106
oldprefix='/workspace/scratch/38b49c2e4241/platform-38b4/';newprefix=str(H/'recovered-producers')+'/'
for a,b in zip(old['producer_files'],c['producer_files'][:99]):
 assert b=={**a,'path':newprefix+a['path'][len(oldprefix):]};check(Path(b['path']),b)
for row in c['producer_files'][99:]:assert row['group']=='private_header_author';check(Path(row['path']),row)
assert c['component_producer_source_candidate']==old['source_candidate'] and c['component_producer_source_tree']==old['source_tree']
assert c['limits']==old['limits'] and c['original_report_status']==old['original_report_status']
replacements=json.loads((H/'REPLACEMENTS.json').read_bytes())
originals={'outer':P/'audit-original/module-build/observe_module_build.py','phase':P/'audit-original/module-build/component_phase.py'}
current={'outer':H/'observe_module_build.py','phase':H/'component_phase.py'}
for role in ('outer','phase'):
 original=originals[role].read_text();raw=current[role].read_text();forward=original
 for row in replacements[role]:
  assert forward.count(row['old'])==row['occurrences'];forward=forward.replace(row['old'],row['new'])
 assert forward==raw;inverse=raw
 for row in reversed(replacements[role]):
  assert inverse.count(row['new'])==row['occurrences'];inverse=inverse.replace(row['new'],row['old'])
 assert inverse==original
def nodes(path):return {n.name:n for n in ast.parse(path.read_bytes()).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
def block(path,name):
 n=nodes(path)[name];return b''.join(path.read_bytes().splitlines(True)[n.lineno-1:n.end_lineno])
same=[]
for name in ('bound','capture_host_interpreter','snapshot_frozen','group_exists','wait_group','run_stage','verify_producers'):
 assert block(originals['outer'],name)==block(current['outer'],name);same.append(name)
io=(H/'observation_io.py').read_bytes();assert io==(P/'audit-original/module-build/observation_io.py').read_bytes()
def literal(path,key):
 n=next(n for n in ast.parse(path.read_bytes()).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==key for t in n.targets));return ast.literal_eval(n.value)
assert literal(current['phase'],'PHASES')==literal(originals['phase'],'PHASES')==('prepare','frontend0','frontend1','object0','object1','link','inspect')
for role in ('phase','outer'):assert literal(current[role],'INPUTS_PIN')==pin((H/'INPUTS.json').read_bytes())
assert literal(current['outer'],'HOST_INTERPRETER_PIN')==pin((H/'HOST_INTERPRETER.json').read_bytes())
host=json.loads((H/'HOST_INTERPRETER.json').read_bytes());v=Path(host['path']).stat()
assert [v.st_dev,v.st_ino,v.st_mode,v.st_nlink,v.st_uid,v.st_gid,v.st_size,v.st_mtime_ns,v.st_ctime_ns]==host['physical']
assert pin(Path(host['path']).read_bytes())==host['pin']
static=json.loads((H/'STATIC_REVIEW.json').read_bytes())
assert static['observer']==pin(current['outer'].read_bytes()) and static['phase']==pin(current['phase'].read_bytes())
assert not (H/'attempt001').exists()
r={'schema':'hepta.audit.private-header128-frozen-full-readback.v1','status':'FROZEN_FULL_READBACK_PASS','source_files':155,'original_sources_exact':147,'new_sources':8,
 'producer_files':106,'original_producer_rows_exact':99,'additional_actual_author_files':7,'observer_files':6,'original_functions_byte_exact':same,
 'outer_inverse_exact':True,'phase_inverse_exact':True,'limits_exact':True,'source_profile':c['source_profile'],
 'actual_source':c['actual_compiler_source_pin'],'predecessor_source':c['predecessor_compiler_source_pin'],
 'source_bytes':sum(x['bytes'] for x in c['source_files'].values()),'producer_bytes':sum(x['bytes'] for x in c['producer_files']),
 'host_interpreter_new_physical_declaration':True,'no_product_or_project_imports':True,'native_calls':0,'elapsed_ns':time.monotonic_ns()-start}
(P/'FROZEN_EXPERIMENT_READBACK.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(json.dumps(r,sort_keys=True))
