# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Read only the first frozen qualification HOLD. This command can never return PASS or authorize retry."""
import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

SUMMARY_SHA = "0fb61dad583090997d95f272057a321bc6829337212abdb321e8346f949029b5"
REPORT_SHA = "ad63255d631e2ff05d3920b08c8506aaee6c2a914df4411124f4551c9206f1d9"
PINS = dict(worker_sha256="4994274e95a5e070eeb89d994b037ca4371532ddfaf58e2fe4d63c294f39e1d2",
            backend_sha256="8308a2fe5cc0641e8504f6fd0cd18ba4e0d89bef3e6a409cd9fc026cc06b2fcc",
            catalog_sha256="e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9")
HEPTA = "ad61c55263e033cf19234b91b07d6ec60f0ba11a"
RUNTIME = "7daf7537daf43a665a7b8adf385149bbddc22c8c"
FILES = {
    "exit.json": "bae1a7a73e610bd19c7429ecf5d047bcca079e7384b1c10c11bbf110e2e88d29",
    "exit.witness.json": "78bf9875f255da1f09f09fe3d8450835e348e65abd184b6e557c6ac71d60870f",
    "request.json": "bc601860adf529273df599ed8df164f53ac93efc2357bc08bd8bad2ed928a96b",
    "stdin.bin": "317438e56fe412f3f28d37cdf664c624c3cf1d31730c388f6ab741f4f55c9892",
    "stdout.log": "adcff0448086bf543b756a3464f62a6322bc49f311ae12557ab202fe0a455af2"
}
FIXED = dict(schema="hia.frozen.first-hold.v1",hepta=HEPTA,runtime=RUNTIME,elapsed_ns="519973895992",
             status="HOLD",tool="hia_read",unknown_call_zero_based=1,launch_unknown=1,launched=51,driver_checks=6,
             cleanup_errors=0,exit_status=0,restored_launch_ack=False,nonce_and_job_match=True,
             request_and_original_stdout_match=True,files=FILES,original_report_sha256=REPORT_SHA)
BOUNDARY = dict(status="HOLD",launch_state="launch_unknown",restored_launch_ack=False,automatic_retry=False,
                retry_authorized=False,replacement_authorized=False,qualification_passed=False)


def need(ok):
    if not ok:
        raise ValueError("unmatched original")


def wire(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def fingerprint(value):
    return sha(wire(value))


def same(a,b):
    need(wire(a) == wire(b))


def fields(row,**required):
    same({k:row[k] for k in required},required)


def decode(raw):
    def checked(items):
        data = dict(items)
        need(len(data) == len(items))
        return data
    return json.loads(raw,object_pairs_hook=checked,parse_constant=lambda _: need(False))


def original(path,limit=1<<20):
    """Open only fixed, canonical paths. The diagnostic never follows paths from a receipt."""
    need(path.is_absolute() and path.resolve(strict=True) == path)
    with ExitStack() as clean:
        folder = os.open("/",os.O_DIRECTORY|os.O_RDONLY)
        clean.callback(os.close,folder)
        for component in path.parts[1:-1]:
            folder = os.open(component,os.O_DIRECTORY|os.O_RDONLY|os.O_NOFOLLOW,dir_fd=folder)
            clean.callback(os.close,folder)
        fd = os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=folder)
        stream = clean.enter_context(os.fdopen(fd,"rb"))
        before = os.fstat(fd)
        need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size <= limit)
        raw = stream.read(limit+1)
        for after in (os.fstat(fd),os.stat(path.name,dir_fd=folder,follow_symlinks=False)):
            need(before[:7] == after[:7] and before.st_size == len(raw) and before.st_ctime_ns == after.st_ctime_ns
                 and before.st_mtime_ns == after.st_mtime_ns)
        return raw


def summary(path):
    raw = original(path,4096)
    need(sha(raw) == SUMMARY_SHA)
    same(decode(raw),FIXED)
    return dict(summary_sha256=SUMMARY_SHA,source="redacted_first_hold_only",recorded=FIXED,
                verified_original_terminal=False,diagnostic="summary_matches",**BOUNDARY)


def unpack(result, *, expected_error=False):
    need(result["isError"] is expected_error)
    item, = result["content"]
    need(item["type"] == "text")
    parsed = decode(item["text"])
    if "structuredContent" in result:
        same(parsed,result["structuredContent"])
    return parsed


def journal(output,rows):
    raw = original(output/"calls.jsonl",12<<20)
    need(raw.endswith(b"\n"))
    sequence = iter(raw.splitlines())
    for i,row in enumerate(rows,1):
        same(decode(next(sequence)),dict(phase="intent",sequence=i,tool=row["tool"],arguments=row["arguments"]))
        same(decode(next(sequence)),dict(phase="response",sequence=i,**row))
    inventory = None
    statuses = []
    for line in sequence:
        intent = decode(line)
        fields(intent,phase="owner_intent")
        tool = intent["tool"]
        event = decode(next(sequence))
        fields(event,tool=tool,phase="owner_response")
        if tool == "process_list":
            listed = unpack(event["result"])
            need(listed["inventory_complete"] is True)
            ids = [job["id"] for job in listed["jobs"]]
            need(len(ids) == len(set(ids)) == 52)
            if inventory is None:
                inventory = sorted(ids)
            need(inventory == sorted(ids))
        if tool == "process_status":
            status = unpack(event["result"])
            same(intent["arguments"],dict(host="loopback",job_id=status["job_id"]))
            statuses.append(status)
        need(tool in {"process_status","process_list","process_read"})
    need(inventory and len(statuses) >= 2)
    return inventory,statuses,sha(raw)


def validate_exit(job,nonce,raw,statuses):
    need({name:sha(raw[name]) for name in FILES} == FILES)
    need(raw["stderr.log"] == b"")
    terminal = decode(raw["exit.json"])
    same(decode(raw["exit.witness.json"]),dict(job_id=job,launch_nonce=nonce,terminal_publication_protocol=1,
         exit_sha256=sha(raw["exit.json"])))
    streams = lambda value:dict(stdout=value,stderr=value)
    sizes = {s:dict(seen=len(raw[s+".log"]),stored=len(raw[s+".log"])) for s in ("stdout","stderr")}
    fields(terminal,job_id=job,launch_nonce=nonce,terminal_publication_protocol=1,exit_code=0,
           cancelled=False,timed_out=False,output_complete=True,output_durable=True,
           log_truncated=streams(False),log_synced=streams(True),log_errors=streams(None),log_bytes=sizes)
    observed = [row for row in statuses if row["job_id"] == job]
    need(observed and statuses[1]["job_id"] == job)
    for row in observed:
        fields(row,**terminal,state="succeeded",terminal_publication_confirmed=True,automatic_retry=False,audit_recorded=True)
    return terminal,len(observed)


def count_unknown(calls,request,job,version):
    # An unknown is an MCP error envelope. Only exact observations of the
    # same job and worker request are compatible with this specific HOLD.
    expected = dict(contract_version=version,request_id="hia_"+request,status="unknown",
        operation=dict(job_id=job,host="loopback",request_sha256=request,report_artifact=None),
        error=dict(code="HIA_OPERATION_UNKNOWN",phase="runtime_observation",retry_action="observe_original",
                   details_artifact=None,message="The original job has no confirmed terminal outcome. "
                   "Observe this same tool and request key; do not allocate a replacement."))
    need(len(calls) >= 1)
    for result in calls:
        same(unpack(result,expected_error=True),expected)
    return len(calls)


def retained(output):
    raw_report = original(output/"report.json",32<<20)
    need(sha(raw_report) == REPORT_SHA)
    d = decode(raw_report)
    fields(d,status="HOLD",elapsed_ns=FIXED["elapsed_ns"],cleanup_errors=[],environment_profile="private-local-ssh-v1")
    need(d["error"]["message"] == "unexpected original owner" and len(d["checks"]) == 6
         and all(v is True for v in d["checks"].values()) and len(d["original_owners"]) == 1
         and "replayed_terminals" not in d and "local" not in d)
    need(d["sources"]["runtime"]["commit"] == RUNTIME and d["sources"]["hepta"]["commit"] == HEPTA)
    same(d["pair"]["default_worker_installation"],PINS)
    rows = d["calls"]
    need(len(rows) == 52 and all(row["response"]["status"] == "completed" for row in rows))
    row = rows[1]
    need(row["tool"] == "hia_read" and rows[0]["tool"] == "hia_describe" and "request_key" not in row["arguments"])
    manifest = rows[0]["response"]["result"]["manifest"]
    same(row["arguments"]["artifact"],manifest)
    fields(row["response"]["result"],artifact=manifest,next_cursor=None,encoding="utf8")
    need(sha(row["response"]["result"]["content"].encode()) == manifest["sha256"])
    ids,statuses,journal_pin = journal(output,rows)
    private = output.with_name(output.name+".private")
    owners = []
    for key in ids:
        need(re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_.-]{0,191}",key))
        owner = decode(original(private/"controller-state/jobs"/(key+".json")))
        fields(owner,id=key,host="loopback",execution_mode="operator",system_jobctl=False)
        owners.append(owner)
    need(len([o for o in owners if o["launch_state"] == "launched"]) == 51)
    owner, = [o for o in owners if o["launch_state"] == "launch_unknown"]
    need(owner["launch_error"] == "Remote launch outcome unavailable")
    job = owner["id"]
    remote = private/"owner-state/jobs"/job
    raw = {name:original(remote/name) for name in (*FILES,"stderr.log","started.json","owner-intent.json")}
    process = decode(raw["request.json"])
    nonce = process["launch_nonce"]
    need(re.fullmatch("[0-9a-f]{32}",nonce))
    terminal,count = validate_exit(job,nonce,raw,statuses)
    need(raw["started.json"] == raw["owner-intent.json"])
    started = decode(raw["started.json"])
    fields(started,job_id=job,launch_nonce=nonce)
    profile = dict(PINS,host="loopback",python_executable=process["executable"],working_directory=process["cwd"],
                   state_root=str(private/"worker-state"),artifact_roots=[str(output/"inputs")],
                   timeout_seconds=120,memory_max_bytes=1073741824)
    body = dict(schema="hia-agent-worker-request-v1",tool="hia_read",arguments=row["arguments"],
                profile_sha256=fingerprint(profile),catalog_sha256=PINS["catalog_sha256"])
    body["request_sha256"] = fingerprint(body)
    need(wire(body)+b"\n" == raw["stdin.bin"])
    key = "hia-agent-"+fingerprint(dict(tool="hia_read",readonly_request_sha256=body["request_sha256"]))
    argv = ["-B","-E","-s","-m","hepta.hia_agent_worker","--state-root",profile["state_root"]]
    for k,v in PINS.items():
        argv.extend(["--expected-"+k.replace("_","-"),v])
    argv.extend(["--artifact-root",profile["artifact_roots"][0],"--request-json-stdin"])
    env = dict(LC_ALL="C.UTF-8",HIA_TRANSPORT_ARGUMENTS_SHA256=fingerprint(row["arguments"]))
    expected = dict(executable=profile["python_executable"],cwd=profile["working_directory"],args=argv,env=env,
                    timeout_seconds=120,memory_max_bytes=1073741824,cpu_quota_percent=100,nice=0)
    binding = fingerprint(dict(expected,host="loopback",stdin=raw["stdin.bin"].decode()))
    fields(process,**expected,job_id=job,job_dir=str(remote),stdin_path=str(remote/"stdin.bin"),unit=owner["unit"],
           request_digest=binding,request_fingerprint=binding,execution_mode="operator",platform="linux",
           terminal_publication_protocol=1,allow_detached_fallback=False)
    fields(owner,idempotency_key=key,request_digest=binding,request_fingerprint=int(binding[:16],16),
           remote_job_dir=str(remote),executable=expected["executable"],cwd=expected["cwd"],args=argv)
    need("stdin" not in process and len([o for o in owners if o["idempotency_key"] == key]) == 1)
    worker = dict(PINS,schema="hia-agent-worker-report-v1",tool="hia_read",profile_sha256=body["profile_sha256"],
                  request_sha256=body["request_sha256"],complete=True,response=row["response"])
    need(raw["stdout.log"] == wire(worker)+b"\n")
    saved = output/"worker-01-hia_read"
    need(original(saved/(job+".stdout")) == raw["stdout.log"] and original(saved/(job+".stderr")) == b"")
    fields(decode(original(saved/(job+".json"))),job_id=job,status="COMPLETE",host="loopback")
    session, = d["transport_sessions"]
    calls = [r["response"]["result"] for r in session["protocol"]
             if r["request"]["method"] == "tools/call" and r["request"]["params"] ==
                dict(name="hia_read",arguments=row["arguments"])]
    same(unpack(calls[-1]),row["response"])
    observations = count_unknown(calls[:-1],body["request_sha256"],job,row["response"]["contract_version"])
    try:
        launch = original(remote/"launch.json")
    except FileNotFoundError:
        launch = None
    if launch is not None:
        same(decode(launch),dict(backend="systemd",unit=owner["unit"],launcher_pid=None))
    timing = dict(created_to_started_ms=started["at_unix_ms"]-owner["created_unix_ms"],
                  started_to_exit_ms=terminal["at_unix_ms"]-started["at_unix_ms"],
                  tool_elapsed_ns=int(row["elapsed_ns"]),launch_transport_deadline_ms=20000,
                  tool_elapsed_rank_descending=1+sum(int(r["elapsed_ns"])>int(row["elapsed_ns"]) for r in rows))
    return dict(**BOUNDARY,source="private_originals",diagnostic="original_terminal_matches",
                recorded=FIXED,verified_original_terminal=True,first_unconfirmed_operation="manifest_read",
                transport_observations=len(calls),unknown_observations=observations,
                first_response="HIA_OPERATION_UNKNOWN",final_response="completed",journal_sha256=journal_pin,matching_terminal_observations=count,
                launch_file_sha256=sha(launch) if launch else None,supervisor_start_sha256=sha(raw["started.json"]),
                matching_process_and_request_digest=True,matching_original_mcp_response=True,
                matching_witness_and_terminal=True,matching_capture=True,stdout_bytes=len(raw["stdout.log"]),
                timing=timing,transport_failure_cause="not_determined",reached_local_or_restart=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--summary",type=Path)
    mode.add_argument("--retained",type=Path)
    args = parser.parse_args(argv)
    try:
        result = summary(args.summary) if args.summary else retained(args.retained)
    except Exception as error:
        tb = error.__traceback__
        lines = []
        while tb:
            if tb.tb_frame.f_code.co_filename == __file__:
                lines.append(tb.tb_lineno)
            tb = tb.tb_next
        print(wire(dict(**BOUNDARY,diagnostic="unverified",checker_lines=lines)).decode())
        return 2
    print(wire(result).decode())
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
