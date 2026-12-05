"""Exercise the current native bounded solver through its fixed effect boundary.

The controls execute the source-bound HIA solver and its five real HIA helpers.
Faults are explicit fixture injections at that boundary, not Python dependency
monkeypatches. This tool never claims historical report byte identity.
"""
from __future__ import annotations
import argparse
import ctypes as C
import fcntl
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import struct
import sys
import time

WORK = 768 << 20
BAD = 4294967293
ROLES = {1: "multiversion_proof_graph", 2: "native_scalar_proof_hash",
         3: "general_cnf", 4: "evaluate_reference_wire", 5: "scalar_reference"}
MODULES = ["bounded_unroll_solver", *ROLES.values()]
GUARD = bytes([0xA7]) * 4096

def require(value, message):
    if not value:
        raise AssertionError(message)

def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}

class Native:
    def __init__(self, construction, *, component=False):
        self.path = Path(construction).resolve()
        self.raw = self.path.read_bytes()
        self.build = json.loads(self.raw)
        require(self.build.get("passed") is True
                and self.build.get("original_native_limits_unchanged") is True,
                "completed native construction with unchanged limits required")
        if component:
            require(self.build.get("schema") == "hepta.proof-component-native-construction.status4.v1"
                    and self.build.get("component_native_construction") is True
                    and self.build.get("current_source_native_construction") is False
                    and self.build.get("qualified_release") is False
                    and self.build.get("source_after") == self.build.get("source"),
                    "explicit development component construction required")
            self.scope = "component_only_new_cold_and_original_twenty_pending"
        else:
            require(self.build.get("current_source_native_construction") is True,
                    "complete current native construction required")
            self.scope = "original_source_bound_product"
        rows = {Path(x["path"]).stem: x for x in self.build["modules"]}
        facade = self.build["products"]["hia-rank-public-proof.bin"]
        self.facade_path = Path(facade["path"])
        self.facade_raw = self.facade_path.read_bytes()
        require(pin(self.facade_raw) == {k: facade[k] for k in ("bytes", "sha256")},
                "physical public facade differs")
        leaf_tree = self.build["recursive_algorithm_trees"]["hia-rank-public-proof.bin"]
        require(leaf_tree["physical_byte_locations_verified"] is True
                and leaf_tree["complete_transport_prefix_verified"] is True
                and leaf_tree["recursive_algorithm_leaf_count"] == len(leaf_tree["leaves"]) == 53,
                "complete physical facade leaf construction required")
        self.facade_binding = {"path": str(self.facade_path), **pin(self.facade_raw),
                               "executed_module_bindings": {}}
        self.source_files = {}
        self.lib = C.CDLL(None)
        self.lib.mmap.argtypes = (C.c_void_p, C.c_size_t, C.c_int, C.c_int, C.c_int, C.c_long)
        self.lib.mmap.restype = C.c_void_p
        self.lib.munmap.argtypes = (C.c_void_p, C.c_size_t)
        self.lib.munmap.restype = C.c_int
        self.lib.mprotect.argtypes = (C.c_void_p, C.c_size_t, C.c_int)
        self.lib.mprotect.restype = C.c_int
        self.handles, self.functions, self.images = [], {}, {}
        for name in MODULES:
            row = rows[name]
            p = Path(row["image_path"])
            raw = p.read_bytes()
            require(pin(raw) == row["flat"] and row["two_compile_identical"] is True,
                    "native module construction differs: " + name)
            leaves = [x for x in leaf_tree["leaves"] if x["source_path"] == row["path"]]
            require(leaves, "executed module absent from facade: " + name)
            for leaf in leaves:
                at, size = leaf["physical_offset"], leaf["bytes"]
                require(0 <= at <= len(self.facade_raw) and at + size <= len(self.facade_raw)
                        and self.facade_raw[at:at+size] == raw
                        and pin(raw) == {k: leaf[k] for k in ("bytes", "sha256")},
                        "executed module is not actual facade leaf: " + name)
            self.facade_binding["executed_module_bindings"][name] = leaves
            if component:
                source = Path(self.build["source"]["root"]) / row["path"]
                require(pin(source.read_bytes()) == row["source"], "physical source changed: " + name)
                self.source_files[name] = {"path": str(source), **row["source"]}
            fd = os.memfd_create("bounded-fault-" + name, os.MFD_ALLOW_SEALING)
            require(os.write(fd, raw) == len(raw), "short image write")
            fcntl.fcntl(fd, fcntl.F_ADD_SEALS, 15)
            address = self.lib.mmap(None, len(raw), 5, 2, fd, 0)
            require(address not in (None, C.c_void_p(-1).value), "native map failed")
            self.handles.append((fd, address, len(raw)))
            self.functions[name] = C.CFUNCTYPE(C.c_uint32, *([C.c_void_p, C.c_uint64] * 3))(address)
            self.images[name] = {"path": str(p), **pin(raw), "source": row["source"],
                                 "source_path": row["path"], "two_compile_identical": True}

    def unchanged(self):
        require(self.path.read_bytes() == self.raw, "construction changed")
        require(self.facade_path.read_bytes() == self.facade_raw, "public facade changed")
        for row in self.images.values():
            require(pin(Path(row["path"]).read_bytes()) ==
                    {k: row[k] for k in ("bytes", "sha256")}, "native image changed")
        for row in self.source_files.values():
            require(pin(Path(row["path"]).read_bytes()) ==
                    {k: row[k] for k in ("bytes", "sha256")}, "physical source changed")

    def close(self):
        self.functions.clear()
        for fd, address, size in self.handles:
            require(self.lib.munmap(address, size) == 0, "native munmap failed")
            os.close(fd)
        self.handles.clear()

    def run(self, label, marker, *, fault=None, timeout=2000, expect_rejection=True):
        self.last_observation = None
        name = b"calculate"
        deadline = time.monotonic_ns() + timeout * 1_000_000
        frame = struct.pack("<8s7Q", b"HIABQ001", timeout, deadline, len(marker), len(name), 0, 0, 0) + name + marker
        inp = C.create_string_buffer(frame)
        output = C.create_string_buffer(4096 + 64)
        C.memset(C.addressof(output), 0xD3, len(output))
        oa = C.addressof(output) + 32
        work = mmap.mmap(-1, WORK + 8192)
        work[:4096] = GUARD
        work[-4096:] = GUARD
        wa = C.addressof(C.c_char.from_buffer(work, 4096))
        trace, fired = [], []
        def get(at):
            return struct.unpack_from("<Q", work, 4096 + at)[0]
        def put(at, value):
            struct.pack_into("<Q", work, 4096 + at, value)
        def owner_state():
            return {str(at): get(at) for at in (0, 8, 408, 472, 488, 600, 608, 624, 632, 648, 688)}
        def done_guards():
            require(work[:4096] == GUARD and work[-4096:] == GUARD, (label, "work canary"))
            require(output.raw[:32] == b"\xd3" * 32 and output.raw[-32:] == b"\xd3" * 32,
                    (label, "output canary"))
            require(inp.raw[:-1] == frame, (label, "borrowed input changed"))
        began = time.monotonic_ns()
        try:
            for count in range(50000):
                status = int(self.functions["bounded_unroll_solver"](C.addressof(inp), len(frame), oa, 4096, wa, WORK))
                phase = get(0)
                if status not in (1, 2):
                    require(status == 0 and phase == 99, (label, status, phase, trace[-10:]))
                    used = get(136)
                    require(128 <= used <= 4096, (label, used))
                    raw = C.string_at(oa, used)
                    words = struct.unpack("<8s15Q", raw[:128])
                    require(words[0] == b"HIABQR01", (label, "reply magic"))
                    done_guards()
                    self.last_observation = {"label": label, "status": words[1], "reason": words[2],
                        "elapsed_ns": time.monotonic_ns() - began, "request": pin(frame),
                        "request_hex": frame.hex(), "marker": pin(marker), "reply": pin(raw),
                        "reply_hex": raw.hex(), "trace": list(trace), "fault": fault,
                        "fired": list(fired), "all_buffer_guards_intact": True}
                    rejected = None
                    if fault:
                        require(len(fired) == 1, (label, "fault not fired", trace[-10:]))
                        rejected = (words[1] == 0 and words[2] == fault["reason"]
                                    and words[4] == 0 and words[7] == 0 and used == 128)
                        if expect_rejection:
                            require(rejected, (label, "fault authorized a conclusion", words))
                    return {"label": label, "passed": rejected is not False,
                            "fault_rejected": rejected, "diagnostic_only": not expect_rejection,
                            "status": words[1], "reason": words[2],
                            "elapsed_ns": time.monotonic_ns() - began, "request": pin(frame),
                            "request_hex": frame.hex(), "marker": pin(marker),
                            "reply": pin(raw), "reply_hex": raw.hex(), "owner_final": owner_state(),
                            "phase_counts": {str(p): sum(x["phase"] == p for x in trace)
                                             for p in sorted({x["phase"] for x in trace})},
                            "trace": trace, "fault": fault, "fired": fired,
                            "all_buffer_guards_intact": True}
                event = {"phase": phase, "kind": "clock" if status == 1 else "helper",
                         "owner_before_effect": owner_state()}
                if status == 1:
                    descriptor = struct.unpack("<8Q", C.string_at(oa, 64))
                    require(descriptor == (228, 4, 1, 736, 0, 0, 0, 0), (label, "clock effect", descriptor))
                    now = time.monotonic_ns()
                    put(736, now // 1_000_000_000)
                    put(744, now % 1_000_000_000)
                    result = 0
                else:
                    role, bank = get(128), get(16)
                    at, size, target, capacity, scratch, extent = [get(x) for x in (24, 32, 40, 48, 56, 64)]
                    require(role in ROLES and bank == 1 and at + size <= WORK
                            and target + capacity <= WORK and scratch + extent <= WORK,
                            (label, "helper bounds", role, bank, at, size, target, capacity, scratch, extent))
                    event.update(role=role, descriptor={"input": at, "input_bytes": size,
                                 "output": target, "output_capacity": capacity,
                                 "scratch": scratch, "scratch_bytes": extent})
                    if role == 3:
                        event["general_call"] = get(408)
                    native_invalid = (fault and not fired
                                      and fault["kind"] == "general_invalid_native_no_progress"
                                      and self.selected(fault, event))
                    if native_invalid:
                        require(role == 3 and get(648) == 3 and get(408) >= 2,
                                (label, "no preceding real in-progress state"))
                        request = C.string_at(wa + at, size)
                        require(request[:8] == b"HIAGCN01", "genuine helper request magic")
                        invalid = bytearray(request)
                        invalid[0] ^= 1
                        invalid_input = C.create_string_buffer(bytes(invalid))
                        prefix_before = C.string_at(wa + scratch, 4096)
                        owner_before = owner_state()
                        require((wa + scratch) % mmap.PAGESIZE == 0
                                and extent == 512 << 20
                                and target + capacity <= scratch,
                                "invalid-helper protection range")
                        require(self.lib.mprotect(wa + scratch, extent, 1) == 0,
                                "protect complete helper workspace read-only")
                        try:
                            result = int(self.functions[ROLES[role]](
                                C.addressof(invalid_input), size, wa + target, capacity, wa + scratch, extent))
                        finally:
                            require(self.lib.mprotect(wa + scratch, extent, 3) == 0,
                                    "restore owned helper workspace")
                        reply = C.string_at(wa + target, min(max(result, 0), 128))
                        require(result == 128 and reply[:8] == b"HIAGCR01"
                                and struct.unpack_from("<Q", reply, 8)[0] == 4,
                                (label, "real invalid reply", result, reply.hex()))
                        require(C.string_at(wa + scratch, 4096) == prefix_before
                                and owner_state() == owner_before
                                and C.string_at(wa + at, size) == request
                                and invalid_input.raw[:-1] == bytes(invalid),
                                (label, "invalid helper changed protected or borrowed state"))
                        fired.append({"observation": event.copy(), "kind": fault["kind"],
                                      "original_helper_request": pin(request),
                                      "original_helper_request_hex": request.hex(),
                                      "actual_helper_request": pin(bytes(invalid)),
                                      "actual_helper_request_hex": bytes(invalid).hex(),
                                      "actual_native_reply": pin(reply), "actual_native_reply_hex": reply.hex(),
                                      "before": owner_before, "after_helper": owner_state(),
                                      "protected_workspace_bytes": extent,
                                      "full_helper_workspace_writes_prevented": True,
                                      "workspace_prefix": pin(prefix_before),
                                      "zero_helper_progress": True,
                                      "original_request_unchanged": True})
                    else:
                        result = int(self.functions[ROLES[role]](wa + at, size, wa + target, capacity, wa + scratch, extent))
                    event.update(role=role, result=result)
                    if role == 3 and result >= 128 and result <= capacity:
                        event.update(general_status=get(target + 8), general_phase=get(target + 16),
                                     general_call=get(408), general_steps=get(target + 56),
                                     general_call_steps=get(target + 112),
                                     actual_reply_prefix_hex=C.string_at(wa + target, 128).hex())
                put(8, result)
                if fault and not fired and self.selected(fault, event):
                    before = {"result": result, "phase": phase, "owner": owner_state()}
                    if status == 2:
                        before["helper_reply_prefix_hex"] = C.string_at(wa + target, min(capacity, 128)).hex()
                    self.inject(fault, event, get, put, work, wa, result)
                    fired.append({"observation": event.copy(), "before": before,
                                  "after_result": get(8), "workspace_state_sha256":
                                  sha256(work[4096:4096+1536]).hexdigest(),
                                  "after_owner": owner_state(),
                                  "after_helper_reply_prefix_hex":
                                  C.string_at(wa + target, min(capacity, 128)).hex() if status == 2 else None})
                trace.append(event)
            raise AssertionError((label, "bounded continuation exhausted", trace[-10:]))
        finally:
            work.close()

    @staticmethod
    def selected(fault, event):
        return (event["phase"] == fault["phase"]
                and event.get("general_call", 1) >= fault.get("minimum_general_call", 1)
                and (not fault.get("terminal_general")
                     or event.get("general_status") in (1, 2)))

    @staticmethod
    def inject(fault, event, get, put, work, wa, result):
        kind = fault["kind"]
        if kind == "unavailable":
            put(8, BAD)
        elif kind == "clock_error":
            put(8, 1)
        elif kind == "clock_nsec":
            put(744, 1_000_000_000)
        elif kind == "clock_late":
            deadline = get(272)
            put(736, deadline // 1_000_000_000)
            put(744, deadline % 1_000_000_000)
        elif kind == "zero_result":
            put(8, 0)
        elif kind in ("hash_short", "hash_long"):
            put(8, 31 if kind == "hash_short" else 33)
        elif kind.startswith("graph_"):
            target = get(40)
            if kind == "graph_magic":
                put(target, 0)
            elif kind == "graph_mode":
                put(target + 8, 2)
            elif kind == "graph_argc":
                put(target + 16, 33)
            elif kind == "graph_returns":
                put(target + 24, 2)
            elif kind == "graph_return_type":
                put(target + 32 + 8 * get(target + 16), 2)
            else:
                raise AssertionError(kind)
        elif kind.startswith("general_"):
            target = get(40)
            if kind == "general_magic":
                put(target, 0)
            elif kind == "general_short":
                put(8, 127)
            elif kind == "general_large":
                put(8, 67108865)
            elif kind == "general_invalid":
                put(target + 8, 4)
            elif kind == "general_invalid_minimal":
                for at in range(0, 128, 8):
                    put(target + at, 0)
                put(target, int.from_bytes(b"HIAGCR01", "little"))
                put(target + 8, 4)
                put(8, 128)
            elif kind == "general_reserved":
                put(target + 120, 1)
            elif kind == "general_phase_zero":
                put(target + 16, 0)
            elif kind == "general_steps_delta":
                put(target + 56, get(target + 56) + 1)
            elif kind == "general_work":
                put(target + 32, (512 << 20) + 1)
            elif kind == "general_hash":
                work[4096 + target + 64] ^= 1
            elif kind == "general_unknown":
                put(target + 8, 0)
                put(target + 24, 2)
                put(target + 96, 0)
                put(target + 104, 0)
                put(8, 128)
            elif kind == "general_argc":
                put(target + 96, get(target + 96) + 1)
            elif kind == "general_model_bytes":
                put(target + 104, get(target + 104) + 1)
            elif kind == "general_formula_ready":
                put((256 << 20) + 1024, 2)
            elif kind == "general_formula_digest":
                work[4096 + (256 << 20) + 1056] ^= 1
            else:
                raise AssertionError(kind)
        elif kind.startswith("projector_"):
            target = get(40)
            if kind == "projector_magic":
                put(target, 0)
            elif kind == "projector_short":
                put(8, 63)
            elif kind == "projector_reserved":
                put(target + 40, 1)
            elif kind == "projector_extent":
                put(target + 24, get(target + 24) + 1)
            else:
                raise AssertionError(kind)
        elif kind.startswith("replay_"):
            target = get(40)
            if kind == "replay_magic":
                put(target, 0)
            elif kind == "replay_short":
                put(8, 31)
            elif kind == "replay_steps":
                put(target + 16, 2180)
            elif kind == "replay_normal_short":
                put(8, 32)
            elif kind == "replay_invalid_status":
                put(target + 8, 5)
            elif kind == "replay_disagrees":
                put(target + 32, 0)
            elif kind == "replay_trap":
                put(target + 8, 1)
                put(8, 32)
            else:
                raise AssertionError(kind)
        else:
            raise AssertionError(("unknown fault", kind))

def fault_matrix():
    rows = []
    def add(kind, phase, reason=14, terminal_general=False):
        rows.append({"kind": kind, "phase": phase, "reason": reason,
                     "terminal_general": terminal_general})
    for phase in (2, 4, 6, 8, 11):
        add("unavailable", phase)
        add("zero_result", phase)
    for phase in (1, 3, 5, 7, 9, 12):
        add("clock_error", phase)
        add("clock_nsec", phase)
        add("clock_late", phase, reason=12)
    for kind in ("graph_magic", "graph_mode", "graph_argc", "graph_returns", "graph_return_type"):
        add(kind, 2)
    for kind in ("hash_short", "hash_long"):
        add(kind, 4)
    for kind in ("general_magic", "general_short", "general_large", "general_invalid",
                 "general_reserved", "general_phase_zero", "general_steps_delta",
                 "general_work", "general_hash", "general_unknown", "general_argc",
                 "general_model_bytes", "general_formula_ready", "general_formula_digest"):
        add(kind, 6, reason=7 if kind == "general_unknown" else 14,
            terminal_general=kind in ("general_unknown", "general_argc", "general_model_bytes",
                                      "general_formula_ready", "general_formula_digest"))
    for kind in ("projector_magic", "projector_short", "projector_reserved", "projector_extent"):
        add(kind, 8)
    for kind in ("replay_magic", "replay_short", "replay_steps", "replay_normal_short",
                 "replay_invalid_status", "replay_disagrees", "replay_trap"):
        add(kind, 11, reason=8 if kind in ("replay_disagrees", "replay_trap") else 14)
    require(len(rows) == 60 and len({(r["kind"], r["phase"]) for r in rows}) == 60,
            "fault domain must contain sixty distinct controls")
    return rows

def oracle_markers(root):
    root = Path(root).resolve()
    sys.path.insert(0, str(root))
    import hepta.hia_cnf_native as cnf
    import hepta.hia_scalar_symbolic_native as symbolic
    os.environ.pop(cnf.SELECTOR, None)
    os.environ.pop(symbolic.SELECTOR, None)
    import hepta.hia_bounded_unroll as bu
    from tests.test_hia_bounded_unroll import counted
    cases = [("fixed_bound", counted(1), 1, 1),
             ("exceeded_bound", counted(2), 1, 2),
             ("dynamic_bound", counted(dynamic=True), 1, 2)]
    markers = {}
    for name, source, maximum, expected in cases:
        _, reference, _ = bu._unfold(source, "calculate", maximum)
        marker = bu._marker(reference, "calculate")
        raw = json.dumps(marker.as_dict(), separators=(",", ":"), ensure_ascii=True).encode()
        markers[name] = (raw, expected)
    return markers

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--construction", required=True, type=Path)
    parser.add_argument("--original-oracle", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--baseline-only", action="store_true")
    parser.add_argument("--component-construction", action="store_true",
                        help="Explicitly qualify development components; never a current release")
    parser.add_argument("--include-status4-controls", action="store_true",
                        help="Add invalid replies at every real general call and protected zero-progress controls")
    parser.add_argument("--regression-before", type=Path,
                        help="Original complete construction for observed old/new zero-progress comparison")
    args = parser.parse_args()
    require(not args.regression_before or args.include_status4_controls,
            "old/new regression requires explicit status4 controls")
    args.output.mkdir(parents=True, exist_ok=False)
    native = Native(args.construction, component=args.component_construction)
    report = {"schema": "hepta.hia.current-bounded-solver-faults.v2",
              "status": "running", "historical_report_identity_claimed": False,
              "original_60_case_source_recovered": False,
              "construction": {"path": str(native.path), **pin(native.raw)},
              "images": native.images, "physical_facade_binding": native.facade_binding,
              "physical_source_files": native.source_files,
              "scope": native.scope, "source": native.build["source"],
              "baselines": [], "cases": [], "status4_controls": [], "zero_progress_controls": [],
              "baseline_only": args.baseline_only, "whole_native_release": False,
              "qualified_release": False, "original_twenty_qualified": False}
    def save():
        raw = (json.dumps(report, indent=2) + "\n").encode()
        (args.output / "qualification.json").write_bytes(raw)
    save()
    try:
        markers = oracle_markers(args.original_oracle)
        for label, (marker, expected) in markers.items():
            row = native.run(label, marker)
            require(row["status"] == expected and row["reason"] == 0, row)
            report["baselines"].append(row)
            (args.output / (label + ".json")).write_bytes(marker)
            save()
            print(json.dumps({"baseline": label, "status": row["status"],
                              "phases": row["phase_counts"], "elapsed_ns": row["elapsed_ns"]}), flush=True)
        matrix = fault_matrix()
        report["fault_domain"] = matrix
        report["harness"] = {"path": str(Path(__file__).resolve()), **pin(Path(__file__).read_bytes())}
        report["original_oracle"] = {
            "path": str(args.original_oracle.resolve()),
            "bounded_policy": pin((args.original_oracle / "hepta/hia_bounded_unroll.py").read_bytes()),
            "original_tests": pin((args.original_oracle / "tests/test_hia_bounded_unroll.py").read_bytes()),
            "correspondence": ["test_absent_solver_and_invalid_timeout_never_admit",
                               "test_solver_unknown_never_falls_back_to_finite_samples"],
        }
        if not args.baseline_only:
            for index, fault in enumerate(matrix):
                label = "%02d-%s-phase%d" % (index, fault["kind"], fault["phase"])
                row = native.run(label, markers["dynamic_bound"][0], fault=fault)
                report["cases"].append(row)
                save()
                print(json.dumps({"case": label, "status": row["status"], "reason": row["reason"],
                                  "elapsed_ns": row["elapsed_ns"]}), flush=True)
            require(len(report["cases"]) == 60, "incomplete native fault domain")
            if args.include_status4_controls:
                counts = {row["label"]: row["phase_counts"]["6"] for row in report["baselines"]}
                for label, (marker, _) in markers.items():
                    for at in range(1, counts[label] + 1):
                        for kind in ("general_invalid", "general_invalid_minimal"):
                            fault = {"kind": kind, "phase": 6, "reason": 14,
                                     "minimum_general_call": at}
                            row = native.run("%s-call%d-%s" % (label, at, kind), marker, fault=fault)
                            require(row["phase_counts"]["6"] == at
                                    and (row["fired"][0]["after_result"] != 128
                                         or row["owner_final"]["648"] == 4),
                                    (label, at, "invalid reply was not rejected immediately"))
                            report["status4_controls"].append(row)
                            save()
                require(len(report["status4_controls"]) == 2 * sum(counts.values()),
                        "incomplete every-call invalid matrix")
                before = Native(args.regression_before) if args.regression_before else None
                try:
                    if before:
                        report["regression_before"] = {
                            "construction": {"path": str(before.path), **pin(before.raw)},
                            "physical_facade_binding": before.facade_binding,
                            "images": before.images, "scope": before.scope,
                            "observations_are_qualification": False}
                    for label, (marker, _) in markers.items():
                        for at in sorted({2, counts[label]}):
                            fault = {"kind": "general_invalid_native_no_progress", "phase": 6,
                                     "reason": 14, "minimum_general_call": at}
                            pair = {"label": "%s-no-progress-call%d" % (label, at),
                                    "marker": pin(marker), "fault": fault}
                            if before:
                                pair["before"] = before.run(pair["label"] + "-before", marker,
                                                            fault=fault, expect_rejection=False)
                                pair["defect_reproduced"] = pair["before"]["status"] in (1, 2)
                            pair["after"] = native.run(pair["label"] + "-after", marker, fault=fault)
                            require(pair["after"]["phase_counts"]["6"] == at
                                    and pair["after"]["owner_final"]["648"] == 4,
                                    (pair["label"], "zero-progress invalid reply continued"))
                            report["zero_progress_controls"].append(pair)
                            save()
                            print(json.dumps({"zero_progress": pair["label"],
                                              "before_status": pair.get("before", {}).get("status"),
                                              "after_status": pair["after"]["status"],
                                              "after_reason": pair["after"]["reason"]}), flush=True)
                    require(len(report["zero_progress_controls"]) == 6,
                            "incomplete early/late zero-progress controls")
                    if before:
                        before.unchanged()
                        require(any(x["defect_reproduced"] for x in report["zero_progress_controls"]),
                                "old/new controls did not reproduce the reported stale-status defect")
                finally:
                    if before:
                        before.close()
        native.unchanged()
        report["status"] = "baselines_passed_only" if args.baseline_only else "passed"
        report["actual_native_fault_cases"] = len(report["cases"])
        report["actual_every_call_invalid_cases"] = len(report["status4_controls"])
        report["actual_zero_progress_pairs"] = len(report["zero_progress_controls"])
        report["original_deadlines_unchanged"] = True
        report["faults_are_explicit_boundary_injections"] = True
        report["python_dependency_monkeypatches_used"] = False
        save()
    except BaseException as error:
        report["status"] = "failed"
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        report["failed_native_observation"] = native.last_observation
        save()
        raise
    finally:
        native.close()
    print(json.dumps({"status": report["status"], "report": str(args.output / "qualification.json"),
                      "fault_cases": len(report["cases"])}), flush=True)

if __name__ == "__main__":
    main()
