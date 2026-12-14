"""A18 real complete-binding comparator cost observation; not an ordinary qualification."""
from __future__ import annotations
import hashlib,json,os,signal,stat,statistics,subprocess,sys,time,traceback
from pathlib import Path
os.umask(0o022);os.sched_setaffinity(0,{31})
os.environ['GIT_OPTIONAL_LOCKS']='0';os.environ['PYTHONDONTWRITEBYTECODE']='1'
ROOT=Path('/home/qq/hia-audit-38b4-20261213/current-builtin-fields-a18-consumer-v13-38b4')
SOURCE=ROOT/'Hepta';OUT=ROOT/'comparator-cost-v3-candidate14'
HEAD='77513b64c83c0a9ed1fb35d0ebd9a9bff4d60b13';TREE='789f0b44bb2f3f41bafffd80c6ff19bfceb2fefe'
FREEZE_PIN={'bytes':9013,'sha256':'62b1d882ad82593677e76f5cbddc845e0a1e30fa89881c156ae70f1ae6e1636c'}
FIELDS=('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
def wire(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

def write(name,value):
    raw=wire(value)
    with (OUT/name).open('xb') as f:
        f.write(raw); f.flush(); os.fsync(f.fileno())
    return pin(raw)

def git(*args, source=SOURCE, data=None, timeout=60):
    return subprocess.check_output(['git','-c','core.fsmonitor=false','-C',str(source),*args],
                                  input=data,timeout=timeout,stderr=subprocess.PIPE)

def physical_file(path):
    assert path.resolve(strict=True)==path
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        before=os.fstat(fd)
        assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
        digest=hashlib.sha256(); total=0; chunks=[]
        while True:
            raw=os.read(fd,1<<20)
            if not raw: break
            chunks.append(raw); total+=len(raw); digest.update(raw)
        after=os.fstat(fd); stamp=[getattr(before,n) for n in FIELDS]
        assert stamp==[getattr(after,n) for n in FIELDS] and total==before.st_size
        return b''.join(chunks),stamp,digest.hexdigest()
    finally:
        os.close(fd)

def snapshot(label):
    assert git('rev-parse','HEAD').decode().strip()==HEAD
    assert git('rev-parse','HEAD^{tree}').decode().strip()==TREE
    assert git('status','--porcelain','--untracked-files=all')==b''
    hashes,physical={},{}
    rows=git('ls-files','--stage','-z').split(b'\0')
    total=0
    for row in rows:
        if not row: continue
        header,sep,name=row.partition(b'\t'); mode,blob,stage=header.split()
        assert sep and stage==b'0' and mode in (b'100644',b'100755')
        name=name.decode(); path=SOURCE/name
        assert Path(name).as_posix()==name and not Path(name).is_absolute() and '..' not in Path(name).parts
        raw,stamp,digest=physical_file(path)
        assert stat.S_IMODE(stamp[2])==(0o644 if mode==b'100644' else 0o755)
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blob.decode()
        hashes[name]=digest; physical[name]=stamp; total+=len(raw)
    assert len(hashes)==11027 and total==694861977
    return {'head':HEAD,'tree':TREE,'files':11027,'bytes':total,'clean':True,
            'source_map':write(label+'.SOURCE_SHA256.json',hashes),
            'physical_map':write(label+'.SOURCE_PHYSICAL.json',physical)},hashes,physical

def git_snapshot(label):
    directory=SOURCE/'.git'
    assert directory.is_dir() and directory.resolve(strict=True)==directory
    assert git('rev-parse','--absolute-git-dir').decode().strip()==str(directory)
    assert git('rev-parse','--git-common-dir').decode().strip()=='.git'
    assert not (directory/'objects/info/alternates').exists()
    hashes,physical={},{}
    for path in sorted(directory.rglob('*')):
        if path.is_dir():
            assert path.resolve(strict=True)==path
            continue
        raw,stamp,digest=physical_file(path)
        key=path.relative_to(directory).as_posix()
        hashes[key]=digest; physical[key]=stamp
    return {'files':len(hashes),'sha256':write(label+'.GIT_SHA256.json',hashes),
            'physical':write(label+'.GIT_PHYSICAL.json',physical)},hashes,physical

if sys.argv[1:]==['--sample']:
    sys.path.insert(0,str(SOURCE))
    from types import CodeType, FunctionType
    from tests import test_hia_current_constructor_preparation as controls
    from tools import hia_current_prepare_c6_source_generation as generation
    from tools import hia_current_prepare_c6_source_generation_binding as binding
    assert sys.gettrace() is None and sys.getprofile() is None
    selected_binding,old,new,old_raw=controls.CurrentBuiltinFieldRepresentationSourceTests()._matchers()
    assert selected_binding is binding and pin(old_raw)=={'bytes':38622,'sha256':'df0ad71d20d68505efa96db37e1d32949d1ddb0e82f96f53bfda9ff6e6060dba'}
    candidate_path=Path('/home/qq/hia-audit-38b4-20261213/a18-v14-candidate-binding.py')
    candidate_raw=candidate_path.read_bytes()
    assert pin(candidate_raw)=={'bytes':45086,'sha256':'37bf38ab1d45c0109ae04f908b7845f2430f70ebde03988a0fcdc033b5313d60'}
    code=controls.current._bridge_code(candidate_raw,str(candidate_path),'_author_snapshot_matches')
    new=FunctionType(code,vars(binding),'_author_snapshot_matches',binding._author_snapshot_matches.__defaults__)
    reader=binding.CurrentPrepareSourceGenerationInputs.__new__(binding.CurrentPrepareSourceGenerationInputs)
    value=binding._source_generation_bindings(reader)
    held=[];frozen=generation._author_value(value,set(),held)
    report={'schema':'hepta.audit.a18-real-complete-binding-cost.v1','complete':False,
        'scope':'Same actual complete current source-generation class/function/namespace binding; exact B12 inverse versus selected A18. Candidate v14 exact function is evaluated against the unchanged physical v13 binding. This is not a v14 source gate or end-to-end ordinary/native performance.',
        'old_production':pin(old_raw),'candidate_function_source':pin(candidate_raw),'currently_selected_production':pin(binding.EXECUTED_SOURCE),'candidate_source_commit':'1b346a6b10c23a75f7635a2f6a3608e3c007b7f7','candidate_selected_in_actual_owner':False,'repetitions_per_timing_block':100,
        'timings':[],'profile_counts':{},'native_calls':0,'ordinary_qualified':False,'exception':None,
        'input_snapshot_held_references':len(held),'source':{'head':HEAD,'tree':TREE},'order':['old','new','new','old','old','new']}
    class Limit(BaseException):pass
    def expire(signum,frame):raise Limit('original 55-second observation cutoff')
    signal.signal(signal.SIGALRM,expire);signal.setitimer(signal.ITIMER_REAL,55)
    started=time.monotonic()
    try:
        for label in report['order']:
            matcher=old if label=='old' else new
            wall=time.perf_counter_ns();cpu=time.process_time_ns()
            for repetition in range(100):
                result=matcher(value,frozen)
                assert result is True
            row={'implementation':label,'wall_seconds':(time.perf_counter_ns()-wall)/1e9/100,
                 'cpu_seconds':(time.process_time_ns()-cpu)/1e9/100,'result':result,'actual_invocations':100}
            report['timings'].append(row)
        for label,matcher in (('old',old),('new',new)):
            compare=next(c for c in matcher.__code__.co_consts if type(c) is CodeType and c.co_name=='compare')
            counts={'compare':0,'vars_total':0,'vars_in_compare':0}
            def profile(frame,event,arg):
                if event=='call' and frame.f_code is compare:counts['compare']+=1
                if event=='c_call' and arg is vars and frame.f_code in (compare,matcher.__code__):
                    counts['vars_total']+=1
                    if frame.f_code is compare:counts['vars_in_compare']+=1
            try:
                sys.setprofile(profile);result=matcher(value,frozen)
            finally:sys.setprofile(None)
            assert result is True;report['profile_counts'][label]=counts
        assert old(value,frozen) is True and new(value,frozen) is True
        medians={label:statistics.median(r['wall_seconds'] for r in report['timings']if r['implementation']==label)for label in ('old','new')}
        report['median_wall_seconds']=medians
        report['new_over_old_wall_ratio']=medians['new']/medians['old']
        report['profile_compare_reduction']=report['profile_counts']['old']['compare']-report['profile_counts']['new']['compare']
        assert report['profile_counts']['new']['vars_in_compare']==report['profile_counts']['old']['vars_in_compare']
        report['complete']=True
    except BaseException:report['exception']=traceback.format_exc()
    finally:
        signal.setitimer(signal.ITIMER_REAL,0);sys.setprofile(None)
        report['elapsed_seconds']=time.monotonic()-started
        write('MEASUREMENT.json',report)
    print(json.dumps(report,sort_keys=True),flush=True)
    raise SystemExit(0 if report['complete']else 1)
assert sys.argv[1:]==[] and not OUT.exists()
OUT.mkdir(mode=0o700);TMP=OUT/'tmp';TMP.mkdir(mode=0o700);os.environ['TMPDIR']=str(TMP)
sys.path.insert(0,str(SOURCE))
from tools import hia_reference_fixture_process_owner as owner
result={'schema':'hepta.audit.a18-real-comparator-cost-owned.v1','passed':False,'source':{'head':HEAD,'tree':TREE,'files':11027},
        'diagnostic_only':True,'native_calls':0,'ordinary_qualified':False,'exception':None,'budget_seconds':60,'cleanup_seconds':3}
started=time.monotonic()
try:
    raw=(ROOT/'source-freeze-v1/RESULT.json').read_bytes();assert pin(raw)==FREEZE_PIN
    freeze=json.loads(raw);assert freeze['passed']is True
    before,bh,bp=snapshot('before');gb,gh,gp=git_snapshot('before')
    assert before['source_map']==freeze['source_map']and before['physical_map']==freeze['physical_map']
    result['source_before']=before
    relation=owner.source_relation();assert relation['qualification_seconds']==1830 and relation['cleanup_seconds']==3 and relation['complete_byte_inverse_verified']is True
    result['owner_source_relation']=relation
    returned=owner.run_owned([sys.executable,'-I','-B',str(Path(__file__).resolve()),'--sample'],cwd=SOURCE,
        env=dict(os.environ),stdout_path=OUT/'stdout.raw',stderr_path=OUT/'stderr.raw',receipt_path=OUT/'OWNER.json',
        qualification_seconds=60,cleanup_seconds=3)
    result['owner']=returned;write('OWNER_RETURNED.json',returned)
    if(OUT/'MEASUREMENT.json').exists():result['measurement']=json.loads((OUT/'MEASUREMENT.json').read_bytes())
    after,ah,ap=snapshot('after');ga,agh,agp=git_snapshot('after');result['source_after']=after
    result['checks']={'one_owned_sample_completed':returned['status']=='OWNED_PROCESS_COMPLETED'and returned['returncode']==0 and returned['supervisor_returncode']==0,
        'original_60_plus3':returned['qualification_seconds']==60 and returned['cleanup_seconds']==3 and returned['timed_out']is False and returned['exit_observed_before_deadline']is True,
        'cleanup_complete':returned['cleanup']['complete']is True and returned['cleanup']['observed_echild']is True,
        'source_and_git_unchanged':before==after and bh==ah and bp==ap and gb==ga and gh==agh and gp==agp,
        'complete_comparison_observed':result.get('measurement',{}).get('complete')is True}
    result['passed']=all(result['checks'].values())
except BaseException:result['exception']=traceback.format_exc()
result['elapsed_seconds']=time.monotonic()-started
result['artifacts']={p.name:pin(p.read_bytes())for p in OUT.iterdir()if p.is_file()and p.name!='RESULT.json'}
write('RESULT.json',result)
print(json.dumps({'passed':result['passed'],'checks':result.get('checks'),'measurement':result.get('measurement'),'exception':result['exception']},sort_keys=True),flush=True)
raise SystemExit(0 if result['passed']else 1)
