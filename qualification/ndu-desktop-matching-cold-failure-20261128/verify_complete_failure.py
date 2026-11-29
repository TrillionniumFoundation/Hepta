from pathlib import Path
import hashlib,json,tarfile,subprocess,io,stat,time
import argparse
parser=argparse.ArgumentParser(description="Verify complete failed cold-chain originals without running any product.")
parser.add_argument("--evidence",type=Path,required=True)
parser.add_argument("--repository",type=Path,required=True)
parser.add_argument("--output",type=Path,required=True)
args=parser.parse_args()
E=args.evidence.resolve();repo=args.repository.resolve();O=args.output.resolve()
O.mkdir(mode=0o700,parents=True,exist_ok=False)
part_raw=(E/"parts.json").read_bytes()
assert hashlib.sha256(part_raw).hexdigest()=='26c32901b37486c0fd6422bb26397968f3ecbcb7dcf7c63af05b87e4ef46fa1f'
part_doc=json.loads(part_raw)
with(O/"complete-desktop-matching-chain-failure.tar.gz").open("xb")as assembled:
 for part in part_doc["parts"]:
  assert Path(part["name"]).name==part["name"]
  data=(E/part["name"]).read_bytes()
  assert len(data)==part["bytes"]and hashlib.sha256(data).hexdigest()==part["sha256"]
  assembled.write(data)
index_raw=(E/"original-index.json").read_bytes()
assert hashlib.sha256(index_raw).hexdigest()=="15f1420a2df535608c787fa3d67666ef9a41b5796d211c3fe50506bd076a2b7a"
(O/"index.json").write_bytes(index_raw)
index=json.loads((O/"index.json").read_bytes())
assert index["custody_status"]=="PASS"and index["product_status"]=="FAIL_NATIVE_180_SECOND_COLD_DEADLINE"
assert index["git_base"]=="e671746ad7b0c8c40532bb2bf43c4d7538532e0f"
archive=O/index["archive"]["name"]
started=time.monotonic()
def sha(r):return hashlib.sha256(r).hexdigest()
def fhash(p):
 h=hashlib.sha256()
 with p.open("rb")as f:
  while raw:=f.read(1<<20):h.update(raw)
 return h.hexdigest()
assert archive.stat().st_size==98077563==index["archive"]["bytes"]
assert fhash(archive)=="7944756d814be89540a25e410ba366df009693c6a2d1dc6f68fdfc18b5cca45e"==index["archive"]["sha256"]
seen=set();manifest=None;selected={};saved={}
with tarfile.open(archive,"r:gz")as tar:
 for member in tar:
  assert member.isfile() and member.mode==0o400 and member.name not in seen
  raw=tar.extractfile(member).read();digest=sha(raw)
  if member.name=="manifest.json":
   assert manifest is None and len(raw)==index["manifest"]["bytes"]and digest==index["manifest"]["sha256"]
   manifest=json.loads(raw);(O/"manifest.json").write_bytes(raw)
   assert manifest["schema"]=="hepta.hia.complete-matching-chain-failure-evidence-cas.v1"
   assert manifest["source_head"]==index["git_base"]and manifest["base_tree"]==index["git_tree"]
   assert manifest["qualification_status"]==index["product_status"]and manifest["matching_current_cold"]is False
   for row in manifest["files"]:
    if row["content"]["kind"]=="cas"and(
     row["path"].startswith("native-ndu-package-terminal-analysis-v1/")
     or row["path"].endswith(("qualification.json","terminal.json","process-owner.receipt","resources.jsonl"))
     or row["path"]=="cold-storage/cold/qualification/base/evidence.hiaqj"
     or row["path"]=="cold-storage/evidence/full-cold.exec.trace"):
     selected.setdefault(row["sha256"],[]).append(row["path"])
  else:
   assert manifest is not None and member.name.startswith("cas/")
   key=member.name[4:];e=manifest["cas_objects"][key]
   assert digest==key==e["sha256"]and len(raw)==e["bytes"]and member.mode==e["mode"]
   if key in selected:
    for rel in selected[key]:
     p=O/"recovered"/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);p.chmod(0o400);saved[rel]={"bytes":len(raw),"sha256":digest}
  seen.add(member.name)
assert seen=={"manifest.json",*("cas/"+s for s in manifest["cas_objects"])}
assert len(seen)==index["tar_members"]
assert len(manifest["files"])==index["physical_files"]==12898
assert sum(r["bytes"]for r in manifest["files"])==index["raw_bytes"]==3438920221
tree=subprocess.check_output(["git","-C",str(repo),"rev-parse",index["git_base"]+"^{tree}"],text=True).strip()
assert tree==index["git_tree"]=="ae46e4e323e50de9c51053e652c0f8223fad7db5"
traw=subprocess.check_output(["git","-C",str(repo),"ls-tree","-rz",index["git_base"]])
tree_rows={}
for item in traw.split(b"\0"):
 if not item:continue
 header,name=item.split(b"\t",1);mode,kind,oid=header.decode().split()
 assert kind=="blob";tree_rows[name.decode()]={"mode":int(mode,8)&0o7777,"oid":oid}
oids={x["oid"]for x in tree_rows.values()}
assert set(manifest["git_objects"])<=oids
p=subprocess.Popen(["git","-C",str(repo),"cat-file","--batch"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
 for i,(oid,e)in enumerate(sorted(manifest["git_objects"].items())):
  p.stdin.write((oid+"\n").encode());p.stdin.flush()
  header=p.stdout.readline().decode().split();assert header[:2]==[oid,"blob"]
  amount=int(header[2]);raw=p.stdout.read(amount);assert p.stdout.read(1)==b"\n"
  assert len(raw)==amount==e["bytes"]and sha(raw)==e["sha256"],oid
  assert hashlib.sha1(b"blob "+str(amount).encode()+b"\0"+raw).hexdigest()==oid
  if(i+1)%2000==0:print("GIT_OBJECT_READBACK",i+1,len(manifest["git_objects"]),flush=True)
 p.stdin.close();p.wait(timeout=30);assert p.returncode==0 and not p.stderr.read()
finally:
 if p.poll()is None:p.kill();p.wait()
paths=set();usedcas=set();usedgit=set()
for row in manifest["files"]:
 path=row["path"];assert path not in paths and not path.startswith("/")and all(x not in("",".","..")for x in path.split("/"))
 assert type(row["mode"])is int and 0<=row["mode"]<=0o7777
 content=row["content"]
 if content["kind"]=="cas":
  assert content["member"]=="cas/"+row["sha256"];e=manifest["cas_objects"][row["sha256"]];usedcas.add(row["sha256"])
 else:
  assert content["kind"]=="git_blob"and content["commit"]==index["git_base"]
  e=manifest["git_objects"][content["oid"]];usedgit.add(content["oid"])
 assert (row["bytes"],row["sha256"])==(e["bytes"],e["sha256"])
 paths.add(path)
assert usedcas==set(manifest["cas_objects"])and usedgit==set(manifest["git_objects"])
source_prefix="source-native-ndu-package-e671-v1/"
source_rows={r["path"][len(source_prefix):]:r for r in manifest["files"]if r["path"].startswith(source_prefix)}
terminal=json.loads((O/"recovered/native-ndu-package-terminal-analysis-v1/whole-source-terminal.json").read_bytes())
assert len(terminal)==len(tree_rows)==9455 and set(terminal)==set(tree_rows)
for n,e in terminal.items():
 r=source_rows[n];assert {k:r[k]for k in("bytes","sha256","mode")}==e,n
assert set(source_rows)-set(tree_rows)=={".git","examples/hia_bootstrap/cold_build_plans/build-plan.json","examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json"}
analysis=json.loads((O/"recovered/native-ndu-package-terminal-analysis-v1/terminal-analysis.json").read_bytes())
assert analysis["source_bytes_modes_equal"]is True and analysis["owner_status"]==2 and analysis["master_status"]==124
assert all(x["same_process_still_present"]is False for x in analysis["recorded_processes"])
assert index["all_physical_bytes_modes_terminal_equal"]and index["all_archive_members_read_back"]
assert fhash(archive)==index["archive"]["sha256"]
local_archive=E/"observer-and-diagnostic-originals.tar.gz"
assert local_archive.stat().st_size==67924 and fhash(local_archive)=='0942c11094d4d354c4dc54ae350ba05c65599ef7924c6d2e2aef042f4a9a6ba7'
local_seen=set();local_manifest=None;local_verified=set()
with tarfile.open(local_archive,"r:gz")as tar:
 for member in tar:
  assert member.isfile()and member.mode==0o400 and member.name not in local_seen
  raw=tar.extractfile(member).read();digest=sha(raw)
  if member.name=="manifest.json":
   assert local_manifest is None and digest=='d0a99880c66cbdb0e7a2a7ffd0500d2f3248fce9b81a63a43a534f3dd8073ad1'
   local_manifest=json.loads(raw)
   assert local_manifest["schema"]=="hepta.hia.matching-cold-original-observer-files.v1"
  else:
   assert local_manifest is not None and member.name.startswith("cas/")
   key=member.name[4:];e=local_manifest["cas"][key]
   assert digest==key and len(raw)==e["bytes"]and member.mode==e["mode"]
   local_verified.add(key)
  local_seen.add(member.name)
assert local_seen=={"manifest.json",*("cas/"+k for k in local_manifest["cas"])}
local_paths=set();used_local=set()
for local_row in local_manifest["files"]:
 rel=local_row["path"]
 assert rel not in local_paths and not rel.startswith("/")and all(x not in("","..",".")for x in rel.split("/"))
 content=local_row["content"];kind=content["kind"]
 if kind=="complete_archive":e=index["archive"]
 elif kind=="main_manifest":e=index["manifest"]
 elif kind=="main_cas":e=manifest["cas_objects"][content["sha256"]]
 elif kind=="git_blob":
  assert content["commit"]==index["git_base"];e=manifest["git_objects"][content["oid"]]
 else:
  assert kind=="local_cas";key=content["sha256"];e=local_manifest["cas"][key];used_local.add(key)
 assert(local_row["bytes"],local_row["sha256"])==(e["bytes"],e["sha256"])
 local_paths.add(rel)
assert used_local==local_verified and len(local_paths)==76==local_manifest["original_files"]
assert sum(x["bytes"]for x in local_manifest["files"])==local_manifest["raw_bytes"]
assert fhash(local_archive)=='0942c11094d4d354c4dc54ae350ba05c65599ef7924c6d2e2aef042f4a9a6ba7'

report={"schema":"hepta.hia.complete-matching-chain-failure-independent-readback.v1","custody_status":"PASS","product_status":index["product_status"],"archive":index["archive"],"manifest":index["manifest"],"tar_members":len(seen),"physical_files":len(paths),"raw_bytes":index["raw_bytes"],"cas_objects":len(usedcas),"git_objects":len(usedgit),"git_base":index["git_base"],"git_tree":tree,"whole_source_files":len(terminal),"archive_all_members_bytes_modes_equal":True,"every_referenced_git_blob_read_and_sha1_sha256_verified":True,"source_terminal_manifest_all_9455_equal":True,"matching_current_cold":False,"whole_native_delivery_qualified":False,"source_analysis":analysis,"recovered_files":saved,"seconds":time.monotonic()-started,"supplemental_original_files":len(local_paths),"supplemental_all_bytes_verified":True}
(O/"mac-independent-readback.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
print("COMPLETE_FAILURE_EVIDENCE_READBACK_PASS",json.dumps({k:v for k,v in report.items()if k not in("source_analysis","recovered_files")}),flush=True)
