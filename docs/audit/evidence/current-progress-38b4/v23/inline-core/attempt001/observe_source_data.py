"""One bounded normal author/request/data observation; no native component calls."""
from pathlib import Path
import contextlib, hashlib, io, json, os, signal, stat, sys, time, traceback, unittest

P=Path(__file__).resolve().parent
S=P/'source'
OUT=P/'source-data-attempt001'
INPUTS={'bytes': 56330, 'sha256': '5ec3fbd28575f129c8d3efb331323d351e19b0b304a80c25f29dfa88193727ab', 'git_blob': '93ff1a83f2b2ba47bfea37fa4019e12dfdad475e'}

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def capture(path):
    path=Path(path);st=path.lstat()
    assert stat.S_ISREG(st.st_mode) and not path.is_symlink() and st.st_nlink==1
    raw=path.read_bytes()
    return {'pin':pin(raw),'physical':{k:getattr(st,k) for k in
        ('st_dev','st_ino','st_nlink','st_size','st_mode','st_mtime_ns','st_ctime_ns')}}

def save(name,raw):
    target=OUT/name;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as f:f.write(raw)
    target.chmod(0o600)
    return pin(raw)

"""Independent source relation over complete ordinary data; no project imports."""
import json

def verify_inline(parent_raw, current_raw, projection_raw, requests_raw):
    parent, current, plan, requests = map(json.loads,
        (parent_raw, current_raw, projection_raw, requests_raw))
    assert len(parent['functions']) == len(current['functions']) == 128
    assert {k:v for k,v in parent.items() if k != 'functions'} == {
        k:v for k,v in current.items() if k != 'functions'}
    inverse = json.loads(current_raw)
    edits = []
    for fi, (old, new) in enumerate(zip(parent['functions'], current['functions'], strict=True)):
        assert {k:v for k,v in old.items() if k != 'blocks'} == {
            k:v for k,v in new.items() if k != 'blocks'}
        assert len(old['blocks']) == len(new['blocks'])
        occupied = {p['name'] for b in old['blocks'] for p in
            [*b['params'], *(out for op in b['ops'] for out in op['out'])]}
        for bi, (ob, nb) in enumerate(zip(old['blocks'], new['blocks'], strict=True)):
            assert {k:v for k,v in ob.items() if k != 'ops'} == {
                k:v for k,v in nb.items() if k != 'ops'}
            at, restored = 0, []
            for oi, operation in enumerate(ob['ops']):
                if operation['op'] == 'call' and operation['attrs'] == {'function':'f127'}:
                    selected = nb['ops'][at:at+4]
                    assert len(selected) == 4
                    names = [selected[i]['out'][0]['name'] for i in range(3)]
                    assert len(set(names)) == 3 and not occupied.intersection(names)
                    occupied.update(names)
                    expected = [
                        {'op':'int.cast','args':[operation['args'][1]],'attrs':{'mode':'wrap'},
                         'out':[{'name':names[0],'type':'usize'}]},
                        {'op':'buffer.load.u64.le','args':[operation['args'][0],names[0]],'attrs':{},
                         'out':[{'name':names[1],'type':'u64'}]},
                        {'op':'const','args':[],'attrs':{'value':4294967295},
                         'out':[{'name':names[2],'type':'u64'}]},
                        {'op':'bit.and','args':[names[1],names[2]],'attrs':{},'out':operation['out']},
                    ]
                    assert selected == expected
                    edits.append({'function':old['name'],'block':ob['id'],
                        'old_index':oi,'new_index':at,'original':operation,'replacement':selected})
                    at += 4
                else:
                    assert nb['ops'][at] == operation
                    at += 1
                restored.append(operation)
            assert at == len(nb['ops'])
            inverse['functions'][fi]['blocks'][bi]['ops'] = restored
    assert inverse == parent
    assert json.dumps(inverse,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode() == parent_raw
    assert len(edits) == 179 and current['functions'][127] == parent['functions'][127]
    assert not [op for f in current['functions'] for b in f['blocks'] for op in b['ops']
                if op['op'] == 'call' and op['attrs'].get('function') == 'f127']
    operations = sum(len(b['ops']) for f in current['functions'] for b in f['blocks'])
    assert operations == 8724
    assert [m['operations'] for m in plan['modules']] == [4917,3807]
    assert [len(m['json_input']['core']['functions']) for m in requests['module_requests']] == [64,64]
    assert [len(m['json_input']['imports']) for m in requests['module_requests']] == [52,0]
    assert sorted(i for m in requests['module_requests'] for i in m['source_function_indices']) == list(range(128))
    assert plan['whole_program_coverage'] and not plan['omitted_function_indices']
    assert requests['whole_core_admitted'] and requests['all_source_functions_projected_once']
    assert not requests['object_emitted'] and not requests['native_abi_qualified']
    return {'status':'COMPLETE_INLINE_SOURCE_RELATION_PASS','functions':128,
        'operations':operations,'module_operations':[4917,3807],'module_imports':[52,0],
        'expanded_calls':len(edits),'new_ssa_values':3*len(edits),'helper_retained':True,
        'whole_predecessor_restored':True,'all_unrelated_core_equal':True,
        'finite_budget_equivalence_claimed':False,'stack_frame_equivalence_claimed':False,
        'native_executed':False,'edits':edits}


def main():
    started=time.monotonic_ns();OUT.mkdir(mode=0o700)
    assert INPUTS is not None
    raw=(P/'SOURCE_DATA_INPUTS.json').read_bytes();assert pin(raw)==INPUTS
    config=json.loads(raw)
    paths=[Path(r['path']) for r in config['inputs']]+[Path(__file__).resolve(),P/'SOURCE_DATA_INPUTS.json']
    before={str(p):capture(p) for p in paths}
    for row in config['inputs']:
        assert before[row['path']]['pin']==row['pin']
        assert stat.S_IMODE(before[row['path']]['physical']['st_mode'])==row['mode']
    assert not any(k.startswith('HEPTA_HIA_') for k in os.environ)
    stem=S/'examples/hia_bootstrap/selfhost_private_header_inline'
    assert all(not Path(str(stem)+suffix).exists() for suffix in ('.hepta','.core.json','.partition.json'))
    sys.path.insert(0,str(S));sys.dont_write_bytecode=True
    events=[]
    def audit(event,args):
        if event in {'subprocess.Popen','os.system','os.exec','os.posix_spawn','os.fork'}:
            events.append(event);raise RuntimeError('source/data observation forbids process creation')
    sys.addaudithook(audit)
    def alarm(signum,frame):raise TimeoutError('source/data observation exceeded original 180-second bound')
    previous=signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,180)
    result={'schema':'hepta.audit.private-header-inline-source-data.v1','passed':False,
        'source_profile':'hepta.hia.private-header-inline-core.v1',
        'native_component_calls':0,'vm_calls':0,'external_assembler_calls':0,
        'calls':[],'products':{},'tests':None,'old_source_files_changed':False}
    primary=None
    try:
        from tools import generate_hia_private_header_inline_core as author
        from tools import prepare_hia_generic_budgeted_core_requests as prepare
        from hepta import hia_default_native_pin,hia_native_helpers
        assert hia_default_native_pin.RELEASE_PIN is None and hia_native_helpers._SCOPE_OWNER is None
        def call(name,fn,args):
            stdout,stderr=io.StringIO(),io.StringIO();at=time.monotonic_ns();code=None
            try:
                with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
                    code=fn(args)
            finally:
                out=save(name+'.stdout',stdout.getvalue().encode())
                err=save(name+'.stderr',stderr.getvalue().encode())
                result['calls'].append({'name':name,'args':args,'returncode':code,
                    'elapsed_ns':time.monotonic_ns()-at,'stdout':out,'stderr':err})
            assert code==0 and stderr.getvalue()==''
        call('generate',author.main,[])
        generated={str(Path(str(stem)+suffix)):capture(Path(str(stem)+suffix)) for suffix in ('.hepta','.core.json','.partition.json')}
        assert len(generated)==3
        call('check',author.main,['--check'])
        assert generated=={p:capture(Path(p)) for p in generated}
        for path in generated:
            result['products']['generated/'+Path(path).name]=save('generated/'+Path(path).name,Path(path).read_bytes())
        for kind,suffix,directory in [('hia-source','.hepta','hia-requests'),('linked-core','.core.json','core-requests')]:
            args=['--input',str(stem)+suffix,'--input-kind',kind,
                  '--partition',str(stem)+'.partition.json','--public-entry','f0',
                  '--output',str(OUT/directory)]
            call(directory,prepare.main,args)
            outputs={str(p):capture(p) for p in sorted((OUT/directory).iterdir())}
            assert len(outputs)==3
            call(directory+'-check',prepare.main,args+['--check'])
            assert outputs=={p:capture(Path(p)) for p in outputs}
            for path,item in outputs.items():result['products'][directory+'/'+Path(path).name]=item['pin']
        hia=json.loads((OUT/'hia-requests/requests.json').read_bytes())
        core=json.loads((OUT/'core-requests/requests.json').read_bytes())
        assert hia['module_requests']==core['module_requests']
        assert (OUT/'hia-requests/complete.core.json').read_bytes()==(OUT/'core-requests/complete.core.json').read_bytes()==Path(str(stem)+'.core.json').read_bytes()
        relation=verify_inline((P/'inputs/PARENT.core.json').read_bytes(),
            Path(str(stem)+'.core.json').read_bytes(),
            (OUT/'hia-requests/projection.json').read_bytes(),
            (OUT/'hia-requests/requests.json').read_bytes())
        result['products']['INLINE_RELATION.json']=save('INLINE_RELATION.json',
            (json.dumps(relation,sort_keys=True,indent=2)+'\n').encode())
        result['source_relation']={k:v for k,v in relation.items() if k!='edits'}
        result['tests']={'new_test_methods':0,'complete_source_relation_checks':179,
                         'failures':0,'skips':0}
        result['generated_after']=generated
        result['passed']=True
    except BaseException as exc:
        primary=exc;result['error']=type(exc).__name__+': '+str(exc)
        save('error.traceback',traceback.format_exc().encode())
    finally:
        signal.setitimer(signal.ITIMER_REAL,0);signal.signal(signal.SIGALRM,previous)
        try:
            after={str(p):capture(p) for p in paths}
            loaded=sorted({str(Path(m.__file__).resolve()) for m in list(sys.modules.values())
                if getattr(m,'__file__',None) and str(Path(m.__file__).resolve()).startswith(str(S)+'/')})
            allowed={str(p) for p in paths if str(p).startswith(str(S)+'/')}
            result.update({'before':before,'after':after,'all_inputs_unchanged':before==after,
                'loaded_project_files':loaded,'unexpected_project_files':sorted(set(loaded)-allowed),
                'forbidden_events':events,'elapsed_ns':time.monotonic_ns()-started,'python_version':sys.version})
            if before!=after or events or result['unexpected_project_files']:result['passed']=False
        except BaseException as exc:
            result['passed']=False;result['final_readback_error']=type(exc).__name__+': '+str(exc)
            if primary is None:primary=exc
        save('RESULT.json',(json.dumps(result,sort_keys=True,indent=2)+'\n').encode())
        print(json.dumps({k:v for k,v in result.items() if k not in ('before','after','loaded_project_files','generated_after')},sort_keys=True))
    if primary is not None:raise primary
    assert result['passed']

if __name__=='__main__':main()
