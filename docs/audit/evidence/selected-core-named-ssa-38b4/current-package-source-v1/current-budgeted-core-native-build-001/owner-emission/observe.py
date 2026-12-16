"""Compile three new unified Core owners through the existing normal v1/div profiles."""
from pathlib import Path
import hashlib,json,os,platform,signal,subprocess,time,sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from observation_io import capture,require_pin,parse_json,snapshot_tree,snapshot_paths,require_source,error_record
INPUTS_PIN={'bytes': 74972, 'sha256': '3636145c3319729efef3ab02b82cb40f9f40bbd2d7742526eda6caedc7c66734', 'git_blob': '0a68af0ae952310c820ced194f79876f44e08240'}
IO_PIN={'bytes': 5992, 'sha256': '78b06df1de800045a59ddf54a233d50c9b357f089d9088f0e78251d546d260a8', 'git_blob': 'e05f32426fd720e2141bb1f918d1bfe2aa29ed3e'}
def pin(raw):
 return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
def save(name,raw):
 p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);return pin(raw)
def stamp(path):
 s=path.stat();return dict(device=s.st_dev,inode=s.st_ino,mode=s.st_mode,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns,**pin(path.read_bytes()))
def present(pid):
 try:os.killpg(pid,0)
 except ProcessLookupError:return False
 return True
def run(label,image,arguments,payload,result):
 start=time.monotonic_ns();proc=None
 rec=dict(label=label,image=image,arguments=arguments,input=save('calls/'+label+'.stdin.bin',payload),timeout_seconds=30,cleanup_grace_seconds=[3,3],timed_out=False,returncode=None,root_reaped=False,group_present_after_cleanup=None,historical_descendant_inventory_complete=False)
 result['calls'].append(rec)
 try:
  proc=subprocess.Popen([str(ROOT/'images'/image),*arguments],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=ROOT/'work',start_new_session=True,close_fds=True,env={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C','TMPDIR':str(ROOT/'work')})
  rec['pid']=proc.pid
  try:out,err=proc.communicate(payload,timeout=30)
  except subprocess.TimeoutExpired:
   rec['timed_out']=True;os.killpg(proc.pid,signal.SIGTERM)
   try:out,err=proc.communicate(timeout=3)
   except subprocess.TimeoutExpired:
    os.killpg(proc.pid,signal.SIGKILL);out,err=proc.communicate(timeout=3)
  rec.update(returncode=proc.returncode,root_reaped=proc.returncode is not None,stdout=save('calls/'+label+'.stdout.bin',out),stderr=save('calls/'+label+'.stderr.bin',err),group_present_after_cleanup=present(proc.pid))
  if rec['group_present_after_cleanup']:
   os.killpg(proc.pid,signal.SIGKILL);raise RuntimeError('unexpected remaining compiler process group')
  if rec['timed_out'] or proc.returncode!=0 or err:raise RuntimeError('native source build failed: '+label)
  return out
 finally:
  if proc is not None and proc.poll() is None:
   os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=3)
  rec['wall_ns']=time.monotonic_ns()-start
def selected_profile(text):
 div=b"int.div" in text or b"int.rem" in text
 bulk=b"buffer.move_within" in text
 word=b"buffer.store.u64.le" in text or b"buffer.store.u64.be" in text
 endian=b"buffer.load.u64.be" in text or b"buffer.store.u64.be" in text
 if endian:
  assert not div and not bulk
  return "cold-endian"
 if word:
  assert not div
  return "cold-bulk-word" if bulk else "word"
 return "div-bulk" if div and bulk else "div" if div else "cold-bulk" if bulk else "v1"

def main():
 started=time.monotonic_ns()
 if any((ROOT/n).exists() for n in ("RESULT.json","calls","images","work")):
  raise RuntimeError("unique unused observation directory required")
 result=dict(schema="hepta.current-budgeted-core-owner-actual-emission.v1",status="STARTED",
             calls=[],programs={},images={},generated_target_executed=False,
             installed_entry_executed=False,whole_compiler_qualified=False,
             performance_claimed=False,executed_python_code_attested=False,
             host=dict(system=platform.system(),machine=platform.machine(),release=platform.release()))
 config=None;source=None;before_source=None;before_frozen=None;frozen_paths=[];before_images={};error=None
 try:
  assert platform.machine()=="x86_64"
  config_raw,_=capture(ROOT/"INPUTS.json");require_pin(config_raw,INPUTS_PIN)
  config=parse_json(config_raw);source=Path(config["source_root"])
  io_raw,_=capture(ROOT/"observation_io.py");require_pin(io_raw,IO_PIN)
  result["source_candidate"]=config["source_candidate"]
  result["source_tree"]=config["source_tree"]
  result["physical_source_scope"]=config["physical_source_scope"]
  result["before_observation"]=config["before_observation"]
  result["original_producer_commit"]=config["original_producer_commit"]
  before_source=snapshot_tree(source);save("SOURCE_BEFORE.json",(json.dumps(before_source,sort_keys=True,indent=2)+"\n").encode())
  require_source(before_source,config["source_files"])
  rows=config["producer_files"]+list(config["canonical_core"].values())
  rows += [config[name] for name in ("normal_profile_source","canonical_author_report")]
  frozen_paths=[Path(row["path"]) for row in rows]+[ROOT/"INPUTS.json",ROOT/"observe.py",ROOT/"observation_io.py"]
  before_frozen=snapshot_paths(frozen_paths);save("FROZEN_BEFORE.json",(json.dumps(before_frozen,sort_keys=True,indent=2)+"\n").encode())
  assert not before_frozen["errors"]
  for row in rows:
   observed=before_frozen["files"][row["path"]]
   assert all(observed[key]==row[key] for key in ("bytes","sha256","git_blob","mode"))
  original=parse_json(capture(Path(config["producer_report"]["path"]))[0])
  assert original["status"]=="NATIVE_DIV_LINKER_EMISSION_PASS"
  assert len(original["calls"])==4
  for call in original["calls"]:
   assert call["returncode"]==0 and not call["timed_out"] and call["root_reaped"] and not call["group_present_after_cleanup"] and call["stderr"]["bytes"]==0
  assert original["constructed_div_image"]=={k:config["images"]["div"][k] for k in ("bytes","sha256","git_blob")}
  transport=next(c for c in original["calls"] if c["label"]=="seed-div-transport")
  assert transport["stdout"]==original["constructed_div_image"]
  for current,old in (("assembly","assembly"),("projector","projector"),("v1","base")):
   assert original["images"][old]["pin"]=={k:config["images"][current][k] for k in ("bytes","sha256","git_blob")}
  author=parse_json(capture(Path(config["canonical_author_report"]["path"]))[0])
  assert author["native_components_run"]==0 and not author["target_executed"]
  (ROOT/"images").mkdir(mode=0o700);(ROOT/"work").mkdir(mode=0o700)
  for name,row in config["images"].items():
   image,_=capture(Path(row["path"]));require_pin(image,row)
   path=ROOT/"images"/name;path.write_bytes(image);path.chmod(0o500)
   actual,observed=capture(path);assert actual==image
   result["images"][name]={"pin":pin(image),"original_path":row["path"],"producer_report":{k:config["producer_report"][k] for k in ("bytes","sha256","git_blob")}}
   before_images[name]=observed
  result["images_before"]=before_images
  for label in ("frontend","object","linker"):
   source_path=source/("examples/hia_bootstrap/current_budgeted_core_"+label+".hepta")
   assembly,_=capture(source_path)
   require_pin(assembly,config["source_files"][str(source_path.relative_to(source))])
   declared=selected_profile(assembly);assert declared==config["selected_profiles"][label]
   canonical,_=capture(Path(config["canonical_core"][label]["path"]))
   require_pin(canonical,config["canonical_core"][label])
   author_row=next(row for row in author["authors"] if row["role"]==label)
   assert author_row["core"]==pin(canonical) and author_row["source"]==pin(assembly)
   core=run(label+"-core","assembly",["--agent-compact"],assembly,result)
   assert core==canonical,"actual native Core differs from the complete canonical author bytes"
   projected=run(label+"-project","projector",[],b"["+core+b',"f0",1]',result)
   assert projected[:8]==b"HIAERW02"
   flat=run(label+"-flat",declared,[],projected,result)
   assert flat and len(flat)<(1<<20)
   result["programs"][label]={"hia":pin(assembly),"native_core":pin(core),
      "native_core_equals_portable_canonical_bytes":True,"projected":pin(projected),
      "flat_machine_code":pin(flat),"selected_normal_profile":declared,
      "actual_compiler_image":result["images"][declared]["pin"]}
  assert len(result["calls"])==9
  result["status"]="NATIVE_CORE_OWNER_EMISSION_PASS"
 except BaseException as exc:
  result.update(status="FAIL",error=error_record(exc));error=exc
 finally:
  errors={}
  if source is not None:
   after=snapshot_tree(source)
   save("SOURCE_AFTER.json",(json.dumps(after,sort_keys=True,indent=2)+"\n").encode())
   result["source_unchanged"]=before_source is not None and after==before_source and not after["errors"]
   if not result["source_unchanged"]:errors["source_after"]="complete source readback differs"
  after=snapshot_paths(frozen_paths)
  save("FROZEN_AFTER.json",(json.dumps(after,sort_keys=True,indent=2)+"\n").encode())
  result["frozen_unchanged"]=before_frozen is not None and after==before_frozen and not after["errors"]
  if not result["frozen_unchanged"]:errors["frozen_after"]="complete frozen input readback differs"
  images_after={}
  for name,before in before_images.items():
   try:
    _,observed=capture(ROOT/"images"/name);images_after[name]=observed
    if observed!=before:raise ValueError("image full bytes or physical identity changed")
   except BaseException as exc:errors["image:"+name]=error_record(exc)
  result["images_after"]=images_after
  result["images_unchanged"]=images_after==before_images and len(before_images)==4
  if not result["images_unchanged"]:errors["images_after"]="complete compiler input readback differs"
  result["finally_errors"]=errors
  if errors:result["status"]="FAIL"
  result["wall_ns"]=time.monotonic_ns()-started
  save("RESULT.json",(json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
 print(json.dumps(dict(status=result["status"],calls=len(result["calls"]),programs=result["programs"],wall_ns=result["wall_ns"],error=result.get("error"))))
 if error:raise error
 if result["status"]!="NATIVE_CORE_OWNER_EMISSION_PASS":raise RuntimeError("complete finally observations failed")
if __name__=="__main__":main()
