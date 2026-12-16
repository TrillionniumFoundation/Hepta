"""Pure-data recovery of one completed combined61/11 original artifact.
Does not import a project module, run a native program, or change original results.
"""
from pathlib import Path,PurePosixPath
import ast,binascii,hashlib,io,json,stat,struct,sys,time,traceback,urllib.request,zipfile,zlib
C=json.load(sys.stdin)
H=Path("/home/qq/hepta-audit-38b4/native-continuation/normal61-49740569038-original-v2")
H.mkdir(parents=True,exist_ok=False)
(H/"read_original.py").write_text(C["reader_source"])
def pin(b):
 return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest())
def check(b,e):
 p=pin(b);assert all(p[k]==e[k] for k in ("bytes","sha256") if k in e),(p,e)
 if "git_blob" in e:assert p["git_blob"]==e["git_blob"],(p,e)
def literal(t,n):
 return ast.literal_eval(next(x.value for x in ast.parse(t).body if isinstance(x,ast.Assign) and len(x.targets)==1 and isinstance(x.targets[0],ast.Name) and x.targets[0].id==n))
def unpack(b):
 d=zlib.decompressobj(31);r=d.decompress(b)+d.flush();assert d.eof and not d.unused_data and not d.unconsumed_tail;return r
def merkle(rows):
 root={}
 for r in rows:
  p=r["path"];assert p==PurePosixPath(p).as_posix() and not p.startswith("/") and ".." not in p.split("/")
  n=root;ps=p.split("/")
  for a in ps[:-1]:n=n.setdefault(a,{})
  assert ps[-1] not in n and r["mode"] in ("100644","100755");n[ps[-1]]=(r["mode"],r["git_blob"])
 def walk(n):
  es=[]
  for k,v in n.items():
   m,h=("40000",walk(v)) if isinstance(v,dict) else v
   es.append((k.encode()+(b"/" if m=="40000" else b""),m.encode()+b" "+k.encode()+b"\0"+bytes.fromhex(h)))
  b=b"".join(x[1] for x in sorted(es));return hashlib.sha1(b"tree "+str(len(b)).encode()+b"\0"+b).hexdigest()
 return walk(root)
R=dict(schema="hepta.audit.current-source-combined-original-data.v1",passed=False,product_executions=0,project_imports=0,
       original_run=C["run_id"],original_job=C["job_id"],source_head=C["source_head"],
       same_source_freeze_allowed=False,whole_cold_qualified=False)
start=time.monotonic_ns()
try:
 raw=urllib.request.urlopen(C["download_url"],timeout=60).read(C["artifact_bytes"]+1)
 (H/"ORIGINAL.zip").write_bytes(raw);(H/"ORIGINAL.zip").chmod(0o400)
 assert len(raw)==C["artifact_bytes"] and pin(raw)["sha256"]==C["artifact_sha256"]
 safe={k:v for k,v in C.items() if k!="download_url"}
 (H/"INPUTS.json").write_text(json.dumps(safe,sort_keys=True,indent=2)+"\n")
 run=C["run"];jobs=C["jobs"]["jobs"];arts=C["artifacts"]["artifacts"]
 assert run["id"]==C["run_id"] and run["head_sha"]==C["runner_head"] and run["run_attempt"]==1 and run["conclusion"]=="success" and run["status"]=="completed"
 assert len(jobs)==len(arts)==1 and jobs[0]["id"]==C["job_id"] and jobs[0]["conclusion"]=="success" and jobs[0]["status"]=="completed"
 assert len(jobs[0]["steps"])==11 and all(x["conclusion"]=="success" for x in jobs[0]["steps"])
 assert arts[0]["id"]==C["artifact_id"] and arts[0]["size_in_bytes"]==len(raw) and arts[0]["digest"]=="sha256:"+pin(raw)["sha256"]
 members={};inventory=[]
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  infos=z.infolist();assert len(infos)==len({i.filename for i in infos})
  for i in infos:
   p=PurePosixPath(i.filename)
   assert not p.is_absolute() and p.as_posix()==i.filename and all(s not in ("",".","..") for s in i.filename.split("/")) and "\\" not in i.filename
   assert not i.is_dir() and not i.flag_bits&1 and ((i.external_attr>>16)&0o170000) in (0,stat.S_IFREG)
   b=z.read(i);assert len(b)==i.file_size and binascii.crc32(b)&0xffffffff==i.CRC
   members[i.filename]=b;inventory.append(dict(path=i.filename,**pin(b),crc32=i.CRC,mode=i.external_attr>>16))
  assert z.testzip() is None
 o=json.loads(members["RESULT.json"]);seed=json.loads(members["fresh-preseed/report.json"]);prep=json.loads(members["preparation/report.json"])
 assert o["status"]=="PASS" and o["source_head"]==C["source_head"] and o["before_source_tree"]==o["prepared_tree"]==C["source_tree"]
 assert members["DRIVER.py"]==members["runner/observe_native_prepare.py"]==C["observer"].encode()
 assert o["native_source_count"]==1914 and o["normal_preparation_calls"]==11
 assert o["ndu_construction_profile"]=="current-base-ndu-v1" and o["source_phase_recipe_profile"]=="current-source-length-frame-v1" and o["qualification_factory_profile"]=="current-word-factory-v1" and o["reference_vm_profile"]=="current-guarded-word-v1"
 for k in ("fresh_preseed_attempted","fresh_preseed_passed","native_preparation_attempted","native_contract_generated","preseed_source_unchanged","source_control_actual_map_matches","head_index_unchanged","authority_unchanged","runner_unchanged","preseed_unchanged","all_captured_inputs_attempted","all_changes_within_original_native_prepare_outputs","inner_preparation_passed"):assert o[k] is True,k
 for k in ("whole_cold_qualified","whole_native_delivery_qualified","prior_qualification_transferred","source_control_tests_reexecuted","prior_preseed_execution_reused"):assert o[k] is False,k
 assert not o["postflight_errors"]
 assert o["limits"]==dict(original_native_preseed_invocation_seconds=30,original_module_seconds=120,original_contract_producer_seconds=30,outer_preseed_seconds=600,outer_preparation_seconds=600,term_wait_seconds=3,kill_wait_seconds=3)
 assert o["environment"]["run_id"]==str(C["run_id"]) and o["environment"]["run_attempt"]=="1" and o["environment"]["trigger_head"]==C["runner_head"]
 assert o["runner_before"]==o["runner_after"] and o["runner_before"]["head"]==C["runner_head"] and o["runner_before"]["tree"]==C["runner_tree"]
 assert members["RUNNER_BEFORE.json"]==members["RUNNER_AFTER.json"] and json.loads(members["RUNNER_BEFORE.json"])==o["runner_before"]
 for p,e in o["runner_before"]["files"].items():check(members["runner/"+p],e)
 assert len(o["calls"])==2
 for call,prefix in zip(o["calls"],("preseed-owner/","")):
  assert call["returncode"]==0 and not call["timed_out"] and call["leader_reaped"] and call["process_group_absent"] and call["echild"] and call["waitpid"] is None
  for kind in ("stdout","stderr"):check(members[prefix+kind],call[kind])
 maps=[]
 for label,key in (("SOURCE_BEFORE","source_before"),("PRESEED_SOURCE_AFTER","preseed_source_after"),("SOURCE_AFTER","source_after")):
  b=unpack(members[label+".json.gz"]);check(b,o[key]);assert not o[key]["errors"] and not o[key]["unknown"];maps.append(b)
 assert maps[0]==maps[1]==maps[2]
 rows=json.loads(maps[0]);by={x["path"]:x for x in rows};assert len(rows)==len(by)==C["source_count"] and sum(x["bytes"] for x in rows)==C["source_bytes"]
 assert merkle(rows)==C["source_tree"]
 assert not o["changed_sources"] and o["changed_source_bytes_preserved"]==0
 assert not prep["changed_sources"] and not prep["changed_development_artifacts"]
 first=unpack(members["PRESEED_PHYSICAL_BEFORE.json.gz"]);last=unpack(members["PRESEED_PHYSICAL_AFTER.json.gz"])
 check(first,o["preseed_source_physical_before"]);check(last,o["preseed_source_physical_after"]);assert first==last and set(json.loads(first))==set(by)
 assert all(o["state_before"][k]==o["state_after"][k] for k in ("head","head_tree","index"))
 assert o["state_before"]["head"]==C["source_head"] and o["state_before"]["head_tree"]==C["source_tree"] and o["state_before"]["status"]==o["state_after"]["status"]==""
 source72=members["inputs/source53/RESULT.json"];assert source72==C["source72_result"].encode()
 gate=json.loads(source72);assert gate["passed"] and gate["test"]["tests"]==72 and gate["test"]["skipped"]==0
 old_map=json.loads(unpack(members["inputs/source53/SOURCE_BEFORE.json.gz"]))
 assert {p:{k:v[k] for k in ("bytes","sha256","git_blob")} for p,v in old_map.items()}=={p:{k:v[k] for k in ("bytes","sha256","git_blob")} for p,v in by.items()}
 authority=json.loads(members["inputs/source53/HIA_NATIVE_SOURCE_AUTHORITY.json"])["paths"];assert len(authority)==len(set(authority))==1914
 t=C["observer"];expected_sources=literal(t,"EXPECTED_SEED_SOURCES");expected_calls=literal(t,"EXPECTED_SEED_CALLS")
 assert seed["passed"] and seed["source"]==o["source"] and seed["current_source_pins_preserved"] is True and seed["sources"]==expected_sources
 assert tuple(x["label"] for x in seed["invocations"])==expected_calls and len(expected_calls)==61
 assert tuple(sorted(seed["products"]))==literal(t,"EXPECTED_PRODUCTS") and len(seed["products"])==6
 assert [{k:r[k] for k in ("name","bytes","sha256")} for r in seed["historical_bootstrap_inputs"]]==literal(t,"ROOT_ROWS")
 assert len(seed["initial_roots"])==7
 preseed=PurePosixPath(o["fresh_preseed"]["path"]).parent;out=preseed.parent;source=PurePosixPath(o["source"]);audit=source.parent/"audit"
 def member_for(path):
  rel=PurePosixPath(path).relative_to(out).as_posix();assert rel in members,path;return rel
 for n,call in enumerate(seed["invocations"]):
  assert call["returncode"]==0 and call["stderr"]["bytes"]==0
  stem="fresh-preseed/calls/%03d-%s"%(n,call["label"])
  for suffix,key in ((".stdin.bin","input"),(".stdout.bin","stdout"),(".stderr.bin","stderr")):check(members[stem+suffix],call[key])
  check(members[member_for(call["executable"])],call["executable_pin"])
 for item in seed["historical_bootstrap_inputs"]+seed["initial_roots"]+list(seed["products"].values()):check(members[member_for(item["path"])],item)
 for path,e in expected_sources.items():assert {k:by[path][k] for k in e}==e
 deriv=seed["current_root_derivations"];assert deriv==o["fresh_preseed"]["current_root_derivations"]
 assert deriv["hia-cold-process-owner"]["helper_source_head"]==C["source_head"] and deriv["hia-cold-process-owner"]["native_profile"]=="v1"
 for name in ("hia-cold-process-owner","hia-cold-qualification-driver"):
  d=deriv[name];assert d["independent_complete_byte_comparison"] is True and d["whole_cold_qualification_claimed"] is False
  actual=next(x for x in seed["initial_roots"] if x["name"]==name);assert d["product"]=={k:actual[k] for k in ("bytes","sha256")}
 assert prep["passed"] and prep["base_commit"]==C["source_head"] and prep["source"]==o["source"] and prep["source_count"]==1914 and prep["phase_count"]==60
 assert tuple(x["label"] for x in prep["calls"])==literal(t,"EXPECTED_CALL_LABELS")
 assert prep["plan_regeneration_twice_exact"] and prep["native_producer"]==seed["products"]["hia-source-contract"]
 adapter=C["prepare_process_source"]["content"];assert pin(adapter.encode())["git_blob"]==C["prepare_process_source"]["git_blob"]==by["tools/hia_native_prepare_process.py"]["git_blob"]
 fn=next(n for n in ast.parse(adapter).body if isinstance(n,ast.FunctionDef) and n.name=="_stdin_command")
 template=next(ast.literal_eval(n.value) for n in fn.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="code" for x in n.targets))
 for call in prep["calls"]:
  label=call["label"];owner=call["process_ownership"];budget=30 if label=="native-contract-producer" else 120
  assert call["returncode"]==0 and owner["preparation_completed"] and not owner["timed_out"] and owner["qualification_seconds"]==budget and owner["cleanup_seconds"]==3 and owner["supervisor_returncode"]==0
  for kind in ("stdout","stderr"):check(members["preparation/"+label+"."+kind],call[kind])
  if "input" in call:check(members["preparation/"+label+".input"],call["input"])
  raw_owner=members["preparation/"+label+".owner.json"];raw_request=members["preparation/"+label+".owner.json.request.json"]
  actual=json.loads(raw_owner);request=json.loads(raw_request);assert all(owner[k]==v for k,v in actual.items())
  assert pin(raw_owner)["sha256"]==owner["receipt_sha256"] and pin(raw_request)["sha256"]==owner["request_sha256"]
  assert actual["cleanup"]["complete"] and actual["cleanup"]["observed_echild"] and actual["cleanup"]["leader_reaped"] and not actual["cleanup"]["errors"] and not actual["cleanup"]["remaining_direct_children"] and not actual["cleanup"]["deadline_exceeded"]
  assert request["qualification_seconds"]==budget and request["cleanup_seconds"]==3 and request["deadline_ns"]-request["started_ns"]==budget*1000000000
  command=call["argv"]
  if "input" in call:
   ip=str(out/"preparation"/(label+".input"));ib=members["preparation/"+label+".input"]
   command=[prep["calls"][0]["argv"][0],"-I","-S","-B","-c",template.replace("CAPTURE",repr((ip,len(ib),pin(ib)["sha256"],command,{"PATH":""})),1)]
  assert request["command"]==command
 contract=members["preparation/native-contract-producer.stdout"];check(contract,prep["native_contract"])
 assert pin(contract)["git_blob"]==by["docs/HIA_SELFHOST_CORE_SUPPORT.json"]["git_blob"]
 native=json.loads(contract)["source_identity"]["files"];assert len(native)==1913 and set(native)==set(authority)-{"docs/HIA_SELFHOST_CORE_SUPPORT.json"} and all(by[p]["sha256"]==d for p,d in native.items())
 sources=json.loads(members["preparation/source-manifest.json"]);assert set(sources)==set(authority)
 packet=b"HIASXM01"+struct.pack("<3Q",len(sources),1,0)
 for p,d in sorted(sources.items()):
  assert by[p]["sha256"]==d;name=p.encode();packet+=struct.pack("<2Q",len(name),by[p]["bytes"])+bytes.fromhex(d)+name
 assert packet==members["preparation/source-manifest.hiasxm"];check(packet,prep["source_manifest"])
 source_pins=json.loads(members["preparation/after-source-pins.json"])
 assert set(source_pins)==set(authority)|{"examples/hia_bootstrap/cold_build_plans/build-plan.json","examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json"} and len(source_pins)==1916
 for p,e in source_pins.items():assert {k:by[p][k] for k in ("bytes","sha256")}==e
 cb=o["captured_inputs_before"];ca=o["captured_inputs_after"];assert set(cb)==set(ca)
 classes={"source":0,"original_member":0,"runner":0}
 for p,e in cb.items():
  a=ca[p];assert e["pin"]==a["pin"] and e["physical_identity_required"] is a["physical_identity_required"]
  if e["physical_identity_required"]:assert e["stamp"]==a["stamp"]
  path=PurePosixPath(p)
  if path.is_relative_to(source):
   row=by[path.relative_to(source).as_posix()];assert e["pin"]=={k:row[k] for k in ("bytes","sha256")};classes["source"]+=1
  elif path.is_relative_to(out):check(members[member_for(p)],e["pin"]);classes["original_member"]+=1
  elif path.is_relative_to(audit):check(members["runner/"+path.relative_to(audit).as_posix()],e["pin"]);classes["runner"]+=1
  else:raise AssertionError("uncorrelated captured input "+p)
 manifest=dict(schema="hepta.audit.native-normal-original-artifact.v1",run_id=C["run_id"],job_id=C["job_id"],run_attempt=1,runner_head=C["runner_head"],source_head=C["source_head"],source_tree=C["source_tree"],original_source_path=o["source"],artifact=pin(raw),members=inventory)
 (H/"ARTIFACT_MANIFEST.json").write_text(json.dumps(manifest,sort_keys=True,indent=2)+"\n")
 selected=("RESULT.json","preparation/report.json","fresh-preseed/report.json","preparation/source-manifest.json","preparation/after-source-pins.json")
 for path in selected:
  f=H/"original-members"/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(members[path]);f.chmod(0o400)
 parts=[]
 for n,start_at in enumerate(range(0,len(raw),3*1024*1024)):
  b=raw[start_at:start_at+3*1024*1024];f=H/("ORIGINAL.zip.part%02d"%n);f.write_bytes(b);f.chmod(0o400)
  parts.append(dict(path=f.name,**pin(b)))
 (H/"PARTS.json").write_text(json.dumps(parts,sort_keys=True,indent=2)+"\n")
 roots=[dict(name=x["name"],original_path=x["path"],**pin(members[member_for(x["path"])])) for x in seed["initial_roots"]]
 R.update(passed=True,status="COMPLETE_ORIGINAL_SAME_SOURCE_COMBINED_61_11_PASS",same_source_freeze_allowed=True,
   artifact=pin(raw),members=len(inventory),expanded_bytes=sum(x["bytes"] for x in inventory),source_tree=C["source_tree"],source_files=len(rows),source_bytes=C["source_bytes"],
   original_status=o["status"],zero_actual_source_delta=True,both_inner_changed_lists_empty=True,native_calls=61,normal_calls=11,source_count=1914,native_input_count=1913,source_pin_count=1916,
   full_source_merkle_verified=True,complete_original_physical_preseed_maps_equal=True,captured_input_count=len(cb),captured_classes=classes,
   captured_all_inputs_correlated=True,roots=roots,source_manifest=pin(packet),native_source_bytes=sum(by[p]["bytes"] for p in sources),
   normal_outer=pin(members["RESULT.json"]),preparation=pin(members["preparation/report.json"]),preseed=pin(members["fresh-preseed/report.json"]),
   artifact_manifest=pin((H/"ARTIFACT_MANIFEST.json").read_bytes()),parts=parts,stage_times=[x["wall_seconds"] for x in o["calls"]])
except BaseException as e:
 R.update(status="DATA_READBACK_FAIL",error=type(e).__name__+": "+str(e),traceback=traceback.format_exc())
finally:
 R["elapsed_ns"]=time.monotonic_ns()-start
 R["reader"]=pin(C["reader_source"].encode())
 (H/"READBACK.json").write_text(json.dumps(R,sort_keys=True,indent=2)+"\n")
 print(json.dumps(R,sort_keys=True))
raise SystemExit(0 if R["passed"] else 1)
