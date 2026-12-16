"""Bind the original combined 61/11 observer to source72's actual complete artifact."""
from pathlib import Path
import ast,difflib,hashlib,json,stat
H=Path(__file__).resolve().parent;U=H/"unbound";B=H/"bound";B.mkdir(exist_ok=True);assert not list(B.iterdir())
S=Path("/workspace/scratch/38b49c2e4241/root-vm-current-profile-001/source")
P=H.parent/"source72-original-001";peer=json.loads((P/"READBACK.json").read_bytes())
assert peer["passed"] and peer["source_gate_passed"] and peer["method_count"]==72
inv=json.loads((H.parent/"normal11-attempt004-original-peer-001/BINDING_INVENTORY.json").read_bytes())
old=(U/"observe_native_prepare.py").read_text();oldwf=(U/"hia-fresh-preseed-normal.yml").read_text()
def pin(b):
 return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest())
def literals(t):
 result={}
 for n in ast.parse(t).body:
  if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
   try:result[n.targets[0].id]=ast.literal_eval(n.value)
   except (ValueError,TypeError):pass
 return result
original=literals(old)
seed_checks=[]
for path,e in original["EXPECTED_SEED_SOURCES"].items():
 b=(S/path).read_bytes();assert {k:pin(b)[k] for k in e}==e;seed_checks.append(dict(path=path,**pin(b)))
assert len(seed_checks)==16
former=json.loads(Path("/workspace/scratch/38b49c2e4241/native-continuation-001/current-fresh61-001/INPUTS.json").read_bytes())
author_checks=[]
for path,e in former["source_authors"].items():
 b=(S/path).read_bytes();assert pin(b)==e;author_checks.append(dict(path=path,**pin(b)))
assert len(author_checks)==5
preseed=(S/"tools/hia_native_cold_preseed.py").read_bytes()
owner_text=(S/"tools/hia_cold_owner_source_root.py").read_text()
owner_lits=literals(owner_text)
assert owner_lits["CURRENT_PRESEED_PIN"]==(len(preseed),pin(preseed)["sha256"])
builder=next(n for n in ast.parse(preseed).body if isinstance(n,ast.ClassDef) and n.name=="Builder")
invoke=next(n for n in builder.body if isinstance(n,ast.FunctionDef) and n.name=="invoke")
assert invoke.args.args[-1].arg=="timeout" and ast.literal_eval(invoke.args.defaults[-1])==30
root_dir=Path("/workspace/scratch/38b49c2e4241/native-continuation-001/current-fresh61-001/attempt001/fresh-preseed/bootstrap")
roots=[]
for row in original["ROOT_ROWS"]:
 b=(root_dir/row["name"]).read_bytes()
 assert {k:pin(b)[k] for k in ("bytes","sha256")}=={k:row[k] for k in ("bytes","sha256")}
 roots.append(dict(name=row["name"],**pin(b)))
assert len(roots)==7 and len(original["EXPECTED_SEED_CALLS"])==61 and len(set(original["EXPECTED_SEED_CALLS"]))==61 and len(original["EXPECTED_PRODUCTS"])==6
assert list(original["SOURCE_TEST_SELECTORS"])==[r["selector"] for r in inv["selectors"]]
assert original["PROFILE"]=="current-base-ndu-v1" and original["SOURCE_PHASE_PROFILE"]=="current-source-length-frame-v1" and original["FACTORY_PROFILE"]=="current-word-factory-v1" and original["REFERENCE_VM_PROFILE"]=="current-guarded-word-v1"
artifact=dict(commit="3c7423b5d62d972df68b04b4522d175c8d141f69",
 path="docs/audit/evidence/native-archive-lz-branches-38b4/final-current-source72-original-v1/ORIGINAL.zip",
 bytes=2076134,sha256="fc16a13d33d14ceff1e3b804ede0d9f6033f022b53ccfe6cfec2bd9287c599d5",
 git_blob="c285cb497d9f85d8dfa0dbaea8b6e12fef174148")
bound_inputs=dict(original["BOUND_INPUTS"]);bound_inputs["source_control"]=artifact
values={"HEAD":inv["source_head"],"TREE":inv["source_tree"],"SOURCE_COUNT":inv["source_count"],"SOURCE_BYTES":inv["source_bytes"],
 "SOURCE_CONTROL_HEAD":peer["runner"],"SOURCE_CONTROL_TREE":peer["runner_tree"],
 "SOURCE_CONTROL_RUN":peer["run_id"],"SOURCE_CONTROL_JOB":peer["job_id"],
 "SOURCE_CONTROL_TEST_COUNT":72,"NATIVE_AUTHORITY_PIN":{k:inv["native_authority"][k] for k in ("bytes","sha256")},
 "NATIVE_AUTHORITY_COUNT":1914,"BOUND_INPUTS":bound_inputs}
nodes={n.targets[0].id:n for n in ast.parse(old).body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)}
edits=[]
for name,v in values.items():
 n=nodes[name]
 if name!="BOUND_INPUTS":assert ast.literal_eval(n.value) is None
 before="\n"+ast.get_source_segment(old,n)+"\n"
 edits.append(dict(before=before,after="\n"+name+" = "+repr(v)+"\n"))
text=old
for e in edits:
 assert text.count(e["before"])==1;text=text.replace(e["before"],e["after"],1)
back=text
for e in reversed(edits):
 assert back.count(e["after"])==1;back=back.replace(e["after"],e["before"],1)
assert back==old
def funcs(t):return {n.name:ast.get_source_segment(t,n) for n in ast.parse(t).body if isinstance(n,ast.FunctionDef)}
assert funcs(text)==funcs(old) and len(funcs(text))==20
assert text[text.index("\nfinally:\n"):]==old[old.index("\nfinally:\n"):]
marker="    begin, timed = time.monotonic(), False\n";positions=[m for m in range(len(text)) if text.startswith(marker,m)]
assert len(positions)==2
owner_pins=[pin(text[p:p+1347].encode()) for p in positions]
assert all(x["sha256"]=="70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259" for x in owner_pins)
wf=oldwf.replace("UNBOUND_FINAL_SOURCE_COMMIT",inv["source_head"])
assert oldwf.count("UNBOUND_FINAL_SOURCE_COMMIT")==1 and wf.replace(inv["source_head"],"UNBOUND_FINAL_SOURCE_COMMIT")==oldwf
files={"observe_native_prepare.py":text,"hia-fresh-preseed-normal.yml":wf,
 "SOURCE.diff":"".join(difflib.unified_diff(old.splitlines(keepends=True),text.splitlines(keepends=True),fromfile="unbound/observe_native_prepare.py",tofile="bound/observe_native_prepare.py")),
 "WORKFLOW.diff":"".join(difflib.unified_diff(oldwf.splitlines(keepends=True),wf.splitlines(keepends=True),fromfile="unbound/hia-fresh-preseed-normal.yml",tofile="bound/hia-fresh-preseed-normal.yml")),
 "BINDINGS.json":json.dumps(dict(values=values,edits=edits),indent=2,sort_keys=True)+"\n"}
for name,data in files.items():(B/name).write_text(data)
r=dict(schema="hepta.audit.final-source-combined61-11-binding.v1",status="STATIC_BINDING_REVIEW_GO",
 source_head=inv["source_head"],source_tree=inv["source_tree"],source_files=inv["source_count"],source_bytes=inv["source_bytes"],
 source72_original_artifact=artifact,source72_run=peer["run_id"],source72_job=peer["job_id"],
 full_source_inverse=True,top_level_bindings=len(edits),whole_functions_unchanged=20,
 original_seed_sources=seed_checks,original_source_authors=author_checks,original_seven_immutable_roots=roots,
 source72_selectors_same=True,expected_source_methods=72,owner_source_current_preseed_complete_pin=True,
 original_seed_calls=61,original_seed_products=6,seed_percall_seconds=30,host_module_seconds=120,
 contract_producer_seconds=30,preseed_owner_seconds=600,normal_owner_seconds=600,term_wait_seconds=3,kill_wait_seconds=3,
 owner_fragments=owner_pins,finally_pin=pin(text[text.index("\nfinally:\n"):].encode()),
 source_or_original_products_executed=False,native_qualification_transferred=False,whole_cold_qualified=False,
 files={name:pin((B/name).read_bytes()) for name in files})
(B/"BOUND_REVIEW.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
print(json.dumps(dict(review=pin((B/"BOUND_REVIEW.json").read_bytes()),files=r["files"]),sort_keys=True))

