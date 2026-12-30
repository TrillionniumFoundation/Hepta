# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Optional read-only comparison with real checked MCP proposals. Never run the proposals."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify import A64, PLANS, X64, digest, prove
import arm_read

CHECKER = "5da8f3ba469cc3e9d0cb2d29795a207b1e561a92cf830b2a98cc73e6fa92c955"


def need(value):
    if not value:
        raise AssertionError("unexpected checked MCP result")


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("--home", type=Path, required=True)
    p.add_argument("--arm64", type=Path, required=True)
    cfg, args = p.parse_known_args()
    home = cfg.home.resolve(strict=True)
    arm = cfg.arm64.resolve(strict=True)
    need(digest(arm.read_bytes()) == A64)
    sys.argv[1:] = args
    sys.path.insert(0, str(home))
    from plan import paths, compile_source
    env = paths()
    need(not env.replay and env.gate.identity() == CHECKER)
    from replay import tests
    from tools.hia_agent_native_transport import MCPStdio
    from flow_core import Flow
    from register_check import decode
    service = MCPStdio([sys.executable, "-IB", str(home / "server.py"), *args])
    streams = sha256()
    checks = Counter()
    seen = {}

    def rpc(name, job):
        msg = service.rpc("tools/call", dict(name=name, arguments=job))
        result = msg["structuredContent"]
        need(json.loads(msg["content"][0]["text"]) == result)
        if msg["isError"]:
            need(result == dict(status="rejected", reason="outside_contract_or_unverified", installed=False))
            raise ValueError("invalid request")
        need(result["status"] == "ok")
        return result

    def compare(job, result):
        flow = Flow(job["source"])
        words = [z.BitVec("x"+str(i), 64) for i in range(flow.arity)]
        target = flow.evaluate(words)
        need(result["executed"] is False and result["installed"] is False)
        need(result["native_validation"]["checker_sha256"] == CHECKER)
        for row in result["candidates"]:
            if row["status"] in ("invalid_plan", "wrong_interface"):
                need("native_check" not in row)
                continue
            plan = row["plan"]
            need(plan.startswith(f"HIAREG01 {flow.arity} {flow.symbol}\n"))
            old = compile_source(env.reg, plan)
            need(digest(old) == row["object_sha256"])
            need(env.gate.inspect(flow.arity, flow.symbol, old) == row["native_check"])
            obj = compile_source(arm, plan)
            actual, _ = arm_read.decode(obj, flow.symbol, words)
            ref, _ = decode(old, flow.symbol, words)
            prove(actual, ref)
            verdict = z.sat if row["status"] == "different" else z.unsat
            prove(actual, target, verdict)
            checks[str(verdict)] += 1
            streams.update(obj)
            if flow.symbol == "flow_saturate":
                seen[row["name"]] = plan

    def callback(job, _):
        result = rpc("hia_register_plan", job)
        try:
            compare(job, result)
        except ValueError as error:
            raise AssertionError("cross-check failed") from error
        return result

    try:
        names = [t["name"] for t in service.rpc("tools/list", {})["tools"]]
        need(names == ["hia_register_describe", "hia_register_plan"])
        manifest = rpc(names[0], {})
        need(manifest["register_checker"] == CHECKER and manifest["register_assembler"] == X64)
        report = tests(env, callback)
        need(report == json.loads((home / "observed.json").read_text()))
        need(seen == PLANS)
    finally:
        service.close()
    need(service.process.returncode == 0)
    summary = dict(rpc=service.counter, baseline_assembler=manifest["assembler"], jobs=report["jobs"],
                   invalid=report["invalid"], x64_checker=CHECKER, arm_assembler=A64,
                   equal_returns=sum(checks.values()), core_difference=dict(checks),
                   arm64_object_stream=streams.hexdigest(), matched_saturation_plans=sorted(seen))
    print(json.dumps(summary, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
