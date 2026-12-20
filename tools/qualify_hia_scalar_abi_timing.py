#!/usr/bin/env python3
"""Measure the same checked HIA live mapping inside a common C timing loop.

This is a separate finite u8 experiment. It does not replace historical runs,
select a product backend, measure Agent/NDU benefit or claim general speedup.
Importing this module never imports a compiler, solver or native loader.
"""
from __future__ import annotations

import argparse
from contextlib import ExitStack, contextmanager
import ctypes
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import platform
import shutil
import statistics
import sys
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "benchmarks/hia_scalar_abi_timing"
SCHEMA = "hepta.hia.scalar-abi-timing.v1"
MAX_FILE_BYTES = 8 * 1024 * 1024
CPP_SOURCE = '''#include <cstdint>
extern "C" std::uint8_t affine(std::uint8_t x) {
    return static_cast<std::uint8_t>(3u * static_cast<unsigned>(x) + 1u);
}
'''
RUST_SOURCE = '''#[no_mangle]
pub extern "C" fn affine(x: u8) -> u8 { x.wrapping_mul(3).wrapping_add(1) }
'''
ARM_KINDS = {
    "hia_add_canonical": "add", "hia_mul_canonical": "mul",
    "hia_mul_explicit_v3": "v3", "hia_mul_explicit_v4": "v4",
    "hia_leaf_v1": "leaf1", "hia_leaf_v2": "leaf2",
    "rust_o3_lto": "rust", "cpp_gcc_o3_lto": "cpp",
}


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_SCALAR_TIMING: " + message)


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def read_bytes(path):
    with Path(path).open("rb") as stream:
        value = stream.read(MAX_FILE_BYTES + 1)
    require(len(value) <= MAX_FILE_BYTES, "input exceeds the existing 8 MiB artifact bound")
    return value


def digest_bytes(value):
    return sha256(value).hexdigest()


def file_hash(path):
    return digest_bytes(read_bytes(path))


def save(path, value):
    with Path(path).open("xb") as stream:
        stream.write(wire(value) + b"\n")
        stream.flush()
        os.fsync(stream.fileno())


def failure(error):
    return {"type": type(error).__name__, "message": str(error)}


def protocol():
    result = json.loads((ASSETS / "PROTOCOL.json").read_bytes())
    require(result["schema"] == SCHEMA.replace("timing.v1", "timing-protocol.v1")
            and result["arms"] == list(ARM_KINDS), "registered arm inventory differs")
    require(result["warmup_initial"] == 17, "C loop warmup contract differs")
    for key, low, high in (("rounds", 1, 128), ("iterations", 1, 100000000),
                           ("warmup_iterations", 0, 10000000)):
        require(type(result[key]) is int and low <= result[key] <= high, "invalid " + key)
    return result


def schedule(configuration):
    rows, arms = [], configuration["arms"]
    for trial in range(configuration["rounds"]):
        offset = trial % len(arms)
        ordered = arms[offset:] + arms[:offset]
        if trial % 2:
            ordered = ordered[::-1]
        for position, arm in enumerate(ordered):
            rows.append({"index": len(rows), "round": trial, "position": position, "arm": arm,
                         "calls": configuration["iterations"],
                         "warmup_calls": configuration["warmup_iterations"],
                         "initial": (trial * 7 + 5) & 255})
    return rows


def expected_result(initial, calls):
    # The registered affine permutation returns every u8 input after 256
    # applications. Source tests independently check that finite identity.
    value = initial
    for _ in range(calls % 256):
        value = (3 * value + 1) & 255
    return value


def core_document(kind):
    require(kind in set(ARM_KINDS.values()) - {"rust", "cpp"}, "unknown HIA source form")
    def item(name):
        return {"name": name, "type": "u8"}

    def operation(op, args, name, **attrs):
        return {"op": op, "args": args, "out": [item(name)], "attrs": attrs}

    if kind == "add":
        ops = [operation("int.add.wrap", ["x", "x"], "twice"),
               operation("int.add.wrap", ["twice", "x"], "triple"),
               operation("const", [], "one", value=1),
               operation("int.add.wrap", ["triple", "one"], "answer")]
    else:
        ops = [operation("const", [], "factor", value=3),
               operation("int.mul.wrap", ["x", "factor"], "product"),
               operation("const", [], "one", value=1),
               operation("int.add.wrap", ["product", "one"], "answer")]
    return {"schema": "hepta.hia.program.v1", "module": "scalar_abi_timing",
            "functions": [{"name": "affine", "params": [item("x")], "returns": ["u8"],
                           "effects": [], "entry": "entry", "blocks": [
                {"id": "entry", "params": [item("x")], "ops": ops,
                 "term": {"op": "ret", "values": ["answer"]}},
            ]}]}


def plan_for(kind, checked, api):
    if kind in {"add", "mul"}:
        return None
    if kind in {"v3", "v4"}:
        assignments = ({"x": "r12", "factor": "r13", "product": "r14", "one": "r12", "answer": "r13"}
                       if kind == "v3" else
                       {"x": "r8", "factor": "r9", "product": "rbx", "one": "r8", "answer": "r9"})
        return {"schema": getattr(api.plans, "MACHINE_" + kind.upper()), "core_sha256": checked.sha256,
                "block_order": {}, "function_order": ["affine"],
                "scratch_registers": {"r10": "r11", "r11": "r10"},
                "instruction_selection": {"move_immediate": "mov32_if_exact", "alu_immediate": "imm8_if_exact",
                                          "scalar_select": "branch"},
                "function_alignment": 1, "value_registers": {"affine": assignments}}
    require(kind in {"leaf1", "leaf2"}, "unknown HIA plan")
    value = {"schema": api.leaf.PLAN_SCHEMA if kind == "leaf1" else api.leaf.PLAN_SCHEMA_V2,
             "profile": api.leaf.PROFILE if kind == "leaf1" else api.leaf.PROFILE_V2,
             "core_sha256": checked.sha256,
             "value_registers": {"x": "r8", "factor": "r9", "product": "rdx", "one": "r8", "answer": "r9"}}
    if kind == "leaf2":
        value.update(constant_forms={"factor": "materialize64", "one": "embedded_only"},
                     operation_forms={"product": "register", "answer": "rhs_simm8"})
    return value


def product_api(source_root):
    root = Path(source_root).resolve(strict=True)
    require((root / "hepta/hia_safe_core.py").is_file(), "an explicit Hepta source export is required")
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    # The supplied export is read-only evidence, including when this tool is
    # staged outside that export before a reviewable copy-in.
    sys.dont_write_bytecode = True
    names = {"program": "hia_program", "native": "hia_program_native", "plans": "hia_machine_plan",
             "leaf": "hia_scalar_leaf", "safe": "hia_safe_core", "loaded": "hia_safe_core_loaded",
             "leaf_elf": "hia_safe_core_leaf_elf", "pinning": "hia_native_differential",
             "mapping": "native_mapping_identity", "capture": "clang_capture", "tools": "native_tool_identity"}
    result = SimpleNamespace(**{key: importlib.import_module("hepta." + name) for key, name in names.items()})
    for name, module in tuple(sys.modules.items()):
        if name == "hepta" or name.startswith("hepta."):
            location = getattr(module, "__file__", None)
            require(location is not None and Path(location).resolve().is_relative_to(root / "hepta"),
                    "mixed imported Hepta source: " + name)
    return result


def source_identity(root):
    root = Path(root)
    return {path.name: file_hash(path) for path in sorted((root / "hepta").glob("*.py"))}


def asset_identity():
    return {name: file_hash(ASSETS / name) for name in ("PROTOCOL.json", "driver.c")}


def require_host():
    require(sys.platform == "linux" and platform.machine().lower() in {"x86_64", "amd64"}
            and sys.byteorder == "little" and ctypes.sizeof(ctypes.c_void_p) == 8,
            "this experiment requires Linux x86-64 LP64")
    require(not any(key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST") and value
                    for key, value in os.environ.items()), "explicit hosted experiment cannot inherit native helper selections")


def command(api, argv, directory, name, timeout, deadline):
    started = time.monotonic_ns()
    record = {"argv": argv, "status": "failed", "returncode": None}
    try:
        result = api.capture.run_bounded(argv, timeout=min(timeout, max(0.001, deadline - time.monotonic())),
                                        stdout_limit=1048576, stderr_limit=1048576, _deadline=deadline)
        record.update(returncode=result.returncode, stdout=result.stdout, stderr=result.stderr)
        require(result.returncode == 0, "command failed: " + name)
        record["status"] = "completed"
        return record
    except Exception as error:
        record["error"] = failure(error)
        captured = getattr(error, "capture", None)
        if captured is not None:
            record.update(returncode=captured.returncode,
                          stdout=captured.stdout.decode("utf-8", errors="replace"),
                          stderr=captured.stderr.decode("utf-8", errors="replace"),
                          stdout_total_bytes=captured.stdout_total_bytes,
                          stderr_total_bytes=captured.stderr_total_bytes)
        raise
    finally:
        record["wall_ns"] = time.monotonic_ns() - started
        save(directory / (name + ".command.json"), record)


def build_arm(name, api, output, configuration, tools, deadline):
    folder = output / "arms" / name
    folder.mkdir()
    kind, log = ARM_KINDS[name], []
    started = time.monotonic_ns()
    record = {"arm": name, "kind": kind, "status": "failed"}

    def remaining():
        value = min(configuration["build_timeout_seconds"], deadline - time.monotonic())
        require(value > 0, "total preparation deadline exhausted")
        return value

    try:
        checked = api.program.verify_program(core_document(kind))
        plan = plan_for(kind, checked, api)
        save(folder / "core.json", checked.as_dict())
        save(folder / "plan.json", plan)
        if kind.startswith("leaf"):
            image = api.leaf.emit_scalar_leaf(checked, machine_plan=plan)
            receipt = api.leaf.build_verified_scalar_leaf(checked, folder / "final.so", machine_plan=plan,
                linker=tools["linker"]["path"], command_log=log,
                timeout_ms=configuration["proof_timeout_ms"], timeout_seconds=remaining(),
                query_directory=folder / "build-queries")
            proof_options = {"artifact_layout": api.leaf_elf.LEAF_LAYOUT,
                             "scalar_instruction_profile": image.scalar_instruction_profile}
        else:
            image = api.native.emit_program_machine(checked, machine_plan=plan)
            receipt = api.native.compile_program_machine(image, program=checked, output=folder / "final.so",
                kind="shared", linker=tools["linker"]["path"], machine_plan=plan, command_log=log,
                timeout_seconds=remaining())
            proof_options = {}
        (folder / "object.o").write_bytes(image.object_bytes)
        save(folder / "build-receipt.json", receipt)
        record.update(status="built", core_sha256=checked.sha256, object_sha256=file_hash(folder / "object.o"),
                      artifact_sha256=file_hash(folder / "final.so"), proof_options=proof_options,
                      machine_text_bytes=len(image.text_bytes))
        return record
    except Exception as error:
        record["error"] = failure(error)
        raise
    finally:
        record["wall_ns"] = time.monotonic_ns() - started
        record["commands"] = log
        save(folder / "BUILD.json", record)


class Timing(ctypes.Structure):
    _fields_ = [(name, ctypes.c_uint64) for name in
                ("calls", "warmup_calls", "elapsed_ns", "result", "warmup_result", "entry_address")]


@contextmanager
def loaded_library(api, path, expected_hash, symbol):
    original, _, descriptor = api.pinning._pin_native_artifact(path)
    library = function = None
    try:
        require(digest_bytes(original) == expected_hash, "sealed artifact differs from its registered build")
        library = ctypes.CDLL("/proc/self/fd/" + str(descriptor), mode=os.RTLD_NOW | os.RTLD_LOCAL)
        function = getattr(library, symbol)
        api.mapping.verify_loaded_symbols(descriptor, {symbol: function})
        yield original, descriptor, function
    finally:
        function = None
        try:
            if library is not None:
                import _ctypes
                if symbol in vars(library):
                    delattr(library, symbol)
                _ctypes.dlclose(library._handle)
        finally:
            os.close(descriptor)


def proof_complete(validation, api):
    expected = tuple((name, outcome, outcome) for name, outcome in api.safe.ARTIFACT_OBLIGATIONS)
    actual = tuple((row.get("name"), row.get("result"), row.get("expected"))
                   for row in validation.get("obligations", []))
    require(validation.get("ok") is True and validation.get("complete") is True
            and validation.get("status") == "smt_validated" and actual == expected,
            "complete fresh supplied-byte model validation is required")


def prepare_loaded_arm(api, stack, output, arm, configuration, checkpoint):
    """Freshly prove before loading, then retain the same handle for the schedule."""
    name, kind = arm["arm"], arm["kind"]
    folder, started = output / "arms" / name, time.monotonic_ns()
    event = {"arm": name, "status": "failed", "fresh_proof_requested": False,
             "fresh_proof_validated": False}
    try:
        final_bytes = read_bytes(folder / "final.so")
        require(digest_bytes(final_bytes) == arm["artifact_sha256"], "prepared final bytes differ")
        validation, object_bytes = None, None
        if kind not in {"rust", "cpp"}:
            core = json.loads(read_bytes(folder / "core.json"))
            object_bytes = read_bytes(folder / "object.o")
            require(digest_bytes(object_bytes) == arm["object_sha256"], "prepared object bytes differ")
            begun = time.monotonic_ns()
            event["fresh_proof_requested"] = True
            try:
                validation = api.safe.validate_safe_core_artifact(core, object_bytes, final_bytes,
                    timeout_ms=configuration["proof_timeout_ms"], query_directory=checkpoint / (name + ".queries"),
                    **arm["proof_options"])
                save(checkpoint / (name + ".proof.json"), validation)
                event["proof_sha256"] = file_hash(checkpoint / (name + ".proof.json"))
                proof_complete(validation, api)
                event["fresh_proof_validated"] = True
            finally:
                event["proof_wall_ns"] = time.monotonic_ns() - begun
        original, descriptor, function = stack.enter_context(
            loaded_library(api, folder / "final.so", arm["artifact_sha256"], "affine"))
        require(original == final_bytes, "loaded original differs from freshly checked bytes")
        function.argtypes = [ctypes.c_uint64 if validation is not None else ctypes.c_uint8]
        function.restype = ctypes.c_uint64 if validation is not None else ctypes.c_uint8

        def bind():
            if validation is None:
                return {"scope": "sealed_file_and_entry_mapping_only",
                        "artifact_sha256": arm["artifact_sha256"],
                        "mapping": api.mapping.verify_loaded_symbols(descriptor, {"affine": function}),
                        "semantic_proof_performed": False, "complete_live_segment_observed": False}
            bound = api.loaded.bind_loaded_safe_core_artifact(object_bytes, final_bytes, "affine", descriptor,
                function, artifact_layout=arm["proof_options"].get("artifact_layout"))
            require(bound["image_binding"] == validation["image_binding"],
                    "fresh semantic subject differs from the actual loaded image")
            return bound

        event["before_correctness"] = bind()
        highs = (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00) if validation is not None else (0,)
        for high in highs:
            for low in range(256):
                require(function(high | low) == (3 * low + 1) & 255, "complete u8 correctness check failed")
        event["after_correctness"] = bind()
        require(event["before_correctness"] == event["after_correctness"], "mapping changed during correctness checks")
        address = ctypes.cast(function, ctypes.c_void_p).value
        event.update(status="prepared", correctness_cases=256 * len(highs), function_address=address,
                     binding_scope="fresh_model_and_complete_live_segment" if validation is not None else
                                   "sealed_file_entry_mapping_and_finite_output_checks")
        return {"arm": name, "function": function, "address": address, "bind": bind}
    except Exception as error:
        event["error"] = failure(error)
        raise
    finally:
        event["wall_ns"] = time.monotonic_ns() - started
        save(checkpoint / (name + ".preparation.json"), event)


def observe_sample(planned, entry_address, bind, invoke, *, clock=time.monotonic_ns):
    """One transaction; both binding observations surround this exact pointer call."""
    started, row = clock(), {**planned, "status": "failed", "timing_call_requested": False,
                            "timing_result_observed": False,
                            "entry_address": entry_address, "pre_binding": None, "post_binding": None}
    try:
        row["pre_binding"] = bind()
        row["timing_call_requested"] = True
        observed = invoke(entry_address, planned["warmup_calls"], planned["calls"], planned["initial"])
        row["timing_result_observed"] = True
        row["measurement"] = observed
        check_measurement(planned, entry_address, observed)
        row["status"] = "observed"
    except Exception as error:
        row["error"] = failure(error)
    finally:
        try:
            row["post_binding"] = bind()
            require(row["pre_binding"] is not None and row["post_binding"] == row["pre_binding"],
                    "before/after binding differs")
        except Exception as error:
            row["status"] = "failed"
            row["post_binding_error"] = failure(error)
        row["sample_wall_ns"] = clock() - started
    return row


def check_measurement(planned, entry_address, observed):
    require(type(entry_address) is int and 0 < entry_address < 1 << 64, "invalid function address observation")
    require(type(observed) is dict and all(type(observed.get(key)) is int and 0 <= observed[key] < 1 << 64
                                         for key, _ in Timing._fields_),
            "C loop must return every exact unsigned integer field")
    require(observed["entry_address"] == entry_address and observed["calls"] == planned["calls"]
            and observed["warmup_calls"] == planned["warmup_calls"], "C loop pointer or invocation differs")
    require(observed["elapsed_ns"] > 0 and observed["result"] == expected_result(planned["initial"], planned["calls"])
            and observed["warmup_result"] == expected_result(17, planned["warmup_calls"]),
            "C loop timing or dependent result differs")


def collect_samples(planned, checkpoint):
    """Preserve the entire registered denominator, including absent child rows."""
    rows = []
    for item in planned:
        path = Path(checkpoint) / ("sample-" + str(item["index"]).zfill(4) + ".json")
        if not path.exists():
            rows.append({**item, "status": "not_run", "reason": "no completed sample record"})
            continue
        try:
            row = json.loads(read_bytes(path))
            require(type(row) is dict and all(type(row.get(key)) is type(value) and row[key] == value
                                             for key, value in item.items()), "sample differs from frozen schedule")
            require(row.get("status") in {"observed", "failed"}, "unknown sample terminal status")
            if row["status"] == "observed":
                check_measurement(item, row.get("entry_address"), row.get("measurement"))
                require(row.get("timing_call_requested") is True and row.get("timing_result_observed") is True
                        and type(row.get("pre_binding")) is dict
                        and row["pre_binding"] and row.get("post_binding") == row["pre_binding"],
                        "observed sample lacks complete matching bindings")
            rows.append(row)
        except Exception as error:
            rows.append({**item, "status": "invalid_record", "error": failure(error)})
    return rows


def summarize(rows, configuration):
    planned = schedule(configuration)
    complete = len(rows) == len(planned) and all(type(row) is dict and row.get("status") == "observed" and
        all(type(row.get(key)) is type(value) and row[key] == value for key, value in expected.items())
        for row, expected in zip(rows, planned))
    if complete:
        try:
            for row, item in zip(rows, planned):
                check_measurement(item, row.get("entry_address"), row.get("measurement"))
                require(row.get("timing_call_requested") is True and row.get("timing_result_observed") is True
                        and type(row.get("pre_binding")) is dict and row["pre_binding"]
                        and row.get("post_binding") == row["pre_binding"], "sample lacks complete matching bindings")
        except (KeyError, TypeError, ValueError):
            complete = False
    result = {"complete": complete, "planned_samples": len(planned),
              "observed_samples": sum(type(row) is dict and row.get("status") == "observed" for row in rows),
              "performance_advantage_established": False, "statistics": None}
    if complete:
        by_round = {(row["round"], row["arm"]): row["measurement"]["elapsed_ns"] / row["calls"] for row in rows}
        values = {}
        for arm in configuration["arms"]:
            ratios = {}
            for control in ("rust_o3_lto", "cpp_gcc_o3_lto"):
                paired = [by_round[(trial, arm)] / by_round[(trial, control)] for trial in range(configuration["rounds"])]
                ratios[control] = {"paired_round_ratios": paired, "median": statistics.median(paired),
                                   "observed_minimum": min(paired), "observed_maximum": max(paired),
                                   "range_is_confidence_interval": False}
            values[arm] = {"median_ns_per_call": statistics.median(
                by_round[(trial, arm)] for trial in range(configuration["rounds"])), "ratios": ratios}
        result["statistics"] = values
    return result


def measurement_child(source_root, registration_path):
    started = time.monotonic_ns()
    registration_path = Path(registration_path).resolve(strict=True)
    output, checkpoint = registration_path.parent, registration_path.parent / "child"
    checkpoint.mkdir()
    configuration, api = protocol(), product_api(source_root)
    registration = json.loads(read_bytes(registration_path))
    report = {"schema": SCHEMA + ".child", "status": "failed", "process_id": os.getpid(),
              "registration_sha256": file_hash(registration_path), "source_inputs_unchanged": False}
    handles = {}
    try:
        require_host()
        require(registration["protocol"] == configuration and registration["schedule"] == schedule(configuration),
                "child registration differs from the frozen protocol")
        require(registration["source_identity"] == source_identity(source_root), "child source identity differs")
        require(registration["runner_sha256"] == file_hash(__file__), "measurement runner changed")
        require(registration["assets"] == asset_identity(), "registered protocol or loop source changed")
        allowed = sorted(os.sched_getaffinity(0))
        cpu = registration["selected_cpu"]
        require(type(cpu) is int and cpu in allowed, "registered CPU is unavailable")
        os.sched_setaffinity(0, {cpu})
        report["selected_cpu"] = cpu
        with ExitStack() as stack:
            _, loop_fd, loop = stack.enter_context(loaded_library(api, output / "loop.so",
                registration["loop_sha256"], "hia_time_u8"))
            loop.argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint32, ctypes.POINTER(Timing)]
            loop.restype = ctypes.c_int
            loop_binding = api.mapping.verify_loaded_symbols(loop_fd, {"hia_time_u8": loop})
            report["loop_binding"] = loop_binding
            for arm in registration["builds"]:
                handles[arm["arm"]] = prepare_loaded_arm(api, stack, output, arm, configuration, checkpoint)
                handles[arm["arm"]]["subject"] = {
                    "artifact_sha256": arm["artifact_sha256"], "object_sha256": arm.get("object_sha256"),
                    "preparation_sha256": file_hash(checkpoint / (arm["arm"] + ".preparation.json")),
                    "fresh_proof_sha256": (file_hash(checkpoint / (arm["arm"] + ".proof.json"))
                                           if arm["kind"] not in {"rust", "cpp"} else None),
                }

            def invoke(address, warmup, calls, initial):
                require(api.mapping.verify_loaded_symbols(loop_fd, {"hia_time_u8": loop}) == loop_binding,
                        "common timing loop mapping differs")
                observed = Timing()
                code = loop(address, warmup, calls, initial, ctypes.byref(observed))
                require(code == 0, "common C timing loop failed with code " + str(code))
                return {key: getattr(observed, key) for key, _ in Timing._fields_}

            for planned in registration["schedule"]:
                owner = handles[planned["arm"]]
                row = observe_sample(planned, owner["address"], owner["bind"], invoke)
                row["process_id"] = os.getpid()
                row["registration_sha256"] = report["registration_sha256"]
                row["subject"] = owner["subject"]
                save(checkpoint / ("sample-" + str(planned["index"]).zfill(4) + ".json"), row)
                if row["status"] != "observed":
                    raise ValueError("a planned sample failed; subsequent rows remain not_run")
            report["final_loop_binding"] = api.mapping.verify_loaded_symbols(loop_fd, {"hia_time_u8": loop})
            require(report["final_loop_binding"] == loop_binding, "common timing loop final mapping differs")
            # Drop callable/closure references before releasing their library
            # owners. ExitStack owns every dlopen handle and sealed descriptor.
            handles.clear()
            owner = None
        report["source_inputs_unchanged"] = source_identity(source_root) == registration["source_identity"]
        require(report["source_inputs_unchanged"], "source changed during measurement")
        report["status"] = "completed"
    except Exception as error:
        report["error"] = failure(error)
    finally:
        handles.clear()
        report["wall_ns"] = time.monotonic_ns() - started
        save(checkpoint / "CHILD.json", report)
    print(json.dumps({"status": report["status"], "child_report": str(checkpoint / "CHILD.json")}))
    return 0 if report["status"] == "completed" else 2


def run(source_root, output, *, cc="cc", cxx="g++", rustc="rustc", linker="ld", cpu=None):
    source_root, output = Path(source_root).resolve(strict=True), Path(output).resolve()
    require(not output.is_relative_to(source_root) and not output.is_relative_to(ROOT),
            "evidence must be outside both source directories")
    output.mkdir(parents=True, exist_ok=False)
    (output / "arms").mkdir()
    (output / "commands").mkdir()
    started, configuration = time.monotonic_ns(), protocol()
    deadline = time.monotonic() + configuration["total_timeout_seconds"]
    planned = schedule(configuration)
    report = {"schema": SCHEMA, "status": "failed", "protocol": configuration, "samples": [],
              "planned_samples": len(planned), "builds": [], "errors": [],
              "measurement_child_requested": False, "native_timing_return_observed": False,
              "functional_acceptance": False,
              "performance_advantage_established": False, "production_activation_allowed": False,
              "cost_scope": configuration["cost_scope"],
              "unmeasured_lifecycle_costs": configuration["unmeasured_lifecycle_costs"]}
    save(output / "PLAN.json", {"protocol": configuration, "schedule": planned})
    try:
        require_host()
        api = product_api(source_root)
        sources = source_identity(source_root)
        assets = asset_identity()
        tools = {}
        for name, value in (("cc", cc), ("cxx", cxx), ("rustc", rustc), ("linker", linker)):
            found = shutil.which(value)
            require(found is not None, "compiler/linker not found: " + name)
            path = str(Path(found).resolve())
            observed = command(api, [path, "--version"], output / "commands", name + "-version", 10, deadline)
            tools[name] = {"path": path, "sha256": api.tools.digest_executable(path), "version": observed["stdout"]}
        require("Free Software Foundation" in tools["cxx"]["version"], "the registered C++ arm requires GCC")
        require(tools["rustc"]["version"].startswith("rustc "), "the registered Rust arm requires rustc")
        report["tools"] = tools
        shutil.copyfile(ASSETS / "driver.c", output / "driver.c")
        command(api, [tools["cc"]["path"], *configuration["loop_flags"], str(output / "driver.c"),
                      "-o", str(output / "loop.so")], output / "commands", "common-loop", 60, deadline)
        for name, kind in ARM_KINDS.items():
            require(time.monotonic() < deadline, "total preparation deadline exhausted")
            if kind not in {"rust", "cpp"}:
                report["builds"].append(build_arm(name, api, output, configuration, tools, deadline))
                continue
            folder = output / "arms" / name
            folder.mkdir()
            source = folder / ("affine.rs" if kind == "rust" else "affine.cpp")
            source.write_text(RUST_SOURCE if kind == "rust" else CPP_SOURCE)
            begun = time.monotonic_ns()
            command(api, [tools["rustc" if kind == "rust" else "cxx"]["path"],
                          *configuration["rust_flags" if kind == "rust" else "cpp_flags"],
                          str(source), "-o", str(folder / "final.so")],
                    output / "commands", name, configuration["build_timeout_seconds"], deadline)
            record = {"arm": name, "kind": kind, "status": "built", "source_sha256": file_hash(source),
                      "artifact_sha256": file_hash(folder / "final.so"), "wall_ns": time.monotonic_ns() - begun}
            save(folder / "BUILD.json", record)
            report["builds"].append(record)
        allowed = sorted(os.sched_getaffinity(0))
        selected = allowed[-1] if cpu is None else cpu
        require(type(selected) is int and selected in allowed, "selected CPU is outside current affinity")
        registration = {"schema": SCHEMA + ".registration", "protocol": configuration, "schedule": planned,
                        "source_root": str(source_root), "source_identity": sources, "assets": assets,
                        "runner_sha256": file_hash(__file__), "driver_source_sha256": file_hash(output / "driver.c"),
                        "loop_sha256": file_hash(output / "loop.so"), "builds": report["builds"],
                        "tools": tools, "selected_cpu": selected,
                        "host": {"platform": platform.platform(), "python": sys.version,
                                 "allowed_cpus": allowed, "frequency_controlled": False, "exclusive_cpu": False}}
        require(source_identity(source_root) == sources, "source changed during preparation")
        require(asset_identity() == assets and file_hash(output / "driver.c") == assets["driver.c"],
                "protocol or common loop source changed during preparation")
        save(output / "REGISTRATION.json", registration)
        report["registration_sha256"] = file_hash(output / "REGISTRATION.json")
        report["measurement_child_requested"] = True
        command(api, [sys.executable, "-B", str(Path(__file__).resolve()), "measure-child",
                      "--source-root", str(source_root), "--registration", str(output / "REGISTRATION.json")],
                output / "commands", "measurement-child", configuration["child_timeout_seconds"], deadline)
        child = json.loads(read_bytes(output / "child/CHILD.json"))
        require(child["status"] == "completed" and child["source_inputs_unchanged"] is True
                and child["registration_sha256"] == report["registration_sha256"], "measurement child is incomplete")
        require(source_identity(source_root) == sources and file_hash(output / "REGISTRATION.json") == report["registration_sha256"]
                and file_hash(__file__) == registration["runner_sha256"]
                and asset_identity() == assets
                and all(api.tools.digest_executable(row["path"]) == row["sha256"] for row in tools.values()),
                "source, tools or registration changed during the experiment")
        expected_builds = {arm["arm"]: arm for arm in report["builds"]}
        preparations = {name: json.loads(read_bytes(output / "child" / (name + ".preparation.json")))
                        for name in expected_builds}
        for row in collect_samples(planned, output / "child"):
            require(row["status"] == "observed" and row.get("process_id") == child["process_id"]
                    and row.get("registration_sha256") == report["registration_sha256"],
                    "sample is not from the registered measurement child")
            arm, subject = expected_builds[row["arm"]], row.get("subject", {})
            prepared = preparations[row["arm"]]
            require(prepared.get("status") == "prepared" and prepared.get("function_address") == row["entry_address"],
                    "timed pointer differs from the same child's prepared entry")
            require(subject.get("artifact_sha256") == arm["artifact_sha256"]
                    and subject.get("object_sha256") == arm.get("object_sha256")
                    and subject.get("preparation_sha256") == file_hash(output / "child" / (row["arm"] + ".preparation.json")),
                    "sample differs from the prepared original subject")
            if arm["kind"] not in {"rust", "cpp"}:
                require(prepared.get("fresh_proof_validated") is True
                        and subject.get("fresh_proof_sha256") == prepared.get("proof_sha256")
                        == file_hash(output / "child" / (row["arm"] + ".proof.json")),
                        "sample is missing its fresh child proof identity")
        report["child"] = child
        report["status"] = "completed"
    except Exception as error:
        report["errors"].append(failure(error))
    finally:
        report["build_attempts"] = []
        for name, kind in ARM_KINDS.items():
            path = output / "arms" / name / "BUILD.json"
            command_path = output / "commands" / (name + ".command.json")
            try:
                if path.exists():
                    report["build_attempts"].append(json.loads(read_bytes(path)))
                elif command_path.exists():
                    report["build_attempts"].append({"arm": name, "kind": kind, "status": "failed",
                                                   "command_receipt": json.loads(read_bytes(command_path))})
                else:
                    report["build_attempts"].append({"arm": name, "kind": kind, "status": "not_run"})
            except (OSError, ValueError) as error:
                report["build_attempts"].append({"arm": name, "kind": kind, "status": "invalid_record",
                                               "error": failure(error)})
        child_path = output / "child/CHILD.json"
        if "child" not in report and child_path.exists():
            try:
                report["child"] = json.loads(read_bytes(child_path))
            except (OSError, ValueError) as error:
                report["errors"].append(failure(error))
        report["samples"] = collect_samples(planned, output / "child")
        report["native_timing_return_observed"] = any(
            row.get("timing_result_observed") is True for row in report["samples"])
        report["summary"] = summarize(report["samples"], configuration)
        report["functional_acceptance"] = report["status"] == "completed" and report["summary"]["complete"]
        report["total_observed_wall_ns"] = time.monotonic_ns() - started
        save(output / "RESULT.json", report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    running = actions.add_parser("run", help="explicit native experiment; requires the qualified target tools")
    running.add_argument("--source-root", type=Path, required=True)
    running.add_argument("--output", type=Path, required=True)
    for name, default in (("cc", "cc"), ("cxx", "g++"), ("rustc", "rustc"), ("linker", "ld")):
        running.add_argument("--" + name, default=default)
    running.add_argument("--cpu", type=int)
    child = actions.add_parser("measure-child", help="owned measurement subprocess; never consumes a serialized proof as authority")
    child.add_argument("--source-root", type=Path, required=True)
    child.add_argument("--registration", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "measure-child":
            return measurement_child(args.source_root, args.registration)
        result = run(args.source_root, args.output, cc=args.cc, cxx=args.cxx, rustc=args.rustc,
                     linker=args.linker, cpu=args.cpu)
        print(json.dumps({"status": result["status"], "functional_acceptance": result["functional_acceptance"],
                          "observed_samples": result["summary"]["observed_samples"],
                          "planned_samples": result["planned_samples"], "report": str(args.output / "RESULT.json"),
                          "performance_advantage_established": False}))
        return 0 if result["functional_acceptance"] else 2
    except (OSError, ValueError) as error:
        print(json.dumps({"status": "failed", "error": failure(error), "performance_advantage_established": False}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
