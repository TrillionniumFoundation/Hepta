"""Complete transport readback of the two original Fn0a967 producer artifacts.
This observer does not execute a compiler or grant source/cold/install qualification.
"""
import argparse, hashlib, io, json, os, signal, stat, time, traceback, urllib.request, zipfile, tarfile
from pathlib import Path, PurePosixPath

def pairs(rows):
    out={}
    for key,value in rows:
        if key in out: raise ValueError("duplicate JSON key")
        out[key]=value
    return out
def js(raw): return json.loads(raw,object_pairs_hook=pairs)
def pin(raw): return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def identity(info):
    return [info.st_dev,info.st_ino,info.st_mode,info.st_uid,info.st_gid,info.st_nlink,info.st_size,info.st_mtime_ns,info.st_ctime_ns]
def check_path(path):
    path=Path(path)
    assert path.is_absolute() and ".." not in path.parts
    for p in [*reversed(path.parents),path]:
        if p.exists() or p.is_symlink(): assert not p.is_symlink(), str(p)
    return path
def write(path,raw,mode=0o600):
    check_path(path.parent)
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
    try:
        with os.fdopen(fd,"wb",closefd=False) as f: f.write(raw);f.flush();os.fchmod(fd,mode);os.fsync(fd)
    finally: os.close(fd)
    assert path.read_bytes()==raw and stat.S_IMODE(path.stat().st_mode)==mode
def dump(path,value):write(path,(json.dumps(value,indent=2)+"\n").encode())
def timeout(_signum,_frame):raise TimeoutError("original transport observer 300-second limit")
def opened(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    info=os.fstat(fd)
    assert stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_uid==os.geteuid()
    return os.fdopen(fd,"rb"),identity(info)
def main():
    assert __debug__
    ap=argparse.ArgumentParser();ap.add_argument("--input",required=True);args=ap.parse_args()
    started=time.monotonic();signal.signal(signal.SIGALRM,timeout);signal.alarm(300)
    request_path=check_path(Path(args.input))
    request_raw=request_path.read_bytes();request=js(request_raw)
    root=check_path(Path(request["output"]));root.mkdir(mode=0o700,parents=False,exist_ok=False)
    report={"schema":"hepta.Fn0a967.original-artifact-transport.v1","passed":False,
        "head":request["head"],"run":request["run"],"input_pin":pin(request_raw),
        "source_native_manifest_qualified":False,"whole_cold_qualified":False,
        "whole_native_delivery_qualified":False,"compiler_executed":False}
    handles=[];zips={}
    try:
        assert request["head"]=="0a967306381807f0f8fe6c5b40f4a1d4dc9cdbf1" and request["run"]==47057505440
        artifacts=request["artifacts"];assert len(artifacts)==2
        inv={};archives={}
        for row in artifacts:
            kind=row["kind"];assert kind in ("delivery","evidence") and kind not in inv
            meta=row["official"]
            assert meta["workflow_run"]["head_sha"]==request["head"] and meta["workflow_run"]["id"]==request["run"]
            path=root/(kind+".zip");digest=hashlib.sha256();size=0
            with urllib.request.urlopen(row["download_url"],timeout=min(60,max(1,300-(time.monotonic()-started)))) as src:
                fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
                with os.fdopen(fd,"wb") as dest:
                    while True:
                        block=src.read(1<<20)
                        if not block:break
                        size+=len(block);assert size<=meta["size_in_bytes"]
                        digest.update(block);dest.write(block)
                    dest.flush();os.fsync(dest.fileno())
            assert size==meta["size_in_bytes"] and "sha256:"+digest.hexdigest()==meta["digest"]
            stream,version=opened(path);handles.append(stream)
            assert hashlib.file_digest(stream,"sha256").hexdigest()==digest.hexdigest()
            assert identity(os.fstat(stream.fileno()))==version
            stream.seek(0);archive=zipfile.ZipFile(stream);zips[kind]=archive;entries={}
            for member in archive.infolist():
                name=member.filename;posix=PurePosixPath(name)
                assert name not in entries and not member.is_dir() and not posix.is_absolute()
                assert ".." not in posix.parts and not stat.S_ISLNK(member.external_attr>>16)
                with archive.open(member) as data:sha=hashlib.file_digest(data,"sha256").hexdigest()
                entries[name]={"bytes":member.file_size,"sha256":sha,"crc32":member.CRC,"zip_mode":member.external_attr>>16}
            inv[kind]=entries
            archives[kind]={"artifact_id":meta["id"],"bytes":size,"sha256":digest.hexdigest(),"fd_identity":version}
        def read(kind,name):
            raw=zips[kind].read(name);assert all(pin(raw)[k]==inv[kind][name][k] for k in ("bytes","sha256"));return raw
        delivery_raw=read("delivery","delivery-manifest.json")
        assert delivery_raw==read("evidence","delivery-manifest.json")
        delivery=js(delivery_raw)
        assert delivery["passed"] is True and delivery["source_derivation_only"] is True
        assert delivery["source"]=={"head":request["head"],"tree":"bf80adabbafa196bdc037ec42bd2889417390030","tracked_status":""}
        assert int(delivery["github_run_id"])==request["run"]
        assert all(delivery[k] is False for k in ("whole_cold_qualified","whole_native_delivery_qualified","historical_qualification_reused","production_authority_changed"))
        bootstrap=("hia-seed-assembly","hia-seed-projector","hia-seed-backend","hia-seed-filter-pack","hia-cold-qualification-driver","hia-independent-subprocess","hia-cold-process-owner","hia-cold-build")
        allowed={"native/bootstrap/linux-x86_64/bin/"+n for n in bootstrap}
        allowed|={"native/bootstrap/linux-x86_64/manifest.json","native/frontend/linux-x86_64/manifest.json","native/frontend/linux-x86_64/sources.hiasxm","native/frontend/linux-x86_64/bin/hia-native-distribution","native/frontend/linux-x86_64/bin/hia-subprocess-wheel"}
        assert set(delivery["files"])==allowed and len(allowed)==13
        tarraw=read("delivery","delivery.tar");assert pin(tarraw)==delivery["archive"]
        with tarfile.open(fileobj=io.BytesIO(tarraw),mode="r:") as tar:
            members=tar.getmembers();assert len(members)==13 and {m.name for m in members}==allowed
            for member in members:
                assert member.isfile() and not member.issym() and not member.islnk()
                data=tar.extractfile(member).read();expected=delivery["files"][member.name]
                assert pin(data)=={k:expected[k] for k in ("bytes","sha256")} and member.mode==expected["mode"]
                assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==expected["git_blob"]
                assert expected["git_mode"]==("100755" if member.mode&0o111 else "100644")
                write(root/"delivery-files"/member.name,data,member.mode)
        selected=set(delivery["reports"])|{
            "source-identity.json","ci-outcomes.json","delivery-manifest.json",
            "build/toolchain/process-owner.receipt","build/toolchain/build.receipt",
            "preparation/source-manifest.json","preparation/source-manifest.hiasxm",
            "source-input/report.json","source-input/source-manifest.hiasxm",
            "direct-edge-native/qualification.json",
            "frontend/construction-1/report.json","frontend/construction-2/report.json",
            "digest-memo-native-frame/qualification.json",
            "digest-memo-native-frame/construction/current-source-producer.json",
            "digest-memo-native-frame/construction/construction.json",
            "digest-memo-source-tests.log","digest-memo-native-frame.log"}
        for name in selected:
            data=read("evidence",name)
            if name in delivery["reports"]:assert pin(data)==delivery["reports"][name]
            write(root/"selected"/name,data)
        assert read("evidence","ci-outcomes.json")==read("delivery","ci-outcomes.json")
        for kind,stream in zip(zips,handles):
            original=archives[kind];assert identity(os.fstat(stream.fileno()))==original["fd_identity"]
            stream.seek(0);assert hashlib.file_digest(stream,"sha256").hexdigest()==original["sha256"]
            assert identity(os.fstat(stream.fileno()))==original["fd_identity"]==identity((root/(kind+".zip")).lstat())
        elapsed=time.monotonic()-started;assert elapsed<=300
        report.update({"passed":True,"elapsed_seconds":elapsed,"archives":archives,
          "member_counts":{k:len(v) for k,v in inv.items()},
          "decoded_bytes":sum(row["bytes"] for rows in inv.values() for row in rows.values()),
          "complete_member_crc_and_sha256_verified":True,
          "delivery_files":delivery["files"],"selected_report_count":len(selected),
          "qualification_scope":"complete original artifact transport and 13-byte delivery; source-map and owner semantics remain unqualified"})
        dump(root/"member-pins.json",inv);dump(root/"report.json",report)
        print(json.dumps({k:v for k,v in report.items() if k not in ("delivery_files","archives")},sort_keys=True),flush=True)
        if time.monotonic()-started>300:raise TimeoutError("original transport durable output exceeded 300 seconds")
    except BaseException as error:
        report.update({"passed":False,"error_type":type(error).__name__,"error":str(error),"elapsed_seconds":time.monotonic()-started,"traceback":traceback.format_exc()})
        dump(root/"failure.json",report);print(json.dumps({"passed":False,"error_type":type(error).__name__,"report":str(root/"failure.json")}))
        raise
    finally:
        for z in zips.values():z.close()
        for f in handles:f.close()
        signal.alarm(0)
if __name__=="__main__":main()
