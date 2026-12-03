from pathlib import Path
import hashlib,json,os,signal,subprocess,sys,time
out=Path("/home/qian-qi/HeptaRuntimeTasks/hia-worker-bootstrap-create-root-desktop-20261203-2c4ada-v2/native-policy-controls-v1");out.mkdir(mode=0o700,exist_ok=False)
code=sys.stdin.buffer.read();(out/"observer.py").write_bytes(code)
started=time.monotonic_ns();timed=False;cleanup=None
p=subprocess.Popen([sys.executable,"-I","-S","-B",str(out/"observer.py"),str(out)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
try:stdout,stderr=p.communicate(timeout=20)
except subprocess.TimeoutExpired:
 timed=True
 try:os.killpg(p.pid,signal.SIGKILL)
 except ProcessLookupError:pass
 try:stdout,stderr=p.communicate(timeout=3)
 except BaseException as e:cleanup=repr(e);stdout=stderr=b""
(out/"stdout").write_bytes(stdout);(out/"stderr").write_bytes(stderr)
r={"returncode":p.returncode,"timed_out":timed,"cleanup_error":cleanup,"elapsed_ns":time.monotonic_ns()-started,"limits":{"work_seconds":20,"cleanup_seconds":3},"observer_sha256":hashlib.sha256(code).hexdigest(),"stdout_sha256":hashlib.sha256(stdout).hexdigest(),"stderr_sha256":hashlib.sha256(stderr).hexdigest(),"result":json.loads(stdout) if stdout else None}
(out/"OWNER.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n");print(json.dumps(r,sort_keys=True),flush=True)
sys.exit(0 if p.returncode==0 and not timed and cleanup is None else 1)
