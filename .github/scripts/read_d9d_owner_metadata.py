"""Read original owner metadata from three already fully verified artifact exports.

This independent read-only observer never runs a compiler, native executable,
cold gate, original producer, or installation. It validates every outer ZIP
member and retains all selected original bytes before interpreting owner fields.
"""
import argparse,base64,binascii,hashlib,json,os,pathlib,signal,stat,struct,subprocess,sys,time,urllib.error,urllib.parse,urllib.request,zipfile
CASES={
  "formal": {
    "artifact_id": 15691227646,
    "name": "D9d-original-formal-complete-readback",
    "bytes": 140959701,
    "sha256": "a573785a7333354076ddd50e79fc0ba0c1edbb2d41f71ab7d4f22a94c0f79ef0",
    "job_id": 144053568207,
    "report": {
      "bytes": 25709,
      "sha256": "6e935fcc951e42ca59c7100a57bfadeac6e0106c3711f2e16754b724fd757c8a"
    },
    "original_failed_job": 144032450776,
    "original_artifact": {
      "bytes": 363345797,
      "sha256": "b7043cfd24d33f4bf2b86e09712f9c42f7e376a2c768b30ce68a20e901fe68a3"
    },
    "physical_phase_export": {
      "index": {
        "bytes": 20559,
        "sha256": "55f028de0e4d0ce36915de573eb05f3e739f6abab6cf493f5f46435e3fc81922"
      },
      "members": 48,
      "scope": "complete original physical journals and plans; no replay or semantic qualification",
      "zip": {
        "bytes": 139281892,
        "sha256": "08bc5306e73c165668b1f6541a9a074096e0c48715e9004a7c107c142c8b418b"
      }
    }
  },
  "verified": {
    "artifact_id": 15690953111,
    "name": "D9d-original-verified-complete-readback",
    "bytes": 121296576,
    "sha256": "5ca44719e017aa14c9eae908ec1daf4d9485f60f89cc33de9295df8e87ba7ef3",
    "job_id": 144053568654,
    "report": {
      "bytes": 25823,
      "sha256": "8048dd3db72fb11c10fecfca004aa7d5e154eaa1221fa31d2c8ee80997597fc3"
    },
    "original_failed_job": 144032450618,
    "original_artifact": {
      "bytes": 320589605,
      "sha256": "6700fccfef270cdb8ca78cd8dde3cd6e5c804624b62e2537db3ff0a1308b6c66"
    },
    "physical_phase_export": {
      "index": {
        "bytes": 15368,
        "sha256": "16da13ebb0862882f0009bef70eb65b0ab729050c2e9bbfe7c9fb2a504152f0b"
      },
      "members": 35,
      "scope": "complete original physical journals and plans; no replay or semantic qualification",
      "zip": {
        "bytes": 119812921,
        "sha256": "ffbeef8e3fb053788de61cdee07725a4ee19f439c0e6dbc9563c5e22106d2cb6"
      }
    }
  },
  "core": {
    "artifact_id": 15691827758,
    "name": "D9d-original-core-complete-readback",
    "bytes": 116337430,
    "sha256": "af991763efd4e8116adaa3480caed5a2b5a17ec35ccdb17f13e6b6b278b86f2a",
    "job_id": 144053568426,
    "report": {
      "bytes": 82538,
      "sha256": "af1cd11a9c834a85dafeb2cc8168dbf004ac638874493dc96721092e3c7dcffe"
    },
    "original_failed_job": 144032451781,
    "original_artifact": {
      "bytes": 308963364,
      "sha256": "dec8faeb1c02dc490bfd613308f94ae89bc4a184e57c041edaf63f45eba56021"
    },
    "physical_phase_export": {
      "index": {
        "bytes": 13702,
        "sha256": "826e940d7342e411746888a552802663ffee0bcbf6ee8a384c56f5e44eec3768"
      },
      "members": 33,
      "scope": "complete original physical journals and plans; no replay or semantic qualification",
      "zip": {
        "bytes": 114774357,
        "sha256": "33d4b97b4600b1d203eaaefa778fcb719e5f2886b2356b9bc81ddbcdbcd43c8a"
      }
    }
  }
}
REPOSITORY="TrillionniumFoundation/Hepta"
D="9dced38eee480f073d9692d9c09424292e5a52c1"
D_TREE="d8982e2b9280e7519090edb88a467eb820b52fbf"
EXPORT_COMMIT="b42a69c02dd5d6754aee3f328e2ce4d64c58210e"
EXPORT_RUN=47048324794
ALLOWED_FILES={".github/scripts/read_d9d_owner_metadata.py",".github/scripts/test_d9d_owner_metadata.py",".github/workflows/hia-d9d-owner-metadata.yml","README.md"}
START=time.monotonic()
DEADLINE=START+300
def check():
    if time.monotonic()>=DEADLINE:raise TimeoutError("original evidence metadata observation 300 seconds")
def alarm(signum,frame):raise TimeoutError("original evidence metadata observation 300 seconds")
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def pairs(items):
    result={}
    for key,value in items:
        if key in result:raise ValueError("duplicate JSON key")
        result[key]=value
    return result
def parse(raw):return json.loads(raw,object_pairs_hook=pairs)
def stamp(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def owned_open(path,maximum):
    path=pathlib.Path(path)
    if not path.is_absolute() or ".." in path.parts:raise ValueError("absolute path without dotdot required")
    fds=[os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)]
    try:
        for part in path.parts[1:-1]:
            fds.append(os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fds[-1]))
        fds.append(os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=fds[-1]))
        st=os.fstat(fds[-1])
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_uid!=os.getuid() or not 0<=st.st_size<=maximum:raise ValueError("bounded owned single-link regular file required")
        return path,fds,stamp(st)
    except BaseException:
        for fd in reversed(fds):os.close(fd)
        raise
def validate(item):
    path,fds,version=item
    if stamp(os.fstat(fds[-1]))!=version or stamp(os.stat(path.name,dir_fd=fds[-2],follow_symlinks=False))!=version:raise ValueError("admitted file identity changed")
def close(item):
    for fd in reversed(item[1]):os.close(fd)
def hash_fd(fd):
    os.lseek(fd,0,os.SEEK_SET);digest=hashlib.sha256();size=0
    while True:
        check();part=os.read(fd,1<<20)
        if not part:break
        size+=len(part);digest.update(part)
    return {"bytes":size,"sha256":digest.hexdigest()}
def read(path,maximum=16<<20):
    item=owned_open(path,maximum)
    try:
        parts=[]
        while True:
            check();part=os.read(item[1][-1],1<<20)
            if not part:break
            parts.append(part)
        result=b"".join(parts);validate(item)
        if len(result)!=item[2][5]:raise ValueError("complete file extent differs")
        return result
    finally:close(item)
def save(path,raw):
    if not isinstance(raw,bytes):raw=(json.dumps(raw,sort_keys=True,indent=2)+"\n").encode()
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        view=memoryview(raw)
        while view:
            check();n=os.write(fd,view)
            if n<=0:raise OSError("short write")
            view=view[n:]
        os.fsync(fd)
    finally:os.close(fd)
    if read(path,max(len(raw),1))!=raw:raise ValueError("durable metadata bytes differ")
    return pin(raw)
def git(root,*args):
    check()
    raw=subprocess.check_output(["git","--no-replace-objects","-C",str(root),*args],
        timeout=max(.001,min(20,DEADLINE-time.monotonic())),
        env={**os.environ,"GIT_NO_LAZY_FETCH":"1","GIT_ALLOW_PROTOCOL":"","GIT_TERMINAL_PROMPT":"0"})
    check();return raw
def source_identity(root):
    head=git(root,"rev-parse","HEAD").decode().strip()
    tree=git(root,"rev-parse","HEAD^{tree}").decode().strip()
    if head!=os.environ["GITHUB_SHA"] or git(root,"status","--porcelain")!=b"":raise ValueError("clean exact observer source required")
    files={}
    for line in git(root,"ls-tree","-rz","HEAD").split(b"\0"):
        if not line:continue
        metadata,name=line.split(b"\t",1);mode,kind,oid=metadata.decode().split();name=name.decode()
        if name not in ALLOWED_FILES or mode!="100644" or kind!="blob":raise ValueError("exact observer source domain")
        raw=read(root/name);item=owned_open(root/name,len(raw))
        try:
            if stat.S_IMODE(os.fstat(item[1][-1]).st_mode)!=0o644:raise ValueError("observer source mode")
            if hash_fd(item[1][-1])!=pin(raw):raise ValueError("observer source changed")
            validate(item)
        finally:close(item)
        blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        if blob!=oid:raise ValueError("observer Git blob differs")
        files[name]={**pin(raw),"git_blob":blob,"mode":"100644"}
    if set(files)!=ALLOWED_FILES:raise ValueError("observer source set incomplete")
    return {"head":head,"tree":tree,"files":files}
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):return None
def api(endpoint,redirect=False):
    check()
    req=urllib.request.Request("https://api.github.com/repos/"+REPOSITORY+"/"+endpoint,
        headers={"Authorization":"Bearer "+os.environ["GITHUB_TOKEN"],
                 "Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"hepta-original-evidence-metadata-reader"})
    opener=urllib.request.build_opener(NoRedirect())
    try:
        with opener.open(req,timeout=max(.001,min(30,DEADLINE-time.monotonic()))) as stream:
            if redirect:raise ValueError("artifact redirect required")
            raw=stream.read((2<<20)+1)
            if len(raw)>2<<20:raise ValueError("bounded API response exceeded")
            check();return parse(raw)
    except urllib.error.HTTPError as error:
        if not redirect or error.code!=302:raise RuntimeError("GitHub metadata status "+str(error.code)) from None
        url=error.headers.get("Location","");p=urllib.parse.urlparse(url)
        if p.scheme!="https" or p.username or p.password or p.port not in (None,443) or not p.hostname or not (p.hostname.endswith(".blob.core.windows.net") or p.hostname.endswith(".actions.githubusercontent.com") or p.hostname.endswith(".githubusercontent.com")):raise ValueError("artifact redirect host outside explicit read domain")
        return url
def admit_api(case):
    expected=CASES[case]
    run=api("actions/runs/"+str(EXPORT_RUN))
    job=api("actions/jobs/"+str(expected["job_id"]))
    meta=api("actions/artifacts/"+str(expected["artifact_id"]))
    if (run.get("id")!=EXPORT_RUN or run.get("head_sha")!=EXPORT_COMMIT or run.get("status")!="completed"
        or run.get("conclusion")!="success" or run.get("run_attempt")!=1 or run.get("repository",{}).get("id")!=1432132756):
        raise ValueError("actual complete export run identity differs")
    if job.get("run_id")!=EXPORT_RUN or job.get("head_sha")!=EXPORT_COMMIT or job.get("status")!="completed" or job.get("conclusion")!="success" or job.get("run_attempt")!=1:raise ValueError("actual successful export job differs")
    if (meta.get("id")!=expected["artifact_id"] or meta.get("name")!=expected["name"]
        or meta.get("size_in_bytes")!=expected["bytes"] or meta.get("digest")!="sha256:"+expected["sha256"]
        or meta.get("expired") is not False or meta.get("workflow_run",{}).get("id")!=EXPORT_RUN
        or meta.get("workflow_run",{}).get("head_sha")!=EXPORT_COMMIT):raise ValueError("official exported artifact identity differs")
    return {"run":run,"job":job,"artifact":meta},api("actions/artifacts/"+str(expected["artifact_id"])+"/zip",True)
def download(url,path,expected):
    # The API bearer token is intentionally absent from this separate opener.
    request=urllib.request.Request(url,headers={"User-Agent":"hepta-original-evidence-metadata-reader"})
    opener=urllib.request.build_opener(NoRedirect())
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    size=0;digest=hashlib.sha256()
    try:
        with opener.open(request,timeout=max(.001,min(30,DEADLINE-time.monotonic()))) as stream:
            if stream.status!=200:raise ValueError("artifact body status")
            while True:
                check();part=stream.read(1<<20)
                if not part:break
                size+=len(part)
                if size>expected["bytes"]:raise ValueError("artifact exceeds official size")
                digest.update(part);view=memoryview(part)
                while view:
                    n=os.write(fd,view)
                    if n<=0:raise OSError("short artifact write")
                    view=view[n:]
        os.fsync(fd)
    finally:os.close(fd)
    if {"bytes":size,"sha256":digest.hexdigest()}!={k:expected[k] for k in ("bytes","sha256")}:raise ValueError("entire official export artifact digest differs")
def full_zip(path):
    wanted={"prepare.json","terminal-admission.json","reader.stdout","reader.stderr",
            "readback/report.json","readback/original-small-receipts.json","readback/physical-phase-index.json"}
    selected={};inventory=[];seen=set();total=0
    with zipfile.ZipFile(path) as archive:
        if len(archive.infolist())>4096:raise ValueError("outer member count")
        for info in archive.infolist():
            check();p=pathlib.PurePosixPath(info.filename)
            if (p.is_absolute() or ".." in p.parts or "\\" in info.filename or str(p)!=info.filename.rstrip("/")
                or info.filename in seen or info.flag_bits&1):raise ValueError("unsafe or duplicate ZIP member")
            seen.add(info.filename);mode=info.external_attr>>16
            if stat.S_ISLNK(mode) or stat.S_IFMT(mode) not in (0,stat.S_IFREG,stat.S_IFDIR):raise ValueError("nonordinary ZIP member")
            if info.is_dir():
                if info.file_size!=0:raise ValueError("directory member data")
                continue
            if not 0<=info.file_size<=256<<20:raise ValueError("ZIP per-file cap")
            total+=info.file_size
            if total>512<<20:raise ValueError("ZIP decoded cap")
            if info.filename in wanted and info.file_size>16<<20:raise ValueError("selected metadata exceeds complete-read cap")
            size=0;digest=hashlib.sha256();parts=[]
            with archive.open(info) as stream:
                while True:
                    check();part=stream.read(1<<20)
                    if not part:break
                    size+=len(part);digest.update(part)
                    if info.filename in wanted:parts.append(part)
            if size!=info.file_size:raise ValueError("complete ZIP member extent")
            inventory.append({"path":info.filename,"bytes":size,"sha256":digest.hexdigest(),"crc32":info.CRC,"mode":mode})
            if info.filename in wanted:selected[info.filename]=b"".join(parts)
    if set(selected)!=wanted:raise ValueError("all seven selected complete metadata members required")
    return selected,inventory
OWNER_FIELDS=("magic","status","owner_pid","request_owner_pid","work_start_ns","work_deadline_ns","qualification_seconds","cleanup_limit_ns","leader_pid","leader_return_code","timed_out","leader_exit_observed","cleanup_complete","observed_echild","error_phase","interrupted_signal","event_count","event_overflow","process_count","cleanup_start_ns","cleanup_deadline_ns","cleanup_deadline_exceeded","leader_reaped","report_time_ns","remaining_direct_children","process_limit","event_limit","proc_scan_limit","schema_version","reserved29","reserved30","reserved31")
def decode_owner(row):
    raw=base64.b64decode(row["raw_base64"],validate=True)
    if pin(raw)!={k:row[k] for k in ("bytes","sha256")}:raise ValueError("retained raw receipt pin")
    if raw[:8]!=b"HIACOR01":return None
    if len(raw)<256:raise ValueError("short original owner")
    h=struct.unpack_from("<32Q",raw)
    if len(raw)!=256+h[16]*40+h[18]*48 or h[28]!=1 or h[29:]!=(0,0,0):raise ValueError("original owner full event/process extent")
    if not h[4]<=h[19]<=h[23] or h[20]!=h[19]+h[7]:raise ValueError("original monotonic owner field relation")
    return {"path":row["path"],"artifact_id":row["artifact_id"],**pin(raw),
            "raw_base64":row["raw_base64"],"header":dict(zip(OWNER_FIELDS,map(str,h))),
            "native_work_ns":str(h[19]-h[4]),"native_cleanup_ns":str(h[23]-h[19]),
            "native_work_seconds":(h[19]-h[4])/1e9,"native_cleanup_seconds":(h[23]-h[19])/1e9,
            "original_result_status":h[1],"native_gate_retried":False}
def validate_metadata(case,selected):
    expected=CASES[case]
    raw=selected["readback/report.json"]
    if pin(raw)!=expected["report"]:raise ValueError("prior complete report official log pin differs")
    report=parse(raw);terminal=parse(selected["terminal-admission.json"])
    if (report["status"]!="COMPLETE_TRANSPORT_READBACK" or report["head"]!=D
        or report["source_input_public"]["case"]!=case
        or report["source_input_public"]["original_failed_job"]["id"]!=expected["original_failed_job"]
        or report["native_executed"] is not False or report["original_gate_retried"] is not False
        or report["whole_cold_qualified"] is not False):raise ValueError("original complete custody report identity or scope")
    if (terminal["passed"] is not True or terminal["output_complete"] is not True or terminal["returncode"]!=0
        or terminal["report"]!=expected["report"] or terminal["head"]!=D or terminal["tree"]!=D_TREE
        or terminal["case"]!=case or terminal["original_failed_job"]!=expected["original_failed_job"]
        or terminal["artifact"]!=expected["original_artifact"] or terminal["physical_phase_export"]!=expected["physical_phase_export"]
        or terminal["whole_cold_qualified"] is not False or terminal["native_executed"] is not False):
        raise ValueError("actual prior terminal identity or scope")
    for name in ("stdout","stderr"):
        if pin(selected["reader."+name])!=terminal["logs"][name]:raise ValueError("actual prior complete stream differs")
    receipts_raw=selected["readback/original-small-receipts.json"]
    if pin(receipts_raw)!={k:report["small_receipts"][k] for k in ("bytes","sha256")}:raise ValueError("original complete small-receipt pin")
    index_raw=selected["readback/physical-phase-index.json"]
    if pin(index_raw)!=expected["physical_phase_export"]["index"]:raise ValueError("complete original phase index pin")
    receipts=parse(receipts_raw);index=parse(index_raw)
    if len(receipts)!=report["small_receipts"]["members"] or len(index)!=expected["physical_phase_export"]["members"]:raise ValueError("complete original inventories")
    owners=[]
    for row in receipts:
        result=decode_owner(row)
        if result is not None:owners.append(result)
    if not any(x["path"].endswith("/cold/process-owner.receipt") for x in owners):raise ValueError("original full-cold owner not present")
    return report,owners,index
def main():
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:raise ValueError("isolated no-bytecode unoptimized Python required")
    p=argparse.ArgumentParser();p.add_argument("--case",choices=CASES,required=True);p.add_argument("--output",type=pathlib.Path,required=True);p.add_argument("--source",type=pathlib.Path,required=True)
    args=p.parse_args()
    for path in (args.output,args.source):
        if not path.is_absolute() or ".." in path.parts:raise ValueError("absolute ordinary paths")
    signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,max(.001,DEADLINE-time.monotonic()))
    result={"schema":"hepta.D9d.original-owner-metadata-readback.v1","passed":False,"case":args.case,
            "native_executed":False,"original_gate_retried":False,"whole_cold_qualified":False,"observation_limit_seconds":300,"cleanup_limit_seconds":3}
    made=False
    try:
        before=source_identity(args.source);args.output.mkdir(mode=0o700);made=True
        save(args.output/"source-before.json",before)
        metadata,url=admit_api(args.case);save(args.output/"official-api.json",metadata)
        target=args.output/"original-export.zip";download(url,target,CASES[args.case]);del url
        item=owned_open(target,256<<20)
        try:
            expected={k:CASES[args.case][k] for k in ("bytes","sha256")}
            if hash_fd(item[1][-1])!=expected:raise ValueError("held full export before differs")
            with os.fdopen(os.dup(item[1][-1]),"rb") as stream:selected,inventory=full_zip(stream)
            validate(item)
            if hash_fd(item[1][-1])!=expected:raise ValueError("held full export after differs")
            validate(item)
        finally:close(item)
        report,owners,index=validate_metadata(args.case,selected)
        output_pins={}
        for name,raw in selected.items():
            output_pins[name]=save(args.output/name.replace("/","--"),raw)
        output_pins["complete-outer-members.json"]=save(args.output/"complete-outer-members.json",inventory)
        output_pins["original-owner-receipts.json"]=save(args.output/"original-owner-receipts.json",owners)
        after=source_identity(args.source)
        if before!=after:raise ValueError("complete observer source changed")
        save(args.output/"source-after.json",after);check()
        result.update(passed=True,status="COMPLETE_METADATA_READBACK",artifact=expected,source=before,outputs=output_pins,
                      owner_receipts=owners,original_phase_members=len(index),elapsed_seconds=time.monotonic()-START)
        save(args.output/"report.json",result);check()
        for owner in owners:print("ORIGINAL_OWNER "+json.dumps(owner,sort_keys=True),flush=True)
        check()
        print("METADATA_COMPLETE "+json.dumps({"case":args.case,"report":pin(read(args.output/"report.json")),"owner_count":len(owners),"elapsed_seconds":time.monotonic()-START,"native_executed":False,"whole_cold_qualified":False},sort_keys=True),flush=True)
        check()
    except BaseException as error:
        result.update(passed=False,status="HOLD",error_type=type(error).__name__,error=str(error).split("https://",1)[0],elapsed_seconds=time.monotonic()-START)
        if made:
            raw=(json.dumps(result,indent=2,sort_keys=True)+"\n").encode()
            fd=os.open(args.output/"failure.json",os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            try:
                view=memoryview(raw)
                while view:
                    n=os.write(fd,view)
                    if n<=0:raise OSError("short failure write")
                    view=view[n:]
                os.fsync(fd)
            finally:os.close(fd)
        print(json.dumps({"passed":False,"status":"HOLD","error_type":type(error).__name__,"error":str(error).split("https://",1)[0]}),flush=True)
        raise SystemExit(1)
    finally:signal.setitimer(signal.ITIMER_REAL,0)
if __name__=="__main__":main()
