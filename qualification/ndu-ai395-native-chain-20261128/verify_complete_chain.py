"""Verify every part, archive member, physical manifest and referenced source blob."""
from pathlib import Path
import argparse,hashlib,json,tarfile,subprocess,stat,time
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--repository",type=Path,required=True)
parser.add_argument("--output",type=Path,required=True)
args=parser.parse_args()
proof=Path(__file__).resolve().parent
repo=args.repository.resolve(strict=True)
O=args.output.absolute()
O.mkdir(mode=0o700,parents=False,exist_ok=False)
parts_raw=(proof/"parts.json").read_bytes()
parts=json.loads(parts_raw)
assert parts["schema"]=="hepta.hia.complete-native-chain-parts.v1"
archive=O/"complete-ai395-matching-native-chain.tar.gz"
whole=hashlib.sha256()
with archive.open("xb")as destination:
 for number,row in enumerate(parts["parts"]):
  assert row["name"]=="complete-native-originals.tar.gz.part"+str(number).zfill(2)
  raw=(proof/row["name"]).read_bytes()
  assert len(raw)==row["bytes"]and hashlib.sha256(raw).hexdigest()==row["sha256"]
  destination.write(raw);whole.update(raw)
assert archive.stat().st_size==515503141==parts["archive"]["bytes"]
assert whole.hexdigest()=="fcf4fee2a60bdd3677b3238ea1c148c7276f2d9e60dd0775d0a9ce81c6307e98"==parts["archive"]["sha256"]
with(O/"index.json").open("xb")as stream:stream.write((proof/"original-index.json").read_bytes())
EXPECTED_INDEX_SHA="ee0dc601aa41b3cf829570e8e04d0f62d9e4a7f8cacb8e1c761cf83f86c8d8f6"
EXPECTED_ARCHIVE_SHA="fcf4fee2a60bdd3677b3238ea1c148c7276f2d9e60dd0775d0a9ce81c6307e98"
EXPECTED_ARCHIVE_BYTES=515503141
EXPECTED_QUALIFICATION_SHA="ac9200025965cc055bd39ab8d505580b44b62cfd91625e2863856e17d9427bfa"
def sha(raw):return hashlib.sha256(raw).hexdigest()
def fhash(path):
 h=hashlib.sha256()
 with path.open("rb")as stream:
  while raw:=stream.read(1<<20):h.update(raw)
 return h.hexdigest()
def name(value):
 assert type(value)is str and value and not value.startswith("/")
 assert all(part not in("","..",".")for part in value.split("/"))
 return value
started=time.monotonic()
index_raw=(O/"index.json").read_bytes();assert sha(index_raw)==EXPECTED_INDEX_SHA
index=json.loads(index_raw)
assert index["custody_status"]=="PASS"
assert index["product_status"]=="PASS_NATIVE_COLD_RELEASE_INSTALL_VERIFY_INSTALLED_REBUILD"
assert index["git_base"]=="e671746ad7b0c8c40532bb2bf43c4d7538532e0f"
assert index["matching_current_cold"]is True and index["whole_native_delivery_qualified"]is False
archive=O/name(index["archive"]["name"])
assert archive.stat().st_size==EXPECTED_ARCHIVE_BYTES==index["archive"]["bytes"]
assert fhash(archive)==EXPECTED_ARCHIVE_SHA==index["archive"]["sha256"]
seen=set();manifest=None;selected={};saved={};rows_by_path={}
source_prefix="source-native-ndu-package-e671-v1/"
def save_selected(raw,digest):
 for rel in selected.get(digest,()):
  path=O/"recovered"/rel;path.parent.mkdir(parents=True,exist_ok=True)
  with path.open("xb")as stream:stream.write(raw)
  path.chmod(0o400);saved[rel]={"bytes":len(raw),"sha256":digest}
with tarfile.open(archive,"r:gz")as tar:
 for member in tar:
  assert member.isfile()and member.mode==0o400 and member.name not in seen
  raw=tar.extractfile(member).read();digest=sha(raw)
  if member.name=="manifest.json":
   assert manifest is None
   assert len(raw)==index["manifest"]["bytes"]and digest==index["manifest"]["sha256"]
   manifest=json.loads(raw)
   assert manifest["schema"]=="hepta.hia.complete-matching-chain-evidence-cas.v1"
   assert manifest["source_head"]==index["git_base"]and manifest["base_tree"]==index["git_tree"]
   assert manifest["qualification_status"]==index["product_status"]and manifest["matching_current_cold"]is True
   assert manifest["whole_native_delivery_qualified"]is False
   for group in("files","directories","symlinks"):
    paths=[name(row["path"])for row in manifest[group]]
    assert len(paths)==len(set(paths)),group
   rows_by_path={row["path"]:row for row in manifest["files"]}
   for row in manifest["files"]:
    rel=row["path"]
    assert type(row["mode"])is int and 0<=row["mode"]<=0o7777
    content=row["content"]
    if content["kind"]=="cas":
     assert content["member"]=="cas/"+row["sha256"]
     expected=manifest["cas_objects"][row["sha256"]]
    else:
     assert content["kind"]=="git_blob"and content["commit"]==index["git_base"]
     expected=manifest["git_objects"][content["oid"]]
    assert(row["bytes"],row["sha256"])==(expected["bytes"],expected["sha256"])
    needed=(rel.startswith("native-ndu-package-complete-chain-controller-v1/")
       or rel.startswith("original-seven-roots/")
       or rel=="git-base-map.json"
       or rel.endswith(("qualification.json","terminal.json","process-owner.receipt"))
       or rel.startswith(source_prefix)and content["kind"]=="cas"
       or rel in {"cold-storage/cold/final-cold.json",
          "cold-storage/cold/qualification/base/B1.flat",
          "cold-storage/cold/qualification/base/B2.flat",
          "cold-storage/cold/qualification/base/B3.flat"})
    if needed:selected.setdefault(row["sha256"],[]).append(rel)
   with(O/"manifest.json").open("xb")as stream:stream.write(raw)
  else:
   assert manifest is not None and member.name.startswith("cas/")
   key=member.name[4:];expected=manifest["cas_objects"][key]
   assert digest==key==expected["sha256"]and len(raw)==expected["bytes"]and member.mode==expected["mode"]
   save_selected(raw,digest)
  seen.add(member.name)
assert seen=={"manifest.json",*("cas/"+value for value in manifest["cas_objects"])}
assert len(seen)==index["tar_members"]
assert len(manifest["files"])==index["physical_files"]==manifest["total_files"]
assert sum(row["bytes"]for row in manifest["files"])==index["raw_bytes"]==manifest["total_raw_bytes"]
tree=subprocess.check_output(["git","-C",str(repo),"rev-parse",index["git_base"]+"^{tree}"],text=True).strip()
assert tree==index["git_tree"]=="ae46e4e323e50de9c51053e652c0f8223fad7db5"
tree_rows={}
for row in subprocess.check_output(["git","-C",str(repo),"ls-tree","-rz",index["git_base"]]).split(b"\0"):
 if not row:continue
 header,n=row.split(b"\t",1);mode,kind,oid=header.decode().split()
 assert kind=="blob"
 tree_rows[n.decode()]={"mode":int(mode,8)&0o7777,"oid":oid}
assert len(tree_rows)==9455
assert set(manifest["git_objects"])<={row["oid"]for row in tree_rows.values()}
objects={}
child=subprocess.Popen(["git","-C",str(repo),"cat-file","--batch"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
 for i,(oid,expected)in enumerate(sorted(manifest["git_objects"].items())):
  child.stdin.write((oid+"\n").encode());child.stdin.flush()
  header=child.stdout.readline().decode().split();assert header[:2]==[oid,"blob"]
  amount=int(header[2]);raw=child.stdout.read(amount);assert child.stdout.read(1)==b"\n"
  digest=sha(raw)
  assert len(raw)==amount==expected["bytes"]and digest==expected["sha256"]
  assert hashlib.sha1(b"blob "+str(amount).encode()+b"\0"+raw).hexdigest()==oid
  objects[oid]={"bytes":amount,"sha256":digest}
  save_selected(raw,digest)
  if(i+1)%2000==0:print("GIT_OBJECT_READBACK",i+1,len(manifest["git_objects"]),flush=True)
 child.stdin.close();child.wait(timeout=30);assert child.returncode==0 and not child.stderr.read()
finally:
 if child.poll()is None:child.kill();child.wait()
usedcas={row["sha256"]for row in manifest["files"]if row["content"]["kind"]=="cas"}
usedgit={row["content"]["oid"]for row in manifest["files"]if row["content"]["kind"]=="git_blob"}
assert usedcas==set(manifest["cas_objects"])and usedgit==set(manifest["git_objects"])
def recovered(rel):return(O/"recovered"/rel).read_bytes()
control="native-ndu-package-complete-chain-controller-v1/"
terminal=json.loads(recovered(control+"terminal.json"))
assert terminal["status"]=="CURRENT1488_NATIVE_CONSTRUCTION_EXPORT_COLD_INSTALL_REBUILD_PASS"
assert terminal["full_source_files"]==9455 and terminal["all_source_bytes_modes_unchanged"]is True
assert all(terminal[key]is False for key in("whole_worker_qualified","public_facade_qualified","legacy_retired"))
assert [row["returncode"]for row in terminal["rows"]]==[0]*5
before=json.loads(recovered(control+"whole-source-before-native-chain.json"))
after=json.loads(recovered(control+"whole-source-after-native-chain.json"))
committed=json.loads(recovered(control+"committed-source-before-preparation.json"))
assert before==after and set(before)==set(tree_rows)and len(before)==9455
source_rows={n[len(source_prefix):]:row for n,row in rows_by_path.items()if n.startswith(source_prefix)}
for n,expected in after.items():
 row=source_rows[n];assert {key:row[key]for key in("bytes","sha256","mode")}==expected,n
assert set(source_rows)-set(tree_rows)=={".git","examples/hia_bootstrap/cold_build_plans/build-plan.json","examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json"}
base=json.loads(recovered("git-base-map.json"))
assert base["commit"]==index["git_base"]and base["tree"]==tree and set(base["files"])==set(tree_rows)
for n,row in tree_rows.items():
 expected=base["files"][n]
 assert expected["git_blob"]==row["oid"]and expected["mode"]==row["mode"]
 assert {key:expected[key]for key in("bytes","sha256","mode")}==committed[n],n
changes={n:after[n]for n in after if after[n]!=committed[n]}
assert changes==json.loads(recovered(control+"native-prepared-source-changes.json"))and len(changes)==17
qraw=recovered("native-ndu-package-cold-install-rebuild-v1/qualification.json")
assert len(qraw)==58327 and sha(qraw)==EXPECTED_QUALIFICATION_SHA
q=json.loads(qraw)
assert q["schema"]=="hepta.hia.current-native-production-chain.v1"
assert all(q[key]is True for key in("passed","whole_cold_qualified","installed_whole_source_rebuild_passed","source_pins_preserved"))
assert q["source_count"]==1488 and all(value is True for value in q["cold_checks"].values())
assert q["whole_native_delivery_qualified"]is False and q["whole_stack_rewritten_in_hia"]is False
assert [row["label"]for row in q["commands"]]==["full-cold","post-bootstrap","ordinary-release","depot-install","depot-verify","installed-source-rebuild"]
assert all(row["returncode"]==0 and row["native_descendants_only"]is True and row["observed_entry_process_terminal"]is True for row in q["commands"])
coldraw=recovered("cold-storage/cold/final-cold.json")
assert len(coldraw)==q["cold"]["bytes"]and sha(coldraw)==q["cold"]["sha256"]
generations=[recovered("cold-storage/cold/qualification/base/B"+str(i)+".flat")for i in range(1,4)]
assert generations[0]==generations[1]==generations[2]
for i,raw in enumerate(generations,1):
 assert {"bytes":len(raw),"sha256":sha(raw)}==q["generations"]["B"+str(i)]
for key,path in(("ordinary_release","release/store.hiapack"),("installed_rebuild","installed-rebuild/store.hiapack")):
 row=rows_by_path["native-ndu-package-cold-install-rebuild-v1/"+path]
 assert {n:row[n]for n in("bytes","sha256")}=={n:q[key][n]for n in("bytes","sha256")}
assert q["ordinary_release"]["sha256"]==q["installed_rebuild"]["sha256"]=="0527d06797ebb65fdb4589297ee3996a59456f34a2e140d6af7146bc64c2bb67"
assert q["ordinary_release"]["bytes"]==q["installed_rebuild"]["bytes"]==234443896
assert q["ordinary_release"]["files"]==q["installation"]["member_count"]==339
assert q["installation"]["all_member_bytes_modes_and_identities_match"]is True
assert index["all_physical_bytes_modes_terminal_equal"]and index["all_archive_members_read_back"]
assert fhash(archive)==EXPECTED_ARCHIVE_SHA
report={"schema":"hepta.hia.complete-matching-chain-independent-readback.v1",
 "custody_status":"PASS","product_status":index["product_status"],
 "archive":index["archive"],"manifest":index["manifest"],"tar_members":len(seen),
 "physical_files":len(rows_by_path),"raw_bytes":index["raw_bytes"],
 "cas_objects":len(usedcas),"git_objects":len(usedgit),"git_base":index["git_base"],"git_tree":tree,
 "whole_source_files":len(after),"formal_native_preparation_changes":len(changes),
 "archive_all_members_bytes_modes_equal":True,
 "every_referenced_git_blob_read_and_sha1_sha256_verified":True,
 "source_initial_terminal_all_9455_equal":True,"matching_current_cold":True,
 "whole_worker_qualified":False,"public_facade_qualified":False,"legacy_retired":False,
 "whole_native_delivery_qualified":False,"qualification":q["schema"],
 "native_source_count":q["source_count"],"package_members":339,"package_bytes":234443896,
 "package_sha256":q["ordinary_release"]["sha256"],"recovered_files":saved,"seconds":time.monotonic()-started}
(O/"mac-independent-readback.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
print("MAC_COMPLETE_NATIVE_CHAIN_READBACK_PASS",json.dumps({k:v for k,v in report.items()if k!="recovered_files"}),flush=True)

