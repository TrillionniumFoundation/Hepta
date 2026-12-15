import hashlib,json,pathlib,sys,urllib.request,zipfile
R=pathlib.Path("/tmp/native1913-frontend19-originals-v1");assert not R.exists();R.mkdir()
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
with urllib.request.urlopen(sys.argv[1],timeout=60) as f:b=f.read()
assert len(b)==2060883 and hashlib.sha256(b).hexdigest()=="d4aa4c7323c19a2408dd74e026e05902cdff07570472f05d487ec0529cc59c01"
(R/"original.zip").write_bytes(b);rows=[]
with zipfile.ZipFile(R/"original.zip") as z:
 assert len({i.filename for i in z.infolist()})==len(z.infolist())
 for i in z.infolist():
  p=pathlib.PurePosixPath(i.filename);assert not p.is_absolute() and ".." not in p.parts and not i.is_dir()
  raw=z.read(i);d=R/"members"/i.filename;d.parent.mkdir(parents=True,exist_ok=True);d.write_bytes(raw)
  rows.append({"path":i.filename,**pin(raw),"crc32":i.CRC,"compressed_bytes":i.compress_size,"archive_mode":i.external_attr})
m={"schema":"hepta.exact-source19-original-artifact-readback.v1","run_id":49565808533,"job_id":152617576231,"artifact_id":16893975900,"archive":pin(b),"members":rows,"member_count":len(rows),"expanded_bytes":sum(r["bytes"] for r in rows),"product_execution":False}
raw=(json.dumps(m,indent=2,sort_keys=True)+"\n").encode();(R/"MANIFEST.json").write_bytes(raw)
print(json.dumps({"root":str(R),"manifest":pin(raw),"archive":pin(b),"members":[{"path":r["path"],"bytes":r["bytes"],"git_blob":r["git_blob"]} for r in rows]}))
