#!/usr/bin/env python3
"""Pure data readback: full Git carrier bytes -> original ZIP -> every raw member."""
import argparse,base64,gzip,hashlib,io,json,pathlib,tarfile,time,zipfile,zlib
def pin(b):
 return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def checked(b,p):
 assert pin(b)=={k:p[k] for k in ("bytes","sha256","git_blob")},(pin(b),p)
def safe(s):
 p=pathlib.PurePosixPath(s)
 assert s and not p.is_absolute() and ".." not in p.parts and str(p)==s
 return p
def save(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open("xb") as f:f.write(b)
 assert p.read_bytes()==b
def jsonbytes(x):return (json.dumps(x,indent=2,sort_keys=True)+"\n").encode()
def zip_read(path,expected):
 rows=[]
 with zipfile.ZipFile(path) as z:
  infos=z.infolist();assert len(infos)==len(expected)
  assert len({x.filename for x in infos})==len(infos)
  assert {x.filename for x in infos}==set(expected)
  for x in infos:
   safe(x.filename);assert not x.is_dir() and not x.flag_bits&1
   e=expected[x.filename]; p=e.get("pin",e)
   assert x.file_size==p["bytes"]
   h=hashlib.sha256();g=hashlib.sha1(b"blob "+str(x.file_size).encode()+b"\0");crc=0;n=0
   with z.open(x) as f:
    while True:
     b=f.read(65536)
     if not b:break
     h.update(b);g.update(b);crc=zlib.crc32(b,crc);n+=len(b)
   actual={"bytes":n,"sha256":h.hexdigest(),"git_blob":g.hexdigest()}
   assert actual=={k:p[k] for k in actual} and crc==x.CRC
   if "crc32" in e:assert x.CRC==e["crc32"]
   if "compressed_bytes" in e:assert x.compress_size==e["compressed_bytes"]
   if "mode" in e:assert x.external_attr>>16==e["mode"]
   rows.append({"path":x.filename,**actual,"crc32":crc,"compressed_bytes":x.compress_size,"zip_mode":x.external_attr>>16})
 return rows
def read_d30(root,out):
 index_raw=(root/"INDEX.json").read_bytes();index=json.loads(index_raw)
 assert pin(index_raw)["git_blob"]=="d415748824a1f2f872200ff1f533321274f4b030"
 assert index["carrier_count"]==112 and index["all_original_zip_members"]==1020
 carrier_rows=[]
 for stream in index["streams"]:
  buf=bytearray();offset=0
  for row in stream["carriers"]:
   assert row["offset"]==offset
   b=(root/"fresh-git"/safe(row["path"])).read_bytes();checked(b,row["encoded"])
   assert b.endswith(b"\n") and b.count(b"\n")==1
   raw=base64.b64decode(b[:-1],validate=True);checked(raw,row["raw"])
   offset+=len(raw);assert row["end_offset"]==offset
   buf.extend(raw);carrier_rows.append({"path":row["path"],**pin(b),"raw":pin(raw)})
  b=bytes(buf);checked(b,stream["pin"])
  target=out/(stream["stream"]+"/original.zip" if stream["stream"]!="metadata" else "metadata.tar.gz")
  save(target,b)
 assert len(carrier_rows)==112
 files={r["path"]:r for r in index["metadata_files"]};assert len(files)==len(index["metadata_files"])==46
 with tarfile.open(out/"metadata.tar.gz",mode="r:gz") as tf:
  members=tf.getmembers();assert len(members)==len(files)
  assert len({m.name for m in members})==len(members) and {m.name for m in members}==set(files)
  for m in members:
   safe(m.name);assert m.isfile() and m.size==files[m.name]["bytes"]
   b=tf.extractfile(m).read();checked(b,files[m.name]);save(out/safe(m.name),b)
 archives=[]
 for name in ("delivery","evidence"):
  inv=json.loads((out/name/"inventory.json").read_bytes())
  checked((out/name/"original.zip").read_bytes(),inv["archive"])
  rows=zip_read(out/name/"original.zip",{r["path"]:r for r in inv["members"]})
  assert sum(r["bytes"] for r in rows)==inv["decoded_bytes"]
  archives.append({"path":name+"/original.zip",**inv["archive"],"members":rows,"decoded_bytes":inv["decoded_bytes"]})
 assert sum(len(x["members"]) for x in archives)==1020
 assert sum(x["decoded_bytes"] for x in archives)==229850224
 manifest=json.loads((out/"delivery/selected/delivery-manifest.json").read_bytes())
 assert manifest["source"]=={"head":"cba82f3bfc9b9ca849d48227d4fcc38dedc5f113","tree":"84329d15a34fdbc7c39f90936e6504bb4e6e2aec","tracked_status":""}
 assert manifest["github_run_id"]=="47425662068" and manifest["passed"] is True
 assert manifest["source_derivation_only"] is True and manifest["whole_cold_qualified"] is False and manifest["whole_native_delivery_qualified"] is False
 assert len(manifest["files"])==13
 for path,p in manifest["files"].items():checked((out/"product"/safe(path)).read_bytes(),p)
 derived=json.loads((out/"peer-review/source/derived-commit-api.json").read_bytes())
 assert derived["sha"]==index["delivery"]["commit"] and derived["tree"]["sha"]==index["delivery"]["tree"] and [p["sha"] for p in derived["parents"]]==[index["source"]["commit"]]
 return {"schema":"hepta.d30.complete-original-custody-readback.v1","status":"PASS_COMPLETE_DATA_ONLY_READBACK","all_carriers_full_fresh_git":112,"all_original_members":1020,"all_original_decoded_bytes":229850224,"archives":archives,"metadata":index["metadata_files"],"source":index["source"],"delivery":index["delivery"],"carrier_index":pin(index_raw),"carriers":carrier_rows,"no_artifact_code_executed":True,"native_test_reexecuted":False,"whole_cold_qualified":False,"runtime_install_qualified":False}
def read_source(root,out):
 index_raw=(root/"INDEX.json").read_bytes();assert pin(index_raw)["git_blob"]=="ed1636e0038f2e63469fd7c5ac35a76b72155d7e"
 index=json.loads(index_raw);rows=json.loads((root/"CARRIERS.json").read_bytes())
 assert len(rows)==41 and [x["index"] for x in rows]==list(range(41))
 zipbuf=bytearray();carriers=[]
 for r in rows:
  ep=r.get("encoded",r.get("pin"));b=(root/safe(r["path"])).read_bytes();checked(b,ep)
  assert r["full_fresh_equal"] is True and b.endswith(b"\n") and b.count(b"\n")==1
  raw=base64.b64decode(b[:-1],validate=True)
  if "raw" in r:checked(raw,r["raw"])
  else:assert len(raw)==ep["raw_bytes"] and hashlib.sha256(raw).hexdigest()==ep["raw_sha256"]
  assert r["offset"]==len(zipbuf) and r["end_offset"]==len(zipbuf)+len(raw)
  pos=0
  for c in r["chunks"]:
   n=c["next_offset"]-c["offset"];assert c["offset"]==r["offset"]+pos and c["version"]=="66306:82890174:21370781:1796418272648160369:1796418272648160369"
   assert hashlib.sha256(raw[pos:pos+n]).hexdigest()==c["chunk_sha256"];pos+=n
  assert pos==len(raw)
  zipbuf.extend(raw);carriers.append({"index":r["index"],"path":r["path"],**pin(b),"raw":pin(raw)})
 b=bytes(zipbuf)
 expected={"bytes":21370781,"sha256":"9ad29a818a811f34ad10c13c2d6a2d9f27cf09f101cbae47485e34460f9bc184","git_blob":"e3d86d383299249a4be923974e2624651e089ad3"}
 checked(b,expected);zip_path=out/"source-controls-and-original393.zip";save(zip_path,b)
 entries={r["path"]:r for r in index["files"]};assert len(entries)==213
 assert "INDEX.json" not in entries;entries["INDEX.json"]={"pin":pin(index_raw)}
 allrows=zip_read(zip_path,entries)
 assert len(allrows)==214 and sum(r["bytes"] for r in allrows)==52646049
 with zipfile.ZipFile(zip_path) as z:assert z.read("INDEX.json")==index_raw
 result=[r for r in allrows if r["git_blob"]=="88ea7347d3af3670f8bdc5a1dbc504871ddd8078"]
 assert {r["path"] for r in result}=={"original393-v1/original-result.json","original393-v1/runtime/hia-retained-original393-source/result.json"} and len(result)==2
 assert all(r["bytes"]==5226493 and r["sha256"]=="f6ceda854332adb236dc82f0480644dbc0d6fa7a5c298c7405cb7a12ec5baff3" for r in result)
 independent=[r for r in allrows if r["git_blob"]=="c28d80e6aa850b177a3d9cf65c59c4cef3c4dde4"];assert len(independent)==1
 return {"schema":"hepta.f30.original393.complete-custody-readback.v1","status":"PASS_COMPLETE_DATA_ONLY_READBACK","archive":expected,"carrier_index":pin((root/"CARRIERS.json").read_bytes()),"original_index":pin(index_raw),"members":allrows,"all_original_members":214,"all_original_decoded_bytes":52646049,"all_carriers_full_fresh_git":41,"carriers":carriers,"original393_complete_result_copies":result,"independent393_result":independent[0],"no_artifact_code_executed":True,"no_tests_reexecuted":True,"original_failed_wrapper_outcomes_preserved":True,"whole_8603_source_view_raw_included":index["whole_8603_source_view_raw_included"],"source_view_boundary":index["source_view_boundary"]}
def main():
 ap=argparse.ArgumentParser();ap.add_argument("kind",choices=["d30","source"]);ap.add_argument("root",type=pathlib.Path);ap.add_argument("output",type=pathlib.Path);a=ap.parse_args()
 a.output.mkdir(exist_ok=False,parents=True);t=time.monotonic_ns();report=(read_d30 if a.kind=="d30" else read_source)(a.root,a.output);report["elapsed_ns"]=time.monotonic_ns()-t
 b=jsonbytes(report);save(a.output/"readback.json",b);print(json.dumps({"kind":a.kind,"status":report["status"],"elapsed_ns":report["elapsed_ns"],"report":pin(b),"members":report["all_original_members"]}))
if __name__=="__main__":main()
