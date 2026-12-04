"""Archive completed source-only gate data; never execute any archived member."""
from pathlib import Path
import base64,gzip,hashlib,json,os,stat,time,zipfile,zlib
base=Path("/home/qian-qi/HeptaRuntimeTasks/hia-independent-vm-blocks-a0c846c577cc-v2")
root=base/"source48-complete-v2"
out=base/"source48-archive-v2"
out.mkdir(mode=0o700,exist_ok=False)
(out/"carriers").mkdir(mode=0o700)
terminal=json.loads((root/"report.json").read_text())
assert terminal["status"]=="PASS_COMPLETE_ORIGINAL_GATE" and terminal["returncode"]==0 and terminal["source_stable"]
assert hashlib.sha256((root/"complete.log").read_bytes()).hexdigest()==terminal["complete_log"]["sha256"]
relation=json.loads((base/"source-relation.json").read_text())
source=base/"source"
expected={row["path"]:row["after"]["sha256"] for row in relation["files"]}
def source_pin():return {name:hashlib.sha256((source/name).read_bytes()).hexdigest() for name in sorted(expected)}
before=source_pin();assert before==expected
def stamp(p):
 st=p.stat(follow_symlinks=False)
 assert stat.S_ISREG(st.st_mode) and st.st_nlink==1
 return (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns,stat.S_IMODE(st.st_mode))
paths=sorted(p for p in root.rglob("*") if p.is_file() or p.is_symlink())
records=[];selected=[];started=time.monotonic()
archive_path=out/"source48-complete-v2.zip"
with zipfile.ZipFile(archive_path,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as archive:
 for path in paths:
  identity=stamp(path);name=path.relative_to(root).as_posix();size=identity[2]
  choose=(path.suffix==".json" and size<=8*1024*1024 or path.name=="progress.jsonl" or path.suffix==".log" or path.name=="original-workflow-payload.py.txt" or path.name=="all-diffs.jsonl")
  h=hashlib.sha256();g=hashlib.sha1(b"blob "+str(size).encode()+b"\0");crc=0;count=0;chunks=[] if choose else None
  info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=identity[5]<<16;info.file_size=size
  with path.open("rb") as stream,archive.open(info,"w") as target:
   while block:=stream.read(65536):
    target.write(block);h.update(block);g.update(block);crc=zlib.crc32(block,crc);count+=len(block)
    if choose:chunks.append(block)
  assert count==size and stamp(path)==identity
  row={"path":name,"bytes":count,"sha256":h.hexdigest(),"git_blob":g.hexdigest(),"crc32":format(crc&0xffffffff,"08x"),"source_stat":list(identity)}
  records.append(row)
  if choose:
   raw=b"".join(chunks)
   item={k:row[k] for k in ("path","bytes","sha256","git_blob","crc32")}
   item["gzip_base64"]=base64.b64encode(gzip.compress(raw,compresslevel=6,mtime=0)).decode("ascii")
   selected.append(item)
os.chmod(archive_path,0o600)
byname={row["path"]:row for row in records}
with zipfile.ZipFile(archive_path) as archive:
 assert archive.namelist()==[row["path"] for row in records]
 for info in archive.infolist():
  row=byname[info.filename];h=hashlib.sha256();size=0
  with archive.open(info) as stream:
   while block:=stream.read(65536):h.update(block);size+=len(block)
  assert size==row["bytes"] and h.hexdigest()==row["sha256"] and format(info.CRC,"08x")==row["crc32"]
  row["full_archive_crc_and_sha_verified"]=True
for item in selected:item["full_crc_verified"]=True
after=source_pin();assert after==before
def encoded(value):return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
def write(path,raw):
 with path.open("xb") as stream:stream.write(raw)
 os.chmod(path,0o600)
 return {"path":str(path),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
inventory=write(out/"all-inventory.json",encoded(records))
carriers=[];batch=[]
def flush():
 if not batch:return
 content=encoded({"schema":"hepta.hia.selected-member-carrier.v1","artifact":"owned-independent-vm-source48-v2","selected":batch})
 path=out/"carriers"/("part-%03d.json"%len(carriers))
 carriers.append({**write(path,content),"members":len(batch)})
 batch.clear()
for item in selected:
 proposed=encoded({"schema":"hepta.hia.selected-member-carrier.v1","artifact":"owned-independent-vm-source48-v2","selected":[*batch,item]})
 if len(proposed)>500000 and batch:flush()
 if len(encoded({"selected":[item]}))>900000:raise ValueError("selected member exceeds bounded carrier")
 batch.append(item)
flush()
selected_metadata=[{k:v for k,v in item.items() if k!="gzip_base64"} for item in selected]
selection=write(out/"selected-index.json",encoded(selected_metadata))
carrier_index=write(out/"carrier-index.json",encoded(carriers))
h=hashlib.sha256()
with archive_path.open("rb") as stream:
 while block:=stream.read(1048576):h.update(block)
report={"schema":"hepta.hia.completed-source48-full-data-archive.v2","source_head":relation["source_head"],"source_before":before,"source_after":after,"source_stable":before==after,"original_gate_report":terminal,"zip":{"path":str(archive_path),"bytes":archive_path.stat().st_size,"sha256":h.hexdigest(),"container_timestamps":"fixed ZIP epoch; original source inode/size/time/mode retained in all-inventory"},"all_members":len(records),"all_decoded_bytes":sum(row["bytes"] for row in records),"all_member_crc_sha_verified":True,"inventory":inventory,"selected_complete_members":len(selected_metadata),"selected_decoded_bytes":sum(row["bytes"] for row in selected_metadata),"selection":selection,"carriers":carriers,"carrier_index":carrier_index,"archive_seconds":time.monotonic()-started,"archived_content_executed":False,"native_code_executed":False,"gate_files_modified":False}
report_file=write(out/"archive-report.json",encoded(report))
print(json.dumps({"archive":report["zip"],"all_members":report["all_members"],"all_decoded_bytes":report["all_decoded_bytes"],"selected_members":report["selected_complete_members"],"selected_bytes":report["selected_decoded_bytes"],"carriers":carriers,"report":report_file,"archive_seconds":report["archive_seconds"],"artifact_executed":False},sort_keys=True),flush=True)
