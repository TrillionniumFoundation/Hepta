#!/usr/bin/env python3
"""Read one failed installation artifact without executing any archived program.

Only metadata is evaluated as JSON. All archive payloads, including link targets,
remain bytes; selected originals are saved under independent numbered filenames.
No project result or product deadline is changed by this observation.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import zlib

SCHEMA="hepta.audit.core05-r12-ssh-complete-artifact-readback.v1"
REPO="TrillionniumFoundation/Hepta"
FIXED_RUN={"id":52964101495,"head_sha":"8c3c1d4d36e5d39ebb64ff911a12cae76f9c671d","status":"completed","conclusion":"failure","event":"push","run_attempt":1,"head_branch":"audit/hia-current-installed-native-ssh-core05-r12-a79e-r1","path":".github/workflows/hia-current-installed-native-ssh-h67-r1.yml"}
FIXED_JOB={"id":163983831037,"name":"installed-worker-ssh","status":"completed","conclusion":"failure","run_id":52964101495}
FIXED_ARTIFACT={"id":18329908905,"name":"hia-current-installed-native-ssh-05aea4bc5e81484af7bfc4d7fd2d063151e310ac-12e1e867e3133ef9279fbad3ee8b3be8228bff23-1","size_in_bytes":301100400,"url":"https://api.github.com/repos/TrillionniumFoundation/Hepta/actions/artifacts/18329908905","archive_download_url":"https://api.github.com/repos/TrillionniumFoundation/Hepta/actions/artifacts/18329908905/zip","expired":False,"created_at":"2026-12-31T12:36:58Z","expires_at":"2027-01-07T12:36:48Z","updated_at":"2026-12-31T12:36:58Z","digest":"sha256:c2ce4d70818df0a0feadcbd4096cc00c2206f341bfa26f031478590ae6db554f","workflow_run":{"id":52964101495,"repository_id":1432132756,"head_repository_id":1432132756,"head_branch":"audit/hia-current-installed-native-ssh-core05-r12-a79e-r1","head_sha":"8c3c1d4d36e5d39ebb64ff911a12cae76f9c671d"}}
LIMITS={"whole_seconds":240,"download_seconds":120,"finalization_reserve_seconds":5,"archive_bytes":536870912,"member_bytes":2147483648,"expanded_bytes":8589934592,"members":65536,"selected_file_bytes":8388608,"selected_total_bytes":67108864,"outer_selected_bytes":16777216,"inner_selected_bytes":50331648,"selected_files":2048,"manifest_bytes":67108864,"diagnostic_console_bytes":65536,"diagnostic_console_records":256}
def need(value,message):
 if not value:raise RuntimeError(message)
def wire(value):return (json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode()
def pairs(items):
 result={}
 for k,v in items:
  need(k not in result,"duplicate JSON key");result[k]=v
 return result
def document(raw):return json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,
 parse_constant=lambda value:(_ for _ in ()).throw(ValueError("nonfinite JSON")))
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def save(path,raw):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
 try:
  with os.fdopen(fd,"wb",closefd=False) as f:
   need(f.write(raw)==len(raw),"incomplete retained write");f.flush();os.fsync(fd)
  need(os.fstat(fd).st_nlink==1 and path.read_bytes()==raw,"retained bytes differ")
 finally:os.close(fd)
 return {"path":str(path),**pin(raw)}
def left(deadline,maximum=30):
 remaining=deadline-time.monotonic();need(remaining>0,"bounded read deadline exhausted")
 return min(maximum,remaining)
def https(url):
 parts=urllib.parse.urlsplit(url)
 need(parts.scheme=="https" and parts.hostname and not parts.username and not parts.password
      and not parts.fragment,"HTTPS transport URL required")
 return url
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):return None
def request(url,headers,deadline):
 req=urllib.request.Request(https(url),headers=headers,method="GET")
 try:return urllib.request.build_opener(NoRedirect()).open(req,timeout=left(deadline))
 except urllib.error.HTTPError as error:return error
 except (urllib.error.URLError,TimeoutError,OSError):
  raise RuntimeError("bounded HTTPS request failed; URL and credentials omitted") from None
def api(endpoint,token,deadline,path):
 response=request("https://api.github.com/repos/"+REPO+endpoint,
  {"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json",
   "X-GitHub-Api-Version":"2022-11-28","User-Agent":"hepta-readonly-original-evidence"},deadline)
 try:
  status=response.status
  raw=response.read((1<<20)+1);need(len(raw)<=1<<20,"metadata JSON exceeds one MiB")
  left(deadline)
 finally:response.close()
 body=save(path,raw)
 save(path.with_name(path.name+".HTTP.json"),wire({"status":status,"endpoint":endpoint,"body":body}))
 need(status==200,"metadata API HTTP "+str(status)+"; complete bounded response retained at "+path.name)
 return document(raw)
def download(source,token,deadline,target):
 started=time.monotonic();end=min(deadline,started+LIMITS["download_seconds"])
 response=request("https://api.github.com/repos/"+REPO+"/actions/artifacts/"+str(source["artifact"]["id"])+"/zip",
  {"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json",
   "X-GitHub-Api-Version":"2022-11-28","User-Agent":"hepta-readonly-original-evidence"},end)
 try:
  need(response.status in (301,302,303,307,308),"artifact API did not return a redirect")
  location=https(response.headers.get("Location",""))
 finally:response.close()
 response=None
 headers={"User-Agent":"hepta-readonly-original-evidence"}
 need(not any(k.lower()=="authorization" for k in headers),"redirect authorization refused")
 for _ in range(4):
  response=request(location,headers,end)
  if response.status in (301,302,303,307,308):
   location=https(urllib.parse.urljoin(location,response.headers.get("Location","")))
   response.close();response=None;continue
  break
 need(response is not None and response.status==200,"artifact content did not return HTTP 200")
 size=0;digest=hashlib.sha256()
 fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
 try:
  with os.fdopen(fd,"wb",closefd=False) as f:
   while True:
    left(end);part=response.read(1<<20)
    if not part:break
    size+=len(part);need(size<=source["artifact_bytes"]<=LIMITS["archive_bytes"],"artifact exceeds its exact API size")
    digest.update(part);need(f.write(part)==len(part),"incomplete archive write")
   f.flush();os.fsync(fd)
  need(size==source["artifact_bytes"] and digest.hexdigest()==source["artifact_sha256"],"complete outer ZIP size/SHA differs")
  need(os.fstat(fd).st_nlink==1 and os.fstat(fd).st_size==size,"retained outer ZIP physical identity differs")
 finally:os.close(fd);response.close()
 left(end)
 return {"path":str(target),"bytes":size,"sha256":digest.hexdigest(),
         "elapsed_seconds":time.monotonic()-started,"redirect_authorization_sent":False}

DIAGNOSTIC_KEYS=frozenset(("status","state","passed","error","errors","failure","failures","exception","message","stage","phase","label","returncode","exit_code","timed_out","timeout_seconds","qualification_seconds","cleanup_seconds","elapsed_seconds","wall_seconds","whole_seconds","closure"))
def scrub(value):
 text=str(value)
 text=re.sub(r"https?://[^\s'\"<>]+","<URL omitted>",text)
 text=re.sub(r"(?i)(authorization|token|password|secret)(\s*[=:]\s*)[^\s,;}]+",r"\1\2<omitted>",text)
 return text[:2000]
def record_diagnostics(name,raw,diagnostics):
 row={"original_path":name,**pin(raw),"fields":[]}
 if name.lower().endswith(".json"):
  try:value=document(raw)
  except (ValueError,UnicodeError,RuntimeError,RecursionError):return
  pending=[("",value)];visited=0
  while pending and visited<20000 and len(row["fields"])<128:
   pointer,current=pending.pop();visited+=1
   if type(current)is dict:
    for key,value in reversed(tuple(current.items())):
     path=pointer+"/"+str(key).replace("~","~0").replace("/","~1")
     if key in DIAGNOSTIC_KEYS:
      if value is None or type(value) in (bool,int,float):chosen=value
      elif type(value)is str:chosen=scrub(value)
      elif type(value) in (list,dict) and not value:chosen=value
      else:chosen="<structured value; original retained>"
      row["fields"].append({"field":path,"value":chosen})
     if type(value) in (list,dict):pending.append((path,value))
   elif type(current)is list:
    pending.extend((pointer+"/"+str(index),value) for index,value in reversed(tuple(enumerate(current))) if type(value) in (list,dict))
 else:
  for line in raw.decode("utf-8","replace").splitlines():
   if re.search(r"Traceback|(?:^|[\s.:])(Error|Exception|FAIL(?:ED)?|TimeoutError|timed out|deadline|assertion)",line,re.I):
    row["fields"].append({"field":"error_line","value":scrub(line)})
    if len(row["fields"])>=32:break
 if row["fields"]:diagnostics.append(row)
FOCUS_ORIGINALS=frozenset([
  "run/scenario/core-chain/coordination/gates/03-producers/graph/GRAPH.json",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/TASKS.json",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-base-service/INPUT.json",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-base-service/stdout.bin",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-base-service/stderr.bin",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-base-service/owned/REPORT.json",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-base-service/owned/stdout.bin",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-base-service/owned/stderr.bin",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-base-service/owned/owner.json",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-base-service/owned/owner.json.request.json",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-base-service/owned/owner.json.stdout.log",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-base-service/owned/owner.json.stderr.log",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-base-service/owned/production/PRODUCTION.json",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-base-service/owned/production/native/controller-18.request.json",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-base-service/owned/production/native/controller-18.receipt.json",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-base-service/owned/production/native/controller-18.input.bin",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-current-jobs-service/INPUT.json",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-current-jobs-service/stdout.bin",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-current-jobs-service/stderr.bin",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-current-jobs-service/owned/REPORT.json",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-current-jobs-service/owned/stdout.bin",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-current-jobs-service/owned/stderr.bin",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-current-jobs-service/owned/owner.json",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-current-jobs-service/owned/owner.json.request.json",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-current-jobs-service/owned/owner.json.stdout.log",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-current-jobs-service/owned/owner.json.stderr.log",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-current-jobs-service/owned/production/PRODUCTION.json",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-current-jobs-service/owned/production/native/current-jobs-18.request.json",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-current-jobs-service/owned/production/native/current-jobs-18.receipt.json",
  "run/scenario/core-chain/coordination/gates/03-producers/graph/tasks/mcp-current-jobs-service/owned/production/native/current-jobs-18.input.bin"
])
def selection(info):
 if info.is_dir() or info.filename not in FOCUS_ORIGINALS:return None
 return (0,len(PurePosixPath(info.filename).parts),info.filename)

def same_file(before,after):
 return (before.st_dev,before.st_ino,before.st_mode,before.st_nlink,before.st_uid,before.st_gid,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_mode,after.st_nlink,after.st_uid,after.st_gid,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
def read_zip(path,label,out,deadline,budget,diagnostics,declared=None,declared_raw=None):
 directory=out/("selected-"+label);directory.mkdir(mode=0o700)
 manifest={"schema":SCHEMA+".members","label":label,"members":[],"selected":[],"unselected":[],"all_members_complete":False,"error":None}
 selected={}
 before=path.lstat()
 need(stat.S_ISREG(before.st_mode) and before.st_nlink==1,"retained archive must be a regular private copy")
 try:
  with zipfile.ZipFile(path,"r") as archive:
   infos=archive.infolist();need(0<len(infos)<=LIMITS["members"] and len({i.filename for i in infos})==len(infos),"bounded unique "+label+" ZIP inventory")
   budget["expanded"]+=sum(i.file_size for i in infos)
   need(budget["expanded"]<=LIMITS["expanded_bytes"],"combined expanded archive bound")
   if declared is not None:
    need(set(declared["members"])|{"ARCHIVE_MANIFEST.json"}=={i.filename for i in infos},"full declared inner member closure")
   candidates=sorted((selection(i),i) for i in infos if selection(i)is not None)
   chosen=set();local_selected=0
   for priority,info in candidates:
    if budget["selected_files"]<LIMITS["selected_files"] and info.file_size<=LIMITS["selected_file_bytes"] and budget["selected_bytes"]+info.file_size<=LIMITS["selected_total_bytes"] and local_selected+info.file_size<=LIMITS[label+"_selected_bytes"]:
     chosen.add(info.filename);budget["selected_bytes"]+=info.file_size;local_selected+=info.file_size;budget["selected_files"]+=1
    else:manifest["unselected"].append({"original_path":info.filename,"bytes":info.file_size,"reason":"selection bound; entire member remains stream-verified"})
   original_bytes=0
   for index,info in enumerate(infos):
    left(deadline);name=info.filename
    need(name==info.orig_filename and name and "\\" not in name and "\0" not in name and not name.startswith("/") and all(part not in ("",".","..") for part in name.rstrip("/").split("/")),"ordinary unambiguous ZIP name")
    need(not info.flag_bits&1 and 0<=info.file_size<=LIMITS["member_bytes"],"unencrypted bounded member")
    if declared is not None:need(not info.is_dir(),"declared archive members are regular bytes or literal links")
    size=0;digest=hashlib.sha256();crc=0;chunks=[] if name in chosen else None
    with archive.open(info,"r") as stream:
     while True:
      left(deadline);part=stream.read(1<<20)
      if not part:break
      size+=len(part);need(size<=info.file_size,"original member grew beyond exact size")
      digest.update(part);crc=zlib.crc32(part,crc)
      if chunks is not None:chunks.append(part)
    need(size==info.file_size and crc&0xffffffff==info.CRC,"complete member CRC/size")
    row={"original_path":name,"bytes":size,"sha256":digest.hexdigest(),"crc32":crc&0xffffffff,"zip_crc32":info.CRC,"compressed_bytes":info.compress_size,"compression":info.compress_type,"directory":info.is_dir(),"external_attr":info.external_attr,"create_system":info.create_system}
    if declared is not None:
     if name=="ARCHIVE_MANIFEST.json":
      need(pin(declared_raw)=={key:row[key] for key in ("bytes","sha256")},"complete original manifest readback changed")
     else:
      expected=declared["members"][name]
      need(type(expected)is dict and expected["kind"] in ("regular","symlink") and {key:expected[key] for key in ("bytes","sha256")}=={key:row[key] for key in ("bytes","sha256")},"complete original inner manifest pin")
      original_bytes+=size
    manifest["members"].append(row)
    if chunks is not None:
     raw=b"".join(chunks);need(pin(raw)=={key:row[key] for key in ("bytes","sha256")},"selected original fullbytes")
     target=directory/(str(index).zfill(6)+"-"+hashlib.sha256(name.encode()).hexdigest()+".bin")
     ref=save(target,raw);record={"original_path":name,"retained":ref,"priority":selection(info)[0]}
     manifest["selected"].append(record);selected[name]=(raw,record)
     record_diagnostics(label+":"+name,raw,diagnostics)
   if declared is not None:need(original_bytes==declared["total_original_bytes"],"complete inner original byte count")
  need(same_file(before,path.lstat()),"retained archive changed during readback")
  left(deadline);manifest["all_members_complete"]=True
 except BaseException as error:
  manifest["error"]=scrub(repr(error));raise
 finally:
  save(out/(label.upper()+"_MANIFEST.json"),wire(manifest))
 return manifest,selected
def nested_archive(source,out,outer_manifest,deadline,budget,diagnostics):
 rows={row["original_path"]:row for row in outer_manifest["members"]}
 candidates=[]
 for name in rows:
  if PurePosixPath(name).name=="ARCHIVE_REPORT.json":
   adjacent=str(PurePosixPath(name).with_name("FULL_CHAIN_ORIGINALS.zip"))
   if adjacent in rows:candidates.append((name,adjacent))
 need(len(candidates)==1,"exactly one adjacent original archive report and full-chain ZIP required")
 report_name,archive_name=candidates[0]
 relation={"report_member":report_name,"report_pin":{key:rows[report_name][key] for key in ("bytes","sha256")},"archive_member":archive_name,"archive_pin":{key:rows[archive_name][key] for key in ("bytes","sha256")},"derived_only_from_complete_outer_readback":True}
 directory=out/"original-archive-metadata";directory.mkdir(mode=0o700)
 save(directory/"RELATION.json",wire(relation))
 outer_path=out/"ORIGINAL_ARTIFACT.zip";outer_before=outer_path.lstat()
 destination=out/"FULL_CHAIN_ORIGINALS.zip"
 with zipfile.ZipFile(outer_path,"r") as archive:
  info=archive.getinfo(report_name);need(info.file_size<=1<<20,"bounded original archive report")
  raw=archive.read(info);need(pin(raw)==relation["report_pin"],"original archive report changed")
  save(directory/"ARCHIVE_REPORT.json",raw);original=document(raw)
  need(original["schema"]=="hepta.audit.current-installation-originals-archive.v1" and original["status"]=="PASS_READ_ONLY_ORIGINALS_ARCHIVE" and original["closure"]==[] and original["error"] is None and type(original["project_executions"])is int and original["project_executions"]==0 and original["full_crc_sha_readback"]is True and original["metadata_seconds"]==180 and type(original["elapsed_seconds"])in(int,float) and 0<=original["elapsed_seconds"]<180,"original archive metadata did not close successfully")
  need({key:original["archive"][key] for key in ("bytes","sha256")}==relation["archive_pin"] and Path(original["archive"]["path"]).name=="FULL_CHAIN_ORIGINALS.zip","original archive report does not bind the full inner ZIP")
  fd=os.open(destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
  size=0;digest=hashlib.sha256()
  try:
   with os.fdopen(fd,"wb",closefd=False) as target,archive.open(archive_name,"r") as stream:
    while True:
     left(deadline);part=stream.read(1<<20)
     if not part:break
     size+=len(part);need(size<=relation["archive_pin"]["bytes"],"inner ZIP size exceeded")
     digest.update(part);need(target.write(part)==len(part),"incomplete retained inner ZIP")
    target.flush();os.fsync(fd)
   need({"bytes":size,"sha256":digest.hexdigest()}==relation["archive_pin"] and os.fstat(fd).st_nlink==1 and os.fstat(fd).st_size==size,"complete retained inner ZIP pin")
  finally:os.close(fd)
 need(same_file(outer_before,outer_path.lstat()),"outer original changed while copying inner ZIP")
 with zipfile.ZipFile(destination,"r") as archive:
  infos=archive.infolist()
  need(len(infos)==original["archive_members"] and len(infos)==original["original_members"]+1,"original archive count")
  info=archive.getinfo("ARCHIVE_MANIFEST.json")
  need(info.file_size<=LIMITS["manifest_bytes"],"bounded complete original archive manifest")
  declared_raw=archive.read(info);declared=document(declared_raw)
  need(type(declared)is dict and declared["schema"]==original["schema"] and type(declared["members"])is dict and len(declared["members"])==original["original_members"] and declared["total_original_bytes"]==original["original_bytes"] and declared["symlinks_are_literal_link_bytes_not_followed"]is True,"complete original manifest relation")
 save(directory/"ARCHIVE_MANIFEST.json",declared_raw)
 manifest,selected=read_zip(destination,"inner",out,deadline,budget,diagnostics,declared,declared_raw)
 relation.update(original_manifest=pin(declared_raw),all_members_complete=True,original_members=original["original_members"],archive_members=original["archive_members"],original_bytes=original["original_bytes"],nested_depth=1,nested_archives_executed=0)
 return relation,manifest

def read_local(path,maximum):
 path=path.absolute()
 need(path==path.resolve(),"reader/input path must be canonical")
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  before=os.fstat(fd)
  need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid in (0,os.geteuid()) and not before.st_mode&0o022 and before.st_size<=maximum,"bounded ordinary reader/input required")
  with os.fdopen(fd,"rb",closefd=False) as stream:raw=stream.read(maximum+1)
  need(len(raw)==before.st_size<=maximum and same_file(before,os.fstat(fd)) and same_file(before,path.lstat()),"reader/input changed during full read")
 finally:os.close(fd)
 return raw,{"path":str(path),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"native9":{key:getattr(before,key) for key in ("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns")}}
def projected_equal(actual,expected):
 need(type(actual)is dict and type(expected)is dict,"explicit API object projection required")
 for key,value in expected.items():
  need(key in actual,"required API field missing: "+key)
  if type(value)is dict:projected_equal(actual[key],value)
  else:need(type(actual[key])is type(value) and actual[key]==value,"fixed API field changed: "+key)
def public_console(report,diagnostics,final):
 emitted=0;count=0
 first={"schema":SCHEMA,"status":final["status"],"error":report["error"],"phase":report["phase"],"original_status":"failure","project_executions":0,"qualification_inherited":False}
 print(wire(first).decode(),end="",flush=True)
 emitted+=len(wire(first))
 allowed=frozenset(("status","state","passed","error","errors","failure","failures","exception","message","stage","phase","label","returncode","exit_code","timed_out","closure","error_line"))
 for record in diagnostics:
  for field in record["fields"]:
   key=field["field"].rsplit("/",1)[-1]
   if key not in allowed:continue
   row={"original_path":record["original_path"],"field":field["field"],"value":field["value"]}
   raw=wire(row)
   if count>=LIMITS["diagnostic_console_records"] or emitted+len(raw)>LIMITS["diagnostic_console_bytes"]:return
   print(raw.decode(),end="",flush=True);emitted+=len(raw);count+=1
def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument("--plan",type=Path,required=True)
 parser.add_argument("--output",type=Path,required=True)
 args=parser.parse_args()
 os.umask(0o077)
 began=time.monotonic();deadline=began+LIMITS["whole_seconds"];work_deadline=deadline-LIMITS["finalization_reserve_seconds"]
 out=args.output.absolute()
 need(not out.exists() and out.parent==out.parent.resolve(),"new independent canonical output directory required")
 out.mkdir(mode=0o700)
 report={"schema":SCHEMA,"status":"FAIL","phase":"input","error":None,"closure":[],"source_run":FIXED_RUN,"source_job":FIXED_JOB,"artifact_id":FIXED_ARTIFACT["id"],"limits":LIMITS,"project_executions":0,"qualification_inherited":False,"original_result_unchanged":True,"archive_code_executed":False,"archive_paths_extracted":False,"archive_links_followed":False,"nested_depth_maximum":1,"original_zip_uploaded_again":False,"complete_outer_readback":False,"complete_inner_readback":False,"final_status_is_authoritative":True}
 diagnostics=[];budget={"expanded":0,"selected_files":0,"selected_bytes":0}
 self_before=None;plan_before=None
 try:
  self_raw,self_before=read_local(Path(__file__),1<<20)
  plan_raw,plan_before=read_local(args.plan,1<<20);plan=document(plan_raw)
  need(type(plan)is dict and set(plan)=={"schema","ready","repository","source_run","source_job","artifact","artifact_bytes","artifact_sha256","limits","reader_sha256"},"exact readback input fields required")
  need(plan["schema"]==SCHEMA and plan["ready"]is True and plan["repository"]==REPO and os.environ.get("GITHUB_REPOSITORY")==REPO,"fixed repository/readback schema")
  need(wire(plan["source_run"])==wire(FIXED_RUN) and wire(plan["source_job"])==wire(FIXED_JOB) and wire(plan["artifact"])==wire(FIXED_ARTIFACT) and wire(plan["limits"])==wire(LIMITS),"fixed artifact/run/job/limits identity")
  need(type(plan["artifact_bytes"])is int and plan["artifact_bytes"]==301100400 and plan["artifact_sha256"]=="c2ce4d70818df0a0feadcbd4096cc00c2206f341bfa26f031478590ae6db554f" and plan["reader_sha256"]==hashlib.sha256(self_raw).hexdigest(),"complete source and original archive pins")
  save(out/"INPUT.json",plan_raw);save(out/"READER.py",self_raw)
  save(out/"SOURCE_BEFORE.json",wire({"reader":self_before,"input":plan_before}))
  token=os.environ.pop("GH_TOKEN",None)
  need(type(token)is str and token,"read-only Actions token required")
  api_dir=out/"api";api_dir.mkdir(mode=0o700)
  report["phase"]="fixed API identity"
  actual=api("/actions/artifacts/"+str(FIXED_ARTIFACT["id"]),token,work_deadline,api_dir/"ARTIFACT.json")
  projected_equal(actual,FIXED_ARTIFACT)
  run=api("/actions/runs/"+str(FIXED_RUN["id"]),token,work_deadline,api_dir/"RUN.json")
  projected_equal(run,FIXED_RUN)
  job=api("/actions/jobs/"+str(FIXED_JOB["id"]),token,work_deadline,api_dir/"JOB.json")
  projected_equal(job,FIXED_JOB)
  need(actual["workflow_run"]["id"]==run["id"]==job["run_id"] and actual["workflow_run"]["head_sha"]==run["head_sha"] and actual["digest"]=="sha256:"+plan["artifact_sha256"] and actual["expired"]is False,"same original failed source/run/job and current unexpired artifact")
  report["phase"]="whole outer artifact download"
  report["download"]=download(plan,token,work_deadline,out/"ORIGINAL_ARTIFACT.zip")
  token=None
  report["phase"]="complete outer ZIP CRC/SHA"
  outer,selected=read_zip(out/"ORIGINAL_ARTIFACT.zip","outer",out,work_deadline,budget,diagnostics)
  report.update(complete_outer_readback=True,outer_members=len(outer["members"]),outer_selected=len(outer["selected"]))
  del selected
  report["phase"]="declared complete inner originals"
  relation,inner=nested_archive(plan,out,outer,work_deadline,budget,diagnostics)
  report.update(complete_inner_readback=True,nested_originals=relation,inner_selected=len(inner["selected"]))
  need(FOCUS_ORIGINALS=={row["original_path"] for row in inner["selected"]},"complete exact failed-producer original set required")
  report["phase"]="readback complete"
  left(work_deadline);report["status"]="PASS_READ_ONLY_COMPLETE_ORIGINALS"
 except BaseException as error:
  report.update(status="FAIL",error=scrub(repr(error)))
 finally:
  after={}
  for label,path,before in (("reader",Path(__file__),self_before),("input",args.plan,plan_before)):
   if before is None:continue
   try:
    raw,observed=read_local(path,1<<20);after[label]=observed
    need(observed==before,"complete "+label+" bytes/native9 changed")
   except BaseException as error:report["closure"].append({label:scrub(repr(error))})
  try:save(out/"SOURCE_AFTER.json",wire(after))
  except BaseException as error:report["closure"].append({"source_after":scrub(repr(error))})
  try:report["diagnostics"]=save(out/"DIAGNOSTICS.json",wire({"schema":SCHEMA+".diagnostics","original_fields_only":True,"credentials_redacted":True,"records":diagnostics}))
  except BaseException as error:report["closure"].append({"diagnostics":scrub(repr(error))})
  report["selection"]=budget
  report["elapsed_seconds"]=time.monotonic()-began
  if time.monotonic()>=deadline:report["closure"].append({"whole240":"readback deadline exhausted"})
  if report["closure"]:report["status"]="FAIL"
  report_ref=save(out/"REPORT.json",wire(report))
  final={"schema":SCHEMA+".final","status":report["status"],"report":report_ref,"elapsed_seconds":time.monotonic()-began,"within_original_metadata240":time.monotonic()<deadline,"project_executions":0,"qualification_inherited":False}
  if not final["within_original_metadata240"]:final["status"]="FAIL"
  final["returncode"]=0 if final["status"]=="PASS_READ_ONLY_COMPLETE_ORIGINALS" else 1
  save(out/"FINAL_STATUS.json",wire(final))
  if time.monotonic()>=deadline:
   final.update(status="FAIL",returncode=1,within_original_metadata240=False)
   save(out/"FINAL_DEADLINE_FAILURE.json",wire(final))
  public_console(report,diagnostics,final)
 return final["returncode"]
if __name__=="__main__":
 raise SystemExit(main())
