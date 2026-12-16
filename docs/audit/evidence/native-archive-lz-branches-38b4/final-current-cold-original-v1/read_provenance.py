"""Check current cold provenance using its completed full-member readback; no native execution."""
from pathlib import Path
import gzip,hashlib,json,stat,struct,zipfile
ROOT=Path(__file__).resolve().parent
CONSTRUCT=Path("/tmp/hepta-native-continuation-38b4-construct-recovery-002")
SOURCE="/home/runner/work/Hepta/Hepta/product"
SUPPLIER="/home/runner/work/_temp/hia-authority-entry-construct-export-49747913781-1/evidence"
EVIDENCE="/home/runner/work/_temp/hia-final-common-full-cold-post-49752910836-1/evidence"
def pin(b):
 return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest())
def tree_sha(rows):
 root={}
 for r in rows:
  p=r["path"].split("/");at=root
  for x in p[:-1]:at=at.setdefault(x,{})
  assert p[-1] not in at;at[p[-1]]=(r["mode"],r["git_blob"])
 def visit(at):
  rows=[]
  for n,v in at.items():
   if isinstance(v,dict):mode,sha,key="40000",visit(v),n.encode()+b"/"
   else:mode,sha=v;key=n.encode()
   rows.append((key,mode.encode()+b" "+n.encode()+b"\0"+bytes.fromhex(sha)))
  b=b"".join(v for _,v in sorted(rows));return hashlib.sha1(b"tree "+str(len(b)).encode()+b"\0"+b).hexdigest()
 return visit(root)
def encoded(v):return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
original_manifest_raw=(CONSTRUCT/"readback/MANIFEST.json").read_bytes()
assert pin(original_manifest_raw)["git_blob"]=="d16d96ffc0f869eaab4a1d51b5bb81ea19b90e6f"
original_manifest=json.loads(original_manifest_raw)
source_pins_raw=(CONSTRUCT/"readback-v1/members/inputs/preparation/after-source-pins.json").read_bytes()
assert pin(source_pins_raw)["git_blob"]=="7d0ffb6df5a441da140e332bc8abda1bfb13133f"
source_paths=set(json.loads(source_pins_raw));assert len(source_paths)==1916
source_paths.add("tools/hia_native_cold_chain.py");assert len(source_paths)==1917
metadata_names={"ORIGINAL_ACTIONS_RUN.json","ORIGINAL_ACTIONS_ARTIFACT.json","ORIGINAL_MEMBER_MANIFEST.json",
 "ORIGINAL_observation_RESULT.json","ORIGINAL_build_qualification.json","ORIGINAL_export_qualification.json",
 "ORIGINAL_inputs_preparation_report.json"}
expected_keys={SOURCE+"/"+p for p in source_paths}
expected_keys.update(SUPPLIER+"/"+r["path"] for r in original_manifest["members"])
expected_keys.update(EVIDENCE+"/inputs/"+n for n in metadata_names)
expected_keys.update((EVIDENCE+"/chain/qualification.json","/home/runner/work/Hepta/Hepta/audit/observe_native_cold_post.py"))
assert len(expected_keys)==1917+2042+7+1+1==3968
rb=json.loads((ROOT/"readback/RESULT.json").read_bytes());assert rb["status"]=="DATA_INTEGRITY_PASS_ORIGINAL_COLD_FAIL"
manifest=json.loads((ROOT/"readback/MANIFEST.json").read_bytes());idx={r["path"]:r for r in manifest["members"]}
assert manifest["archive"]==rb["archive"] and len(idx)==2028
with zipfile.ZipFile(ROOT/"original.zip") as z:
 def raw(name):
  b=z.read(name);assert pin(b)=={k:idx[name][k] for k in ("bytes","sha256","git_blob")};return b
 outer=json.loads(raw("observation/RESULT.json"));chain=json.loads(raw("chain/qualification.json"))
 before=raw("observation/SOURCE_BEFORE.json.gz");after=raw("observation/SOURCE_AFTER.json.gz");assert before==after
 source_raw=gzip.decompress(before);source=json.loads(source_raw)
 assert len(source)==11353 and sum(r["bytes"] for r in source)==722521819
 assert all(r["matches_git"] is True and r["git_blob"]==r["expected_git_blob"] and r["actual_mode"]==(int(r["mode"],8)&0o7777) for r in source)
 assert tree_sha(source)=="d505ded60ec6f80c10c2bd14a02e9a897db3c640"
 source_index={r["path"]:r for r in source}
 for name in ("source_before","source_after"):
  assert {k:outer[name][k] for k in ("bytes","sha256")}=={k:pin(source_raw)[k] for k in ("bytes","sha256")}
  assert outer[name]["files"]==11353 and outer[name]["source_bytes"]==722521819
  assert outer[name]["errors"]==outer[name]["unknown"]==[]
 assert outer["source_head"]=="1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0"
 assert outer["source_unchanged"] is True and outer["source_modified"] is False
 assert outer["changed_sources"]==outer["postflight_errors"]==[]
 assert outer["state_before"]==outer["state_after"] and outer["state_before"]["status"]==""
 assert outer["runner_before"]==outer["runner_after"] and outer["runner_unchanged"] is True
 runner=outer["runner_before"];assert runner["head"]=="6de46fb66f7f946691cbd2ce328dd8cb560fa4ab" and runner["tree"]=="598f96069257047e2b2560bc6ea00974a23b6d2b"
 assert tree_sha([dict(r,mode=oct(stat.S_IFREG|r["mode"])[2:]) for r in runner["files"]])==runner["tree"]
 assert pin(raw("observation/DRIVER.py"))["git_blob"]=="bf7cf1d6e8b34b04f020dde2d67b916ea77ce4ef"
 captured=outer["captured_inputs_before"]
 assert captured==outer["captured_inputs_after"] and set(captured)==expected_keys
 assert outer["all_captured_inputs_attempted"] and outer["restored_all_members_and_directories_unchanged"]
 restored=json.loads(raw("observation/RESTORATION.json"));assert len(restored["files"])==2042
 assert restored["artifact"]==original_manifest["archive"] and restored["original_locations_preserved"]
 assert not restored["old_physical_identity_reused"] and restored["explicit_new_physical_identity"]
 assert restored["directories"]==outer["restored_directories_after"]
 original_index={r["path"]:r for r in original_manifest["members"]}
 for r in restored["files"]:
  full=SUPPLIER+"/"+r["path"];assert {k:v for k,v in r.items() if k!="path"}==captured[full]
  expected=original_index[r["path"]]
  assert all(r[k]==expected[k] for k in ("bytes","sha256","git_blob","mode"))
 for p,r in captured.items():
  assert len(r["physical_stamp"])==8 and all(type(x) is int for x in r["physical_stamp"]) and r["physical_stamp"][-1]==1
  if p.startswith(SOURCE+"/"):expected=source_index[p[len(SOURCE)+1:]]
  elif p.startswith(SUPPLIER+"/"):expected=original_index[p[len(SUPPLIER)+1:]]
  elif p.startswith(EVIDENCE+"/"):expected=idx[p[len(EVIDENCE)+1:]]
  else:assert p=="/home/runner/work/Hepta/Hepta/audit/observe_native_cold_post.py";expected=idx["observation/DRIVER.py"]
  assert all(r[k]==expected[k] for k in ("bytes","sha256","git_blob"))
 assert outer["status"]=="FAIL" and chain["passed"] is False
 assert outer["whole_cold_qualified"] is False and chain["whole_cold_qualified"] is False
 assert chain["qualification_wall_limit_seconds"]==180 and chain["cleanup_wall_limit_seconds"]==3
 assert [r["label"] for r in chain["commands"]]==["full-cold"]
 command=chain["commands"][0];assert command["returncode"]==1 and command["terminal"] and command["leader_terminal"] and command["process_group_terminal"]
 assert command["observer_timeout_seconds"]==360 and not command.get("observer_timeout",False)
 for name in ("stdout","stderr"):
  b=raw("chain/full-cold."+name);assert not b and {k:pin(b)[k] for k in ("bytes","sha256")}==command[name]
 owner=raw("chain/cold/process-owner.receipt");w=struct.unpack_from("<32Q",owner)
 assert owner[:8]==b"HIACOR01" and len(owner)==256+w[16]*40+w[18]*48
 assert w[6:8]==(180,3000000000) and w[1]==2 and w[9]==124 and w[10]==1
 assert w[12:14]==(1,1) and w[14]==w[15]==w[17]==w[21]==w[24]==0 and w[22]==1
 assert w[5]==w[4]+180000000000 and w[20]==w[19]+3000000000
 assert w[5]<=w[19]<=w[23]<=w[20]
 result={"schema":"hepta.audit.current-cold-complete-provenance-readback.v1","status":"DATA_READBACK_PASS_ORIGINAL_OWNER_TIMEOUT",
  "original_run":49752910836,"original_job":153268453219,"artifact_id":16978330555,"archive":rb["archive"],
  "source_head":outer["source_head"],"source_tree":outer["source_tree"],"source_files":11353,"source_bytes":722521819,
  "source_full_byte_mode_git_maps_equal":True,"runner_full_maps_equal":True,
  "captured_keys_independently_derived":True,"captured_count":3968,"captured_classes":{"source":1917,"restored_original":2042,"input_metadata":7,"chain_report":1,"audit":1},
  "all_captured_bytes_and_physical_stamps_equal":True,"all_restored_original_rows_and_directories_equal":True,
  "original_outer_status":"FAIL","first_stage_returncode":1,"first_stage_seconds":command["elapsed_ns"]/1e9,
  "original_owner":{"status":w[1],"returncode":w[9],"deadline_expired":w[10],"seconds":w[6],"cleanup_seconds":w[7]/1e9,"native_until_cleanup_seconds":(w[19]-w[4])/1e9,"actual_cleanup_seconds":(w[23]-w[19])/1e9,"cleanup_expired":w[21],"kernel_echild":w[13],"final_owned_count":w[24]},
  "remaining_five_stages_executed":False,"whole_cold_qualified":False,"whole_native_delivery_qualified":False,
  "scope":"Reuses the completed full-member CRC/SHA/Git readback; checks complete original maps, independent capture set and native owner bytes. No new original product call.",
  "project_imports":0,"product_executions":0}
 (ROOT/"PROVENANCE_READBACK.json").write_bytes(encoded(result))
 print(json.dumps(result,sort_keys=True,indent=2))
