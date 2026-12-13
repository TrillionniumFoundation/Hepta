"""Read completed original phases and preserve raw files; collection runs no qualification."""
from __future__ import annotations
import hashlib,importlib.util,json,os,sys,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent
_manifest_raw=(HERE/"method-manifest.json").read_bytes()
_manifest=json.loads(_manifest_raw)
_context_path=HERE/"github_unified65_qualification_context_v1.py"
_context_raw=_context_path.read_bytes()
_context_pin=_manifest["methods"][_context_path.name]
if len(_context_raw)!=_context_pin["bytes"] or hashlib.sha256(_context_raw).hexdigest()!=_context_pin["sha256"]:
    raise SystemExit("exact closed qualification context differs")
_spec=importlib.util.spec_from_file_location("unified65_hosted_closed_context",_context_path)
c=importlib.util.module_from_spec(_spec);sys.modules[_spec.name]=c;_spec.loader.exec_module(c)

import base64,stat
START=time.monotonic()
MAX_RAW_BYTES=32*1024*1024
MAX_MEMBERS=512
CHUNK_BYTES=3072
MAX_INLINE_MEMBER=128*1024
MAX_INLINE_BYTES=448*1024
MAX_ERROR_BYTES=8192
EMITTED=0

def line(label,value):
    return (label+" "+json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n").encode()
def emit_raw(raw,error=False):
    global EMITTED
    limit=MAX_INLINE_BYTES+MAX_ERROR_BYTES if error else MAX_INLINE_BYTES
    c.require(EMITTED+len(raw)<=limit,"actual encoded first-party collector budget exceeded")
    sys.stdout.buffer.write(raw);sys.stdout.buffer.flush();EMITTED+=len(raw)
def emit(label,value,error=False):emit_raw(line(label,value),error)
def frames(name,raw,pin):
    parts=[line("HIA_QUALIFICATION_FILE_BEGIN",{"path":name,**pin})]
    for offset in range(0,len(raw),CHUNK_BYTES):
        chunk=raw[offset:offset+CHUNK_BYTES]
        parts.append(line("HIA_QUALIFICATION_FILE_CHUNK",{"path":name,"offset":offset,"bytes":len(chunk),
          "base64":base64.b64encode(chunk).decode("ascii")}))
    parts.append(line("HIA_QUALIFICATION_FILE_END",{"path":name,**pin,"complete":True}))
    return parts
def record(path,limit=16*1024*1024):return c.record_bytes(c.regular(path,limit)[0])
def collect_inventory(task,manifest):
    names=set()
    for base in (task/"evidence",task/"qualifications",task/"frozen-inputs",task/"methods"):
        if not base.is_dir():continue
        for directory,dirs,files in os.walk(base):
            dirs[:]=[n for n in dirs if n not in ("tmp","transport-tmp","collection","hia-cold.cold")]
            for n in dirs:c.require(not (Path(directory)/n).is_symlink(),"original evidence directory symlink")
            for name in files:
                path=Path(directory)/name
                names.add(c.safe(path.relative_to(task).as_posix()))
    # Fixed nested lifecycle files are small originals. The potentially large
    # qualification JSON, six images and full cold workspace stay in the archive.
    cold=task/"qualifications/cold-attempt01/hia-cold.cold"
    for name in ("request.json","process-owner.json","process-owner.json.request.json",
                 "process-owner.json.stdout.log","process-owner.json.stderr.log","stdout.log","stderr.log"):
        path=cold/name
        if path.exists() or path.is_symlink():names.add(c.safe(path.relative_to(task).as_posix()))
    c.require(len(names)<=MAX_MEMBERS,"bounded small-original inventory exceeds512 members")
    members={};total=0
    for name in sorted(names):
        c.remaining();pin=record(task/name);total+=pin["bytes"]
        c.require(total<=MAX_RAW_BYTES,"small-original inventory exceeds32MiB; no originals truncated")
        members[name]=pin
    return members,total
def priority_names():
    result=["evidence/preparation/failure.json","evidence/preparation/summary.json",
      "evidence/initial-source.json","evidence/prepared-source.json"]
    for phase in c.PHASES:
        dr="evidence/phase-"+phase+"/";out="qualifications/"+phase+"-attempt01/"
        result.extend([dr+"failure.json",dr+"result.json",dr+"transport-capture.json",dr+"dispatch.json",
          dr+"entry.stderr",dr+"entry.stdout"])
        result.append(out+("summary.json" if phase=="cold" else "qualification-summary.json"))
        if phase!="cold":
            result.extend(out+n for n in ("owned-result.json","launcher-summary.json",
              "process-owner.json","process-owner.json.request.json","workload.stderr","workload.stdout"))
        else:
            result.extend(out+n for n in ("command.json","cli.stderr","cli.stdout","hia-cold.json",
              "generation-files.json","phase-index-original.json","hia-cold.cold/process-owner.json",
              "hia-cold.cold/process-owner.json.request.json","hia-cold.cold/stdout.log","hia-cold.cold/stderr.log"))
    result.extend(("qualifications/core-attempt01/core.stdout","qualifications/core-attempt01/core.stderr",
      "qualifications/core-attempt01/core-command.json","qualifications/source95-attempt01/selected-source-test-ids.json"))
    return list(dict.fromkeys(result))

def main():
    c.reset_clock(60)
    c.require(len(sys.argv)==8,"actual prepared SHA, initial SHA and five original step outcomes required")
    prepared_expected=sys.argv[1];initial_expected=sys.argv[2]
    outcomes=dict(zip(("prepare",*c.PHASES),sys.argv[3:]))
    c.require(all(v in ("success","failure","cancelled","skipped") for v in outcomes.values()),
      "actual original GitHub step outcomes required")
    plan_raw,p=c.plan(HERE);environment=c.environment();manifest_raw,manifest=c.methods(HERE)
    task=c.task_path();c.ordinary_dir(task)
    transport=c.mkdir(task/"evidence/collection");c.OUT=transport
    # Every bounded small original is read before interpreting any partial JSON.
    members,total=collect_inventory(task,manifest)
    inventory={"schema":"hepta.audit.unified65-qualification-original-inventory.v1",
      "scope":"ORIGINAL_BYTES_NOT_QUALIFICATION","files":members,"file_count":len(members),
      "raw_bytes":total,"large_cold_workspace_not_in_this_inventory":True,
      "artifact_zip_not_yet_created_or_read":True,"no_raw_original_truncated":True}
    inventory_path=transport/"retained-original-inventory.json";c.create(inventory_path,c.wire(inventory))
    inventory_pin=record(inventory_path)
    controller_driver=HERE/"github_unified65_qualification_driver_v1.py"
    c.require(record(controller_driver)==manifest["methods"][controller_driver.name],"closed driver identity differs")
    spec=importlib.util.spec_from_file_location("unified65_phase_readback",controller_driver)
    d=importlib.util.module_from_spec(spec);sys.modules[spec.name]=d;spec.loader.exec_module(d)
    d.c=c;d.TASK=task;d.DRIVER=transport
    results={};phase_errors={};bindings={};prepared=None;prepared_raw=None
    original_phase_pass={phase:False for phase in c.PHASES};bootstrap_pass=False;chain_pass=False
    diagnostic=None;large={}
    try:
        c.require(outcomes["prepare"]=="success" and c.hex_value(initial_expected,64),"actual bootstrap step did not succeed")
        d.INITIAL_RAW,d.INITIAL=d.load_initial(plan_raw,p,manifest_raw,environment)
        c.require(c.sha(d.INITIAL_RAW)==initial_expected,"actual initial source binding SHA differs")
        bootstrap_pass=True
        c.require(c.hex_value(prepared_expected,64),"no actual completed materialization binding is available")
        prepared_raw,prepared=d.load_prepared(p);d.PREPARED_RAW=prepared_raw
        c.require(c.sha(prepared_raw)==prepared_expected,"actual source preparation SHA differs")
        for phase in c.PHASES:
            try:
                c.require(outcomes[phase]=="success","original "+phase+" step was not successful")
                r,ref,binding=d.prior_driver(phase,prepared)
                if phase=="source95":
                    c.require(original_phase_pass["materialize"]
                      and binding["materialization_predecessor"]==results["materialize"]["result"],
                      "Source95 does not depend on the accepted fresh materialization")
                elif phase=="core":
                    c.require(original_phase_pass["source95"]
                      and binding["source_predecessor"]==results["source95"]["original_artifacts"]["summary"]
                      and binding["source_predecessor_owner"]==results["source95"]["original_artifacts"]["owned"]
                      and binding["hosted_source_predecessor"]==results["source95"]["result"],
                      "complete Core does not depend on the same actual Source95")
                elif phase=="cold":
                    c.require(original_phase_pass["source95"] and original_phase_pass["core"]
                      and binding["source_predecessor"]==results["source95"]["original_artifacts"]["summary"]
                      and binding["source_predecessor_owner"]==results["source95"]["original_artifacts"]["owned"]
                      and binding["core_predecessor"]==results["core"]["original_artifacts"]["summary"]
                      and binding["core_predecessor_owner"]==results["core"]["original_artifacts"]["owned"]
                      and binding["hosted_core_predecessor"]==results["core"]["result"],
                      "cold does not depend on both same-source original prerequisites")
                results[phase]={"result":ref,"binding":r["binding"],"original_artifacts":r["original_artifacts"],
                  "gate":r["gate"]}
                bindings[phase]=binding;original_phase_pass[phase]=True
            except BaseException as e:
                phase_errors[phase]={"type":type(e).__name__,"message":str(e),"traceback":traceback.format_exc()}
        if original_phase_pass["cold"]:
            observation=d.original_json(results["cold"]["original_artifacts"]["summary"])
            for row in (observation["nested_report"],*observation["retained_generation_files"]):
                path=Path(row["path"])
                c.require(path.is_relative_to(task/"qualifications/cold-attempt01/hia-cold.cold"),
                  "cold large original escaped its fresh task")
                data=d.artifact(row);large[c.safe(path.relative_to(task).as_posix())]=c.record_bytes(data)
        _,_,source_map=c.expected_map(HERE,p)
        c.require(d.artifact(prepared["source_manifest"])==c.regular(HERE/"expected-source-manifest.json",2*1024*1024)[0],
          "source-map custody differs")
        d.current_methods(manifest);d.verify_source(prepared,source_map,check_semantic=False)
        chain_pass=bootstrap_pass and all(original_phase_pass.values())
    except BaseException as e:
        diagnostic={"type":type(e).__name__,"message":str(e),"traceback":traceback.format_exc()}
    # A later failure cannot turn an earlier original into a failed test, but
    # unvalidated lineage never authorizes a following phase or the whole chain.
    if diagnostic is not None:chain_pass=False
    priority=priority_names()
    available_priority=[n for n in priority if n in members]
    order=available_priority+[n for n in sorted(members) if n not in set(available_priority)]
    base={"schema":"hepta.audit.unified65-qualification-inline-originals.v1",
      "scope":"NEW_SOURCE95_COMPLETE_CORE_ONE_FRESH_COLD_ORIGINAL_READBACK",
      "status":"PASS" if chain_pass else "FAIL","original_chain_pass":chain_pass,
      "original_step_outcomes":outcomes,"original_phase_pass":original_phase_pass,
      "bootstrap_pass":bootstrap_pass,"controller_commit":environment["controller_commit"],
      "run_id":environment["run_id"],"run_attempt":environment["run_attempt"],
      "source_author":p["author"],"subject":p["subject"],"actual_product_commit":None,
      "initial_sha256":initial_expected if c.hex_value(initial_expected,64) else None,
      "prepared_sha256":None if prepared_raw is None else c.sha(prepared_raw),
      "source95_accepted":original_phase_pass["source95"],"Source95_expected_tests":95,
      "complete_Core_accepted":original_phase_pass["core"],"fresh_cold_accepted":original_phase_pass["cold"],
      "cold_native_execution_is_part_of_cold_not_module_unittests":True,
      "module_native_tests_executed":0,"solver_executed":False,
      "Formal_exact_product_HEAD_qualified":False,"ordinary_product_Source_workflow_qualified":False,
      "metadata_qualification_inherited":False,"collector_executed_qualification":False,
      "phase_order":list(c.PHASES),"limits":c.LIMITS,"capture_limits":c.CAPTURES,
      "retained_original_inventory":{"path":str(inventory_path),**inventory_pin},
      "retained_small_file_count":len(members),"retained_small_raw_bytes":total,
      "large_cold_originals":large,"large_cold_originals_inlined":False,
      "raw_integer_fields_not_reserialized_as_original_bytes":True,
      "chunk_bytes":CHUNK_BYTES,"member_inline_limit":MAX_INLINE_MEMBER,
      "encoded_inline_limit":MAX_INLINE_BYTES,"artifact_zip_created_or_read":False}
    selected={};payload={};selection_reasons={}
    # Reserve terminal/error overhead. Every proposed selection is measured as
    # its actual encoded UTF-8 including names, JSON envelopes and base64.
    def projected(parts,pins):
        begin=line("HIA_QUALIFICATION_INLINE_BEGIN",{**base,"file_count":len(pins),
          "raw_bytes":sum(x["bytes"] for x in pins.values())})
        end=line("HIA_QUALIFICATION_INLINE_END",{"status":base["status"],"preservation_complete":True,
          "file_count":len(pins),"raw_bytes":sum(x["bytes"] for x in pins.values()),"members":pins,
          "receipt_bytes":9999999,"receipt_sha256":"0"*64,"receipt_git_blob":"0"*40,
          "original_chain_pass":chain_pass,"retained_original_inventory":base["retained_original_inventory"]})
        return len(begin)+sum(len(x) for pieces in parts.values() for x in pieces)+len(end)+MAX_ERROR_BYTES
    for name in order:
        c.remaining();pin=members[name]
        if pin["bytes"]>MAX_INLINE_MEMBER:
            selection_reasons[name]="ORIGINAL_TOO_LARGE_FOR128KiB_INLINE";continue
        raw=c.regular(task/name)[0];c.require(c.record_bytes(raw)==pin,"raw original changed before selection")
        trial_frames=frames(name,raw,pin);trial_payload={**payload,name:trial_frames};trial_pins={**selected,name:pin}
        if projected(trial_payload,trial_pins)>MAX_INLINE_BYTES:
            selection_reasons[name]="ACTUAL_ENCODED448KiB_BUDGET";continue
        payload=trial_payload;selected=trial_pins
    c.require(bool(selected),"no complete original could be retained inline")
    missing_priority=[n for n in available_priority if n not in selected]
    batch={**base,"files":selected,"file_count":len(selected),
      "raw_bytes":sum(x["bytes"] for x in selected.values()),
      "priority_present_but_not_inline":missing_priority,
      "priority_absent_from_original_task":[n for n in priority if n not in members],
      "artifact_only_small_files":{n:pin for n,pin in members.items() if n not in selected},
      "artifact_only_reasons":selection_reasons,"phase_readback_errors":phase_errors,
      "diagnostic":diagnostic,"verified_phase_results":results,
      "full_artifact_is_required_for_noninline_originals":True,
      "whole_cold_workspace_inventory_independently_rehashed":False}
    begin=line("HIA_QUALIFICATION_INLINE_BEGIN",{**base,"file_count":len(selected),"raw_bytes":batch["raw_bytes"]})
    body=[part for name in selected for part in payload[name]]
    c.require(len(begin)+sum(map(len,body))<MAX_INLINE_BYTES,"actual encoded frame preflight exceeded")
    emit_raw(begin)
    for part in body:c.remaining();emit_raw(part)
    for name,pin in selected.items():
        c.remaining();c.require(record(task/name)==pin,"original changed during framing")
    c.methods(HERE)
    c.require(c.regular(HERE/"qualification-plan.json")[0]==plan_raw,"collector plan changed")
    if prepared is not None:
        _,_,source_map=c.expected_map(HERE,p)
        d.verify_source(prepared,source_map,check_semantic=False)
        c.require(c.regular(task/"evidence/prepared-source.json")[0]==prepared_raw,"prepared source changed during collection")
    c.remaining()
    batch.update(preservation_complete=True,seconds=time.monotonic()-START,
      encoded_frame_bytes_before_END=EMITTED)
    receipt=transport/"inline-originals.json";receipt_raw=c.wire(batch);c.create(receipt,receipt_raw)
    end=line("HIA_QUALIFICATION_INLINE_END",{"status":batch["status"],"preservation_complete":True,
      "file_count":len(selected),"raw_bytes":batch["raw_bytes"],"members":selected,
      "receipt_bytes":len(receipt_raw),"receipt_sha256":c.sha(receipt_raw),"receipt_git_blob":c.blob(receipt_raw),
      "original_chain_pass":chain_pass,"retained_original_inventory":base["retained_original_inventory"]})
    c.require(EMITTED+len(end)+2048<=MAX_INLINE_BYTES,"actual final envelope exceeded fixed inline budget")
    emit_raw(end);c.remaining()
    terminal={"schema":"hepta.audit.unified65-qualification-collection-terminal.v1",
      "status":"PASS" if chain_pass else "FAIL","preservation_complete":True,
      "original_chain_pass":chain_pass,"receipt_sha256":c.sha(receipt_raw),
      "seconds_after_frames_and_END_flush":time.monotonic()-START,
      "collector_deadline_seconds":60,"formal_owner_inherited_from_capture":False}
    emit("HIA_QUALIFICATION_COLLECTION_TERMINAL",terminal)
    c.remaining()  # A late final flush yields a failed process; no file can override it.
    return 0 if chain_pass else 1

if __name__=="__main__":
    code=1
    try:code=main()
    except BaseException as e:
        diagnostic={"schema":"hepta.audit.unified65-qualification-collection-error.v1","status":"FAIL",
          "error_type":type(e).__name__,"error":str(e),"traceback":traceback.format_exc(),
          "seconds":time.monotonic()-START,"original_chain_pass":False,
          "collector_executed_qualification":False}
        if c.OUT is not None and c.OUT.is_dir() and not (c.OUT/"failure.json").exists():
            c.create(c.OUT/"failure.json",c.wire(diagnostic))
        emit("HIA_QUALIFICATION_COLLECTION_ERROR",{"status":"FAIL","error_type":type(e).__name__,
          "full_diagnostic":None if c.OUT is None or not (c.OUT/"failure.json").is_file()
            else c.art(c.OUT/"failure.json"),"original_chain_pass":False},error=True)
    raise SystemExit(code)
