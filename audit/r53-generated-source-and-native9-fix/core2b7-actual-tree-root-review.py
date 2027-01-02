import hashlib,json,pathlib,time
P=pathlib.Path("/tmp/hia-root-r52-a79e-r1"); start=time.monotonic()
def blob(b): return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def trees(rows):
 root={}
 for r in rows:
  bits=r["path"].split("/"); d=root
  assert all(x and x not in (".","..") for x in bits)
  for bit in bits[:-1]: d=d.setdefault(bit,{})
  assert bits[-1] not in d
  d[bits[-1]]=(r["mode"],r.get("git_blob",r.get("sha")))
 out={}
 def build(d,path):
  entries=[]
  for name,v in d.items():
   if isinstance(v,dict): mode,sha,kind="40000",build(v,(path+"/" if path else "")+name),True
   else: mode,sha=v; mode=mode.lstrip("0");kind=False
   entries.append((name,mode,sha,kind))
  raw=b"".join(mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(sha) for name,mode,sha,kind in sorted(entries,key=lambda v:(v[0]+("/" if v[3] else "")).encode()))
  sha=hashlib.sha1(b"tree "+str(len(raw)).encode()+b"\0"+raw).hexdigest();out[path]=sha;return sha
 return build(root,""),out
carrier_path=pathlib.Path("/tmp/hia-core-fcc0-json-spans-branchfix-a79e-r1/FINAL_CARRIER.json")
cb=carrier_path.read_bytes();assert len(cb)==6062889 and hashlib.sha256(cb).hexdigest()=="f9b58a425253321b62bc127a694e3e041c6baab042cf4008b148df00ae209291"
c=json.loads(cb); x=json.loads((P/"CORE2B7_REVIEW_INPUTS.json").read_bytes())
commit=json.loads(x["commit_original_utf8"]);actual=json.loads(x["tree_original_utf8"])
assert commit["sha"]=="2b7ea66096e3e4d1405b768fcff187a2959d3696"
assert commit["tree"]["sha"]==actual["sha"]=="548f9bd949ae7271d53fa5ab41c0381e42513145"
assert [p["sha"] for p in commit["parents"]]==["ae8eec6f88bc1adce0f956c34593437206fa7100"]
assert actual["truncated"] is False
rows=[r for r in actual["tree"] if r["type"]=="blob"]
assert len(rows)==7511 and sum(r["size"] for r in rows)==303865034
assert all(r["type"] in ("blob","tree") for r in actual["tree"])
parent_sha,parent_dirs=trees(c["candidate_source_rows"])
assert parent_sha==c["candidate_tree"]=="63eeaca017830b35577094dac41064e4c9c7a715"
after_sha,after_dirs=trees(rows);assert after_sha==actual["sha"]
for r in actual["tree"]:
 if r["type"]=="tree": assert r["sha"]==after_dirs[r["path"]],r["path"]
old={r["path"]:r for r in c["candidate_source_rows"]}; new={r["path"]:r for r in rows}
assert set(old)==set(new)
changed=[p for p in old if (old[p]["git_blob"],old[p]["mode"],old[p]["bytes"])!=(new[p]["sha"],new[p]["mode"],new[p]["size"])]
assert set(changed)=={o["path"] for o in x["outputs"]} and len(changed)==4
outputs=[]
for o in x["outputs"]:
 p=blob(o["utf8"].encode());assert p["git_blob"]==o["git_blob"]==new[o["path"]]["sha"];assert p["bytes"]==o["bytes"]==new[o["path"]]["size"]
 outputs.append({"path":o["path"],**p})
manifest_bytes=x["manifest_utf8"].encode();assert blob(manifest_bytes)=={"bytes":301500,"sha256":"a1680193d82937d0c1de1a072cf41b257617a8fbe0f8a020b47fb5e5a9e6e1c2","git_blob":"d9f5e2cf401f63a49e616b1ddb193d2c752a5907"}
m=json.loads(manifest_bytes);assert m["source_seed"]==commit["parents"][0]["sha"] and m["source_seed_tree"]==parent_sha and m["generated_source_tree"]==after_sha
assert m["original_file_count"]==111 and m["original_bytes"]==64032120
out={"schema":"hia.core2b7.actual-child-root-tree-review.v1","status":"PASS_ACTUAL_TREE_AND_FOUR_FULL_OUTPUTS","child":commit["sha"],"tree":after_sha,"parent":commit["parents"][0]["sha"],"parent_tree":parent_sha,"files":len(rows),"source_bytes":303865034,"all_tree_objects_verified":len(after_dirs),"unchanged_source_files":len(rows)-4,"added_paths":[],"deleted_paths":[],"outputs":outputs,"original_manifest":blob(manifest_bytes),"actual_commit_api":blob(x["commit_original_utf8"].encode()),"actual_tree_api":blob(x["tree_original_utf8"].encode()),"original_execution_files_declared":111,"original_execution_bytes_declared":64032120,"original_execution_stream_semantic_review":"Delegated original ZIP review still required; no native/formal/release claim from this metadata check.","project_executions":0,"source_gate_reruns":0,"native_executions":0,"elapsed_seconds":time.monotonic()-start}
(P/"CORE2B7_ROOT_REVIEW.json").write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
print(json.dumps({"status":out["status"],"child":out["child"],"source_files":out["files"],"source_bytes":out["source_bytes"],"tree_objects":len(after_dirs),"changed_files":changed,"elapsed_seconds":out["elapsed_seconds"]}))

