import pathlib,json,urllib.request,struct,zlib,hashlib,time,os
base=pathlib.Path("/workspace/scratch/be1f6ba90635/native-D5-formal-47180660129")
url=(base/"download-url-01.txt").read_text().strip()
size=327692371
ranges=[];etag=None
def get(a,b):
 global etag
 headers={"Range":f"bytes={a}-{b}"}
 if etag is not None:headers["If-Match"]=etag
 started=time.monotonic()
 with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=25) as r:
  assert r.status==206,(r.status,a,b)
  assert r.headers["Content-Range"]==f"bytes {a}-{b}/{size}"
  if etag is None:etag=r.headers["ETag"]
  else:assert etag==r.headers["ETag"]
  raw=r.read(b-a+2)
 assert len(raw)==b-a+1
 ranges.append({"offset":a,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"elapsed_seconds":time.monotonic()-started})
 return raw
tail=get(size-min(size,65557),size-1)
(base/"zip-tail.bin").write_bytes(tail)
pos=tail.rfind(b"PK\x05\x06");assert pos>=0
e=struct.unpack_from("<4s4H2LH",tail,pos)
assert e[1]==0 and e[2]==0 and e[3]==e[4] and pos+22+e[7]==len(tail)
assert e[4]<65535 and e[5]<0xffffffff and e[6]<0xffffffff
central=get(e[6],e[6]+e[5]-1);(base/"zip-central.bin").write_bytes(central)
entries=[];at=0
while at<len(central):
 f=struct.unpack_from("<4s6H3L5H2L",central,at);assert f[0]==b"PK\x01\x02"
 name=central[at+46:at+46+f[10]]
 path=name.decode("utf-8" if f[3]&2048 else "cp437")
 entries.append({"path":path,"flag":f[3],"method":f[4],"crc32":f[7],"compressed_bytes":f[8],"bytes":f[9],"local_offset":f[16],"raw_name_hex":name.hex(),"external_attributes":f[15]})
 at+=46+f[10]+f[11]+f[12]
assert at==len(central) and len(entries)==e[4]
meta={"schema":"hepta.original-ci-artifact-central-index.v1","source_head":"6739528b8b3c8aae24270547b8ce7529db45296b","run_id":47180660129,"job_id":144518691944,"artifact_id":15764385098,"archive_bytes":size,"github_archive_sha256":"dd712e6994492e7fdef8de1015841aa8a20a4acbe3221b2a8fa7ba63f4078156","whole_archive_sha256_verified":False,"etag":etag,"central_directory_offset":e[6],"central_directory_bytes":len(central),"central_directory_sha256":hashlib.sha256(central).hexdigest(),"entries":entries}
(base/"central-directory.json").write_text(json.dumps(meta,indent=2)+"\n")
def choose(x):
 p=x["path"]
 return p.endswith(("/observer/build.json",".observer/build.json","/native-owner.exec.trace","/00-bootstrap.receipt","/01-cold.receipt","/process-owner.receipt","/master.receipt")) or ("/toolchain/" in p and p.endswith(("/driver.receipt","/build.receipt"))) or p.endswith("hia-formal-cold.json")
rows=[x for x in entries if choose(x)]
print(json.dumps({"entries":len(entries),"selected":[{"path":x["path"],"bytes":x["bytes"]} for x in rows]}),flush=True)
out=base/"members-01";out.mkdir(mode=0o700,exist_ok=False)
report={k:v for k,v in meta.items() if k!="entries"};report["schema"]="hepta.original-ci-artifact-selected-members.v1";report["members"]=[];report["ranges"]=ranges
try:
 for x in rows:
  name=x["path"];parts=pathlib.PurePosixPath(name).parts
  assert parts and not name.startswith("/") and ".." not in parts
  head=get(x["local_offset"],x["local_offset"]+29);f=struct.unpack("<4s5H3L2H",head)
  assert f[0]==b"PK\x03\x04" and f[2]==x["flag"] and f[3]==x["method"]
  tail=get(x["local_offset"]+30,x["local_offset"]+29+f[9]+f[10]+x["compressed_bytes"])
  assert tail[:f[9]].hex()==x["raw_name_hex"]
  packed=tail[f[9]+f[10]:]
  assert x["method"] in (0,8)
  raw=zlib.decompress(packed,-15) if x["method"]==8 else packed
  assert len(raw)==x["bytes"] and zlib.crc32(raw)&0xffffffff==x["crc32"]
  p=out/name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
  with p.open("xb") as stream:stream.write(raw)
  item={"path":name,"local_path":str(p),"bytes":len(raw),"compressed_bytes":len(packed),"crc32":x["crc32"],"crc32_verified":True,"sha256":hashlib.sha256(raw).hexdigest()}
  if name.endswith(".receipt"):item["words"]=list(struct.unpack("<"+"Q"*(len(raw)//8),raw))
  if name.endswith("/build.json"):item["json"]=json.loads(raw)
  report["members"].append(item)
  print(json.dumps({k:v for k,v in item.items() if k not in ("words","json")}),flush=True)
 report["passed"]=True
finally:
 report["range_bytes"]=sum(x["bytes"] for x in ranges)
 (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps({"passed":report["passed"],"range_bytes":report["range_bytes"]}),flush=True)

