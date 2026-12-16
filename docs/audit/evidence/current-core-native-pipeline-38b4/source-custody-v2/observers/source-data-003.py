"""Original-owner 180+3 source/data gate; zero native/installed execution."""
import hashlib,json,os,pathlib,sys,time,traceback
BASE=pathlib.Path(__file__).resolve().parent
SOURCE=BASE/"source"
OUT=BASE/"source-data-003"
sys.path.insert(0,str(SOURCE))
from tools.hia_selfhost_process_owner import run_owned

def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def snapshot():
 result={}
 for p in sorted(SOURCE.rglob("*")):
  if p.is_dir():continue
  st=p.lstat()
  if not p.is_file() or p.is_symlink():raise ValueError("source is not ordinary")
  b=p.read_bytes();end=p.lstat()
  stamp=lambda x:[x.st_dev,x.st_ino,x.st_mode,x.st_nlink,x.st_uid,x.st_gid,x.st_size,x.st_mtime_ns,x.st_ctime_ns]
  if stamp(st)!=stamp(end):raise ValueError("source changed while captured")
  result[p.relative_to(SOURCE).as_posix()]={"pin":pin(b),"physical":stamp(st)}
 return result
def save(path,v):path.write_text(json.dumps(v,sort_keys=True,indent=2)+"\n")
OUT.mkdir(mode=0o700)
before=snapshot();save(OUT/"BEFORE.json",before)
dependency=json.loads((BASE/"SOURCE_DEPENDENCIES_FINAL.json").read_bytes())
for row in dependency:
 if before[row["path"]]["pin"]["git_blob"]!=row["sha"] or before[row["path"]]["pin"]["bytes"]!=row["size"]:raise ValueError("fixed original source differs")
command=[sys.executable,"-I","-S","-B",str(SOURCE/"tools/run_hia_unittest_gate.py"),"tests.test_hia_current_core_pipeline.CurrentCorePipelineSourceClosureDataTests"]
result={"schema":"hia.current-core-pipeline-source-data-observation.v1","source_base":"f7c97ad3df73a9b84b801834387450c6618d04ba","source_scope":"complete materialized declared source/data closure, not entire repository","command":command,"source_file_count":len(before),"native_calls":0,"installed_fixture":False,"whole_native_qualified":False,"success":False}
start=time.monotonic_ns()
try:
 owner=run_owned(command,cwd=SOURCE,env={"PATH":"","LC_ALL":"C"},stdout_path=OUT/"stdout.bin",stderr_path=OUT/"stderr.bin",receipt_path=OUT/"OWNER.json",qualification_seconds=180,cleanup_seconds=3)
 result["owner"]=owner
 result["success"]=owner.get("status")=="OWNED_PROCESS_COMPLETED" and owner.get("returncode")==0 and owner.get("supervisor_returncode")==0 and owner.get("cleanup",{}).get("complete") is True and owner.get("cleanup",{}).get("observed_echild") is True
except BaseException:
 result["error"]=traceback.format_exc()
finally:
 after=snapshot();save(OUT/"AFTER.json",after)
 result["source_unchanged"]=before==after
 result["elapsed_ns"]=time.monotonic_ns()-start
 result["success"]=result["success"] and result["source_unchanged"]
 for name in ("stdout.bin","stderr.bin","OWNER.json"):
  p=OUT/name
  result[name]=pin(p.read_bytes()) if p.exists() else None
 save(OUT/"RESULT.json",result)
 print(json.dumps(result,sort_keys=True))
sys.exit(0 if result["success"] else 1)
