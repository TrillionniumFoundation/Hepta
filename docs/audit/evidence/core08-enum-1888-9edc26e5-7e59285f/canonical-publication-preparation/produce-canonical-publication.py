from pathlib import Path
import hashlib,json,os,subprocess,sys,time,traceback
base=Path("/home/qq/hia-audit-38b4-20261213/core08-enum-native-closed-1888-38b4")
root=base/"Hepta";out=base/"normal-publication-v1";portable=base/"normal-publication-portable-v1"
head="9edc26e5e1af676d639a956b95bd8268ebc9b9cd";tree="dee16ef13ffdb1a562b9fa420e8bd8b6c869004d"
initial=Path("/home/qq/hia-validation-37818-9ddbb011d/native-qualification-r1/original-roots/original-roots.json")
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def enc(x):return (json.dumps(x,sort_keys=True,indent=2)+"\n").encode()
def git(*args):return subprocess.check_output(["/usr/bin/git","-C",str(root),*args],text=True).strip()
def read(path):return json.loads(path.read_bytes())
assert git("rev-parse","HEAD")==head and git("rev-parse","HEAD^{tree}")==tree and not git("status","--porcelain","--untracked-files=all")
assert not out.exists() and not portable.exists()
assert pin(initial.read_bytes())=={"bytes":2059,"sha256":"be2029ae3dc8301a852db910ba4ef02b0424951941fc6f2a8464c4ecb321258e"}
initial_rows=read(initial)["bootstrap"]
for row in initial_rows:
 assert pin(Path(row["path"]).read_bytes())=={k:row[k] for k in ("bytes","sha256")}
before={n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in sorted(git("ls-files").splitlines())}
assert len(before)==10992 and pin(enc(before))=={"bytes":1391103,"sha256":"289c3076bd2a322763d90fba093c7c86abed154df48b5f758691d631fdb2a581"}
cold_path=base/"native-cold-storage-v1/cold/final-cold.json";cold_raw=cold_path.read_bytes()
assert pin(cold_raw)=={"bytes":260435,"sha256":"c7498be0d5ae2244a675da80796b9e8a112578b64ff1f236b1b041e9e02f77de"}
cold=read(cold_path);assert len(cold["source_manifest"])==1888 and all(before[n]==d for n,d in cold["source_manifest"].items())
out.mkdir(mode=0o700);cache=out/"observer-empty-python-cache";cache.mkdir(mode=0o700)
tmp=out/"tmp";tmp.mkdir(mode=0o700)
sys.dont_write_bytecode=True;sys.pycache_prefix=str(cache);sys.path.insert(0,str(root))
from tools.build_hia_native_distribution import _cleanup_process_group,_wait_process_group
os.sched_setaffinity(0,{28,29,30})
env={"PATH":"/usr/bin:/bin","LC_ALL":"C.UTF-8","PYTHONDONTWRITEBYTECODE":"1","GIT_OPTIONAL_LOCKS":"0","TMPDIR":str(tmp)}
report={"schema":"hepta.audit.enum-1888-canonical-native-publication.v1","passed":False,"source":str(root),"head":head,"tree":tree,"source_files":len(before),"source_before":pin(enc(before)),"source_after":None,"initial_seven_root_receipt":pin(initial.read_bytes()),"previous_exact_cold":{"path":str(cold_path),**pin(cold_raw)},"new_cold_executed":False,"canonical_reports_newly_produced":True,"prior_report_paths_rewritten":False,"previous_noncanonical_reports_relabelled":False,"original_stage_outer_seconds":1800,"native_budget_override":False,"native_component_construction_scope_only":True,"whole_language_qualified":False,"whole_native_delivery_qualified":False,"installed_worker_qualified":False,"default_public_both_profiles_qualified":False,"production_activated":False,"stages":[]}
def save():
 p=out/"OWNER.pending.json";p.write_bytes(enc(report));p.replace(out/"OWNER.json")
def source_check():
 actual={n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in before}
 assert actual==before and git("rev-parse","HEAD")==head and git("rev-parse","HEAD^{tree}")==tree and not git("status","--porcelain","--untracked-files=all")
 assert cold_path.read_bytes()==cold_raw and pin(initial.read_bytes())==report["initial_seven_root_receipt"]
 return actual
def invoke_module(module,arguments,isolated=False):
 if isolated:
  code="import sys,runpy;sys.path.insert(0,"+repr(str(root))+");sys.argv=["+repr(module)+"]+"+repr([str(x) for x in arguments])+";runpy.run_module("+repr(module)+",run_name='__main__')"
  return ["/usr/bin/python3","-I","-B","-c",code]
 return ["/usr/bin/python3","-B","-m",module,*map(str,arguments)]
def stage(label,argv,receipt,check):
 row={"label":label,"argv":argv,"passed":False,"terminal":False,"native_budget_override":False,"outer_development_observer_seconds":1800}
 report["stages"].append(row);save();print("CANONICAL_PUBLICATION_BEGIN",label,flush=True)
 started=time.monotonic_ns();child=None;terminal=False
 try:
  with (out/(label+".stdout")).open("xb") as so,(out/(label+".stderr")).open("xb") as se:
   child=subprocess.Popen(argv,cwd=root,env=env,stdout=so,stderr=se,start_new_session=True)
   row["pid"]=child.pid;save()
   _wait_process_group(child,argv,started+1800_000_000_000,1800);terminal=True
 except BaseException:
  row["error"]=traceback.format_exc()
  if child is not None and not terminal:terminal=_cleanup_process_group(child,row)
  raise
 finally:
  row.update(returncode=None if child is None else child.returncode,terminal=terminal and child is not None and child.returncode is not None,process_group_terminal=terminal,elapsed_ns=time.monotonic_ns()-started)
  if row["terminal"]:
   for stream in ("stdout","stderr"):row[stream]=pin((out/(label+"."+stream)).read_bytes())
  save()
 assert row["returncode"]==0 and row["terminal"] is True
 raw=receipt.read_bytes();q=json.loads(raw);row["receipt"]={"path":str(receipt),**pin(raw)}
 assert q.get("passed") is True
 check(q);source_check();row["passed"]=True;save();print("CANONICAL_PUBLICATION_PASS",label,row["elapsed_ns"],flush=True)
 return q
save();(out/"SOURCE_BEFORE.json").write_bytes(enc(before));started=time.monotonic_ns()
try:
 seeds=stage("preseed",invoke_module("tools.hia_native_cold_preseed",["--source",root,"--output",out/"preseed","--root-receipt",initial]),out/"preseed/report.json",lambda q: (q["source"]==str(root) and len(q["invocations"])==61 and len(q["sources"])==16) or (_ for _ in ()).throw(AssertionError("preseed scope")))
 prep=stage("preparation",invoke_module("tools.hia_enum_workspace_native_profile",["--source",root,"--base",head,"--preseed",out/"preseed","--output",out/"preparation","--native-source-profile","native-enum-workspace-1888-stage37-v1"]),out/"preparation/report.json",lambda q: (q["source_count"]==1888 and q["changed_sources"]==[] and q["changed_development_artifacts"]==[]) or (_ for _ in ()).throw(AssertionError("preparation scope")))
 built=stage("build",invoke_module("tools.hia_native_cold_construct",["--source",root,"--head",head,"--preparation",out/"preparation","--preseed",out/"preseed","--output",out/"build"]),out/"build/qualification.json",lambda q: (q["source_count"]==1888 and len(q["stages"])==7 and q["source_head"]==head) or (_ for _ in ()).throw(AssertionError("construction scope")))
 module="tools.hia_enum_workspace_native_profile"
 exported=stage("export",invoke_module(module,["--export","--source",root,"--preseed",out/"preseed","--preparation",out/"preparation","--build",out/"build","--output",out/"bootstrap","--expected-head",head,"--expected-tree",tree,"--preseed-sha256",pin((out/"preseed/report.json").read_bytes())["sha256"],"--preparation-sha256",pin((out/"preparation/report.json").read_bytes())["sha256"],"--build-sha256",pin((out/"build/qualification.json").read_bytes())["sha256"],"--source-profile","native-enum-workspace-1888-stage37-v1"],True),out/"bootstrap.export.json",lambda q: (q["source_count"]==1888 and len(q["executables"])==8 and q["native_executed_by_observer"] is False) or (_ for _ in ()).throw(AssertionError("export scope")))
 author=stage("authoring",["/usr/bin/python3","-I","-B",str(root/"tools/author_hia_scalar_workspace_distribution_frontend.py"),"--source",str(root),"--expected-head",head,"--expected-tree",tree,"--output",str(out/"authoring")],out/"authoring/report.json",lambda q: (q["normal_source_imports"] is True and q["native_executed"] is False and len(q["outputs"])==5 and all(x["checked_in_bytes_equal"] for x in q["outputs"].values())) or (_ for _ in ()).throw(AssertionError("authoring scope")))
 frontend=stage("frontend",["/usr/bin/python3","-I","-B",str(root/"tools/construct_hia_native_distribution_frontend.py"),"--source",str(root),"--bootstrap",str(out/"bootstrap/bin"),"--bootstrap-manifest",str(out/"bootstrap/manifest.json"),"--bootstrap-manifest-sha256",pin((out/"bootstrap/manifest.json").read_bytes())["sha256"],"--initial-root-receipt",str(initial),"--initial-root-receipt-sha256",pin(initial.read_bytes())["sha256"],"--expected-head",head,"--expected-tree",tree,"--authoring-report",str(out/"authoring/report.json"),"--authoring-report-sha256",pin((out/"authoring/report.json").read_bytes())["sha256"],"--output",str(out/"frontend")],out/"frontend/qualification.json",lambda q: (q["independent_rebuilds"]==2 and q["complete_product_bytes_equal"] is True and q["native_component_construction_passed"] is True and q["source_and_inputs_unchanged"] is True) or (_ for _ in ()).throw(AssertionError("frontend scope")))
 report_paths={"preseed":"preseed/report.json","preparation":"preparation/report.json","authoring":"authoring/report.json","build":"build/qualification.json","export":"bootstrap.export.json","frontend":"frontend/qualification.json"}
 args=["--bind","--source",root,"--derivation",out,"--output",portable,"--expected-head",head,"--expected-tree",tree,"--source-profile","native-enum-workspace-1888-stage37-v1"]
 for name,path in report_paths.items():args.extend(["--"+name+"-sha256",pin((out/path).read_bytes())["sha256"]])
 binding=stage("binding",invoke_module(module,args,True),out/"enum-workspace-publication-binding.json",lambda q: (q["native_product_count"]==10 and q["complete_publication_member_count"]==13 and q["actual_original_readers_replayed"] is True and q["source_and_inputs_unchanged"] is True) or (_ for _ in ()).throw(AssertionError("binding scope")))
 report.update(passed=True,portable_projection=binding["portable_projection"],portable_files=binding["portable_files"],published_members=13,native_product_count=10,exact_original_report_paths=True,report_pins={name:pin((out/path).read_bytes()) for name,path in report_paths.items()})
except BaseException:
 report["error"]=traceback.format_exc();print(report["error"],flush=True)
finally:
 after={n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in before};(out/"SOURCE_AFTER.json").write_bytes(enc(after))
 report["source_after"]=pin(enc(after));report["all_source_unchanged"]=after==before
 report["git_clean"]=git("status","--porcelain","--untracked-files=all")==""
 report["prior_cold_bytes_unchanged"]=cold_path.read_bytes()==cold_raw
 report["empty_observer_cache_unchanged"]=not any(cache.iterdir())
 report["elapsed_ns"]=time.monotonic_ns()-started
 report["passed"]=report["passed"] and report["all_source_unchanged"] and report["git_clean"] and report["prior_cold_bytes_unchanged"] and report["empty_observer_cache_unchanged"]
 save();print(json.dumps({k:v for k,v in report.items() if k not in ("stages","portable_files","report_pins")},sort_keys=True),flush=True)
raise SystemExit(0 if report["passed"] else 1)
