"""Preserve the frozen ordinary-op5 harness and inputs as data only."""
from pathlib import Path
import hashlib,json,os,stat,time,zipfile
HERE=Path(__file__).resolve().parent

def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def stamp(path):
    s=path.stat(follow_symlinks=False)
    assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
    return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]

def main():
    os.umask(0o077);started=time.monotonic()
    assert not (HERE/'attempt001').exists()
    config=json.loads((HERE/'INPUTS.json').read_bytes())
    capsule=HERE/'SOURCE_INPUTS.zip';selected={}
    for p in HERE.rglob('*'):
        if p.is_file() and p!=capsule:
            assert '__pycache__' not in p.parts
            selected[str(p)]=(str(p.relative_to(HERE)),p)
    selected[str(HERE.parent/'prepare_actual_op5.py')]=('original-reader/prepare_actual_op5.py',HERE.parent/'prepare_actual_op5.py')
    for key,row in config['inputs'].items():
        p=Path(row['path']);raw=p.read_bytes();assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
        if str(p) not in selected:selected[str(p)]=('retained-inputs/'+key,p)
    members=[]
    with zipfile.ZipFile(capsule,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,p in sorted(selected.values()):
            before=stamp(p);raw=p.read_bytes();assert stamp(p)==before
            mode=stat.S_IMODE(before[2]);zi=zipfile.ZipInfo(name);zi.create_system=3;zi.external_attr=(stat.S_IFREG|mode)<<16;zi.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(zi,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
            members.append(dict(path=name,source_path=str(p),source_mode=mode,archive_mode=mode,physical=before,**pin(raw)))
    with zipfile.ZipFile(capsule) as z:
        assert len(z.infolist())==len(members) and len({r['path'] for r in members})==len(members)
        for row in members:
            info=z.getinfo(row['path']);raw=z.read(info)
            assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
            assert stat.S_IMODE(info.external_attr>>16)==row['archive_mode']
            assert stamp(Path(row['source_path']))==row['physical']
    report=dict(schema='hepta.uniform-stdout-ordinary-op5-source-custody.v1',status='SOURCE_INPUT_CAPSULE_COMPLETE_READBACK_PASS',native_calls=0,
        actual_op5_executed=False,source_head=config['source_head'],qualification_seconds=180,cleanup_seconds=3,per_target_seconds=20,
        planned_driver_calls=6,planned_normal_compiler_calls=192,whole_cold_qualified=False,performance_claimed=False,
        capsule=pin(capsule.read_bytes()),members=members,all_source_physical_and_bytes_unchanged=True,seconds=time.monotonic()-started)
    raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
    with (HERE/'SOURCE_CUSTODY.json').open('xb') as f:f.write(raw)
    print(json.dumps(dict(status=report['status'],result=pin(raw),capsule=report['capsule'],members=len(members),expanded=sum(r['bytes'] for r in members),seconds=report['seconds'])))

if __name__=='__main__':main()
