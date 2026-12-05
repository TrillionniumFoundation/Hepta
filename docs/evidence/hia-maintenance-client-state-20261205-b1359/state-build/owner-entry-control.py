import ast,hashlib,importlib.util,json,os,pathlib,stat,sys,tempfile,time
base=pathlib.Path("/workspace/scratch/b1359c98bba6/maintenance-client-provider-20261205-b1359")
owner_path=pathlib.Path("/workspace/scratch/b1359c98bba6/runtime-gha-entry-firststart-v1/original/hia_selfhost_process_owner.py")
owner_raw=owner_path.read_bytes()
assert len(owner_raw)==17601 and hashlib.sha256(owner_raw).hexdigest()=="36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
spec=importlib.util.spec_from_file_location("_client_state_setup_control_owner",owner_path)
owner=importlib.util.module_from_spec(spec);spec.loader.exec_module(owner)
source=(base/"state_build_main.py").read_bytes()
module=ast.parse(source)
required={"need","pin","stamp","read","create","run_preparation_owner"}
nodes=[node for node in module.body if isinstance(node,ast.FunctionDef) and node.name in required]
assert {node.name for node in nodes}==required
root=base/"state-build-owner-control-v1"
root.mkdir(mode=0o700);(root/"native").mkdir(mode=0o700)
scope={"__builtins__":__builtins__,"ROOT":root,"Path":pathlib.Path,"stat":stat,"os":os,
       "sys":sys,"time":time,"sha1":hashlib.sha1,"sha256":hashlib.sha256,"json":json}
import signal,subprocess
scope.update(signal=signal,subprocess=subprocess)
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(base/"state_build_main.py"),"exec"),scope)
started=time.monotonic_ns()
result=scope["run_preparation_owner"](owner,owner_path,[sys.executable,"-I","-B","-c","print('state-build-control-only')"],{})
assert result["status"]=="OWNED_PROCESS_COMPLETED" and result["returncode"]==0 and result["supervisor_returncode"]==0,result
assert result["qualification_seconds"]==900 and result["cleanup_seconds"]==3
assert result["cleanup"]["complete"] and result["cleanup"]["observed_echild"] and result["cleanup"]["leader_reaped"]
assert not result["cleanup"]["remaining_direct_children"] and not result["cleanup"]["errors"]
assert (root/"native/stdout").read_bytes()==b"state-build-control-only\n"
assert (root/"native/stderr").read_bytes()==b""
report={"schema":"hepta.client-state-build-owner-control.v1","passed":True,"local_python_child":1,
        "official_codex_launches":0,"model_requests":0,"source_sha256":hashlib.sha256(source).hexdigest(),
        "unchanged_owner_sha256":hashlib.sha256(owner_raw).hexdigest(),"owner":result,
        "elapsed_ns":str(time.monotonic_ns()-started),"originals":{}}
for name in ("owner.json","owner.json.request.json","stdout","stderr","owner.json.stdout.log","owner.json.stderr.log"):
    raw=(root/"native"/name).read_bytes()
    report["originals"][name]={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"text":raw.decode()}
raw=(json.dumps(report,sort_keys=True,indent=2)+"\n").encode()
(root/"RESULT.json").write_bytes(raw)
print(json.dumps({key:value for key,value in report.items() if key!="originals"},sort_keys=True))
