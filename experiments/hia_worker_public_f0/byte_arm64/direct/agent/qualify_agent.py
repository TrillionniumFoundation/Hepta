# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Exercise the actual stdio service with an explicitly approved compiler seed."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SERVER = HERE / "hia_a64_agent.py"
INIT = dict(protocolVersion="2025-06-18", clientInfo=dict(name="bounded-check", version="1"), capabilities={})
NO_LEAKS = ("target_executed", "target_emulated", "artifact_returned", "release_authority", "adopted")


def need(test):
    if not test:
        raise ValueError("incorrect agent qualification response")


def request(token, method, params):
    doc = dict(jsonrpc="2.0", method=method, params=params)
    if token is not None:
        doc["id"] = token
    return json.dumps(doc, separators=(",", ":")).encode() + b"\n"


def message(token, tool, **args):
    return request(token, "tools/call", dict(name=tool, arguments=args))


def body(reply, is_error=False):
    result = reply["result"]
    payload = result["structuredContent"]
    need(result["isError"] is is_error and len(result["content"]) == 1)
    need(json.loads(result["content"][0]["text"]) == payload)
    need(all(payload["scope"][k] is False for k in NO_LEAKS))
    return payload


def qualify(seed):
    # Two exchanges use one long-running server. The second batch only uses
    # examples and digests the client learned from the first batch.
    command = [sys.executable, "-I", "-B", str(SERVER), "--approve-compiler-selftest", "--seed", str(seed)]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE) as server:
        try:
            examples = request(1, "initialize", INIT) + request(None, "notifications/initialized", {})
            examples += request(2, "tools/list", {}) + message(3, "hia_a64_examples")
            server.stdin.write(examples)
            server.stdin.flush()
            first = [json.loads(server.stdout.readline(65536)) for _ in range(3)]
            need([r["id"] for r in first] == [1, 2, 3])
            need(first[0]["result"]["protocolVersion"] == INIT["protocolVersion"])
            names = [tool["name"] for tool in first[1]["result"]["tools"]]
            need(names == ["hia_a64_examples", "hia_a64_check", "hia_a64_compare"])
            guide = body(first[2])
            need(guide["compiler_enabled"] is True)
            baseline = guide["examples"]["baseline"]
            candidate = guide["examples"]["candidate"]
            graph = guide["examples"]["forward_call"]
            wrong = candidate.replace("  ret(y)", """  high:u8 = const() {"value":255}
  take:bool = compare.eq(x,high)
  answer:u8 = select(take,x,y)
  ret(answer)""")
            pin = sha256(baseline.encode()).hexdigest()
            compare = dict(baseline=baseline, expected_baseline_sha256=pin)
            calls = [
                message(4, names[1], source=baseline),
                message(5, names[2], candidate=candidate, **compare),
                message(6, names[2], candidate=wrong, **compare),
                message(7, names[1], source=graph),
                message(8, names[2], baseline=candidate, candidate=candidate
                        .replace("k:u8", "constant:u8").replace("x,k", "x,constant")),
                message(9, names[2], baseline=baseline, candidate=candidate, expected_baseline_sha256="0"*64),
                message(10, names[1], source=baseline.replace("ret(y)", "ret(undefined)")),
                message(11, names[1], source=candidate, execute=True),
                message(12, "hia_a64_run", source=candidate),
                message(13, names[1], source=graph.replace('"square"', '"transform"')),
                message(14, names[2], baseline=baseline, candidate=baseline),
            ]
            stdout, stderr = server.communicate(b"".join(calls), timeout=180)
        finally:
            if server.poll() is None:
                server.kill()
                server.wait()
    need(server.returncode == 0 and not stderr)
    answers = [json.loads(line) for line in stdout.splitlines()]
    need([r["id"] for r in answers] == list(range(4, 15)))
    base, better, different, branch, renamed = [body(r) for r in answers[:5]]
    need(base["status"] == branch["status"] == "verified")
    need(base["subject"]["source_sha256"] == pin and better["baseline"] == base["subject"])
    need(better["status"] == "equivalent" and better["differing_inputs"] == 0)
    need(better["inputs_compared"] == different["inputs_compared"] == 256)
    need(better["first_counterexample"] is None and better["candidate_minus_baseline"] ==
         {"elf_bytes": -28, "function_words": -7, "stack_bound_bytes": 0})
    need(better["identical"] == dict(source=False, core=False, wire=False, elf=False, outputs=True))
    expected = bytes((x + 41) % 256 for x in range(256))
    need(base["subject"]["outputs_sha256"] == sha256(expected).hexdigest())
    squares = bytes(max(x, (x*x) % 256) for x in range(256))
    need(branch["subject"]["outputs_sha256"] == sha256(squares).hexdigest())
    need(different["status"] == "different" and different["differing_inputs"] == 1)
    need(different["first_counterexample"] == dict(input=255, baseline=40, candidate=255))
    need(renamed["identical"] == dict(source=False, core=False, wire=True, elf=True, outputs=True))
    need(body(answers[5], True)["reason"] == "stale_baseline")
    need(body(answers[6], True)["reason"] == body(answers[9], True)["reason"] == "source_outside_profile")
    need(answers[7]["error"]["code"] == answers[8]["error"]["code"] == -32602)
    need(all(body(answers[10])["identical"].values()))
    return dict(schema="hia.direct.a64-agent-qualification.v1", tools=names,
                service_sha256=sha256(SERVER.read_bytes()).hexdigest(), protocol=INIT["protocolVersion"],
                compilers=better["compilers"], scope=better["scope"], check=base["subject"],
                candidate=better["candidate"], delta=better["candidate_minus_baseline"],
                domain_compared=256, equal_after_rename=renamed["identical"], graph=branch["subject"],
                inequivalent=different["candidate"], first_counterexample=different["first_counterexample"],
                differing_inputs=different["differing_inputs"],
                refused=["stale_baseline", "undefined_value", "execute_option", "run_tool", "self_call"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--approve-compiler-selftest", action="store_true", required=True)
    parser.add_argument("--seed", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(qualify(args.seed), sort_keys=True, indent=2))
