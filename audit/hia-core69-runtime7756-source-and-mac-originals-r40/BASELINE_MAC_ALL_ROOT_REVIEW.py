import hashlib,json,re,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
START=time.monotonic()
def need(v,m):
 if not v: raise ValueError(m)
def sha(b): return hashlib.sha256(b).hexdigest()
def gb(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:
  need(k not in d,"duplicate JSON key "+k);d[k]=v
 return d
def doc(b): return json.loads(b,object_pairs_hook=unique)
raw=(ROOT/"PACKET.json").read_bytes()
need(len(raw)==745018 and sha(raw)=="2dbf8cb14b06d380365d36c4bdee6bf765daf09dfb3c048d7fc97e11412cb9de","whole packet")
p=doc(raw);files={};pins=[]
for x in p["originals"]:
 b=x["text"].encode();n=x["name"]
 need(n not in files and len(b)==x["bytes"] and sha(b)==x["sha256"],"full original "+n)
 if x.get("git_blob"): need(gb(b)==x["git_blob"],"Git original "+n)
 files[n]=b;pins.append({"name":n,"bytes":len(b),"sha256":sha(b),"git_blob":gb(b)})
need(len(files)==9 and sum(map(len,files.values()))==661856,"all nine complete originals")
r=doc(files["REPORT.json"]);q=p["typed_request"]["request"]
start=doc(files["H_START.json"]);status=doc(files["H_STATUS.json"]);streams=doc(files["H_STREAMS.json"])
live=doc((ROOT/"LIVE_STATUS.json").read_bytes());ls=doc((ROOT/"LIVE_STREAMS.json").read_bytes())
job="1a2d2f731bc-5600-2034"
for s in (status,live):
 need(s["job_id"]==job and s["state"]=="succeeded" and s["exit_code"]==0 and not s["timed_out"] and not s["cancelled"] and not s["automatic_retry"] and s["output_complete"] and s["output_durable"] and s["terminal_publication_confirmed"],"authoritative original terminal")
need(start["job"]["id"]==job and not start["reused"],"one natural original launch")
for k in ("args","executable","cwd","idempotency_key","host"):
 need(start["job"][k]==q[k],"typed actual request "+k)
need(q["timeout_seconds"]==9060 and q["args"][:3]==["-I","-B","-c"] and q["args"][-1].encode()==files["RUN.py"],"exact executed source")
inp=doc(files["INPUT.json"]);need(doc(q["stdin"])==inp and inp["ready"] is True,"exact input semantics")
need(inp["job_seconds"]==9000 and inp["nextest_seconds"]==3600 and inp["cleanup_seconds"]==3,"original budgets")
need(inp["runtime"]["head"]==r["source_sha"]=="a787e29f70a38a722ed809cbedf1e46af55a7b19" and inp["core"]["head"]==r["core_sha"]=="616daa53ec42f0e155ece0bd0d0af9f102ffdbbc","frozen baseline tuple")
for st in (streams,ls):
 need(st["job_id"]==job and st["stdout"]["offset"]==0 and st["stdout"]["eof"] and st["stderr"]["offset"]==0 and st["stderr"]["eof"] and st["stderr"]["size"]==0,"complete original H streams")
 for name in ("stdout","stderr"):
  x=st[name];b=bytes.fromhex(x["bytes_hex"])
  need(len(b)==x["size"] and b.decode()==x["text"],"exact H stream "+name)
need(streams["stdout"]["text"]==ls["stdout"]["text"],"direct live original stdout")
events=[doc(line) for line in bytes.fromhex(streams["stdout"]["bytes_hex"]).splitlines()]
need(len(events)==28 and all(x["returncode"]==0 and not x["timed_out"] for x in events[:-1]),"27 exact original command events and footer")
footer=events[-1]
need(footer["report"]["bytes"]==len(files["REPORT.json"]) and footer["report"]["sha256"]==sha(files["REPORT.json"]),"original report footer")
need(r["status"]=="PASS" and r["closure"]==[] and r["feature_configuration"]=="all-features","actual original pass")
need(r["cleanup_seconds"]==3 and r["job_wall_minutes"]*60==9000 and r["nextest_wall_minutes"]*60==3600 and r["elapsed_ns"]/1e9<9000,"unchanged job limits")
need(r["original_stage_outcomes"]==r["required_original_stage_outcomes"] and set(r["original_stage_outcomes"].values())=={"success"},"all original stages")
need(not r["old_qualification_inherited"] and not r["production_activated"] and not r["cross_boot_recovery_qualified"],"limited actual qualification scope")
cmt=files["RAW_COMMIT.bin"]
need(hashlib.sha1(b"commit "+str(len(cmt)).encode()+b"\0"+cmt).hexdigest()==r["source_sha"],"actual raw Git commit")
need(sha(cmt)==r["raw_commit"]["sha256"] and len(cmt)==r["raw_commit"]["bytes"],"actual commit report")
cmds=r["commands"];need(len(cmds)==27,"all 27 commands")
for i,c in enumerate(cmds):
 need(c["returncode"]==0 and not c["timed_out"] and c["cleanup"]==[] and c["cleanup_seconds"]==3,"original command terminal "+str(i))
 need(c["finished_ns"]>=c["started_ns"] and c["elapsed_ns"]>=0 and c["elapsed_ns"]/1e9<c["timeout_seconds"],"original command time "+str(i))
 for name in ("stdout","stderr"):
  s=c[name];need(s["bytes"]==s["native9"]["st_size"] and s["native9"]["st_nlink"]==1,"exact integer stream identity")
selected={}
for spec in r["original_commands"]:
 hit=[c for c in cmds if c["argv"]==spec["argv"]]
 need(len(hit)==1,"one actual original stage "+spec["stage"]);selected[spec["stage"]]=hit[0]
need(set(selected)=={"macos_catalog_controls","native_launch_controls","fmt","check","clippy","nextest","release"},"all original stage argv")
nx=selected["nextest"];need(nx["timeout_seconds"]==3600,"original nextest3600")
need(nx["argv"][-6:]==["--all-features","--test-threads","1","--retries","0","--no-fail-fast"],"nextest argv")
for stage,name in (("nextest","NEXTEST.stderr"),("release","RELEASE.stderr")):
 c=selected[stage];b=files[name]
 need(len(b)==c["stderr"]["bytes"] and sha(b)==c["stderr"]["sha256"],"full original stage stderr "+stage)
log=files["NEXTEST.stderr"].decode()
rows=re.findall(r"^\s*PASS \[\s*([0-9.]+)s\] \(\s*(\d+)/(\d+)\) ([^\r\n]+)$",log,re.M)
need(len(rows)==2997 and [int(x[1]) for x in rows]==list(range(1,2998)) and {int(x[2]) for x in rows}=={2997},"all actual completion indexes")
need(len({x[3] for x in rows})==2997,"2997 unique actual test identities")
summ=re.findall(r"^\s*Summary \[([0-9.]+)s\] (\d+) tests run: (\d+) passed, (\d+) skipped$",log,re.M)
need(len(summ)==1 and summ[0][1:]==("2997","2997","34"),"original2997/34 summary")
need(not re.search(r"^\s*(FAIL|TIMEOUT|LEAK|ABORT|TRY \d)",log,re.M),"no failed or retried natural test record")
need(re.search(r"Finished .release. profile \[optimized\] target\(s\) in 7m 57s",files["RELEASE.stderr"].decode()) is not None,"original optimized release completed")
bookends=[]
for before,after in (("source_before","source_after"),("donor_physical_before","donor_physical_after"),("source_physical_before","source_physical_after"),("selected_tools_before","selected_tools_after"),("tool_domains_before","tool_domains_after")):
 a,b=r[before],r[after];need((a["bytes"],a["sha256"])==(b["bytes"],b["sha256"]),"whole bookend reference "+before)
 bookends.append({"domain":before.removesuffix("_before"),"bytes":a["bytes"],"sha256":a["sha256"],"raw_bytes_reviewed":False})
out={"schema":"hepta.audit.root-mac616-a787-all-features-natural-results.v1","status":"PASS_ORIGINAL_RESULT_AND_REFERENCES","reader_product_executions":0,"reader_subprocesses":0,"original_job":job,"source_pair":{"core":r["core_sha"],"runtime":r["source_sha"]},"full_originals":pins,"exact_original_executable_and_script":True,"actual_complete_H_footer":True,"actual_raw_Git_commit":True,"commands":27,"all_commands_exit_zero_and_cleanup_empty":True,"all_original_stage_argv_exact":True,"nextest":{"unique_passed":2997,"natural_completion_sequence":"1..2997","original_skipped_summary":34,"individual_skips_claimed":False,"original_no_retries":True,"original_test_threads":1,"test_summary_seconds":float(summ[0][0]),"whole_command_seconds":nx["elapsed_ns"]/1e9,"original_budget":3600},"release":{"status":"success","seconds":selected["release"]["elapsed_ns"]/1e9},"whole_seconds":r["elapsed_ns"]/1e9,"whole_budget":9000,"cleanup_seconds":3,"H_timeout":9060,"bookend_references":bookends,"full_archive_raw_bookends_review":"PENDING_COMPLETE127_ARCHIVE","scope":{"full_native_worker":False,"production_activation":False,"cross_boot_recovery":False,"current_Core69_or_Runtime5823_inherited":False},"reader_seconds":time.monotonic()-START,"native9_handling":"All identity comparisons use exact Python integers parsed from unchanged original UTF-8; JS displays are not identity evidence."}
(ROOT/"ROOT_RESULT_REVIEW.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
print(json.dumps({"status":out["status"],"files":9,"commands":27,"unique_passed":2997,"original_skipped":34,"release":"success","full_archive":"pending","reader_seconds":out["reader_seconds"]},sort_keys=True))
