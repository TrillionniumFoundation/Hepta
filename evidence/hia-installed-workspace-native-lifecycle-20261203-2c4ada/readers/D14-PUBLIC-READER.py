import ast,hashlib,json,math,os,pathlib,stat,struct,subprocess,sys,time,zipfile
base=pathlib.Path("/home/qq/HeptaRuntimeTasks/hia-installed-workspace-native-lifecycle-20261203-2c4ada-v1")
out=base/"public-D14-v1-readback-v1";out.mkdir(mode=0o700,exist_ok=False)
root=base/"public-D14-v1/lifecycle";outer=base/"public-D14-v1-owner"
def check(ok,msg):
 if not ok:raise ValueError(msg)
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def read(path):
 st=path.lstat()
 check(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_nlink==1 and st.st_mode&0o022==0,"physical safe regular file required: "+str(path))
 return path.read_bytes()
def doc(path):return json.loads(read(path))
def save(name,x):
 path=out/name;path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 data=x if isinstance(x,bytes) else (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
 with path.open("xb") as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
 return pin(data)
def filepin(path):
 st=path.lstat();check(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==os.getuid() and st.st_mode&0o022==0,"unsafe original input")
 h=hashlib.sha256();size=0
 with path.open("rb") as stream:
  while True:
   block=stream.read(1<<20)
   if not block:break
   size+=len(block);h.update(block)
 check(path.stat().st_size==st.st_size==size and path.stat().st_mtime_ns==st.st_mtime_ns,"input changed while reading")
 return {"bytes":size,"sha256":h.hexdigest()}
started=time.monotonic_ns()
fixed={"observer_head":"941b7bb03dbf74a01ca4c3be9ed79bfb707622a9","qualifier_sha256":"13235405bb4a100a8534c39ea198a81a52bd6e0aad38b18bbec3c58227fe1ef4","tests_sha256":"e38fbadc8d1e8d2aa525d778eb6b4afb2eda99df8791e8e68e9b736fdc627596","original_public_job":"1a23e49c7af-e37d-6c5b",
 "source_head":"351fd211a4100cecc44702c5c3f98ad32bbe092f","source_tree":"1626d88b15faa54d0b53ea5097b84a864f9a372d",
 "original_report":{"bytes":188989,"sha256":"d5e8785266d87231a90f626d60ae8517e8965a4e602a2519df18edf9aadc2101"},
 "native_compiler":{"bytes":639666,"sha256":"d6e24541d0c922f2de424ed400e8540971d2d76c187410b6dfcbcf6a9896c60c"}}
save("SPEC.json",fixed)
observer_source=read(base/"observer-941b7bb/qualify_hia_installed_workspace_release.py")
check(pin(observer_source)["sha256"]==fixed["qualifier_sha256"],"observer source differs")
check(pin(read(base/"observer-941b7bb/test_hia_installed_workspace_release.py"))["sha256"]==fixed["tests_sha256"],"tests differ")
tree=ast.parse(observer_source)
replay=[n.value.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="REPLAY_CHILD" for t in n.targets)]
check(len(replay)==1,"ambiguous replay source")
publicraw=read(base/"public-D14-v1/REPORT.json");check(pin(publicraw)==fixed["original_report"],"original passing public receipt differs")
public=json.loads(publicraw);report=doc(root/"REPORT.json");owner=doc(outer/"REPORT.json");spec=doc(outer/"SPEC.json")
check(public["passed"] is True and public["all_original_inputs_unchanged"] is True and public["lifecycle"]==report,"public/lifecycle custody differs")
check(public["scope"]=="CURRENT_INSTALLED_PACKAGE_AND_THREE_MODULE_NATIVE_LIFECYCLE" and public["whole_native_delivery_qualified"] is False and public["parent_campaign_promoted"] is False,"public component promoted whole campaign")
check((public["source_head"],public["source_tree"])==(fixed["source_head"],fixed["source_tree"]),"wrong common product tuple")
check(report["passed"] is True and report["scope"]=="REAL_ROLE_COMPOSITION_ONLY_NOT_COLD_OR_PACKAGE_ADMISSION","wrong component scope")
check(owner["passed"] is True and owner["returncode"]==0 and owner["parent_campaign_promoted"] is False and owner["qualifier_report"]["sha256"]==fixed["original_report"]["sha256"],"owner differs")
check(spec["observer_head"]==fixed["observer_head"] and spec["concurrency"]["nice"]==10 and spec["concurrency"]["exclusive_performance_measurement"] is False,"observer/concurrency differs")
P=pathlib.Path("/home/qq/HeptaRuntimeTasks/hia-joint-current-installed-ai395-20261203-2c4ada-v1/campaign/acceptance/default-distribution/omitted")
source=pathlib.Path("/home/qq/HeptaRuntimeTasks/hia-joint-final-D-source-ai395-20261203-2c4ada-v1/hepta")
expected_paths={"installation":P/"artifact-gate/result.json","producer":P/"work-0/release/wheel/build.json","cold":P/"work-0/cold.json","index":P/"work-0/cold.generations.json","wheel":P/"wheels/hia_core-0.3.0-py3-none-linux_x86_64.whl"}
expected_pins={
 "installation":(212843,"f056f2e95845058b024b4a16074997bddc1de55cbb81a9ec3cb8e12bfd668e68"),
 "producer":(324043,"7795333ac95d65bbcf7b53a1e7aa60dfffe87f968aa61baa4ebdb6dddbb30ecc"),
 "cold":(259660,"acf545cb926d9f489e432db80b9803e84e2dd753155941dd177c49d9dac6aa1b"),
 "index":(1612,"e2167e08556e6107100adee51bbe2765ddf8099b17d5759ae50ce59db4fcdee8"),
 "wheel":(300009848,"4b192204a1ea722a1ca525cd5008e3ae2f762755e267e23aa90d7931a9c630ea")}
check(spec["paths"]=={k:str(v) for k,v in expected_paths.items()},"original product path substitution")
observed={}
for key,path in expected_paths.items():
 actual=filepin(path);check(actual==dict(bytes=expected_pins[key][0],sha256=expected_pins[key][1]),"original input pin differs: "+key)
 observed[key]=dict(actual,path=str(path))
 if key!="wheel":save("original-inputs/"+key+".json",read(path))
check(doc(outer/"PRECHECK.json")==observed,"before and current original pins differ")
install=doc(expected_paths["installation"]);index=doc(expected_paths["index"]);custody=public["binding"]["custody"]
check(install["passed"] is True and install["all_installed_native_members_identical"] is True and install["terminal_inputs_unchanged"] is True and install["no_hosted_runtime_files"] is True and install["original_cli_cases"]==7,"original full installed gate differs")
check(public["binding"]["installation"]=={k:observed["installation"][k] for k in ("bytes","sha256")} and public["binding"]["wheel"]==install["archive"]["wheel"]=={k:observed["wheel"][k] for k in ("bytes","sha256")},"package binding mismatch")
check(custody["source_head"]==fixed["source_head"] and custody["source_tree"]==fixed["source_tree"] and custody["cold_report_sha256"]==expected_pins["cold"][1] and custody["compiler_sha256"]==fixed["native_compiler"]["sha256"] and custody["host_authoring_is_native_qualified"] is False,"custody domain mismatch")
check([g["name"] for g in index["generations"]]==["B1","B2","B3"],"generation set differs")
for g in index["generations"]:
 path=P/"work-0/cold.native-cold/cold/qualification/base"/(g["name"]+".flat")
 check(g["produced_image"]==str(path) and {"bytes":g["produced_bytes"],"sha256":g["produced_sha256"]}==fixed["native_compiler"] and filepin(path)==fixed["native_compiler"],"physical original generation differs")
 save("original-inputs/"+g["name"]+".flat",read(path))
git=lambda *argv:subprocess.check_output(["/usr/bin/git","-C",str(source),*argv],timeout=30,stderr=subprocess.PIPE)
check(git("rev-parse","HEAD","HEAD^{tree}").decode().splitlines()==[fixed["source_head"],fixed["source_tree"]],"actual clean source tuple differs")
check(git("status","--porcelain=v1","--untracked-files=all")==b"","actual source not clean")
entries={}
for record in git("ls-tree","-rz",fixed["source_head"]).split(b"\0"):
 if not record:continue
 metadata,name=record.split(b"\t",1);mode,kind,blob=metadata.decode().split()
 entries[name.decode()]={"git_mode":mode,"git_blob":blob,"kind":kind}
source_entries={}
for domain in ("host_authoring_inputs","native_inputs"):
 for name,row in custody[domain].items():
  raw=read(source/name);item=entries[name]
  check(item=={"git_mode":row["git_mode"],"git_blob":row["git_blob"],"kind":"blob"},"source Git tree entry differs")
  actualblob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
  check(pin(raw)=={k:row[k] for k in ("bytes","sha256")} and actualblob==row["git_blob"],"actual author/source bytes differ")
  check(stat.S_IMODE((source/name).stat().st_mode)==(0o755 if row["git_mode"]=="100755" else 0o644),"actual source mode differs")
  save("captured-source/"+name,raw);source_entries[name]=row
installed=P/"artifact-gate/installed"
actual_inventory={}
for path in sorted(installed.rglob("*")):
 check(not path.is_symlink(),"installed symlink")
 if path.is_file():actual_inventory[path.relative_to(installed).as_posix()]=filepin(path)
check(actual_inventory==install["installed"] and len(actual_inventory)==371,"actual complete installation inventory differs")
wheel_inventory={}
with zipfile.ZipFile(expected_paths["wheel"]) as zipped:
 check(len({i.filename for i in zipped.infolist()})==len(zipped.infolist()),"duplicate original wheel members")
 for info in zipped.infolist():
  check(not info.is_dir(),"unexpected directory in wheel")
  raw=zipped.read(info);wheel_inventory[info.filename]=dict(pin(raw),mode=(info.external_attr>>16)&0o7777)
  target=("bin/"+info.filename.split(".data/scripts/",1)[1]) if ".data/scripts/" in info.filename else info.filename
  if not target.endswith(".dist-info/RECORD"):
   check(target in actual_inventory and actual_inventory[target]==pin(raw),"wheel/installed complete member mismatch")
 role_names=set(public["binding"]["roles"])
 for name in role_names:
  paths=[i for i in zipped.namelist() if i.endswith(".data/scripts/"+name)]
  check(len(paths)==1 and pin(zipped.read(paths[0]))=={k:public["binding"]["roles"][name][k] for k in ("bytes","sha256")},"actual role/wheel bytes differ")
directs=list(installed.glob("*.dist-info/direct_url.json"));check(len(directs)==1,"pip origin ambiguous")
direct=doc(directs[0]);check(direct["url"]==expected_paths["wheel"].as_uri() and direct["archive_info"]["hashes"]["sha256"]==expected_pins["wheel"][1],"pip origin mismatch")
role_pins={}
for name,row in report["roles"].items():
 before=public["binding"]["roles"][name];path=installed/"bin"/name;raw=read(path);actual=pin(raw)
 check(row==before and row["origin"]==str(path) and actual=={k:before[k] for k in ("bytes","sha256")},"same-package role identity differs")
 role_pins[name]=actual;save("captured-native-roles/"+name,raw)
save("SOURCE-CUSTODY.json",source_entries);save("WHEEL-MEMBERS.json",wheel_inventory);save("INSTALLED-MEMBERS.json",actual_inventory)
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
for parent in (base/"public-D14-v1",outer,base/"observer-941b7bb",out):
 for p in sorted(parent.rglob("*")):
  check(not p.is_symlink(),"evidence symlink")
  if p.is_file():inventory[str(p.relative_to(base))]=dict(pin(read(p)),mode=oct(p.stat().st_mode&0o7777))
save("FILES.json",inventory)
result={"schema":"hia.workspace.native-lifecycle.public-independent-readback.v1","passed":True,
 "scope":"EXACT_D14_ORIGINAL_INSTALLED_PACKAGE_SEPARATE_THIRD_P0_GATE","observer_head":fixed["observer_head"],
 "source_head":fixed["source_head"],"source_tree":fixed["source_tree"],"original_job":fixed["original_public_job"],
 "parent_campaign_promoted":False,"whole_native_delivery_qualified":False,"exclusive_performance_measurement":False,"nice":10,
 "native_role_calls":24,"native_business_calls":220,"old_business_requests":55,"fresh_replay_processes":5,
 "verified_files":len(inventory),"verified_bytes":sum(x["bytes"] for x in inventory.values()),
 "original_inputs":observed,"original_generation_images":3,"source_inputs":len(source_entries),
 "complete_installed_members":len(actual_inventory),"complete_wheel_members":len(wheel_inventory),
 "epochs":summaries,"roles":role_pins,"new_native_calls":0,"readonly_git_commands":3,"elapsed_ns":time.monotonic_ns()-started,
 "AS_evidence_scope":"Adjacent parent/one-child statm samples; observed maxima are not a trace of every transient peak. Independent kernel AS ceilings sum to 256MiB.",
 "remaining_host_duties":["source authoring","request and image byte custody","independent observer","process orchestration"]}
save("REPORT.json",result);print(json.dumps(result,sort_keys=True))
