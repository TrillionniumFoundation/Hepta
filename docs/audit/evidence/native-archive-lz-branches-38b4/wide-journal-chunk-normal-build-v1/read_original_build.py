"""Read the completed ordinary compiler component; do not execute products."""
from pathlib import Path
import hashlib,json,stat,struct,zipfile,time
HERE=Path(__file__).resolve().parent
def pin(b):
 return {"bytes":len(b),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest(),"sha256":hashlib.sha256(b).hexdigest()}
def main():
 start=time.monotonic();out=HERE/"attempt001";outer=json.loads((out/"RESULT.json").read_bytes());phase_raw=(out/"phase/RESULT.json").read_bytes();phase=json.loads(phase_raw)
 assert outer["status"]==phase["status"]=="NORMAL_DRIVER_COMPONENT_BUILD_PASS"
 assert pin(phase_raw)==outer["phase_result"] and outer["complete_input_bytes_and_physical_identity_unchanged"] is True and phase["complete_input_bytes_and_physical_identity_unchanged"] is True
 assert outer["inputs_before"]==outer["inputs_after"] and phase["inputs_before"]==phase["inputs_after"]
 for snapshots in (outer,phase):
  for which in ("inputs_before","inputs_after"):
   assert not snapshots[which]["errors"]
   for path,row in snapshots[which]["files"].items():assert pin(Path(path).read_bytes())=={k:row[k] for k in ("bytes","git_blob","sha256")},path
 owner=outer["owner"]
 assert owner["status"]=="OWNED_PROCESS_COMPLETED" and owner["returncode"]==0 and owner["supervisor_returncode"]==0 and not owner["timed_out"]
 assert owner["qualification_seconds"]==180 and owner["cleanup_seconds"]==3 and owner["cleanup"]["complete"] is True and owner["cleanup"]["observed_echild"] is True and owner["cleanup"]["leader_reaped"] is True and owner["cleanup"]["remaining_direct_children"]==[]
 assert len(phase["calls"])==8
 for row in phase["calls"]:
  d=out/"phase/calls"/row["label"]
  for stream in ("stdin","stdout","stderr"):
   b=(d/(stream+".bin")).read_bytes();assert pin(b)==row[stream]
  assert row["returncode"]==0 and row["timed_out"] is False and row["root_reaped"] is True and not row["group_present_after_cleanup"] and row["observation_error"]=={}
  assert row["timeout_seconds"]==30 and row["term_seconds"]==row["kill_seconds"]==3 and row["image_before"]==row["image_after"]
  assert pin(Path(row["image_path"]).read_bytes())=={k:row["image_before"][k] for k in ("bytes","git_blob","sha256")}
 differences={}
 for variant in ("original","candidate"):
  image=(out/"phase"/(variant+"-driver.elf")).read_bytes();flat=(out/"phase"/(variant+"-policy.flat")).read_bytes()
  assert pin(image)==phase[variant]["driver"] and pin(flat)==phase[variant]["flat"]
  assert stat.S_IMODE((out/"phase"/(variant+"-driver.elf")).stat().st_mode)==0o600
  author=(HERE.parent/(variant+".core.json")).read_bytes();canonical=(out/"phase/calls"/(("01-" if variant=="original" else "05-")+variant+"-core")/"stdout.bin").read_bytes()
  assert len(author)==932221 and len(canonical)==932220 and author==canonical+b"\n"
  differences[variant]={"author_serialized_json":pin(author),"actual_native_canonical_json":pin(canonical),"exact_relation":"author bytes = actual native canonical bytes + one LF"}
 members=[]
 zip_path=HERE/"NORMAL_BUILD_ORIGINALS.zip"
 with zipfile.ZipFile(zip_path,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  sources=[p for p in HERE.rglob("*") if p.is_file() and p!=zip_path]
  sources.extend(HERE.parent/n for n in ("original.hepta","candidate.hepta","original-policy.py.txt","candidate-policy.py.txt","POLICY.diff","BASELINE.json","SOURCE_CONTROLS.json","render_baseline.py","render_candidate_controls.py"))
  for p in sorted(sources):
   assert p.is_file() and not p.is_symlink();b=p.read_bytes();rel=("normal-build/"+str(p.relative_to(HERE))) if p.is_relative_to(HERE) else "source/"+p.name
   z.writestr(rel,b);members.append({"path":rel,"source":str(p),"mode":stat.S_IMODE(p.stat().st_mode),**pin(b)})
 with zipfile.ZipFile(zip_path) as z:
  assert len(z.infolist())==len(members)
  for row in members:assert pin(z.read(row["path"]))=={k:row[k] for k in ("bytes","git_blob","sha256")}
 report={"schema":"hepta.audit.wide-chunk-normal-original-readback.v1","status":"COMPLETE_ORIGINAL_READBACK_PASS","normal_component_status":outer["status"],"source_head":"1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0","actual_native_calls":8,"repeated_native_calls":0,"native_driver_calls":0,"whole_cold_qualified":False,"performance_claimed":False,"source_and_canonical_serialization":differences,"complete_streams_and_source_pins_checked":True,"owner_cleanup_checked":True,"driver_outputs_inert_mode600":True,"capsule":pin(zip_path.read_bytes()),"members":members,"seconds":time.monotonic()-start}
 raw=(json.dumps(report,indent=2,sort_keys=True)+"\n").encode();(HERE/"NORMAL_BUILD_READBACK.json").open("xb").write(raw)
 print(json.dumps({"result":pin(raw),"capsule":report["capsule"],"members":len(members),"expanded":sum(r["bytes"] for r in members),"seconds":report["seconds"]},sort_keys=True))
if __name__=="__main__":main()
