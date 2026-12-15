"""Run an isolated Rust MCP and Python Worker acceptance and recovery exercise.

Usage: python -B -m tools.hia_pair_qualify BUNDLE --sha256 PIN --server SERVER
       --output REPORT [--prior BUNDLE --prior-sha256 PIN]
Requires jsonschema for the independent client checks. No live slot is used.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile

from hepta.hia_agent_contract import catalog
from tools.hia_agent_native_qualification import (
    Session, ToolClient, add_program, exhaustive_u8_workload, scripted_loop,
)
from tools.hia_agent_native_transport import MCPStdio
from tools.hia_pair_release import activate, check, digest, require
from tools.hia_pair_start import command


@contextmanager
def endpoint(argv, work):
    m = MCPStdio(argv, cwd=work, env={"PATH": os.defpath, "LC_ALL": "C.UTF-8"}, timeout=130)
    try:
        require(m.list_tools() == catalog()[0]["tools"], "MCP tool definitions differ")
        def call(tool, args):
            try:
                return m.call(tool, args)
            except Exception as exc:
                raise RuntimeError(f"unconfirmed response for {tool}") from exc
        yield ToolClient(call)
    finally:
        m.close()


def summarize(client):
    return {"calls": dict(Counter(r["tool"] for r in client.records)),
            "status": dict(Counter(r["response"]["status"] for r in client.records))}


def observe(client, saved, test, key):
    row = saved[0]
    replay = client.result("hia_slot_status", row["arguments"])
    require(replay == row["response"]["result"], "restart changed a retained response")
    fresh = {**row["arguments"], "request_key": key}
    restored = client.result("hia_slot_status", fresh)
    require(restored["current"] == test["rollback"]["current"]
            and restored["active_artifact_sha256"] == test["baseline_build"]["native_artifact"]["sha256"],
            "fresh observation differs from rollback")
    refusal = client.call("hia_slot_status", {**fresh, "target_slot": "other"},
                          expected_status="rejected")
    require(refusal["error"]["code"] == "E_HIA_REQUEST_CONFLICT", "changed request reused")
    return {"retained": replay["current"], "fresh": restored["current"],
            "same_key_different_body": refusal["error"]["code"]}


def qualify(bundle, pin, server, work, prior=None, prior_pin=None):
    check(bundle, pin)
    root = work / "install"
    state = activate(bundle, root, pin, {"release": None, "generation": 0})
    report = {"schema": "hepta.hia.pair-qualification.v1", "pin": pin, "tools": 12,
              "server_sha256": digest(server), "catalog_sha256": catalog()[1]}
    def rust(which, selected=pin):
        return [str(server), "--root", str(root), "--sha256", selected, "--profile", which]
    def reject(old):
        result = subprocess.run(rust("direct", old), input=b"", cwd=work, capture_output=True,
                                timeout=15, env={"PATH": os.defpath, "LC_ALL": "C.UTF-8"})
        require(result.returncode != 0 and b"selection mismatch" in result.stderr,
                "obsolete release pin was not explicitly rejected")
    reject("0" * 64)
    report["unselected_pin_refused"] = True
    with endpoint(rust("direct"), work) as client:
        test = scripted_loop(Session(client, prefix="pair-direct"), target_slot="isolated")
        report["direct"] = summarize(client)
        require(set(report["direct"]["calls"]) == set(client.tools), "tool coverage incomplete")
        saved = [r for r in client.records if r["tool"] == "hia_slot_status"]
        report["slot"] = [r["current"] for r in test["slot_status"]]
        if prior is not None:
            require(prior_pin != pin, "prior release must be distinct")
            before = state
            state = activate(prior, root, prior_pin, before)
            reject(pin)
            with endpoint(rust("direct", prior_pin), work) as old:
                Session(old, prefix="prior")
            # The already-connected process must stay pinned to its original state.
            report["open_across_switch"] = observe(client, saved, test, "session-survives-switch")
            try:
                activate(bundle, root, pin, before)
            except ValueError as exc:
                require("stale" in str(exc), "unexpected switch failure")
            else:
                raise AssertionError("stale release selection accepted")
            state = activate(bundle, root, pin, state)
            reject(prior_pin)
            report["switch"] = {"prior": prior_pin, "final_generation": state["generation"],
                                "stale_refused": True}
    for name, argv in [("rust", rust("direct")), ("python", command(root, pin, "direct"))]:
        with endpoint(argv, work) as client:
            report[name + "_restart"] = observe(client, saved, test, name + "-probe")
    with endpoint(rust("selfhost"), work) as client:
        session = Session(client, prefix="pair-selfhost")
        session.freeze(exhaustive_u8_workload())
        program = add_program()
        program.update(schema="hepta.hia.program.v8", exports=["transform"])
        candidate = session.import_program(program)
        receipt = session.verify(candidate)["verification_receipt"]
        emitted = session.emit(candidate, receipts=[receipt], kind="object")
        obj = session.read(emitted["native_artifact"])
        require(obj.startswith(b"\x7fELF") and emitted["codegen_backend"] == "hia-selfhost"
                and emitted["linker_used"] is False, "unexpected codegen route")
        enc = session.encoding(candidate, emitted)["checks"]
        require(enc and all(r["status"] == "proved" for r in enc), "encoding check failed")
        report["selfhost"] = {**summarize(client), "object_sha256": sha256(obj).hexdigest(),
                              "backend": emitted["codegen_backend"], "encoding_checked": True}
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle", type=Path)
    p.add_argument("--sha256", required=True)
    p.add_argument("--server", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--prior", type=Path)
    p.add_argument("--prior-sha256")
    a = p.parse_args()
    require(bool(a.prior) == bool(a.prior_sha256), "supply both prior options")
    with tempfile.TemporaryDirectory(prefix="hia-rust-mcp-") as t:
        record = qualify(a.bundle.absolute(), a.sha256, a.server.absolute(), Path(t),
                         a.prior.absolute() if a.prior else None, a.prior_sha256)
    with a.output.open("x") as f:
        json.dump(record, f, indent=2)
        f.write("\n")
    print(json.dumps(record))
