# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Bounded advisory selection. An external client supplies every source via JSON lines."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import select
import subprocess
import sys
from time import monotonic_ns

SERVER = Path("experiments/hia_worker_public_f0/byte_arm64/direct/agent/hia_a64_agent.py")
PIN = "4210271ac60eef01e1ac741e099f18d9e613ec10164f047a2ebcf1821250c73b"
TOOLS = ["hia_a64_examples", "hia_a64_check", "hia_a64_compare"]
COMPILERS = dict(a64="cc419e00762ff7561cc431f14a31b460f8fd17584144be6d8d47821f606f0c2a",
                 wire="b2a1e081373c3cd69ee6ec4aef830c14737f9a69ddc43799a4655cc992cb25f2")
METRICS = ("elf_bytes", "function_words", "stack_bound_bytes")
FRAME = 65536
SCOPE = dict(external_proposals_only=True, target_executed=False, benchmarked=False, adopted=False,
             artifact_returned=False, release_authority=False)


def need(condition):
    if not condition:
        raise ValueError("search checks failed")


def positive(x, low, high):
    return type(x) is int and low <= x <= high


def digest(data):
    return sha256(data).hexdigest()


def encode(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode() + b"\n"


def decode(raw):
    def unique(pairs):
        result = dict(pairs)
        need(len(result) == len(pairs))
        return result

    def reject(_):
        raise ValueError("unsupported number")

    need(0 < len(raw) <= FRAME and raw.endswith(b"\n"))
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_float=reject, parse_constant=reject)
    need(type(data) is dict)
    return data


def source_hash(text):
    need(type(text) is str and 0 < len(text) <= 4096 and re.fullmatch(r"[ -~\n]+", text))
    return digest(text.encode("ascii"))


def validate_subject(row, pin):
    need(row["source_sha256"] == pin and row["inputs_checked"] == 256)
    for key in ("source", "core", "wire", "elf", "outputs"):
        need(re.fullmatch("[0-9a-f]{64}", row[key + "_sha256"]))
    need(row["solver"] == "4.15.4" and row["refinement_counterexamples"] == "unsat")
    need(positive(row["function_words"], 7, 2016) and row["elf_bytes"] == 256 + 4*row["function_words"])
    need(row["stack_bound_bytes"] in (128, 256, 384, 512) and positive(row["records"], 2, 144))
    need(positive(row["instance_obligations"], 1, 4096) and row["shared_frame_lemmas"] == 28)


class Transport:
    def __init__(self, process):
        self.process = process
        self.requests = 0
        self.sent = self.received = 0

    def rpc(self, method, params, notification=False):
        request = dict(jsonrpc="2.0", method=method, params=params)
        if not notification:
            self.requests += 1
            request["id"] = self.requests
        data = encode(request)
        self.sent += len(data)
        need(len(data) <= FRAME and self.process.stdin.write(data) == len(data))
        self.process.stdin.flush()
        if not notification:
            ready, _, _ = select.select([self.process.stdout], [], [], 180)
            need(ready)
            raw = self.process.stdout.readline(FRAME+1)
            self.received += len(raw)
            reply = decode(raw)
            need(set(reply) == {"jsonrpc", "id", "result"} and reply["jsonrpc"] == "2.0"
                 and type(reply["id"]) is int and reply["id"] == self.requests)
            return reply["result"]

    def discover(self):
        init = dict(protocolVersion="2025-06-18", capabilities={}, clientInfo=dict(name="hia-search", version="1"))
        hello = self.rpc("initialize", init)
        need(hello["protocolVersion"] == init["protocolVersion"] and "tools" in hello["capabilities"])
        self.rpc("notifications/initialized", {}, notification=True)
        listed = self.rpc("tools/list", {"_meta":{"progressToken":0}})["tools"]
        need([item["name"] for item in listed] == TOOLS and
             all(t["annotations"]["readOnlyHint"] is True for t in listed))
        guide = self.call(0)
        need(guide["compiler_enabled"] is True)
        return guide

    def call(self, index, **args):
        response = self.rpc("tools/call", dict(name=TOOLS[index], arguments=args))
        value = response["structuredContent"]
        need(response["isError"] is False and encode(value) == response["content"][0]["text"].encode()+b"\n")
        scope = value["scope"]
        need(value["schema"] == "hia.direct.a64-tool.v1" and scope["target"] == "linux-aarch64")
        need(all(scope[key] is False for key in ("target_executed", "target_emulated", "artifact_returned",
                                                 "adopted", "release_authority", "benchmarked")))
        if index:
            need(value["compilers"] == COMPILERS)
        return value


class Search:
    """The policy owns a baseline and comparison budget. It has no rewrite rules."""
    def __init__(self, rpc, begin):
        self.started = monotonic_ns()
        required = {"op", "baseline", "objective", "max_proposals"}
        need(required <= begin.keys() <= required | {"max_elf_bytes", "max_stack_bytes", "decision_window_ms"})
        need(begin["op"] == "begin" and begin["objective"] in METRICS
             and positive(begin["max_proposals"], 0, 8))
        self.objective = begin["objective"]
        self.max_trials = begin["max_proposals"]
        self.ceiling = dict(elf_bytes=begin.get("max_elf_bytes", 8320),
                            stack_bound_bytes=begin.get("max_stack_bytes", 512))
        need(positive(self.ceiling["elf_bytes"], 1, 8320) and positive(self.ceiling["stack_bound_bytes"], 1, 512))
        window = begin.get("decision_window_ms", 300000)
        need(positive(window, 1, 3600000))
        self.deadline = self.started + window * 1000000
        self.rpc = rpc
        self.source = begin["baseline"]
        self.pin = source_hash(self.source)
        baseline = rpc.call(1, source=self.source)
        need(baseline["status"] == "verified")
        self.base = self.best = baseline["subject"]
        validate_subject(self.base, self.pin)
        self.initial_ns = monotonic_ns() - self.started
        self.index = self.attempts = self.comparison_ns = 0
        self.config = {k:v for k,v in begin.items() if k not in ("op", "baseline")}

    def ready(self):
        return dict(event="ready", baseline=self.base, budget=self.config,
                    baseline_ns=self.initial_ns, proposals_left=self.max_trials)

    def propose(self, data):
        need(set(data) == {"op", "candidate", "expected_baseline_sha256"} and data["op"] == "propose")
        need(data["expected_baseline_sha256"] == self.pin)
        pin = source_hash(data["candidate"])
        if self.attempts >= self.max_trials or monotonic_ns() >= self.deadline:
            return dict(event="budget_exhausted", compared=False, candidate_sha256=pin, proposals_left=0)
        self.attempts += 1
        start = monotonic_ns()
        answer = self.rpc.call(2, baseline=self.source, candidate=data["candidate"], expected_baseline_sha256=self.pin)
        elapsed = monotonic_ns() - start
        self.comparison_ns += elapsed
        need(encode(answer["baseline"]) == encode(self.base) and answer["inputs_compared"] == 256)
        row = answer["candidate"]
        validate_subject(row, pin)
        delta = {key: row[key] - self.base[key] for key in METRICS}
        need(encode(delta) == encode(answer["candidate_minus_baseline"]))
        same = {k: self.base[k+"_sha256"] == row[k+"_sha256"] for k in ("source","core","wire","elf","outputs")}
        need(encode(same) == encode(answer["identical"]))
        count = answer["differing_inputs"]
        witness = answer["first_counterexample"]
        need(positive(count, 0, 256) and same["outputs"] == (count == 0))
        if count:
            need(answer["status"] == "different" and set(witness) == {"input", "baseline", "candidate"}
                 and all(positive(n, 0, 255) for n in witness.values()) and witness["baseline"] != witness["candidate"])
            reason = "counterexample"
        else:
            need(answer["status"] == "equivalent" and witness is None)
            if any(row[k] > limit for k, limit in self.ceiling.items()):
                reason = "resource_limit"
            elif row[self.objective] >= self.best[self.objective]:
                reason = "no_improvement"
            elif monotonic_ns() >= self.deadline:
                reason = "decision_window_expired"
            else:
                self.best, self.index = row, self.attempts
                reason = "better"
        return dict(event="compared", number=self.attempts, candidate=row, decision=reason,
                    differing_inputs=count, first_counterexample=witness, candidate_minus_baseline=delta,
                    comparison_ns=elapsed, proposals_left=self.max_trials-self.attempts)

    def finish(self):
        end = monotonic_ns()
        expired = end >= self.deadline
        selected = self.base if expired else self.best
        return dict(event="finished", decision="keep_baseline" if selected is self.base else "recommend",
                    proposal_index=0 if expired else self.index, decision_window_expired=expired,
                    recommended_source_sha256=selected["source_sha256"], scope=SCOPE,
                    cost=dict(comparisons=self.attempts, verified_subjects=1+2*self.attempts,
                              core_inputs=256*(1+2*self.attempts), baseline_ns=self.initial_ns,
                              comparison_ns=self.comparison_ns, elapsed_including_agent_ns=end-self.started))


def send(data):
    sys.stdout.buffer.write(encode(data))
    sys.stdout.buffer.flush()


def run(seed):
    started = monotonic_ns()
    path = Path.cwd()/SERVER
    need(path.resolve(strict=True) == path and digest(path.read_bytes()) == PIN)
    command = [sys.executable, "-I", "-B", str(path), "--approve-compiler-selftest", "--seed", str(seed)]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          env=dict(PATH="/usr/bin:/bin", LC_ALL="C.UTF-8", TZ="UTC")) as server:
        client = Transport(server)
        try:
            guide = client.discover()
            send(dict(event="discovery", tools=TOOLS, service_sha256=PIN, scope=guide["scope"],
                      limits=guide["limits"], examples=guide["examples"], discovery_ns=monotonic_ns()-started))
            episode = None
            for _ in range(128):
                data = decode(sys.stdin.buffer.readline(FRAME+1))
                if data == {"op":"close"} and episode is None:
                    break
                if episode is None:
                    episode = Search(client, data)
                    send(episode.ready())
                elif data == {"op":"finish"}:
                    send(episode.finish())
                    episode = None
                else:
                    send(episode.propose(data))
            else:
                raise ValueError("session extent")
            out, err = server.communicate(timeout=15)
            need(server.returncode == 0 and not out and not err and digest(path.read_bytes()) == PIN)
        finally:
            if server.poll() is None:
                server.kill()
                server.communicate()
    send(dict(event="closed", mcp_requests=client.requests, mcp_notifications=1, compilers=COMPILERS,
              sent_bytes=client.sent, received_bytes=client.received, elapsed_including_agent_ns=monotonic_ns()-started))


def options():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--approve-compiler-selftest", required=True, action="store_true")
    parser.add_argument("--seed", type=Path, required=True)
    args = parser.parse_args()
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize)
    need(args.seed.is_absolute() and args.seed.resolve(strict=True) == args.seed)
    return args


if __name__ == "__main__":
    arguments = options()
    started = monotonic_ns()
    try:
        run(arguments.seed)
    except Exception:
        send(dict(event="HOLD", recommendation=None, adopted=False, partial_work_unknown=True,
                  elapsed_ns=monotonic_ns()-started))
        sys.exit(1)
