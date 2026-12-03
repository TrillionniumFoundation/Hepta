"""Retain full diagnostic files in a hash-bound log package."""
from pathlib import Path
import base64,hashlib,json,os,stat
ROOT=Path(__file__).resolve().parent
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def main():
    files={}
    for path in sorted(ROOT.rglob("*")):
        if path.is_dir():continue
        before=path.lstat()
        assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and path.resolve()==path
        raw=path.read_bytes();after=path.lstat()
        assert before==after and len(raw)==before.st_size
        assert len(raw)<=2<<20
        files[path.relative_to(ROOT).as_posix()]={**pin(raw),"mode":before.st_mode&0o777,"base64":base64.b64encode(raw).decode()}
    value={"schema":"hepta.nm-ci-diagnostic-complete-custody.v1","files":files,
           "qualification":False,"includes_complete_input_sources":True}
    raw=(json.dumps(value,sort_keys=True,separators=(",",":"))+"\n").encode()
    assert len(raw)<2<<20
    print("HIA_NM_DIAGNOSTIC_CUSTODY_PIN "+json.dumps(pin(raw),sort_keys=True),flush=True)
    print("HIA_NM_DIAGNOSTIC_CUSTODY_BASE64 "+base64.b64encode(raw).decode(),flush=True)
if __name__=="__main__":main()
