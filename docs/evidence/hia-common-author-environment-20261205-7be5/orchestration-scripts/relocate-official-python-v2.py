#!/usr/bin/env python3
"""Relocate only official CPython ELF library-search strings in a private copy."""
from pathlib import Path
from hashlib import sha256
import json,os,shutil,stat,struct,subprocess,time,traceback
ROOT=Path("/home/qq/hia-release-7be5b2c0120d")
ORIGINAL=ROOT/"python-3.12.14-official-v1/runtime"
OUT=ROOT/"python-3.12.14-relocated-v2"
OUT.mkdir(mode=0o700)
TARGET=OUT/"runtime"
OLD_PREFIX="/opt/hostedtoolcache/Python/3.12.14/x64"
original_report=json.loads((ROOT/"python-3.12.14-official-v1/report.json").read_bytes())
assert original_report["passed"] and original_report["downloaded"]==original_report["expected"]
report={"schema":"hia.private-relocated-official-python.v1","passed":False,
 "source_repository":"actions/python-versions","release_tag":original_report["release_tag"],
 "expected":original_report["expected"],"downloaded":original_report["downloaded"],
 "original_preparation_report":str(ROOT/"python-3.12.14-official-v1/report.json"),
 "original_runtime":str(ORIGINAL),"runtime":str(TARGET),
 "started_unix_ns":time.time_ns(),"original_files_unchanged":False,
 "production_source_or_checks_changed":False,"native_child_environment_relaxed":False,
 "executable_load_segments_changed":False,"changes":[]}
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
def save():(OUT/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
def elflayout(raw):
 assert raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",raw,18)[0]==62
 phoff=struct.unpack_from("<Q",raw,32)[0]
 phsize,phnum=struct.unpack_from("<2H",raw,54)
 assert phsize==56 and phnum<1000 and phoff+phsize*phnum<=len(raw)
 ph=[struct.unpack_from("<IIQQQQQQ",raw,phoff+i*phsize) for i in range(phnum)]
 loads=[p for p in ph if p[0]==1]
 for p in loads:assert p[2]+p[5]<=len(raw)
 dynamic=[p for p in ph if p[0]==2]
 if not dynamic:return loads,{},[]
 assert len(dynamic)==1
 p=dynamic[0];assert p[5]%16==0
 entries=[]
 for at in range(p[2],p[2]+p[5],16):
  tag,value=struct.unpack_from("<qQ",raw,at)
  if tag==0:break
  entries.append((tag,value))
 tables=[value for tag,value in entries if tag==5]
 assert len(tables)==1
 strva=tables[0]
 segments=[p for p in loads if p[3]<=strva<p[3]+p[5]]
 assert len(segments)==1
 seg=segments[0];strbase=seg[2]+strva-seg[3]
 def text(offset):
  at=strbase+offset;end=raw.index(0,at)
  return at,end,raw[at:end].decode("utf-8")
 names=[(tag,text(value)[2]) for tag,value in entries if tag in (1,14)]
 paths=[(tag,*text(value)) for tag,value in entries if tag in (15,29)]
 return loads,{"needed_soname":names,"paths":paths},entries
save()
try:
 shutil.copytree(ORIGINAL,TARGET,symlinks=True)
 original_rows=[];changed=[]
 for source in sorted(ORIGINAL.rglob("*")):
  rel=source.relative_to(ORIGINAL);destination=TARGET/rel
  if source.is_symlink():
   assert destination.is_symlink() and os.readlink(destination)==os.readlink(source)
   original_rows.append({"path":rel.as_posix(),"symlink":os.readlink(source)})
   continue
  info=source.stat()
  if stat.S_ISDIR(info.st_mode):continue
  assert stat.S_ISREG(info.st_mode) and info.st_nlink==1,rel
  raw=source.read_bytes()
  assert destination.read_bytes()==raw and stat.S_IMODE(destination.stat().st_mode)==stat.S_IMODE(info.st_mode)
  row={"path":rel.as_posix(),**pin(raw),"mode":stat.S_IMODE(info.st_mode)}
  original_rows.append(row)
  # CPython ships relocatable .o files as well as data fixtures. Only actual
  # x86-64 executable/shared runtime images have a loader search path.
  if (raw[:6]!=b"\x7fELF\x02\x01" or len(raw)<64
      or struct.unpack_from("<H",raw,18)[0]!=62
      or struct.unpack_from("<H",raw,16)[0] not in (2,3)):
   continue
  loads,layout,_=elflayout(raw)
  updates=[]
  for tag,start,end,old in layout.get("paths",[]):
   parts=old.split(":");newparts=[]
   for part in parts:
    if part==OLD_PREFIX or part.startswith(OLD_PREFIX+"/"):
     relative=part[len(OLD_PREFIX):].lstrip("/")
     target=(TARGET/relative)
     assert target.is_dir(),(rel,part)
     fragment=os.path.relpath(target,destination.parent)
     newparts.append("$ORIGIN" if fragment=="." else "$ORIGIN/"+fragment)
    else:newparts.append(part)
   new=":".join(newparts).encode("utf-8")
   if new==old.encode():continue
   assert len(new)<=end-start,(rel,old,new)
   assert any(p[2]<=start and end<p[2]+p[5] and not p[1]&1 for p in loads),(rel,start)
   assert not any(p[1]&1 and start<p[2]+p[5] and end>=p[2] for p in loads)
   updates.append((start,end,old,new))
  if not updates:continue
  data=bytearray(raw)
  spans=set()
  for start,end,old,new in updates:
   assert not any(a<=end and start<=b for a,b in spans)
   spans.add((start,end));data[start:end+1]=new+b"\0"*(end-start+1-len(new))
  updated=bytes(data);assert len(updated)==len(raw)
  after_loads,after,_=elflayout(updated)
  assert loads==after_loads and layout["needed_soname"]==after["needed_soname"]
  code_segments=[]
  for p in loads:
   if p[1]&1:
    before=raw[p[2]:p[2]+p[5]];after_code=updated[p[2]:p[2]+p[5]]
    assert before==after_code
    code_segments.append({"file_offset":p[2],**pin(before)})
  assert all(raw[i]==updated[i] or any(a<=i<=b for a,b in spans) for i in range(len(raw)))
  temp=destination.with_name(destination.name+".relocated.pending")
  with temp.open("xb") as f:f.write(updated);f.flush();os.fsync(f.fileno())
  temp.chmod(stat.S_IMODE(info.st_mode));os.replace(temp,destination)
  change={"path":rel.as_posix(),"original":pin(raw),"relocated":pin(updated),
   "changes":[{"offset":a,"old":old,"new":new.decode()} for a,b,old,new in updates],
   "executable_load_segments":code_segments,"all_executable_load_segment_bytes_identical":True,
   "needed_and_soname_unchanged":True}
  changed.append(change)
 report["changes"]=changed
 assert any(x["path"]=="bin/python3.12" for x in changed)
 for row in original_rows:
  p=ORIGINAL/row["path"]
  if "symlink" in row:assert p.is_symlink() and os.readlink(p)==row["symlink"]
  else:assert pin(p.read_bytes())=={k:row[k] for k in ("bytes","sha256")}
 inventory=(OUT/"original-file-inventory.json")
 inventory.write_text(json.dumps(original_rows,indent=2,sort_keys=True)+"\n")
 report["original_file_inventory"]=pin(inventory.read_bytes());report["original_member_count"]=len(original_rows)
 report["original_files_unchanged"]=True
 python=TARGET/"bin/python3.12"
 script="import sys,json,ssl,ctypes,fcntl,hashlib,subprocess; assert sys.version_info[:3]==(3,12,14); assert hasattr(fcntl,'F_ADD_SEALS'); child=subprocess.run([sys.executable,'-I','-S','-B','-c','import sys,fcntl;assert sys.version_info[:3]==(3,12,14);print(123)'],env={'PATH':''},capture_output=True); assert child.returncode==0 and child.stdout==b'123\\n' and not child.stderr; print(json.dumps({'python':sys.version,'executable':sys.executable,'prefix':sys.prefix,'openssl':ssl.OPENSSL_VERSION,'sha256':hashlib.sha256(b'abc').hexdigest(),'nested_empty_environment_reexecution':True}))"
 probe=subprocess.run([str(python),"-I","-S","-B","-c",script],env={"PATH":""},capture_output=True)
 (OUT/"clean-environment.stdout").write_bytes(probe.stdout);(OUT/"clean-environment.stderr").write_bytes(probe.stderr)
 report["clean_environment_probe"]={"argv":[str(python),"-I","-S","-B","-c",script],"environment":{"PATH":""},
 "returncode":probe.returncode,"stdout":pin(probe.stdout),"stderr":pin(probe.stderr)}
 save()
 assert probe.returncode==0 and not probe.stderr,probe.stderr
 observed=json.loads(probe.stdout)
 assert observed["openssl"]=="OpenSSL 3.5.5 27 Jan 2026" and observed["prefix"]==str(TARGET)
 report["probe_values"]=observed;report["python_executable"]=str(python)
 report["python_executable_pin"]=pin(python.read_bytes())
 report["environment"]={"PYTHONDONTWRITEBYTECODE":"1"}
 report["passed"]=True;save()
 print(json.dumps(report,sort_keys=True),flush=True)
except BaseException:
 report["error"]=traceback.format_exc();save();raise
