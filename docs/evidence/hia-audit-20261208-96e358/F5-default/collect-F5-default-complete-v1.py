#!/usr/bin/env python3
"""Pure-data custody for the completed original F5 default workflow."""
import base64,hashlib,io,json,os,signal,stat,sys,tarfile,time
from pathlib import Path
BASE=Path('/home/qq')
OUT=Path('/home/qq/hia-audit-96e358051fdd-root-F5-default-complete-v1')
SPEC=Path('/home/qq/hia-audit-96e358051fdd-root-F5-default-complete-protocol-v1/METADATA.json')
SPEC_PIN={'bytes': 48799, 'sha256': 'f9afb1a9f27e7a57b06e684e64babc0b60a1d1dcbe507f6723eca10ef3475f33'}
started=time.monotonic()
deadline=started+180.0
def limit():
    if time.monotonic()>=deadline:raise TimeoutError('pure default evidence collector180')
def alarm(signum,frame):raise TimeoutError('pure default evidence collector alarm')
def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def ident(s):
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size,
            s.st_mtime_ns, s.st_ctime_ns]

def take(path):
    limit()
    path = Path(path)
    if not path.is_absolute() or '..' in path.parts:
        raise ValueError('absolute fixed path required')
    directory_fds = []
    fd = None
    try:
        parent = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        directory_fds.append(parent)
        for part in path.parts[1:-1]:
            parent = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                             dir_fd=parent)
            directory_fds.append(parent)
        name = path.name
        before = os.stat(name, dir_fd=parent, follow_symlinks=False)
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                     dir_fd=parent)
        opened = os.fstat(fd)
        if not stat.S_ISREG(opened.st_mode) or opened.st_nlink != 1:
            raise ValueError('evidence must be a single-link regular file')
        if ident(before) != ident(opened) or opened.st_size > 32 * 1024 * 1024:
            raise ValueError('evidence admission identity/size mismatch')
        chunks = []
        while True:
            limit()
            chunk = os.read(fd, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
            if sum(map(len, chunks)) > opened.st_size:
                raise ValueError('evidence grew while reading')
        raw = b''.join(chunks)
        if len(raw) != opened.st_size or ident(os.fstat(fd)) != ident(opened):
            raise ValueError('evidence descriptor changed')
        if ident(os.stat(name, dir_fd=parent, follow_symlinks=False)) != ident(opened):
            raise ValueError('evidence path changed')
        if ident(path.lstat()) != ident(opened):
            raise ValueError('evidence absolute path changed')
        return raw, ident(opened)
    finally:
        if fd is not None:
            os.close(fd)
        for item in reversed(directory_fds):
            os.close(item)

def write_new(path, raw):
    with Path(path).open('xb') as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())

def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2) + '\n').encode()

def stream_pin(path):
    limit();path=Path(path)
    assert path.is_absolute() and path.is_relative_to(BASE) and '..' not in path.parts
    parents=[];fd=None
    try:
        parent=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);parents.append(parent)
        for part in path.parts[1:-1]:
            parent=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=parent);parents.append(parent)
        before=os.stat(path.name,dir_fd=parent,follow_symlinks=False)
        fd=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent);first=os.fstat(fd)
        assert stat.S_ISREG(first.st_mode) and first.st_nlink==1 and 0<first.st_size<=512*1024*1024 and ident(first)==ident(before)
        digest=hashlib.sha256();count=0
        while True:
            limit();chunk=os.read(fd,1024*1024)
            if not chunk:break
            count+=len(chunk);assert count<=first.st_size;digest.update(chunk)
        assert count==first.st_size and ident(os.fstat(fd))==ident(first)==ident(os.stat(path.name,dir_fd=parent,follow_symlinks=False))==ident(path.lstat())
        return {'bytes':count,'sha256':digest.hexdigest()},ident(first)
    finally:
        if fd is not None:os.close(fd)
        for parent in reversed(parents):os.close(parent)

def main():
    assert len(sys.argv)==2 and len(sys.argv[1])==64 and sys.flags.isolated and sys.dont_write_bytecode
    signal.signal(signal.SIGALRM,alarm);signal.alarm(180)
    own,own_id=take(Path(__file__));assert pin(own)['sha256']==sys.argv[1]
    spec_raw,spec_id=take(SPEC);assert pin(spec_raw)==SPEC_PIN
    spec=json.loads(spec_raw);assert len(spec['files'])==67 and len(spec['provided'])==6 and len(spec['streamed_only_wheels'])==4
    OUT.mkdir(mode=0o700,exist_ok=False)
    report={'schema':'hepta.audit.F5-default-complete-control-originals-collector.v1','status':'INCOMPLETE','pure_data_only':True,'product_or_git_execution_count':0,'source_or_product_modified':False,'original_job':spec['original_job'],'collector':pin(own),'spec':pin(spec_raw),'wheel_bodies_in_archive':False}
    try:
        payload={};snapshots={};observations=[]
        for row in spec['files']:
            limit();member=Path(row['member']);path=Path(row['path'])
            assert not member.is_absolute() and '..' not in member.parts and row['member'] not in payload and path.is_relative_to(BASE)
            raw,physical=take(path);assert pin(raw)=={k:row[k] for k in ('bytes','sha256')}
            payload[row['member']]=raw;snapshots[str(path)]=(raw,physical)
            observations.append({'path':row['member'],**pin(raw),'original_physical':physical,'scope':'ACTUAL_PINNED_FILE_COMPLETE_BODY'})
        for row in spec['provided']:
            member=Path(row['member']);assert not member.is_absolute() and '..' not in member.parts and row['member'] not in payload
            raw=base64.b64decode(row['data_base64'],validate=True);assert pin(raw)=={k:row[k] for k in ('bytes','sha256')}
            payload[row['member']]=raw;observations.append({'path':row['member'],**pin(raw),'scope':'EXACT_SUPPLIED_AUTHORITY_OR_REVIEW_BODY'})
        wheel_observations=[]
        for row in spec['streamed_only_wheels']:
            actual,physical=stream_pin(row['path']);assert actual=={k:row[k] for k in ('bytes','sha256')}
            wheel_observations.append({'path':row['path'],**actual,'physical':physical,'scope':'COMPLETE_FILE_STREAM_HASH_NO_BODY_IN_ARCHIVE'})
        wheel_raw=encode({'schema':'hepta.audit.F5-default-four-wheel-complete-stream-observation.v1','observations':wheel_observations,'all_four_pins_identical':len({(x['bytes'],x['sha256']) for x in wheel_observations})==1,'no_product_executed':True})
        payload['WHEEL-STREAM-REVIEW.json']=wheel_raw
        manifest={'schema':'hepta.audit.F5-default-complete-controls-manifest.v1','original_job':spec['original_job'],'source_head':spec['source_head'],'source_tree':spec['source_tree'],'original_file_count':len(observations),'original_bytes':sum(x['bytes'] for x in observations),'files':observations,'wheel_stream_review':pin(wheel_raw),'scope':spec['scope']}
        manifest_raw=encode(manifest);payload['MANIFEST.json']=manifest_raw
        write_new(OUT/'MANIFEST.json',manifest_raw);write_new(OUT/'WHEEL-STREAM-REVIEW.json',wheel_raw)
        archive_path=OUT/'originals.tar.xz'
        with archive_path.open('xb') as archive:
            with tarfile.open(fileobj=archive,mode='w:xz',preset=6) as tf:
                for name,raw in sorted(payload.items()):
                    limit();info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o600;info.mtime=0;tf.addfile(info,io.BytesIO(raw))
            archive.flush();os.fsync(archive.fileno())
        archive_raw,_=take(archive_path)
        with tarfile.open(fileobj=io.BytesIO(archive_raw),mode='r:xz') as tf:
            members=tf.getmembers();assert len(members)==len(payload)==75 and {x.name for x in members}==set(payload)
            for member in members:
                limit();assert member.isfile() and tf.extractfile(member).read()==payload[member.name]
        for path,expected in snapshots.items():assert take(path)==expected
        for row in wheel_observations:
            actual,physical=stream_pin(row['path']);assert actual=={k:row[k] for k in ('bytes','sha256')} and physical==row['physical']
        assert take(SPEC)==(spec_raw,spec_id) and take(Path(__file__))==(own,own_id)
        limit();report.update(status='COMPLETE',original_file_count=73,archive_member_count=75,original_bytes=manifest['original_bytes'],archive=pin(archive_raw),manifest=pin(manifest_raw),wheel_stream_review=pin(wheel_raw),all_control_originals_reread_equal=True,all_four_wheels_streamed_twice_unchanged=True,full_archive_readback_equal=True)
    except BaseException as error:
        report['failure']={'type':type(error).__name__,'message':str(error)}
    finally:
        report['wall_seconds']=time.monotonic()-started;signal.alarm(0);raw=encode(report);write_new(OUT/'RESULT.json',raw);print(json.dumps({'status':report['status'],'result':pin(raw),'archive':report.get('archive')}),flush=True)
    return 0 if report['status']=='COMPLETE' else 1
if __name__=='__main__':raise SystemExit(main())
