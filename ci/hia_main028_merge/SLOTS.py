"""Replay the three original ordinary-profile source renderers."""
from __future__ import annotations
import argparse, hashlib, json, os, stat, sys, traceback
from pathlib import Path

def require(value, message):
    if not value:
        raise ValueError(message)
def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+"\n").encode()
def pin(raw):
    return {"bytes":len(raw), "sha256":hashlib.sha256(raw).hexdigest(),
            "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def create(path, raw):
    with path.open("xb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
FIELDS=("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns")
def identity(path):
    return {key:getattr(path.lstat(),key) for key in FIELDS}
def regular(path):
    before=path.lstat(); physical=identity(path)
    require(stat.S_ISREG(before.st_mode) and before.st_nlink==1
            and stat.S_IMODE(before.st_mode)==0o644, "original slot custody differs")
    raw=path.read_bytes()
    require(identity(path)==physical and len(raw)==before.st_size, "slot changed during capture")
    return raw
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--mode", choices=("write","check"), required=True)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--report", type=Path, required=True)
    a=p.parse_args(); root=a.source.resolve(strict=True)
    require(Path.cwd()==root, "exact source cwd required")
    sys.path.insert(0,str(root))
    report={"schema":"hepta.audit.original-three-slot-replay.v1",
            "mode":a.mode,"profile":"original-ordinary","status":"FAIL","slots":[]}
    try:
        from tools import hia_selfhost_contract as contract
        from tools import generate_hia_current_native_source_authority as authority
        from tools import generate_hia_current_release_inventory as inventory
        from tools import generate_hia_source_release_cold_admit as cold
        def native_authority():
            raw,record=authority.generated(root)
            require(type(raw) is bytes and type(record) is dict, "original authority interface differs")
            return raw,record
        def release_inventory():
            paths=tuple(sorted((*contract._source_paths(root),contract.CONTRACT_PATH)))
            raw=inventory.generate(paths)
            require(type(raw) is bytes, "original inventory interface differs")
            return raw,{"paths":list(paths)}
        def ordinary_cold():
            text,record=cold.render(root)
            require(type(text) is str and type(record) is dict, "original ordinary cold renderer differs")
            return text.encode("utf-8"),record
        renderers=(("docs/HIA_NATIVE_SOURCE_AUTHORITY.json",native_authority),
                   ("examples/hia_bootstrap/source_current_release_inventory.hepta",release_inventory),
                   ("examples/hia_bootstrap/source_release_cold_admit.hepta",ordinary_cold))
        for name,renderer in renderers:
            raw,record=renderer()
            path=root/name; before=regular(path)
            if a.mode=="write":
                with path.open("wb") as stream:
                    stream.write(raw); stream.flush(); os.fsync(stream.fileno())
            actual=regular(path)
            require(actual==raw, "complete original slot replay differs: "+name)
            report["slots"].append({"path":name,"before":pin(before),"rendered":pin(raw),
                                    "actual":pin(actual),"record":record,"bytes_equal":True})
        require(len(report["slots"])==3, "complete three-slot domain required")
        report["status"]="PASS"
    except BaseException as error:
        report["error"]={"type":type(error).__name__,"message":str(error)}
        report["traceback"]=traceback.format_exc()
    finally:
        create(a.report,wire(report))
    return 0 if report["status"]=="PASS" else 1
if __name__=="__main__":
    raise SystemExit(main())
