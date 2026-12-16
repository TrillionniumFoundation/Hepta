"""One bounded source-only normal author observation; no native execution."""
import hashlib,json,os,pathlib,signal,subprocess,sys,time,traceback
BASE=pathlib.Path(__file__).resolve().parent
SOURCE=BASE/"source"
OUT=BASE/"author-001"
def pin(b):
 return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def snapshot():
 rows={}
 for p in sorted(SOURCE.rglob("*.py")):
  s=p.stat();b=p.read_bytes();t=p.stat()
  before=[s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
  after=[t.st_dev,t.st_ino,t.st_mode,t.st_nlink,t.st_uid,t.st_gid,t.st_size,t.st_mtime_ns,t.st_ctime_ns]
  if before!=after:raise ValueError("source changed during capture")
  rows[str(p.relative_to(SOURCE))]={"pin":pin(b),"physical":before}
 return rows
def save(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+"\n")
OUT.mkdir(mode=0o700)
(SOURCE/"examples/hia_bootstrap").mkdir(parents=True,exist_ok=True)
before=snapshot();save(OUT/"BEFORE.json",before)
child=String="import sys,json,pathlib;sys.path.insert(0,sys.argv[1]);from tools import generate_hia_current_core_pipeline as g;from hepta.hia_agent_assembly import assemble_program,render_assembly;d=g.document();raw=render_assembly(d).encode();p=pathlib.Path(sys.argv[1])/g.PACKER;p.write_bytes(raw);p.chmod(0o644);checked=assemble_program(raw);blocks=[b for f in d['functions'] for b in f['blocks']];print(json.dumps({'functions':len(d['functions']),'blocks':len(blocks),'ops':sum(len(b['ops']) for b in blocks),'bytes':len(raw),'assembled_schema':checked.as_dict()['schema'],'native_calls':0},sort_keys=True))"
argv=[sys.executable,"-I","-S","-B","-c",child,str(SOURCE)]
result={"source_base":"4a53fcfef34719ba55cb6491a5e1b84117e1d40f","argv":argv,"timeout_seconds":60,"cleanup_seconds":[3,3],"native_calls":0,"installed_fixture":False,"whole_source_qualification":False,"success":False}
proc=None;start=time.monotonic_ns()
try:
 with (OUT/"stdout.bin").open("xb") as stdout,(OUT/"stderr.bin").open("xb") as stderr:
  proc=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,cwd=str(SOURCE),env={"PATH":"","LC_ALL":"C"},start_new_session=True)
  result["pid"]=proc.pid
  try:proc.wait(timeout=60)
  except subprocess.TimeoutExpired:
   result["timeout"]=True;os.killpg(proc.pid,signal.SIGTERM)
   try:proc.wait(timeout=3)
   except subprocess.TimeoutExpired:
    os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=3)
  result["returncode"]=proc.returncode
 result["success"]=proc.returncode==0
except BaseException:
 result["error"]=traceback.format_exc()
finally:
 result["elapsed_ns"]=time.monotonic_ns()-start
 if proc is not None and proc.poll() is None:
  os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=3)
 result["leader_terminal"]=proc is not None and proc.returncode is not None
 try:os.killpg(proc.pid,0);result["process_group_absent"]=False
 except ProcessLookupError:result["process_group_absent"]=True
 after=snapshot();save(OUT/"AFTER.json",after)
 result["source_unchanged"]=before==after
 for name in ("stdout.bin","stderr.bin"):result[name]=pin((OUT/name).read_bytes())
 target=SOURCE/"examples/hia_bootstrap/current_core_pipeline_packer.hepta"
 result["generated"]=pin(target.read_bytes()) if target.exists() else None
 result["success"]=result["success"] and result["source_unchanged"] and result["process_group_absent"]
 save(OUT/"RESULT.json",result)
 print(json.dumps(result,sort_keys=True))
sys.exit(0 if result["success"] else 1)
