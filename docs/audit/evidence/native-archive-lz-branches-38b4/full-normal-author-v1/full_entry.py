"""Exact source-only ordinary archive author pair; no compiler/native qualification."""
from pathlib import Path
import ast, ctypes, hashlib, json, os, shutil, signal, stat, subprocess, sys, time, traceback

ROOT=Path(__file__).resolve().parent
PRODUCT='tools.generate_hia_cold_master_archive'
OUTPUTS=('examples/hia_bootstrap/cold_master_archive.hepta','examples/hia_bootstrap/cold_master_archive_packer.hepta')
def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def save(path,value):
    with path.open('x') as stream:json.dump(value,stream,indent=2,sort_keys=True);stream.write('\n')
def snapshot(root):
    result={}
    for path in sorted(root.rglob('*')):
        if path.is_dir():continue
        s=path.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1:raise ValueError('nonordinary source '+str(path))
        raw=path.read_bytes();t=path.lstat()
        stamp=lambda q:[q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_gid,q.st_nlink,q.st_size,q.st_mtime_ns,q.st_ctime_ns]
        if stamp(s)!=stamp(t):raise ValueError('source changed during read '+str(path))
        result[str(path.relative_to(root))]={**pin(raw),'physical':stamp(t)}
    return result
def scope_rows(rows):return {n:{k:v for k,v in r.items() if k!='physical'} for n,r in rows.items()}
def prepare():
    source=ROOT/'source-original'
    initial=json.loads((ROOT/'MATERIALIZATION.initial.json').read_bytes())['files']
    for path,row in initial.items():
        actual=pin((source/path).read_bytes())
        assert all(actual[k]==row[k] for k in actual),(path,actual,row)
    for file in sorted(ROOT.glob('FETCHED.*.json')):
        meta=json.loads(file.read_bytes());rows=meta.get('files',meta)
        for path,row in rows.items():
            if not isinstance(row,dict):continue
            actual=pin((source/path).read_bytes())
            assert all(actual[k]==row[k] for k in actual),(path,actual,row)
    candidate=ROOT/'source-candidate'
    assert not candidate.exists()
    shutil.copytree(source,candidate)
    for name in ('tools/generate_hia_cold_master_archive.py','tools/hia_cold_archive_lz_branches.py'):
        target=candidate/name;target.parent.mkdir(parents=True,exist_ok=True)
        raw=(ROOT/'after'/name).read_bytes()
        if target.exists():target.write_bytes(raw)
        else:
            with target.open('xb') as f:f.write(raw)
        target.chmod(0o644)
    a=scope_rows(snapshot(source));b=scope_rows(snapshot(candidate))
    changed=sorted(n for n in a.keys()|b.keys() if a.get(n)!=b.get(n))
    assert changed==['tools/generate_hia_cold_master_archive.py','tools/hia_cold_archive_lz_branches.py'],changed
    tools={}
    for name in ('as','objcopy','nm','objdump'):
        p=Path(shutil.which(name));tools[name]={'path':str(p),'resolved':str(p.resolve()),**pin(p.read_bytes())}
    save(ROOT/'FULL_ENTRY_INPUTS.json',{'source_commit':'307db4c5cc79d931f86914a502f2dde0895095b8','full_repository_checkout':False,'normal_main_bytes_preserved':True,'source_original':str(source),'source_candidate':str(candidate),'candidate_differences':changed,'source_file_count':len(a),'host_tool_inputs':tools,'whole_source_git_qualification':False})
    print(json.dumps({'prepared':True,'source_files':len(a),'candidate_differences':changed}))
def work():
    evidence=ROOT/'run-v1'
    for label in ('original','candidate'):
        out=evidence/label;out.mkdir()
        argv=[sys.executable,'-I','-B',str(ROOT/'observe_main.py'),str(ROOT/('source-'+label)),str(out)]
        started=time.monotonic()
        with (out/'stdout.bin').open('xb') as stdout,(out/'stderr.bin').open('xb') as stderr:
            completed=subprocess.run(argv,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,cwd=ROOT/('source-'+label),check=False)
        save(out/'command.json',{'argv':argv,'returncode':completed.returncode,'seconds':time.monotonic()-started})
        if completed.returncode:raise SystemExit(completed.returncode)
def run():
    evidence=ROOT/'run-v1';evidence.mkdir()
    tmp=evidence/'tmp';tmp.mkdir()
    result={'schema':'native.archive-lz.complete-normal-author.v1','passed':False,'source_commit':'307db4c5cc79d931f86914a502f2dde0895095b8','scope':'partial exact source closure; ordinary module main executed; no HIA/native products or whole-repository qualification','owner_budget_seconds':180,'term_cleanup_seconds':3,'kill_cleanup_seconds':3}
    snapshots={}
    for label in ('original','candidate'):
        before=snapshot(ROOT/('source-'+label));snapshots[label]=before;save(evidence/(label+'.SOURCE_BEFORE.json'),before)
    libc=ctypes.CDLL(None,use_errno=True)
    if libc.prctl(36,1,0,0,0)!=0:raise OSError(ctypes.get_errno(),'PR_SET_CHILD_SUBREAPER')
    began=time.monotonic();child=None
    try:
        argv=[sys.executable,'-I','-B',str(Path(__file__).resolve()),'work']
        with (evidence/'owner.stdout.bin').open('xb') as stdout,(evidence/'owner.stderr.bin').open('xb') as stderr:
            child=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,cwd=ROOT,start_new_session=True,env=dict(os.environ,PATH='/usr/bin:/bin',TMPDIR=str(tmp),PYTHONDONTWRITEBYTECODE='1'))
            timeout=False
            try:rc=child.wait(timeout=180)
            except subprocess.TimeoutExpired:
                timeout=True;os.killpg(child.pid,signal.SIGTERM)
                try:rc=child.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid,signal.SIGKILL);rc=child.wait(timeout=3)
        try:os.killpg(child.pid,0);group_terminal=False
        except ProcessLookupError:group_terminal=True
        try:waitpid=os.waitpid(-1,os.WNOHANG);echild=False
        except ChildProcessError:waitpid=None;echild=True
        result['owner']={'argv':argv,'returncode':rc,'timeout':timeout,'group_terminal':group_terminal,'echild':echild,'waitpid':waitpid,'historical_descendant_inventory_complete':False,'seconds':time.monotonic()-began,'stdout':pin((evidence/'owner.stdout.bin').read_bytes()),'stderr':pin((evidence/'owner.stderr.bin').read_bytes())}
        assert rc==0 and not timeout and group_terminal and echild,result['owner']
        expected={'original':{'examples/hia_bootstrap/cold_master_archive.hepta':'9e25e4121e0c444e3d552cf2112bff8a9b2678b5','examples/hia_bootstrap/cold_master_archive_packer.hepta':'fccd763a77087d5d0af587774e15a935ec834582'},'candidate':{'examples/hia_bootstrap/cold_master_archive.hepta':'e1fbdc0ed0fbbfc8cc7faf328194330401ed7467','examples/hia_bootstrap/cold_master_archive_packer.hepta':'fccd763a77087d5d0af587774e15a935ec834582'}}
        observed={}
        for label in ('original','candidate'):
            out=evidence/label
            capture=json.loads((out/'capture.json').read_bytes())
            assert capture['error'] is None
            commands=capture['host_tool_commands']
            assert [c['executable'] for c in commands]==['as','objcopy','nm','objdump']
            assert all(c['resolved']=='/usr/bin/'+c['executable'] for c in commands)
            stdout=(out/'stdout.bin').read_bytes();stderr=(out/'stderr.bin').read_bytes()
            assert not stderr,(label,stderr)
            assert len(stdout.splitlines())==2,(label,stdout)
            products={}
            for name,git_blob in expected[label].items():
                raw=(ROOT/('source-'+label)/name).read_bytes()
                actual=pin(raw);assert actual['git_blob']==git_blob,(label,name,actual)
                products[name]=actual
            observed[label]={'capture':pin((out/'capture.json').read_bytes()),'command':json.loads((out/'command.json').read_bytes()),'stdout':pin(stdout),'stderr':pin(stderr),'loaded_module_count':len(capture['loaded_modules']),'host_tool_commands':commands,'products':products}
        result['observed']=observed;result['passed']=True
    except BaseException as exc:
        result['error']={'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()}
        raise
    finally:
        after_errors=[]
        for label,before in snapshots.items():
            try:
                after=snapshot(ROOT/('source-'+label));save(evidence/(label+'.SOURCE_AFTER.json'),after)
                assert after.keys()==before.keys(),label
                changed=[n for n in before if {k:v for k,v in before[n].items() if k!='physical'}!={k:v for k,v in after[n].items() if k!='physical'}]
                expected_changed=[] if label=='original' else [OUTPUTS[0]]
                assert changed==expected_changed,(label,changed)
                assert all(before[n]==after[n] for n in before if n not in OUTPUTS),label
                result.setdefault('source_after',{})[label]={'complete_source_file_count':len(after),'changed_bytes':changed,'all_other_full_bytes_and_physical_unchanged':True,'output_rewrites_observed':{n:before[n]['physical']!=after[n]['physical'] for n in OUTPUTS}}
            except BaseException as exc:after_errors.append({'label':label,'type':type(exc).__name__,'message':str(exc)})
        result['after_errors']=after_errors
        if after_errors:result['passed']=False
        result['total_seconds']=time.monotonic()-began
        save(evidence/'RESULT.json',result)
    if not result['passed']:raise SystemExit(1)
    print(json.dumps({'passed':result['passed'],'seconds':result['total_seconds'],'result':str(evidence/'RESULT.json'),'products':result['observed']}))
if __name__=='__main__':
    {'prepare':prepare,'work':work,'run':run}[sys.argv[1]]()
