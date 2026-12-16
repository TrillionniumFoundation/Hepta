"""Independent stdlib-only full-byte peer; no product imports or calls."""
from pathlib import Path
import ast
import hashlib
import json
import re
import stat
import time

ROOT = Path('/tmp/hia-generic-budgeted-core-001/native-witness-v2')
OUT = Path('/tmp/hia-platform-generic-native-peer-001')
started = time.monotonic_ns()
observed = {}
def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def stamp(s):
    return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def read(path, expected=None, mode=None):
    path=Path(path); before=path.lstat()
    assert stat.S_ISREG(before.st_mode), str(path)
    raw=path.read_bytes(); after=path.lstat()
    assert stamp(before)==stamp(after),str(path)
    if expected is not None:
        assert pin(raw)=={k:expected[k] for k in ('bytes','sha256','git_blob')},str(path)
    if mode is not None: assert stat.S_IMODE(after.st_mode)==mode,str(path)
    row={'pin':pin(raw),'physical':stamp(after),'mode':stat.S_IMODE(after.st_mode)}
    assert str(path) not in observed or observed[str(path)]==row,str(path)
    observed[str(path)]=row
    return raw
def load(path): return json.loads(read(path))
def apply(raw, diff, reverse=False):
    old=raw.decode().splitlines(True); lines=diff.decode().splitlines(True)
    cursor=0; output=[]; i=2
    while i<len(lines):
        match=re.fullmatch(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@.*\n',lines[i])
        assert match,lines[i]
        a,ac,b,bc=match.groups(); start=int(b if reverse else a)-1
        output.extend(old[cursor:start]); cursor=start;i+=1
        while i<len(lines) and not lines[i].startswith('@@ '):
            s=lines[i]; sign=s[0]; body=s[1:]
            if reverse: sign={'+':'-','-':'+',' ':' '}.get(sign,sign)
            assert sign in (' ','+','-'),s
            if sign in (' ','-'): assert old[cursor]==body,(cursor,body);cursor+=1
            if sign in (' ','+'): output.append(body)
            i+=1
    output.extend(old[cursor:]);return ''.join(output).encode()
def functions(raw):
    text=raw.decode();lines=text.splitlines(True)
    return {n.name:''.join(lines[n.lineno-1:n.end_lineno]).encode() for n in ast.parse(text).body
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}

static=load(ROOT/'STATIC_REVIEW.json')
outer=read(ROOT/'observe_module_build.py',static['outer'])
phase=read(ROOT/'component_phase.py',static['phase'])
old_outer=read(ROOT/'retained/observe_module_build.py',static['old_outer'])
old_phase=read(ROOT/'retained/component_phase.py',static['old_phase'])
for old,new,name in ((old_outer,outer,'OBSERVER.diff'),(old_phase,phase,'PHASE.diff')):
    diff=read(ROOT/name)
    assert apply(old,diff)==new and apply(new,diff,True)==old,name
assert read(ROOT/'observation_io.py',static['io'])==read(ROOT/'retained/observation_io.py')
of,nf=functions(old_outer),functions(outer)
unchanged_outer=[name for name in of.keys()&nf.keys() if name!='main']
assert all(of[name]==nf[name] for name in unchanged_outer)
assert pin(nf['run_stage'])==static['run_stage_exact']
pf,qf=functions(old_phase),functions(phase)
assert all(pf[name]==qf[name] for name in pf if name!='main')
assert old_outer[old_outer.rindex(b'    finally:\n'):]==outer[outer.rindex(b'    finally:\n'):]
assert old_phase[old_phase.rindex(b'    finally:\n'):]==phase[phase.rindex(b'    finally:\n'):]
config=load(ROOT/'INPUTS.json');old=load(ROOT/'retained/INPUTS.json')
assert pin((ROOT/'INPUTS.json').read_bytes())==static['inputs']
for key in ('limits','roles','retained_roles','canonical_core','component_producer_source_candidate',
            'component_producer_source_tree','original_report_status'):
    assert config[key]==old[key],key
for name,row in old['source_files'].items(): assert config['source_files'][name]==row,name
retained=[r for r in old['producer_files'] if r['group']!='private_header_author']
assert len(retained)==99 and all(r in config['producer_files'] for r in retained)
assert len(config['producer_files'])==110 and len(config['source_files'])==165
assert not (ROOT/'attempt001').exists()
source=Path(config['source_root'])
actual_names={str(p.relative_to(source)) for p in source.rglob('*') if p.is_file()}
assert actual_names==set(config['source_files'])
for name,row in config['source_files'].items(): read(source/name,row,row['mode'])
for row in config['producer_files']: read(row['path'],row,row['mode'])
files={label:read(row['path'],row,row['mode']) for label,row in config['source_data'].items()}
report=json.loads(files['result']);inputs=json.loads(files['inputs']);back=json.loads(files['readback'])
assert report['passed'] is True and report['before']==report['after']
assert len(report['before'])==164 and not report['forbidden_events'] and not report['unexpected_project_files']
assert [r['name'] for r in report['calls']]==['generate','check','hia-requests','hia-requests-check','core-requests','core-requests-check']
assert all(r['returncode']==0 for r in report['calls'])
assert {k:report['tests'][k] for k in ('count','ran','failures','errors','skips')}=={'count':13,'ran':13,'failures':0,'errors':0,'skips':0}
assert all(report[k]==0 for k in ('native_component_calls','vm_calls','external_assembler_calls'))
assert back['status']=='SOURCE_DATA_COMPLETE_ORIGINAL_READBACK_PASS' and back['members']==194
assert back['result']==pin(files['result']) and back['zip']==pin(files['capsule']) and back['manifest']==pin(files['manifest'])
assert len(inputs['inputs'])==162 and inputs['retained_files']==157
names=set()
for row in inputs['inputs']:
    current=config['source_files'][row['relative']]
    assert row['path']==str(source/row['relative'])
    assert {k:current[k] for k in ('bytes','sha256','git_blob')}==row['pin']
    assert current['mode']==row['mode'] and report['before'][row['path']]['pin']==row['pin']
    names.add(row['relative'])
assert len(names)==162
targets={'hia':config['actual_program_source'],'partition':config['actual_partition'],
         'core':'examples/hia_capacity/generic_budgeted_8262.core.json'}
assert set(config['source_files'])==names|set(targets.values())
for label,name in targets.items():
    raw=read(source/name)
    assert raw==files[label] and report['products']['generated/'+Path(name).name]==pin(raw)
    assert report['generated_after'][str(source/name)]['pin']==pin(raw)
for label in ('observer','inputs'):
    assert report['before'][config['source_data'][label]['path']]['pin']==pin(files[label])
for label in ('projection','requests'):
    assert report['products']['hia-requests/'+label+'.json']==pin(files[label])
core=json.loads(files['core']);projection=json.loads(files['projection']);requests=json.loads(files['requests'])
assert len(core['functions'])==65
assert sum(len(b['ops']) for f in core['functions'] for b in f['blocks'])==8262
assert sum(op['op']=='call' for f in core['functions'] for b in f['blocks'] for op in b['ops'])==64
assert [m['operations'] for m in projection['modules']]==[4166,4096]
assert [len(m['projected_core']['functions']) for m in projection['modules']]==[33,32]
assert [len(m['imports']) for m in projection['modules']]==[32,0]
assert [m['public_roots'] for m in requests['module_requests']]==[['f0'],[]]
assert [m['output_profile'] for m in requests['module_requests']]==['elf','flat']
for m,p in zip(requests['module_requests'],projection['modules']):
    assert m['json_input']['core']['functions']==p['projected_core']['functions']
    for row in p['imports']:
        target=core['functions'][row['function_index']]
        assert target['name']==row['symbol']==row['alias']
        signature={'param_names':[x['name'] for x in target['params']],
                   'params':[x['type'] for x in target['params']],
                   'returns':target['returns'],'effects':target['effects']}
        assert signature==row['signature']
manifest=load(ROOT/'OBSERVER_FILES.json')
for name,row in manifest['files'].items(): read(ROOT/name,row)
host=load(ROOT/'HOST_INTERPRETER.json')
raw=read(host['path'],host['pin'],host['expected_mode']);s=Path(host['path']).lstat()
assert stamp(s)==host['physical'] and s.st_uid==host['expected_uid'] and s.st_gid==host['expected_gid']
for path,row in observed.items(): assert stamp(Path(path).lstat())==row['physical'],path
result={'schema':'hepta.audit.generic-capacity-observer-source-peer.v1','status':'SOURCE_REVIEW_GO',
        'outer':pin(outer),'phase':pin(phase),'input':static['inputs'],
        'complete_forward_and_inverse':True,'outer_unchanged_functions':sorted(unchanged_outer),
        'run_stage':pin(nf['run_stage']),'outer_and_phase_finally_exact':True,
        'retained_source155_exact':True,'source_data_retained157_declared_and_bound':True,
        'source_files':165,'retained_producer_files':99,'producer_files':110,
        'actual_source_capacity':config['expected_capacity'],'same_role_compiler_manifest_records':True,
        'all_actual_source_data_files_and_pins_checked':True,'all_observed_physical_unchanged':True,
        'limits':config['limits'],'project_imports':0,'native_calls':0,'target_executed':False,
        'normal_production_or_cold_qualified':False,'files':observed,
        'elapsed_ns':time.monotonic_ns()-started}
OUT.mkdir(exist_ok=True)
(OUT/'READBACK.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='files'},sort_keys=True))
