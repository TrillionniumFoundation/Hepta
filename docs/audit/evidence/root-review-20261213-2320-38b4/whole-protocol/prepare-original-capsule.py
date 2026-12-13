import base64,gzip,hashlib,io,json,os,stat,tarfile,time
from pathlib import Path
ROOT=Path("/home/qian-qi/hia-audit-38b4-20261211/protocol-whole-wire-bom-root-38b4")
SOURCE=ROOT/"source-v1";ATTEMPT=ROOT/"protocol-attempt-v1";SELECTION=ATTEMPT/"selection";EVIDENCE=ATTEMPT/"protocol";OUT=ROOT/"publication-root-v2"
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def capture(path):
 s=path.lstat()
 if not stat.S_ISREG(s.st_mode)or s.st_nlink!=1:raise ValueError("not ordinary")
 b=path.read_bytes();a=path.lstat()
 assert(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(a.st_dev,a.st_ino,a.st_mode,a.st_size,a.st_mtime_ns,a.st_ctime_ns)
 return b
os.umask(0o077)
review=capture(OUT/"ROOT_DATA_RECHECK.json")
assert pin(review)=={"bytes":11001,"sha256":"137837d80ce12353b1b30d477f6c7a250f0e5ade6fa631ef029bf1c263aeac8f"}and json.loads(review)["passed"]is True
outer=json.loads(capture(ATTEMPT/"RESULT.json"));assert outer["passed"]is True
members={str(p.relative_to(ROOT)):p for p in SOURCE.rglob("*")if p.is_file()}
assert len(members)==10
for name in("DRIVER.original.py","FROZEN_COMMAND.json","runtime-config.json","RESULT.json","stdout.log","stderr.log"):members["protocol-attempt-v1/"+name]=ATTEMPT/name
for p in SELECTION.rglob("*"):
 if p.is_file():
  assert "__pycache__"not in p.parts
  members[str(p.relative_to(ROOT))]=p
for name in("status.json","results.jsonl","qualification.json"):members["protocol-attempt-v1/protocol/"+name]=EVIDENCE/name
for i in range(1146):
 for name in("input.bin","reference.stdout","reference.stderr","native.stdout","native.stderr","reference-config.json","native-config.json"):
  rel=f"protocol-attempt-v1/protocol/{i:04d}/{name}";members[rel]=ROOT/rel
for name in("ROOT_DATA_RECHECK.json","CASE_CAPTURES.json"):members[name]=OUT/name
for name in("root-protocol-data-reader-v1.py","root-protocol-data-reader-v2.py"):members["observers/"+name]=ROOT/name
request=Path("/home/qian-qi/hia-audit-38b4-20261211/wire-service-candidate-public-4af1-root-38b4-download-v4/artifact-v2/PROTOCOL_REQUEST.original.json")
members["provenance/PROTOCOL_REQUEST.original.json"]=request
members["provenance/SERVICE_EXTRACTION.original.json"]=request.parent/"RESULT.json"
archive_path=OUT/"original-receipts.tar.gz";manifest={};started=time.monotonic()
with archive_path.open("xb")as dest,gzip.GzipFile(filename="",mode="wb",compresslevel=6,mtime=0,fileobj=dest)as gz,tarfile.open(fileobj=gz,mode="w|",format=tarfile.PAX_FORMAT)as tar:
 for name,path in sorted(members.items()):
  raw=capture(path);info=tarfile.TarInfo(name);info.size=len(raw);info.mode=stat.S_IMODE(path.stat().st_mode);info.mtime=0;info.uid=0;info.gid=0;info.uname="";info.gname=""
  tar.addfile(info,io.BytesIO(raw));manifest[name]={**pin(raw),"mode":info.mode}
archive_raw=capture(archive_path);seen={}
with tarfile.open(fileobj=io.BytesIO(archive_raw),mode="r:gz")as tar:
 for info in tar:
  assert info.isfile()and info.name not in seen and info.name in manifest
  raw=tar.extractfile(info).read();seen[info.name]={**pin(raw),"mode":info.mode}
assert seen==manifest
for name,path in members.items():
 raw=capture(path);assert {**pin(raw),"mode":stat.S_IMODE(path.stat().st_mode)}==manifest[name]
capsule={"schema":"hepta.audit.fixed-wire-bom-protocol-originals.v1","archive":pin(archive_raw),"file":"original-receipts.tar.gz","members":manifest,"member_count":len(manifest),"expanded_bytes":sum(r["bytes"]for r in manifest.values()),"all_members_read_back":True,"original_job":"1a271919da2-10ced-15359","native_services_reexecuted":False,"private_owned_state_trees_excluded":True,"complete_case_inputs_outputs_and_configs_included":True}
capsule_raw=(json.dumps(capsule,sort_keys=True,indent=2)+"\n").encode();(OUT/"CAPSULE.json").write_bytes(capsule_raw)
capsule_gz=gzip.compress(capsule_raw,mtime=0);(OUT/"CAPSULE.json.gz").write_bytes(capsule_gz)
parts=OUT/"transport-parts";parts.mkdir(mode=0o700);part_index={}
for kind,raw in(("archive",archive_raw),("capsule",capsule_raw),("reader",capture(SELECTION/"INDEPENDENT_READBACK.json"))):
 text=base64.b64encode(raw).decode();rows=[]
 for at in range(0,len(text),32768):
  name=f"{kind}.{at//32768:04d}.b64";data=text[at:at+32768].encode();(parts/name).write_bytes(data);rows.append({"name":name,**pin(data)})
 part_index[kind]={"original":pin(raw),"base64_bytes":len(text),"parts":rows}
summary={"schema":"hepta.audit.fixed-wire-bom-publication-summary.v1","passed":True,"count":1146,"failed":0,"actual_seconds":outer["seconds"],"original_result":pin(capture(ATTEMPT/"RESULT.json")),"independent_data_review":pin(review),"archive":pin(archive_raw),"capsule":pin(capsule_raw),"capsule_gzip":pin(capsule_gz),"member_count":len(manifest),"expanded_bytes":capsule["expanded_bytes"],"native_services_reexecuted":False,"all_original_source_and_case_files_after_unchanged":True,"archive_seconds":time.monotonic()-started,"transport":part_index}
summary_raw=(json.dumps(summary,sort_keys=True,indent=2)+"\n").encode();(OUT/"SUMMARY.json").write_bytes(summary_raw)
print(json.dumps({**{k:v for k,v in summary.items()if k!="transport"},"summary":pin(summary_raw),"part_counts":{k:len(v["parts"])for k,v in part_index.items()}},sort_keys=True),flush=True)
