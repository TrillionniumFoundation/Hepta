"""Materialize exact A18 source objects from a private B12 clone; no tests or native calls."""
from __future__ import annotations
import ast, base64, gzip, hashlib, json, os, stat, subprocess, sys, time, traceback
from pathlib import Path
os.umask(0o022)
os.sched_setaffinity(0, {31})
os.environ['GIT_OPTIONAL_LOCKS'] = '0'
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
PARENT = Path('/home/qq/hia-audit-38b4-20261213/current-observed-author-a17-consumer-b12-38b4')
ROOT = Path('/home/qq/hia-audit-38b4-20261213/current-builtin-fields-a18-consumer-v15-38b4')
SOURCE, OUT = ROOT / 'Hepta', ROOT / 'source-freeze-v1'
BUNDLE = Path('/home/qq/hia-audit-38b4-20261213/a18-v15-objects.json.gz')
HEAD = '81124ed4a8fd45ffe5a7b20c38617cb8d802e707'
TREE = 'a79b9f581529afb8e3edfb68dad452905e0ee0c0'
BASE_HEAD = '7a595fdca9c74f603317f73dc8fd71daf0e369d3'
BASE_TREE = 'e6fbadca2dc9255cc0a7171c36f78fe2bf1c0a85'
BUNDLE_EXPANDED_PIN = {'bytes':2988603, 'sha256':'8d4fc02d716fa83bcb8362a1d9791fedb51d4fe2ec97fb88ebb2f578be7b3f64'}
FIELDS = ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')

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

if sys.argv[1:]==['--materialize']:
    started=time.monotonic(); result={'passed':False,'exception':None,'source_only_materialization':True}
    try:
        assert not SOURCE.exists()
        assert git('rev-parse','HEAD',source=PARENT/'Hepta').decode().strip()==BASE_HEAD
        assert git('rev-parse','HEAD^{tree}',source=PARENT/'Hepta').decode().strip()==BASE_TREE
        assert git('status','--porcelain','--untracked-files=all',source=PARENT/'Hepta')==b''
        command=['git','-c','core.fsmonitor=false','clone','--no-local','--no-hardlinks',
                 '--no-checkout','--single-branch','--','file://'+str(PARENT/'Hepta'),str(SOURCE)]
        completed=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90,check=True)
        result['clone']={'argv':command,'returncode':completed.returncode,
                         'stdout':pin(completed.stdout),'stderr':pin(completed.stderr)}
        compressed,_,_=physical_file(BUNDLE); expanded=gzip.decompress(compressed)
        assert pin(expanded)==BUNDLE_EXPANDED_PIN
        result['object_bundle']={'compressed':pin(compressed),'expanded':pin(expanded)}
        objects=json.loads(expanded); assert len(objects)==24
        installed=[]
        for entry in objects:
            raw=base64.b64decode(entry['raw_base64'],validate=True)
            assert len(raw)==entry['bytes']
            assert entry['type'] in ('blob','tree','commit')
            assert hashlib.sha1(entry['type'].encode()+b' '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==entry['sha']
            actual=git('hash-object','-w','-t',entry['type'],'--stdin',data=raw).decode().strip()
            assert actual==entry['sha']
            installed.append({k:entry[k] for k in ('type','sha','bytes')})
        result['objects']=installed
        git('fsck','--connectivity-only','--strict','--no-reflogs',HEAD)
        git('checkout','--detach',HEAD)
        paths=git('diff-tree','--no-commit-id','--name-only','-r',HEAD).decode().splitlines()
        assert paths==['tests/test_hia_current_constructor_preparation.py',
                       'tools/hia_current_prepare_c6_source_generation_binding.py']
        before,hashes,physical=snapshot('before')
        gb,gh,gp=git_snapshot('before')
        test_path='tests/test_hia_current_constructor_preparation.py'
        old=(PARENT/'Hepta'/test_path).read_text(); new=(SOURCE/test_path).read_text()
        def methods(source):
            return {f'{c.name}.{m.name}':(ast.get_source_segment(source,m),ast.dump(m))
                    for c in ast.parse(source).body if isinstance(c,ast.ClassDef)
                    for m in c.body if isinstance(m,ast.FunctionDef) and m.name.startswith('test_')}
        old_methods,new_methods=methods(old),methods(new)
        assert len(old_methods)==117 and len(new_methods)==125
        assert all(new_methods[k]==v for k,v in old_methods.items())
        tree=ast.parse(new)
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='CurrentBuiltinFieldRepresentationSourceTests')
        node=next(n for n in cls.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_INVERSE_EDITS' for t in n.targets))
        restored=(SOURCE/'tools/hia_current_prepare_c6_source_generation_binding.py').read_text()
        for old_text,new_text in reversed(ast.literal_eval(node.value)):
            assert restored.count(new_text)==1
            restored=restored.replace(new_text,old_text)
        assert pin(restored.encode())=={'bytes':38622,'sha256':'df0ad71d20d68505efa96db37e1d32949d1ddb0e82f96f53bfda9ff6e6060dba'}
        assert restored==(PARENT/'Hepta/tools/hia_current_prepare_c6_source_generation_binding.py').read_text()
        after,ah,ap=snapshot('after'); ga,agh,agp=git_snapshot('after')
        assert before==after and hashes==ah and physical==ap
        assert gb==ga and gh==agh and gp==agp
        result.update(passed=True,head=HEAD,tree=TREE,tracked=11027,bytes=694860050,
                      source_map=before['source_map'],physical_map=before['physical_map'],
                      source_before=before,source_after=after,git_before=gb,git_after=ga,
                      git_clean=True,git_bytes_and_physical_unchanged=True,
                      physical_source_bytes_unchanged_during_freeze=True,
                      original_test_methods_unchanged=117,added_test_methods=8,
                      complete_production_inverse=pin(restored.encode()),
                      git_custody={'private_git_directory':str(SOURCE/'.git'),
                                   'private_common_directory':str(SOURCE/'.git'),
                                   'alternates':False,'all_git_files_regular_single_link':True})
    except BaseException:
        result['exception']=traceback.format_exc()
    result['elapsed_seconds']=time.monotonic()-started
    write('INNER_RESULT.json',result)
    print(json.dumps({'materialized':result['passed'],'exception':result['exception']},sort_keys=True),flush=True)
    raise SystemExit(0 if result['passed'] else 1)

assert sys.argv[1:]==[]
assert not ROOT.exists(),'one exact new materialization directory is required'
ROOT.mkdir(mode=0o700); OUT.mkdir(mode=0o700)
TMP=OUT/'tmp'; TMP.mkdir(mode=0o700); os.environ['TMPDIR']=str(TMP)
sys.path.insert(0,str(PARENT/'Hepta'))
from tools import hia_reference_fixture_process_owner as owner
started=time.monotonic()
result={'schema':'hepta.audit.a18-exact-object-source-materialization.v15','passed':False,
        'source_only_materialization':True,'source_tests_executed':False,'native_calls':0,
        'ordinary_qualified':False,'new_component_executed':False,'parent':BASE_HEAD,
        'materialization_budget_seconds':240,'cleanup_seconds':3,
        'source_budget_seconds':900,'source_gate_expected':26,
        'cpu_affinity':sorted(os.sched_getaffinity(0)),'exception':None}
try:
    capacity=os.statvfs(ROOT.parent)
    result['storage_admission']={'available_bytes':capacity.f_bavail*capacity.f_frsize,
                                 'minimum_required_bytes':1100000000,
                                 'estimated_source_plus_private_git_bytes':860000000}
    assert result['storage_admission']['available_bytes']>=1100000000, 'insufficient actual home filesystem capacity'
    probe=TMP/'owned-allocation-probe'
    with probe.open('xb') as stream:
        assert stream.write(b'x'*(1<<20))==(1<<20)
        stream.flush();os.fsync(stream.fileno())
    assert probe.stat().st_size==(1<<20)
    probe.unlink()
    result['storage_admission']['actual_one_mib_write_and_fsync_passed']=True
    relation=owner.source_relation()
    assert relation['qualification_seconds']==1830 and relation['cleanup_seconds']==3
    assert relation['complete_byte_inverse_verified'] is True
    assert relation['profile_source']['sha256']=='65a4e0454f6cc873f7ba45964cb790381ff7199a118e2c132123a771fc884544'
    result['owner_source_relation']=relation
    returned=owner.run_owned([sys.executable,'-I','-B',str(Path(__file__).resolve()),'--materialize'],
        cwd=PARENT/'Hepta',env=dict(os.environ),stdout_path=OUT/'stdout.raw',
        stderr_path=OUT/'stderr.raw',receipt_path=OUT/'OWNER.json',qualification_seconds=240,cleanup_seconds=3)
    write('OWNER_RETURNED.json',returned); result['owner']=returned
    raw=(OUT/'INNER_RESULT.json').read_bytes(); inner=json.loads(raw)
    result['inner_freeze_pin']=pin(raw); result['inner_exception']=inner['exception']
    for key in ('head','tree','tracked','bytes','source_map','physical_map','git_clean','git_custody',
                'git_bytes_and_physical_unchanged','physical_source_bytes_unchanged_during_freeze',
                'original_test_methods_unchanged','added_test_methods','complete_production_inverse'):
        if key in inner: result[key]=inner[key]
    result['checks']={
        'owned_completed':returned['status']=='OWNED_PROCESS_COMPLETED',
        'returncodes_zero':returned['returncode']==0 and returned['supervisor_returncode']==0,
        'metadata_deadline':returned['qualification_seconds']==240 and returned['cleanup_seconds']==3
                            and returned['exit_observed_before_deadline'] is True and returned['timed_out'] is False,
        'cleanup_complete':returned['cleanup']['complete'] is True and returned['cleanup']['observed_echild'] is True,
        'inner_freeze_passed':inner['passed'] is True,
        'complete_private_git_unchanged':inner.get('git_bytes_and_physical_unchanged') is True,
        'complete_source_unchanged':inner.get('physical_source_bytes_unchanged_during_freeze') is True,
        'same_exact_source':inner.get('head')==HEAD and inner.get('tree')==TREE and inner.get('tracked')==11027,
        'original_owner_source_unchanged':owner.source_relation()==relation,
        'qualification_not_transferred':result['ordinary_qualified'] is False and result['source_tests_executed'] is False}
    result['passed']=all(result['checks'].values())
except BaseException:
    result['exception']=traceback.format_exc()
result['elapsed_seconds']=time.monotonic()-started
result['artifacts']={p.name:pin(p.read_bytes()) for p in OUT.iterdir() if p.is_file() and p.name!='RESULT.json'}
write('RESULT.json',result)
print(json.dumps({'passed':result['passed'],'head':HEAD,'tree':TREE,'checks':result.get('checks'),
                  'exception':result['exception']},sort_keys=True),flush=True)
raise SystemExit(0 if result['passed'] else 1)
