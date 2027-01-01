#!/usr/bin/env python3
"""Independently count original Mac Rust outcomes; perform no Rust execution."""
import hashlib
import json
import pathlib
import re
import sys
ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).parent)
def require(ok, message):
    if not ok:
        raise AssertionError(message)
def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
raw=(ROOT/"mac-rust-all-original-seal.json").read_bytes()
require(pin(raw)["git_blob"]=="74f7fa01738e77e4ce0ce8b206dc316cc58a2a5c","exact original seal")
seal=json.loads(raw)
report_bytes=seal["original_report"].encode()
report=json.loads(report_bytes)
require(pin(report_bytes)["git_blob"]==seal["report_blob"],"complete original report")
terminal=json.loads(seal["original_H_terminal"])
require(terminal["state"]=="succeeded" and terminal["exit_code"]==0 and terminal["output_complete"] and terminal["output_durable"],"authoritative original terminal")
require(not terminal["timed_out"] and not terminal["automatic_retry"] and not terminal["cancelled"],"original process no retry")
require(terminal["job_id"]==seal["original_job"]=="1a2d1b82a76-5600-1066","original job")
require(report["status"]=="PASS" and report["feature_configuration"]=="all-features","original all-features pass")
require(report["source_sha"]=="db57d18fba2ea3b3cee3cc5a97ab5467a6d32d2f" and report["core_sha"]=="b9319740f37d115735655490a5f3a89a5132cd19","exact pair")
require(report["job_wall_minutes"]==150 and report["nextest_wall_minutes"]==60 and report["cleanup_seconds"]==3,"original deadlines")
require(report["elapsed_ns"]<9_000_000_000_000 and not report["closure"],"deadline and closure")
require(len(report["commands"])==27,"all original commands")
for command in report["commands"]:
    require(command["returncode"]==0 and not command["timed_out"] and not command["cleanup"],"actual command completion")
    require(command["cleanup_seconds"]==3,"unchanged command cleanup")
    require("GITHUB_ACTIONS" not in command["env"] and "RUNNER_ENVIRONMENT" not in command["env"],"real Mac environment")
    require(command["env"]["CARGO_BUILD_JOBS"]=="1" and command["env"]["CARGO_INCREMENTAL"]=="0","original build concurrency")
require(report["original_stage_outcomes"]==report["required_original_stage_outcomes"] and all(v=="success" for v in report["original_stage_outcomes"].values()),"all original stages")
domains={}
for name in ("source","donor_physical","source_physical","tool_domains","selected_tools"):
    before=report[name+"_before"];after=report[name+"_after"]
    require(before["bytes"]==after["bytes"] and before["sha256"]==after["sha256"],"original unchanged "+name)
    domains[name]={"bytes":before["bytes"],"sha256":before["sha256"],"identical":True}
log=seal["nextest_stderr_original"].encode()
require(pin(log)["git_blob"]==seal["nextest_stderr_blob"]=="ca68588de6eb1add1abca6dd1e2a4bb677a6abcd","complete nextest original")
rows=[]
for line in log.decode().splitlines():
    match=re.match(r"^\s*(PASS|FAIL|TIMEOUT|LEAK|SKIP)\s+\[[^\]]+\]\s+\(\s*(\d+)/2975\)\s+(.+)$",line)
    if match:rows.append((match.group(1),int(match.group(2)),match.group(3)))
require(len(rows)==2975 and all(v[0]=="PASS" for v in rows),"all original nextest rows")
require([x[1] for x in rows]==list(range(1,2976)) and len({x[2] for x in rows})==2975,"complete unique ordinal sequence")
require("2975 tests run: 2975 passed, 34 skipped" in log.decode(),"original nextest summary")
original_files={}
for record in seal["small_original_files"]:
    data=record["raw_utf8"].encode();p=pin(data)
    require(p["bytes"]==record["bytes"] and p["sha256"]==record["sha256"],"complete original output")
    original_files[record["path"]]=p
    if record["path"].endswith("/RESULT.json"):
        r=json.loads(data);require(r["returncode"]==0 and not r["timed_out"],"actual original stage result")
for flag in ("whole_worker_native","cross_boot_recovery_qualified","production_activated"):
    require(report[flag] is False,"original scope "+flag)
result={"schema":"hepta.audit.db57-mac-all-features-root-original-review.v1",
        "status":"PASS_ORIGINAL_2975_TEST_ROWS_AND_BUILD_STAGES",
        "source_pair":{"core":report["core_sha"],"runtime":report["source_sha"]},
        "original_seal":pin(raw),"original_report":pin(report_bytes),"complete_nextest_stderr":pin(log),
        "original_job":terminal["job_id"],"authoritative_exit":0,"output_complete":True,"output_durable":True,
        "actual_test_rows":2975,"unique_test_ids":2975,"all_rows_pass":True,"original_skipped":34,
        "original_stage_outcomes":report["original_stage_outcomes"],"commands":27,
        "original_job_seconds":9000,"original_nextest_seconds":3600,"original_cleanup_seconds":3,
        "elapsed_ns":report["elapsed_ns"],"before_after_domains":domains,
        "verified_small_original_outputs":original_files,
        "source_metadata_files_independently_rehashed_here":False,
        "scope":"Actual original all-features Rust, fmt/check/strict Clippy and release bins/examples on Mac ARM64. Separate no-default job not included.",
        "new_execution":False,"whole_worker_native":False,"cross_boot_recovery_qualified":False,
        "production_activated":False}
path=ROOT/"mac-rust-all-root-review.json"
path.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
print(json.dumps({"status":result["status"],"pin":pin(path.read_bytes()),"output":str(path)}))

