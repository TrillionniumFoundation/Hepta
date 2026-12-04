import ast,hashlib,json,math,os,pathlib,struct,sys,time
base=pathlib.Path("/home/qian-qi/HeptaRuntimeTasks/hia-installed-workspace-native-lifecycle-20261203-2c4ada-v1")
out=base/"component-E-v2-readback-v1";out.mkdir(mode=0o700,exist_ok=False)
root=base/"component-E-v2";outer=base/"component-E-v2-owner"
def check(ok,msg):
 if not ok:raise ValueError(msg)
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def read(path):
 check(path.is_file() and not path.is_symlink(),"regular file required")
 return path.read_bytes()
def doc(path):return json.loads(read(path))
def save(name,x):(out/name).write_text(json.dumps(x,sort_keys=True,indent=2)+"\n")
started=time.monotonic_ns()
fixed={"head":"941b7bb03dbf74a01ca4c3be9ed79bfb707622a9","qualifier_sha256":"13235405bb4a100a8534c39ea198a81a52bd6e0aad38b18bbec3c58227fe1ef4","tests_sha256":"e38fbadc8d1e8d2aa525d778eb6b4afb2eda99df8791e8e68e9b736fdc627596","original_component_job":"1a23e40eba5-e37d-6c35"}
save("SPEC.json",fixed)
source=read(base/"draft-v5/tools/qualify_hia_installed_workspace_release.py")
check(pin(source)["sha256"]==fixed["qualifier_sha256"],"observer source differs")
check(pin(read(base/"draft-v5/tests/test_hia_installed_workspace_release.py"))["sha256"]==fixed["tests_sha256"],"tests differ")
tree=ast.parse(source)
replay=[n.value.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="REPLAY_CHILD" for t in n.targets)]
check(len(replay)==1,"ambiguous replay source")
controls=doc(base/"draft-v5/controls-v1/REPORT.json")
check(controls["passed"] is True and (controls["tests"],controls["failures"],controls["errors"],controls["skipped"])==(11,0,0,0),"control results differ")
report=doc(root/"REPORT.json");owner=doc(outer/"REPORT.json");frozen=doc(outer/"FROZEN-INPUTS.json")
check(report["passed"] is True and report["scope"]=="REAL_ROLE_COMPOSITION_ONLY_NOT_COLD_OR_PACKAGE_ADMISSION","wrong component scope")
check(owner["passed"] is True and owner["current_D14_qualified"] is False and owner["cold_admission_performed"] is False and owner["parent_campaign_promoted"] is False,"component promoted qualification")
check(frozen["code_head"]==fixed["head"] and frozen["observer_sha256"]==fixed["qualifier_sha256"],"owner input source differs")
role_pins={}
for name,row in report["roles"].items():
 before=frozen["roles"][name]
 actual=pin(read(pathlib.Path(row["origin"])))
 check(row["origin"]==before["path"] and actual=={k:before[k] for k in ("bytes","sha256")}=={k:row[k] for k in ("bytes","sha256")},"role identity changed")
 role_pins[name]=actual
expected_roles=["hia-workspace-compile","hia-elf-link-direct-shared","hia-workspace-compile","hia-elf-link-direct-shared","hia-directory-package-build","hia-release","hia-directory-package-build","hia-release","hia-select"]+["hia-select"]*15
check(len(report["native_calls"])==24 and [x["role"] for x in report["native_calls"]]==expected_roles,"native role order/count differs")
for i,row in enumerate(report["native_calls"]):
 data=read(root/"evidence"/("%03d-request.bin"%i));stdout=read(root/"evidence"/("%03d-stdout.bin"%i));stderr=read(root/"evidence"/("%03d-stderr.bin"%i))
 check((pin(data),pin(stdout),pin(stderr))==(row["input"],row["stdout"],row["stderr"]),"original role stream differs")
 check(doc(root/"evidence"/("%03d-result.json"%i))==row,"native call receipt differs")
 check(row["terminal"] is True and row["timed_out"] is False and row["actual_native_bytes"] is True,"incomplete native call")
 check(row["role_sha256"]==role_pins[row["role"]]["sha256"],"wrong role byte identity")
 check(row["returncode"]==({22:19,23:11}.get(i,0)),"unexpected original native status")
 expected_timeout=20 if i<4 else 120 if i<8 else 30
 check(row["timeout_seconds"]==expected_timeout and row["cleanup_seconds"]==3,"native budget drift")
 if row["role"]=="hia-directory-package-build":
  check(stderr==(hashlib.sha256(stdout).hexdigest()+"\n").encode(),"package digest receipt differs")
 else:check(stderr==b"","unexpected native stderr")
 if i<4:
  trace=read(root/"evidence"/("%03d-%s.trace"%(i,row["role"])))
  check(pin(trace)==row["trace"] and trace.count(b"execve(")==1 and b"execveat(" not in trace,"native compilation exec trace differs")
  check(not any(x in trace for x in (b"openat(",b"clone(",b"fork(",b"vfork(")),"native compilation used forbidden host work")
vectors=((0,0),(97,3),(255,55),(37,56),(91,64),(8,119),(9,120),(63,127),(64,128),(65,129),(5,1024))
requests=[{"id":"hash-"+str(i),"byte":b,"size":n} for i,(b,n) in enumerate(vectors)]
request_bytes=json.dumps(requests,sort_keys=True).encode();request_sha=hashlib.sha256(request_bytes).hexdigest()
expected=[{"id":r["id"],"sha256":hashlib.sha256(bytes([r["byte"]])*r["size"]).hexdigest()} for r in requests]
check(len(report["builds"])==2 and report["builds"][0]["library"]!=report["builds"][1]["library"],"maintenance native images did not differ")
for index,build in enumerate(report["builds"]):
 package=read(root/"evidence"/("v%d.hiarel"%build["version"]))
 check(hashlib.sha256(package).hexdigest()==build["id"],"published package identity differs")
 check(read(root/"releases"/build["id"]/"requests.json")==request_bytes,"saved old requests changed")
 library=read(root/"releases"/build["id"]/"business.so")
 check(pin(library)==build["library"]==pin(read(root/"evidence"/("%03d-stdout.bin"%(index*2+1)))),"installed business image differs from linked output")
 workspace=read(root/"releases"/build["id"]/"workspace.json")
 check(pin(workspace)==build["workspace"],"installed workspace source differs")
 core=json.loads(workspace)
 check([len(m["core"]["functions"]) for m in core["modules"]]==[1,1,4],"business project is not three real modules")
 check(all(m["core"]["schema"]=="hepta.hia.program.v"+str(build["version"]) for m in core["modules"]),"business source version differs")
pids=set();epoch_pids=set();summaries=[]
for i,version in enumerate((8,8,9,9,8)):
 observation=doc(root/"evidence"/("replay-%d-observation.json"%i))
 cfg=doc(root/"evidence"/("replay-%d-request.json"%i))
 raw=read(root/"evidence"/("replay-%d-stdout.json"%i));err=read(root/"evidence"/("replay-%d-stderr.bin"%i));actual=json.loads(raw)
 check(actual==report["replays"][i] and actual["results"]==expected,"original 32-byte business result differs")
 check(observation["returncode"]==0 and observation["timed_out"] is False and observation["terminal"] is True and err==b"","replay not a passing terminal")
 check((pin(raw),pin(err))==(observation["stdout"],observation["stderr"]),"replay streams differ")
 check(observation["argv"][-4:]==["-S","-B","-c",replay[0]] and observation["argv"][-5]=="-I","replay code/isolated argv differs")
 check(observation["timeout_seconds"]==20 and observation["cleanup_seconds"]==3 and observation["bounded_workspace_limits"] is True,"original replay deadline differs")
 check(cfg["requests"].encode()==request_bytes and cfg["request_sha256"]==request_sha and actual["request_sha256"]==request_sha,"original request custody differs")
 check(actual["version"]==version and cfg["version"]==version,"replay maintenance/rollback order differs")
 build=report["builds"][version-8]
 check(actual["library_sha256"]==cfg["image_sha256"]==build["library"]["sha256"] and cfg["image_bytes"]==build["library"]["bytes"],"replay used another business image")
 check(cfg["caller_sha256"]==role_pins["hia-direct-call"]["sha256"],"replay used another native loader")
 check(observation["pid"] not in epoch_pids,"replay process reused");epoch_pids.add(observation["pid"])
 check(actual["sealed_loaded_image"] is True and actual["native_loader"] is True and actual["host_loader_imports_refused"]==4 and actual["host_filesystem_writes"]==0,"host-loader boundary not observed")
 budget=actual["budget"]
 check((budget["shared_wall_seconds"],budget["aggregate_cpu_seconds"],budget["aggregate_as_bytes"])==(20,10,256<<20),"aggregate budget differs")
 check(budget["observer_as_bytes"]+budget["native_as_bytes"]==256<<20 and budget["observer_as_bytes"]==48<<20,"AS partition differs")
 check(0<=budget["observer_cpu_used_seconds"]<=1 and 0<=budget["native_cpu_used_seconds"]<=9 and budget["aggregate_cpu_used_seconds"]<=10,"actual CPU consumption differs")
 check(math.isclose(budget["aggregate_cpu_used_seconds"],budget["observer_cpu_used_seconds"]+budget["native_cpu_used_seconds"],abs_tol=1e-10),"actual CPU sum differs")
 check(math.isclose(budget["observer_cpu_used_seconds"],sum(budget["observer_rusage"][k] for k in ("user_seconds","system_seconds")),abs_tol=1e-10),"observer rusage differs")
 check(math.isclose(budget["native_cpu_used_seconds"],sum(budget["reaped_native_rusage"][k] for k in ("user_seconds","system_seconds")),abs_tol=1e-10),"reaped native rusage differs")
 check(len(actual["calls"])==44,"missing native digest-word calls")
 words=[];max_sample=0;sample_count=0
 for j,call in enumerate(actual["calls"]):
  check(call["pid"] not in pids,"native process reused");pids.add(call["pid"])
  frame=bytes.fromhex(call["request_hex"]);response=bytes.fromhex(call["response_hex"])
  values=struct.unpack("<8s8Q3Q",frame[:-6])
  request=requests[j//4]
  check(values==(b"HIADRX01",observation["pid"],budget["native_as_bytes"],call["cpu_limit_seconds"],cfg["image_fd"],cfg["image_bytes"],3,0,6,request["byte"],request["size"],j%4) and frame[-6:]==b"digest","native ABI frame differs")
  check(1<=call["cpu_limit_seconds"]<=9 and call["address_space_limit_bytes"]==budget["native_as_bytes"],"native per-call allocation differs")
  check(len(response)==24 and response[:8]==b"HIADRR01" and call["returncode"]==0,"native original ABI response differs")
  word,ns=struct.unpack_from("<QQ",response,8);check(ns==call["native_call_ns"],"native response time field differs")
  words.append(word.to_bytes(8,"little"))
  if j%4==3:check(b"".join(words[-4:]).hex()==expected[j//4]["sha256"],"raw native words fail complete independent SHA")
  samples=call["address_space_samples"];check(samples,"missing actual live AS samples")
  check(all(len(s)==3 and all(type(x) is int and x>=0 for x in s) and s[1]<=budget["observer_as_bytes"] and s[2]<=budget["native_as_bytes"] for s in samples),"actual AS sample exceeds allocation")
  check(call["observed_sum_as_max"]==max(s[1]+s[2] for s in samples),"AS sample maximum differs")
  max_sample=max(max_sample,call["observed_sum_as_max"]);sample_count+=len(samples)
 summaries.append({"version":version,"wall_ns":observation["elapsed_ns"],"observer_cpu_seconds":budget["observer_cpu_used_seconds"],"native_cpu_seconds":budget["native_cpu_used_seconds"],"actual_aggregate_cpu_seconds":budget["aggregate_cpu_used_seconds"],"observed_AS_sum_max_bytes":max_sample,"AS_samples":sample_count})
bad=doc(root/"evidence/wrong-pin-observation.json")
check(bad["returncode"]!=0 and bad["timed_out"] is False and read(root/"evidence/wrong-pin-stdout.bin")==b"" and b"sealed image identity differs" in read(root/"evidence/wrong-pin-stderr.bin"),"wrong image identity did not refuse")
check((report["saved_business_requests"],report["scalar_native_calls"],report["fresh_replay_processes"],report["native_business_processes"])==(55,220,5,220),"component totals differ")
check(len(pids)==220 and len(epoch_pids)==5,"actual process inventory differs")
check(report["host_release_mutations_refused"]==3 and report["whole_native_delivery_qualified"] is False and report["parent_campaign_promoted"] is False,"scope or mutation controls differ")
inventory={}
for parent in (root,outer):
 for p in sorted(parent.rglob("*")):
  check(not p.is_symlink(),"evidence symlink")
  if p.is_file():inventory[str(p.relative_to(base))]=dict(pin(read(p)),mode=oct(p.stat().st_mode&0o7777))
save("FILES.json",inventory)
result={"schema":"hia.workspace.native-lifecycle.independent-readback.v1","passed":True,"scope":"DEVELOPMENT_E_ROLE_COPY_ONLY_NO_D14_OR_COLD_QUALIFICATION","source_head":fixed["head"],"original_job":fixed["original_component_job"],"native_role_calls":24,"native_business_calls":220,"old_business_requests":55,"fresh_replay_processes":5,"verified_files":len(inventory),"verified_bytes":sum(x["bytes"] for x in inventory.values()),"epochs":summaries,"roles":role_pins,"controls":{"methods":11,"failures":0,"errors":0,"skips":0},"elapsed_ns":time.monotonic_ns()-started,"new_native_calls":0}
save("REPORT.json",result);print(json.dumps(result,sort_keys=True))
