"""One bounded normal author/request/data observation; no native component calls."""
from pathlib import Path
import contextlib, hashlib, io, json, os, signal, stat, sys, time, traceback, unittest

P=Path(__file__).resolve().parent
S=P/'source'
OUT=P/'source-data-attempt001'
INPUTS={'bytes': 63244, 'sha256': 'd545a953341d92e45e6d5a19b25820e5be7d8053bef15e463c1d6966ea516415', 'git_blob': '16f9360546d83afba891da7611de9c64b051b33d'}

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
    assert not (S/'examples/hia_capacity').exists()
    sys.path.insert(0,str(S));sys.dont_write_bytecode=True
    events=[]
    def audit(event,args):
        if event in {'subprocess.Popen','os.system','os.exec','os.posix_spawn','os.fork'}:
            events.append(event);raise RuntimeError('source/data observation forbids process creation')
    sys.addaudithook(audit)
    def alarm(signum,frame):raise TimeoutError('source/data observation exceeded original 180-second bound')
    previous=signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,180)
    result={'schema':'hepta.audit.generic-budgeted-source-data.v1','passed':False,
        'source_profile':'hepta.hia.generic-budgeted-complete-modules.v1',
        'native_component_calls':0,'vm_calls':0,'external_assembler_calls':0,
        'calls':[],'products':{},'tests':None,'old_source_files_changed':False}
    primary=None
    try:
        from tools import generate_hia_generic_budgeted_capacity_witness as author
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
        generated={str(path):capture(path) for path in sorted((S/'examples/hia_capacity').iterdir())}
        assert len(generated)==3
        call('check',author.main,['--check'])
        assert generated=={p:capture(Path(p)) for p in generated}
        for path in generated:
            result['products']['generated/'+Path(path).name]=save('generated/'+Path(path).name,Path(path).read_bytes())
        stem=S/'examples/hia_capacity/generic_budgeted_8262'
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
        import importlib.util
        spec=importlib.util.spec_from_file_location('generic_budgeted_controls',S/'tests/test_hia_generic_budgeted_core.py')
        controls=importlib.util.module_from_spec(spec);spec.loader.exec_module(controls)
        suite=unittest.defaultTestLoader.loadTestsFromModule(controls)
        count=suite.countTestCases();assert count==13
        stream=io.StringIO();at=time.monotonic_ns()
        test_result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        result['products']['controls.stderr']=save('controls.stderr',stream.getvalue().encode())
        result['tests']={'count':count,'ran':test_result.testsRun,'failures':len(test_result.failures),
            'errors':len(test_result.errors),'skips':len(test_result.skipped),'elapsed_ns':time.monotonic_ns()-at}
        assert test_result.wasSuccessful() and test_result.testsRun==count and not test_result.skipped
        affine,calls,output=controls.affine_output(json.loads(Path(str(stem)+'.core.json').read_bytes()))
        result['capacity']={'functions':len(hia['actual_signatures']),
            'module_operations':[m['operations'] for m in json.loads((OUT/'hia-requests/projection.json').read_bytes())['modules']],
            'helper_calls':calls,'per_helper_affine':affine,'whole_output_affine':output,
            'output_bytes':8,'return_length':8,'per_module_limit_unchanged':8192}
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
