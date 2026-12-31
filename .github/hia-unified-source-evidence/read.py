"""Read one final source observation archive without importing project code."""
import base64,hashlib,io,json,lzma,math,os,pathlib,re,subprocess,time,zipfile
BEGAN=time.monotonic()
HERE=pathlib.Path(__file__).resolve().parent
B=json.loads((HERE/"BINDING.json").read_bytes())
assert B["ready"] is True and type(B["artifact"]) is int
assert type(B["archive_bytes"]) is int and 0<B["archive_bytes"]<=256<<20
assert re.fullmatch("[0-9a-f]{64}",B["archive_sha256"])
OUT=pathlib.Path(os.environ["RUNNER_TEMP"])/"source110-r7-original-readback-r1"
OUT.mkdir(mode=0o700)
def sha(data):return hashlib.sha256(data).hexdigest()
def git_id(kind,data):return hashlib.sha1(kind+b" "+str(len(data)).encode()+b"\0"+data).hexdigest()
def wire(value):return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def valid_name(name):
    assert type(name) is str and name and "\\" not in name and not name.startswith("/")
    assert all(part not in ("",".","..") for part in name.split("/"))
    return name
def content_pin(data):return {"bytes":len(data),"sha256":sha(data)}
def match_pin(data,reference):
    assert len(data)==reference["bytes"] and sha(data)==reference["sha256"]
def read_zip(raw,scope):
    result={};records=[]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        assert 0<len(infos)<=8192 and len({i.filename for i in infos})==len(infos)
        assert sum(i.file_size for i in infos)<=512<<20 and z.testzip() is None
        for i in infos:
            valid_name(i.filename.rstrip("/"))
            if i.is_dir():continue
            assert i.file_size<=64<<20
            data=z.read(i);result[i.filename]=data
            records.append({"path":i.filename,"bytes":len(data),"sha256":sha(data),"crc32":i.CRC})
    return result,records
def emit(path,data):
    info={"path":path,**content_pin(data)}
    print("HIA_SOURCE_ORIGINAL_BEGIN "+json.dumps(info,sort_keys=True),flush=True)
    encoded=base64.b64encode(data).decode("ascii")
    for offset in range(0,len(encoded),4096):
        print("HIA_SOURCE_ORIGINAL_CHUNK "+str(offset)+" "+encoded[offset:offset+4096],flush=True)
    print("HIA_SOURCE_ORIGINAL_END",flush=True);selected.append(info)
def source_row(data,mode):
    assert mode in ("100644","100755")
    return {"mode":mode,"bytes":len(data),"sha256":sha(data),"git_blob":git_id(b"blob",data)}
def canonical_rows(rows):
    assert type(rows) is list and len({row["path"] for row in rows})==len(rows)
    return {valid_name(row["path"]):{key:row[key] for key in ("mode","bytes","sha256","git_blob")} for row in rows}
def tree_id(rows):
    root={}
    for path,row in rows.items():
        parts=valid_name(path).split("/");current=root
        for part in parts[:-1]:
            if part not in current:current[part]={}
            assert type(current[part]) is dict
            current=current[part]
        assert parts[-1] not in current
        assert row["mode"] in ("100644","100755") and re.fullmatch("[0-9a-f]{40}",row["git_blob"])
        current[parts[-1]]=(row["mode"],row["git_blob"])
    def finish(node):
        body=[]
        for name,value in sorted(node.items(),key=lambda x:x[0].encode()+(b"/" if type(x[1]) is dict else b"")):
            mode,oid=("40000",finish(value)) if type(value) is dict else value
            body.append(mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(oid))
        return git_id(b"tree",b"".join(body))
    return finish(root)
with (OUT/"ORIGINAL_ARTIFACT.zip").open("xb") as stream:
    transport=subprocess.run(["gh","api",f"/repos/TrillionniumFoundation/Hepta/actions/artifacts/{B['artifact']}/zip"],
        stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.PIPE,timeout=120)
os.environ.pop("GH_TOKEN",None)
assert transport.returncode==0,repr(transport.stderr)
raw=(OUT/"ORIGINAL_ARTIFACT.zip").read_bytes()
match_pin(raw,{"bytes":B["archive_bytes"],"sha256":B["archive_sha256"]})
outer,outer_records=read_zip(raw,"official-artifact")
compact=outer["UNIFIED_SOURCE_OBSERVATION_READBACK.zip"]
match_pin(compact,B["compact_archive"])
original,original_records=read_zip(compact,"complete-originals")
inventory_raw=original["FULL_MEMBERS.json"];assert outer["FULL_MEMBERS.json"]==inventory_raw
inventory=json.loads(inventory_raw)
assert type(inventory) is list and len({row["relative_path"] for row in inventory})==len(inventory)
expected={valid_name(row["relative_path"]) for row in inventory}
assert set(original)==expected|{"FULL_MEMBERS.json"}
assert set(outer)==set(original)|{"UNIFIED_SOURCE_OBSERVATION_READBACK.zip"}
for row in inventory:
    name=row["relative_path"];assert original[name]==outer[name];match_pin(original[name],row)
for name,data in original.items():assert outer[name]==data
for name,pin in B["frozen_inputs"].items():match_pin(original[name],pin)
report=json.loads(original["REPORT.json"]);cfg=json.loads(original["INPUT.json"])
assert report["budgets"]==cfg["budgets"]=={
    "whole_seconds":570,"generation_owner_seconds":180,"authors_owner_seconds":300,"cleanup_seconds":3}
assert report["schema"]=="hepta.audit.explicit-unified-current-source-generation.v2"
assert cfg["schema"]=="hepta.audit.unified-current-source-input.v2"
assert report["author_budget_profile"]=="explicit-source-author110-300-v1"
assert report["original_product_source_aggregate180_requirement"] is False
assert report["prior_aggregate180_failures_preserved"] is True
assert report["aggregate180_qualification_inherited"] is False
assert cfg["author_owner"]==B["external_author_owner"]
assert set(cfg["author_owner"])=={"path","bytes","sha256","git_blob"}
assert cfg["author_owner"]["path"]==".github/scripts/hia_source_author_replay_owner.py"
if "AUTHOR_OWNER.py" in original:
    author_owner_raw=original["AUTHOR_OWNER.py"]
    match_pin(author_owner_raw,cfg["author_owner"])
    assert git_id(b"blob",author_owner_raw)==cfg["author_owner"]["git_blob"]
    reconstructed=author_owner_raw.decode("utf-8")
    owner_spans=(
        ('"""Linux-only owner for one cold qualification and its ordinary descendants.',
         '"""Linux-only owner for one explicit 300-second source-author replay.'),
        ('SCHEMA = "hepta.hia.selfhost-process-owner.v1"',
         'SCHEMA = "hepta.audit.source-author-replay-owner.v1"'),
        ('QUALIFICATION_SECONDS = 180','QUALIFICATION_SECONDS = 300'),
    )
    for old,new in reversed(owner_spans):
        assert reconstructed.count(new)==1
        reconstructed=reconstructed.replace(new,old)
    reconstructed=reconstructed.encode("utf-8")
    match_pin(reconstructed,B["original_core_owner"])
    assert git_id(b"blob",reconstructed)==B["original_core_owner"]["git_blob"]
assert report["validation_checkout"]=={"commit":B["source_head"],"tree":B["source_tree"],"parents":[B["base"]]}
assert cfg["validation_branch"]==B["source_branch"] and cfg["base_commit"]==B["base"]
assert cfg["base_tree"]==B["base_tree"] and cfg["base_files"]==7197 and cfg["base_bytes"]==293360988
assert len(cfg["patches"])==34 and len(cfg["original_maintenance_commands"])==110 and cfg["expected_generated_outputs"]==277
if B.get("report_pin") is not None:match_pin(original["REPORT.json"],B["report_pin"])
passed=report["status"]=="PASS_EXPLICIT_UNIFIED_THREE_SLOT_ORIGINAL110_OBSERVATION"
final_return=json.loads(B["final_return_raw"])
assert final_return["schema"]=="hepta.audit.unified-source-final-budget-observation.v1"
assert final_return["original_whole_seconds"]==570 and final_return["report_status"]==report["status"]
actual_success=(passed and B["source_conclusion"]=="success" and final_return["complete_before_final_return"] is True
    and final_return["elapsed_ns_including_archive_and_readback"]<=570_000_000_000)
checks={"original_status":report["status"],"original_closure_errors":report["closure_errors"],
    "whole_elapsed_ns_before_packaging":report["whole_elapsed_ns"],"owners":[],
    "full_original_inventory_equal":True}
base_evidence=canonical_rows(json.loads(original["SOURCE_BASE.json"]))
assert len(base_evidence)==7197 and sum(row["bytes"] for row in base_evidence.values())==293360988
assert tree_id(base_evidence)==B["base_tree"]
patched_evidence=canonical_rows(json.loads(original["SOURCE_PATCHED.json"]))
expected_patched=dict(base_evidence)
for patch in cfg["patches"]:
    name=valid_name(patch["path"])
    assert (base_evidence[name]["git_blob"] if name in base_evidence else None)==patch["before_blob"]
    expected_patched[name]=patch["after"]
assert patched_evidence==expected_patched and len(patched_evidence)==7212
assert tree_id(patched_evidence)==report["authored_candidate"]["tree"]
empty_evidence=canonical_rows(json.loads(original["SOURCE_EMPTY_SLOTS.json"]))
generated_evidence=canonical_rows(json.loads(original["SOURCE_AFTER_GENERATION.json"]))
slots=("examples/hia_bootstrap/source_current_release_inventory.hepta",
       "examples/hia_bootstrap/source_release_cold_admit.hepta","docs/HIA_NATIVE_SOURCE_AUTHORITY.json")
expected_empty=dict(patched_evidence)
for name in slots:expected_empty[name]=source_row(b"",patched_evidence[name]["mode"])
assert empty_evidence==expected_empty
generation=json.loads(original["generation/REPORT.json"])
assert generation["status"]=="PASS_EXPLICIT_CURRENT_CONSTRUCTION_GENERATION"
assert set(generated_evidence)==set(empty_evidence)
for name,row in generated_evidence.items():
    if name in slots:
        assert {"bytes":row["bytes"],"sha256":row["sha256"]}==generation["candidate"]["generated"][name]
    else:assert row==empty_evidence[name]
checks["source_preparation"]={"base_files":len(base_evidence),"base_tree":tree_id(base_evidence),
    "authored_files":len(patched_evidence),"authored_paths":len(cfg["patches"]),
    "authored_tree":tree_id(patched_evidence),"empty_slots":list(slots),
    "generation_status":generation["status"],"three_output_pins":generation["candidate"]["generated"],
    "non_slot_full_rows_unchanged":True}
if "SOURCE_FAILED_AFTER.json" in original:
    failed=canonical_rows(json.loads(original["SOURCE_FAILED_AFTER.json"]))
    checks["failed_source_relation"]={"same_path_domain":set(failed)==set(generated_evidence),
        "changed_since_generation":sorted(name for name in set(failed)|set(generated_evidence)
            if failed.get(name)!=generated_evidence.get(name)),
        "complete_rows_pin":content_pin(original["SOURCE_FAILED_AFTER.json"])}
for phase in ("generation-owner","authors-owner"):
    prefix=phase+"/";needed=[prefix+x for x in ("owner.json","owner.json.request.json","RETURNED.json")]
    if not all(x in original for x in needed):
        checks["owners"].append({"phase":phase,"present":False});continue
    receipt_raw,request_raw,returned_raw=[original[x] for x in needed]
    receipt,request,returned=map(json.loads,(receipt_raw,request_raw,returned_raw))
    relation=(set(returned)==set(receipt)|{"supervisor_returncode","receipt_sha256"}
              and all(returned[k]==v for k,v in receipt.items()))
    known=report["phases"].get(phase)
    assert relation and returned["receipt_sha256"]==sha(receipt_raw) and receipt["request_sha256"]==sha(request_raw)
    assert known is not None and known["returned"]==returned and known["command"]==request["command"]
    qualification=180 if phase=="generation-owner" else 300
    owner_schema=("hepta.hia.selfhost-process-owner.v1" if phase=="generation-owner"
                  else "hepta.audit.source-author-replay-owner.v1")
    implementation=B["original_core_owner"] if phase=="generation-owner" else B["external_author_owner"]
    assert request["qualification_seconds"]==receipt["qualification_seconds"]==qualification
    assert request["cleanup_seconds"]==receipt["cleanup_seconds"]==3
    assert request["deadline_ns"]-request["started_ns"]==qualification*1_000_000_000
    assert request["schema"]==receipt["schema"]==known["owner_schema"]==owner_schema
    assert request["implementation_sha256"]==receipt["implementation_sha256"]==implementation["sha256"]
    assert all(known["owner_implementation"][key]==implementation[key] for key in ("bytes","sha256"))
    expected_implementation=(pathlib.Path(request["cwd"])/"tools/hia_selfhost_process_owner.py"
        if phase=="generation-owner" else pathlib.Path(request["receipt_path"]).parent.parent/"AUTHOR_OWNER.py")
    assert known["owner_implementation"]["path"]==str(expected_implementation)
    if phase=="authors-owner":
        assert "AUTHOR_OWNER.py" in original
        match_pin(original["AUTHOR_OWNER.py"],known["owner_implementation"])
    cleanup=receipt["cleanup"]
    complete=(receipt["status"]=="OWNED_PROCESS_COMPLETED" and receipt["returncode"]==0
      and returned["supervisor_returncode"]==0 and not receipt["timed_out"] and receipt["exit_observed_before_deadline"]
      and receipt["interrupted_signals"]==[] and not receipt["event_overflow"] and cleanup["complete"]
      and cleanup["observed_echild"] and cleanup["leader_reaped"] and not cleanup["deadline_exceeded"]
      and cleanup["errors"]==[] and cleanup["remaining_direct_children"]==[] and cleanup["elapsed_ns"]<=3_000_000_000)
    checks["owners"].append({"phase":phase,"present":True,"complete":complete,
       "raw_receipt":content_pin(receipt_raw),"raw_request":content_pin(request_raw),
       "raw_returned":content_pin(returned_raw),"request_command":request["command"],
       "qualification_seconds":qualification,"cleanup_seconds":3,"single_absolute_deadline":True,
       "owner_schema":owner_schema,"owner_implementation":known["owner_implementation"],
       "status":receipt["status"],"returncode":receipt["returncode"],"supervisor_returncode":returned["supervisor_returncode"],
       "timed_out":receipt["timed_out"],"cleanup":cleanup})
entered=[];completed=[];partial=[]
for number,line in enumerate(original.get("authors-owner/stderr.bin",b"").decode("utf-8").splitlines(),1):
    if line.startswith("Replaying "):entered.append(line[len("Replaying "):])
    elif line.startswith("HIA_AUTHOR_COMPLETED "):
        try:row=json.loads(line[len("HIA_AUTHOR_COMPLETED "):])
        except ValueError as error:
            partial.append({"line":number,"text":line,"error":repr(error)});continue
        assert row["schema"]=="hepta.hia.derived-author-progress.v1"
        assert row["completed"]==len(completed)+1
        assert [row["stage"],row["arguments"]]==cfg["original_maintenance_commands"][len(completed)]
        assert type(row["returncode"]) is int and type(row["elapsed_s"]) in (float,int)
        assert math.isfinite(row["elapsed_s"]) and row["elapsed_s"]>=0
        completed.append(row)
assert entered==[row[0] for row in cfg["original_maintenance_commands"][:len(entered)]]
assert len(completed)<=len(entered)<=min(110,len(completed)+1)
checks["author_costs"]={"entered":entered,"completed":completed,"partial_completion_lines":partial,
    "completed_elapsed_seconds":sum(row["elapsed_s"] for row in completed),"uncompleted_stage_seconds":None}
publication_members={};publication_records=[]
if passed:
    assert report["closure_errors"]==[] and report["whole_elapsed_ns"]<=570_000_000_000
    assert len(checks["owners"])==2 and all(row["present"] and row["complete"] for row in checks["owners"])
    assert len(entered)==len(completed)==110 and partial==[] and all(row["returncode"]==0 for row in completed)
    derived=json.loads(original["DERIVED.json"])
    assert derived["schema"]=="hepta.hia.derived-source-refresh.v1" and derived["status"]=="CURRENT"
    assert derived["mode"]=="write" and derived["generated_outputs_replayed"]==277
    assert derived["original_author_stages"]==100 and derived["installation_author_stages"]==2 and derived["construction_author_stages"]==8
    assert [[row["stage"],row["arguments"]] for row in derived["author_records"]]==cfg["original_maintenance_commands"]
    assert all(type(row["returncode"]) is int and row["returncode"]==0 for row in derived["author_records"])
    for event,row in zip(completed,derived["author_records"],strict=True):
        assert event["elapsed_s"]==row["elapsed_s"] and event["returncode"]==row["returncode"]
    for key,name in (("publication","PUBLICATION_FILES.json"),("payload","PUBLICATION_PAYLOAD.zip"),
                     ("rows","FINAL_SOURCE_ROWS.json"),("rows_xz","FINAL_SOURCE_ROWS.json.xz")):
        match_pin(original[name],report[key])
    final_raw=original["FINAL_SOURCE_ROWS.json"];final=json.loads(final_raw)
    assert wire(final)==final_raw
    base=canonical_rows(json.loads(original["SOURCE_BASE.json"]))
    frozen=json.loads(original["SOURCE_FROZEN.json"])
    assert original["SOURCE_FROZEN.json"]==original["SOURCE_AFTER.json"]
    assert canonical_rows(frozen)==final and all(row["head_git_blob"]==row["git_blob"] for row in frozen)
    assert len(base)==7197 and sum(row["bytes"] for row in base.values())==293360988 and tree_id(base)==B["base_tree"]
    assert set(final)==set(base)|{row["path"] for row in cfg["patches"]}
    assert len(final)==report["final_source"]["files"] and sum(row["bytes"] for row in final.values())==report["final_source"]["bytes"]
    assert tree_id(final)==report["final_source"]["tree"]
    raw_commit=original["FINAL_COMMIT.raw"];headers=raw_commit.split(b"\n\n",1)[0].splitlines()
    assert [line[5:].decode() for line in headers if line.startswith(b"tree ")]==[report["final_source"]["tree"]]
    assert [line[7:].decode() for line in headers if line.startswith(b"parent ")]==[B["base"]]
    assert git_id(b"commit",raw_commit)==report["final_source"]["commit"] and report["final_source"]["parents"]==[B["base"]]
    publication=json.loads(original["PUBLICATION_FILES.json"]);authored=json.loads(original["AUTHORED_DELTA.json"])
    expected_publication={name:{"before":base.get(name),"after":row} for name,row in final.items() if row!=base.get(name)}
    assert publication==expected_publication
    expected_authored={}
    for patch in cfg["patches"]:
        name=valid_name(patch["path"])
        assert (base[name]["git_blob"] if name in base else None)==patch["before_blob"]
        assert final[name]==patch["after"]
        expected_authored[name]={"before":base.get(name),"after":patch["after"]}
    assert authored==expected_authored
    publication_members,publication_records=read_zip(original["PUBLICATION_PAYLOAD.zip"],"publication")
    expected_names={"PUBLICATION_FILES.json","FINAL_SOURCE_ROWS.json","AUTHORED_DELTA.json"}
    for name,row in publication.items():
        expected_names.add("payload/"+name)
        if row["before"] is not None:expected_names.add("before/"+name)
        assert source_row(publication_members["payload/"+name],row["after"]["mode"])==row["after"]
        if row["before"] is not None:assert source_row(publication_members["before/"+name],row["before"]["mode"])==row["before"]
    assert set(publication_members)==expected_names
    for name in ("PUBLICATION_FILES.json","FINAL_SOURCE_ROWS.json","AUTHORED_DELTA.json"):
        assert publication_members[name]==original[name]
    dec=lzma.LZMADecompressor(memlimit=64<<20)
    restored=dec.decompress(original["FINAL_SOURCE_ROWS.json.xz"],max_length=(64<<20)+1)
    assert restored==final_raw and dec.eof and not dec.unused_data
    checks["publication"]={"complete":True,"files":len(publication),"authored":len(authored),
        "generated_only_paths":sorted(set(publication)-set(authored)),
        "complete_before_after_equal":True,"source_rows":content_pin(final_raw),
        "source_files":len(final),"source_bytes":sum(row["bytes"] for row in final.values()),
        "full_base_tree":B["base_tree"],"full_final_tree":tree_id(final),
        "unpublished_commit":git_id(b"commit",raw_commit),"sole_parent":B["base"],"xz_original64MiB_limit":True}
selected=[]
exact={"REPORT.json","RUN.py","INPUT.json","DERIVED.json","AUTHOR_OWNER.py","AUTHORED_DELTA.json","FULL_MEMBERS.json",
       "generation/REPORT.json","generation/published-golden/REPORT.json","generation/candidate-generation/REPORT.json",
       "PUBLICATION_FILES.json","PUBLICATION_PAYLOAD.zip","FINAL_SOURCE_ROWS.json","FINAL_SOURCE_ROWS.json.xz","FINAL_COMMIT.raw",
       "CLONE.stdout","CLONE.stderr"}
for phase in ("generation-owner","authors-owner"):
    exact.update(phase+"/"+name for name in ("owner.json","owner.json.request.json","owner.json.stdout.log",
        "owner.json.stderr.log","stdout.bin","stderr.bin","RETURNED.json"))
for name in sorted(exact&set(original)):emit("original/"+name,original[name])
for name,data in sorted(publication_members.items()):
    if name.startswith(("payload/","before/")):emit("publication/"+name,data)
result={"schema":"hepta.audit.unified110-complete-original-readback.v2","binding":B,
        "archive":content_pin(raw),"compact_archive":content_pin(compact),
        "official_members":outer_records,"original_members":original_records,"publication_members":publication_records,
        "all_original_members_read_and_hashed":True,"selected":selected,"actual_checks":checks,
        "original_project_pass":actual_success,"report_pass_before_final_return":passed,"original_final_return":final_return,
        "original_project_status_unchanged":True,
        "project_executions":0,"source_generation_executions":0,"native_executions":0,
        "ordinary_source_qualified":False,"cold_qualified":False,"release_qualified":False,
        "metadata_scope":{"transport_seconds":120,"whole_seconds":240},"elapsed_seconds":time.monotonic()-BEGAN}
assert result["elapsed_seconds"]<=240
(OUT/"UNIFIED_SOURCE_OBSERVATION_READBACK.zip").write_bytes(compact)
(OUT/"READBACK.json").write_bytes(wire(result))
print("HIA_SOURCE_ORIGINAL_READBACK "+json.dumps(result,sort_keys=True,allow_nan=False),flush=True)
assert time.monotonic()-BEGAN<=240
