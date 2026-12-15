import concurrent.futures,hashlib,io,json,pathlib,urllib.request,zipfile
R=pathlib.Path("/tmp/native-da664-journal-reader-v3")
C="fa8398f79929ddb8055653fae1157afe84f3fafb"
P="docs/audit/evidence/native-da664-full-cold-post-actions-38b4/journal-progress-v1/transport/"
B="https://raw.githubusercontent.com/TrillionniumFoundation/Hepta/"+C+"/"+P
def pin(x):return {"bytes":len(x),"sha256":hashlib.sha256(x).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(x)).encode()+b"\0"+x).hexdigest()}
def fetch(n):
 with urllib.request.urlopen(B+n,timeout=60) as f:return f.read()
raw=fetch("MANIFEST.json");assert raw==(R/"PARTS.json").read_bytes();m=json.loads(raw)
def read(row):
 b=fetch(row["path"]);assert pin(b)=={k:row[k] for k in ("bytes","sha256","git_blob")};return b
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as e:parts=list(e.map(read,m["parts"]))
b=b"".join(parts);assert pin(b)==m["capsule"];assert b==(R/"scalar-casts-originals.zip").read_bytes()
with zipfile.ZipFile(io.BytesIO(b)) as z:
 assert len(z.infolist())==5
 for row in m["inputs"]["members"]:
  v=z.read(row["path"]);assert pin(v)=={k:row[k] for k in ("bytes","sha256","git_blob")};assert z.getinfo(row["path"]).CRC==row["crc32"]
 assert json.loads(z.read("INPUTS.json"))==m["inputs"]
r={"passed":True,"public_commit":C,"parts":5,"capsule":pin(b),"original_members":4,"all_member_bytes_crc_sha256_git_equal":True,"all_public_parts_equal_local_capsule":True,"product_execution":False}
o=(json.dumps(r,indent=2,sort_keys=True)+"\n").encode();(R/"PUBLIC_READBACK.json").write_bytes(o);print(json.dumps({"result":r,"pin":pin(o)}))
