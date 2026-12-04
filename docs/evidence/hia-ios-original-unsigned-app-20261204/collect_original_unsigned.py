import hashlib,json,os,stat,time,zipfile
from pathlib import Path
ROOT=Path("/private/tmp/hia-ios-unsigned-app-20261204-b1359-v2")
ORIGINAL=ROOT/"unsigned-original"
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
assert report["schema"]=="hepta.hia.ios-unsigned-finite-app-build.v1" and report["status"]=="unsigned-app-built"
assert report["built"] is True and report["passed"] is False and report["inputs_unchanged"] is True
assert all(report[k] is False for k in ("native_ios_execution","native_macos_execution","signed_ios_application","physical_device_execution","lan_recovery_qualified"))
assert report["original_main_invocations_during_build"]==0 and report["clang_business_compilations"]==0
assert report["original_parent"]=="7a6cb89c4693261be7b1583f16c5b370b7bff7f3"
assert report["identity_sha256"]=="6183a741817701cca3dbd17a1ce96743804036c73e17611b4c50d8fced16a1e0"
assert len(report["commands"])==6 and all(x["terminal_echild"] is True and x["complete"] is True and x["returncode"]==0 for x in report["commands"])
assert report["hia_text_binding"]["original_text_all_bytes_compared"] is True and report["hia_text_binding"]["actual_mapped_bytes_proved"] is False
assert inventory()==(names,directories)
for row in rows:
 raw,pin=read(ORIGINAL/row["path"])
 assert raw==captured[row["path"]] and pin=={k:v for k,v in row.items() if k!="path"}
assert inventory()==(names,directories)
archive=ROOT/"original-unsigned-complete.zip"
with archive.open("xb") as handle:
 with zipfile.ZipFile(handle,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as pack:
  for row in rows:
   item=zipfile.ZipInfo(row["path"],date_time=(2026,12,4,0,0,0));item.create_system=3;item.external_attr=row["physical"]["st_mode"]<<16;item.compress_type=zipfile.ZIP_DEFLATED
   pack.writestr(item,captured[row["path"]])
 handle.flush();os.fsync(handle.fileno())
archive.chmod(0o400)
raw_zip,zip_pin=read(archive)
with zipfile.ZipFile(archive) as pack:
 assert pack.testzip() is None and sorted(pack.namelist())==names
 for row in rows:
  assert pack.read(row["path"])==captured[row["path"]] and pack.getinfo(row["path"]).external_attr>>16==row["physical"]["st_mode"]
assert inventory()==(names,directories)
document={"schema":"hepta.hia.original-ios-unsigned-artifact-inventory.v1","candidate_commit":"47441a6d4ebc3f06cdc049c10afafbb0d45a59ca","candidate_tree":"9d9e8bed1bc49f6a9765f5aaf0c80a7e805165aa","prepared_parent":"7a6cb89c4693261be7b1583f16c5b370b7bff7f3","original_job":"1a2418a4600-e37d-a0c0","original_request_digest":"0767cb00b5d6fd9725a587b4ec95eec8edb9b0c87f709ff4964107a775975b60","original_request_intent_git_blob":"b5559577c77b5da666912f72127faf49eca5da19","original_root":str(ORIGINAL),"original_file_count":len(rows),"original_bytes":total,"files":rows,"directories":directories,"all_original_bytes_read_twice":True,"original_files_and_directories_unchanged":True,"archive":zip_pin,"collector_target_execution":False,"collector_elapsed_ns":time.monotonic_ns()-start}
data=(json.dumps(document,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode("ascii")
out=ROOT/"original-unsigned-inventory.json"
with out.open("xb") as handle:handle.write(data);handle.flush();os.fsync(handle.fileno())
out.chmod(0o400);assert read(out)[0]==data
root_fd=os.open(ROOT,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
try:os.fsync(root_fd)
finally:os.close(root_fd)
print(json.dumps({"completed":True,"original_files":len(rows),"original_bytes":total,"archive":str(archive),"archive_bytes":zip_pin["bytes"],"archive_sha256":zip_pin["sha256"],"inventory":str(out),"inventory_bytes":len(data),"inventory_sha256":hashlib.sha256(data).hexdigest(),"report_bytes":len(captured["REPORT.json"]),"report_sha256":hashlib.sha256(captured["REPORT.json"]).hexdigest(),"elapsed_seconds":document["collector_elapsed_ns"]/1e9,"collector_target_execution":False},sort_keys=True))
