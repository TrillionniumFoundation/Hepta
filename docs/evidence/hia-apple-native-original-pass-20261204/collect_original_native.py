import hashlib,json,os,stat,time,zipfile
from pathlib import Path
ROOT=Path("/private/tmp/hia-apple-direct-20261204-b1359-v3")
ORIGINAL=ROOT/"native-original"
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
def stamp(s): return {k:getattr(s,k) for k in FIELDS}
def read(path,limit=128<<20):
 fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  before=os.fstat(fd)
  assert stat.S_ISREG(before.st_mode) and 0<=before.st_size<=limit
  pieces=[];remaining=before.st_size+1
  while remaining:
   piece=os.read(fd,min(remaining,65536))
   if not piece: break
   pieces.append(piece);remaining-=len(piece)
  raw=b"".join(pieces);pin=stamp(before)
  assert len(raw)==before.st_size and pin==stamp(os.fstat(fd))==stamp(path.lstat())
  return raw,{"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"physical":pin}
 finally: os.close(fd)
def inventory():
 files=[];directories=[]
 assert ORIGINAL.resolve(strict=True)==ORIGINAL
 for base,dirs,leaves in os.walk(ORIGINAL,followlinks=False):
  path=Path(base);info=path.lstat()
  assert stat.S_ISDIR(info.st_mode)
  assert all(not (path/name).is_symlink() for name in dirs+leaves)
  directories.append({"path":str(path.relative_to(ORIGINAL)),"names":sorted(dirs+leaves),"physical":stamp(info)})
  files.extend(str((path/name).relative_to(ORIGINAL)) for name in leaves)
 return sorted(files),sorted(directories,key=lambda x:x["path"])
start=time.monotonic_ns()
names,directories=inventory()
assert 1<=len(names)<=10000 and "REPORT.json" in names
captured={};rows=[];total=0
for name in names:
 raw,pin=read(ORIGINAL/name);captured[name]=raw;rows.append({"path":name,**pin});total+=len(raw)
 assert total<=256<<20
report=json.loads(captured["REPORT.json"])
assert report["schema"]=="hepta.hia.direct-apple-aarch64-native-finite.v1"
assert report["passed"] is True and report["native_macos_execution"] is True and report["native_ios_execution"] is False
assert report["status"]=="finite-native-macos-pass" and report["inputs_unchanged"] is True
assert report["prepared_bundle_sha256"]=="f25d17b0579a397b39f8cc225331b49f422f22b283bd814488b4290edb57e48a"
assert len(report["results"])==36 and len(report["commands"])==111
assert all(x["terminal_echild"] is True and x["complete"] is True for x in report["commands"])
assert report["input_before"]==report["input_after"] and report["tool_before"]==report["tool_after"]
assert report["positive_calls"]==447 and report["expected_trap_processes"]==25 and report["observer_negatives"]==2
assert inventory()==(names,directories)
for row in rows:
 raw,pin=read(ORIGINAL/row["path"])
 assert raw==captured[row["path"]] and pin=={k:v for k,v in row.items() if k!="path"}
assert inventory()==(names,directories)
archive=ROOT/"original-native-complete.zip"
with archive.open("xb") as handle:
 with zipfile.ZipFile(handle,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as pack:
  for row in rows:
   item=zipfile.ZipInfo(row["path"],date_time=(2026,12,4,0,0,0))
   item.create_system=3;item.external_attr=row["physical"]["st_mode"]<<16;item.compress_type=zipfile.ZIP_DEFLATED
   pack.writestr(item,captured[row["path"]])
 handle.flush();os.fsync(handle.fileno())
archive.chmod(0o400)
raw_zip,zip_pin=read(archive)
with zipfile.ZipFile(archive) as pack:
 assert pack.testzip() is None and sorted(pack.namelist())==names
 for row in rows:
  assert pack.read(row["path"])==captured[row["path"]]
  assert pack.getinfo(row["path"]).external_attr>>16==row["physical"]["st_mode"]
assert inventory()==(names,directories)
document={"schema":"hepta.hia.original-native-artifact-inventory.v1","candidate_commit":"e6d538f82ad201d3dd432435c3053c69f732eb84","candidate_tree":"f1dd1673a1ebfa144ddd25231c78db6a1935c7b4","original_job":"1a24179ec38-e37d-9f67","original_request_digest":"9118341f73e346371c6669f9104008882fdc7edbb8387cf5fa39a20cd0e7b924","original_request_intent_git_blob":"6ce2e5c1279bcf6e760df8362034b0d9390bc822","original_root":str(ORIGINAL),"original_file_count":len(rows),"original_bytes":total,"files":rows,"directories":directories,"all_original_bytes_read_twice":True,"original_files_and_directories_unchanged":True,"archive":zip_pin,"collector_target_execution":False,"collector_elapsed_ns":time.monotonic_ns()-start}
data=(json.dumps(document,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode("ascii")
out=ROOT/"original-native-inventory.json"
with out.open("xb") as handle: handle.write(data);handle.flush();os.fsync(handle.fileno())
out.chmod(0o400)
assert read(out)[0]==data
root_fd=os.open(ROOT,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
try:os.fsync(root_fd)
finally:os.close(root_fd)
print(json.dumps({"completed":True,"original_files":len(rows),"original_bytes":total,"archive":str(archive),"archive_bytes":zip_pin["bytes"],"archive_sha256":zip_pin["sha256"],"inventory":str(out),"inventory_bytes":len(data),"inventory_sha256":hashlib.sha256(data).hexdigest(),"report_bytes":len(captured["REPORT.json"]),"report_sha256":hashlib.sha256(captured["REPORT.json"]).hexdigest(),"elapsed_seconds":document["collector_elapsed_ns"]/1e9,"collector_target_execution":False},sort_keys=True))
