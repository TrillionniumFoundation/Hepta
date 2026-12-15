"""Inspect only the exact available prefix of the original XZ capsule.

No HIA/native code is executed. A partial member is never treated as a complete
logical input. The missing compressed suffix is not supplied or guessed.
"""
import hashlib,io,json,lzma,os,pathlib,shutil,stat,tarfile,time,traceback
ROOT=pathlib.Path("/tmp/platform-capsule-data-recovery-38b4-v1")
SOURCE_PREFIX="native-source-export/run/source/"
def pin(b):
 return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def encoded(v):return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
inventory_raw=(ROOT/"INVENTORY.json").read_bytes()
assert pin(inventory_raw)["sha256"]=="d608d7e5763f3bbe03d05e2103568a443cdeafd1f08cdfbda81711a82663bff3"
inventory=json.loads(inventory_raw)
index_raw=(ROOT/"ORIGINAL_PARTS.json").read_bytes()
assert pin(index_raw)["git_blob"]=="899d9258cb74f2a7bb052417ee423615242f91af"
index=json.loads(index_raw)
assert len(index["parts"])==31 and {r["index"] for r in index["parts"]}==set(range(30))|{33}
pieces={};part_reads=[]
def identity(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
for row in index["parts"]:
 p=ROOT/"parts"/("part-"+str(row["index"]).zfill(3)+".bin")
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  before=os.fstat(fd);assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==os.getuid()
  raw=os.read(fd,row["bytes"]+1);after=os.fstat(fd)
  assert identity(before)==identity(after)==identity(p.lstat())
 finally:os.close(fd)
 actual=pin(raw);assert actual=={k:row[k] for k in actual},row["index"]
 pieces[row["index"]]=raw;part_reads.append({"index":row["index"],**actual})
prefix=b"".join(pieces[i] for i in range(30))
assert len(prefix)==30*1048576
assert shutil.disk_usage(ROOT).free>=sum(r["bytes"] for n,r in inventory["files"].items() if not n.startswith(SOURCE_PREFIX))+256*1024*1024
class PrefixXZ:
 def __init__(self,raw):
  self.raw=raw;self.cursor=0;self.buffer=bytearray();self.decoder=lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
  self.output_count=0;self.delivered=0;self.exhausted=False
 def read(self,n):
  assert isinstance(n,int) and 0<n<=1048576,n
  while len(self.buffer)<n and not self.exhausted:
   if self.decoder.eof:
    self.exhausted=True;break
   if self.decoder.needs_input:
    if self.cursor==len(self.raw):
     self.exhausted=True;break
    data=self.raw[self.cursor:self.cursor+65536];self.cursor+=len(data)
   else:data=b""
   out=self.decoder.decompress(data,max_length=max(65536,n-len(self.buffer)))
   self.output_count+=len(out);assert self.output_count<inventory["total_bytes"]+16*1024*1024
   self.buffer.extend(out)
  result=bytes(self.buffer[:n]);del self.buffer[:n];self.delivered+=len(result)
  return result
stream=PrefixXZ(prefix);root=ROOT/"prefix-recovered"
root.mkdir(mode=0o700)
result={"schema":"hepta.audit.old1889-original-compressed-prefix-layout.v1","status":"RUNNING",
 "complete_capsule_reconstructed":False,"native_executed":False,"qualification_transferred":False,
 "inventory":pin(inventory_raw),"original_capsule":inventory["archive"],"compressed_prefix":pin(prefix),
 "public_parts_checked":part_reads,"complete_members":[],"partial_member":None}
started=time.monotonic()
try:
 with tarfile.open(fileobj=stream,mode="r|") as archive:
  for member in archive:
   assert member.isfile() and not member.issym() and not member.islnk()
   assert member.name.startswith("retained/")
   name=member.name[len("retained/"):]
   assert name in inventory["files"] and name not in {r["path"] for r in result["complete_members"]}
   expected=inventory["files"][name]
   assert member.size==expected["bytes"] and member.mode==expected["mode"]
   assert member.uid==member.gid==member.mtime==0 and member.uname==member.gname==""
   digest=hashlib.sha256();blob=hashlib.sha1(b"blob "+str(member.size).encode()+b"\0")
   count=0;target=None;f=None
   if not name.startswith(SOURCE_PREFIX):
    target=root/(name+".partial");target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    f=target.open("xb")
   try:
    while count<member.size:
     raw=archive.fileobj.read(min(65536,member.size-count))
     if not raw:break
     count+=len(raw);digest.update(raw);blob.update(raw)
     if f is not None:f.write(raw)
   finally:
    if f is not None:f.flush();os.fsync(f.fileno());f.close()
   row={"path":name,"tar_offset":member.offset,"data_offset":member.offset_data,"expected_bytes":member.size,
        "bytes":count,"sha256":digest.hexdigest(),"tar_mode":member.mode,"pax_headers":member.pax_headers}
   if count!=member.size:
    row["complete"]=False
    if target is not None:row["retained_partial"]=str(target)
    result["partial_member"]=row
    break
   assert digest.hexdigest()==expected["sha256"],name
   row.update(complete=True,git_blob=blob.hexdigest(),matches_original_inventory=True)
   if target is not None:
    final=target.with_name(target.name[:-len(".partial")])
    target.rename(final);os.chmod(final,0o400);row["retained_complete"]=str(final)
   result["complete_members"].append(row)
   if len(result["complete_members"])<=8:print(json.dumps({"completed":name,"bytes":count}),flush=True)
 result.update(status="PREFIX_LAYOUT_OBSERVED",
  complete_non_source=[r["path"] for r in result["complete_members"] if not r["path"].startswith(SOURCE_PREFIX)],
  complete_source_count=sum(r["path"].startswith(SOURCE_PREFIX) for r in result["complete_members"]),
  all_original_non_source_inputs_recovered=sum(not r["path"].startswith(SOURCE_PREFIX) for r in result["complete_members"])==8,
  xz_stream_complete=stream.decoder.eof,xz_check=stream.decoder.check,
  compressed_bytes_consumed=stream.cursor,decompressed_bytes_emitted=stream.output_count,
  uncompressed_bytes_delivered=stream.delivered,
  all_missing_bytes_known_from_public_source=False)
 assert not result["xz_stream_complete"],"Original capsule unexpectedly shorter than original 63813660 bytes"
except BaseException:
 result.update(status="READER_ERROR",error=traceback.format_exc())
 raise
finally:
 result["seconds"]=time.monotonic()-started
 raw=encoded(result);(ROOT/"PREFIX_LAYOUT.json").write_bytes(raw)
 print(json.dumps({"status":result["status"],"complete_members":len(result["complete_members"]),
  "complete_non_source":result.get("complete_non_source"),"partial_member":result["partial_member"],
  "result":str(ROOT/"PREFIX_LAYOUT.json"),**pin(raw)},sort_keys=True),flush=True)
