"""Execute generated native job-control policy transitions and refusals.

These controls call the actual native flat images and native JSON/canonical
companions. Explicit state-machine inputs are component fixtures, not public
RPCs, real terminal publications, or installed Worker qualification.
"""
from __future__ import annotations

import argparse
import ast
import ctypes
import hashlib
import json
import mmap
from pathlib import Path
import struct
import sys
import time


ROOT = Path(__file__).resolve().parents[1]


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


class State:
    def __init__(self, image_class, paths):
        self.memory = mmap.mmap(-1, 268435456)
        self.address = ctypes.addressof(ctypes.c_ubyte.from_buffer(self.memory))
        self.plan = ctypes.create_string_buffer(128)
        self.input = ctypes.create_string_buffer(b"x")
        self.images = {name: image_class(path.read_bytes(), digest(path.read_bytes()))
                       for name, path in paths.items()}

    def put(self, at, value):
        struct.pack_into("<Q", self.memory, at, value)

    def get(self, at):
        return struct.unpack_from("<Q", self.memory, at)[0]

    def write(self, at, raw):
        self.memory[at:at + len(raw)] = raw

    def bind(self, slot, at, raw):
        self.write(at, raw)
        self.put(slot, at)
        self.put(slot + 8, len(raw))

    def invoke(self, name):
        return self.images[name]._entry(self.input, 0, self.plan, 128, self.address, len(self.memory))

    def pure(self, name):
        source, size, target, capacity, work, workspace = struct.unpack_from("<6Q", self.plan)
        require(source + size <= len(self.memory) and target + capacity <= len(self.memory)
                and work + workspace <= len(self.memory), "native pure descriptor exceeded state")
        result = self.images[name]._entry(self.address + source, size, self.address + target,
                                         capacity, self.address + work, workspace)
        self.put(8, result)
        return result

    def response(self):
        require(self.get(16) == 0 and self.get(0) == 900, "native policy did not finish through its original writer")
        start, size = self.get(704), self.get(712)
        require(size <= 524288, "native response bound differs")
        return json.loads(self.memory[start:start + size])

    def close(self):
        self.images.clear()
        self.memory.close()


def qualify(components, bundle, output):
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    from tools import generate_hia_mcp_job_control_v1 as author
    from tools.generate_hia_mcp_job_bridge_common import C, SLOT
    paths = {name: components / ("mcp_jobs_v1_bridge_" + name + ".flat")
             for name in ("process", "registry", "result")}
    paths.update(json=bundle / "mcp_job_bridge_json.flat", canonical=bundle / "mcp_canonical.flat")
    construction_raw = (bundle / "qualification.json").read_bytes()
    construction = json.loads(construction_raw)
    require(construction["passed"] is True and construction["base_source"] == author.BASE_SOURCE,
            "selected component construction was not complete for this exact source base")
    source_rows = {}
    for name, path in paths.items():
        relative = ("examples/hia_bootstrap/mcp_jobs_v1_bridge_" + name + ".hepta" if name in ("process", "registry", "result")
                    else "examples/hia_bootstrap/" + ("mcp_job_bridge_json.hepta" if name == "json" else "mcp_canonical.hepta"))
        source_rows[relative] = construction["sources"][relative]
        require(digest(path.read_bytes()) == source_rows[relative]["image"]["sha256"]
                and digest((ROOT / relative).read_bytes()) == source_rows[relative]["source"]["sha256"],
                "selected native policy is not bound to its complete construction input")
    report = {"schema": "hepta.hia.job-control-native-policy-controls.v1", "passed": False,
              "scope": "actual native policy and JSON/canonical component transitions",
              "public_endpoint_executed": False, "real_job_terminated": False,
              "whole_cold_qualified": False, "cases": [],
              "construction_sha256": digest(construction_raw), "sources": source_rows,
              "images": {name: {"bytes": path.stat().st_size, "sha256": digest(path.read_bytes())}
                         for name, path in paths.items()}}
    operation = {"job_id": "owned-native-fixture", "host": "rog", "request_sha256": "a" * 64,
                 "report_artifact": None}
    server = json.dumps(operation, separators=(",", ":")).encode()
    canonical = json.dumps(operation, sort_keys=True, separators=(",", ":")).encode()

    def new(mode=2):
        state = State(NativeHiaJsonImage, paths)
        state.put(author.B_MODE, mode)
        state.bind(SLOT["operation"], C["CACHE"], server)
        state.bind(SLOT["job_id"], C["CACHE"] + 2048, operation["job_id"].encode())
        return state

    def record(name, result):
        report["cases"].append({"case": name, "passed": True, "result": result})
        print(json.dumps({"case": name, "passed": True}), flush=True)

    try:
        for mode in (1, 2):
            for label, raw, native, system, fresh, expected in (
                ("same-operation-different-original-key-order", canonical, 1, 0, 0, None),
                ("mismatched-operation-digest", canonical.replace(b"a" * 64, b"b" * 64), 1, 0, 0, 11),
                ("missing-operation-byte", canonical[:-1], 1, 0, 0, 11),
                ("new-publication-forbidden", canonical, 1, 0, 1, 10),
                ("legacy-system-transport-forbidden", canonical, 1, 1, 0, 12),
                ("native-roles-required", canonical, 0, 0, 0, 12),
            ):
                state = new(mode)
                try:
                    state.put(0, 1)
                    state.put(64, C["CACHE"] + 4096)
                    state.put(624, len(server))
                    state.write(C["CHILD_OUT"], server)
                    state.put(C["NATIVE_JOBS_CONFIGURED"], native)
                    state.put(C["SYSTEM_JOBCTL"], system)
                    state.put(1504, fresh)
                    state.bind(author.B_OPERATION, C["INITIAL"], raw)
                    action = state.invoke("process")
                    if expected in (None, 11):
                        require(action == 7 and state.get(0) == 801, "operation comparison did not use actual native canonicalization")
                        state.pure("canonical")
                        require(state.invoke("process") == 6, "operation comparison did not complete")
                    if expected is None:
                        require(state.get(16) == 3 and state.get(0) == 200 and state.get(1904) == 0,
                                "exact operation did not enter the original immutable-record recheck")
                        result = {"next_module": 3, "next_phase": 200}
                    else:
                        result = state.response()
                        codes = {10: "HIA_JOB_BINDING_NOT_FOUND", 11: "HIA_JOB_OPERATION_MISMATCH",
                                 12: "HIA_JOB_CONTROL_UNSUPPORTED_TRANSPORT"}
                        require(result["error"]["code"] == codes[expected], "identity refusal differs")
                    record(str(mode) + "/" + label, result)
                finally:
                    state.close()

        ack = {"job_id": operation["job_id"], "result": "term_sent", "atomic_identity": True,
               "supervisor_pid": 1234, "termination_confirmed": False, "reconcile_via": "process_status"}
        cases = [("term-sent-still-unconfirmed", ack, True),
                 ("stop-requested-still-unconfirmed", {**ack, "result": "stop_requested"}, True),
                 ("already-exited-still-needs-publication", {"job_id": operation["job_id"], "result": "already_exited"}, True)]
        for key, value, label in (
            ("atomic_identity", False, "non-atomic"), ("termination_confirmed", True, "ack-is-not-termination"),
            ("job_id", "unrelated", "other-job"), ("supervisor_pid", 1, "pid-one"),
            ("supervisor_pid", "1234", "pid-string"), ("supervisor_pid", 2.5, "pid-float"),
            ("reconcile_via", "guess", "unsupported-reconciliation"), ("result", "success", "invented-success"),
            ("extra", 0, "unknown-field"),
        ):
            cases.append((label, {**ack, key: value}, False))
        row = dict(ack)
        del row["atomic_identity"]
        cases.append(("missing-atomic-evidence", row, False))
        for label, value, passed in cases:
            raw = json.dumps(value, separators=(",", ":")).encode()
            state = new()
            try:
                state.put(0, 813)
                state.put(624, len(raw))
                state.write(C["CHILD_OUT"], raw)
                require(state.invoke("process") == 4 and state.get(0) == 814, "cancel ACK did not reach actual native JSON decoder")
                state.pure("json")
                require(state.invoke("process") == 6, "cancel ACK policy did not return its native result")
                result = state.response()
                if passed:
                    body = result["result"]
                    require(result["contract_version"] == author.CONTRACT and result["status"] == "completed"
                            and body["action"] == "cancel" and body["termination_confirmed"] is False
                            and body["terminal_publication_confirmed"] is False
                            and body["business_result_qualified"] is False
                            and body["native_cancel_ack"] == value,
                            "cancel acknowledgement was promoted to terminal or business qualification")
                else:
                    require(result["status"] == "rejected" and result["error"]["code"] == "HIA_JOB_CONTROL_OUTCOME_UNKNOWN"
                            and result["error"]["automatic_operation_retry"] is False, "unsafe native ACK was accepted or retried")
                record(label, result)
            finally:
                state.close()

        for label, wait, reason, error_bytes, output_bytes in (
            ("transport-nonzero-exit", 256, 0, 0, 2), ("transport-timeout", 0, 1, 0, 2),
            ("unexpected-stderr", 0, 0, 1, 2), ("empty-ack", 0, 0, 0, 0),
            ("oversize-ack", 0, 0, 0, 262145),
        ):
            state = new()
            try:
                for offset, value in ((0, 813), (600, wait), (608, reason), (616, error_bytes), (624, output_bytes)):
                    state.put(offset, value)
                require(state.invoke("process") == 6, "uncertain cancellation did not return through original writer")
                result = state.response()
                require(result["error"]["code"] == "HIA_JOB_CONTROL_OUTCOME_UNKNOWN"
                        and result["error"]["automatic_operation_retry"] is False, "uncertain cancellation was retried")
                record(label, result)
            finally:
                state.close()
        for mode in (1, 2):
            state = new(mode)
            try:
                state.put(0, 0)
                state.put(1904, 1)
                state.put(2312, 0)
                require(state.invoke("result") == 6, "missing publication witness did not finish explicitly")
                result = state.response()
                require(result["contract_version"] == author.CONTRACT
                        and result["error"]["code"] == "HIA_JOB_CONTROL_OUTCOME_UNKNOWN",
                        "unconfirmed receipt acquired terminal qualification")
                record(str(mode) + "/missing-publication-witness", result)
            finally:
                state.close()
        require((bundle / "qualification.json").read_bytes() == construction_raw, "construction receipt changed")
        for relative, row in source_rows.items():
            require(digest((ROOT / relative).read_bytes()) == row["source"]["sha256"], "source changed after actual execution")
        report["passed"] = True
        return report
    finally:
        (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


def audit_controls(bootstrap, output):
    from hepta.hia_agent_assembly import render_assembly
    from tools import generate_hia_mcp_job_control_v1 as author
    from tools.generate_hia_mcp_service import document
    from tools.qualify_hia_mcp_request_history_seed import HistorySeeds, native_call
    rows = []
    seeds = HistorySeeds(ROOT, bootstrap, output)
    try:
        cases = [("hia_describe", True), ("request_history", True), ("a" * 64, True),
                 ("a" * 65, False), ("hia_job_status_v1", True), ("hia_job_cancel_v1", True),
                 ("hia_job_status_v2", False), ("hia_job_cancel_v10", False),
                 ("hia_audit1", False), ("1", False), ("hia_job_status_V1", False)]
        for name in ("session", "records", "archive_query"):
            original = author.audit_component(name)
            function = next(node for node in ast.parse(original).body
                            if isinstance(node, ast.FunctionDef) and node.name == "valid_tool")
            guard = ast.get_source_segment(original, function)
            wrapper = '''def advance(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) > 128 or length(w) < 128:
        return 4294967293
    i = 0
    while i < length(s):
        store(w,i,byte(s,i))
        i = i + 1
    return choose(valid_tool(w,0,length(s)),1,0)

'''
            raw = render_assembly(document(wrapper + "\n" + guard, "job_control_v1_audit_guard_" + name)).encode()
            flat = seeds.compile(raw, "div-word")
            (output / (name + ".hepta")).write_bytes(raw)
            (output / (name + ".flat")).write_bytes(flat)
            for text, expected in cases:
                result, _ = native_call(flat, text.encode(), 8, workspace_bytes=128)
                require(result == int(expected), "native audit tool guard changed outside the two exact new names")
                rows.append({"role": name, "input": text, "accepted": expected, "passed": True,
                             "exact_guard_source_sha256": digest(guard.encode()), "image_sha256": digest(flat)})
        return rows
    finally:
        seeds.save()
        (output / "guard-controls.json").write_text(json.dumps({"scope": "actual native exact audit guard controls",
            "complete_audit_process_qualified": False, "cases": rows}, indent=2, sort_keys=True) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--components", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bootstrap", type=Path, required=True)
    args = parser.parse_args()
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode and not sys.flags.optimize,
            "native component observation requires Python -I -B")
    args.output.mkdir(mode=0o700)
    cache = args.output / "empty-import-cache"
    cache.mkdir(mode=0o700)
    sys.pycache_prefix = str(cache)
    sys.path.insert(0, str(ROOT))
    result = qualify(args.components, args.bundle, args.output)
    guards = audit_controls(args.bootstrap, args.output / "audit-guards")
    print(json.dumps({"passed": result["passed"], "cases": len(result["cases"]), "audit_guard_cases": len(guards)}), flush=True)


if __name__ == "__main__":
    main()
