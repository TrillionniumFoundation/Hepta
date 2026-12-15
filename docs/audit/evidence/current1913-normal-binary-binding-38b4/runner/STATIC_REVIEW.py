import ast,difflib,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
edits=json.loads((ROOT/"REPLACEMENTS.json").read_text())
report={"schema":"hepta.audit.current1913-normal-binary-runner.v1","passed":False,"files":{},"native_executed":False,"test_executed":False}
delta=""
for name in ("observe_current1913.py",".github/workflows/hia-current1913-source.yml"):
 before=(ROOT/"before"/name).read_bytes();after=(ROOT/"after"/name).read_bytes()
 restored=after
 for old,new in reversed(edits):restored=restored.replace(new.encode(),old.encode())
 assert restored==before
 report["files"][name]={"before":pin(before),"after":pin(after),"complete_inverse_equal":True}
 delta+="".join(difflib.unified_diff(before.decode().splitlines(True),after.decode().splitlines(True),fromfile="a/"+name,tofile="b/"+name))
 if name.endswith(".py"):
  one,two=ast.parse(before),ast.parse(after)
  def body(tree,raw):
   lines=raw.splitlines(True)
   return {n.name:b"".join(lines[n.lineno-1:n.end_lineno]) for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
  assert body(one,before)==body(two,after)
  report["all_complete_functions_equal"]=sorted(body(one,before))
  start=before.index(b'\n    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", INPUT["test_selector"]]')+1
  end=before.index(b'    report["passed"] = True\n',start)+len(b'    report["passed"] = True\n')
  owner=before[start:end]
  assert pin(owner)=={"bytes":2142,"sha256":"2db0eb85d2be8d70b2d601287e4e9161c32ae85381a2f8417a6d36d9c24b4437","git_blob":pin(owner)["git_blob"]}
  assert before.count(owner)==after.count(owner)==1
  report["owner"]=pin(owner)
  suffix=before[end:]
  assert after.endswith(suffix)
  report["failure_and_finally_full_bytes_equal"]=True
  report["failure_and_finally"]=pin(suffix)
  compile(after,name,"exec",dont_inherit=True)
test_raw=(ROOT.parent/"after/tests/test_hia_current_composition_ordinary_profile.py").read_bytes()
test_tree=ast.parse(test_raw)
classes=[n for n in test_tree.body if isinstance(n,ast.ClassDef)]
actual_names=[n.name for c in classes for n in c.body if isinstance(n,ast.FunctionDef) and n.name.startswith("test_")]
observer=ast.parse((ROOT/"after/observe_current1913.py").read_bytes())
assignments={n.targets[0].id:n.value for n in observer.body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)}
declared_names=ast.literal_eval(assignments["EXPECTED_METHODS"])
assert actual_names==declared_names and len(actual_names)==28
assert actual_names[-1]=="test_actual_normal_report_binds_binary_manifest_separately_from_json"
assert pin(test_raw)["git_blob"]=="80f7fb02f2f02a3a7cc0e8fee192ae3295402735"
inputs=ast.literal_eval(assignments["INPUT"])
assert inputs=={"head":"9029e1172bee41697bb856a20b7b763e3b18bd82","tree":"b0e9e921387c6ee612286a8bc518955ce2d656e0","source_count":11244,"source_bytes":704615744,"expected_tests":28,"inner_seconds":180,"cleanup_seconds":3,"test_selector":"tests.test_hia_current_composition_ordinary_profile","native_authority_sha256":"0e59205db3c29c552a864f2bc171876eb2fe572facb01a803c74d2f594732924"}
report["actual_complete_28_method_inventory"]=actual_names
report["local_materialization_failure"]={"cell_id":"g4:364","tests":0,"native":0,"error":"Failed to write file /tmp/native1913-9029-real-normal-focused-v1/observe.py"}
report["passed"]=True
report["source"]={"head":"9029e1172bee41697bb856a20b7b763e3b18bd82","tree":"b0e9e921387c6ee612286a8bc518955ce2d656e0","files":11244,"bytes":704615744}
report["original_gates"]=[49487351686,49489975645,49496787730]
report["new_gate_started"]=False
report["scope"]="One complete 28-method source gate on the exact binary-manifest validator successor; original normal report and HIASXM are data-only fixtures, with no native or supplier qualification."
(ROOT/"SOURCE.diff").write_text(delta)
report["diff"]=pin(delta.encode())
(ROOT/"STATIC.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
print(json.dumps(report,sort_keys=True))
