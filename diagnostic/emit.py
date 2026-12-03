"""Emit every diagnostic file compressed, retaining complete byte identities."""
from pathlib import Path
import base64,hashlib,json,stat,zlib
ROOT=Path(__file__).resolve().parent
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def main():
    files={}
    for path in sorted(ROOT.rglob("*")):
        if path.is_dir():continue
        before=path.lstat();assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and path.resolve()==path
        raw=path.read_bytes();assert before==path.lstat() and len(raw)==before.st_size
        files[path.relative_to(ROOT).as_posix()]={**pin(raw),"mode":before.st_mode&0o777,"base64":base64.b64encode(raw).decode()}
    raw=(json.dumps({"schema":"hepta.nm-target-complete-custody.v1","files":files},sort_keys=True,separators=(",",":"))+"\n").encode()
    packed=zlib.compress(raw,9)
    print("HIA_NM_TARGET_CUSTODY_PIN "+json.dumps({"logical":pin(raw),"zlib":pin(packed)},sort_keys=True),flush=True)
    print("HIA_NM_TARGET_CUSTODY_ZLIB_BASE64 "+base64.b64encode(packed).decode(),flush=True)
if __name__=="__main__":main()
