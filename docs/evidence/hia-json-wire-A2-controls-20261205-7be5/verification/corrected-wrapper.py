import os,sys,json,base64,stat,time,subprocess
from pathlib import Path
from hashlib import sha256
os.umask(0o077)
packet=json.loads(sys.stdin.buffer.read())
out=Path("/home/qian-qi/hia-common-7be5-20261205/json-wire-A2-published-evidence-v2")
out.mkdir(mode=0o700)
def write(relative,data,expected):
    assert sha256(data).hexdigest()==expected,relative
    path=out/relative
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data);stream.flush();os.fsync(stream.fileno())
    assert path.read_bytes()==data,relative
for row in packet["files"]:
    write(row["path"],row["content"].encode("ascii"),row["sha256"])
manifest=json.loads((out/"manifest.json").read_bytes())
original=manifest["archives"][0]
source=Path("/home/qian-qi/hia-common-7be5-20261205/json-wire-A2-evidence-v1")
source_pins={}
def stamp(value):
    return [value.st_dev,value.st_ino,value.st_mode,value.st_nlink,value.st_size,value.st_mtime_ns,value.st_ctime_ns]
def checked_source(name,expected):
    path=source/name
    before=path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
    descriptor=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        with os.fdopen(descriptor,"rb") as stream:
            raw=stream.read()
            assert stamp(os.fstat(stream.fileno()))==stamp(before)
    except: raise
    assert stamp(path.lstat())==stamp(before) and sha256(raw).hexdigest()==expected
    source_pins[name]=stamp(before)
    return raw
for name in ("report.json","files.json"):
    row=next(row for row in manifest["metadata"] if row["path"]=="original/"+name)
    write(row["path"],checked_source(name,row["sha256"]),row["sha256"])
raw=checked_source("complete-original-records.tar.xz",original["archive"]["sha256"])
assert len(raw)==original["archive"]["bytes"]
offset=0
for row in original["parts"]:
    part=raw[offset:offset+row["bytes"]];offset+=row["bytes"]
    write(row["path"],part,row["sha256"])
assert offset==len(raw)
del raw
for row in packet["supplement_parts"]:
    write(row["path"],base64.b64decode(row["base64"],validate=True),row["sha256"])
started=time.monotonic()
result=subprocess.run([sys.executable,"-I","-S",str(out/"verify.py")],cwd=out,env={},capture_output=True,timeout=120)
(out/"VERIFY.stdout").write_bytes(result.stdout)
(out/"VERIFY.stderr").write_bytes(result.stderr)
for name,before in source_pins.items():
    assert stamp((source/name).lstat())==before,name
report={"schema":"hepta.hia.A2-published-evidence-independent-verification.v1","exit":result.returncode,
"elapsed_seconds":time.monotonic()-started,"source":"f015e336b20b7a9f3c007fae892e4a7c4984fdaf",
"evidence_commit":"517c9d9ee2d0a863b924e284922cfbf46f441e56",
"stdout":{"bytes":len(result.stdout),"sha256":sha256(result.stdout).hexdigest()},
"stderr":{"bytes":len(result.stderr),"sha256":sha256(result.stderr).hexdigest()},
"original_archive_and_metadata_stamps_unchanged":True,"stamp_fields":["device","inode","mode","link_count","size","mtime_ns","ctime_ns"],"initial_wrapper_atime_comparison_failure_retained":"1a2475944e3-e37d-10fab","same_native_install_qualified":False}
(out/"VERIFY.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
print(json.dumps(report,sort_keys=True))
sys.stdout.flush()
sys.exit(result.returncode)
