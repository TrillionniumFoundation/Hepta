"""Read complete actual four-call originals using stdlib only; never execute products."""
from pathlib import Path
import hashlib,json,os,stat,struct,time
P=Path(__file__).resolve().parent
A=P/"attempt001"
def pin(b):
 return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def stamp(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def capture(p):
 p=Path(p);s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and not p.is_symlink()
 parents={}
 for q in p.parents:
  t=q.lstat();assert stat.S_ISDIR(t.st_mode);parents[str(q)]=[t.st_dev,t.st_ino,t.st_mode,t.st_uid,t.st_gid]
 b=p.read_bytes();assert stamp(p.lstat())==stamp(s)
 return b,{**pin(b),"mode":stat.S_IMODE(s.st_mode),"physical":stamp(s),"parents":parents}
def read(p):
 b,_=capture(p);return json.loads(b),b
def check_snapshot(s,expected):
 assert not s["errors"] and set(s["files"])==set(map(str,expected))
 for path,row in s["files"].items():assert capture(Path(path))[1]==row,path
def main():
 start=time.monotonic_ns()
 phase,phase_raw=read(A/"phase/RESULT.json");outer,outer_raw=read(A/"RESULT.json")
 assert pin(phase_raw)["git_blob"]=="7979021a8b22ca1ff8887096349cac8309c050af"
 assert pin(outer_raw)["git_blob"]=="cfeb57ba95c0f11badaef54a2f84940852747fdc"
 config,config_raw=read(P/"INPUTS.json")
 assert pin(config_raw)["git_blob"]=="5e20604b544e735abb6dd9c29dce95e754d7a81f"
 expected_status="ORDINARY_COMPILER_SELF_SOURCE_PAIR_PASS"
 assert phase["status"]==outer["status"]==expected_status and len(phase["calls"])==4
 assert outer["phase_result"]==pin(phase_raw) and phase["complete_input_bytes_and_physical_identity_unchanged"] and outer["complete_input_bytes_and_physical_identity_unchanged"]
 assert phase["inputs_before"]==phase["inputs_after"] and outer["inputs_before"]==outer["inputs_after"]
 inputs={k:Path(r["path"]) for k,r in config["inputs"].items()}
 for k,p in inputs.items():assert pin(p.read_bytes())=={f:config["inputs"][k][f] for f in ("bytes","sha256","git_blob")}
 for name,row in config["sources"].items():assert pin((P/name).read_bytes())==row
 phase_paths=[P/x for x in ("INPUTS.json","phase.py","ordinary_frame.py","observation_io.py")]+list(inputs.values())
 outer_paths=[P/x for x in ("INPUTS.json","observe.py","phase.py","phase_entry.py","ordinary_frame.py","process_owner.py","observation_io.py")]+list(inputs.values())
 check_snapshot(phase["inputs_before"],phase_paths);check_snapshot(outer["inputs_before"],outer_paths)
 owner,owner_raw=read(A/"owner.json")
 assert outer["owner"]==dict(owner,supervisor_returncode=0,receipt_sha256=hashlib.sha256(owner_raw).hexdigest())
 assert owner["status"]=="OWNED_PROCESS_COMPLETED" and owner["returncode"]==0 and not owner["timed_out"]
 assert owner["cleanup"]["complete"] and owner["cleanup"]["observed_echild"]
 assert (owner["qualification_seconds"],owner["cleanup_seconds"])==(180,3)
 assert not owner["historical_descendant_inventory_complete"] and not (A/"phase.stderr").read_bytes()
 labels=["01-reference-original","02-reference-candidate","03-candidate-original","04-candidate-candidate"]
 assert [r["label"] for r in phase["calls"]]==labels
 source_old=inputs["original_hia"].read_bytes();source_new=inputs["candidate_hia"].read_bytes()
 reference=inputs["compiler"].read_bytes();observer=inputs["observer"].read_bytes()
 assert pin(reference)["git_blob"]=="0dcf581f59c1592397b4a65130163b74bffdebd9" and pin(observer)["git_blob"]=="a9056745fbfd37aac306940b3bb2610bee06212f"
 responses=[];images=[];semantics=[]
 for i,row in enumerate(phase["calls"]):
  folder=A/"phase/calls"/labels[i]
  rawrow,_=read(folder/"RESULT.json");assert rawrow=={k:v for k,v in row.items() if k!="compiler_semantics"}
  sem,_=read(folder/"SEMANTICS.json");assert sem==row["compiler_semantics"]
  assert row["returncode"]==0 and not row["timed_out"] and row["root_reaped"] and not row["group_present_after_wait"] and not row["group_present_after_cleanup"] and not row["observation_error"]
  assert (row["timeout_seconds"],row["term_seconds"],row["kill_seconds"])==(20,3,3)
  assert row["image_unchanged"] and row["image_before"]==row["image_after"]==capture(inputs["observer"])[1]
  assert row["argv"]==[str(inputs["observer"])]
  streams={}
  for stream in ("stdin","stdout","stderr"):
   b,c=capture(folder/(stream+".bin"));assert pin(b)==row[stream] and c==row[stream+"_observed"];streams[stream]=b
  assert not streams["stderr"]
  compiler=reference if i<2 else images[1]
  source=source_old if i%2==0 else source_new
  frame=b"HIAOBS02"+struct.pack("<6Q",len(compiler),len(source),1048576,1048576,0,(1<<64)-1)+compiler+source
  assert streams["stdin"]==frame and sem["frame"]==pin(frame)
  actual=streams["stdout"]
  assert actual[:8]==b"HIAOBR02" and len(actual)==24+len(source)+2*1048576
  returned,elapsed=struct.unpack_from("<2Q",actual,8)
  assert 0<returned<=1048576 and 0<=elapsed<=row["wall_ns"] and sem["return_u64"]==returned and sem["native_elapsed_ns"]==elapsed
  assert actual[24:24+len(source)]==source
  output=actual[24+len(source):24+len(source)+1048576];workspace=actual[24+len(source)+1048576:]
  assert output==(folder/"output.full.bin").read_bytes() and workspace==(folder/"workspace.full.bin").read_bytes()
  assert sem["source"]==pin(source) and sem["compiler"]==pin(compiler) and sem["full_output"]==pin(output) and sem["full_workspace"]==pin(workspace) and sem["stdout"]==pin(actual)
  assert sem["compiler_before"]==sem["compiler_after"] and sem["compiler_full_bytes_and_physical_unchanged"]
  target=inputs["compiler"] if i<2 else A/"phase/candidate-compiler.flat"
  assert capture(target)[1]==sem["compiler_before"]
  images.append(output[:returned]);assert pin(images[-1])==sem["produced_image"]
  responses.append(actual);semantics.append(sem)
 assert images[0]==images[2]==reference and images[1]==images[3]==(A/"phase/candidate-compiler.flat").read_bytes()
 assert stat.S_IMODE((A/"phase/candidate-compiler.flat").stat().st_mode)==0o600
 pairs=[]
 for i,j,name in ((0,2,"ORIGINAL_SOURCE_PAIR.json"),(1,3,"CANDIDATE_SOURCE_PAIR.json")):
  a,b=responses[i],responses[j];assert a[:16]==b[:16] and a[24:]==b[24:]
  recorded,_=read(A/"phase"/name);assert recorded==phase["pairs"][len(pairs)]
  assert recorded["original_stdout"]==pin(a) and recorded["candidate_stdout"]==pin(b)
  assert recorded["original_elapsed"]==pin(a[16:24]) and recorded["candidate_elapsed"]==pin(b[16:24])
  assert recorded["dynamic_field_only"]==[16,24] and recorded["header_return_source_full_output_full_workspace_equal"]
  pairs.append({"source":"original" if i==0 else "candidate","old_native_ns":semantics[i]["native_elapsed_ns"],"new_native_ns":semantics[j]["native_elapsed_ns"],"complete_static_response_equal":True,"full_response_bytes":len(a)})
 check_snapshot(phase["inputs_after"],phase_paths);check_snapshot(outer["inputs_after"],outer_paths)
 report={"schema":"hepta.private-header-compiler-original-readback.v1","status":"COMPLETE_ORIGINAL_READBACK_PASS",
  "reader_product_calls":0,"project_imports":0,"native_calls_observed":4,"original_source":"1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0",
  "phase":pin(phase_raw),"outer":pin(outer_raw),"owner":pin(owner_raw),
  "complete_inputs_bytes_and_physical_equal":True,"phase_input_files":len(phase_paths),"outer_input_files":len(outer_paths),
  "original_b3_full_bytes_reproduced":True,"candidate_compiler":pin(images[1]),"candidate_self_output_full_bytes_equal":True,
  "both_complete_source_output_workspace_pairs_equal":True,"pairs":pairs,"dynamic_field_only":[16,24],
  "default_enabled":False,"whole_cold_qualified":False,"arbitrary_budget_equivalence_claimed":False,
  "historical_descendant_inventory_complete":False,
  "performance_scope":"one sequential pair per full input; no statistical conclusion",
  "elapsed_ns":time.monotonic_ns()-start}
 target=P/"ORIGINAL_READBACK.json";assert not target.exists();target.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
 print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
