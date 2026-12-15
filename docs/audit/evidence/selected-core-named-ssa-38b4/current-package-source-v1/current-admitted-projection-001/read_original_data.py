from pathlib import Path
import hashlib,json
root=Path("/workspace/scratch/38b49c2e4241/platform-38b4/current-admitted-projection-001")
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def merkle(files):
 nodes={}
 for f in files:
  cursor=nodes
  parts=f["path"].split("/")
  for p in parts[:-1]:cursor=cursor.setdefault(p,{})
  cursor[parts[-1]]=(f["mode"],f["sha"])
 def tree(n):
  rows=[]
  for name,v in n.items():
   mode,sha=("40000",tree(v)) if isinstance(v,dict) else v
   rows.append(((name+("/" if isinstance(v,dict) else "")).encode(),mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(sha)))
  raw=b"".join(v for _,v in sorted(rows))
  return hashlib.sha1(b"tree "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
 return tree(nodes)
actual=json.loads(Path("/tmp/hia-current-projection-tree-readback-38b4.json").read_bytes())
assert not actual["truncated"]
leaves=[{k:x[k] for k in ("path","mode","type","sha","size")} for x in actual["tree"] if x["type"]=="blob"]
original_path=Path("/tmp/hia-normal-package-49633842651-original-38b4-v1/history-inputs/normal-author-001/AFTER_GENERATE.json")
original_raw=original_path.read_bytes()
assert pin(original_raw)["git_blob"]=="72c3e64df7debdb60172ec536cc95e295222fe88"
original=json.loads(original_raw)
expect=json.loads((root/"CANDIDATE_TREE.json").read_bytes())
assert len(leaves)==expect["candidate_files"]
assert sum(x["size"] for x in leaves)==expect["candidate_bytes"]
assert merkle(leaves)==expect["candidate_tree"]==actual["sha"]
assert set(original)=={"errors","files"} and original["errors"]=={}
files=original["files"]
assert isinstance(files,dict),type(files)
base=[]
for path,row in files.items():
 assert row["mode"] in (0o644,0o755)
 base.append({"path":path,"mode":"100755" if row["mode"]==0o755 else "100644","type":"blob","sha":row["git_blob"],"size":row["bytes"]})
assert len(base)==11344
assert merkle(base)==expect["base_tree"]
derived={r["path"]:r for r in base}
for row in expect["additions"]:
 assert row["path"] not in derived
 derived[row["path"]]=row
assert sorted(leaves,key=lambda x:x["path"])==sorted(derived.values(),key=lambda x:x["path"])
before_raw=(root/"source-controls-attempt001/BEFORE.json").read_bytes()
after_raw=(root/"source-controls-attempt001/AFTER.json").read_bytes()
assert before_raw==after_raw
before=json.loads(before_raw)
assert set(before)=={"errors","files"} and before["errors"]=={}
assert len(before["files"])==57
for path,row in before["files"].items():
 expected=derived[path]
 assert row["git_blob"]==expected["sha"] and row["bytes"]==expected["size"]
 assert row["physical"][2] & 0o777 == int(expected["mode"][-3:],8)
result=json.loads((root/"source-controls-attempt001/RESULT.json").read_bytes())
unit=json.loads((root/"source-controls-attempt001/UNIT_RESULT.json").read_bytes())
assert result["success"] and result["source_unchanged"] and result["returncode"]==0 and not result["timed_out"]
assert result["root_reaped"] and result["echild_after_reap"] and result["group_absent_after_cleanup"] and not result["group_present_after_wait"]
assert (result["budget_seconds"],result["term_seconds"],result["kill_seconds"])==(60,3,3)
assert (unit["testsRun"],unit["failures"],unit["errors"],unit["skipped"])==(10,0,0,0)
assert unit["portable_selection_before_and_after"] and not unit["target_execution_requested"] and not unit["native_product_gate"] and not unit["executed_code_attested"]
for output,key in (("BEFORE.json","source_before"),("AFTER.json","source_after"),("stdout","stdout"),("stderr","stderr"),("UNIT_RESULT.json","UNIT_RESULT.json")):
 assert pin((root/"source-controls-attempt001"/output).read_bytes())==result[key]
record={"status":"SOURCE_DATA_AND_GIT_METADATA_READBACK_PASS","source_commit":"4b209a332e52a8753d5cc7e04023e169159fe087","tree":actual["sha"],"base_commit":expect["base_commit"],"base_tree":expect["base_tree"],"old_files_preserved":len(base),"new_files":len(expect["additions"]),"all_files":len(leaves),"all_bytes":sum(x["size"] for x in leaves),"original_tree_map":pin(original_raw),"source_maps_before_after_equal":True,"controls":{"tests":unit["testsRun"],"failures":0,"errors":0,"skips":0,"elapsed_ns":result["elapsed_ns"],"budget_seconds":60,"term_seconds":3,"kill_seconds":3,"root_reaped":True,"group_absent":True,"echild":True},"qualification":{"portable_source_data_only":True,"new_physical_full_repository_read":False,"executed_code_attested":False,"native_object":False,"compiler_build_shortened":False,"old_profiles_unchanged":True}}
raw=(json.dumps(record,indent=2)+"\n").encode()
(root/"ORIGINAL_DATA_READBACK.json").write_bytes(raw)
print(json.dumps({"record":record,"pin":pin(raw)}))

