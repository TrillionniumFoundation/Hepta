import hashlib, importlib.metadata, json, os, pathlib, re, stat, subprocess, sys, time
p=json.load(sys.stdin);base=pathlib.Path(p["base"]);source=base/"Hepta";out=base/p["output"]
out.mkdir(exist_ok=False);tmp=out/"tmp";tmp.mkdir()
for name in ("object-evidence", "agent-evidence"):
 (out/name).mkdir()
if p.get("cpu") is not None:
 allowed=os.sched_getaffinity(0)
 if p["cpu"] not in allowed:raise RuntimeError("declared CPU unavailable")
 os.sched_setaffinity(0,{p["cpu"]})
def save(name,value):
 data=(json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
 (out/name).write_bytes(data);return {"path":str(out/name),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
def ref(path):
 data=path.read_bytes();return {"path":str(path),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
def git(*args):return subprocess.check_output(["/usr/bin/git",*args],cwd=source)
def inventory():
 result={};rows=[]
 for item in git("ls-tree","-rz","HEAD").split(b"\0"):
  if not item:continue
  meta,name=item.split(b"\t",1);mode,kind,blob=meta.split();path=name.decode();f=source/path;s=f.lstat()
  if kind!=b"blob" or mode not in (b"100644",b"100755") or not stat.S_ISREG(s.st_mode):raise RuntimeError("source type "+path)
  data=f.read_bytes()
  if hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()!=blob.decode():raise RuntimeError("source bytes "+path)
  if bool(s.st_mode&0o111)!=(mode==b"100755"):raise RuntimeError("source mode "+path)
  result[path]=hashlib.sha256(data).hexdigest();rows.append({"path":path,"mode":mode.decode(),"git_blob":blob.decode(),"sha256":result[path],"bytes":len(data)})
 if len(result)!=3303:raise RuntimeError("source count")
 return result,rows
start=time.monotonic_ns();stages=[];failed=None;before=None
try:
 head=git("rev-parse","HEAD").decode().strip();tree=git("rev-parse","HEAD^{tree}").decode().strip()
 if (head,tree)!=("13763b49c70d11d3f429a873a24e0a66ecad598c","32797c4a0a70ffaa738eb9eee931779970217e43"):raise RuntimeError("frozen source mismatch")
 if git("status","--porcelain=v1","--untracked-files=all").strip():raise RuntimeError("source dirty before")
 before,inventory_rows=inventory();before_ref=save("SOURCE_BEFORE.json",before);save("SOURCE_FILES.json",inventory_rows)
 env=dict(os.environ);env.update(TMPDIR=str(tmp),PYTHONDONTWRITEBYTECODE="1",
 HEPTA_HIA_ARM64_VALIDATION_EVIDENCE=str(out/"object-evidence"),
 HEPTA_HIA_ARM64_AGENT_PROOF_EVIDENCE=str(out/"agent-evidence"))
 environment={"python":p["python"],"uid":os.getuid(),"platform":sys.platform,
 "cpu_affinity":sorted(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else None,
 "new_env":{k:env[k] for k in ("TMPDIR","PYTHONDONTWRITEBYTECODE","HEPTA_HIA_ARM64_VALIDATION_EVIDENCE","HEPTA_HIA_ARM64_AGENT_PROOF_EVIDENCE")},
 "inherited_operator_selector_names":[k for k in os.environ if k.startswith("HEPTA_HIA_") and (k.endswith("_MANIFEST") or k.endswith("_PROFILE"))]}
 save("ENVIRONMENT.json",environment);save("REQUEST.json",p)
 for label,module,expected in p["modules"]:
  argv=[p["python"],"-B","tools/run_hia_unittest_gate.py",module];t=time.monotonic_ns()
  completed=subprocess.run(argv,cwd=source,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=300)
  (out/(label+".stdout")).write_bytes(completed.stdout);(out/(label+".stderr")).write_bytes(completed.stderr)
  stderr=completed.stderr.decode("utf-8","replace");counts=re.findall(r"Ran (\\d+) tests? in ([0-9.]+)s",stderr)
  # The exact unittest summary is checked independently of process returncode.
  counts=re.findall(r"Ran (\d+) tests? in ([0-9.]+)s",stderr)
  count=int(counts[-1][0]) if counts else None
  row={"label":label,"argv":argv,"returncode":completed.returncode,"tests":count,"expected_tests":expected,
       "elapsed_ns":time.monotonic_ns()-t,"unittest_seconds":float(counts[-1][1]) if counts else None,
       "stdout":ref(out/(label+".stdout")),"stderr":ref(out/(label+".stderr")),
       "strict_original_gate":True,"passed":completed.returncode==0 and count==expected and "\nOK\n" in stderr}
  stages.append(row);save("STAGES.json",stages)
  if not row["passed"]:raise RuntimeError(label+" original gate failed")
except BaseException as e:
 failed=repr(e)
finally:
 try:
  after,_=inventory();after_ref=save("SOURCE_AFTER.json",after);clean=not git("status","--porcelain=v1","--untracked-files=all").strip()
 except BaseException as e:
  after=None;after_ref=None;clean=False;failed=failed or repr(e)
 result={"schema":"hepta.audit.main-arm-platform-controls.v1","passed":failed is None and before==after and clean,
 "head":git("rev-parse","HEAD").decode().strip(),"tree":git("rev-parse","HEAD^{tree}").decode().strip(),
 "source_files":len(before) if before else None,"source_before":ref(out/"SOURCE_BEFORE.json") if before else None,
 "source_after":after_ref,"all_source_unchanged":before is not None and before==after,"git_clean":clean,
 "stages":stages,"error":failed,"elapsed_ns":time.monotonic_ns()-start,"native_target_instructions_executed":False,
 "new_cold_run":False,"old_qualification_transferred":False,"original_proof_max_ms":15000,"original_cleanup_seconds":3,
 "actual_positive_capture_not_mocked":True,"windows_execution_qualified":False}
 save("RESULT.json",result);print(json.dumps(result,sort_keys=True),flush=True)
raise SystemExit(0 if result["passed"] else 1)
