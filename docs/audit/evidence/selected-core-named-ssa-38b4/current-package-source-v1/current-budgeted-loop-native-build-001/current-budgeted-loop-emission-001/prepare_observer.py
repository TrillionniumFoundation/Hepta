"""Pure-data binding of the same normal compiler owners to three new loop sources."""
from pathlib import Path
import ast,difflib,hashlib,json,os,stat
ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'current-budgeted-cfg-emission-001'
SOURCE_WORK=ROOT.parent/'current-budgeted-loop-001'
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def row(p):
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid in (0,os.getuid())
 return {'path':str(p),'mode':stat.S_IMODE(s.st_mode),**pin(p.read_bytes())}
def save(n,raw):
 with (ROOT/n).open('xb') as f:f.write(raw)
 assert (ROOT/n).read_bytes()==raw
 return pin(raw)
def dump(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
config=json.loads((OLD/'INPUTS.json').read_bytes())
assert config['source_candidate']=='9315ae0627557c22330a0b757353dec43538e4a8'
oldconfig=config.copy();sources=dict(config['source_files'])
assert len(sources)==123
for item in json.loads((SOURCE_WORK/'SOURCE_FILES.json').read_bytes())['new_files']:
 assert item['path'] not in sources
 sources[item['path']]={k:item[k] for k in ('bytes','sha256','git_blob','mode')}
assert len(sources)==135
source_root=SOURCE_WORK/'source'
assert sorted(p.relative_to(source_root).as_posix() for p in source_root.rglob('*') if p.is_file())==sorted(sources)
for name,expected in sources.items():
 actual=row(source_root/name);assert all(actual[k]==expected[k] for k in ('bytes','sha256','git_blob','mode'))
for expected in config['producer_files']+list(config['images'].values()):
 actual=row(Path(expected['path']));assert all(actual[k]==expected[k] for k in ('bytes','sha256','git_blob','mode'))
assert len(config['producer_files'])==57
config.update(schema='hepta.current-budgeted-loop-owner-emission-inputs.v1',source_candidate='1c22ede4077bafaf7159138c43d12d8d7eff7c4e',source_tree='a5808449f27279ed04f46008ad9f8987bb5f5977',source_root=str(source_root),source_files=sources,physical_source_scope='135-file complete declared dependency closure; not a full Git checkout',before_observation='new loop-source physical observations; no inherited historical stamps',canonical_author_report=row(SOURCE_WORK/'author-attempt001/AUTHOR_RESULT.json'),canonical_core={name:row(SOURCE_WORK/'author-attempt001'/(name+'.core.json')) for name in ('frontend','object','linker')})
config['scope']={**config['scope'],'old_cfg_qualification_inherited':False,'loop_termination_proved':False,'loop_budget_is_fuel':False}
raw=dump(config);cp=save('INPUTS.json',raw)
old=(OLD/'observe.py').read_text();assert pin(old.encode())['git_blob']=='20c860a5972c0b06e18a5b32ecc2be6663a326e6'
new=old.replace('three new CFG owners','three new loop owners').replace('current-budgeted-cfg-owner-actual-emission','current-budgeted-loop-owner-actual-emission').replace('current_budgeted_cfg_','current_budgeted_loop_').replace('NATIVE_CFG_OWNER_EMISSION_PASS','NATIVE_LOOP_OWNER_EMISSION_PASS')
line=next(l for l in new.splitlines(True) if l.startswith('INPUTS_PIN='));new=new.replace(line,'INPUTS_PIN='+repr(cp)+'\n',1)
ast.parse(new)
oldfunctions={n.name:ast.get_source_segment(old,n) for n in ast.parse(old).body if isinstance(n,ast.FunctionDef)}
newfunctions={n.name:ast.get_source_segment(new,n) for n in ast.parse(new).body if isinstance(n,ast.FunctionDef)}
unchanged=[name for name in oldfunctions if oldfunctions[name]==newfunctions[name]]
assert unchanged==['pin','save','stamp','present','run','selected_profile']
assert config['limits']==oldconfig['limits'] and config['images']==oldconfig['images'] and config['selected_profiles']==oldconfig['selected_profiles']
observer=save('observe.py',new.encode());io=(OLD/'observation_io.py').read_bytes();assert pin(io)['git_blob']=='e05f32426fd720e2141bb1f918d1bfe2aa29ed3e';save('observation_io.py',io)
diff=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='retained/observe.py',tofile='loop/observe.py'));dp=save('SOURCE.diff',diff.encode())
report={'status':'BOUND_SOURCE_ONLY_NOT_EXECUTED','observer':observer,'inputs':cp,'io':pin(io),'diff':dp,'retained_functions_complete_bytes':unchanged,'source_files':135,'original_producer_files':57,'limits':config['limits'],'selected_profiles':config['selected_profiles'],'native_calls_run':0,'target_executed':False,'source_candidate':config['source_candidate'],'source_tree':config['source_tree']}
save('STATIC.json',dump(report));print(json.dumps(report,sort_keys=True))
