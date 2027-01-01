import ast, hashlib, json, pathlib, zipfile, time
ROOT=pathlib.Path("/tmp/hia-runtime-arm-retention-r4-a79e-r35")
OUT=pathlib.Path("/tmp/hia-root-r37")
def sha(b): return hashlib.sha256(b).hexdigest()
def pin(b): return {"bytes":len(b),"sha256":sha(b)}
def require(v,m):
    if not v: raise ValueError(m)
def rawdoc(name): return json.loads((ROOT/name).read_bytes())
delta=rawdoc("FULL_DELTA.json"); handoff=rawdoc("HANDOFF.json")
require(pin((ROOT/"FULL_DELTA.json").read_bytes())=={k:handoff["full_delta"][k] for k in ("bytes","sha256")},"full delta identity")
require(delta["runtime_baseline"]=="a787e29f70a38a722ed809cbedf1e46af55a7b19" and delta["core_baseline"]=="616daa53ec42f0e155ece0bd0d0af9f102ffdbbc","exact candidate base")
def source_pin(row):
    b=row["utf8"].encode(); require(pin(b)=={k:row[k] for k in ("bytes","sha256")},"source byte pin")
    require(hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==row["git_blob"],"actual Git blob verification")
    return b
def reversible(c):
    before,after=source_pin(c["before"]),source_pin(c["after"]); cur=before
    for s in c["spans"]:
        require(sha(cur)==s["stage_before_sha256"],"span original whole source")
        off=s["offset"];a=s["before_utf8"].encode();b=s["after_utf8"].encode()
        require(cur[off:off+len(a)]==a,"span exact old bytes")
        cur=cur[:off]+b+cur[off+len(a):]
        require(sha(cur)==s["stage_after_sha256"],"span resulting whole source")
    require(cur==after,"all spans produce exact candidate")
    for s in reversed(c["spans"]):
        off=s["offset"];a=s["before_utf8"].encode();b=s["after_utf8"].encode()
        require(cur[off:off+len(b)]==b,"reverse exact new bytes")
        cur=cur[:off]+a+cur[off+len(b):]
    require(cur==before,"all spans reverse to exact original")
    return before,after
changes=[]
for c in delta["changes"]:
    before,after=reversible(c)
    require((ROOT/"candidate"/c["path"]).read_bytes()==after,"physical candidate exact")
    for stage in c["review_chain"]:reversible(stage)
    require(c["review_chain"][-1]["after"]["utf8"]==c["after"]["utf8"],"R4 review chain final")
    changes.append({"path":c["path"],"before":pin(before),"after":pin(after),"git_blob":c["after"]["git_blob"],"spans":len(c["spans"]),"review_chain_spans":[len(s["spans"]) for s in c["review_chain"]]})
tests=next(c for c in delta["changes"] if c["path"].startswith("tests/test_"))
r3=tests["review_chain"][-1]["before"]["utf8"];r4=tests["after"]["utf8"]
def methods(s):
    return {c.name+"."+m.name:ast.dump(m,include_attributes=False)
            for c in ast.parse(s).body if isinstance(c,ast.ClassDef)
            for m in c.body if isinstance(m,ast.FunctionDef) and m.name.startswith("test_")}
m3,m4=methods(r3),methods(r4)
require(len(m3)==104 and len(m4)==105 and all(m4.get(k)==v for k,v in m3.items()),"all 104 prior method ASTs preserved")
added=sorted(set(m4)-set(m3));require(added==["ProducerBusinessRoleControls.test_anchor_list_rejects_every_trailing_nondict_or_extra_target"],"single R4 regression")
r=rawdoc("controls/REPORT.json");t=rawdoc("controls/TEST_REPORT.json");f=rawdoc("controls/FINAL.json")
require(r["status"]==f["status"]==t["status"]=="PASS" and r["returncode"]==0,"actual R4 control terminal")
require(r["ECHILD"] and r["group_absent"] and not r["closure"] and not r["cleanup_errors"],"actual owner closure")
require(r["seconds"]==180 and r["cleanup_seconds"]==3 and 0 < r["elapsed_ns"] <= f["elapsed_ns"] == 67322950057 < 180_000_000_000,"original owner budget and elapsed")
require(t["tests_run"]==105 and len(t["discovered"])==105 and len(set(t["discovered"]))==105 and len(t["events"])==210,"exact discovered tests and all events")
require(not t["failures"] and not t["errors"] and not t["skips"],"no failed or skipped control")
archive=ROOT/"ORIGINALS.zip"
with zipfile.ZipFile(archive) as z:
    require(len(z.namelist())==len(set(z.namelist()))==75 and z.testzip() is None,"all75 original archive CRC")
    members={n:pin(z.read(n)) for n in z.namelist()}
    require(z.read("r4/controls-r1/SOURCE_BEFORE.json")==z.read("r4/controls-r1/SOURCE_AFTER.json"),"source bookends identical")
    require(z.read("r4/controls-r1/TOOLS_BEFORE.json")==z.read("r4/controls-r1/TOOLS_AFTER.json"),"full tool bookends identical")
    for n in ("REPORT.json","FINAL.json","TEST_REPORT.json","SOURCE_RELATION.json","stdout.bin","stderr.bin"):
        require(z.read("r4/controls-r1/"+n)==(ROOT/"controls"/n).read_bytes(),"local original control readback "+n)
out={"schema":"hia.audit.arm-retention-r4.root-review.v1","status":"PASS_SOURCE_AND_ORIGINAL_CONTROLS_REVIEW","runtime_base":delta["runtime_baseline"],"core_base":delta["core_baseline"],"changes":changes,"all_reversible_spans_checked":True,"prior_104_test_ASTs_unchanged":True,"added_regression":added,"actual_original_controls":{"job_id":"1a2d298cfab-5600-1995","tests":105,"events":210,"seconds":f["elapsed_ns"]/1e9,"report_elapsed_ns":r["elapsed_ns"],"owner_budget_seconds":180,"cleanup_seconds":3,"ECHILD":True,"group_absent":True,"closure":[]},"archive":pin(archive.read_bytes()),"archive_members":members,"semantic_review":{"business_role_joins_exact_original_call_and_tool":True,"portable_import_emit_request_and_report_bytes_bound":True,"sole_core_admission_receipt_bound_to_emit":True,"three_distinct_business_owner_ids":True,"exact_two_dict_producer_anchors_ordered":True,"extra_nondict_anchor_no_longer_filtered":True},"scope":{"product_executions_by_review":0,"old_producer_missing_originals_reconstructed":False,"core_admission_process_or_stdin_claimed_complete":False,"qualified_new_producer_run":False,"source_integration_reviewed":True}}
b=(json.dumps(out,sort_keys=True,indent=2)+"\n").encode();p=OUT/"ARM_R4_Root_Review.json"
with p.open("xb") as stream:stream.write(b)
print(json.dumps({"path":str(p),**pin(b),"status":out["status"],"tests":105,"actual_original_seconds":f["elapsed_ns"]/1e9,"product_executions":0}))
