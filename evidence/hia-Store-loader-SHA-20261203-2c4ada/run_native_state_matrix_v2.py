import ctypes,hashlib,json,mmap,os,pathlib,resource,signal,struct,sys,time
root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);source=root/"source";build=root/"normal-rebase-v2"
sys.path.insert(0,str(source))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.build_hia_agent_store import apply_filter
from tools.hia_selfhost_limits import MAX_CALL_STACK_BYTES,MAX_CALL_DEPTH
from tests.test_hia_agent_store_loader_sha_inline import invoke as vm,pattern,compression_cases
BUDGET=(MAX_CALL_STACK_BYTES<<9)|MAX_CALL_DEPTH
old_source=(source/"examples/hia_bootstrap/agent_store/loader.hepta").read_bytes()
new_source=(root/"candidate-loader.hepta").read_bytes()
old=assemble_program(old_source);new=assemble_program(new_source)
old_plan=json.loads((source/"examples/hia_bootstrap/agent_store/build-plan.json").read_bytes())
new_plan=json.loads((build/"build-plan.json").read_bytes())
assert old_plan["modules"]==new_plan["modules"]and old_plan["expected_manifest_sha256"]==new_plan["expected_manifest_sha256"]
captured={}
def read(p):
 b=p.read_bytes();captured[str(p)]=hashlib.sha256(b).hexdigest();return b
old_raw=read(build/"old-loader.image.bin");new_raw=read(build/"new-loader.image.bin")
old_filter=read(build/"old-word-filter.image.bin");new_filter=read(build/"new-word-filter.image.bin")
old_filtered,_=apply_filter(NativeHiaJsonImage(old_filter,hashlib.sha256(old_filter).hexdigest()),old_raw,old_plan["units"]["loader"])
new_filtered,_=apply_filter(NativeHiaJsonImage(new_filter,hashlib.sha256(new_filter).hexdigest()),new_raw,new_plan["units"]["loader"])
assert new_filtered==read(build/"loader.filtered.bin")
(out/"old-loader.filtered.bin").write_bytes(old_filtered)
raws={"old-raw":old_raw,"old-filtered":old_filtered,"new-raw":new_raw,"new-filtered":new_filtered}
images={label:NativeHiaJsonImage(raw,hashlib.sha256(raw).hexdigest())for label,raw in raws.items()}
offsets={}
for label in("old","new"):
 receipt=json.loads(read(build/(label+"-loader.receipt.json")))
 assert receipt["workspace_header"]["1024"]==29 and receipt["artifact_sha256"]=="acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9"
 offsets[label]={i:receipt["workspace_header"][str(4096+320*i)]for i in range(29)}
ENTRY=ctypes.CFUNCTYPE(None,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_uint64)
guard=b"\x9b"*32
calls=0
def native(label,raw,steps,budget=BUDGET):
 global calls
 image=images[label];shared=mmap.mmap(-1,len(raw)+128,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ|mmap.PROT_WRITE)
 shared[:]=guard+raw+guard+bytes(64)
 pointer=ctypes.addressof(ctypes.c_char.from_buffer(shared))+32
 pid=os.fork()
 if pid==0:
  try:
   resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_CPU,(10,10));resource.setrlimit(resource.RLIMIT_AS,(256<<20,256<<20))
   for ordinal,args in steps:
    vector=ctypes.create_string_buffer(16*(1+len(args)));struct.pack_into("<2Q",vector,0,pointer,len(raw))
    for i,value in enumerate(args,1):struct.pack_into("<2Q",vector,16*i,value,0)
    returned=ctypes.create_string_buffer(b"\xa7"*32,32)
    function=ENTRY(image._image_address+offsets[label.split("-")[0]][ordinal])
    function(vector,returned,budget)
    assert returned.raw[8:]==b"\xa7"*24
    shared[len(raw)+64:len(raw)+72]=returned.raw[:8]
   os._exit(0)
  except BaseException:os._exit(70)
 started=time.monotonic()
 while True:
  got,status,usage=os.wait4(pid,os.WNOHANG)
  if got:break
  if time.monotonic()-started>10:
   os.kill(pid,signal.SIGKILL);got,status,usage=os.wait4(pid,0);raise AssertionError(("native child exceeded original ten-second component bound",label))
  time.sleep(.001)
 calls+=len(steps)
 assert shared[:32]==guard and shared[32+len(raw):64+len(raw)]==guard
 result=bytes(shared[32:32+len(raw)]);value=struct.unpack_from("<Q",shared,len(raw)+64)[0];shared.close()
 if os.WIFEXITED(status):
  assert os.WEXITSTATUS(status)==0,(label,os.WEXITSTATUS(status))
  outcome=("returned",(value,))
 else:
  assert os.WIFSIGNALED(status)and os.WTERMSIG(status)==signal.SIGILL,(label,status)
  outcome=("trapped","native-SIGILL")
 return outcome,result,{"wait_status":status,"user_seconds":usage.ru_utime,"system_seconds":usage.ru_stime}
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
rows=[];start=time.monotonic()
def case(name,raw,steps,expected_digest=None):
 folder=out/name;folder.mkdir();(folder/"before.bin").write_bytes(raw)
 refs=[]
 for program in(old,new):
  state=raw;outcome=None
  for ordinal,args in steps:
   outcome,state=vm(program,"f"+str(ordinal),state,*args)
   if outcome[0]=="trapped":break
  refs.append((outcome,state))
 assert refs[0]==refs[1],(name,"VM state")
 reference,refstate=refs[0];results=[]
 for label in raws:
  outcome,state,receipt=native(label,raw,steps)
  assert outcome[0]==reference[0]and (reference[0]=="trapped"or outcome[1]==reference[1]),(name,label,outcome,reference)
  if not(name.startswith("partial-leaf-store-")and label.endswith("-filtered")):
   assert state==refstate,(name,label,"full backing bytes")
  if expected_digest is not None:assert state[2368:2400]==expected_digest,(name,label,"standard digest")
  (folder/(label+"-after.bin")).write_bytes(state)
  results.append({"label":label,"outcome":outcome,"after":pin(state),"receipt":receipt})
 assert results[0]["after"]==results[2]["after"],(name,"raw old/new differs")
 assert results[1]["after"]==results[3]["after"],(name,"filtered old/new differs")
 if name.startswith("partial-leaf-store-"):
  for left,right in((0,2),(1,3)):assert results[left]["outcome"]==results[right]["outcome"]
 row={"case":name,"filtered_private_leaf_semantics_compared_to_actual_filtered_baseline":name.startswith("partial-leaf-store-"),"raw_VM_vs_filtered_equal":results[0]["after"]==results[1]["after"],"steps":[[ordinal,list(args)]for ordinal,args in steps],"before":pin(raw),"VM":reference,"all_four_actual_images_full_state_equal":True,"results":results}
 rows.append(row);(folder/"case.json").write_text(json.dumps(row,sort_keys=True,indent=2)+"\n")
prior=root/"native-full-state-v1/cases";retained=[]
for name,raw,base in compression_cases():
 folder=prior/name;row=json.loads((folder/"case.json").read_bytes())
 assert row["case"]==name and row["before"]==pin(raw)and (folder/"before.bin").read_bytes()==raw
 assert len(row["results"])==4 and row["all_four_actual_images_full_state_equal"]is True
 for result in row["results"]:
  actual=(folder/(result["label"]+"-after.bin")).read_bytes();assert pin(actual)==result["after"]
 assert len({x["after"]["sha256"]for x in row["results"]})==1
 retained.append({"case":name,"record":pin((folder/"case.json").read_bytes()),"source":str(folder)})
assert len(retained)==50

for size in range(10):case("partial-leaf-store-"+str(size),b"\xa5"*size,[(26,(0,0x8877665544332211))])
for size in(0,1,55,56,63,64,65,119,120,127,128,129,255,511):
 payload=pattern(size,37);state=bytearray(pattern(8192,0xcb));state[4096:4096+size]=payload
 cuts=sorted(set((0,min(7,size),min(64,size),size)))
 steps=[(20,(0,))]+[(27,(0,4096+l,r-l))for l,r in zip(cuts,cuts[1:])]+[(22,(0,))]
 case("standard-split-"+str(size),bytes(state),steps,hashlib.sha256(payload).digest())
budget_negative=[]
for value in(0,MAX_CALL_DEPTH,MAX_CALL_STACK_BYTES<<9):
 raw=pattern(1184)
 for label in raws:
  outcome,state,receipt=native(label,raw,[(23,(0,))],budget=value)
  assert outcome[0]=="trapped"and state==raw
  budget_negative.append({"label":label,"internal_budget":value,"outcome":outcome,"unchanged_backing":True,"receipt":receipt})
for label,image in images.items():assert bytes(image._mapping)==raws[label],"actual RX image changed"
assert all(hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()==expected for p,expected in captured.items())
report={"schema":"hepta.Store-loader-guarded-SHA-native-full-state.v1","status":"PASS","cases":len(rows),"retained_original_compression_cases":retained,"retained_original_owner_status":"HOLD","new_budget_refusal_controls":budget_negative,"scope":"raw old/new equal VM; actual filtered old/new equal each other; private invalid f26 source/filter divergence is explicitly preserved and not hidden","native_entry_invocations":calls,"images":{k:pin(v)for k,v in raws.items()},"function_offsets":offsets,"internal_ABI":"original B3 function_start argument-vector/result-vector/private-budget ABI; observed native compiler function records","call_budget":BUDGET,"limits":{"cpu_seconds":10,"address_bytes":256<<20,"each_child_wall_seconds":10,"parent_work_seconds":120,"parent_cleanup_seconds":3},"rows":rows,"all_original_compiler_and_images_unchanged":True,"four_business_module_and_manifest_bytes_unchanged":True,"performance_claim":False,"release_qualification":False,"elapsed_seconds":time.monotonic()-start}
b=json.dumps(report,sort_keys=True,indent=2).encode()+b"\n";(out/"NATIVE.json").write_bytes(b);print(json.dumps({k:v for k,v in report.items()if k not in("rows","function_offsets","retained_original_compression_cases","new_budget_refusal_controls")},sort_keys=True),flush=True)
