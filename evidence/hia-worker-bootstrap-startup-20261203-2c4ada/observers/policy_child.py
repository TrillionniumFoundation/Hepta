import ast,ctypes,hashlib,io,json,mmap,os,resource,struct,sys,time,unittest
from pathlib import Path
root=Path(sys.argv[1])
image_path=root.parent/"native-build-v1/new-policy.flat"
source_path=root.parent/"examples/hia_bootstrap/worker_bootstrap_flow.hepta"
test_path=root.parent/"tests/test_hia_worker_bootstrap_root.py"
image=image_path.read_bytes();source=source_path.read_bytes();tests=test_path.read_bytes()
assert len(image)==163271 and hashlib.sha256(image).hexdigest()=="7aee8855b3653aac92039f8262bb7ac93c6d2efd59a2d9b36ea6d94b2ed40e1a"
assert len(source)==103522 and hashlib.sha256(source).hexdigest()=="d288f6409b588a9ddad10264bfe210ce98ac1e3905b908bdf0b0257f40a9b3ca"
assert len(tests)==7097 and hashlib.sha256(tests).hexdigest()=="bee8ef0b7dae43802b48ca3fbdb60d7ebc269828097027f3a45a852e86c0a4dd"
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
libc=ctypes.CDLL(None,use_errno=True)
libc.prctl.argtypes=[ctypes.c_int,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong];libc.prctl.restype=ctypes.c_int
assert libc.prctl(4,0,0,0,0)==0 and libc.prctl(3,0,0,0,0)==0
resource.setrlimit(resource.RLIMIT_CPU,(10,10));resource.setrlimit(resource.RLIMIT_AS,(256<<20,256<<20));resource.setrlimit(resource.RLIMIT_STACK,(8<<20,8<<20));resource.setrlimit(resource.RLIMIT_FSIZE,(16<<20,16<<20));resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
mapped=mmap.mmap(-1,len(image),prot=mmap.PROT_READ|mmap.PROT_WRITE);mapped.write(image)
address=ctypes.addressof(ctypes.c_char.from_buffer(mapped))
libc.mprotect.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int];libc.mprotect.restype=ctypes.c_int
assert libc.mprotect(address,len(image),mmap.PROT_READ|mmap.PROT_EXEC)==0
entry=ctypes.CFUNCTYPE(ctypes.c_uint64,*([ctypes.c_void_p,ctypes.c_uint64]*3))(address)
assert ctypes.string_at(address,len(image))==image
records=[]
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def native(obs,output,work):
 folder=root/("call-"+str(len(records)).zfill(3));folder.mkdir(mode=0o700)
 original=(bytes(obs),bytes(output),bytes(work));buffers=[ctypes.create_string_buffer(x,max(1,len(x))) for x in original]
 started=time.monotonic_ns();result=entry(buffers[0],len(obs),buffers[1],len(output),buffers[2],len(work));elapsed=time.monotonic_ns()-started
 assert result>>32==0 and buffers[0].raw[:len(obs)]==original[0]
 after=(buffers[1].raw[:len(output)],buffers[2].raw[:len(work)])
 output[:]=after[0];work[:]=after[1]
 for name,raw in [("input.bin",original[0]),("output-before.bin",original[1]),("workspace-before.bin",original[2]),("output-after.bin",after[0]),("workspace-after.bin",after[1])]: (folder/name).write_bytes(raw)
 records.append({"number":len(records),"observation":pin(original[0]),"output_before":pin(original[1]),"workspace_before":pin(original[2]),"output_after":pin(after[0]),"workspace_after":pin(after[1]),"result":result,"elapsed_ns":elapsed,"read_only_input_unchanged":True})
 return result
tree=ast.parse(tests)
names={"word","put","workspace","observation"}
nodes=[n for n in tree.body if (isinstance(n,ast.FunctionDef) and n.name in names) or (isinstance(n,ast.ClassDef) and n.name=="BootstrapRootPolicyTests")]
assert len(nodes)==5
scope={"struct":struct,"unittest":unittest,"BAD":0xfffffffd,"BOUND_ROOT":8,"ROOT_CREATED":9,"LEGACY_PATH":10,"ROOT_RECHECKED":25,"ROOT_BIND":14,"ROOT_CREATE":28,"ROOT_CHECK":17,"ATTEMPTED":280}
exec("from __future__ import annotations\n"+ast.unparse(ast.Module(body=nodes,type_ignores=[])),scope)
cls=scope["BootstrapRootPolicyTests"];cls.setUpClass=classmethod(lambda klass:None);cls.policy=staticmethod(native)
log=io.StringIO();result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(cls))
(root/"tests.log").write_text(log.getvalue())
assert ctypes.string_at(address,len(image))==image and image_path.read_bytes()==image and source_path.read_bytes()==source and test_path.read_bytes()==tests
forbidden=[k for k in sys.modules if k.startswith("hepta.") or k.startswith("generate_hia_")];assert not forbidden
report={"schema":"hepta.bootstrap-root-compiled-policy-controls.v1","scope":"actual B3-produced root policy entrypoint; observation/state controls only, not complete bootstrap installation","image":pin(image),"source":pin(source),"test_source":pin(tests),"full_RX_before_after_equal":True,"inputs_unchanged":True,"forbidden_compiler_modules_loaded":forbidden,"limits":{"cpu_seconds":10,"address_bytes":256<<20,"stack_bytes":8<<20},"methods":result.testsRun,"errors":len(result.errors),"failures":len(result.failures),"native_calls":len(records),"calls":records,"passed":result.wasSuccessful()}
raw=(json.dumps(report,indent=2,sort_keys=True)+"\n").encode();(root/"REPORT.json").write_bytes(raw)
print(json.dumps({"passed":report["passed"],"methods":result.testsRun,"native_calls":len(records),"report":str(root/"REPORT.json"),"report_pin":pin(raw),"log":log.getvalue()},sort_keys=True),flush=True)
sys.exit(0 if result.wasSuccessful() else 1)
