import ast,base64,hashlib,io,json,pathlib,re,stat,zipfile
R=pathlib.Path("/workspace/scratch/a79e13f2080b/runtime-source-controls-root-r40")
def sha(b):return hashlib.sha256(b).hexdigest()
def j(b):return json.loads(b)
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
raw=(R/"HANDOFF.private.json").read_bytes();assert len(raw)==771358 and sha(raw)=="f52301475a4c37cb350e0a39a3e9d220dd467d6489bf925a24a4d59b7afeefd6"
P=j(raw);qb=(R/"REQUEST.json").read_bytes();assert len(qb)==981077 and sha(qb)=="caa831cb2dbe6353a3ab89f54e539479667d87be741612650627a4e0b373bbb8"
q=j(qb);S=j(q["stdin"]);F={}
for row in P["originals"]:
 b=base64.b64decode(row["base64"],validate=True) if "base64" in row else row["text"].encode()
 assert len(b)==row["bytes"] and sha(b)==row["sha256"],row["name"]
 if "git_blob" in row:assert blob(b)==row["git_blob"]
 assert row["name"] not in F;F[row["name"]]=b
assert len(F)==20 and sum(map(len,F.values()))==434780
assert q["args"][:3]==["-I","-B","-c"] and q["args"][3].encode()==F["RUN.py"] and len(q["args"])==4
assert S["observer"].encode()==F["OBSERVER.py"]
assert q["timeout_seconds"]==240 and q["cpu_quota_percent"]==100 and q["memory_max_bytes"]==1073741824
assert q["idempotency_key"]=="hia-core69-source-controls-parallel-original13-candidate21-a79e-r2"
assert S["head"]=="ea3fdce136161c85d073e58e7168d3a2d6845f00" and S["tree"]=="1122099979a19d14d45860d67e99299a7af6008b"
source_names={".github/scripts/hia_cloud_source_pair.py":("factory_before","factory_after"),".github/scripts/test_hia_cloud_source_pair_env.py":("before","after")}
for change in P["changes"]:
 before,after=change["before"],change["after"];current=before["text"]
 for val in (before,after):
  b=val["text"].encode();assert len(b)==val["bytes"] and sha(b)==val["sha256"] and blob(b)==val["git_blob"]
 k1,k2=source_names[change["path"]];assert S[k1]==current and S[k2]==after["text"]
 for span in change["spans"]:
  b=current.encode();assert len(b)==span["stage_before"]["bytes"] and sha(b)==span["stage_before"]["sha256"]
  n=span["offset"];assert current[n:n+len(span["before"])]==span["before"]
  current=current[:n]+span["after"]+current[n+len(span["before"]):]
  b=current.encode();assert len(b)==span["stage_after"]["bytes"] and sha(b)==span["stage_after"]["sha256"]
 assert current==after["text"]
 for span in reversed(change["spans"]):
  n=span["offset"];assert current[n:n+len(span["after"])]==span["after"]
  current=current[:n]+span["before"]+current[n+len(span["after"]):]
 assert current==before["text"]
dump=lambda n:ast.dump(n,include_attributes=False)
func=lambda t:{n.name:n for n in t.body if isinstance(n,ast.FunctionDef)}
a,b=map(lambda k:func(ast.parse(S[k])),("factory_before","factory_after"))
assert len(a)==26 and len(b)==27 and set(b)-set(a)=={"run_source_control_commands"}
assert [k for k in a if dump(a[k])!=dump(b[k])]==["child_source_controls"]
old=ast.parse(S["before"]);new=ast.parse(S["after"]);classes=lambda t:{n.name:n for n in t.body if isinstance(n,ast.ClassDef)}
oc,nc=classes(old),classes(new);assert len(oc)==3 and len(nc)==4 and set(nc)-set(oc)=={"SourceControlConcurrencyTests"}
assert all(dump(n)==dump(nc[k]) for k,n in oc.items())
new.body=[n for n in new.body if not(isinstance(n,ast.ClassDef) and n.name=="SourceControlConcurrencyTests")]
assert dump(new)==dump(old)
report=j(F["REPORT.json"]);assert report["status"]=="PASS_METADATA_CONCURRENCY_CONTROLS" and report["metadata_only"] is True and report["project_writers_executed"]==0
assert report["budget_seconds"]==180 and report["cleanup_seconds"]==3 and report["elapsed"]<180
assert report["closure"]==[] and report["ECHILD"] is True and len(report["commands"])==34
assert all(c["returncode"]==c["expected_exit"]==0 and c["timed_out"] is False and c["cleanup"]==[] for c in report["commands"])
counts={}
for tag,key,n,label in (("ORIGINAL","original_thirteen",13,"original-thirteen"),("CANDIDATE","candidate_twenty_one",21,"candidate-twenty-one")):
 e=j(F[tag+"_EVENTS.json"]);assert e==report[key] and e["exit_code"]==0
 ids=e["discovered"];assert len(ids)==len(set(ids))==n and set(e["outcomes"])==set(ids)
 assert set(e["outcomes"].values())=={"success"} and len(e["events"])==2*n
 for test in ids:
  rows=[x for x in e["events"] if x["id"]==test]
  assert [x["event"]for x in rows]==["start","complete"] and rows[1]["outcome"]=="success"
  assert rows[0]["monotonic_ns"]<rows[1]["monotonic_ns"]
 err=F["commands/"+label+"/stderr.bin"].decode()
 assert re.search(r"(?m)^Ran "+str(n)+r" tests in ",err) and re.search(r"(?m)^OK$",err)
 assert "skipped=" not in err and "FAILED" not in err
 counts[tag]={"discovered":n,"events":2*n,"natural_ids":ids}
assert set(counts["ORIGINAL"]["natural_ids"])<set(counts["CANDIDATE"]["natural_ids"])
fixture_checks={}
for tag in ("ORIGINAL","CANDIDATE"):
 index=j(F[tag+"_EVENTS.FIXTURE_INDEX.json"]);archive=F[tag+"_EVENTS.FIXTURE_ORIGINALS.zip"]
 assert len(archive)==index["archive"]["bytes"] and sha(archive)==index["archive"]["sha256"]
 entries=[e for case in index["cases"] for e in case["entries"]]
 expected={e["member"]:e for e in entries if e["kind"]=="regular"}
 assert len(expected)==len(entries)
 command_count=0;raw_bytes=0
 with zipfile.ZipFile(io.BytesIO(archive)) as z:
  assert set(z.namelist())==set(expected) and len(z.namelist())==len(expected)
  assert z.testzip() is None
  for zi in z.infolist():
   e=expected[zi.filename];payload=z.read(zi)
   assert len(payload)==e["bytes"] and sha(payload)==e["sha256"]
   assert stat.S_IMODE(zi.external_attr>>16)==e["mode"] and stat.S_ISREG(zi.external_attr>>16)
   raw_bytes+=len(payload)
   if zi.filename.endswith("/COMMAND.json"):
    c=j(payload);command_count+=1
    prefix=zi.filename.rsplit("/",1)[0]
    for stream in ("stdout","stderr"):
     data=z.read(prefix+"/"+stream)
     assert c[stream]["bytes"]==len(data) and c[stream]["sha256"]==sha(data)
 fixture_checks[tag]={"cases":len(index["cases"]),"members":len(expected),"raw_bytes":raw_bytes,"actual_COMMAND_records":command_count,"all_crc_sha_modes":True}
start=j(F["H_START_R2.json"]);terminal=j(F["H_STATUS_R2.json"]);live=j((R/"LIVE_R2_STATUS.json").read_bytes())
assert start["reused"] is False and start["launch"]["ok"] is True and start["job"]["launch_state"]=="launched"
job=start["job"];assert job["id"]==terminal["job_id"]==live["job_id"]=="1a2d31e7b23-5600-2321"
assert job["args"]==q["args"] and job["executable"]==q["executable"] and job["cwd"]==q["cwd"] and job["host"]==q["host"]
assert job["idempotency_key"]==q["idempotency_key"] and set(job["env_keys"])==set(q["env"])
assert job["request_digest"]==P["typed_requests"][1]["request_digest"]=="fa50fb44b9adcdc48118c2005a0fe09f4a9e0d2b223f17cbb2363c421091a9d3"
for h in (terminal,live):
 assert h["state"]=="succeeded" and h["exit_code"]==0 and h["output_complete"] is True and h["output_durable"] is True
 assert h["timed_out"] is False and h["cancelled"] is False and h["automatic_retry"] is False
assert terminal["launch_nonce"]==live["launch_nonce"] and terminal["log_bytes"]==live["log_bytes"]
streams=j(F["H_STREAMS_R2.json"]);assert streams["job_id"]==job["id"]
out=bytes.fromhex(streams["stdout"]["bytes_hex"]);err=bytes.fromhex(streams["stderr"]["bytes_hex"])
assert streams["stdout"]["offset"]==streams["stderr"]["offset"]==0 and streams["stdout"]["eof"] and streams["stderr"]["eof"]
assert len(out)==streams["stdout"]["size"]==streams["stdout"]["next_offset"]==terminal["log_bytes"]["stdout"]["seen"]
assert len(err)==streams["stderr"]["size"]==streams["stderr"]["next_offset"]==0
footer=j(out.decode().splitlines()[-1]);assert footer["status"]==report["status"] and footer["closure"]==[]
assert footer["report"]["bytes"]==len(F["REPORT.json"]) and footer["report"]["sha256"]==sha(F["REPORT.json"]) and footer["report"]["git_blob"]==blob(F["REPORT.json"])
commit=F["COMMIT_HEAD.raw"];assert hashlib.sha1(b"commit "+str(len(commit)).encode()+b"\0"+commit).hexdigest()==S["head"]
assert P["candidate"]["parent"]==S["head"] and P["candidate"]["tree"]=="f4cbc60cfac3d5aeec74e9043d38dcb6099e3164"
assert P["candidate"]["files"]==12530 and P["candidate"]["bytes"]==496449777
expected_blobs={".github/scripts/hia_cloud_source_pair.py":("7942dbea3b3ee9023fcf8d9cffc81dc15e16ab47","d5a03c8a795974dc6087d09077473c0cff897c9f"),".github/scripts/test_hia_cloud_source_pair_env.py":("19fbf6189ed344501e8de6132d62915a0c1e35ab","3e6a304b20cbf18132a4e5904ca16b820823f593")}
for c in P["changes"]:assert (c["before"]["git_blob"],c["after"]["git_blob"])==expected_blobs[c["path"]]
assert P["scope"]["ordinary_checkout_qualified"] is False and P["scope"]["project_writers_executed"]==0
result={"schema":"hepta.audit.root-r2-source-control-concurrency-original-review.v1","status":"PASS","source":P["source"],"candidate":{"parent":P["candidate"]["parent"],"tree":P["candidate"]["tree"],"files":12530,"bytes":496449777},"input_packet":{"git_blob":"63a0663318096e03f847d8fc7a8736650007d661","bytes":len(raw),"sha256":sha(raw)},"typed_request":{"git_blob":"7e8fb558d7ad4982eb6aed5bfed21184b3dab7f6","bytes":len(qb),"sha256":sha(qb),"stdin_bytes":len(q["stdin"].encode()),"stdin_sha256":sha(q["stdin"].encode())},"all_originals":{"files":20,"bytes":sum(map(len,F.values())),"all_sha256":True},"sequential_reversible_spans":[len(c["spans"])for c in P["changes"]],"unchanged_production_function_asts":25,"original_thirteen_test_classes_unchanged":True,"natural_controls":counts,"fixture_archives":fixture_checks,"H":{"job":job["id"],"unique_launch":True,"complete":True,"durable":True,"exit":0,"original_start_and_exact_script_bound":True,"live_terminal_and_footer_bound":True},"actual_owner":{"whole_seconds":report["elapsed"],"limit":180,"cleanup":3,"commands":34,"ECHILD":True,"closure":[]},"source_scope":P["scope"]["source_scope"],"original_production_limits":P["scope"]["original_production_budgets"],"actual_project_control_groups_executed_here":False,"source_generation_qualified_here":False,"project_reruns":0}
with (R/"ROOT_R2_REVIEW.json").open("x") as f:json.dump(result,f,sort_keys=True,indent=2);f.write("\n")
print(json.dumps({k:v for k,v in result.items() if k!="natural_controls"},sort_keys=True))
