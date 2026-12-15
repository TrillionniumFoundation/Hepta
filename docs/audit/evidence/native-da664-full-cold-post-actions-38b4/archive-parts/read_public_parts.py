import concurrent.futures,hashlib,io,json,pathlib,urllib.request,zipfile
R=pathlib.Path("/tmp/native-da664-full-archive-parts-v1")
C="2881a1334c9287378f3b040d82988c94efa5e7e9"
B="https://raw.githubusercontent.com/TrillionniumFoundation/Hepta/"+C+"/docs/audit/evidence/native-da664-full-cold-post-actions-38b4/archive-parts/"
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def fetch(n):
 with urllib.request.urlopen(B+n,timeout=60) as f:return f.read()
raw=fetch("MANIFEST.json");assert raw==(R/"MANIFEST.json").read_bytes();m=json.loads(raw)
def read(row):
 b=fetch(row["path"]);assert pin(b)=={k:row[k] for k in ("bytes","sha256","git_blob")};return b
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as e:parts=list(e.map(read,m["parts"]))
at=0
for r,b in zip(m["parts"],parts,strict=True):assert r["offset"]==at;at+=len(b)
whole=b"".join(parts);assert pin(whole)==m["original_archive"]
p=pathlib.Path("/tmp/native1913-da664-fullcold-originals-49550659308-v3/original.zip")
with p.open("rb") as f:
 for at in range(0,len(whole),1048576):assert f.read(1048576)==whole[at:at+1048576]
 assert not f.read(1)
assert all(getattr(p.stat(),k)==v for k,v in m["local_original_stamp"].items())
raw=fetch("ORIGINAL_MEMBER_MANIFEST.json");assert pin(raw)=={k:m["original_member_manifest"][k] for k in ("bytes","sha256","git_blob")};rows=json.loads(raw)["members"];expected={r["path"]:r for r in rows};assert len(rows)==len(expected)==2031
total=0
with zipfile.ZipFile(io.BytesIO(whole)) as z:
 assert len(z.infolist())==2031 and set(z.namelist())==set(expected)
 for i in z.infolist():
  b=z.read(i);r=expected[i.filename];assert pin(b)=={k:r[k] for k in ("bytes","sha256","git_blob")};assert i.CRC==r["crc32"] and i.compress_size==r["compressed_bytes"] and i.external_attr==r["archive_mode"];total+=len(b)
assert total==895021693
o={"passed":True,"public_commit":C,"parts":34,"archive":m["original_archive"],"members":2031,"expanded_bytes":total,"all_parts_and_members_full_bytes_crc_sha256_git_equal":True,"local_original_bytes_and_physical_stamp_unchanged":True,"product_execution":False,"original_fullcold_result":"FAIL_180_SECOND_DEADLINE"}
b=(json.dumps(o,indent=2,sort_keys=True)+"\n").encode();(R/"PUBLIC_READBACK.json").write_bytes(b);print(json.dumps({"result":o,"pin":pin(b)}))
