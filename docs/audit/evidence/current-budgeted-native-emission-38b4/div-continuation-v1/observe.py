"""Continue the normal div profile from its actual successful v9 Core output."""
from pathlib import Path
import gzip,hashlib,json,os,platform,signal,struct,subprocess,time,zipfile
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent
ARCHIVE=BASE/"native-continuation-001/after-prepare-normal61-original-001/ORIGINAL_ARTIFACT.zip"
SOURCE=BASE/"platform-38b4/current-budgeted-object-003/linker-profile-diagnosis/seed_div_backend.hepta"
PREVIOUS=BASE/"current-budgeted-native-emission-001"
CORE_OBSERVATION=BASE/"current-budgeted-native-div-emission-001"
IMAGES={
 "assembly":("fresh-preseed/bootstrap/hia-seed-assembly",2253647,"671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c"),
 "projector":("fresh-preseed/bootstrap/hia-seed-projector",418284,"bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369"),
 "base":("fresh-preseed/bootstrap/hia-seed-backend",150975,"d7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb"),
 "filter":("fresh-preseed/products/seed_backend_filter_packer-v1.tool",14373,"036b9b8ed60259efb88b109d3bb0e7ee19b96a9b3d71431fe3b52fa0089f2c29")}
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
def main():
 start=time.monotonic_ns()
 if any((ROOT/n).exists() for n in ("RESULT.json","calls","images")):raise RuntimeError("unused observation directory required")
 assert platform.machine()=="x86_64"
 assert pin(ARCHIVE.read_bytes())["sha256"]=="8c2ed4b400388619665ca93bf4b1a031c4549d325280916468581a5c399b693d"
 seed=SOURCE.read_bytes()
 assert pin(seed)==dict(bytes=122955,sha256="c5007153e6c17394986218b804d64007a8f8d3dee492dc040c29281fd2061098",git_blob="09b0adc57a4363827e35fa8f139eddbe1647bc57")
 projected=(PREVIOUS/"calls/linker-flat.stdin.bin").read_bytes()
 assert pin(projected)==dict(bytes=197128,sha256="e9d0d78c68a104eaa437bd2fd1786923cafe0d132185c509189ad411bffedc45",git_blob="5ef4d1e7b770a4ce5d8d0326ebb0316abbe4c6bc")
 linker_source=(PREVIOUS/"calls/linker-core.stdin.bin").read_bytes()
 assert pin(linker_source)==dict(bytes=127320,sha256="82f26b9f4a5587404210c964825876c2cd8555255796cdffe4462b32499b954f",git_blob="824cf52c90b50897cf30a8b1969a38d2e0222ba1")
 flags=dict(div=b"int.div" in linker_source or b"int.rem" in linker_source,bulk=b"buffer.move_within" in linker_source,word=b"buffer.store.u64.le" in linker_source or b"buffer.store.u64.be" in linker_source,endian=b"buffer.load.u64.be" in linker_source or b"buffer.store.u64.be" in linker_source)
 assert flags==dict(div=True,bulk=False,word=False,endian=False)
 core_path=CORE_OBSERVATION/"calls/seed-div-core.stdout.bin"
 core=core_path.read_bytes()
 assert pin(core)==dict(bytes=315476,sha256="262d789e6051a3d479b98077c665c808e556ceafa42a52638d86adc6d940a36b",git_blob="bdff05592f1da8491dde6bf21b9a9baf24a08508")
 previous_result=CORE_OBSERVATION/"RESULT.json"
 assert pin(previous_result.read_bytes())==dict(bytes=5904,sha256="1e2c840e70f945c1239b72e30d82c0fc87aec68123bee43d57e29a0b3252d4ae",git_blob="45c6c2f4388a84504ffe228ad61a2c772b76c868")
 original=json.loads(previous_result.read_bytes())
 assert original["status"]=="FAIL" and original["error"]=="AssertionError: " and len(original["calls"])==1
 call=original["calls"][0]
 assert call["label"]=="seed-div-core" and call["returncode"]==0 and not call["timed_out"] and call["root_reaped"] and not call["group_present_after_cleanup"] and call["stderr"]["bytes"]==0
 assert call["stdout"]==pin(core)
 source_schema=seed.splitlines()[0].split()[1].decode("ascii")
 assert source_schema=="hepta.hia.program.v9" and json.loads(core)["schema"]==source_schema
 result=dict(schema="hepta.current-budgeted-declared-div-emission-continuation.v1",status="STARTED",seed_source_head="1c4823c96d1223ced35020124fc4467e92bdf9c5",source_candidate="3dafdf1b1fbe8839121d961bf23e2c81563598a1",seed_transport_source_head="27cf72205df9af0c740f13c1f54acc078ee2b0df",seed_transport_run=49664052864,seed_transport_artifact=16939965597,normal_profile_source_git="90079799b03378fd17cbe6b9264490a6a816c438",selected_profile="div",profile_flags=flags,calls=[],images={},prior_failed_observation_preserved=True,prior_linker_input=pin(projected),front_and_object_reexecuted=False,linker_assembly_and_projection_reexecuted=False,linker_output_executed=False,installed_entry_executed=False,whole_core_selfhost_qualified=False,host=dict(system=platform.system(),machine=platform.machine(),release=platform.release()))
 result.update(retained_actual_seed_core=pin(core),retained_core_original_result=pin(previous_result.read_bytes()),declared_seed_schema=source_schema,previous_observer_schema_assumption_wrong=True,previous_observation_unchanged=True,seed_assembly_reexecuted=False)
 (ROOT/"images").mkdir(mode=0o700);(ROOT/"work").mkdir(mode=0o700)
 inputs={"source:seed-div":SOURCE,"source:linker":PREVIOUS/"calls/linker-core.stdin.bin","input:linker-projected":PREVIOUS/"calls/linker-flat.stdin.bin"}
 inputs.update({"input:actual-seed-core":core_path,"input:previous-result":previous_result,"input:previous-observer":CORE_OBSERVATION/"observe.py"})
 with zipfile.ZipFile(ARCHIVE) as z:
  rows=json.loads(gzip.decompress(z.read("SOURCE_BEFORE.json.gz")));entry=next(r for r in rows if r["path"]=="examples/hia_bootstrap/seed_div_backend.hepta")
  assert entry["git_blob"]==pin(seed)["git_blob"] and entry["sha256"]==pin(seed)["sha256"]
  result["seed_source_matches_actual_27cf_map"]=True
  for name,(member,size,digest) in IMAGES.items():
   raw=z.read(member);assert len(raw)==size and hashlib.sha256(raw).hexdigest()==digest
   p=ROOT/"images"/name;p.write_bytes(raw);p.chmod(0o500)
   result["images"][name]=dict(original_member=member,pin=pin(raw));inputs["image:"+name]=p
 before={k:stamp(p) for k,p in inputs.items()};result["inputs_before"]=before;error=None
 try:
  wire=run("seed-div-project","projector",[],b"["+core+b',"f0",1]',result);assert wire[:8]==b"HIAERW02"
  flat=run("seed-div-flat-v1","base",[],wire,result);assert flat and len(flat)<(1<<20)
  image=run("seed-div-transport","filter",[],b"HIAFLT01"+struct.pack("<Q",len(flat))+flat,result)
  assert image.startswith(b"\x7fELF") and image.endswith(flat)
  p=ROOT/"images/div";p.write_bytes(image);p.chmod(0o500);derived_before=stamp(p)
  result["constructed_div_image"]=pin(image)
  output=run("linker-flat-div","div",[],projected,result);assert output and len(output)<(1<<20)
  assert stamp(p)==derived_before
  result["linker_flat"]=pin(output);result["constructed_div_image_unchanged"]=True
  after={k:stamp(p) for k,p in inputs.items()};assert after==before
  result["inputs_after"]=after;result["complete_input_bytes_and_physical_identity_unchanged"]=True
  result["status"]="NATIVE_DIV_LINKER_EMISSION_PASS"
 except BaseException as exc:
  result["status"]="FAIL";result["error"]=type(exc).__name__+": "+str(exc);error=exc
 finally:
  result["wall_ns"]=time.monotonic_ns()-start;save("RESULT.json",(json.dumps(result,indent=2)+"\n").encode())
 print(json.dumps(dict(status=result["status"],calls=len(result["calls"]),div_image=result.get("constructed_div_image"),linker=result.get("linker_flat"),wall_ns=result["wall_ns"],error=result.get("error"))))
 if error:raise error
if __name__=="__main__":main()
