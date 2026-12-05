"""Retain every byte of one fixed official F31 Source49 artifact; no member executes."""
from pathlib import Path, PurePosixPath
import hashlib, json, os, stat, subprocess, sys, time, zipfile, zlib
BASE=Path("/home/alex/HeptaRuntimeTasks/hia-f31-source49-original-retention-a0c846c577cc-v1")
ARTIFACT={"id":15908498502,"bytes":9091301,"sha256":"bcc7ecdd574696de2bdab261ad0adcffdff6e15616934c9ee7f4512ce6d6c39d"}
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def wire(value):return (json.dumps(value,indent=2,sort_keys=True,ensure_ascii=True,allow_nan=False)+"\n").encode()
def save(name,raw):
 path=BASE/name
 with path.open("xb") as out:
  assert out.write(raw)==len(raw);out.flush();os.fsync(out.fileno())
 assert path.read_bytes()==raw
 return pin(raw)
def attrs(path):
 s=path.lstat()
 return {k:str(getattr(s,k)) for k in ("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")}
def main():
 started=time.monotonic_ns()
 assert not BASE.exists(),"new private output required"
 BASE.mkdir(mode=0o700)
 (BASE/"raw").mkdir(mode=0o700)
 source=sys.stdin.buffer.read()
 assert source.decode("utf-8")==sys.orig_argv[-1],"actual -c/stdin source mismatch"
 source_pin=save("reader.py",source)
 report={"schema":"hepta.f31.source49.original-complete-data-read.v1","run":47455748971,"job":145468641285,"head":"d21c6f7e9d1ff317a58124d03a3cc5c66e8ddd95","artifact":ARTIFACT,"passed":False,"archive_members_executed":False,"original_gate_result_changed":False,"reader":source_pin}
 try:
  command=["/usr/bin/gh","api","repos/TrillionniumFoundation/Hepta/actions/artifacts/15908498502/zip"]
  report["download_command"]=command
  target=BASE/"original.zip"
  with target.open("xb") as out:
   result=subprocess.run(command,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.PIPE,timeout=120,check=False)
   out.flush();os.fsync(out.fileno())
  report["download_returncode"]=result.returncode
  report["download_stderr"]=save("download.stderr",result.stderr)
  assert result.returncode==0,"normal GitHub artifact download failed"
  raw=target.read_bytes()
  assert len(raw)==ARTIFACT["bytes"] and hashlib.sha256(raw).hexdigest()==ARTIFACT["sha256"],"official archive digest mismatch"
  report["archive"]=pin(raw)
  before=attrs(target)
  rows=[];seen=set()
  with zipfile.ZipFile(target) as archive:
   entries=archive.infolist()
   assert 0<len(entries)<=100000
   assert sum(item.file_size for item in entries)<=512<<20
   for index,info in enumerate(entries):
    path=PurePosixPath(info.filename)
    assert not path.is_absolute() and all(part not in ("",".","..") for part in path.parts)
    assert "\\" not in info.filename and "\0" not in info.filename and info.filename not in seen
    assert not info.is_dir() and not info.flag_bits&1
    seen.add(info.filename)
    digest=hashlib.sha256();git=hashlib.sha1(b"blob "+str(info.file_size).encode()+b"\0");crc=0;count=0
    dest=BASE/"raw"/("%05d.bin"%index)
    with archive.open(info) as stream,dest.open("xb") as out:
     while True:
      block=stream.read(1<<20)
      if not block:break
      count+=len(block);assert count<=info.file_size
      digest.update(block);git.update(block);crc=zlib.crc32(block,crc)
      assert out.write(block)==len(block)
     out.flush();os.fsync(out.fileno())
    assert count==info.file_size and crc==info.CRC
    actual={"bytes":count,"sha256":digest.hexdigest(),"git_blob":git.hexdigest()}
    assert pin(dest.read_bytes())==actual
    rows.append({"path":info.filename,"retained_path":str(dest.relative_to(BASE)),**actual,"original_zip_crc32":"%08x"%crc,"compressed_bytes":info.compress_size,"compression":info.compress_type,"header_offset":info.header_offset,"date_time":list(info.date_time),"flag_bits":info.flag_bits,"external_attributes":info.external_attr,"internal_attributes":info.internal_attr,"retained_nine_fields":attrs(dest)})
  assert pin(target.read_bytes())==report["archive"] and attrs(target)==before
  report.update(passed=True,member_count=len(rows),raw_bytes=sum(row["bytes"] for row in rows),all_member_bytes_crc_sha_git_verified=True,all_member_raw_files_fresh_read_equal=True,complete_container_full_reread_equal=True,original_archive_nine_fields_unchanged=True,inventory=save("all-raw-members.json",wire(rows)))
 except BaseException as error:
  report["error"]={"type":type(error).__name__,"message":str(error)}
  raise
 finally:
  report["elapsed_ns"]=str(time.monotonic_ns()-started)
  saved=save("full-readback.json",wire(report))
 print(json.dumps({"passed":report["passed"],"members":report["member_count"],"raw_bytes":report["raw_bytes"],"report":saved,"elapsed_ns":report["elapsed_ns"]}),flush=True)
if __name__=="__main__":main()
