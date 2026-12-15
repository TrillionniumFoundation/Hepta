"""Read complete HIASET01 metadata and available member bytes without executing them."""
import hashlib,json,pathlib,re,struct
R=pathlib.Path("/tmp/platform-capsule-data-recovery-38b4-v1")
p=R/"prefix-recovered/chain/release/store.hiapack.partial"
raw=p.read_bytes()
assert len(raw)==248187409 and hashlib.sha256(raw).hexdigest()=="1110e617aaa75b77eff2fdbb7b106f1c4ef66a01f30c69b738997a086a2251eb"
inventory=json.loads((R/"INVENTORY.json").read_bytes())
post_raw=(R/"prefix-recovered/chain/qualification.json").read_bytes()
assert hashlib.sha256(post_raw).hexdigest()=="01fae7a860c21fb8a087f45774e489f3850b2d34db03eb2a71bc5f70799eaa2c"
post=json.loads(post_raw)
magic,version,nvol,count,manifest_bytes,total_bytes,payload_bytes,reserved=struct.unpack_from("<8s7Q",raw)
assert (magic,version,nvol,count,manifest_bytes,total_bytes,payload_bytes,reserved)==(b"HIASET01",1,2,373,36623,335966164,335910966,0)
vols=[];cursor=manifest_bytes;first=0
for no in range(nvol):
 start,size,begin,files=struct.unpack_from("<4Q",raw,64+64*no);sha=raw[96+64*no:128+64*no].hex()
 assert start==cursor and begin==first
 v={"offset":start,"bytes":size,"first_member":begin,"files":files,"sha256":sha}
 assert v==post["ordinary_release"]["collection"]["volume_rows"][no]
 vols.append(v);cursor+=size;first+=files
assert cursor==total_bytes and first==count
rows=[];cursor=64+nvol*64;previous=b"";by_sha={}
source_by_sha={}
for name,r in inventory["files"].items():
 if name.startswith("native-source-export/run/source/"):source_by_sha.setdefault((r["bytes"],r["sha256"]),[]).append(name)
for no in range(count):
 length,mode,size,volume,relative=struct.unpack_from("<5Q",raw,cursor)
 sha=raw[cursor+40:cursor+72].hex();name=raw[cursor+72:cursor+72+length]
 assert 1<=length<=127 and mode in (0o400,0o500) and re.fullmatch(rb"[A-Za-z0-9][A-Za-z0-9._-]*",name) and name>previous
 assert 0<=volume<nvol and vols[volume]["first_member"]<=no<vols[volume]["first_member"]+vols[volume]["files"]
 absolute=vols[volume]["offset"]+relative;end=absolute+size
 assert relative>=24+24+length and end<=vols[volume]["offset"]+vols[volume]["bytes"]
 header=absolute-length-24
 if header+24+length<=len(raw):
  assert struct.unpack_from("<3Q",raw,header)==(length,mode,size) and raw[header+24:absolute]==name
 if no==vols[volume]["first_member"]:
  assert relative==24+24+length
  start=vols[volume]["offset"]
  if start+24<=len(raw):
   old_magic,old_count,old_reserved=struct.unpack_from("<8s2Q",raw,start)
   assert old_magic==(b"HIAREL01" if vols[volume]["files"]<=256 and vols[volume]["bytes"]<=134217728 else b"HIAREL02")
   assert old_count==vols[volume]["files"] and old_reserved==0
 elif rows[-1]["volume"]==volume:
  assert header==rows[-1]["offset"]+rows[-1]["bytes"]
 available=max(0,min(end,len(raw))-absolute)
 row={"index":no,"name":name.decode(),"mode":mode,"bytes":size,"sha256":sha,"volume":volume,
      "offset":absolute,"available_bytes":available,"complete":available==size}
 if available==size:
  content=raw[absolute:end];assert hashlib.sha256(content).hexdigest()==sha,name
  row["git_blob"]=hashlib.sha1(b"blob "+str(size).encode()+b"\0"+content).hexdigest()
  row["full_payload_sha_matched"]=True
  by_sha.setdefault((size,sha),[]).append(row["name"])
 elif available:
  row["prefix_sha256"]=hashlib.sha256(raw[absolute:absolute+available]).hexdigest()
 rows.append(row);cursor+=72+length;previous=name
assert cursor==manifest_bytes and sum(r["bytes"] for r in rows)==payload_bytes
assert rows[-1]["offset"]+rows[-1]["bytes"]==total_bytes
for row in rows:
 row["complete_package_sources"]=by_sha.get((row["bytes"],row["sha256"]),[])
 row["public_original_source_matches"]=source_by_sha.get((row["bytes"],row["sha256"]),[])
missing=[r for r in rows if not r["complete"]]
result={"schema":"hepta.audit.old1889-partial-package-data-layout.v1","native_executed":False,
 "complete_package_recovered":False,"original_package":{k:post["ordinary_release"][k] for k in ("bytes","sha256")},
 "available_package_prefix":{"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()},
 "manifest":{"bytes":manifest_bytes,"sha256":hashlib.sha256(raw[:manifest_bytes]).hexdigest()},
 "volumes":vols,"members":rows,"complete_members":count-len(missing),"missing_members":len(missing),
 "missing_payload_bytes":sum(r["bytes"]-r["available_bytes"] for r in missing),
 "missing_with_exact_complete_package_source":sum(bool(r["complete_package_sources"]) for r in missing),
 "missing_with_exact_public_source_pin":sum(bool(r["public_original_source_matches"]) for r in missing),
 "all_available_member_bytes_checked":True,"whole_package_pin_matched":False}
b=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode();(R/"PACKAGE_LAYOUT.json").write_bytes(b)
print(json.dumps({"report":str(R/"PACKAGE_LAYOUT.json"),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),
 "complete_members":result["complete_members"],"missing_members":len(missing),
 "missing_payload_bytes":result["missing_payload_bytes"],
 "missing_with_exact_complete_package_source":result["missing_with_exact_complete_package_source"],
 "missing_with_exact_public_source_pin":result["missing_with_exact_public_source_pin"],
 "missing":[{k:r[k] for k in ("index","name","bytes","sha256","available_bytes","complete_package_sources","public_original_source_matches")} for r in missing]},sort_keys=True))
