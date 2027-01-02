from __future__ import annotations
import ast,hashlib,json,time
from pathlib import Path
R=Path("/tmp/hia-root-r52-a79e-r1");started=time.monotonic()
I=json.loads((R/"NATIVE9_GENERATION_ROOT_INPUTS.json").read_bytes());C=json.loads(I["carrier_utf8"])
def oid(kind,b):return hashlib.sha1(kind.encode()+b" "+str(len(b)).encode()+b"\0"+b).hexdigest()
def pin(p,b):
 assert len(b)==p["bytes"]
 assert hashlib.sha256(b).hexdigest()==p["sha256"]
 assert oid("blob",b)==p["git_blob"]
def tree(rows):
 dirs={"":{}};out={}
 for row in rows:
  parts=row["path"].split("/");p=""
  for n in parts[:-1]:
   child=p+"/"+n if p else n;dirs.setdefault(child,{});dirs[p][n]=("40000",child,True);p=child
  assert parts[-1] not in dirs[p];dirs[p][parts[-1]]=(row["mode"],row["git_blob"],False)
 for p in sorted(dirs,key=lambda s:(s.count("/"),len(s)),reverse=True):
  b=b""
  for n,(m,v,d) in sorted(dirs[p].items(),key=lambda kv:(kv[0]+("/" if kv[1][2] else "")).encode()):
   b+=m.encode()+b" "+n.encode()+b"\0"+bytes.fromhex(out[v] if d else v)
  out[p]=oid("tree",b)
 return out
pin({"bytes":4749851,"sha256":"859c2f62f4c53695fccea3b014780f913a83143336e412bf7055ce9cf12e6a1e","git_blob":"acd63a875c02d6e411e221b4562030564d229e5b"},I["carrier_utf8"].encode())
assert C["source_parent"]==I["actual_parent_commit"]["sha"]=="3bb407c9c2f12f5ba7fb60af5e763fde2d7c491c"
assert C["source_parent_tree"]==I["actual_parent_tree"]["sha"]=="ca80597f6ff8272ab365c980b361a063270ff68e"
assert I["actual_parent_commit"]["tree"]["sha"]==C["source_parent_tree"]
assert not I["actual_parent_tree"]["truncated"]
actual={r["path"]:r for r in I["actual_parent_tree"]["tree"] if r["type"]=="blob"}
parent={r["path"]:r for r in C["parent_source_rows"]};candidate={r["path"]:r for r in C["candidate_source_rows"]}
assert actual.keys()==parent.keys()==candidate.keys() and len(actual)==7511
for p,a in actual.items():assert (a["sha"],a["size"],a["mode"])==(parent[p]["git_blob"],parent[p]["bytes"],parent[p]["mode"])
changed=sorted(p for p in parent if parent[p]!=candidate[p]);assert changed==sorted(C["changed_files"]) and len(changed)==6
F={f["path"]:f for f in C["files"]};assert len(F)==9
spans=0
for p,f in F.items():
 for k in ("before","after"):pin(f[k],f[k+"_utf8"].encode())
 assert parent[p]["git_blob"]==f["before"]["git_blob"] and candidate[p]["git_blob"]==f["after"]["git_blob"]
 old=f["before_utf8"].splitlines(keepends=True);new=f["after_utf8"].splitlines(keepends=True)
 position=0;parts=[]
 for s in f["spans"]:
  a,b=s["before_line_start"],s["before_line_end"];x,y=s["after_line_start"],s["after_line_end"]
  assert a>=position and "".join(old[a:b])==s["before"] and "".join(new[x:y])==s["after"]
  parts.extend(old[position:a]);parts.append(s["after"]);position=b;spans+=1
 parts.extend(old[position:]);assert "".join(parts)==f["after_utf8"]
assert spans==36
pth=tree(C["parent_source_rows"]);nxt=tree(C["candidate_source_rows"])
assert pth[""]==C["source_parent_tree"] and nxt[""]==C["candidate_tree"]=="24ef9b042f918571ae814a56b1b8a9fe68b13e7c"
for t in C["changed_tree_objects"]:
 b=bytes.fromhex(t["raw_hex"]);assert oid("tree",b)==nxt[t["path"]]==t["git_tree"]
assert sum(r["bytes"] for r in candidate.values())==C["source_bytes"]==303897985
old=json.loads(F[".github/hia-cloud143/INPUT.json"]["before_utf8"]);new=json.loads(F[".github/hia-cloud143/INPUT.json"]["after_utf8"])
delta=sorted(k for k in old.keys()|new.keys() if old.get(k)!=new.get(k));assert delta==sorted(C["changed_input_fields"])
assert new["source_parent"]==C["source_parent"] and new["source_parent_tree"]==C["source_parent_tree"]
assert new["expected_parents"]==C["proposed_commit_parents"]==[C["source_parent"]]
assert new["branch"]==C["proposed_branch"]=="codex/hia-optimized-direct-native9-cloud143-generation-a79e-r1"
assert C["required_marker"]=="[hia-cloud-143-generate]" and C["required_marker"] in C["proposed_message"]
assert len(new["automation_paths"])==9 and set(new["automation_paths"])==set(F)
project=[r for r in C["candidate_source_rows"] if r["path"] not in F]
assert len(project)==7502 and sum(r["bytes"] for r in project)==303643395
assert tree(project)[""]==C["project"]["tree"]==new["project_pre_author_tree"]=="b205b46e5ca1dffda6a277c1ad60bbd85b1f87a7"
for f in new["reviewed_source_pins"]:
 assert all(f[k]==parent[f["path"]][k] for k in ("bytes","sha256","git_blob","mode"))
assert len(new["reviewed_source_pins"])==20
for key,value in [("prepare_seconds",180),("maintenance_seconds",1800),("whole_seconds",2040),("cleanup_seconds",3),("git_object_publication_seconds",600),("github_job_minutes",60),("optimized_direct_discovery_seconds",180)]:
 assert new[key]==value
for key in ("expected_commands","original_commands_expected","related_selectors","cli_expected_source_ids","proof_expected_source_ids","source_map_expected_source_ids","json_spans_expected_source_ids"):
 assert old[key]==new[key]
for name in ("COMMON.py","MAINTENANCE_OWNER.py","ORIGINAL_OWNER.py"):
 f=F[".github/hia-cloud143/"+name];assert f["before_utf8"]==f["after_utf8"]
def dump(node):return ast.dump(node,include_attributes=False)
M=F[".github/hia-cloud143/MAINTENANCE_CHILD.py"]
before,after=ast.parse(M["before_utf8"]),ast.parse(M["after_utf8"])
def recorded(tree):
 return sorted([n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="run_recorded"],key=lambda n:n.lineno)
a,b=recorded(before),recorded(after);assert len(a)==6 and len(b)==7
assert [dump(n) for n in a]==[dump(n) for n in b[:6]]
assert ast.literal_eval(next(k.value for k in b[-1].keywords if k.arg=="label"))=="optimized-direct-module-discovery"
def literals(t,name):
 return [ast.literal_eval(n.value) for n in ast.walk(t) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id==name for x in n.targets)]
assert literals(before,"DISCOVERY_CODE")==literals(after,"DISCOVERY_CODE")
code=literals(after,"DISCOVERY_CODE")[0]
assert "TextTestRunner" not in code and ".run(" not in code and "loadTestsFromNames" in code
run=ast.parse(F[".github/hia-cloud143/RUN.py"]["after_utf8"])
assert literals(run,"BRANCH")==[new["branch"]]
wf=F[".github/workflows/hia-cloud143-source-generation.yml"]["after_utf8"]
assert "      - "+new["branch"]+"\n" in wf and C["required_marker"] in wf
assert old["branch"] not in wf
P=F[".github/hia-cloud143/PUBLISH.py"]
def commands(source,count):
 return next(n.value.elts for n in ast.walk(ast.parse(source)) if isinstance(n,ast.Assign) and isinstance(n.value,ast.List) and len(n.value.elts)==count and any(isinstance(t,ast.Name) and t.id=="expected" for t in n.targets))
old_commands,new_commands=commands(P["before_utf8"],14),commands(P["after_utf8"],15)
assert [dump(n) for n in old_commands]==[dump(n) for n in new_commands[:14]]
assert [ast.literal_eval(n.elts[0]) for n in new_commands]==C["original_record_prefix"]+["optimized-direct-module-discovery"]
old_funcs={n.name:n for n in ast.parse(P["before_utf8"]).body if isinstance(n,ast.FunctionDef)}
new_funcs={n.name:n for n in ast.parse(P["after_utf8"]).body if isinstance(n,ast.FunctionDef)}
metadata=json.loads(C["static_metadata_artifacts"][0]["utf8"])
for name in metadata["unchanged_publisher_functions"]:assert dump(old_funcs[name])==dump(new_funcs[name])
assert set(new_funcs)-set(old_funcs)=={"validate_optimized_direct_discovery","validate_optimized_direct_outer"}
assert new["optimized_direct_expected_module_ids"]==C["test_domain"]["module_ids"]
assert new["optimized_direct_expected_source_ids"]==C["test_domain"]["source_ids"]
assert new["optimized_direct_expected_native_ids"]==C["test_domain"]["native_ids"]
assert [len(new["optimized_direct_expected_"+x+"_ids"]) for x in ("module","source","native")]==[44,13,31]
assert new["optimized_direct_module_tests_executed"] is False and new["optimized_direct_native_execution_qualified"] is False
for f in C["static_metadata_artifacts"]:pin(f,f["utf8"].encode())
assert C["future_core_ci"]["branch"]=="codex/hia-optimized-direct-native9-a79e-r1"
assert C["future_core_ci"]["head"] is None
report={"schema":"hia.root.native9-generation-recipe-review.v1","status":"PASS_STATIC_RECIPE_BINDING","source_parent":C["source_parent"],"source_parent_tree":C["source_parent_tree"],"candidate_tree":C["candidate_tree"],"source_files":7511,"source_bytes":303897985,"project":C["project"],"branch":new["branch"],"recipe_files":9,"changed_recipe_files":changed,"exact_spans":36,"original_14_recorded_commands_AST_prefix_equal":True,"common_and_two_owners_byte_equal":True,"reviewed_actual_source_pins":20,"new_record":"optimized-direct-module-discovery","new_natural_domain":{"module":44,"source":13,"native":31},"new_module_tests_executed":False,"original_source_gates":C["preserved_executed_source_controls"],"budgets":C["budgets"],"private_or_historical_task_replayed":False,"project_executions":0,"native_executions":0,"SMT_executions":0,"metadata_control_gate_required":True,"qualification_inherited":False,"reader_elapsed_seconds":time.monotonic()-started}
(R/"NATIVE9_GENERATION_ROOT_REVIEW.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n");print(json.dumps(report))

