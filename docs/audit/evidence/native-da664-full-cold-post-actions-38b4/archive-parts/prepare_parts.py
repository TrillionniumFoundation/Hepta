import hashlib,json,pathlib
R=pathlib.Path("/tmp/native1913-da664-fullcold-originals-49550659308-v3")
O=pathlib.Path("/tmp/native-da664-full-archive-parts-v1");O.mkdir(exist_ok=False)
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
p=R/"original.zip";st=p.stat();parts=[];whole=hashlib.sha256();g=hashlib.sha1(b"blob 212372123\0");at=0
with p.open("rb") as f:
 while True:
  b=f.read(6291456)
  if not b:break
  parts.append({"path":"part-%03d.bin"%len(parts),"offset":at,**pin(b)});at+=len(b);whole.update(b);g.update(b)
assert at==212372123 and whole.hexdigest()=="4fb961040678fbca6622ca893dce5b29f84443601d53fa491aa8aa556f9d3455" and g.hexdigest()=="bcf5534505ea02a13b777db70e33ca9413df7cf9"
fields=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns");assert [getattr(st,k) for k in fields]==[getattr(p.stat(),k) for k in fields]
mr=(R/"MANIFEST.json").read_bytes();m=json.loads(mr);assert len(m["members"])==2031 and sum(x["bytes"] for x in m["members"])==895021693
result={"schema":"hepta.original-full-cold-failure-archive-transport.v1","run_id":49550659308,"job_id":152563720593,"artifact_id":16887431522,"original_archive":{"bytes":at,"sha256":whole.hexdigest(),"git_blob":g.hexdigest()},"parts":parts,"original_member_manifest":pin(mr)|{"members":2031,"expanded_bytes":895021693},"product_execution":False,"business_gate_repeated":False,"local_original_stamp":{k:getattr(st,k) for k in fields}}
raw=(json.dumps(result,indent=2,sort_keys=True)+"\n").encode();(O/"MANIFEST.json").write_bytes(raw);print(raw.decode(),end="")
