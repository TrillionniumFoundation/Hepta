"""Read one immutable original Delivery9 CI artifact. No product execution."""
from __future__ import annotations
import base64, hashlib, io, json, os, stat, sys, time, urllib.error, urllib.parse, urllib.request, zipfile, zlib
from pathlib import Path, PurePosixPath
START=time.monotonic()
DEADLINE=START+300
REPO="TrillionniumFoundation/Hepta"
ARTIFACT=15713678094
RUN=47099452701
HEAD="d24750db04a16e625675a0a7b318b0ebecf74f9a"
SIZE=2869330
SHA="36e354015a4e2b2e1bac65e21db9a854ad14fd09d165c3a04ef3268c4dcea7d9"
ROOT=Path(os.environ["RUNNER_TEMP"])/"delivery9-original-artifact-readback-v1"
def require(ok, why):
    if not ok: raise ValueError(why)
def check():
    require(time.monotonic()<DEADLINE, "original 300 second readback deadline")
def pin(b):
    return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def canonical(v):
    return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def save(name,b):
    check()
    with (ROOT/name).open("xb") as f:
        f.write(b); f.flush(); os.fsync(f.fileno())
    require((ROOT/name).read_bytes()==b,"durable complete readback")
    check()
def unique(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,"duplicate JSON key"); d[k]=v
    return d
def parsed(b):
    return json.loads(b,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError("nonfinite")))
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args): return None
def bounded(response,maximum):
    out=bytearray()
    while True:
        check()
        b=response.read(min(1<<20,maximum+1-len(out)))
        if not b: break
        out.extend(b); require(len(out)<=maximum,"response bound")
    check(); return bytes(out)
def api(path):
    req=urllib.request.Request("https://api.github.com/repos/"+REPO+path,headers={
        "Accept":"application/vnd.github+json","Authorization":"Bearer "+os.environ["GITHUB_TOKEN"],
        "X-GitHub-Api-Version":"2022-11-28"})
    return urllib.request.build_opener(NoRedirect).open(req,timeout=min(30,DEADLINE-time.monotonic()))
def one_suffix(items,suffix):
    values=[(name,b) for name,b in items.items() if name.endswith(suffix)]
    require(len(values)==1,"missing or ambiguous member: "+suffix)
    return values[0]
def main():
    os.umask(0o077); ROOT.mkdir(mode=0o700,exist_ok=False)
    report={"schema":"hepta.delivery9-original-artifact-complete-readback.v1","status":"HOLD",
            "run":RUN,"artifact":ARTIFACT,"product_execution":False}
    result=None
    try:
        check()
        with api("/actions/artifacts/"+str(ARTIFACT)) as r:
            meta=parsed(bounded(r,65536))
        require(meta["id"]==ARTIFACT and meta["size_in_bytes"]==SIZE
                and meta["digest"]=="sha256:"+SHA and meta["expired"] is False
                and meta["workflow_run"]["id"]==RUN and meta["workflow_run"]["head_sha"]==HEAD,
                "immutable artifact API binding")
        try:
            r=api("/actions/artifacts/"+str(ARTIFACT)+"/zip")
        except urllib.error.HTTPError as e:
            require(e.code in (301,302,303,307,308),"artifact redirect status")
            location=e.headers["Location"]
            u=urllib.parse.urlsplit(location)
            require(u.scheme=="https" and u.username is None and u.password is None
                    and u.port in (None,443)
                    and (u.hostname.endswith(".blob.core.windows.net")
                         or u.hostname.endswith(".actions.githubusercontent.com")),
                    "fixed official artifact redirect host")
            # The GitHub token is not forwarded to the object store.
            r=urllib.request.urlopen(urllib.request.Request(location),timeout=min(30,DEADLINE-time.monotonic()))
        with r:
            raw=bounded(r,SIZE)
        require(pin(raw)=={"bytes":SIZE,"sha256":SHA},"complete official archive SHA")
        save("original.zip",raw)
        contents={}; rows=[]; logical=0
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            names=set()
            for info in z.infolist():
                check()
                name=info.filename
                p=PurePosixPath(name)
                require(name and not name.startswith("/") and "\\" not in name
                        and all(x not in ("",".","..") for x in p.parts)
                        and name not in names,"unsafe duplicate archive name")
                names.add(name)
                require(not info.flag_bits&1,"encrypted ZIP member")
                logical+=info.file_size
                require(info.file_size<=64<<20 and logical<=128<<20 and len(names)<=2048,"ZIP logical bounds")
                mode=(info.external_attr>>16)&0xffff
                require(stat.S_IFMT(mode) in (0,stat.S_IFREG,stat.S_IFDIR),"special ZIP payload")
                b=z.read(info)
                require(len(b)==info.file_size,"complete member size")
                rows.append({"name":name,"archive_mode":mode,"crc32":format(info.CRC,"08x"),**pin(b)})
                if not info.is_dir(): contents[name]=b
        _,report_raw=one_suffix(contents,"delivery9-proof-bridge-controls-v1/report.json")
        require(pin(report_raw)=={"bytes":169988,"sha256":"8a9137b5139f8ed9ef2c7a4541d47a997e37d7c3a4fb03b3ac98a5d481228f8b"},"original full report")
        original=parsed(report_raw)
        require(original["status"]=="SOURCE_BRIDGE_AND_ORIGINAL_DELIVERY9_PASS"
                and original["whole_worker_qualified"] is False
                and original["native_product_qualified"] is False,"source-only result scope")
        _,before=one_suffix(contents,"delivery9-proof-bridge-controls-v1/source-before.json")
        _,after=one_suffix(contents,"delivery9-proof-bridge-controls-v1/source-after.json")
        require(before==after and pin(before)==original["source_before"]==original["source_after"],"whole source before and after")
        inv=parsed(before)
        require(len(inv)==8592,"all current physical sources")
        _,result=one_suffix(contents,"original-delivery-nine/result.json")
        require(pin(result)==original["original_result"],"whole original nine result")
        nine=parsed(result)
        require(nine["passed"] is True and nine["returncode"]==0
                and nine["reported_tests"]==nine["expected_tests"]==9
                and nine["original_timeout_seconds"]==900 and nine["timed_out"] is False
                and nine["source_preparation"]["terminal_reread_identical"] is True,
                "unchanged original nine admission")
        require(nine["source_preparation"]["delivery_source9_history"]==original["complete_delivery_chain"],
                "complete original three-level source relation")
        streams=[]
        for command in original["commands"]:
            for suffix in ("stdout","stderr"):
                name,b=one_suffix(contents,"delivery9-proof-bridge-controls-v1/"+command["label"]+"."+suffix)
                require(pin(b)==command[suffix],"full command stream binding")
                streams.append({"path":name,**pin(b),"text":b.decode("utf-8")})
        for suffix,p in {
            "observer/tools/hia_delivery_source9_history.py":{"bytes":14124,"sha256":"3e9603c14433c676a1e957edad98eafbb673693a64b5c100eab3a9b8ddcea69b"},
            "observer/tests/test_hia_delivery_source9_proof_caller.py":{"bytes":10573,"sha256":"6b9ea456ea39a5ccb10a1a1424d6c68cc3242afb53a5c38efec92b690b8068af"},
        }.items():
            _,b=one_suffix(contents,suffix); require(pin(b)==p,"complete executed candidate source")
        _,test_stderr=one_suffix(contents,"original-delivery-nine/tests.stderr")
        require(b"Ran 9 tests" in test_stderr and test_stderr.rstrip().endswith(b"OK"),"all original nine tests")
        save("original-result.zlib",zlib.compress(result,9))
        report.update(status="COMPLETE_ORIGINAL_ARTIFACT_READBACK_PASS",
            archive=pin(raw),members=rows,member_count=len(rows),logical_bytes=logical,
            complete_source_before=pin(before),complete_source_after=pin(after),
            original_report=pin(report_raw),original_nine_result=pin(result),
            original_nine_stderr={"text":test_stderr.decode(),**pin(test_stderr)},
            complete_streams=streams,original_scope=original["original_result_scope"],
            source_changed=False,elapsed_seconds=time.monotonic()-START)
    except BaseException as e:
        report["error_type"]=type(e).__name__
        report["error"]=str(e) if not isinstance(e,urllib.error.URLError) else "bounded official transport failed"
        report["elapsed_seconds"]=time.monotonic()-START
    check()
    report_raw=canonical(report); save("readback.json",report_raw)
    print("DELIVERY9_ARTIFACT_PACKET "+json.dumps({"report_pin":pin(report_raw),"report":report},sort_keys=True),flush=True)
    check()
    if report["status"]!="COMPLETE_ORIGINAL_ARTIFACT_READBACK_PASS": return 1
    payload=base64.b64encode(zlib.compress(result,9)).decode("ascii")
    for offset in range(0,len(payload),24000):
        check(); print("DELIVERY9_ORIGINAL_RESULT_ZLIB "+json.dumps({"offset":offset,"total":len(payload),"part":payload[offset:offset+24000]},sort_keys=True),flush=True)
    check()
    return 0
if __name__=="__main__": raise SystemExit(main())
