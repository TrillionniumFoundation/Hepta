"""One explicit bounded actual developer candidate, not a cold qualification."""
import argparse, concurrent.futures,hashlib,json,os,subprocess,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
def digest(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open("xb") as f:f.write(json.dumps(v,sort_keys=True,indent=2).encode()+b"\n")
def tick_records(x):
 if type(x) is dict:
  if x.get("schema")=="hepta.hia.program-execution.v1":yield x;return
  for v in x.values():yield from tick_records(v)
 elif type(x) is list:
  for v in x:yield from tick_records(v)
def extract(root,archive_path,out):
 index=load(archive_path.parent/"exact-classic-archive-readback.json")["rows"]
 out.mkdir()
 with tarfile.open(archive_path,"r|gz") as archive:
  for member in archive:
   if not member.name.endswith(".worker.json") or "/reference-" not in member.name:continue
   b=archive.extractfile(member).read();assert digest(b)==index[member.name]["sha256"]
   (out/Path(member.name).name).write_bytes(b)
 assert len(list(out.iterdir()))==17
def inside(a):
 sys.path.insert(0,str(a.root))
 from tools.hia_selfhost_references import BUILDERS
 output=a.out
 def worker(family):
  p=output/family;p.mkdir()
  command=[sys.executable,"-I","-S","-B",str(HERE/"verify.py"),"--root",str(a.root),"--family",family,"--out",str(p/"raw.json"),"--candidate"]
  with (p/"stdout.raw").open("xb") as out,(p/"stderr.raw").open("xb") as err:
   result=subprocess.run(command,cwd=p,stdout=out,stderr=err,check=False,env=dict(os.environ))
  write(p/"worker.json",{"command":command,"returncode":result.returncode})
  if result.returncode:raise RuntimeError((family,result.returncode))
  return family
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e:
  for f in e.map(worker,("helper",*BUILDERS)):print(f,flush=True)
def outside(a):
 sys.path.insert(0,str(a.root))
 from tools.hia_selfhost_process_owner import run_owned
 a.out.mkdir()
 extract(a.root,a.archive,a.out/"baseline")
 actual=a.out/"candidate";actual.mkdir()
 command=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--root",str(a.root),"--out",str(actual),"--inside"]
 receipt=run_owned(command,cwd=str(a.out),env={"PATH":"/usr/bin:/bin","HOME":str(a.out),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"},
 stdout_path=a.out/"stdout.raw",stderr_path=a.out/"stderr.raw",receipt_path=a.out/"owner.json",qualification_seconds=180,cleanup_seconds=3)
 if receipt.get("returncode")!=0 or not receipt.get("cleanup",{}).get("complete"):raise RuntimeError(receipt)
 rows=[]
 for p in sorted((a.out/"baseline").iterdir()):
  old=load(p); f=old["family"]; q=actual/f/"raw.json"; new=load(q)["actual_report"]
  assert new["worker_pid"]!=0 and new["source_manifest_sha256"]==old["source_manifest_sha256"],f
  for k in old:
   if k not in ("worker_pid","wall_elapsed_ns"):
    assert old[k]==new[k],(f,k)
  t=list(tick_records(new["reference"]))
  rows.append({"family":f,"original_raw_sha256":digest(p.read_bytes()),"candidate_raw_sha256":digest(q.read_bytes()),"source_manifest_sha256":new["source_manifest_sha256"],"reference_sha256":new["reference_sha256"],"vm_reports":len(t),"vm_ticks":sum(x["steps"] for x in t)})
 assert len(rows)==17 and sum(r["vm_ticks"] for r in rows)==840739
 helper=load(actual/"helper"/"raw.json")
 write(a.out/"qualification.json",{"schema":"explicit-reference-vm-scalar-candidate-differential.v1","status":"PASS_EXACT_FROZEN_REFERENCES_AND_SCALAR_HELPERS","not_cold_admission":True,"not_timing_evidence":True,"original_owner_receipt_sha256":digest((a.out/"owner.json").read_bytes()),"candidate_method_sha256":helper["candidate_method_sha256"],"helper":helper["actual_report"],"reference_rows":rows,"reference_count":len(rows),"total_vm_ticks":sum(r["vm_ticks"] for r in rows)})
 print("PASS",len(rows),sum(r["vm_ticks"] for r in rows),helper["actual_report"],flush=True)
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--archive",type=Path);p.add_argument("--inside",action="store_true");a=p.parse_args();a.root=a.root.resolve();a.out=a.out.resolve();inside(a) if a.inside else outside(a)
