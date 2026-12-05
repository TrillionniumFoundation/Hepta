from pathlib import Path
import gzip
import hashlib
import importlib.util
import json
import os
import stat
import sys
import time
import traceback
import zipfile

BASE=Path('/home/alex/HeptaRuntimeTasks/hia-resolution-kernel-native-a0c846c577cc-v1')
D32=Path('/home/alex/HeptaRuntimeTasks/hia-d32-original-cold-a0c846c577cc-v1')
SOURCE=D32/'source'
OWNER=Path('/home/alex/HeptaRuntimeTasks/hia-resolution-kernel-checker-a0c846c577cc-v1/source/process_owner.py')
CASES=Path('/home/alex/HeptaRuntimeTasks/hia-resolution-kernel-policy-a0c846c577cc-v1/evidence/cases.json')
FIELDS=('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')
EXPECTED_HEAD='495810ff84ad91b2dd5547251274af2658d09f05'

def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def stamp(st):
    return [getattr(st,k) for k in FIELDS]

def read(path):
    assert path.resolve(strict=True)==path
    before=path.lstat()
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as stream:
        held=os.fstat(stream.fileno())
        assert stat.S_ISREG(held.st_mode) and held.st_nlink==1 and stamp(held)==stamp(before)
        raw=stream.read()
        assert stamp(os.fstat(stream.fileno()))==stamp(held)
    assert stamp(path.lstat())==stamp(held)
    return raw,dict(pin=pin(raw),stamp=stamp(held))

def save(path,raw):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with path.open('xb') as stream:
        assert stream.write(raw)==len(raw)
        stream.flush();os.fsync(stream.fileno())
    path.chmod(0o600)

def saved_json(path,value):
    save(path,(json.dumps(value,sort_keys=True,indent=2)+'\n').encode())

def snapshot(inventory,original_stamps):
    found=set()
    for directory,dirs,files in os.walk(SOURCE,followlinks=False):
        if Path(directory)==SOURCE:
            dirs[:]=[name for name in dirs if name!='.git']
        for name in dirs:
            assert not (Path(directory)/name).is_symlink()
        for name in files:
            found.add((Path(directory)/name).relative_to(SOURCE).as_posix())
    assert found==set(inventory)
    result=[]
    for name,row in sorted(inventory.items()):
        raw,observed=read(SOURCE/name)
        assert observed['pin']=={k:row[k] for k in ('bytes','sha256','git_blob')}
        assert stat.S_IMODE(observed['stamp'][2])==stat.S_IMODE(int(row['mode'],8))
        assert observed['stamp']==original_stamps[name]
        result.append(dict(path=name,**observed))
    return result

def owner_ok(result):
    cleanup=result['cleanup']
    return (result['returncode']==0 and not result['timed_out']
            and cleanup['complete'] and cleanup['leader_reaped'] and cleanup['observed_echild']
            and not cleanup['deadline_exceeded'] and not cleanup['remaining_direct_children'] and not cleanup['errors'])

payload=json.loads(sys.stdin.read())
assert payload['schema']=='hepta.root.resolution-kernel.native-input.v1'
assert set(payload)=={'schema','files'}
files=payload['files']
assert len(files)==3 and {row['path'] for row in files}=={
    'tools/generate_hia_resolution_kernel.py','tools/build_hia_resolution_kernel_native.py',
    'tests/test_hia_resolution_kernel_native.py'}
assert not BASE.exists() and BASE.parent.resolve(strict=True)==BASE.parent
os.umask(0o077)
BASE.mkdir(mode=0o700)
for row in files:
    raw=row['content'].encode()
    assert pin(raw)==row['pin']
    save(BASE/'source'/row['path'],raw)
evidence=BASE/'evidence'
evidence.mkdir(mode=0o700)
(BASE/'tmp').mkdir(mode=0o700)
result=dict(schema='hepta.root.resolution-kernel.native-result.v1',status='HOLD',
            source_head=EXPECTED_HEAD,native_qualification_scope='isolated development kernel finite replay',
            original_qualification_inventory_changed=False,parser_native_refinement_proved=False,installed_qualified=False,
            original_source_count=8603,source_inputs={r['path']:r['pin'] for r in files},stages=[])
started=time.monotonic_ns()
try:
    baseline_path=D32/'original-cold-v1/source-before.json.gz'
    baseline_raw,baseline_pin=read(baseline_path)
    assert baseline_pin['pin']['git_blob']=='409eab244177244fa7a7392b19a5214a09331542'
    baseline_decoded=gzip.decompress(baseline_raw)
    assert pin(baseline_decoded)['git_blob']=='a903ff819eccd8caad424cfdf9e698fe149513c9'
    original_rows=json.loads(baseline_decoded)
    original_stamps={row['path']:row['stamp'] for row in original_rows}
    assert len(original_rows)==len(original_stamps)==8603
    inventory_path=D32/'inputs/candidate-inventory.json.gz'
    inventory_raw,inventory_pin=read(inventory_path)
    inventory_decoded=gzip.decompress(inventory_raw)
    assert pin(inventory_decoded)['git_blob']=='f4775292f046ffdecc222b5819a3fdff66347de9'
    rows=json.loads(inventory_decoded)
    inventory={row['path']:row for row in rows}
    assert len(rows)==len(inventory)==8603 and set(inventory)==set(original_stamps)
    original= [baseline_path,inventory_path,OWNER,CASES,D32/'original-cold-v1/runtime/hia-cold.json',
               D32/'original-cold-v1/runtime/hia-cold.generations.json']
    original += [D32/('original-cold-v1/runtime/hia-cold.native-cold/cold/qualification/base/'+label+'.flat') for label in ('B1','B2','B3')]
    before_inputs={str(path):read(path)[1] for path in original}
    assert before_inputs[str(OWNER)]['pin']['sha256']=='36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2'
    assert before_inputs[str(CASES)]['pin']['git_blob']=='7146ce0b14c1eef2b4b3caa6d3b39a9340d034a4'
    before_new={row['path']:read(BASE/'source'/row['path'])[1] for row in files}
    before=snapshot(inventory,original_stamps)
    save(evidence/'source-before.json.gz',gzip.compress((json.dumps(before,sort_keys=True,separators=(',',':'))+'\n').encode(),mtime=0))
    saved_json(evidence/'inputs-before.json',dict(original=before_inputs,new=before_new))
    spec=importlib.util.spec_from_file_location('original_resolution_native_owner',OWNER)
    owner=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(owner)
    env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1',
         'PYTHONHASHSEED':'0','TMPDIR':str(BASE/'tmp')}
    for label,name in [('build','tools/build_hia_resolution_kernel_native.py'),
                       ('replay','tests/test_hia_resolution_kernel_native.py')]:
        observed=owner.run_owned([sys.executable,'-I','-B',str(BASE/'source'/name)],cwd=str(SOURCE),env=env,
            stdout_path=evidence/(label+'.stdout'),stderr_path=evidence/(label+'.stderr'),
            receipt_path=evidence/(label+'.owner.json'),qualification_seconds=60,cleanup_seconds=3)
        result['stages'].append(dict(name=label,owner=observed))
        saved_json(evidence/(label+'-result.json'),observed)
        assert owner_ok(observed),(label,observed)
    build=json.loads((BASE/'build/build.json').read_bytes())
    replay=json.loads((BASE/'replay/report.json').read_bytes())
    assert build['status']=='BUILT_NOT_YET_REPLAYED' and replay['status']=='PASS'
    assert replay['native_call_count']==2124 and replay['source_policy_case_count']==1062
    result.update(status='PASS',source_policy_cases=1062,native_calls=2124,
                  build_report=pin((BASE/'build/build.json').read_bytes()),
                  replay_report=pin((BASE/'replay/report.json').read_bytes()))
except BaseException as error:
    result['error']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
finally:
    try:
        if 'before' in globals():
            after=snapshot(inventory,original_stamps)
            save(evidence/'source-after.json.gz',gzip.compress((json.dumps(after,sort_keys=True,separators=(',',':'))+'\n').encode(),mtime=0))
            result['all_8603_source_complete_bytes_and_nine_stamps_unchanged']=before==after
            assert before==after
        if 'before_inputs' in globals():
            after_inputs={str(path):read(path)[1] for path in original}
            after_new={row['path']:read(BASE/'source'/row['path'])[1] for row in files}
            saved_json(evidence/'inputs-after.json',dict(original=after_inputs,new=after_new))
            result['all_old_inputs_and_new_sources_full_bytes_nine_stamps_unchanged']=(before_inputs==after_inputs and before_new==after_new)
            assert before_inputs==after_inputs and before_new==after_new
    except BaseException as error:
        result['status']='HOLD'
        result['after_error']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
    result['elapsed_ns']=time.monotonic_ns()-started
    result['artifacts']={p.relative_to(BASE).as_posix():pin(p.read_bytes())
                         for folder in ('evidence','build','replay') if (BASE/folder).exists()
                         for p in sorted((BASE/folder).rglob('*')) if p.is_file()}
    saved_json(evidence/'report.json',result)
    archive=BASE/'complete-evidence.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as output:
        for folder in ('evidence','build','replay'):
            if (BASE/folder).exists():
                for path in sorted((BASE/folder).rglob('*')):
                    if path.is_file():
                        output.write(path,path.relative_to(BASE).as_posix())
    print(json.dumps(dict(status=result['status'],report=pin((evidence/'report.json').read_bytes()),
                         evidence=pin(archive.read_bytes()),stages=[dict(name=row['name'],returncode=row['owner']['returncode'],timed_out=row['owner']['timed_out']) for row in result['stages']])),flush=True)
raise SystemExit(0 if result['status']=='PASS' else 1)
