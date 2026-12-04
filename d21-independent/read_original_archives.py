"""Independently read existing D21 archives and F21 inventory; run no artifact."""
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import struct
import tarfile
import zipfile
import zlib

ROOT=Path("/workspace/scratch/a0c846c577cc/d21-root")
OUT=Path("/tmp/hia-d21-independent-a0c846c577cc-v1")
INVENTORY=Path("/workspace/scratch/a0c846c577cc/f21-root/actual-authoring/selected/source-after.json")
HEAD="398a5507e1b141028d8df4c5348bc968c4817dc9"
TREE="d5d80a0821b2810da429534f9119903db543b58e"
ARCHIVES={
 "delivery":(15812042934,510270,"627aae64665cb75249a65bf75388991b44acd4993502189def288a6ac05d2e27",3),
 "evidence":(15811997969,55143484,"ceabb073f7757ca9ad11a95e3b57c1023bf6a9f35d06cfb5db98144e1cc0f6d6",1015),
}
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def write(name,value):
 p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,sort_keys=True,indent=2)+"\n")
def main():
 OUT.mkdir(exist_ok=True)
 inventory_raw=INVENTORY.read_bytes()
 assert len(inventory_raw)==2207932
 assert hashlib.sha256(inventory_raw).hexdigest()=="8595aac9672536c247b119b5442eb48f7bd20991d5ab9a52b8bf52c213e5d102"
 items=json.loads(inventory_raw)
 source={row["path"]:row for row in items}
 assert len(source)==len(items)==8597
 root_tree={}
 for row in items:
  path=PurePosixPath(row["path"]);assert not path.is_absolute() and ".." not in path.parts
  tree=root_tree
  for name in path.parts[:-1]:
   tree=tree.setdefault(name,{})
  assert path.name not in tree
  tree[path.name]=(row["mode"],row["git_blob"])
 tree_records=[]
 def tree_hash(node,prefix):
  rows=[]
  for name,item in node.items():
   mode,blob=("40000",tree_hash(item,prefix+name+"/")) if isinstance(item,dict) else item
   rows.append((name,mode,blob))
  rows.sort(key=lambda row:(row[0]+("/" if row[1]=="40000" else "")).encode())
  raw=b"".join(mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(blob) for name,mode,blob in rows)
  digest=hashlib.sha1(b"tree "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
  tree_records.append({"path":prefix,"git_tree":digest,"entries":len(rows),"raw_bytes":len(raw)})
  return digest
 assert tree_hash(root_tree,"")==TREE
 write("source-inventory-binding.json",{"schema":"hepta.hia.d21.source-inventory-root-binding.v1","source_head":HEAD,"source_tree":TREE,"inventory":pin(inventory_raw),"files":len(items),"source_bytes":sum(x["bytes"] for x in items),"all_path_mode_git_blob_fields_reconstruct_exact_F21_tree":True,"trees":tree_records,"scope":"Use the supplied complete physically checked F21 inventory; do not claim to refetch all source bytes in this reader."})
 reports={}
 for lane,(artifact_id,expected_size,expected_sha,count) in ARCHIVES.items():
  path=ROOT/lane/"original.zip"
  archive_raw=path.read_bytes();assert len(archive_raw)==expected_size and hashlib.sha256(archive_raw).hexdigest()==expected_sha
  parent_record=json.loads((ROOT/lane/"full-readback.json").read_text())
  assert parent_record["artifact_id"]==artifact_id
  expected={row["path"]:row for row in parent_record["members"]}
  assert len(expected)==len(parent_record["members"])==count
  actual=[]
  with zipfile.ZipFile(io.BytesIO(archive_raw)) as archive:
   members=archive.infolist()
   assert len(members)==count and {x.filename for x in members}==set(expected)
   for member in members:
    name=member.filename;safe=PurePosixPath(name)
    assert not safe.is_absolute() and ".." not in safe.parts and not member.is_dir()
    target=expected[name];assert member.file_size==target["bytes"] and member.CRC==target["crc32"]
    digest=hashlib.sha256();git=hashlib.sha1(b"blob "+str(member.file_size).encode()+b"\0");size=0;crc=0
    with archive.open(member) as stream:
     while True:
      raw=stream.read(1<<20)
      if not raw:break
      size+=len(raw);digest.update(raw);git.update(raw);crc=zlib.crc32(raw,crc)
    assert size==target["bytes"] and digest.hexdigest()==target["sha256"] and git.hexdigest()==target["git_blob"]
    assert (crc&0xffffffff)==member.CRC
    actual.append({"path":name,"bytes":size,"sha256":digest.hexdigest(),"git_blob":git.hexdigest(),"crc32":crc&0xffffffff,"complete_crc_sha_git_verified":True})
    choose=(member.file_size<=2*1024*1024 and (name.endswith(".json") or name.endswith(".receipt") or name.endswith(".hiasxm") or name=="build/execution.trace"))
    if lane=="delivery":choose=True
    if choose:
     raw=archive.read(member);target_path=OUT/"raw"/lane/name;target_path.parent.mkdir(parents=True,exist_ok=True);target_path.write_bytes(raw)
     assert target_path.read_bytes()==raw
  reports[lane]={"artifact_id":artifact_id,"zip":pin(archive_raw),"members":actual,"decoded_bytes":sum(x["bytes"] for x in actual),"all_complete_original_members_crc_sha_git_verified":True}
 write("archive-readback.json",reports)
 delivery=json.loads((OUT/"raw/delivery/delivery-manifest.json").read_text())
 assert delivery["source"]=={"head":HEAD,"tree":TREE,"tracked_status":""}
 assert delivery["source_derivation_only"] is True and delivery["whole_cold_qualified"] is False and delivery["whole_native_delivery_qualified"] is False
 tar_raw=(OUT/"raw/delivery/delivery.tar").read_bytes()
 assert {k:pin(tar_raw)[k] for k in ("bytes","sha256")}==delivery["archive"]
 rows=[];changed=[]
 with tarfile.open(fileobj=io.BytesIO(tar_raw),mode="r:") as tar:
  members=tar.getmembers()
  assert len(members)==13 and {x.name for x in members}==set(delivery["files"])
  for item in members:
   assert item.isfile() and item.name in source
   raw=tar.extractfile(item).read();actual=pin(raw);declared=delivery["files"][item.name]
   assert actual=={k:declared[k] for k in ("bytes","sha256","git_blob")}
   assert item.mode==declared["mode"]
   assert declared["git_mode"]==source[item.name]["mode"]
   decoded=(ROOT/"delivery/decoded"/item.name).read_bytes()
   assert decoded==raw
   previous=source[item.name]
   differs=any(actual[k]!=previous[k] for k in ("bytes","sha256","git_blob"))
   if differs:changed.append(item.name)
   rows.append({"path":item.name,"archive_mode":item.mode,"git_mode":declared["git_mode"],"actual":actual,"previous_F21":{k:previous[k] for k in ("bytes","sha256","git_blob")},"changed":differs,"complete_decoded_file_bytes_equal_tar":True})
 assert changed==["native/bootstrap/linux-x86_64/manifest.json","native/frontend/linux-x86_64/manifest.json"],changed
 write("delivery-file-binding.json",{"source_head":HEAD,"source_tree":TREE,"files":rows,"changed_files":changed,"unchanged_files":11,"all13_tar_and_decoded_and_manifest_bytes_verified":True,"whole_native_delivery_qualified":False,"artifact_executed":False})
 print(json.dumps({"source_tree_reconstructed":TREE,"source_files":len(source),"source_bytes":sum(x["bytes"] for x in items),"archives":{lane:{"artifact_id":r["artifact_id"],"zip":r["zip"],"members":len(r["members"]),"decoded_bytes":r["decoded_bytes"]} for lane,r in reports.items()},"delivery13_verified":True,"only_two_manifest_changes":changed,"artifact_executed":False},sort_keys=True))
if __name__=="__main__":main()
