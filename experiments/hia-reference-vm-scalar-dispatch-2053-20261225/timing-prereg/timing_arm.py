"""Frozen, explicit reference-production arm. No default or cold claim."""
import argparse,hashlib,inspect,json,os,platform,resource,sys,textwrap,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from candidate import source_and_method
RUNTIME_SHA="cca465ef3cad591fe1a41d0f51e7671b5b9417593e032273c0b2cbc87e9c94db"
REF_SHA="ed754e36aef3e7fd72ec7883d63169242be3bbe3b0ab764cf0d0c19f91a7f208"
METHOD_SHA="11a01e5f24150b325c18ebdc724494d203097260a784e1973ea9a1463476f35f"
MANIFEST_SHA="d1a38098033f892900e1dee3127d6349ee047450754bbf439e0dfefc8307b585"
OWNER_SHA="415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea"
PYTHON_SHA="ffa91f4fb142089dcfe1b2b874ce8641ef1a6f55c2505b8a81ca687ed7b8e796"
OLD_COMMAND='''    command = [sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
               "--family", family, "--output", str(output.resolve())]'''
NEW_COMMAND='''    command = [sys.executable, "-I", "-S", "-B", str(_explicit_worker),
               "--root", str(_explicit_root), "--arm", _explicit_arm,
               "--family", family, "--output", str(output.resolve())]'''
PROFILES=("classic","keyword-modules-v1")
ORDER=("A","B","B","A","B","A","A","B")
def sha(b):return hashlib.sha256(b).hexdigest()
def hashfile(p):return sha(Path(p).read_bytes())
def wire(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def write(p,x):
 with p.open("xb") as f:f.write(wire(x)+b"\n")
def host():
 cg={}
 for n in ("cpu.max","cpuset.cpus.effective","memory.max","memory.swap.max","pids.max"):
  p=Path("/sys/fs/cgroup")/n
  cg[n]=p.read_text().strip() if p.is_file() else None
 cpu=[l.split(":",1)[1].strip() for l in Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")]
 return {"boot_id":Path("/proc/sys/kernel/random/boot_id").read_text().strip(),"kernel":platform.release(),
  "machine":platform.machine(),"cpu_model":sorted(set(cpu)),"affinity":sorted(os.sched_getaffinity(0)),
  "cgroup":cg,"interpreter_sha256":hashfile(Path(sys.executable).resolve()),"interpreter_version":sys.version}
def pins(root):
 return {"source_runtime_sha256":hashfile(root/"hepta/hia_program_runtime.py"),"source_references_sha256":hashfile(root/"tools/hia_selfhost_references.py"),
   "source_owner_sha256":hashfile(root/"tools/hia_selfhost_process_owner.py"),"candidate_author_sha256":hashfile(HERE/"candidate.py"),"timing_arm_sha256":hashfile(Path(__file__))}
def imports(root):
 sys.path.insert(0,str(root))
 from hepta import hia_program_runtime as runtime
 from tools import hia_selfhost_references as ref
 assert hashfile(runtime.__file__)==RUNTIME_SHA and hashfile(ref.__file__)==REF_SHA
 source,_=source_and_method(runtime);assert sha(source.encode())==METHOD_SHA
 return runtime,ref,source
def child(a,rest):
 runtime,ref,source=imports(a.root)
 if a.arm=="B":
  local={};exec(compile(source,"<explicit-reference-vm-scalar-candidate>","exec"),vars(runtime),local)
  runtime._Machine.operation=local["operation"]
  assert runtime._Machine.operation.__globals__ is vars(runtime)
 sys.argv=[str(Path(ref.__file__)),*rest]
 ref.main()
def usage():
 r=resource.getrusage(resource.RUSAGE_SELF);c=resource.getrusage(resource.RUSAGE_CHILDREN)
 return [r.ru_utime,r.ru_stime,c.ru_utime,c.ru_stime]
def ticks(x):
 if type(x) is dict:
  if x.get("schema")=="hepta.hia.program-execution.v1":yield x;return
  for v in x.values():yield from ticks(v)
 elif type(x) is list:
  for v in x:yield from ticks(v)
def inner(a):
 _,refs,_=imports(a.root)
 from tools.hia_selfhost_contract import validated_snapshot
 from tools.qualify_hia_selfhost import PHASE_REFERENCE_FILES,QUALIFICATION_WORKERS
 original=textwrap.dedent(inspect.getsource(refs._run));assert original.count(OLD_COMMAND)==1
 transformed=original.replace(OLD_COMMAND,NEW_COMMAND,1)
 scope=dict(vars(refs));scope.update(_explicit_worker=Path(__file__).resolve(),_explicit_root=a.root,_explicit_arm=a.arm)
 exec(compile(transformed,"<explicit-fresh-reference-worker-command>","exec"),scope)
 refs._run=scope["_run"]
 before_host=host();before_pins=pins(a.root)
 declaration=json.loads(a.prelaunch.read_bytes())
 assert declaration["host"]==before_host and declaration["pins"]==before_pins
 assert declaration["profile"]==a.profile and declaration["arm"]==a.arm and declaration["index"]==a.index
 # The original qualification captures this complete validated snapshot
 # before starting the qualification body. Keep it and separately measure.
 snapshot_started=time.monotonic_ns();_,before=validated_snapshot();snapshot_ns=time.monotonic_ns()-snapshot_started
 assert len(before)==5454 and refs.digest(before)==MANIFEST_SHA==declaration["source_manifest_sha256"]
 assert before_host["interpreter_sha256"]==PYTHON_SHA and before_pins["source_owner_sha256"]==OWNER_SHA
 assert declaration["prereg_sha256"]==hashfile(HERE/"timing-prereg.json")
 u0=usage();started=time.monotonic_ns()
 directory=a.out/"references";directory.mkdir(mode=0o700)
 references,receipts=refs.build_references(directory,before,PHASE_REFERENCE_FILES,QUALIFICATION_WORKERS,profile=a.profile)
 elapsed=time.monotonic_ns()-started;u1=usage()
 # All integrity readback below is separate from measured original reference build.
 after_host=host();after_pins=pins(a.root);assert before_host==after_host and before_pins==after_pins
 rows={}
 for family,result in references.items():
  p=directory/("reference-"+family+".worker.json");raw=p.read_bytes();envelope=json.loads(raw)
  actual=refs.validate_envelope(envelope,family,refs.digest(before),a.profile);assert actual==result
  r=next(r for r in receipts if r["family"]==family);assert sha(raw)==r["report_sha256"] and r["worker_pid"]==envelope["worker_pid"]
  report_ticks=list(ticks(actual))
  rows[family]={"reference_sha256":refs.digest(actual),"worker_raw_sha256":sha(raw),"vm_reports":len(report_ticks),"vm_ticks":sum(t["steps"] for t in report_ticks)}
 assert set(rows)==set(refs.BUILDERS)
 if a.profile=="classic":
  expected=json.loads((HERE/"actual/qualification.json").read_bytes())
  exact={r["family"]:(r["reference_sha256"],r["vm_reports"],r["vm_ticks"]) for r in expected["reference_rows"]}
  assert {k:(v["reference_sha256"],v["vm_reports"],v["vm_ticks"]) for k,v in rows.items()}==exact
 else:
  # Only names are authored through a distinct keyword-modules profile.
  # All other actual payloads must already match the exact classic oracle.
  expected=json.loads((HERE/"actual/qualification.json").read_bytes())
  exact={r["family"]:(r["reference_sha256"],r["vm_reports"],r["vm_ticks"]) for r in expected["reference_rows"] if r["family"]!="names"}
  assert {k:(v["reference_sha256"],v["vm_reports"],v["vm_ticks"]) for k,v in rows.items() if k!="names"}==exact
 write(a.out/"arm.json",{"status":"COMPLETE_EXPLICIT_REFERENCE_ARM","profile":a.profile,"index":a.index,"arm":a.arm,
  "host":before_host,"pins":before_pins,"source_manifest_sha256":refs.digest(before),"candidate_method_sha256":METHOD_SHA,
  "worker_command_transform_sha256":sha(transformed.encode()),"original_before_snapshot_ns":snapshot_ns,
  "build_references_wall_ns":elapsed,"cpu_seconds_components":[b-a for a,b in zip(u0,u1)],
  "payload_rows":rows,"source_manifest":before,"original_worker_receipts":receipts,
  "qualification_not_cold_admission":True,"max_workers":QUALIFICATION_WORKERS})
def outside(a):
 from tools.hia_selfhost_process_owner import run_owned
 declaration=json.loads(a.prelaunch.read_bytes())
 assert declaration["host"]==host() and declaration["pins"]==pins(a.root)
 assert declaration["profile"]==a.profile and declaration["arm"]==a.arm and declaration["index"]==a.index
 assert declaration["source_manifest_sha256"]==MANIFEST_SHA and declaration["prereg_sha256"]==hashfile(HERE/"timing-prereg.json")
 assert declaration["host"]["interpreter_sha256"]==PYTHON_SHA and declaration["pins"]["source_owner_sha256"]==OWNER_SHA
 fs=os.statvfs(a.out.parent);assert fs.f_bavail*fs.f_frsize>=1_200_000_000 and fs.f_favail>=100000
 a.out.mkdir()
 cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--root",str(a.root),"--profile",a.profile,"--index",str(a.index),"--arm",a.arm,"--out",str(a.out),"--prelaunch",str(a.prelaunch),"--inside"]
 receipt=run_owned(cmd,cwd=str(a.out),env={"PATH":"/usr/bin:/bin","HOME":str(a.out),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"},stdout_path=a.out/"stdout.raw",stderr_path=a.out/"stderr.raw",receipt_path=a.out/"owner.json",qualification_seconds=180,cleanup_seconds=3)
 if receipt.get("returncode")!=0 or not receipt.get("cleanup",{}).get("complete") or not receipt["cleanup"].get("observed_echild"):
  raise RuntimeError(receipt)
 terminal=json.loads((a.out/"arm.json").read_bytes())
 assert terminal["status"]=="COMPLETE_EXPLICIT_REFERENCE_ARM"
 write(a.out/"terminal.json",{"status":"COMPLETE_EXPLICIT_REFERENCE_ARM_AND_OWNER","arm_sha256":hashfile(a.out/"arm.json"),"owner_sha256":hashfile(a.out/"owner.json"),"prelaunch_sha256":hashfile(a.prelaunch),"host":host(),"not_cold_admission":True})
 print("TERMINAL",a.profile,a.index,a.arm,flush=True)
def declare(a):
 fs=os.statvfs(a.prelaunch.parent);free=fs.f_bavail*fs.f_frsize
 assert free>=1_200_000_000 and fs.f_favail>=100000
 _,refs,_=imports(a.root)
 from tools.hia_selfhost_contract import validated_snapshot
 _,manifest=validated_snapshot()
 assert len(manifest)==5454 and refs.digest(manifest)==MANIFEST_SHA
 assert host()["interpreter_sha256"]==PYTHON_SHA and pins(a.root)["source_owner_sha256"]==OWNER_SHA
 write(a.prelaunch,{"status":"PRELAUNCH_DECLARATION_NOT_STARTED","profile":a.profile,"index":a.index,"arm":a.arm,"host":host(),"pins":pins(a.root),"source_manifest_sha256":refs.digest(manifest),"candidate_method_sha256":METHOD_SHA,"prereg_sha256":hashfile(HERE/"timing-prereg.json"),"utc":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"owner_qualification_seconds":180,"owner_cleanup_seconds":3,"max_workers":2,"preflight_free_bytes":free,"preflight_free_inodes":fs.f_favail})
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--root",required=True,type=Path);p.add_argument("--arm",required=True,choices=("A","B"));p.add_argument("--profile",choices=PROFILES);p.add_argument("--index",type=int);p.add_argument("--out",type=Path);p.add_argument("--prelaunch",type=Path);p.add_argument("--inside",action="store_true");p.add_argument("--declare",action="store_true")
 a,rest=p.parse_known_args();a.root=a.root.resolve()
 if "--family" in rest:
  # Preserve original worker CLI exact profile option and path.
  if a.profile is not None:rest.extend(("--profile",a.profile))
  child(a,rest)
 else:
  assert not rest and a.profile in PROFILES and type(a.index) is int and 0<=a.index<8 and a.arm==ORDER[a.index]
  a.prelaunch=a.prelaunch.resolve()
  if a.declare:declare(a)
  else:
   a.out=a.out.resolve();sys.path.insert(0,str(a.root));inner(a) if a.inside else outside(a)
