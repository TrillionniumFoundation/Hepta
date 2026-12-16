"""Pure data graph/capacity analysis of actual admitted original/candidate Core."""
from pathlib import Path
import copy,hashlib,json,re,time
P=Path(__file__).resolve().parent
SOURCE=Path("/tmp/hia-native-frame-opt-001/private-state/render-observation-001")
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def wire(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def calls(f):
 return [(b["id"],i,o["attrs"]["function"]) for b in f["blocks"] for i,o in enumerate(b["ops"]) if o["op"]=="call"]
def signature(f):
 r={"param_names":[p["name"] for p in f["params"]],"params":[p["type"] for p in f["params"]],"returns":f["returns"],"effects":f["effects"]}
 if "return_loans" in f:r["return_loans"]=f["return_loans"]
 return r
def analyze(name,expected):
 raw=(SOURCE/(name+".canonical.core.json")).read_bytes();d=json.loads(raw)
 assert pin(raw)["git_blob"]==expected
 hia=(SOURCE/(name+".hepta")).read_bytes();text=hia.decode()
 matches=list(re.finditer(r"^fn ([A-Za-z_][A-Za-z_0-9]*)\(",text,re.M))
 chunks={m.group(1):text[m.start():matches[i+1].start() if i+1<len(matches) else len(text)].encode() for i,m in enumerate(matches)}
 fs={f["name"]:f for f in d["functions"]};assert set(chunks)==set(fs)
 seen=set();active=set();order=[];selfs=[]
 def visit(n):
  assert n in fs and n not in active
  if n in seen:return
  seen.add(n);active.add(n)
  for block,at,target in calls(fs[n]):
   if target==n:assert n=="f45";selfs.append({"function":n,"block":block,"operation":at})
   else:visit(target)
  active.remove(n);order.append(n)
 visit("f0")
 assert seen==set(fs) and len(selfs)==1
 low=set(order[:64]);assert "f45" in low and all(set(t for _,_,t in calls(fs[n]))<=low for n in low)
 groups=[[n for n in fs if n not in low],[n for n in fs if n in low]]
 labels=["compiler_core_frontend","compiler_core_helpers"];assigned={n:i for i,g in enumerate(groups) for n in g}
 crossings=[{"caller":n,"block":b,"operation":oi,"target":t,"from_module":assigned[n],"to_module":assigned[t]} for n in fs for b,oi,t in calls(fs[n]) if assigned[n]!=assigned[t]]
 external={r["target"] for r in crossings};modules=[];function_rows=[]
 for n,f in fs.items():
  vals={p["name"] for p in f["params"]}
  for b in f["blocks"]:
   vals.update(p["name"] for p in b["params"])
   for o in b["ops"]:vals.update(v["name"] for v in o["out"])
  edges=sum(1 if b["term"]["op"]=="jump" else 2 if b["term"]["op"]=="branch" else 0 for b in f["blocks"])
  count=len(vals);assert 1<=count<=2048
  function_rows.append({"function":n,"blocks":len(f["blocks"]),"operations":sum(len(b["ops"]) for b in f["blocks"]),
   "call_sites":len(calls(f)),"cfg_edge_sites":edges,"source_distinct_ssa_names":count,
   "maximum_dense_allocated_ssa_index":count-1,"frame_bytes_from_dense_maximum":(count+1)*16+640,
   "source_function_text_bytes":len(chunks[n])})
 for i,g in enumerate(groups):
  imports=[n for n in fs if any(r["from_module"]==i and r["target"]==n for r in crossings)]
  selected=[fs[n] for n in g];rows=[x for x in function_rows if x["function"] in g]
  ex=[n for n in g if n in external]
  public=["f0"] if "f0" in g else []
  if public and "f0" not in ex:ex.append("f0")
  declarations=[{"alias":n,"module":labels[assigned[n]],"symbol":n,
    "params":signature(fs[n])["params"],"returns":signature(fs[n])["returns"],"effects":signature(fs[n])["effects"]} for n in imports]
  core={"schema":d["schema"],"module":labels[i],"functions":copy.deepcopy(selected)}
  if public:core["exports"]=public
  req={"schema":"hepta.hia.bp-json.v1","imports":declarations,"exports":[{"local":n,"symbol":n} for n in ex],"core":core}
  ordinary=sum(x["operations"] for x in rows);blocks=sum(x["blocks"] for x in rows)
  countcalls=sum(x["call_sites"] for x in rows);edges=sum(x["cfg_edge_sites"] for x in rows)
  external_calls=sum(r["from_module"]==i for r in crossings)
  assert len(g)+len(imports)<=128 and blocks<=1536 and ordinary<=8192 and countcalls+edges+len(public)<=12000
  modules.append({"module":labels[i],"functions":g,"definitions":len(g),"imports":imports,"import_count":len(imports),
   "definitions_plus_imports":len(g)+len(imports),"logical_exports":ex,"public_roots":public,
   "blocks":blocks,"ordinary_operations":ordinary,"operations_plus_terminators":ordinary+blocks,
   "call_sites":countcalls,"cfg_edge_fixup_sites":edges,"core_fixup_sites":countcalls+edges,
   "public_wrapper_local_calls":len(public),"conservative_fixups_including_wrapper_calls":countcalls+edges+len(public),
   "expected_external_elf_relocation_sites_from_source":external_calls,"actual_object_relocations_measured":False,
   "complete_bp_json_request":pin(wire(req)),"full_source_function_text_bytes":sum(x["source_function_text_bytes"] for x in rows),
   "max_function_blocks":max(x["blocks"] for x in rows),"max_dense_slots":max(x["source_distinct_ssa_names"] for x in rows),
   "limits":{"definitions_plus_imports":128,"blocks":1536,"ordinary_operations":8192,"object_fixup_records":12000,
             "packet_and_object_bytes":1048576,"bp_json_bytes":8388608,"per_function_blocks":256,"dense_slots":2048}})
  (P/(name+"."+labels[i]+".request-data.json")).write_bytes(wire(req))
 return {"source":pin(hia),"core":pin(raw),"functions":len(fs),"root_closure":sorted(seen,key=lambda x:int(x[1:])),
  "dfs_postorder":order,"sole_self_call":selfs,"modules":modules,"cross_module_call_sites":crossings,
  "module_edges":sorted({(r["from_module"],r["to_module"]) for r in crossings}),
  "bidirectional_module_imports":(0,1) in {(r["from_module"],r["to_module"]) for r in crossings} and (1,0) in {(r["from_module"],r["to_module"]) for r in crossings},
  "function_rows":function_rows},d
start=time.monotonic_ns()
old,od=analyze("original","aa9e47ca8e17fa67f7c6d16584a9ccc260e7e1ad")
new,nd=analyze("candidate","4411ae7de7fb94ac192cdb5e07f388fd7016caa5")
inverse=copy.deepcopy(nd);helper=inverse["functions"].pop();assert helper["name"]=="f127"
names=json.loads((SOURCE/"original.names.json").read_bytes());generic=names["state_get32"]
changed=0
for f in inverse["functions"]:
 for b in f["blocks"]:
  for o in b["ops"]:
   if o["op"]=="call" and o["attrs"]["function"]=="f127":o["attrs"]["function"]=generic;changed+=1
assert changed==179 and wire(inverse)==wire(od)==(SOURCE/"original.canonical.core.json").read_bytes()
old_low=set(old["modules"][1]["functions"]);new_low=set(new["modules"][1]["functions"])
report={"schema":"hepta.private-header-core128.partition-source-analysis.v1","status":"SOURCE_DATA_ANALYSIS_PASS",
 "source_reference":"4a53fcfef34719ba55cb6491a5e1b84117e1d40f","project_imports":0,"native_calls":0,
 "whole_core_already_admitted_in_prior_normal_render":True,"old_contract_accepted_new_source":False,
 "old_127_inverse_complete_bytes_equal":True,"redirected_call_sites":179,"generic_state_get32_function":generic,
 "original":old,"candidate":new,"low_module_added":sorted(new_low-old_low),"low_module_removed":sorted(old_low-new_low),
 "same_generic_component_abi_required":True,"native_component_reuse_qualified":False,
 "machine_object_size_measured":False,"elapsed_ns":time.monotonic_ns()-start}
(P/"PARTITION_ANALYSIS.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
print(json.dumps({k:report[k] for k in ("status","generic_state_get32_function","low_module_added","low_module_removed","native_calls","elapsed_ns")}))
for label in ("original","candidate"):
 print(json.dumps({"variant":label,"functions":report[label]["functions"],"module_edges":report[label]["module_edges"],
  "modules":[{k:v for k,v in r.items() if k not in ("functions","imports","logical_exports")} for r in report[label]["modules"]]},sort_keys=True))
