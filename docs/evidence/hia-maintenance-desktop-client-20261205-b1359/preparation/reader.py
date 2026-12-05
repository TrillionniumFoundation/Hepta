"""Prepare the exact official Codex 0.159.2 client on one named Linux host.
No model request, task prompt, credential copy or authentication mutation.
"""
import base64
from hashlib import sha1, sha256
import io
import json
import os
from pathlib import Path, PurePosixPath
import platform
import resource
import signal
import stat
import sys
import time
import traceback
import types
import urllib.request
import zipfile

ROOT = Path("/tmp/hia-maintenance-codex-01592-desktop-20261205-b1359-v1")
URL = "https://github.com/openai/codex/releases/download/rust-v0.159.2/openai_codex_cli_bin-0.159.2-py3-none-manylinux_2_17_x86_64.whl"
WHEEL_SIZE = 138688522
WHEEL_SHA = "0e33d45dc6f5dcdae3e1d6432fd85a4dfe38b26bd080b6b14c60daad120c4769"
CLIENT_SIZE = 286754152
CLIENT_SHA = "1748767b230ebfc3d4ab7e4e254920d0c0ad9691fd8c11f190e7d44511a4a92e"
OWNER_SHA = "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
started = time.monotonic_ns()
root_owned = False
deadline = started + 300_000_000_000
report = {"schema":"hepta.exact-codex-desktop-preparation.v1","passed":False,
          "model_requests":0,"maintenance_cells":0,"credential_copies":0,
          "authentication_mutations":0,"normal_client_authentication_observed":False,
          "study_provider_profile_executed":False,"root":str(ROOT),"source_release":"rust-v0.159.2"}

def require(value, message):
    if not value:
        raise ValueError(message)

def pin(raw):
    return {"bytes":len(raw),"sha256":sha256(raw).hexdigest(),
            "git_blob":sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}

def check_time():
    if time.monotonic_ns() >= deadline:
        raise TimeoutError("exact official client preparation deadline")

def create(path, raw, mode=0o400):
    fd = os.open(path, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC|os.O_NOFOLLOW, mode)
    try:
        view = memoryview(raw)
        while view:
            count = os.write(fd, view)
            require(count > 0, "short original source write")
            view = view[count:]
        os.fsync(fd)
    finally:
        os.close(fd)

PROBE = r'''
import json,subprocess,sys,time
from hashlib import sha256
binary,kind=sys.argv[1:]
started=time.monotonic_ns()
argv=[binary,"--version"] if kind=="version" else [binary,"login","status"]
result=subprocess.run(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15)
raw=result.stdout+b"\n"+result.stderr
out={"kind":kind,"returncode":result.returncode,"elapsed_ns":str(time.monotonic_ns()-started),
     "raw_output_bytes":len(raw),"raw_output_sha256":sha256(raw).hexdigest(),"model_requests":0}
if kind=="version":
 out["version"]=result.stdout.decode("ascii").strip()
 out["stderr_empty"]=result.stderr==b""
else:
 # Normal client owns authentication access. No raw login output is retained.
 lowered=raw.lower()
 if result.returncode==0 and b"logged in using chatgpt" in lowered:state="chatgpt"
 elif result.returncode==0 and b"api key" in lowered:state="api_key"
 elif result.returncode!=0 and (b"not logged in" in lowered or b"not authenticated" in lowered):state="not_authenticated"
 else:state="unrecognized"
 out["normal_login_kind"]=state
 out["raw_auth_output_retained"]=False
print(json.dumps(out,sort_keys=True),flush=True)
'''

def main():
    global root_owned
    require(platform.system()=="Linux" and platform.machine()=="x86_64","explicit Linux x86_64 host required")
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_CPU,(120,120))
    signal.signal(signal.SIGALRM,lambda a,b:(_ for _ in ()).throw(TimeoutError("preparation deadline")))
    signal.alarm(300)
    request_raw=sys.stdin.buffer.read((1<<20)+1)
    require(0<len(request_raw)<=1<<20,"bounded preparation request")
    request=json.loads(request_raw)
    owner=request["owner_source"].encode()
    require(pin(owner)["sha256"]==OWNER_SHA,"original owner bytes")
    ROOT.mkdir(mode=0o700)
    root_owned = True
    require(ROOT.resolve(strict=True)==ROOT,"canonical owned new directory")
    stat_before=ROOT.lstat()
    report["owned_directory"]={"dev":stat_before.st_dev,"ino":stat_before.st_ino,
        "mode":stat_before.st_mode,"uid":stat_before.st_uid,"gid":stat_before.st_gid}
    fs=os.statvfs(ROOT)
    require(fs.f_bavail*fs.f_frsize>=CLIENT_SIZE+(64<<20),"insufficient available filesystem space")
    owner_path=ROOT/"original-owner.py"
    create(owner_path,owner)
    require(owner_path.read_bytes()==owner,"original owner write readback")
    module=types.ModuleType("_exact_provider_original_owner")
    module.__file__=str(owner_path)
    sys.modules[module.__name__]=module
    exec(compile(owner,str(owner_path),"exec"),module.__dict__)
    wheel=io.BytesIO()
    whole,count=sha256(),0
    with urllib.request.urlopen(URL,timeout=30) as response:
        while True:
            check_time()
            block=response.read(1<<20)
            if not block:break
            count+=len(block)
            require(count<=WHEEL_SIZE,"official wheel size bound")
            whole.update(block);wheel.write(block)
    require(count==WHEEL_SIZE and whole.hexdigest()==WHEEL_SHA,"whole official wheel identity")
    report["official_wheel"]={"bytes":count,"sha256":whole.hexdigest()}
    binary=ROOT/"codex"
    members=[]
    with zipfile.ZipFile(wheel) as archive:
        infos=archive.infolist()
        require(len(infos)==10 and len({x.filename for x in infos})==10,"original wheel member inventory")
        for info in infos:
            p=PurePosixPath(info.filename)
            require(not p.is_absolute() and ".." not in p.parts and not info.is_dir()
                and not stat.S_ISLNK(info.external_attr>>16) and info.file_size<=512<<20,
                "original bounded regular wheel member")
            target=info.filename=="codex_cli_bin/bin/codex"
            fd=os.open(binary,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC|os.O_NOFOLLOW,0o500) if target else None
            digest,size,prefix=sha256(),0,b""
            try:
                with archive.open(info) as stream:
                    while True:
                        check_time()
                        block=stream.read(1<<20)
                        if not block:break
                        if not prefix:prefix=block[:64]
                        digest.update(block);size+=len(block)
                        if fd is not None:
                            view=memoryview(block)
                            while view:
                                n=os.write(fd,view)
                                require(n>0,"short native client write")
                                view=view[n:]
                if fd is not None:os.fsync(fd)
            finally:
                if fd is not None:os.close(fd)
            require(size==info.file_size,"complete wheel member bytes")
            row={"name":info.filename,"bytes":size,"sha256":digest.hexdigest(),"crc32":info.CRC}
            members.append(row)
            if target:
                require(size==CLIENT_SIZE and digest.hexdigest()==CLIENT_SHA
                    and prefix[:6]==b"\x7fELF\x02\x01" and int.from_bytes(prefix[18:20],"little")==62,
                    "original exact Linux client bytes")
    report["all_original_wheel_members_crc_sha256"]=members
    view=wheel.getbuffer()
    require(sha256(view).hexdigest()==WHEEL_SHA,"wheel changed during read")
    view.release();wheel.close()
    def binary_pin():
        st=binary.lstat()
        require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o500,
                "private exact client mode")
        with binary.open("rb") as stream:
            digest=sha256();size=0
            while True:
                block=stream.read(1<<20)
                if not block:break
                size+=len(block);digest.update(block)
        require(size==CLIENT_SIZE and digest.hexdigest()==CLIENT_SHA,"native client full readback")
        return {"bytes":size,"sha256":digest.hexdigest(),"path":str(binary)}
    report["client"]=binary_pin()
    safe_keys=("PATH","HOME","CODEX_HOME","LANG","LC_ALL","XDG_CONFIG_HOME","TMPDIR")
    environment={key:os.environ[key] for key in safe_keys if key in os.environ}
    report["unchanged_normal_environment_keys"]=sorted(environment)
    inherited_secret_auth=any(key in os.environ for key in ("OPENAI_API_KEY","CODEX_API_KEY","CHATGPT_API_KEY"))
    report["inherited_secret_auth_present"]=inherited_secret_auth
    observations=[]
    for kind in ("version","login-status"):
        check_time()
        if kind=="login-status" and inherited_secret_auth:
            observations.append({"kind":kind,"status":"NOT_RUN",
                "reason":"Inherited secret authentication cannot be serialized into an owner request."})
            continue
        directory=ROOT/kind
        directory.mkdir(mode=0o700)
        owner_result=module.run_owned([sys.executable,"-I","-B","-c",PROBE,str(binary),kind],
            cwd=ROOT,env=environment,stdout_path=directory/"stdout",stderr_path=directory/"stderr",
            receipt_path=directory/"owner.json",qualification_seconds=20,cleanup_seconds=3)
        require(owner_result["status"]=="OWNED_PROCESS_COMPLETED" and owner_result["returncode"]==0
            and owner_result["supervisor_returncode"]==0 and not owner_result["timed_out"]
            and owner_result["cleanup"]["complete"] and owner_result["cleanup"]["observed_echild"]
            and owner_result["cleanup"]["leader_reaped"]
            and owner_result["cleanup"]["remaining_direct_children"]==[]
            and owner_result["cleanup"]["errors"]==[],"original probe owner unclosed")
        stdout=(directory/"stdout").read_bytes();stderr=(directory/"stderr").read_bytes()
        require(not stderr,"unexpected filtered probe stderr")
        observation=json.loads(stdout)
        if kind=="version":
            require(observation["version"]=="codex-cli 0.159.2" and observation["returncode"]==0,
                    "actual native client version differs")
        else:
            report["normal_client_authentication_observed"]=observation["normal_login_kind"] in ("chatgpt","api_key")
        observations.append({"owner":owner_result,"observation":observation,
            "filtered_stdout":stdout.decode("ascii"),"filtered_stdout_pin":pin(stdout),
            "owner_receipt_original":(directory/"owner.json").read_text()})
        require(binary_pin()==report["client"],"client changed during probe")
    report["observations"]=observations
    report["passed"]=True
    signal.alarm(0)

try:
    main()
except BaseException as exc:
    report["error"]={"type":type(exc).__name__,
        "frames":[{"file":Path(x.filename).name,"line":x.lineno,"function":x.name}
                  for x in traceback.extract_tb(exc.__traceback__)]}
finally:
    report["elapsed_ns"]=str(time.monotonic_ns()-started)
    report["maxrss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    raw=(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if root_owned:
        create(ROOT/"PREPARATION.json",raw,0o400)
    sys.stdout.buffer.write(raw);sys.stdout.buffer.flush()
raise SystemExit(0 if report["passed"] else 1)
