"""Explicit isolated full static verifier screening. No runtime/native execution."""
import argparse,hashlib,json,os,platform,resource,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from static_catalog_candidate import make_candidate
from full_static_verify import error
ORDER=("A","B","B","A","B","A","A","B")
SCOPES=("compiler","exports")
MANIFEST="d1a38098033f892900e1dee3127d6349ee047450754bbf439e0dfefc8307b585"
PYTHON_SHA="ffa91f4fb142089dcfe1b2b874ce8641ef1a6f55c2505b8a81ca687ed7b8e796"
OWNER_SHA="415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea"
EXPECTED={"compiler":32228,"exports":44125}
def sha(b):return hashlib.sha256(b).hexdigest()
def h(p):return sha(Path(p).read_bytes())
def write(p,x):
 with p.open("x") as f:json.dump(x,f,sort_keys=True,indent=2);f.write("\n")
def read(p):return json.loads(p.read_bytes())
def host():
 cg={}
 for n in ("cpu.max","cpuset.cpus.effective","memory.max","memory.swap.max","pids.max"):
  p=Path("/sys/fs/cgroup")/n;cg[n]=p.read_text().strip() if p.is_file() else None
 cpu=sorted(set(l.split(":",1)[1].strip() for l in Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")))
 return {"boot_id":Path("/proc/sys/kernel/random/boot_id").read_text().strip(),"kernel":platform.release(),"machine":platform.machine(),"cpu_model":cpu,"affinity":sorted(os.sched_getaffinity(0)),"cgroup":cg,"interpreter_sha256":h(Path(sys.executable).resolve()),"interpreter_version":sys.version}
def pins(root):
 return {**{k:h(root/k) for k in ("hepta/hia_opcodes.py","hepta/hia_program.py","hepta/hia_agent_assembly.py","tools/hia_selfhost_contract.py","tools/hia_selfhost_process_owner.py")},
 "candidate":h(HERE/"static_catalog_candidate.py"),"source_correctness_harness":h(HERE/"full_static_verify.py"),"timing_arm":h(Path(__file__)),
 "prereg":h(HERE/"static-timing-prereg.json"),"actual_full_static_qualification":h(HERE/"full-static-actual/qualification.json")}
def corpus(scope):
 q=read(HERE/"full-static-actual/qualification.json");expected={x["name"]:x for x in q["rows"]};inp=HERE/"full-static-inputs";raw=read(inp/"reference-exports.worker.json")["reference"]
 for f,sha256 in q["all_source_inputs_sha256"].items():assert h(inp/f)==sha256
 fixtures=[]
 if scope=="compiler":
  for name in ("original-selfhost","modified-selfhost"):
   fixtures.append((name,(inp/(name+".hepta")).read_bytes(),1))
 else:
  for x in raw["programs"]:fixtures.append(("exports-"+x["name"],x["source"].encode(),len(x["calls"])))
  for x in raw["refusals"]:fixtures.append(("refusal-"+x["name"],x["source"].encode(),1))
  for x in raw["compiler_words"]:fixtures.append(("word-"+x["id"],x["source"].encode(),1))
 out=[]
 for name,source,repetitions in fixtures:
  ev=expected[name];assert sha(source)==ev["source_sha256"]
  accepted=ev["static_original_and_candidate"]["accepted"]
  canonical=(HERE/"full-static-actual/canonical"/(name+".json")).read_bytes() if accepted else None
  if accepted:assert sha(canonical)==ev["static_original_and_candidate"]["canonical_sha256"]
  out.append((name,source,repetitions,ev["static_original_and_candidate"],canonical))
 return out
def snapshot(root):
 sys.path.insert(0,str(root))
 from tools.hia_selfhost_contract import validated_snapshot
 from tools.hia_selfhost_references import digest
 _,manifest=validated_snapshot();assert len(manifest)==5454 and digest(manifest)==MANIFEST
 return manifest
def declare(a):
 fs=os.statvfs(a.prelaunch.parent);assert fs.f_bavail*fs.f_frsize>=1_200_000_000 and fs.f_favail>=100000
 snapshot(a.root);identity=host();p=pins(a.root)
 assert identity["interpreter_sha256"]==PYTHON_SHA and p["tools/hia_selfhost_process_owner.py"]==OWNER_SHA
 fixtures=corpus(a.scope)
 write(a.prelaunch,{"status":"PRELAUNCH_NOT_STARTED","scope":a.scope,"index":a.index,"arm":a.arm,"host":identity,"pins":p,"source_manifest_sha256":MANIFEST,
 "fixture_count":len(fixtures),"expected_local_calls":EXPECTED[a.scope],"utc":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"free_bytes":fs.f_bavail*fs.f_frsize,"free_inodes":fs.f_favail})
def inner(a):
 from hepta import hia_opcodes,hia_program,hia_agent_assembly
 before=snapshot(a.root);identity=host();p=pins(a.root);declaration=read(a.prelaunch)
 assert declaration["host"]==identity and declaration["pins"]==p and declaration["source_manifest_sha256"]==MANIFEST
 assert declaration["scope"]==a.scope and declaration["index"]==a.index and declaration["arm"]==a.arm
 fixtures=corpus(a.scope);original=hia_program.check_instruction;assert original is hia_opcodes.check_instruction
 # Only the isolated full static workload is timed. The candidate plan
 # construction is included in B; both arms have the same source snapshots,
 # canonical quality checks, local-call counters, and exact existing corpus.
 usage0=resource.getrusage(resource.RUSAGE_SELF);started=time.monotonic_ns()
 selected=original if a.arm=="A" else make_candidate(hia_opcodes)
 assert (selected is original)==(a.arm=="A")
 count=0
 def counted(*args):
  nonlocal count
  count+=1;return selected(*args)
 hia_program.check_instruction=counted
 rows=[]
 try:
  for name,source,repetitions,expected,canonical in fixtures:
   c0=count
   try:value=hia_agent_assembly.assemble_program(source)
   except hia_program.HIAProgramRejected as e:
    observed=json.loads(json.dumps(error(e),sort_keys=True))
    assert not expected["accepted"] and observed==expected["error"] and count-c0==expected["static_local_calls"]
    rows.append({"name":name,"accepted":False,"error":observed,"static_calls":count-c0})
    continue
   assert expected["accepted"] and value.canonical_bytes==canonical and value.sha256==expected["Core_sha256"]
   first=count-c0;assert first==expected["first_assembly_local_calls"]
   for _ in range(repetitions):
    previous=count;fresh=hia_program.verify_program(value)
    assert fresh.canonical_bytes==canonical and fresh.structured_bytes==value.structured_bytes and count-previous==expected["fresh_reverify_local_calls"]
   rows.append({"name":name,"accepted":True,"canonical_sha256":sha(canonical),"canonical_bytes":len(canonical),"static_calls":count-c0,"first_assembly_calls":first,"reverify_count":repetitions})
 finally:hia_program.check_instruction=original
 elapsed=time.monotonic_ns()-started;usage1=resource.getrusage(resource.RUSAGE_SELF)
 assert count==EXPECTED[a.scope] and hia_program.check_instruction is original
 assert snapshot(a.root)==before and host()==identity and pins(a.root)==p
 write(a.out/"arm.json",{"status":"COMPLETE_STATIC_ONLY_ARM","scope":a.scope,"arm":a.arm,"index":a.index,"host":identity,"pins":p,"source_manifest_sha256":MANIFEST,"local_calls":count,"rows":rows,"wall_ns":elapsed,"cpu_seconds":(usage1.ru_utime-usage0.ru_utime)+(usage1.ru_stime-usage0.ru_stime),"runtime_execution":False,"native_execution":False,"cold_admission":False})
def outer(a):
 from tools.hia_selfhost_process_owner import run_owned
 d=read(a.prelaunch);assert d["host"]==host() and d["pins"]==pins(a.root)
 assert d["scope"]==a.scope and d["arm"]==a.arm and d["index"]==a.index
 fs=os.statvfs(a.out.parent);assert fs.f_bavail*fs.f_frsize>=1_200_000_000 and fs.f_favail>=100000
 a.out.mkdir()
 cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--root",str(a.root),"--scope",a.scope,"--arm",a.arm,"--index",str(a.index),"--out",str(a.out),"--prelaunch",str(a.prelaunch),"--inside"]
 r=run_owned(cmd,cwd=str(a.out),env={"PATH":"/usr/bin:/bin","HOME":str(a.out),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"},stdout_path=a.out/"stdout.raw",stderr_path=a.out/"stderr.raw",receipt_path=a.out/"owner.json",qualification_seconds=180,cleanup_seconds=3)
 assert r["returncode"]==0 and r["cleanup"]["complete"] and r["cleanup"]["observed_echild"]
 x=read(a.out/"arm.json");assert x["status"]=="COMPLETE_STATIC_ONLY_ARM"
 write(a.out/"terminal.json",{"status":"COMPLETE_STATIC_ONLY_ARM_AND_OWNER","arm_sha256":h(a.out/"arm.json"),"owner_sha256":h(a.out/"owner.json"),"prelaunch_sha256":h(a.prelaunch),"host":host()})
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);p.add_argument("--scope",choices=SCOPES,required=True);p.add_argument("--index",type=int,required=True);p.add_argument("--arm",choices=("A","B"),required=True);p.add_argument("--prelaunch",type=Path,required=True);p.add_argument("--out",type=Path);p.add_argument("--declare",action="store_true");p.add_argument("--inside",action="store_true");a=p.parse_args();a.root=a.root.resolve();a.prelaunch=a.prelaunch.resolve();assert 0<=a.index<8 and a.arm==ORDER[a.index];sys.path.insert(0,str(a.root))
 if a.declare:declare(a)
 else:a.out=a.out.resolve();inner(a) if a.inside else outer(a)
