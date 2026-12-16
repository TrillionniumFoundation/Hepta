"""Prepare, never execute, a fixed three-call native projector construction."""
from pathlib import Path
import ast,difflib,hashlib,json,os,stat
HERE=Path(__file__).resolve().parent;SOURCE=HERE/'source';OUT=HERE/'normal-build-v1'
ORIGINAL=Path('/tmp/hia-native-frame-opt-001/normal-build')
PRODUCER=Path('/tmp/hia-private-header-core128-001/native-audit-v1/recovered-producers/current-budgeted-core-emission-001')
def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def write(path,raw):
    with path.open('xb') as f:f.write(raw)
    path.chmod(0o600)
def main():
    os.umask(0o077);OUT.mkdir(mode=0o700);(OUT/'retained').mkdir(mode=0o700)
    for name in ('phase.py','observe.py','process_owner.py','observation_io.py','phase_entry.py'):
        raw=(ORIGINAL/name).read_bytes();write(OUT/'retained'/name,raw)
        if name not in ('phase.py','observe.py'):write(OUT/name,raw)
    old=(ORIGINAL/'phase.py').read_text();prefix=old[:old.index('def main():')]
    prefix=prefix.replace('Build only two normal qualification-driver images from fixed current sources.',
                          'Build one explicit complete-Core projector through normal retained components.')
    phase=prefix+(HERE/'normal_phase_main.py.txt').read_text();write(OUT/'phase.py',phase.encode())
    index=json.loads((HERE/'NORMAL_SOURCE_FILES.json').read_bytes())
    paths={'source:'+r['path']:SOURCE/r['path'] for r in index['files']}
    paths.update(source_index=HERE/'NORMAL_SOURCE_FILES.json',producer_report=PRODUCER/'RESULT.json',
                 assembly=PRODUCER/'images/assembly',projector=PRODUCER/'images/projector',backend=PRODUCER/'images/v1',
                 normal_source_result=HERE/'source-attempt003/RESULT.json',hia=HERE/'source-attempt003/projector.hepta',
                 canonical=HERE/'source-attempt003/projector.core.json',author_program=HERE/'source-attempt003/AUTHOR_PROGRAM.py',
                 portable_result=HERE/'portable-wire-attempt001/RESULT.json',
                 expected_projection=HERE/'portable-wire-attempt001/expected-projection.bin')
    inputs={}
    for key,path in paths.items():
        st=path.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or any(p.is_symlink() for p in [path,*path.parents]):
            raise ValueError('unexpected input path')
        inputs[key]={'path':str(path),'mode':stat.S_IMODE(st.st_mode),**pin(path.read_bytes())}
    portable=json.loads((HERE/'portable-wire-attempt001/RESULT.json').read_bytes())
    config={'schema':'hepta.native-budgeted-projector.normal-build-inputs.v1',
            'source_head':index['source_commit'],'source_tree':index['source_tree'],'source_root':str(SOURCE),
            'native_calls':3,'per_call_seconds':30,'qualification_seconds':180,'cleanup_seconds':3,
            'generated_projector_executed':False,'normal_component_production':False,
            'inputs':inputs,'projection_header_words_exact_decimal':portable['header_words_exact_decimal'],
            'sources':{n:pin((OUT/n).read_bytes()) for n in ('phase.py','process_owner.py','observation_io.py','phase_entry.py')}}
    raw=(json.dumps(config,indent=2,sort_keys=True)+'\n').encode();write(OUT/'INPUTS.json',raw)
    observer=(ORIGINAL/'observe.py').read_text()
    begin=observer.index('INPUT_PIN=');end=observer.index('\ndef main():',begin)
    observer=observer[:begin]+'INPUT_PIN='+repr(pin(raw))+observer[end:]
    observer=observer.replace('hepta.private-frame-workspace.normal-build-observation.v1','hepta.native-budgeted-projector.normal-build-observation.v1')
    observer=observer.replace('"native_driver_execution":False','"generated_projector_executed":False,"normal_component_production":False')
    observer=observer.replace('NORMAL_DRIVER_COMPONENT_BUILD_PASS','NATIVE_BUDGETED_PROJECTOR_BUILD_PASS')
    observer=observer.replace('len(phase["calls"])!=8','len(phase["calls"])!=3')
    write(OUT/'observe.py',observer.encode())
    def functions(text):
        lines=text.splitlines(keepends=True)
        return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
    a,b=functions(old),functions(phase);unchanged=['group_present','send_group','native_call','finish_call']
    if any(a[n]!=b[n] for n in unchanged):raise ValueError('retained per-call/cleanup changed')
    owner_start='        receipt=process_owner.run_owned';owner_end='        result["owner"]=receipt'
    original_observer=(ORIGINAL/'observe.py').read_text()
    def owner(text):return text[text.index(owner_start):text.index(owner_end)+len(owner_end)]
    if owner(original_observer)!=owner(observer):raise ValueError('owner invocation changed')
    for name in ('phase.py','observe.py'):
        delta=''.join(difflib.unified_diff((OUT/'retained'/name).read_text().splitlines(keepends=True),
                                         (OUT/name).read_text().splitlines(keepends=True),fromfile='retained/'+name,tofile=name))
        write(OUT/(name+'.diff'),delta.encode())
    result={'schema':'hepta.native-budgeted-projector.build-source-review.v1','status':'SOURCE_PREPARED_UNEXECUTED',
            'source_head':index['source_commit'],'native_calls':0,'planned_native_calls':3,
            'all_input_files':len(inputs),'all_input_bytes':sum(r['bytes'] for r in inputs.values()),
            'original_call_cleanup_functions_complete_bytes_equal':unchanged,'original_owner_invocation_complete_bytes_equal':True,
            'original_process_owner_complete_bytes_equal':(OUT/'process_owner.py').read_bytes()==(ORIGINAL/'process_owner.py').read_bytes(),
            'original_io_complete_bytes_equal':(OUT/'observation_io.py').read_bytes()==(ORIGINAL/'observation_io.py').read_bytes(),
            'limits':{'per_call_seconds':30,'qualification_seconds':180,'term_seconds':3,'kill_seconds':3},
            'files':{n:pin((OUT/n).read_bytes()) for n in ('phase.py','observe.py','INPUTS.json','process_owner.py','observation_io.py','phase_entry.py')}}
    write(OUT/'STATIC.json',(json.dumps(result,indent=2,sort_keys=True)+'\n').encode());print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
