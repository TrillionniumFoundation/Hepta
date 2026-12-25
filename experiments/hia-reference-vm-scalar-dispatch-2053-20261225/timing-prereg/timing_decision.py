"""Frozen independent same-host paired decision; never pool missing attempts."""
import argparse,hashlib,json,math
from pathlib import Path
ORDER=("A","B","B","A","B","A","A","B")
PROFILES=("classic","keyword-modules-v1")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def rows(a):
 result={}
 for name,row in a["payload_rows"].items():result[name]={k:v for k,v in row.items() if k!="worker_raw_sha256"}
 return result
def terminal(p,profile,index):
 if not (p/"terminal.json").is_file():return None
 t=load(p/"terminal.json"); a=load(p/"arm.json"); o=load(p/"owner.json")
 assert t["status"]=="COMPLETE_EXPLICIT_REFERENCE_ARM_AND_OWNER" and t["arm_sha256"]==sha(p/"arm.json") and t["owner_sha256"]==sha(p/"owner.json")
 assert o["status"]=="OWNED_PROCESS_COMPLETED" and o["returncode"]==0 and o["cleanup"]["complete"] and o["cleanup"]["observed_echild"]
 assert a["profile"]==profile and a["index"]==index and a["arm"]==ORDER[index] and a["max_workers"]==2 and len(a["payload_rows"])==17
 assert a["host"]==t["host"]
 assert a["source_manifest_sha256"]=="d1a38098033f892900e1dee3127d6349ee047450754bbf439e0dfefc8307b585"
 assert len(a["source_manifest"])==5454
 for family,r in a["payload_rows"].items():
  raw=p/"references"/("reference-"+family+".worker.json")
  assert sha(raw)==r["worker_raw_sha256"]
 return a
def compare(pa,pb,a,b):
 if a["host"]!=b["host"]:
  return {"status":"INCONCLUSIVE_HOST_TRANSITION_NO_RETRY"}
 assert a["pins"]==b["pins"] and a["source_manifest"]==b["source_manifest"] and a["candidate_method_sha256"]==b["candidate_method_sha256"]
 assert rows(a)==rows(b)
 for family in a["payload_rows"]:
  p=pa/"references"/("reference-"+family+".worker.json");q=pb/"references"/("reference-"+family+".worker.json")
  x=load(p);y=load(q)
  assert {k:v for k,v in x.items() if k not in ("worker_pid","wall_elapsed_ns")}=={k:v for k,v in y.items() if k not in ("worker_pid","wall_elapsed_ns")}
 aw=a["build_references_wall_ns"]/1e9;bw=b["build_references_wall_ns"]/1e9
 ac=sum(a["cpu_seconds_components"]);bc=sum(b["cpu_seconds_components"])
 assert all(math.isfinite(v) and v>0 for v in (aw,bw,ac,bc))
 return {"status":"COMPLETE_EXACT_PAIRED_COMPARISON","A_index":a["index"],"B_index":b["index"],"wall_savings_seconds":aw-bw,"wall_ratio":bw/aw,"cpu_ratio":bc/ac,
  "same_actual_host":a["host"],"all_reference_payloads_source_ticks_exact":True}
def decision(root):
 profiles={}
 for profile in PROFILES:
  pairs=[]
  for i in (0,2,4,6):
   p=root/profile/f"arm-{i:02d}";q=root/profile/f"arm-{i+1:02d}"
   a=terminal(p,profile,i);b=terminal(q,profile,i+1)
   if a is None or b is None:pairs.append({"status":"INCONCLUSIVE_MISSING_ORIGINAL_TERMINAL_NO_RETRY","first_index":i});continue
   if a["arm"]=="B":p,q,a,b=q,p,b,a
   pairs.append(compare(p,q,a,b))
  complete=[p for p in pairs if p["status"]=="COMPLETE_EXACT_PAIRED_COMPARISON"]
  wrong=any(p["wall_savings_seconds"]<2 for p in complete)
  if len(complete)==4:
   wall=math.exp(sum(math.log(p["wall_ratio"]) for p in complete)/4)
   cpu=math.exp(sum(math.log(p["cpu_ratio"]) for p in complete)/4)
   result="PASS" if not wrong and wall<=.95 and cpu<=.95 else "FAIL"
  else:
   wall=cpu=None;result="FAIL_ALREADY_CONJUNCTION_IMPOSSIBLE" if wrong else "INCONCLUSIVE"
  profiles[profile]={"status":result,"pairs":pairs,"geometric_wall_ratio":wall,"geometric_cpu_ratio":cpu}
 statuses=[p["status"] for p in profiles.values()]
 return {"status":"BOTH_PROFILE_THRESHOLDS_PASS_SCOPE_ONLY" if statuses==["PASS","PASS"] else "NO_ADOPTION",
    "separate_profiles_no_pooling":True,"profiles":profiles,"complete_cold_admission_claimed":False}
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--root",required=True,type=Path);p.add_argument("--output",required=True,type=Path);a=p.parse_args()
 with a.output.open("x") as f:json.dump(decision(a.root),f,sort_keys=True,indent=2);f.write("\n")
