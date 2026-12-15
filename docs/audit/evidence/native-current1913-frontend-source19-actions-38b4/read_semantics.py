import gzip,hashlib,json,pathlib,re
R=pathlib.Path("/tmp/native1913-frontend19-originals-v1");D=R/"members"
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
r=json.loads((D/"RESULT.json").read_text());t=r["test"]
assert r["passed"] and r["source_only"] and not r["native_executed"] and not r["whole_cold_qualified"]
assert r["source_head"]=="307db4c5cc79d931f86914a502f2dde0895095b8" and r["source_tree"]=="39b5a497fcc637141674e1d05c0ac973175a1c37"
assert r["source_before"]==r["source_after"] and r["runner_before"]==r["runner_after"] and r["source_unchanged"] and r["runner_unchanged"]
assert [r[k] for k in ("test_seconds","cleanup_seconds","cleanup_escalation_seconds")]==[180,3,3]
assert [t[k] for k in ("tests","skipped","returncode","timeout","group_terminal","echild")]==[19,0,0,False,True,True]
for k in ("stdout","stderr"):
 b=(D/(k+".bin")).read_bytes();assert {x:pin(b)[x] for x in ("bytes","sha256")}==t[k]
ids=[s.split(" ",1)[0] for s in (D/"stderr.bin").read_text().splitlines() if s.startswith("test_") and s.endswith(" ... ok")]
assert len(ids)==len(set(ids))==19 and set(ids)==set(r["test_methods"])
gz=(D/"SOURCE_BEFORE.json.gz").read_bytes();assert gz==(D/"SOURCE_AFTER.json.gz").read_bytes()
raw=gzip.decompress(gz);assert {x:pin(raw)[x] for x in ("bytes","sha256")}==r["source_before"]["map"]
m=json.loads(raw);assert len(m)==11250 and sum(x["bytes"] for x in m.values())==704722235
trie={}
for path,row in m.items():
 assert row["git_mode"] in ("100644","100755") and row["nlink"]==1 and len(row["physical"])==9 and all(type(v) is int for v in row["physical"])
 assert row["physical"][2]&0o170000==0o100000 and row["physical"][5]==1 and row["physical"][6]==row["bytes"]
 here=trie;parts=path.split("/")
 for name in parts[:-1]:here=here.setdefault(name,{})
 assert parts[-1] not in here;here[parts[-1]]=(row["git_mode"],row["git_blob"])
def tree(d):
 out=bytearray()
 for name,v in sorted(d.items(),key=lambda kv:(kv[0]+("/" if type(kv[1]) is dict else "")).encode()):
  mode,sha=("40000",tree(v)) if type(v) is dict else v
  out.extend(mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(sha))
 return hashlib.sha1(b"tree "+str(len(out)).encode()+b"\0"+out).hexdigest()
assert tree(trie)==r["source_tree"]
b=(D/"SOURCE_BEFORE.commit").read_bytes();assert b==(D/"SOURCE_AFTER.commit").read_bytes()
assert hashlib.sha1(b"commit "+str(len(b)).encode()+b"\0"+b).hexdigest()==r["source_head"]
for n,row in r["runner_before"]["files"].items():assert pin((D/"runner"/n).read_bytes())=={k:row[k] for k in ("bytes","sha256","git_blob")}
assert pin((D/"HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes())["sha256"]==r["native_authority"]["sha256"]
assert r["native_contract_relation"]["changed_actual_inputs"]==[] and r["native_contract_relation"]["source_inputs"]==1912
o={"schema":"hepta.source19-original-readback.v1","passed":True,"run_id":49565808533,"job_id":152617576231,"source_head":r["source_head"],"tree_recomputed":tree(trie),"source_files":11250,"source_bytes":704722235,"full_source_map_bytes_and_physical_integer_arrays_equal":True,"raw_source_commit_exact":True,"runner_before_after_and_two_files_exact":True,"test_ids":ids,"tests":19,"skipped":0,"owner_seconds":t["seconds"],"outer_seconds":r["seconds"],"original_budget":[180,3,3],"returncode":0,"timeout":False,"process_group_terminal":True,"direct_echild":True,"authority_files":1913,"source_inputs":1912,"product_execution":False,"native_and_canonical_qualification_granted":False}
b=(json.dumps(o,indent=2,sort_keys=True)+"\n").encode();(R/"READBACK.json").write_bytes(b);print(json.dumps({"result":o,"pin":pin(b)}))
