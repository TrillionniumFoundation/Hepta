"""Read complete retained original data only; never execute artifact code."""
import collections,hashlib,json,os,pathlib,stat,sys,time
p=json.load(sys.stdin)
root=pathlib.Path(p["root"])
assert root.resolve(strict=True)==root
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def stamp(s):
 return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
values={}; identities={}; raw_values={}
for row in p["inputs"]:
 path=pathlib.Path(row["retained_path"])
 assert path.resolve(strict=True)==path and path.parent==root/"evidence/selected"
 before=path.lstat()
 assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
 with path.open("rb") as f:
  assert stamp(os.fstat(f.fileno()))==stamp(before)
  raw=f.read()
  assert stamp(os.fstat(f.fileno()))==stamp(before)==stamp(path.lstat())
 identity=pin(raw)
 assert all(identity[k]==row[k] for k in identity)
 raw_values[row["name"]]=raw
 identities[row["name"]]={"original_path":row["path"],"pin":identity,"stat":stamp(before)}
 values[row["name"]]=[json.loads(line) for line in raw.splitlines()] if row["name"].endswith(".jsonl") else json.loads(raw)
cases=values["originals/complete-inputs.json"]["cases"]
ids=[x["id"] for x in cases]
assert len(ids)==len(set(ids))
progress=values["complete-vm/candidate/progress.jsonl"]
pairs=len(progress)//2
for ordinal in range(pairs):
 assert progress[2*ordinal]=={"event":"start","id":ids[ordinal],"ordinal":ordinal}
 assert progress[2*ordinal+1]=={"event":"stop","id":ids[ordinal],"ordinal":ordinal}
if len(progress)%2:
 assert progress[-1]=={"event":"start","id":ids[pairs],"ordinal":pairs}
entries=values["complete-vm/candidate/entry-counts.jsonl"]
assert [x["id"] for x in entries]==ids[:len(entries)]
assert all(type(x["entries"]) is int and x["entries"]>=0 for x in entries)
method_counts=collections.Counter(x["method"] for x in cases)
completed_counts=collections.Counter(x["method"] for x in cases[:pairs])
method_entries=collections.Counter()
for ordinal,row in enumerate(entries):
 method_entries[cases[ordinal]["method"]]+=row["entries"]
outer=values["suite.result.json"]; start=values["suite.start.json"]; candidate=values["complete-vm/candidate.start.json"]
assert outer["started_time_ns"]==start["started_time_ns"]
report={
 "schema":"hepta.d30.bootstrap.original-failure-full-data-analysis.v1",
 "status":"DIAGNOSTIC_ONLY_ORIGINAL_GATE_FAILED",
 "original_gate_repeated":False,"artifact_code_executed":False,
 "input_identities":identities,
 "source":"cebadcf62caa95c50ba989751963c5edc82b42de","run":47429008433,"job":145377049906,
 "complete_domain_cases":len(cases),"domain_by_method":dict(method_counts),
 "candidate_progress":{"rows":len(progress),"completed_cases":pairs,"started_cases":pairs+len(progress)%2,
  "entire_order_matches_original_input_prefix":True,"tail":progress[-4:],
  "completed_by_method":dict(completed_counts)},
 "candidate_entries":{"rows":len(entries),"total_entries":sum(x["entries"] for x in entries),
  "by_method":dict(method_entries),"last":entries[-1] if entries else None,
  "entire_order_matches_original_input_prefix":True},
 "originals":{},
 "outer":{"timeout":outer["timeout"],"timeout_seconds":outer["timeout_seconds"],
   "cleanup_seconds":outer["cleanup_seconds"],"elapsed_seconds":outer["elapsed_seconds"],
   "returncode":outer["returncode"],"report":outer["report"],"cleanup":outer["cleanup"],
   "supervisor_error":outer["supervisor_error"],"cleanup_error":outer["cleanup_error"]},
 "candidate":{"pid":candidate["pid"],"timeout_seconds":candidate["timeout_seconds"],
  "before_candidate_seconds":(candidate["started_time_ns"]-start["started_time_ns"])/1e9,
  "available_outer_work_seconds":outer["timeout_seconds"]-(candidate["started_time_ns"]-start["started_time_ns"])/1e9,
  "until_observed_outer_end_seconds":(outer["ended_time_ns"]-candidate["started_time_ns"])/1e9,
  "own_result_present":False,"own_final_report_present":False},
 "suite_events":values["suite/events.jsonl"],
 "tree_terminal":values["suite.tree-terminal.json"],
 "original_inputs_bytes_and_nine_stamps_unchanged":True,
}
for label in ("basis-first","basis-second","complete-first","complete-second"):
 value=values["originals/"+label+"/report.json"]
 report["originals"][label]={key:value[key] for key in ("schema","status","lane","count","native_or_VM_entries","differences","late_differences") if key in value}
 report["originals"][label]["source_before_equals_after"]=value["source_before"]==value["source_after"]
 report["originals"][label]["ordered_ids_match"]=value["ordered_ids"]==(ids if label.startswith("complete-") else [x["id"] for x in cases[:232]])
auth=values["originals/authority.json"]
report["authority"]={key:auth[key] for key in ("schema","count","base_count","native_or_VM_entries","originals_equal","late_channel_complete_and_equal","process_terminal_complete","complete_inputs")}
assert auth["count"]==len(cases) and auth["ordered_ids"]==ids
for row in p["inputs"]:
 path=pathlib.Path(row["retained_path"])
 assert stamp(path.lstat())==identities[row["name"]]["stat"] and path.read_bytes()==raw_values[row["name"]]
raw=(json.dumps(report,indent=2,sort_keys=True)+"\n").encode()
target=root/"bootstrap-full-data-analysis-v1.json"
with target.open("xb") as f:
 assert f.write(raw)==len(raw);f.flush();os.fsync(f.fileno())
assert target.read_bytes()==raw
print(json.dumps({"path":str(target),"pin":pin(raw),"status":report["status"],
 "count":len(cases),"complete":pairs,"entries":report["candidate_entries"]["total_entries"]},sort_keys=True),flush=True)
