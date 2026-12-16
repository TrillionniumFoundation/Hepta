"""Bind reviewed source-control observer to actual independently read source only."""
from pathlib import Path
import ast,difflib,hashlib,json
H=Path(__file__).resolve().parent
U=H/"unbound";B=H/"bound";B.mkdir(exist_ok=False)
P=H.parent/"normal11-attempt004-original-peer-001"
inventory_raw=(P/"BINDING_INVENTORY.json").read_bytes();inv=json.loads(inventory_raw)
peer=json.loads((P/"READBACK.json").read_bytes())
assert peer["passed"] and peer["original_outer_passed"] is False and peer["product_calls"]==0
assert inv["method_count"]==72 and inv["source_head"]=="1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0"
def pin(b):
 return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest())
old=(U/"observe_current1913.py").read_text();oldwf=(U/"hia-current1913-source.yml").read_text()
tree=ast.parse(old);assign={n.targets[0].id:n for n in tree.body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)}
iv=assign["INPUT"].value;edits=[]
values={"head":inv["source_head"],"tree":inv["source_tree"],"source_count":inv["source_count"],
 "source_bytes":inv["source_bytes"],"expected_tests":inv["method_count"],
 "native_authority_sha256":inv["native_authority"]["sha256"]}
for k,v in zip(iv.keys,iv.values):
 key=ast.literal_eval(k)
 if key in values:
  assert ast.literal_eval(v) is None
  before=old.splitlines(keepends=True)[v.lineno-1]
  edits.append(dict(before=before,after=before[:v.col_offset]+json.dumps(values[key])+before[v.end_col_offset:]))
top={"NATIVE_AUTHORITY_COUNT":1914,"NATIVE_INPUT_COUNT":inv["native_input_count"],
 "PENDING_NATIVE_CONTRACT_PIN":{k:inv["native_contract"][k] for k in ("bytes","sha256")},
 "EXPECTED_CHANGED_NATIVE_INPUTS":inv["changed_native_contract_inputs"]}
for k,v in top.items():
 n=assign[k];assert ast.literal_eval(n.value) is None
 before=old.splitlines(keepends=True)[n.lineno-1]
 edits.append(dict(before=before,after=k+" = "+repr(v)+"\n"))
new=old
for e in edits:
 assert new.count(e["before"])==1
 new=new.replace(e["before"],e["after"],1)
back=new
for e in reversed(edits):
 assert back.count(e["after"])==1
 back=back.replace(e["after"],e["before"],1)
assert back==old and len(edits)==10
def functions(t):
 return {n.name:ast.get_source_segment(t,n) for n in ast.parse(t).body if isinstance(n,ast.FunctionDef)}
assert functions(new)==functions(old) and len(functions(new))==9
start='    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", *INPUT["test_selectors"]]\n'
end='    report["passed"] = True\n'
def owner(t):return t[t.index(start):t.index(end,t.index(start))+len(end)].encode()
assert owner(new)==owner(old) and pin(owner(new))["sha256"]=="676e0ff104eb97552f33198c9104b476e90ff521576f469bf13093f1fa57881e"
tail=old[old.index("\nfinally:\n"):]
assert new[new.index("\nfinally:\n"):]==tail
newwf=oldwf.replace("UNBOUND_FINAL_SOURCE_COMMIT",inv["source_head"])
assert oldwf.count("UNBOUND_FINAL_SOURCE_COMMIT")==1 and newwf.replace(inv["source_head"],"UNBOUND_FINAL_SOURCE_COMMIT")==oldwf
files={"observe_current1913.py":new,"hia-current1913-source.yml":newwf,
 "SOURCE.diff":"".join(difflib.unified_diff(old.splitlines(keepends=True),new.splitlines(keepends=True),fromfile="unbound/observe_current1913.py",tofile="bound/observe_current1913.py")),
 "WORKFLOW.diff":"".join(difflib.unified_diff(oldwf.splitlines(keepends=True),newwf.splitlines(keepends=True),fromfile="unbound/hia-current1913-source.yml",tofile="bound/hia-current1913-source.yml")),
 "BINDINGS.json":json.dumps(dict(source_input=values,top=top,edits=edits),indent=2,sort_keys=True)+"\n"}
for n,t in files.items():(B/n).write_text(t)
(B/"METHOD_INVENTORY.json").write_bytes(inventory_raw)
r=dict(schema="hepta.audit.final-source-controls-binding.v1",status="STATIC_BINDING_REVIEW_GO",
 source_head=inv["source_head"],source_tree=inv["source_tree"],source_count=inv["source_count"],source_bytes=inv["source_bytes"],
 method_count=72,selector_counts=[dict(selector=x["selector"],count=x["count"]) for x in inv["selectors"]],
 native_authority=inv["native_authority"],native_input_count=1913,native_contract=inv["native_contract"],changed_native_contract_inputs=[],
 actual_seed_sources_full_bytes_checked=16,source_literal_changes=10,workflow_ref_changes=1,
 full_source_inverse=True,whole_functions_unchanged=9,owner=pin(owner(new)),finally_pin=pin(tail.encode()),
 work_seconds=180,term_wait_seconds=3,kill_wait_seconds=3,
 original_inner_passed=True,original_outer_passed=False,
 source_controls_executed=False,native_execution_qualified=False,whole_cold_qualified=False,
 files={n:pin((B/n).read_bytes()) for n in [*files,"METHOD_INVENTORY.json"]},
 independent_peer=pin((P/"READBACK.json").read_bytes()))
(B/"BOUND_REVIEW.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
print(json.dumps(dict(review=pin((B/"BOUND_REVIEW.json").read_bytes()),files=r["files"],scope="unexecuted"),sort_keys=True))

