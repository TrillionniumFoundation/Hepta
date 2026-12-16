from pathlib import Path
import ast,hashlib,json,time,traceback
ROOT=Path(__file__).resolve().parent
FILES={"observe_joint.py":{"bytes":13286,"sha256":"3c7d19c61657e6147f4dc66b6250d3bde1a4306a99469e617c77084ace3dbea7","git_blob":"ea0af88be53d5fe7a724a988f4a0bcccfd4b8e23"},"EXPECTED_FILES.json":{"bytes":1838955,"sha256":"fe52402555302f0c52826abf61d815befda2118f3fabc37abd52981f9a9816c4","git_blob":"fd92a49d4ff079f6af6903850726eb93d6c7fd8c"},"PREVIOUS_OBSERVER.py":{"bytes":6765,"git_blob":"e5c355037edbd795b63f898ed6ef45029ed30ab1"}}
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
started=time.monotonic_ns();result={"status":"RUNNING","project_imported":False,"product_executed":False,"native_qualified":False}
try:
 actual={}
 for name,expected in FILES.items():
  raw=(ROOT/name).read_bytes();actual[name]=pin(raw)
  assert all(actual[name][key]==value for key,value in expected.items()),name
 old=(ROOT/"PREVIOUS_OBSERVER.py").read_text();new=(ROOT/"observe_joint.py").read_text()
 ot,nt=ast.parse(old),ast.parse(new)
 of={n.name:n for n in ot.body if isinstance(n,ast.FunctionDef)}
 nf={n.name:n for n in nt.body if isinstance(n,ast.FunctionDef)}
 names=("pin","save","stamp","snapshot","capture","changed","run")
 for name in names:assert ast.get_source_segment(old,of[name])==ast.get_source_segment(new,nf[name]),name
 values={}
 for node in nt.body:
  if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
   if node.targets[0].id in ("SOURCE_HEAD","SOURCE_TREE","SOURCE_COUNT","SOURCE_BYTES","EXPECTED_PIN"):
    values[node.targets[0].id]=ast.literal_eval(node.value)
 assert values["SOURCE_HEAD"]=="57ce1592af7da83a89a25a061f777b1f69846645"
 assert values["SOURCE_TREE"]=="e46821ad88f33040c68e2ba4b1b37f2474d0246e"
 assert values["SOURCE_COUNT"]==11419 and values["SOURCE_BYTES"]==725679522
 expected=json.loads((ROOT/"EXPECTED_FILES.json").read_bytes())
 assert len(expected)==11419 and sum(row["bytes"] for row in expected.values())==725679522
 assert values["EXPECTED_PIN"]==actual["EXPECTED_FILES.json"]
 scope={"hashlib":hashlib}
 exec(compile(ast.Module(body=[nf["source_tree"]],type_ignores=[]),"<fixed-stdlib-tree-reader>","exec"),scope)
 assert scope["source_tree"](expected)==values["SOURCE_TREE"]
 calls=[n for n in ast.walk(nf["main"]) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="run"]
 assert len(calls)==1 and len(calls[0].args)==3 and ast.literal_eval(calls[0].args[2])==180
 result.update(status="STATIC_RUNNER_SOURCE_AND_DATA_PASS",files=actual,source=values,unchanged_original_helpers=list(names),source_files=len(expected),source_bytes=sum(row["bytes"] for row in expected.values()),per_call_timeout_seconds=180,cleanup_grace_seconds=[3,3])
except BaseException:
 result.update(status="FAIL",exception=traceback.format_exc())
finally:
 result["wall_ns"]=time.monotonic_ns()-started
 (ROOT/"PREFLIGHT_RESULT.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
 print(json.dumps(result,sort_keys=True))
raise SystemExit(0 if result["status"]=="STATIC_RUNNER_SOURCE_AND_DATA_PASS" else 1)
