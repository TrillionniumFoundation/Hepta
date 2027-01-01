import base64, hashlib, io, json, os, pathlib, stat, sys, time, traceback, zipfile, zlib
started=time.monotonic_ns(); deadline=started+60_000_000_000
req=json.loads(sys.stdin.buffer.read()); p=pathlib.Path(req["zip_path"]); out=pathlib.Path(req["output"])
out.mkdir(parents=True,exist_ok=False)
(out/"INPUT.json").write_text(json.dumps(req,sort_keys=True,indent=2)+"\n")
def require(ok,label):
 if not ok:raise AssertionError(label)
def native(path):
 s=path.stat(follow_symlinks=False)
 return {k:getattr(s,k) for k in ("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns")}
def digest(b):return hashlib.sha256(b).hexdigest()
def check(b,pin,label):
 require(len(b)==pin["bytes"],label+" bytes")
 require(digest(b)==pin["sha256"],label+" sha256")
before=native(p); result={"schema":"hepta.audit.formal35-root-original-archive.v1","project_executions":0,"formal_proof_execution":False,"release_qualification":False,"original_job":"1a2cedeba97-13a23-611c","zip_path":str(p),"started_ns":started,"deadline_ns":deadline,"archive_before":before}
try:
 require(stat.S_ISREG(before["st_mode"]) and before["st_nlink"]==1,"single-link archive")
 b=p.read_bytes();check(b,req["zip"],"complete outer ZIP")
 manifest_raw=base64.b64decode(req["manifest_base64"],validate=True);check(manifest_raw,req["manifest"],"original full manifest")
 manifest=json.loads(manifest_raw)
 require(isinstance(manifest,list) and len(manifest)==201,"201 original manifest members")
 expected={r["name"]:r for r in manifest};require(len(expected)==201,"unique manifest")
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  infos=z.infolist(); names=[i.filename for i in infos]
  require(len(names)==len(set(names))==201 and set(names)==set(expected),"exact outer member set")
  full={}
  for zi in infos:
   require(not zi.is_dir(),"all original member records are files")
   raw=z.read(zi); row=expected[zi.filename];check(raw,row,zi.filename)
   crc=zlib.crc32(raw)&0xffffffff
   require(crc==zi.CRC==row["crc32"],zi.filename+" CRC")
   require(row["native9"]["st_size"]==len(raw),zi.filename+" native size")
   full[zi.filename]=raw
 require(time.monotonic_ns()<deadline,"outer read original 60-second bound")
 report_raw=full["REPORT.json"];check(report_raw,req["report"],"original outer REPORT")
 report=json.loads(report_raw)
 require(report["status"]=="PASS_FORMAL35_SOURCE_CONTROLS_ONLY" and report["closure"]==[] and report["error"] is None,"original source-only PASS")
 require(report["owner_seconds"]==180 and report["cleanup_seconds"]==3 and report["whole_seconds"]==570,"original owner and whole budgets")
 original_root=pathlib.PurePosixPath(report["root"])
 def member(path):return str(pathlib.PurePosixPath(path).relative_to(original_root))
 captures=report["captures"];require(len(captures)==43,"complete 43 captured domains")
 domains=[]
 for label,c in captures.items():
  a=full[member(c["before"]["path"])];d=full[member(c["after"]["path"])]
  check(a,c["before"],label+" before");check(d,c["after"],label+" after")
  require(a==d and c["equal"] is True,label+" exact complete closure")
  json.loads(a);json.loads(d)
  domains.append({"domain":label,"bytes":len(a),"sha256":digest(a)})
 inner_report_raw=full[member(report["test_report"]["path"])];check(inner_report_raw,report["test_report"],"actual child report");check(inner_report_raw,req["inner_report"],"root retained child report")
 ir=json.loads(inner_report_raw);ids=ir["discovered"]
 require(len(ids)==len(set(ids))==ir["tests_run"]==35,"all 35 natural methods")
 require(ir["status"]=="PASS_FORMAL35_SOURCE_CONTROLS_ONLY" and all(ir[k]==[] for k in ("errors","failures","skipped","expected_failures","unexpected_successes","closure")),"all natural original terminals")
 evraw=full[member(ir["events"]["path"])];check(evraw,ir["events"],"actual events");events=json.loads(evraw)
 require(len(events)==70,"70 full events")
 for i,name in enumerate(ids):
  pair=events[2*i:2*i+2]
  require([e["event"] for e in pair]==["start","terminal"] and all(e["id"]==name for e in pair),"paired exact original ID")
  require(pair[0]["monotonic_ns"]<=pair[1]["monotonic_ns"],"event monotonic")
 ixraw=full[member(ir["fixture_index"]["path"])];check(ixraw,ir["fixture_index"],"complete fixture index")
 ib=full[member(ir["fixture_archive"]["path"])];check(ib,ir["fixture_archive"],"complete inner fixture ZIP")
 index=json.loads(ixraw);require(isinstance(index,list) and len(index)==34,"actual 34 fixture cases")
 require(len({c["id"] for c in index})==34 and all(c["id"] in ids for c in index),"original case IDs")
 rows=[r for c in index for r in c["files"] if "member" in r];byname={r["member"]:r for r in rows}
 require(len(rows)==len(byname)==4235,"complete 4235 original file rows")
 with zipfile.ZipFile(io.BytesIO(ib)) as z:
  infos=z.infolist(); names=[v.filename for v in infos]
  require(len(names)==len(set(names))==4235 and set(names)==set(byname),"exact inner member set")
  inner_bytes=0
  for zi in infos:
   raw=z.read(zi);row=byname[zi.filename];check(raw,row,zi.filename)
   require(zlib.crc32(raw)&0xffffffff==zi.CRC,zi.filename+" actual CRC")
   require(row["native9"]["st_size"]==len(raw) and stat.S_ISREG(row["native9"]["st_mode"]),zi.filename+" native file")
   inner_bytes+=len(raw)
 require(time.monotonic_ns()<deadline,"full archive read original 60-second bound")
 after=native(p);require(after==before,"archive original nine-field closure")
 result.update(status="PASS_COMPLETE_ORIGINAL_ARCHIVE_ONLY",outer_members=201,outer_uncompressed_bytes=sum(r["bytes"] for r in manifest),zip=req["zip"],manifest=req["manifest"],domains=domains,domain_count=43,natural_test_ids=ids,tests_run=35,events=70,fixture_cases=34,fixture_members=4235,fixture_uncompressed_bytes=inner_bytes,fixture_archive=ir["fixture_archive"],fixture_index=ir["fixture_index"],archive_after=after,closure=[],original_budgets={"owner":180,"cleanup":3,"whole":570})
except BaseException as exc:
 result.update(status="FAILED",error=repr(exc),traceback=traceback.format_exc())
 try:result["archive_after"]=native(p)
 except BaseException as tail:result["archive_after_error"]=repr(tail)
result["elapsed_seconds"]=(time.monotonic_ns()-started)/1e9
raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
(out/"REPORT.json").write_bytes(raw)
if time.monotonic_ns()>=deadline:
 result["status"]="FAILED";result["deadline_error"]="original root read budget exhausted";raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode();(out/"REPORT.json").write_bytes(raw)
print(json.dumps({"status":result["status"],"report_path":str(out/"REPORT.json"),"bytes":len(raw),"sha256":digest(raw),"elapsed_seconds":result["elapsed_seconds"],"project_executions":0}),flush=True)
sys.exit(0 if result["status"]=="PASS_COMPLETE_ORIGINAL_ARCHIVE_ONLY" else 1)
