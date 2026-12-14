"""A18 focused reflection controls and original-budget source gate; no native or ordinary claim."""
from __future__ import annotations
import ast,hashlib,json,os,re,stat,subprocess,sys,time,traceback
from pathlib import Path
os.umask(0o022);os.sched_setaffinity(0,{31})
os.environ['GIT_OPTIONAL_LOCKS']='0';os.environ['PYTHONDONTWRITEBYTECODE']='1'
assert len(sys.argv) in (2,3) and sys.argv[1] in ('focused','full')
MODE=sys.argv[1]
ROOT=Path('/home/qq/hia-audit-38b4-20261213/current-builtin-fields-a18-consumer-v15-38b4')
assert MODE=='full'
SOURCE=ROOT/'Hepta';OUT=ROOT/'source-gate-after-capacity-recovery-v2'
HEAD='81124ed4a8fd45ffe5a7b20c38617cb8d802e707';TREE='a79b9f581529afb8e3edfb68dad452905e0ee0c0'
FREEZE_PIN={'bytes':9227,'sha256':'edeffef6c3f619d42ada9ff369043703637ab5479197804564ee1ab5db8b59a6'}
FIELDS=('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
PREFIX='tests.test_hia_current_constructor_preparation.'
FOCUSED=[PREFIX+'CurrentBuiltinFieldRepresentationSourceTests',PREFIX+'CurrentAuthorLeafSnapshotComparisonSourceTests',PREFIX+'CurrentAuthorParentLeafComparisonSourceTests',PREFIX+'CurrentObservedAuthorSnapshotSourceTests',PREFIX+'CurrentAuthorSnapshotComparisonSourceTests.test_real_owner_rejects_comparator_or_original_body_change_before_any_read',PREFIX+'CurrentAuthorSnapshotComparisonSourceTests.test_real_owner_reobserves_all_namespace_and_class_fields_before_callback',PREFIX+'CurrentAuthorSnapshotComparisonSourceTests.test_actual_current_source_and_complete_initializer_snapshot_use_original_guard']
FULL=[PREFIX+'CurrentSourceGenerationConstructionSourceTests','tests.test_hia_current_publication_root_ordinary.CurrentPublicationRootOrdinaryTests',PREFIX+'CurrentConstructorEvidenceRefusalSourceTests.test_missing_new_evidence_never_falls_back_to_old_record',PREFIX+'CurrentConstructorEvidenceRefusalSourceTests.test_original_physical_capture_guard_still_refuses_current_source',PREFIX+'CurrentBuiltinFieldRepresentationSourceTests']
BUDGET=180 if MODE=='focused' else 900
EXPECTED=21 if MODE=='focused' else 26
COMMANDS=[] if MODE=='focused' else [[sys.executable,'-I','-B','tools/generate_hia_current_prepare_c6_source_history.py','--predecessors','/home/qq/hia-audit-38b4-20261213/cfa0-ordinary-prepare-38b4/source-history-preimages-v1','--check'],[sys.executable,'-I','-B','tools/generate_hia_selfhost_contract.py','--check']]
COMMANDS.append([sys.executable,'-B','tools/run_hia_unittest_gate.py',*(FOCUSED if MODE=='focused' else FULL)])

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
    assert len(hashes)==11027 and total==694860050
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

def declared_test_ids(selectors):
    identities=[]
    for selector in selectors:
        module='tests.test_hia_current_constructor_preparation' if selector.startswith(PREFIX) else 'tests.test_hia_current_publication_root_ordinary'
        assert selector.startswith(module+'.')
        names=selector[len(module)+1:].split('.')
        assert len(names) in (1,2)
        raw=(SOURCE/(module.replace('.','/')+'.py')).read_bytes()
        classes=[node for node in ast.parse(raw).body if isinstance(node,ast.ClassDef) and node.name==names[0]]
        assert len(classes)==1
        methods=sorted(node.name for node in classes[0].body if isinstance(node,ast.FunctionDef) and node.name.startswith('test_'))
        if len(names)==2:
            assert names[1] in methods
            methods=[names[1]]
        identities.extend(module+'.'+names[0]+'.'+name for name in methods)
    assert len(identities)==EXPECTED and len(set(identities))==EXPECTED
    return identities

DECLARED_TEST_IDS=declared_test_ids(FOCUSED if MODE=='focused' else FULL)

freeze_raw=(ROOT/'source-freeze-v1/RESULT.json').read_bytes()
assert pin(freeze_raw)==FREEZE_PIN
freeze=json.loads(freeze_raw)
assert freeze['passed'] is True and freeze['head']==HEAD and freeze['tree']==TREE and freeze['tracked']==11027
assert freeze['source_gate_expected']==26 and len(freeze['checks'])==10 and all(v is True for v in freeze['checks'].values())
if sys.argv[2:]==['--run']:
    for index,command in enumerate(COMMANDS,1):
        started=time.monotonic()
        with (OUT/(str(index)+'.stdout.raw')).open('xb') as stdout, (OUT/(str(index)+'.stderr.raw')).open('xb') as stderr:
            process=subprocess.run(command,cwd=SOURCE,env=dict(os.environ),stdout=stdout,stderr=stderr)
        row={'index':index,'command':command,'returncode':process.returncode,'elapsed_seconds':time.monotonic()-started,
             'stdout':pin((OUT/(str(index)+'.stdout.raw')).read_bytes()),'stderr':pin((OUT/(str(index)+'.stderr.raw')).read_bytes())}
        write('COMMAND-'+str(index)+'.json',row)
        print(json.dumps(row,sort_keys=True),flush=True)
        if process.returncode:raise SystemExit(process.returncode)
    raise SystemExit(0)
assert sys.argv[2:]==[] and not OUT.exists()
OUT.mkdir(mode=0o700);TMP=OUT/'tmp';TMP.mkdir(mode=0o700);os.environ['TMPDIR']=str(TMP)
sys.path.insert(0,str(SOURCE))
from tools import hia_reference_fixture_process_owner as owner
started=time.monotonic();before=None
result={'schema':'hepta.audit.a18-'+MODE+'-source-owned.v1','passed':False,'mode':MODE,
        'source':{'head':HEAD,'tree':TREE,'files':11027},'source_freeze':FREEZE_PIN,
        'budget_seconds':BUDGET,'cleanup_seconds':3,'unit_tests_expected':EXPECTED,'unit_tests':None,'skipped':0,
        'native_calls':0,'new_cold_executed':False,'new_component_gate_executed':False,
        'whole_ordinary_qualified':False,'producer_qualification_transferred':False,'exception':None,
        'cpu_affinity':sorted(os.sched_getaffinity(0)),'python':sys.version}
try:
    before,hashes,physical=snapshot('before');gb,gh,gp=git_snapshot('before')
    assert before['source_map']==freeze['source_map'] and before['physical_map']==freeze['physical_map']
    result['source_before']=before;result['git_before']=gb
    recovery_raw=(ROOT.parent/'a18-v15-original26-readonly-recovery-v1.json').read_bytes()
    assert pin(recovery_raw)=={'bytes':19480,'sha256':'bbf489fdf98cc23afa1413f3f3a4f37659ce1c7f8ff870c6c42541a02a10e13d'}
    recovered=json.loads(recovery_raw)
    assert recovered['current_integrity_recovered'] is True and recovered['original_request_replayed'] is False
    single_raw=(ROOT/'ordinary-bridge-error-diagnostic-v1/RESULT.json').read_bytes()
    assert pin(single_raw)=={'bytes':11339,'sha256':'9d4bb6cfdbef3fa7edf3b2c0e42798ad18b3c5bdd4a660ff6c0793ef5fbd772e'}
    single=json.loads(single_raw)
    assert single['passed'] is True and single['diagnostic_only'] is True and single['original26_source_gate_qualified'] is False
    assert single['source_before']==single['source_after']==before and single['git_before']==single['git_after']==gb
    assert single['unit_tests']==single['unit_tests_expected']==1 and single['test_id_inventory_matches'] is True
    reclaim_raw=(ROOT.parent/'a18-obsolete-b12-payload-reclaim-38b4-v1.json').read_bytes()
    assert pin(reclaim_raw)=={'bytes':5402,'sha256':'9b96181536b3c200f5fce67304c0ef77edbca881368b84f9aecdd7b468a82755'}
    reclaimed=json.loads(reclaim_raw)
    assert reclaimed['status']=='RECONSTRUCTIBLE_OBSOLETE_WORKTREE_RECLAIMED' and reclaimed['deleted_files']==11027
    assert reclaimed['git_before']==reclaimed['git_after'] and reclaimed['evidence_before']==reclaimed['evidence_after']
    assert reclaimed['directory_identity_before']==reclaimed['directory_identity_after']
    result['independent_successor']={'original_job':'1a27678d65c-10ced-1b0f2','original_business_terminal':'UNKNOWN',
        'original_request_replayed':False,'original_files_rewritten':False,'recovery':pin(recovery_raw),
        'single_error_diagnostic':pin(single_raw),'capacity_reclamation':pin(reclaim_raw)}
    available=os.statvfs(ROOT).f_bavail*os.statvfs(ROOT).f_frsize
    result['space_admission']={'available_bytes':available,'required_headroom_bytes':800000000,'write_fsync_probe_bytes':1048576}
    assert available>=800000000,'insufficient actual space for independent full gate'
    probe=OUT/'space-admission-probe.bin'
    with probe.open('xb') as target:
        target.write(bytes(1048576));target.flush();os.fsync(target.fileno())
    assert probe.stat().st_size==1048576
    probe.unlink()
    relation=owner.source_relation()
    assert relation['qualification_seconds']==1830 and relation['cleanup_seconds']==3 and relation['complete_byte_inverse_verified'] is True
    assert relation['profile_source']['sha256']=='65a4e0454f6cc873f7ba45964cb790381ff7199a118e2c132123a771fc884544'
    result['owner_source_relation']=relation
    write('INTENT.json',{'mode':MODE,'source':result['source'],'source_freeze':FREEZE_PIN,'commands':COMMANDS,
                        'unit_tests_expected':EXPECTED,'declared_test_ids':DECLARED_TEST_IDS,'budget_seconds':BUDGET,'cleanup_seconds':3,
                        'original_18_source_controls_retained':MODE=='full','native_calls':0,'ordinary_executed':False})
    returned=owner.run_owned([sys.executable,'-I','-B',str(Path(__file__).resolve()),MODE,'--run'],
        cwd=SOURCE,env=dict(os.environ),stdout_path=OUT/'stdout.raw',stderr_path=OUT/'stderr.raw',
        receipt_path=OUT/'OWNER.json',qualification_seconds=BUDGET,cleanup_seconds=3)
    write('OWNER_RETURNED.json',returned);result['owner']=returned
    rows=[json.loads(p.read_bytes()) for p in sorted(OUT.glob('COMMAND-*.json'))]
    result['commands']=rows;write('COMMANDS.json',rows)
    test_log=OUT/(str(len(COMMANDS))+'.stderr.raw')
    text=test_log.read_text() if test_log.exists() else ''
    match=re.search(r'Ran (\d+) tests? in ([0-9.]+)s\n\nOK\n$',text)
    result['unit_tests']=int(match.group(1)) if match else None
    result['declared_test_ids']=DECLARED_TEST_IDS
    result['observed_passed_test_ids']=re.findall(r'^test_\w+ \(([^)]+)\) \.\.\. ok$',text,re.MULTILINE)
    result['test_id_inventory_matches']=sorted(result['observed_passed_test_ids'])==sorted(DECLARED_TEST_IDS)
    result['unittest_elapsed_seconds']=float(match.group(2)) if match else None
    after,ah,ap=snapshot('after');ga,agh,agp=git_snapshot('after')
    result['source_after']=after;result['git_after']=ga
    result['checks']={
        'owned_completed':returned['status']=='OWNED_PROCESS_COMPLETED',
        'returncode_zero':returned['returncode']==0 and returned['supervisor_returncode']==0,
        'original_'+str(BUDGET)+'_plus3_budget':returned['qualification_seconds']==BUDGET and returned['cleanup_seconds']==3 and returned['exit_observed_before_deadline'] is True and returned['timed_out'] is False,
        'cleanup_complete':returned['cleanup']['complete'] is True and returned['cleanup']['observed_echild'] is True,
        'all_declared_commands_zero':len(rows)==len(COMMANDS) and all(row['command']==COMMANDS[index] and row['returncode']==0 for index,row in enumerate(rows)),
        'all_'+str(EXPECTED)+'_controls_zero_skip':result['unit_tests']==EXPECTED and result['test_id_inventory_matches'],
        'whole_source_bytes_and_physical_unchanged':after==before and ah==hashes and ap==physical and ga==gb and agh==gh and agp==gp}
    result['passed']=all(result['checks'].values())
except BaseException:result['exception']=traceback.format_exc()
finally:
    if before is not None and 'source_after' not in result:
        try:result['source_after']=snapshot('after')[0]
        except BaseException:result['after_error']=traceback.format_exc()
    result['elapsed_seconds']=time.monotonic()-started
    result['artifacts']={p.name:pin(p.read_bytes())for p in OUT.iterdir()if p.is_file()and p.name!='RESULT.json'}
    write('RESULT.json',result)
    print(json.dumps({'passed':result['passed'],'mode':MODE,'tests':result['unit_tests'],'checks':result.get('checks'),'exception':result['exception']},sort_keys=True),flush=True)
raise SystemExit(0 if result['passed'] else 1)
