#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Offline Pair8 receipt check. Supply trusted digests separately from the retained directory.

Never executes an image or any command from the evidence. Only solves the six
reviewed, byte-pinned queries. The result authenticates consistency against the
input pins. It cannot attest to a machine, recreate an SSH session or establish
current daemon, credential, process or deployment state.
"""
from __future__ import annotations

import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import stat
import sys

SOURCES = {
    "hepta": dict(commit="93bea8ccc50e7114404e6299920811e754cd39bd", tree="16d7d812d1000c4071715aee2e932605b4d7d296"),
    "runtime": dict(commit="307a80fbe5daf7090cdd1d656255973f863c90c6", tree="b7a28feffcbbbd0d3c17964291bb5e499d11dd92"),
}
PINS = dict(worker_sha256="12d8dc47e61c82d24eae379ea04164047e9c5cf33a5166be3aa693bb9b0c2d08",
            backend_sha256="8308a2fe5cc0641e8504f6fd0cd18ba4e0d89bef3e6a409cd9fc026cc06b2fcc",
            catalog_sha256="e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9")
CATALOG = PINS["catalog_sha256"]
CONTRACT = "hepta.hia.agent-native.v1"
PROFILE = "private-local-ssh-v1"
INPUTS_SHA = "d14c0ac6a78d274937b9bb951db44f2331581a251b677e5ec968a5a2a1755848"
CHECKS = ("exact_source_pair_and_ordinary_installation registered_family_private_ssh "
          "admission_equivalence_and_exact_core_reads all_worker_stdin_reports_and_original_terminals "
          "restart_exact_responses_original_owners_no_new_jobs private_ssh_closed_before_client_build "
          "pair8_build_fresh_recheck_queries_and_refusals").split()
SCOPE = dict(transport="Rust_stdio_MCP_private_loopback_SSH", worker_pair8_emission=False, local_cli=True,
             image_executed=False, deployment_authority=False, production_deployed=False, whole_worker_native=False,
             whole_language_soundness_proved=False, performance_qualified=False)
TOOLS = ["hia_" + name for name in ("describe read artifact artifact artifact context artifact candidate "
                                    "artifact candidate verify read read read").split()]
TEXT = bytes.fromhex("89f039f70f42c7c3")
FILES = dict(base="base.hepta", candidate="candidate.hepta", object="pair.o", image="pair.so")
HASHES = dict(base="6ce05c83380a9ab5325e51edceb888c5fe716c6538683631da687d52e4f7f540",
              candidate="59dc80bab9c1d52ec25ce5dc984270b7cafcb195a70442bcc39c186c6861375a",
              object="add57e89b7e637319a63fa105316acf5622a18f90b35ca900e8889f6c6a1a243",
              image="43c6406e7a7f292dab5b4c7b48bac765209d2403251fe177a4bf4c0b4bb70578")
CORE_QUERY = "73da74ba1000cc3aa9c24319d3ba17465f081be7482572de8c3ccc8b4fb4aec4"
QUERIES = [
    ("caller_contract_nonvacuous", "sat", "088dbc8f1c236bb887dccc6f0ce750250570e9b8aee9c29ead77080eeb59fb6f"),
    ("machine_memory_access_bounds", "unsat", "6bd7adeec0b1bcdc7f8ac2641aa29cf8a0eb17f54f6e6b110cf88f2e2a200e83"),
    ("sysv_stack_alignment_and_preservation", "unsat", "9781502c59e612ca7d44ee1045ae870f44437f9795552b2e6ec6d8f6144a4170"),
    ("all_inputs_reach_a_terminal_model_outcome", "unsat", "a7b0bd0f7b5de5e0f401fe846254390d6b1b9951cee23541304f0df44dc91757"),
    ("core_to_final_image_return_abort_and_caller_bytes", "unsat", "ef30704bb9070868e3a75da5b96e3426bf1c69e4306beca9c3aa2d7333d3a9f3"),
]


class Invalid(ValueError):
    pass


def need(condition):
    if not condition:
        raise Invalid()


def sha(raw):
    return sha256(raw).hexdigest()


def wire(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def fingerprint(obj):
    return sha(wire(obj))


def same(left, right):
    need(wire(left) == wire(right))


def fields(row, **expected):
    same({k: row[k] for k in expected}, expected)


def decode(raw):
    def obj(pairs):
        result = dict(pairs)
        need(len(result) == len(pairs))
        return result

    def number(token):
        value = float(token)
        need(math.isfinite(value))
        return value

    return json.loads(raw.decode("utf-8") if type(raw) is bytes else raw, object_pairs_hook=obj,
                      parse_float=number, parse_constant=number)


def digest(value):
    need(re.fullmatch("[0-9a-f]{64}", value))
    return value


def nanos(value):
    need(re.fullmatch("[1-9][0-9]{0,18}", value))
    return int(value)


class Evidence:
    """Read bounded original regular files under one held directory descriptor."""
    def __init__(self, directory):
        self.root = Path(directory).absolute()
        need(self.root.resolve(strict=True) == self.root)
        self.entries = {}
        self.total = 0

    def __enter__(self):
        self.fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        return self

    def __exit__(self, *args):
        os.close(self.fd)

    def read(self, name, limit=1 << 20):
        parts = name.split("/")
        need(all(re.fullmatch(r"[A-Za-z0-9_.-]+", p) and p not in (".", "..") for p in parts))
        with ExitStack() as stack:
            parent = self.fd
            for part in parts[:-1]:
                parent = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
                stack.callback(os.close, parent)
            fd = os.open(parts[-1], os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=parent)
            stream = stack.enter_context(os.fdopen(fd, "rb"))
            before = os.fstat(fd)
            need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size <= limit)
            self.total += before.st_size
            need(self.total <= 48 << 20)
            raw = stream.read(before.st_size + 1)
            for after in (os.fstat(fd), os.stat(parts[-1], dir_fd=parent, follow_symlinks=False)):
                need(before[:7] == after[:7] and before.st_mtime_ns == after.st_mtime_ns
                     and before.st_ctime_ns == after.st_ctime_ns and before.st_size == len(raw))
        entry = dict(sha256=sha(raw), bytes=len(raw))
        need(self.entries.setdefault(name, entry) == entry)
        return raw

    def json(self, name):
        return decode(self.read(name))


def header(d, binary, *, sources=SOURCES, checks=CHECKS, pins=PINS, inputs_sha=INPUTS_SHA, imports=None, count=14):
    fields(d, schema="hepta.runtime.pair8-mcp.v1", status="PASS", checks=dict.fromkeys(checks, True),
           sources=sources, sources_after=sources, environment_profile=PROFILE, cleanup_errors=[], scope=SCOPE,
           runtime_binary_sha256=digest(binary),
           private_local_ssh_fixture_sha256="67aac151fcc6337766f3e52703ac49a12c700665b21a6ccf9c3725f9ebc7ede9",
           python_source_imports=imports if imports is not None else [
               dict(files=1673, source_sha256="74e17432d077e93f733bb732fc1395473fc67a666c078eb1fa50af503335755a"),
               dict(files=536, source_sha256="19c32653da26aacf051563f39a04c9e952253d0fdadbbf83ac543bcee3c72bbd")])
    need("error" not in d and fingerprint(d["qualification_inputs"]) == inputs_sha)
    same(d["pair"], dict(schema="hepta.runtime.source-pair-check.v1", status="SOURCE_PAIR_CHECKED",
         catalog_sha256=CATALOG, changed=[], cross_repository_checked=True, mode="check", tool_count=12,
         default_worker_installation=pins, default_worker_observed=True, hepta_source_sha=sources["hepta"]["commit"],
         deployment_contract_sha256="8cad7615b46fd308b465f2b767d0c487ea29e86768a780202c9f30f07ed95c43",
         native_or_mcp_qualified=False, production_activated=False, source_bytes_checked=True, source_revision_checked=True))
    need(len(d["calls"]) == len(d["original_owners"]) == len(d["replayed_terminals"]) == count)
    need(sum(nanos(c["elapsed_ns"]) for c in d["calls"]) <= nanos(d["elapsed_ns"]))
    for key in ("owner", "nonce", "worker_request_sha256"):
        need(len({o[key] for o in d["original_owners"]}) == count)


def private(e, d, *, pins=PINS, private_root=None):
    raw = e.read("runtime-config.json")
    cfg = decode(raw)
    need(sha(raw) == d["config_sha256"] and raw == wire(cfg) + b"\n")
    p, host = cfg["hia_worker"], cfg["hosts"]["loopback"]
    out, = cfg["controller_workspace_roots"]
    root, wd, py = private_root if private_root is not None else out + ".private", p["working_directory"], p["python_executable"]
    need(all(Path(x).is_absolute() and ".." not in Path(x).parts for x in (out, wd, py)))
    target = host["ssh_target"]
    user, port = re.fullmatch(r"ssh://([a-zA-Z0-9_-]+)@127\.0\.0\.1:([1-9][0-9]{3,4})", target).groups()
    need(user != "root" and 1024 <= int(port) <= 65535)
    ssh = root + "/ssh/"
    expected = dict(execution_mode="operator", ssh_target=target, platform="linux", remote_state_dir=root+"/owner-state",
                    allow_execute=True, allow_write=True, allow_job_network=True, allow_detached_fallback=False,
                    allowed_read_path_prefixes=[wd, out, root, str(Path(py).parent), "/usr/bin"],
                    allowed_write_path_prefixes=[root, out], ssh_config_file=ssh+"ssh_config")
    same(cfg, dict(hosts={"loopback": expected}, state_dir=root+"/controller-state", controller_workspace_roots=[out],
         hia_worker=dict(pins, host="loopback", python_executable=py, working_directory=wd, state_root=root+"/worker-state",
                         artifact_roots=[out+"/inputs"], timeout_seconds=120, memory_max_bytes=1073741824)))
    identity = e.json("private-local-ssh-identity.json")
    fields(identity, schema="hepta.runtime.private-local-ssh.v1", profile=PROFILE, ssh_target=target,
           private_authentication_created=True, rootless_daemon=True, existing_authentication_changed=False,
           existing_system_or_user_ssh_configuration_changed=False, github_qualification_inherited=False)
    observed = identity["observed"]
    fields(observed, platform="linux", machine="x86_64", python=py, original_bytes=32)
    need(type(observed["uid"]) is int and observed["uid"] > 0)
    digest(observed["boot_sha256"])
    digest(observed["original_sha256"])
    cleanup = e.json("private-local-ssh-cleanup.json")
    fields(cleanup, schema="hepta.runtime.private-local-ssh-cleanup.v1", errors=[], original_daemon_returncode=0,
           removed_private_credentials=["client_key", "host_key", "authorized_keys"],
           existing_ssh_configuration_restored_or_modified=False)
    need(type(cleanup["original_daemon_pid"]) is int and cleanup["original_daemon_pid"] > 1)
    commands = e.json("private-local-ssh-commands.json")
    labels = ["create-client_key", "create-host_key", "validate-daemon-config", "effective-policy",
              "same-host-original", "existing-user-resource-controls"]
    need(6 < len(commands) <= 1024)
    for i, event in enumerate(commands):
        label = labels[i] if i < len(labels) else "policy-recheck"
        prefix = f"private-ssh-{i+1:03d}-{label}"
        fields(event, label=label, capture_prefix=prefix, status="COMPLETED", returncode=0)
        meta = e.json(prefix+".json")
        fields(meta, argv=event["argv"], status="COMPLETED", returncode=0, leader_reaped=True,
               owned_process_group_cleanup_returned=True)
        for stream in ("stderr", "stdout"):
            name = prefix+"."+stream
            raw = e.read(name, 131072)
            same(meta[stream], dict(path=name, bytes=len(raw), sha256=sha(raw)))
            need(sha(raw) == event[stream+"_sha256"])
        if i == 3:
            policy = raw
            rows = [line.split(" ", 1) for line in policy.decode().splitlines()]
            required = dict(user=user, hostname="127.0.0.1", port=port, batchmode="yes", identitiesonly="yes",
                            identityfile=ssh+"client_key", userknownhostsfile=ssh+"known_hosts",
                            globalknownhostsfile="/dev/null", forwardagent="no", passwordauthentication="no")
            for key, value in required.items():
                need([v for k, v in rows if k == key] == [value])
            need([v for k, v in rows if k == "stricthostkeychecking"] in (["true"], ["yes"]))
            need(all(v == "none" for k, v in rows if k in ("identityagent", "proxycommand", "proxyjump", "controlpath")))
        if i == 4:
            same(decode(raw), observed)
        if i >= 6:
            need(raw == policy and event["argv"] == commands[3]["argv"])
        if i >= 3:
            args = ["/usr/bin/ssh"] + (["-G"] if i == 3 or i >= 6 else [])
            args += ["-F", ssh+"ssh_config", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8",
                     "-o", "StrictHostKeyChecking=yes", "-o", "ForwardAgent=no", "-o", "UpdateHostKeys=no", target]
            same(event["argv"] if i not in (4, 5) else event["argv"][:-1], args)
    return cfg, len(commands)


def without(row, *keys):
    return {k: v for k, v in row.items() if k not in keys}


def snapshots(calls, roots, *, pins=PINS,
              context_sha="5753175fcd09d2cd64c8762332fa5eabcd0afac63691ecb181edbee0499926d7",
              verify_sha="15432cccd415c25f932cb924fa3b810f42c04ecd19210b3c0d08ad9327c3d4f1"):
    """Reconstruct the fixed manifest, imports, claim and three exact single-page reads."""
    same([x["tool"] for x in calls], TOOLS)
    a = [x["arguments"] for x in calls]
    r = [x["response"]["result"] for x in calls]
    for i, c in enumerate(calls):
        need(set(c) == {"tool", "arguments", "response", "elapsed_ns"})
        same(c["response"], dict(contract_version=CONTRACT, status="completed", result=r[i],
             request_id="r-"+fingerprint(dict(tool=TOOLS[i], arguments=a[i]))))
        if i:
            need(a[i]["catalog_sha256"] == CATALOG)
        if 2 <= i <= 10:
            need(a[i]["request_key"] == f"offline-pair8/{i-1}/call")

    def page(i, ref):
        same(a[i], dict(catalog_sha256=CATALOG, artifact=ref, max_bytes=65536))
        raw = r[i]["content"].encode()
        same(r[i], dict(artifact=ref, content=raw.decode(), next_cursor=None, encoding="utf8"))
        need(len(raw) <= 65536 and sha(raw) == ref["sha256"])
        return raw

    same(a[0], dict(section="manifest"))
    fields(r[0], catalog_sha256=CATALOG, next_cursor=None)
    profile = artifact_profile(decode(page(1, r[0]["manifest"])), roots, pins=pins)
    for i, pin in {
        2: "1bf00a4cf28e6d5f73934ab3b449d1ae9a025538fd7a4dcf38d0d911a85e7f78",
        3: "8a7ea3fd70e710584ad0d585d91115f252077d59da418212ef60d3004eacb886",
        4: "c43e8276bb6b091e412502a8a12c47dd5b0312b0a2e948c1e1c82971a93cd303",
        6: "d3d7a41384c6262a6318b967806c9fa25934b12d46ad7b593043eab7fad52527",
        8: "f179fd4bd99643d2da524b321e78aa661292ebfe858981dafecd5198f982df7a",
    }.items():
        raw = a[i]["source"]["text"].encode()
        need(fingerprint(without(a[i], "artifact_profile")) == pin and a[i]["artifact_profile"] == profile and r[i]["artifact"]["sha256"] == sha(raw))
        fields(r[i], byte_length=str(len(raw)), execution_authority_granted=False, content_admitted_as_program=False)
    ctx = r[5]["context"]
    need(fingerprint(without(a[5], "workload", "objective", "budget")) == context_sha)
    fields(a[5], workload=r[3]["artifact"], objective=r[4]["artifact"],
           budget=dict(cost_policy=r[2]["artifact"], max_candidates=128, max_model_tokens=0,
                       max_total_wall_ms=600000, max_native_wall_ms=10000, max_memory_bytes="536870912"))
    fields(r[5], compiler_profile=a[5]["compiler_profile"], target_profile=a[5]["target_profile"],
           resource_reservation_held=False, context_is_execution_authority=False)
    need(ctx["sha256"] == r[5]["manifest"]["sha256"])
    for i in (7, 9):
        same(a[i], dict(catalog_sha256=CATALOG, request_key=f"offline-pair8/{i-1}/call", context=ctx,
                        change=dict(kind="import", format="hia-asm.v2", source=r[i-1]["artifact"])))
        fields(r[i], core_admitted=True, behavior_equivalence_proved=False, adopted=False, base_program=None)
    base, candidate = r[7]["candidate"], r[9]["candidate"]
    need(fingerprint(without(a[10], "context", "candidate", "base_program")) == verify_sha)
    fields(a[10], context=ctx, base_program=base, candidate=candidate)
    fields(r[10], subject={"kind": "core"}, candidate=candidate, adopted=False)
    claim, equivalence = r[10]["checks"]
    for check, name in zip((claim, equivalence), ("core_admission", "behavior_equivalence")):
        fields(check, claim=name, status="proved", global_safety_proved=False, execution_authority_granted=False,
               subject=dict(kind="core", context=ctx, target_profile=a[5]["target_profile"], candidate=candidate,
                            base_program=base, base_core_sha256=HASHES["base"], candidate_core_sha256=HASHES["candidate"]))
    proof = page(11, equivalence["evidence_artifact"])
    same(decode(proof)["proof_binding"], without(equivalence, "evidence_artifact", "assumptions_artifact"))
    return dict(base=page(12, base), candidate=page(13, candidate), proof=proof)


def terminal(status, job, nonce, length, *, exit_code=0):
    need(type(exit_code) is int and exit_code in (0, 2))
    both = lambda v: dict(stdout=v, stderr=v)
    fields(status, job_id=job, launch_nonce=nonce, state="succeeded" if exit_code == 0 else "failed", exit_code=exit_code,
           terminal_publication_protocol=1, terminal_publication_confirmed=True,
           output_complete=True, output_durable=True, automatic_retry=False, cancelled=False, timed_out=False,
           log_bytes=dict(stdout=dict(seen=length, stored=length), stderr=dict(seen=0, stored=0)), log_synced=both(True), log_truncated=both(False),
           log_errors=both(None), audit_recorded=True)


def original(e, cfg, c, receipt, replay, index, *, pins=PINS):
    """Bind an original owner to a complete request, terminal and byte-preserving output."""
    job, nonce, tool, args = receipt["owner"], receipt["nonce"], c["tool"], c["arguments"]
    need(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,191}", job) and re.fullmatch("[a-f0-9]{32}", nonce))
    name = f"worker-{index:02}-{tool}"
    path = name + "/"
    p, h = cfg["hia_worker"], cfg["hosts"]["loopback"]
    body = dict(schema="hia-agent-worker-request-v1", tool=tool, arguments=args,
                profile_sha256=fingerprint(p), catalog_sha256=CATALOG)
    request = body["request_sha256"] = fingerprint(body)
    same(receipt, dict(owner=job, nonce=nonce, directory=name, worker_request_sha256=request))
    stdin = e.read(path+"stdin.bin", 512 << 10)
    need(stdin == wire(body) + b"\n")
    proc, capture = e.json(path+"request.json"), e.json(path+"capture.json")
    owner, status = capture["owner"], capture["status"]
    argv = ["-B", "-E", "-s", "-m", "hepta.hia_agent_worker", "--state-root", p["state_root"]]
    for k, v in pins.items():
        argv.extend(["--expected-"+k.replace("_", "-"), v])
    argv.extend(["--artifact-root", p["artifact_roots"][0], "--request-json-stdin"])
    env = {"LC_ALL": "C.UTF-8", "HIA_TRANSPORT_ARGUMENTS_SHA256": fingerprint(args)}
    process = dict(args=argv, executable=p["python_executable"], cwd=p["working_directory"], env=env,
                   memory_max_bytes=1073741824, timeout_seconds=120, cpu_quota_percent=100, nice=0)
    binding = fingerprint(dict(process, host="loopback", stdin=stdin.decode()))
    remote = h["remote_state_dir"] + "/jobs/" + job
    need("stdin" not in proc)
    fields(proc, **process, job_id=job, launch_nonce=nonce, execution_mode="operator", job_dir=remote,
           stdin_path=remote+"/stdin.bin", request_digest=binding, terminal_publication_protocol=1)
    identity = dict(tool=tool, key=args["request_key"]) if "request_key" in args else dict(
        tool=tool, readonly_request_sha256=request)
    fields(owner, id=job, host="loopback", ssh_target=h["ssh_target"], execution_mode="operator",
           remote_job_dir=remote, request_digest=binding, request_fingerprint=int(binding[:16], 16),
           system_jobctl=False, idempotency_key="hia-agent-"+fingerprint(identity),
           launch_state="launched", launch_error=None, args=argv, cwd=process["cwd"], executable=process["executable"])
    same(sorted(owner["env_keys"]), sorted(env))
    worker = dict(pins, schema="hia-agent-worker-report-v1", profile_sha256=body["profile_sha256"],
                  request_sha256=request, tool=tool, complete=True, response=c["response"])
    same(capture["worker"], worker)
    raw = e.read(path+job+".stdout", 512 << 10)
    need(raw == wire(worker) + b"\n" and e.read(path+job+".stderr") == b"")
    terminal(status, job, nonce, len(raw))
    terminal(replay, job, nonce, len(raw))
    same(replay, status)
    streams = {}
    for stream, data in (("stdout", raw), ("stderr", b"")):
        streams[stream] = dict(path=job+"."+stream, retained_bytes=len(data), sha256=sha(data),
                               observation=dict(next_offset=len(data), size=len(data), eof=True))
    pages = (len(raw)+16383)//16384
    meta = dict(job_id=job, host="loopback", limit_per_stream=524288, read_calls=pages, status="COMPLETE", streams=streams)
    same(capture["capture"], meta)
    same(e.json(path+job+".json"), meta)
    return status, raw


def unpack(result):
    need(result["isError"] is False)
    item, = result["content"]
    need(item["type"] == "text")
    value = decode(item["text"])
    if "structuredContent" in result:
        same(value, result["structuredContent"])
    return value


class Session:
    def __init__(self, session):
        self.records = session["protocol"]
        self.i = 0
        need(session["stderr"] == "")
        init = self.rpc("initialize", dict(protocolVersion="2025-03-26", capabilities={},
                        clientInfo=dict(name="hia-agent-native-qualification", version="1")))
        same(init, session["initialize"])

    def rpc(self, method, params):
        row = self.records[self.i]
        self.i += 1
        same(row["request"], dict(jsonrpc="2.0", id=self.i, method=method, params=params))
        result = row["response"]["result"]
        same(row["response"], dict(jsonrpc="2.0", id=self.i, result=result))
        return result

    def hia(self, d):
        for call, owner in zip(d["calls"], d["original_owners"], strict=True):
            while True:
                result = self.rpc("tools/call", dict(name=call["tool"], arguments=call["arguments"]))
                reply = unpack(result)
                if reply["status"] == "completed":
                    same(reply, call["response"])
                    break
                req = owner["worker_request_sha256"]
                same(reply, dict(contract_version=CONTRACT, request_id="hia_"+req, status="accepted",
                     operation=dict(job_id=owner["owner"], host="loopback", request_sha256=req, report_artifact=None)))

    def done(self):
        need(self.i == len(self.records))


def transcript(e, d, originals, *, reviews=None):
    journal = e.read("calls.jsonl", 12 << 20)
    need(journal.endswith(b"\n"))
    events = iter(journal.splitlines())
    first, second = map(Session, d["transport_sessions"])
    catalog = first.rpc("tools/list", {})
    same(catalog, dict(tools=d["tools_list"]))
    native = []
    for tool in d["tools_list"]:
        if tool["name"].startswith("hia_"):
            item = {k: tool[k] for k in ("name", "title", "description", "inputSchema", "outputSchema")}
            item["annotations"] = {k: tool["annotations"][k] for k in
                                   ("readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint")}
            native.append(item)
    need(fingerprint(sorted(native, key=lambda x: x["name"])) ==
         "0a1a0b9d72c945d463b561e2478e191ac6212481e1762db3cb130cb21bc523ad")
    first.hia(d)
    for seq, call in enumerate(d["calls"], 1):
        same(decode(next(events)), dict(phase="intent", sequence=seq, tool=call["tool"], arguments=call["arguments"]))
        same(decode(next(events)), dict(phase="response", sequence=seq, **call))
    jobs = [x["owner"] for x in d["original_owners"]]

    def owner(s, tool, **params):
        params["host"] = "loopback"
        same(decode(next(events)), dict(phase="owner_intent", tool=tool, arguments=params))
        result = s.rpc("tools/call", dict(name=tool, arguments=params))
        same(decode(next(events)), dict(phase="owner_response", tool=tool, result=result))
        return unpack(result)

    inventories = 0

    def inventory(session):
        nonlocal inventories
        inventories += 1
        result = owner(session, "process_list")
        need(result["inventory_complete"] is True and sorted(x["id"] for x in result["jobs"]) == sorted(jobs))

    for job, (status, raw) in zip(jobs, originals, strict=True):
        inventory(first)
        same(owner(first, "process_status", job_id=job), status)
        for offset in range(0, len(raw), 16384):
            page = owner(first, "process_read", job_id=job, limit=16384, stdout_offset=offset, stderr_offset=0)
            need(page["job_id"] == job)
            for key, start, data in (("stdout", offset, raw), ("stderr", 0, b"")):
                block = data[start:start+16384]
                stop = start+len(block)
                fields(page[key], offset=start, next_offset=stop, size=len(data), eof=stop == len(data),
                       bytes_hex=block.hex())
    if reviews is not None:
        inventory(first)
        reviews(first, owner, inventory, jobs, False)
        inventory(first)
    first.done()
    inventory(second)
    second.hia(d)
    for job, status in zip(jobs[:len(originals)], d["replayed_terminals"], strict=True):
        same(owner(second, "process_status", job_id=job), status)
    if reviews is not None:
        reviews(second, owner, inventory, jobs, True)
    inventory(second)
    second.done()
    need(next(events, None) is None)
    return dict(mcp_requests=[first.i, second.i], journal_records=journal.count(b"\n"), original_jobs=len(jobs),
                matching_replayed_responses=len(originals), matching_terminals=len(jobs), complete_inventories=inventories)


def solve(raw, expected_hash, answer):
    need(sha(raw) == expected_hash)
    import z3
    need(z3.get_version_string() == "4.15.4")
    solver = z3.Solver()
    solver.set(timeout=5000)
    solver.from_string(raw.decode())
    need(str(solver.check()) == answer)


def proof_identity(proof):
    v = without(proof, "proof_binding", "verification_sha256")
    need(fingerprint(v) == proof["verification_sha256"])
    need(fingerprint(without(v, "elapsed_ns", "solver")) ==
         "029cfd9319d01cd4c84e728dc255366dee4e621dc411743a062e63fcd997fc4b")
    fields(v, status="verified", base_sha256=HASHES["base"], candidate_sha256=HASHES["candidate"],
           profile="hia.optimization.scalar-cfg.v8-v9.v1")
    fields(v["solver"], name="Z3", version="4.15.4")
    return without(v, "elapsed_ns")


def local(e, info, reads, *,
          binding_pin="2e747f2176e92dec756162c2d58a4b03756999622bd6e305df8ec2c71489b2ae",
          native_pin="640e47e395a0007c31d643aa74f0f5702f8341f96c1ff0189c4e73560b6c95d0"):
    raw = {k: e.read("local/"+name) for k, name in FILES.items()}
    hashes = {k: sha(v) for k, v in raw.items()}
    same(hashes, HASHES)
    same(info["sha256"], hashes)
    for k in ("base", "candidate"):
        need(raw[k] == reads[k])
    for k, pos in (("object", 64), ("image", 4096)):
        need(raw[k].startswith(b"\x7fELF\x02\x01") and raw[k][pos:pos+8] == TEXT and raw[k].count(TEXT) == 1)
    proof = e.read("local/behavior.json")
    need(proof == reads["proof"] + b"\n")
    identity = proof_identity(decode(proof))
    obligation, = identity["obligations"]
    fields(obligation, result="unsat", smt2_sha256=CORE_QUERY)
    solve(obligation["smt2"].encode(), CORE_QUERY, "unsat")
    fields(info, encoder="bounded-hia-core-vm", object_writer="hosted", text_hex=TEXT.hex())
    need(fingerprint(info["refused"]) == "db1744a3f44880da7dbdcb9bb7cc39b95dded434c5d62b1ea3bd57c3e8d5fcb9")
    linker = digest(info["linker_sha256"])
    results = [dict(name=name, result=answer, query_sha256=pin) for name, answer, pin in QUERIES]
    same(info["results"], results)
    for mode, pin in (("build", binding_pin),
                      ("recheck", "e41086d15b5b05f835fb656f2d13a61bc8e4740df2615a6c5845502afec8bb77")):
        report = e.json("local/"+mode+".json")
        v, binding, machine = report["verification"], report["binding"], report["machine_validation"]
        same(proof_identity(v), identity)
        need("proof_binding" not in v and fingerprint(binding) == report["binding_sha256"])
        fields(binding, verification_sha256=v["verification_sha256"], machine_validation_sha256=fingerprint(machine),
               artifact_sha256=hashes["image"], object_sha256=hashes["object"], text_sha256=sha(TEXT))
        need(fingerprint(without(binding, "verification_sha256", "machine_validation_sha256",
                                 "artifact_sha256", "linker_sha256")) == pin)
        fields(machine, ok=True, complete=True, status="smt_validated", validation_mode="independent_supplied_bytes",
               solver=without(v["solver"], "library_path"))
        need(fingerprint(without(machine, "obligations", "elapsed_seconds", "solver", "checker", "image_binding", "subject"))
             == "a45f24fb8de389b333b688777a21f19495995e65b59fef92dd304576ab1e6094")
        fields(machine["checker"], producer_reemission_used=False, solver=machine["solver"])
        need(fingerprint(without(machine["checker"], "solver")) ==
             "c93fb2c2156cc0cedd55cbc8756be3136830d86b4e73a2b1250dcbd84ed8e0fa")
        layout = "hia.safe-core.u32-pair-select8.elf.x86_64.v1"
        same(machine["subject"], dict(core_sha256=hashes["candidate"], input_sha256=hashes["candidate"],
             object_sha256=hashes["object"], final_image_sha256=hashes["image"], entry_symbol="calculate",
             foreign_buffer_exports=[], artifact_layout=layout))
        same(machine["image_binding"], dict(layout=layout, entry_offset=0, entry_symbol="calculate",
             dynamic_binding="NOW", dynamic_imports=[], effective_relro_vaddr=[8192, 12288], relocations=[],
             external_semantics="no imported calls or loader hooks", linked_text_file_offset=4096, linked_text_vaddr=4096,
             linked_text_sha256=sha(TEXT), object_sha256=hashes["object"], final_image_sha256=hashes["image"]))
        if mode == "build":
            fields(report, schema="hepta.hia.optimized-direct-pair8.v1", backend="native",
                   status="verified_core_direct_native_bound")
            need(fingerprint(report["claims"]) == "23c9e5cfda67fd624bef7e5ff3c7df556f9feb03681c4680dedb6a4221d02047")
            native = report["native"]
            need(native["toolchain"]["sha256"] == binding["linker_sha256"] == linker)
            fields(native, object_bytes_hex=raw["object"].hex(), artifact_sha256=hashes["image"])
            need(fingerprint(without(native, "toolchain", "output", "artifact_sha256")) ==
                 native_pin)
        else:
            fields(report, schema="hepta.hia.pair8-recheck.v1", status="verified", claims=info["recheck_claims"])
            need(fingerprint(report["claims"]) == "f4048f50a7b65aa54a5fbc9f4c06f319da9fbf4bba99642b92ef89b707f48532")
        for i, (row, result) in enumerate(zip(machine["obligations"], results, strict=True)):
            fields(row, **result, expected=result["result"], reason_unknown=None)
            need(type(row["solver_timeout_ms"]) is int and row["solver_timeout_ms"] > 0)
            need(type(row["elapsed_seconds"]) in (float, int) and row["elapsed_seconds"] >= 0)
            if mode == "recheck":
                basename = f"{i:02}-{result['name']}.smt2"
                need(row["query_file"] == basename)
                path = "local/queries/"+basename
                same(e.json(path+".result.json"), row)
                solve(e.read(path), result["query_sha256"], result["result"])
            else:
                need("query_file" not in row)
    return dict(artifacts={k: dict(bytes=len(raw[k]), sha256=v) for k, v in hashes.items()},
                text_hex=TEXT.hex(), linker_sha256=linker, solver="Z3 4.15.4",
                core_query=dict(sha256=CORE_QUERY, result="unsat"), machine_queries=results,
                fresh_solver_checks=6, recorded_refusals=6, refusals_rerun=False)


REPORT_SHA = "b687ad73869a5d6787658aa533c76ddaaccfec6e389c7a005574381d9ad688d4"
BINARY_SHA = "d3d4671813eb6bc9da45d1077089f1d80b931b1243984551d36781fc32eab325"


def summarize(directory: Path, report_sha256=REPORT_SHA, runtime_sha256=BINARY_SHA) -> dict:
    with Evidence(directory) as e:
        raw = e.read("report.json", 24 << 20)
        need(sha(raw) == digest(report_sha256))
        d = decode(raw)
        del raw
        header(d, runtime_sha256)
        cfg, count = private(e, d)
        reads = snapshots(d["calls"], cfg["hia_worker"]["artifact_roots"])
        owners = [original(e, cfg, c, o, t, i) for i, (c, o, t) in enumerate(
            zip(d["calls"], d["original_owners"], d["replayed_terminals"], strict=True))]
        transport = transcript(e, d, owners)
        build = local(e, d["local"], reads)
        return dict(schema="hepta.hia.pair8-offline-receipt.v1", status="PASS", sources=SOURCES,
                    runtime_binary_sha256=runtime_sha256, installation=PINS, qualification_inputs_sha256=INPUTS_SHA,
                    driver_checks=CHECKS, recorded_elapsed_ns=nanos(d["elapsed_ns"]), scope=SCOPE,
                    ssh=dict(profile=PROFILE, recorded_cleanup=True, credential_removals=3, command_captures=count),
                    transport=transport, local=build, verified_files=len(e.entries),
                    verified_inventory_sha256=fingerprint(e.entries),
                    evidence={k: e.entries[k] for k in ("report.json", "calls.jsonl", "private-local-ssh-cleanup.json",
                             "local/behavior.json", "local/build.json", "local/recheck.json")})


def artifact_profile(manifest, roots, *, pins=PINS):
    """Reconstruct the authority-specific profile from the retained resolved artifact root."""
    body = dict(schema="hepta.hia.agent.artifact-profile.v1", inline_utf8_characters=65536,
                max_path_bytes=8*1024**2, path_root_count=1, path_roots_sha256=fingerprint(roots),
                symlink_capture=False, path_authority="administrator configured roots only")
    profile = dict(id="hia-artifact-v1", sha256=fingerprint(body))
    fields(manifest, installation=pins, catalog_sha256=CATALOG)
    same(manifest["profiles"]["artifact"], profile)
    need(manifest["profile_manifests"]["artifact"]["sha256"] == profile["sha256"])
    return profile


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--report-sha256", default=REPORT_SHA)
    parser.add_argument("--runtime-sha256", default=BINARY_SHA)
    args = parser.parse_args(argv)
    try:
        result = summarize(args.directory, args.report_sha256, args.runtime_sha256)
    except Exception as error:
        tb = error.__traceback__
        lines = []
        while tb:
            if tb.tb_frame.f_code.co_filename == __file__:
                lines.append(tb.tb_lineno)
            tb = tb.tb_next
        print(json.dumps(dict(status="HOLD", checker_lines=lines)))
        return 1
    print(wire(result).decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
