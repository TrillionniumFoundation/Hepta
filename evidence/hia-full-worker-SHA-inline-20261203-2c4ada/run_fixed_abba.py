import hashlib,importlib.util,json,os,pathlib,resource,stat,sys,time,traceback
os.umask(0o077)
root=pathlib.Path("/home/qian-qi/HeptaRuntimeTasks/hia-evaluate-full-sha-inline-20261203-2c4ada-rog-v1")
base=pathlib.Path("/home/qian-qi/HeptaRuntimeTasks/hia-E-bootstrap-mcp-component-20261203-2c4ada-v1")
out=root/"runtime-ABBA-v1";out.mkdir(mode=0o700,exist_ok=False)
plan=json.loads(sys.stdin.read())
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(value):return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
planbytes=canonical(plan);(out/"PLAN.json").write_bytes(planbytes+b"\n")
report={"schema":"hepta.actual-full-Worker-SHA-ABBA-observations.v1","status":"HOLD","plan":plan,"plan_sha256":sha(planbytes+b"\n"),"calls":[],"original_business_key_reused":False,"qualification_claim":False,"automatic_retry":False,"whole_Worker_qualified":False}
began=time.monotonic()
def save():(out/"REPORT.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
def tree(path):
 rows=[]
 if path.exists():
  for p in sorted(path.rglob("*")):
   s=p.lstat()
   if stat.S_ISDIR(s.st_mode):continue
   assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.geteuid() and not s.st_mode&0o022
   raw=p.read_bytes();rows.append({"path":str(p.relative_to(path)),"mode":stat.S_IMODE(s.st_mode),"bytes":len(raw),"sha256":sha(raw)})
 return rows
captured={}
try:
 assert plan["call_order"]==[["empty","A"],["empty","B"],["empty","B"],["empty","A"],["fresh","A"],["fresh","B"],["existing","A"],["existing","B"],["existing","B"],["existing","A"]]
 helper=base/"hia_e_worker_bootstrap_entry_component.py";rawhelper=helper.read_bytes();assert sha(rawhelper)==plan["owner_sha256"]
 spec=importlib.util.spec_from_file_location("ABBA_exact_original_owner",helper);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 def cap(path,digest=None):
  b,row=m.read(path);assert digest is None or sha(b)==digest,(str(path),sha(b));captured[str(path)]=row;return b
 prep_path=root/"runtime-entry-preparation-v1/REPORT.json";prep_raw=cap(prep_path,plan["preparation_report"]["sha256"]);assert len(prep_raw)==plan["preparation_report"]["bytes"]
 prep=json.loads(prep_raw);assert prep["status"]=="PASS" and prep["all_inputs_unchanged"] and prep["original_entry_reproduced_exactly"] and prep["only_entry_section_changed"]==4
 originalraw=cap(base/"mcp-v1/report.json",plan["original_component_report_sha256"]);original=json.loads(originalraw)
 first=sorted(original["original_native_jobs"].values(),key=lambda x:x["record"]["created_unix_ms"])[0]["record"]
 originalstate=pathlib.Path(first["args"][first["args"].index("--state-root")+1]);oldstate_before=tree(originalstate)
 stdin=cap(pathlib.Path(first["remote_job_dir"])/"stdin.bin",plan["request_sha256"]);body=json.loads(stdin)
 assert body["tool"]=="hia_describe" and body["arguments"]=={"section":"manifest"} and len(stdin)==350
 assert sha(canonical({k:v for k,v in body.items()if k!="request_sha256"}))==body["request_sha256"]
 assert body["profile_sha256"]=="ed4b1ca3b622746a4e7cca431ae8a3228d6e3b6b675024b93a29ea2b39d090df"
 report["request"]={"bytes":len(stdin),"sha256":sha(stdin),"semantic_request_digest":body["request_sha256"],"outer_business_key":None}
 states={label:out/("private-state-"+label)for label in("A","B")}
 variants={}
 for label in("A","B"):
  p=prep["products"][label];installation=pathlib.Path(p["installation"]);entry=installation/"hia-agent-worker"
  eraw=cap(entry,plan[label]["entry_sha256"]);assert len(eraw)==plan[label]["entry_bytes"]
  capraw=cap(installation/"evaluate-full-worker-capsule.bin",plan["capsule_sha256"]);profile=cap(installation/"worker.json",plan["profile_sha256"])
  assert prep["capsule"]==m.pin(capraw) and prep["profile"]==m.pin(profile)
  roles,_=m.capsule_parts(capraw);assert len(roles)==168 and len(prep["roles"])==168
  release=installation/"store"/m.PACKAGE
  for row in p["release"]:
   data=cap(release/row["name"],row["sha256"]);assert len(data)==row["bytes"] and stat.S_IMODE((release/row["name"]).lstat().st_mode)==row["mode"]
  assert len(p["release"])==364
  for row,(ordinal,size,digest)in zip(prep["roles"],roles,strict=True):
   assert row["ordinal"]==ordinal and row["bytes"]==size and row["sha256"]==digest.hex()
   data=cap(release/row["name"],row["sha256"]);assert len(data)==size
  assert sum(x["bytes"]for x in prep["roles"])==plan["role_bytes"]==79056748
  args=list(first["args"]);si=args.index("--state-root")+1;pi=args.index("--native-helpers-manifest")+1;args[si]=str(states[label]);args[pi]=str(installation/"worker.json")
  assert all(a==b for i,(a,b)in enumerate(zip(args,first["args"],strict=True))if i not in(si,pi))
  assert not states[label].exists()
  variants[label]=(entry,eraw,args)
 report["roles"]={"count":168,"bytes":79056748,"rows_sha256":sha(canonical(prep["roles"]))}
 report["installation_preflight_inputs"]=captured.copy();report["preparation_elapsed_seconds"]=prep["elapsed_seconds"]
 report["normal_entry_only_section_4_changes"]=True;report["argv_changes_only_state_and_own_profile_paths"]=True
 report["machine"]={"uname":list(os.uname()),"cpuinfo_sha256":sha(pathlib.Path("/proc/cpuinfo").read_bytes()),"cpu_model_lines":[s for s in pathlib.Path("/proc/cpuinfo").read_text().splitlines()if s.startswith("model name")][:1],"loadavg_before":pathlib.Path("/proc/loadavg").read_text().strip()}
 save();positive=[]
 for index,(kind,label)in enumerate(plan["call_order"],1):
  state=states[label];entry,eraw,args=variants[label]
  if kind in("empty","fresh"):assert not state.exists()
  else:assert state.is_dir()
  packet=b"" if kind=="empty" else stdin
  before=resource.getrusage(resource.RUSAGE_CHILDREN)
  stdout,row=m.run_owned(eraw,args,packet,out/("%02d-%s-%s"%(index,kind,label)),wall=120,expected_rc=None if kind=="empty" else 0,installed_path=entry)
  after=resource.getrusage(resource.RUSAGE_CHILDREN)
  item={"ordinal":index,"kind":kind,"variant":label,"call":row,"child_user_seconds":after.ru_utime-before.ru_utime,"child_system_seconds":after.ru_stime-before.ru_stime,"state_file_count":len(tree(state))}
  report["calls"].append(item);save()
  if kind=="empty":
   assert row["returncode"]==4 and not stdout and not state.exists()
   assert row["files"]["stderr"]["bytes"]==35
   assert (out/("%02d-%s-%s"%(index,kind,label))/"stderr.raw").read_bytes()==b"native HIA Worker launcher refused\n"
  else:
   envelope=json.loads(stdout);assert envelope["schema"]=="hia-agent-worker-report-v1" and envelope["complete"] is True and envelope["tool"]=="hia_describe"
   assert all(envelope[k]==body[k]for k in("request_sha256","profile_sha256","catalog_sha256"))
   assert envelope["worker_sha256"]==args[args.index("--expected-worker-sha256")+1]and envelope["backend_sha256"]==args[args.index("--expected-backend-sha256")+1]and envelope["native_helpers_sha256"]==plan["profile_sha256"]
   assert envelope["response"]["status"]=="completed" and envelope["response"]["result"]["catalog_sha256"]==body["catalog_sha256"]
   assert state.stat().st_mode&0o777==0o700;positive.append(stdout)
  print(json.dumps({"phase":"call-complete","ordinal":index,"kind":kind,"variant":label,"work_seconds":row["work_seconds"],"returncode":row["returncode"],"user_seconds":item["child_user_seconds"],"system_seconds":item["child_system_seconds"]},sort_keys=True),flush=True)
 assert len(positive)==6 and all(x==positive[0]for x in positive)
 for path,before in captured.items():assert m.read(pathlib.Path(path))[1]==before,("input drift",path)
 assert tree(originalstate)==oldstate_before and (base/"mcp-v1/report.json").read_bytes()==originalraw
 report["all_inputs_unchanged"]=True;report["original_failed_state_unchanged"]=True;report["six_successful_full_responses_equal"]=m.pin(positive[0]);report["states"]={label:tree(path)for label,path in states.items()}
 summary={}
 for kind in("empty","existing"):
  by={}
  for label in("A","B"):
   rows=[r for r in report["calls"]if r["kind"]==kind and r["variant"]==label];assert len(rows)==2
   by[label]={"work_seconds":[r["call"]["work_seconds"]for r in rows],"mean_work_seconds":sum(r["call"]["work_seconds"]for r in rows)/2,"mean_child_user_seconds":sum(r["child_user_seconds"]for r in rows)/2,"mean_child_system_seconds":sum(r["child_system_seconds"]for r in rows)/2}
  summary[kind]={"variants":by,"candidate_relative_wall_change":by["B"]["mean_work_seconds"]/by["A"]["mean_work_seconds"]-1}
 report["summary"]=summary;report["machine"]["loadavg_after"]=pathlib.Path("/proc/loadavg").read_text().strip();report["status"]="FIXED_COMPONENT_ABBA_PASS"
except BaseException as exc:report["error"]={"type":type(exc).__name__,"message":str(exc),"traceback":traceback.format_exc()}
finally:
 report["elapsed_seconds"]=time.monotonic()-began;save();raw=(out/"REPORT.json").read_bytes()
 print(json.dumps({"status":report["status"],"report":str(out/"REPORT.json"),"bytes":len(raw),"sha256":sha(raw),"error":report.get("error"),"calls":len(report["calls"]),"elapsed_seconds":report["elapsed_seconds"],"summary":report.get("summary")},sort_keys=True),flush=True)
sys.exit(0 if report["status"]=="FIXED_COMPONENT_ABBA_PASS" else 1)
