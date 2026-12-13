"""Preserve the completed chain originals; collection cannot upgrade any failed original step."""
from __future__ import annotations
import hashlib,importlib.util,json,os,sys,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent
_manifest_raw=(HERE/"method-manifest.json").read_bytes()
_manifest=json.loads(_manifest_raw)
_context_path=HERE/"github_typed_qualification_context_v1.py"
_context_raw=_context_path.read_bytes()
_context_pin=_manifest["methods"][_context_path.name]
if len(_context_raw)!=_context_pin["bytes"] or hashlib.sha256(_context_raw).hexdigest()!=_context_pin["sha256"]:
    raise SystemExit("exact closed context module differs")
_spec=importlib.util.spec_from_file_location("typed_hosted_closed_context",_context_path)
c=importlib.util.module_from_spec(_spec)
sys.modules[_spec.name]=c
_spec.loader.exec_module(c)

import base64,stat
START=time.monotonic()
MAX_RAW_BYTES=32*1024*1024
MAX_MEMBERS=512
CHUNK_BYTES=3072
PHASES=("source32","cold","native6")
TRANSPORT={"source32":135,"cold":210,"native6":195}
ANOMALIES=("failures","errors","skipped","expected_failures","unexpected_successes")
def emit(label,value):
    print(label+" "+json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False),flush=True)
def record(path,limit=16*1024*1024):
    raw,_=c.regular(path,limit);return c.record_bytes(raw)
def original(row,limit=64*1024*1024):
    raw,_=c.regular(Path(row["path"]),limit)
    c.require(len(raw)==row["bytes"] and c.sha(raw)==row["sha256"],"original chain file identity differs")
    return raw
def parsed(path):return json.loads(c.regular(path)[0])
def exact_result(task,phase,prepared,prepared_sha):
    root=task/"evidence"/("phase-"+phase)
    c.require(not (root/"failure.json").exists(),"phase failed after or before its result")
    r=parsed(root/"result.json")
    c.require(r["status"]=="PASS" and r["phase"]==phase and r["prepared_sha256"]==prepared_sha
      and r["product"]==prepared["product"] and r["source_unchanged"] is True
      and r["raw_head_index_and_semantic_tree_unchanged"] is True
      and r["methods_and_binding_unchanged"] is True,"original driver result not PASS")
    captured=json.loads(original(r["transport_capture"]))
    request=json.loads(original(r["transport_request"]))
    dispatch=parsed(root/"dispatch.json")
    B=json.loads(original(r["binding"]))
    entry={"source32":c.GATES[1],"cold":c.GATES[2],"native6":c.GATES[4]}[phase]
    expected_command=[B["python"],"-I","-B",str(Path(prepared["methods_directory"])/entry),
      r["binding"]["path"],r["binding"]["sha256"]]
    c.require(c.accepted_capture(captured,TRANSPORT[phase],r["transport_request"],phase)
      and request==dispatch and request["command"]==expected_command and request["schema"]=="hepta.audit.typed-hosted-entry-capture-request.v1"
      and request["phase"]==phase and request["cwd"]==prepared["source"]
      and request["capture_watchdog_seconds"]==TRANSPORT[phase] and request["capture_cleanup_seconds"]==3
      and captured["stdout"]==r["step_entry_stdout"] and captured["stderr"]==r["step_entry_stderr"]
      and r["transport_elapsed_seconds"]<=TRANSPORT[phase] and request["original_limits"]==c.LIMITS
      and dispatch["binding"]==r["binding"] and dispatch["prepared_sha256"]==prepared_sha,
      "original entry capture/dispatch linkage differs")
    c.require(B["hosted_prepared_sha256"]==prepared_sha and B["source_tree"]==prepared["source_tree"]
      and B["source_manifest"]==prepared["source_manifest"] and B["published_candidate_commit"]==prepared["product"]["commit"]
      and B["published_candidate_tree"]==prepared["product"]["tree"]
      and B["expected_source_closure"]==1040 and B["source_files"]==3237,"original phase bound different product")
    for row in r["original_artifacts"].values():original(row)
    q=json.loads(original(r["original_artifacts"]["summary"]))
    c.require(q["status"]=="passed" and q["binding_sha256"]==r["binding"]["sha256"]
      and q["source_unchanged"] is True and q["raw_head_index_and_semantic_tree_unchanged"] is True,
      "original gate summary not PASS")
    if phase in ("source32","native6"):
        count=32 if phase=="source32" else 6;seconds=120 if phase=="source32" else 180
        formal=json.loads(original(r["original_artifacts"]["owned"]))
        launcher=json.loads(original(r["original_artifacts"]["launcher"]))
        c.require(c.accepted_owner(formal,seconds) and q["tests_run"]==count
          and q["test_ids"]==[n for row in B["selectors"] for n in row["test_ids"]]
          and all(q.get(n)==[] for n in ANOMALIES)
          and launcher["status"]=="passed"
          and launcher["summary_sha256"]==r["original_artifacts"]["summary"]["sha256"]
          and launcher["owned_result_sha256"]==r["original_artifacts"]["owned"]["sha256"]
          and launcher["qualification_seconds"]==seconds and launcher["cleanup_seconds"]==3,
          "complete original source/native lifecycle differs")
        if phase=="native6":
            c.require(B["command_seconds"]==150 and q["cold_inputs_unchanged"] is True
              and q["compiler_sha256"]==B["compiler"]["sha256"]
              and q["cold_report_sha256"]==B["cold"]["sha256"]
              and q["test_command_seconds"]==150 and q["compiler_child_seconds"]==20,
              "fresh cold/compiler/native bounds differ")
    else:
        outer=json.loads(original(r["original_artifacts"]["outer"]))
        nested=json.loads(original(r["original_artifacts"]["nested"]))
        phases=json.loads(original(r["original_artifacts"]["phases"]))
        c.require(q["formal_outcome"]=="PASS" and c.accepted_owner(q["owner"],180)
          and outer["process_owner"]==q["owner"] and outer["status"]=="COLD_SELFHOST_REPLAY_PASS"
          and len(outer["checks"])==11 and all(x is True for x in outer["checks"].values())
          and outer["qualification_wall_limit_seconds"]==180 and outer["cleanup_wall_limit_seconds"]==3
          and outer["nested_report_sha256"]==r["original_artifacts"]["nested"]["sha256"]
          and nested["status"]=="SELF_HOSTED_FIXED_CORE_PASS"
          and nested["checkout"]["kind"]=="source_export" and len(nested["checks"])==5049
          and all(x is True for x in nested["checks"].values())
          and len(phases["phases"])==38 and phases["completed"]==38 and phases["exceptions"]==0
          and all(x["state"]=="completed" and x["report_status"]=="PASS" for x in phases["phases"]),
          "complete original cold/38 phases did not pass")
    return r,B,q

def main():
    c.reset_clock(60)
    c.require(len(sys.argv)==6,"prepared SHA and prepare/source/cold/native original step outcomes required")
    expected_sha=sys.argv[1];outcomes=dict(zip(("prepare",*PHASES),sys.argv[2:]))
    c.require(all(x in ("success","failure","cancelled","skipped") for x in outcomes.values()),"actual original step outcomes required")
    plan_raw,p=c.plan(HERE);environment=c.environment();manifest_raw,manifest=c.methods(HERE)
    task=c.task_path();c.ordinary_dir(task)
    transport=task/"evidence/collection";c.require(not transport.exists(),"fresh one-shot collector required");c.mkdir(transport)
    prepared=None;prepared_sha=None;results={};bindings={};summaries={}
    chain_pass=False;diagnostic=None;artifact_only={}
    try:
        c.require(all(x=="success" for x in outcomes.values()),"an original hosted phase was not successful")
        c.require(c.hex_value(expected_sha,64),"actual prepared-source SHA is unavailable")
        prepared_raw,_=c.regular(task/"evidence/prepared-source.json")
        prepared_sha=c.sha(prepared_raw);prepared=json.loads(prepared_raw)
        c.require(prepared_sha==expected_sha and prepared["status"]=="PREPARED"
          and prepared["environment"]==environment and prepared["product"]==p["product"]
          and not (task/"evidence/preparation/failure.json").exists(),"original host preparation differs")
        c.require(original(prepared["plan"])==plan_raw and original(prepared["method_manifest"])==manifest_raw,
          "original hosted binding changed")
        for name,pin in manifest["methods"].items():
            c.require(record(Path(prepared["methods_directory"])/name)==pin,"reviewed copied method changed")
        for phase in PHASES:
            r,B,q=exact_result(task,phase,prepared,prepared_sha)
            results[phase]=r;bindings[phase]=B;summaries[phase]=q
        c.require(bindings["cold"]["source_predecessor"]==results["source32"]["original_artifacts"]["summary"]
          and bindings["cold"]["source_predecessor_owner"]==results["source32"]["original_artifacts"]["owned"]
          and bindings["native6"]["cold_observation"]==results["cold"]["original_artifacts"]["summary"]
          and bindings["native6"]["cold"]==results["cold"]["original_artifacts"]["outer"]
          and bindings["native6"]["nested"]==results["cold"]["original_artifacts"]["nested"],
          "one fresh source-to-cold-to-native chain differs")
        raw_map=original(prepared["source_manifest"]);source_map=json.loads(raw_map)
        c.require(len(source_map)==3237 and sum(r["size"] for r in source_map.values())==p["product"]["source_bytes"]
          and c.record_bytes(raw_map)==p["product"]["source_manifest"],"complete source authority differs")
        cold=summaries["cold"];bh=cold["generation_sha256"];mh=cold["modified_generation_sha256"]
        c.require(len(bh)==len(mh)==3 and bh[0]==bh[1]==bh[2] and mh[0]!=mh[1]
          and mh[1]==mh[2] and mh[2]!=bh[2] and cold["source_closure_files"]==1040,
          "cold fixed-point/source closure differs")
        large=[cold["nested_report"],*cold["retained_generation_files"]]
        fixture_map=json.loads(original(results["native6"]["original_artifacts"]["retained_fixtures"]))
        c.require(fixture_map["source_tree"]==p["product"]["tree"]
          and fixture_map["general_module_ABI_qualified"] is False,"finite native fixture scope differs")
        large.extend(fixture_map["files"])
        for row in large:
            path=Path(row["path"])
            c.require(path.is_relative_to(task/"qualifications"),"required original artifact escaped task")
            raw=original(row);name=c.safe(path.relative_to(task).as_posix())
            pin=c.record_bytes(raw)
            c.require(name not in artifact_only or artifact_only[name]==pin,"conflicting original required member")
            artifact_only[name]=pin
        c.require(prepared["core_source_qualification"]["status"]=="DEFERRED_TO_ORIGINAL_SOURCE_CI"
          and prepared["core_source_qualification"]["result"]=="PENDING"
          and prepared["core_source_qualification"]["accepted_as_pass"] is False,
          "this chain cannot upgrade the independent complete product Core gate")
        chain_pass=True
    except BaseException as e:
        diagnostic={"type":type(e).__name__,"message":str(e),"traceback":traceback.format_exc()}
    selected=set()
    # These are original small streams/receipts; the full cold workspace remains an
    # artifact. Never trim, rewrite or summarize its original nested JSON as bytes.
    for root in (task/"evidence",task/"qualifications"):
        if not root.is_dir():continue
        for directory,dirs,files in os.walk(root):
            dirs[:]=[name for name in dirs if name not in ("tmp","transport-tmp","collection","hia-cold.cold","fixture-retained")]
            for name in dirs:c.require(not (Path(directory)/name).is_symlink(),"original evidence directory symlink")
            for name in files:
                if name.endswith((".json",".stdout",".stderr",".partial",".patch")):
                    path=Path(directory)/name;selected.add(c.safe(path.relative_to(task).as_posix()))
    if (task/"methods").is_dir():
        selected.update("methods/"+name for name in manifest["methods"])
        selected.update("methods/"+phase+"-binding-v1.json" for phase in PHASES if (task/"methods"/(phase+"-binding-v1.json")).is_file())
    for root_name in ("frozen-inputs","original-metadata"):
        root=task/root_name
        if root.is_dir():
            for path in root.iterdir():
                if path.is_file() and path.suffix==".json":selected.add(c.safe(path.relative_to(task).as_posix()))
    native=task/"qualifications/native6-attempt01/fixture-retained"
    if native.is_dir() and (native/"selection.json").is_file():
        selected.add((native/"selection.json").relative_to(task).as_posix())
    c.require(len(selected)<=MAX_MEMBERS,"bounded original inline member count exceeded")
    members={name:record(task/name) for name in sorted(selected)}
    total=sum(r["bytes"] for r in members.values())
    c.require(total<=MAX_RAW_BYTES,"bounded inline original bytes exceed32MiB; no truncation accepted")

    batch={"schema":"hepta.audit.typed-hosted-qualification-inline-originals.v1",
      "scope":"ORIGINAL_BYTES_AND_SAME_CHAIN_RESULT_NOT_A_NEW_QUALIFICATION",
      "status":"PASS" if chain_pass else "FAIL","original_step_outcomes":outcomes,
      "controller_commit":environment["controller_commit"],"run_id":environment["run_id"],
      "run_attempt":environment["run_attempt"],"product":p["product"],"prepared_sha256":prepared_sha,
      "files":members,"file_count":len(members),"raw_bytes":total,"chunk_bytes":CHUNK_BYTES,
      "original_chain_pass":chain_pass,"collector_executed_tests":0,"diagnostic":diagnostic,
      "source32_cold_native6_order":list(PHASES),"same_fresh_cold_only":True,
      "formal_limits":c.LIMITS,"transport_watchdogs":TRANSPORT,
      "core_source_qualification":"DEFERRED_TO_ORIGINAL_SOURCE_CI/PENDING; independent obligation unchanged",
      "general_module_ABI_qualified":False,"qualification_source_kind":"honest unborn source export of actual product",
      "artifact_only_originals":artifact_only,
      "artifact_only_originals_full_bytes_checked_here":chain_pass,
      "artifact_only_originals_inlined":False,
      "binary_index_snapshots":"retained unchanged in artifact; no inline claim"}
    emit("HIA_QUALIFICATION_INLINE_BEGIN",{k:v for k,v in batch.items() if k not in ("files","artifact_only_originals")})
    for name,pin in members.items():
        data,_=c.regular(task/name)
        c.require(c.record_bytes(data)==pin and record(task/name)==pin,"original changed before framing")
        emit("HIA_QUALIFICATION_FILE_BEGIN",{"path":name,**pin})
        for offset in range(0,len(data),CHUNK_BYTES):
            c.remaining();chunk=data[offset:offset+CHUNK_BYTES]
            emit("HIA_QUALIFICATION_FILE_CHUNK",{"path":name,"offset":offset,"bytes":len(chunk),
              "base64":base64.b64encode(chunk).decode("ascii")})
        emit("HIA_QUALIFICATION_FILE_END",{"path":name,**pin,"complete":True})
    for name,pin in members.items():c.require(record(task/name)==pin,"original changed during framing")
    c.methods(HERE);c.require(c.regular(HERE/"qualification-plan.json")[0]==plan_raw,"collector plan changed")
    c.remaining();batch.update(preservation_complete=True,seconds=time.monotonic()-START)
    receipt=transport/"inline-originals.json";receipt_raw=c.wire(batch);c.create(receipt,receipt_raw)
    emit("HIA_QUALIFICATION_INLINE_END",{"status":batch["status"],"preservation_complete":True,
      "file_count":len(members),"raw_bytes":total,"receipt_bytes":len(receipt_raw),
      "receipt_sha256":c.sha(receipt_raw),"receipt_git_blob":c.blob(receipt_raw),
      "original_chain_pass":chain_pass,"members":members,"artifact_only_originals":artifact_only})
    c.remaining();return 0 if chain_pass else 1

if __name__=="__main__":
    code=1
    try:code=main()
    except BaseException as e:
        emit("HIA_QUALIFICATION_COLLECTION_ERROR",{"status":"FAIL","type":type(e).__name__,
          "message":str(e),"traceback":traceback.format_exc(),"seconds":time.monotonic()-START,
          "qualification_executed":False})
    raise SystemExit(code)
