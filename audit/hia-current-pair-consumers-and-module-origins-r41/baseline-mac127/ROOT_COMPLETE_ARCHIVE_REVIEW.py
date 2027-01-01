import base64,hashlib,json,re,stat,time,zipfile
from pathlib import Path
START=time.monotonic()
ROOT=Path(__file__).resolve().parent
SRC=Path("/tmp/hia-mac-a787-all-success-a79e-r1")
PRIOR=Path("/workspace/scratch/a79e13f2080b/mac-all-root-r40")
def need(v,m):
 if not v: raise ValueError(m)
def sha(b): return hashlib.sha256(b).hexdigest()
def git(b,kind=b"blob"): return hashlib.sha1(kind+b" "+str(len(b)).encode()+b"\0"+b).hexdigest()
def unique(pairs):
 out={}
 for k,v in pairs:
  need(k not in out,"duplicate JSON key "+k);out[k]=v
 return out
def doc(b): return json.loads(b,object_pairs_hook=unique)
def body(x):
 if x.get("structuredContent"):
  q=x["structuredContent"];return q.get("result",q)
 return doc("\n".join(y["text"] for y in x.get("content",[]) if y["type"]=="text"))
def pin(b):return {"bytes":len(b),"sha256":sha(b),"git_blob":git(b)}
def check(b,p,label):
 need(len(b)==p["bytes"] and sha(b)==p["sha256"] and ("git_blob" not in p or git(b)==p["git_blob"]),label)
raw=(SRC/"COMPLETE_MAC127_HANDOFF.json").read_bytes()
check(raw,{"bytes":522945,"sha256":"596339b86de313e3744e9b870fd5d0e796c43cd06707f24976aafc6b3567e93b","git_blob":"388c9df3ce9d47275fd9fe46cb154b0263f98d15"},"complete public carrier")
m=doc(raw);need(m["project_commands_reexecuted"]==0 and m["private_retention_receipts_included"] is False,"retention scope")
parts=[];offset=0;chunk_receipts=0;versions=set();archive_pieces=[]
for i,p in enumerate(m["parts"]):
 b=(SRC/"public-parts"/("ORIGINALS.part-%03d.json"%i)).read_bytes();check(b,p,"whole Git part "+str(i))
 v=doc(b);need(v["index"]==p["index"]==i and v["offset"]==p["offset"]==offset,"part order and contiguous offset")
 a=base64.b64decode(v["base64"],validate=True)
 need(len(a)==v["bytes"]==p["raw_bytes"] and sha(a)==v["sha256"]==p["raw_sha256"],"complete decoded part "+str(i))
 need(v["archive_bytes"]==m["archive"]["bytes"] and v["archive_sha256"]==m["archive"]["sha256"],"part archive binding")
 cursor=offset
 for c in v["original_read_receipts"]:
  end=c["next_offset"]
  need(c["offset"]==cursor and end>cursor and end<=offset+len(a),"original chunk coverage")
  need(sha(a[cursor-offset:end-offset])==c["chunk_sha256"],"original chunk digest")
  need(c["version"]==v["version"] and c["size"]==m["archive"]["bytes"],"original chunk version")
  need(c["eof"]==(end==m["archive"]["bytes"]),"original EOF")
  versions.add(c["version"]);cursor=end;chunk_receipts+=1
 need(cursor==offset+len(a),"complete chunk receipts")
 archive_pieces.append(a);parts.append(dict(index=i,**pin(b)));offset+=len(a)
need(len(parts)==19 and len(versions)==1,"all 19 stable parts")
archive=b"".join(archive_pieces);check(archive,m["archive"],"whole reconstructed original ZIP")
need(archive==(SRC/"ORIGINALS.zip").read_bytes(),"exact independently retained ZIP")
meta={}
for row in m["original_metadata"]:
 b=base64.b64decode(row["base64"],validate=True);check(b,row,"complete metadata "+row["path"])
 need(b==(SRC/row["path"]).read_bytes(),"actual local metadata "+row["path"]);meta[row["path"]]=b
idx=doc(meta["MEMBERS.json"]);ar=doc(meta["ARCHIVE_REPORT.json"]);custody=doc(meta["ARCHIVE_REMOTE_READ_CUSTODY.json"])
after_info={name:body(response) for name,response in custody["after"].items()}
need(custody["before"]==after_info,"three whole remote file-info bookends")
need(custody["all_chunk_versions_equal"] and custody["project_commands"]==0,"metadata-only stable custody")
need(versions=={custody["before"]["ORIGINALS.zip"]["version"]},"original fixed-version transport")
for n,b in (("ORIGINALS.zip",archive),("MEMBERS.json",meta["MEMBERS.json"]),("REPORT.json",meta["ARCHIVE_REPORT.json"])):
 p=custody["before"][n];need(p["size"]==len(b) and p["sha256"]==sha(b),"whole remote original "+n)
need(ar["status"]=="PASS" and ar["closure"]==[] and ar["ECHILD"] and ar["metadata_only"] and ar["project_commands"]==0,"original archive owner")
need(ar["owner_seconds"]==180 and ar["cleanup_seconds"]==3 and ar["elapsed"]<180,"original archive budget")
check(archive,ar["archive"],"archive owner final archive")
check(meta["MEMBERS.json"],ar["index"],"archive owner final index")
files={};member_pins=[]
with zipfile.ZipFile(SRC/"ORIGINALS.zip") as z:
 infos=z.infolist();need(len({x.filename for x in infos})==len(infos)==127,"127 distinct ZIP members")
 rows={x["path"]:x for x in idx["files"]};need(len(rows)==127 and set(rows)==set(z.namelist()),"complete original member inventory")
 for i in infos:
  n=i.filename;r=rows[n];need(not i.is_dir() and not n.startswith("/") and ".." not in Path(n).parts,"regular relative member")
  b=z.read(i);need(len(b)==i.file_size==r["bytes"] and sha(b)==r["sha256"] and i.CRC==r["crc32"],"original CRC/SHA "+n)
  fullmode=i.external_attr>>16
  need(stat.S_ISREG(fullmode) and stat.S_IMODE(fullmode)==r["zip_mode"]==r["mode"],"original ZIP/source permissions "+n)
  a=r["native9_before"];need(a==r["native9_after"] and all(type(v) is int for v in a.values()),"exact native9 held identity "+n)
  need(a["st_size"]==len(b) and stat.S_ISREG(a["st_mode"]) and stat.S_IMODE(a["st_mode"])==r["mode"],"source native9 mode/size "+n)
  files[n]=b;member_pins.append({"path":n,"bytes":len(b),"sha256":sha(b),"crc32":i.CRC,"source_mode":r["mode"],"exact_native9_unchanged":True})
need(sum(map(len,files.values()))==86233558==m["archive"]["expanded_bytes"]==ar["expanded_bytes"],"all expanded original bytes")
bookends=[]
for p in m["complete_product_bookend_pairs"]:
 a=files[p["before"]];b=files[p["after"]];need(a==b,"full raw bookend "+p["before"]);check(a,p,"bound full bookend "+p["before"])
 bookends.append({"before":p["before"],"after":p["after"],**pin(a),"complete_raw_bytes_equal":True})
need(len(bookends)==6,"all six whole original domains")
prior_raw=(PRIOR/"PACKET.json").read_bytes();check(prior_raw,m["original_product_small_packet"],"prior full natural result packet")
old={x["name"]:x["text"].encode() for x in doc(prior_raw)["originals"]}
for src,dst in (("REPORT.json","REPORT.json"),("INPUT.json","INPUT.json"),("RUN.py","RUN.py"),("RAW_COMMIT.bin","RUNTIME_COMMIT.raw"),("NEXTEST.stderr","nextest/stderr.bin"),("RELEASE.stderr","release/stderr.bin")):
 need(old[src]==files[dst],"previously independently verified natural original "+src)
prior=(PRIOR/"ROOT_RESULT_REVIEW.json").read_bytes()
need(git(prior)==m["original_natural_result"]["root_review"],"prior exact root natural result review")
report=doc(files["REPORT.json"]);inp=doc(files["INPUT.json"])
need(report["status"]=="PASS" and report["closure"]==[],"original Rust natural result")
need(report["source_sha"]==inp["runtime"]["head"]=="a787e29f70a38a722ed809cbedf1e46af55a7b19","exact old Runtime")
need(report["core_sha"]==inp["core"]["head"]=="616daa53ec42f0e155ece0bd0d0af9f102ffdbbc","exact old Core")
need(git(files["RUNTIME_COMMIT.raw"],b"commit")==report["source_sha"],"actual raw Git commit")
need(sha(files["RUN.py"])==inp["runner_sha256"] and sha(files["source-capture.py"])==inp["source_capture_sha256"] and sha(files["MACOS_WORKFLOW.yml"])==inp["macos_workflow_sha256"],"executed exact sources")
streams=[];commands=[]
for c in report["commands"]:
 stage=Path(c["stdout"]["path"]).parent.name
 rq=doc(files[stage+"/REQUEST.json"]);rs=doc(files[stage+"/RESULT.json"])
 need(rs==c,"complete original RESULT "+stage)
 need(all(c[k]==v for k,v in rq.items()),"actual original REQUEST "+stage)
 need(c["returncode"]==0 and not c["timed_out"] and c["cleanup"]==[] and c["cleanup_seconds"]==3,"actual original terminal "+stage)
 need(c["elapsed_ns"]/1e9<c["timeout_seconds"],"actual original deadline "+stage)
 for stream in ("stdout","stderr"):
  n=stage+"/"+stream+".bin";b=files[n];s=c[stream]
  need(len(b)==s["bytes"]==s["native9"]["st_size"] and sha(b)==s["sha256"],"complete original stream "+n)
  need(s["native9"]==rows[n]["native9_before"],"full stream identity held through archive "+n)
  streams.append({"path":n,**pin(b),"exact_original_identity":True})
 commands.append({"stage":stage,"request":pin(files[stage+"/REQUEST.json"]),"result":pin(files[stage+"/RESULT.json"]),"returncode":0,"budget_seconds":c["timeout_seconds"],"elapsed_seconds":c["elapsed_ns"]/1e9})
need(len(commands)==27 and len(streams)==54 and len({c["stage"] for c in commands})==27,"all original 27 commands and 54 streams")
for k,v in report.items():
 if isinstance(v,dict) and {"path","bytes","sha256"}<=set(v):
  n=Path(v["path"]).name
  if n in files:check(files[n],v,"exact original report file "+k)
source=doc(files["SOURCE_BEFORE.json"]);need(files["SOURCE_BEFORE.json"]==files["DONOR_SOURCE_BEFORE.json"],"same original source capture")
need(source["commit"]==report["source_sha"] and len(source["files"])==12530,"all source capture entries")
tree={}
for x in source["files"]:
 parts_=x["path"].split("/");d=tree
 for n in parts_[:-1]:
  d=d.setdefault(n,{})
 need(parts_[-1] not in d,"duplicate source path")
 d[parts_[-1]]=(x["mode"],x["git_blob"])
def tree_hash(d):
 rows_=[]
 for name,val in d.items():
  mode,oid=("40000",tree_hash(val)) if isinstance(val,dict) else val
  rows_.append((name+("/" if mode=="40000" else ""),mode,name,oid))
 b=b"".join(mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(oid) for _,mode,name,oid in sorted(rows_,key=lambda x:x[0].encode()))
 return git(b,b"tree")
actual_tree=tree_hash(tree)
need(actual_tree==source["tree"]==inp["runtime"]["tree"]=="226cf2f64af2652535531467ac5c1859a69bdcd4","reconstructed whole captured source tree")
for stage,filename in (("source-before","SOURCE_BEFORE.json"),("source-after","SOURCE_AFTER.json"),("donor-source-before","DONOR_SOURCE_BEFORE.json"),("donor-source-after","DONOR_SOURCE_AFTER.json")):
 footer=doc(files[stage+"/stdout.bin"]);need(footer["status"]=="PASS" and footer["files"]==12530 and footer["bytes"]==len(files[filename]) and footer["sha256"]==sha(files[filename]),"actual source capture footer "+stage)
for filename in ("SOURCE_PHYSICAL_BEFORE.json","DONOR_PHYSICAL_BEFORE.json"):
 p=doc(files[filename]);lookup={str(Path(x["path"]).relative_to(p["root"])):x for x in p["files"]}
 for x in source["files"]:
  need(x["path"] in lookup,"physical source inclusion")
  a=lookup[x["path"]];need(a["sha256"]==x["sha256"] and a["bytes"]==x["bytes"],"whole captured physical/source identity "+x["path"])
exe=doc(meta["ARCHIVE_EXECUTION_ORIGINALS.json"]);request=exe["mac_a787_all_archive_request"]
need(request["args"][-1]==exe["mac_a787_all_archive_run"],"actual archive script")
start=body(exe["mac_a787_all_archive_start"]);need(start["job"]["id"]==m["original_archive_job"] and not start["reused"],"one actual archive start")
for k in ("args","cwd","executable","host","idempotency_key"):need(start["job"][k]==request[k],"archive original request "+k)
ts=[body(exe[k]["value"]) for k in ("mac_a787_all_archive_terminal_0","mac_a787_all_archive_terminal_1")]
status=next(x for x in ts if "state" in x)
need(status["job_id"]==m["original_archive_job"] and status["state"]=="succeeded" and status["exit_code"]==0 and not status["timed_out"] and status["output_complete"] and status["output_durable"],"original durable archive terminal")
out={"schema":"hepta.audit.root-mac616-a787-complete127-originals.v1","status":"PASS_COMPLETE_ORIGINAL_ARCHIVE","reader_project_commands":0,"reader_subprocesses":0,"original_product_job":m["original_product_job"],"original_archive_job":m["original_archive_job"],"carrier":pin(raw),"parts":parts,"original_fixed_version_chunk_receipts":chunk_receipts,"archive":pin(archive),"original_members":127,"expanded_bytes":86233558,"all_member_crc_sha256_permissions_and_exact_native9":True,"complete_bookends":bookends,"complete_commands":commands,"complete_streams":streams,"source_capture":{"files":12530,"bytes":sum(x["bytes"] for x in source["files"]),"git_tree":actual_tree,"all_source_rows_match_both_physical_snapshots":True,"source_bytes_not_in_this_archive":True},"prior_natural_result":{"exact_root_review":pin(prior),"passed":2997,"original_skipped_summary":34,"release":"success","new_product_executions":0},"fixed_source_pair":{"core":report["core_sha"],"runtime":report["source_sha"]},"original_source_member_index":pin(meta["MEMBERS.json"]),"scope":{"current_Core69_Runtime775_inherited":False,"cross_boot_recovery":False,"full_native_worker":False,"production_activation":False},"native9_handling":"All original integer identities are parsed and compared by Python exact integers from unchanged original UTF-8. No rounded JS identity is used.","reader_seconds":time.monotonic()-START}
(ROOT/"ROOT_COMPLETE_ARCHIVE_REVIEW.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
print(json.dumps({"status":out["status"],"original_members":127,"whole_bookends":6,"commands":27,"streams":54,"original_chunks":chunk_receipts,"reader_seconds":out["reader_seconds"]},sort_keys=True))
