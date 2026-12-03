"""Retain complete bounded reports and streams without changing native outcomes."""
import base64,gzip,hashlib,io,json,os,stat,sys,tarfile,time
from pathlib import Path
start=time.monotonic();deadline=start+45
root=Path(sys.argv[1]).absolute()
def check():
    if time.monotonic()>=deadline:raise TimeoutError("outcome export 45 seconds")
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def stamp(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
paths=[]
for phase in ("restore","owner-controls","construct","compare"):
    for suffix in ("stdout","stderr"):
        path=root/(phase+"."+suffix)
        if path.exists():paths.append(path)
    directory=root/phase
    if directory.exists():
        assert directory.is_dir() and not directory.is_symlink()
        for name in ("restoration-report.json","restoration-failure.json","report.json","failure.json"):
            path=directory/name
            if path.exists():paths.append(path)
members=[];raws={};total=0
for path in paths:
    check();relative=str(path.relative_to(root));assert ".." not in Path(relative).parts
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        before=os.fstat(fd)
        assert stat.S_ISREG(before.st_mode) and before.st_uid==os.getuid() and before.st_nlink==1 and before.st_size<=16<<20
        chunks=[];amount=0
        while True:
            check();chunk=os.read(fd,65536)
            if not chunk:break
            chunks.append(chunk);amount+=len(chunk);assert amount<=16<<20
        raw=b"".join(chunks)
        assert len(raw)==before.st_size and stamp(before)==stamp(os.fstat(fd))==stamp(path.lstat())
    finally:os.close(fd)
    total+=len(raw);assert total<=64<<20
    members.append({"path":relative,"mode":stat.S_IMODE(before.st_mode),**pin(raw)});raws[relative]=raw
buffer=io.BytesIO()
with tarfile.open(fileobj=buffer,mode="w",format=tarfile.USTAR_FORMAT) as tar:
    for item in members:
        check();entry=tarfile.TarInfo(item["path"]);entry.size=item["bytes"];entry.mode=item["mode"]
        tar.addfile(entry,io.BytesIO(raws[entry.name]))
packed=gzip.compress(buffer.getvalue(),compresslevel=6,mtime=0);assert len(packed)<=2<<20
with tarfile.open(fileobj=io.BytesIO(packed),mode="r:gz") as tar:
    assert len(tar.getmembers())==len(members)
    for entry,item in zip(tar.getmembers(),members):
        check();assert entry.isfile() and entry.name==item["path"] and entry.mode==item["mode"]
        assert tar.extractfile(entry).read()==raws[entry.name]
target=root/"complete-small-outcomes.tar.gz"
with target.open("xb") as stream:
    os.fchmod(stream.fileno(),0o600);stream.write(packed);stream.flush();os.fsync(stream.fileno())
assert target.read_bytes()==packed
for item in members:
    if item["path"] in ("restore/restoration-report.json","owner-controls/report.json","construct/report.json","compare/report.json"):
        value=json.loads(raws[item["path"]])
        if item["path"]=="compare/report.json":
            print("FOUR_GET_COMPLETE_COMPARISON_SUMMARY "+json.dumps({k:value[k] for k in ("schema","status","mode","work_seconds","per_call_seconds","cleanup_seconds","whole_cold_qualified","statistical_stability_claimed","RSS_measured","arms","images","A_A_control_is_exact_same_bytes","elapsed_seconds","exchange_archive")},sort_keys=True),flush=True)
        else:
            assert item["bytes"]<=256<<10
            print("FOUR_GET_COMPLETE_SMALL_REPORT "+json.dumps({"member":item,"content_base64":base64.b64encode(raws[item["path"]]).decode()},sort_keys=True),flush=True)
print("FOUR_GET_COMPLETE_OUTCOME_ARCHIVE "+json.dumps({"schema":"hepta.four-get-inline.complete-outcomes.v1","retention_complete":True,"does_not_reclassify_any_stage":True,"members":members,"decoded_bytes":total,"archive":{**pin(packed),"base64":base64.b64encode(packed).decode()}},sort_keys=True),flush=True)
check()
