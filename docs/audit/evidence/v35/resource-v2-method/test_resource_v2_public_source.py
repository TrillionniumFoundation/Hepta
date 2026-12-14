"""Source-only controls for the external disabled public-v2 qualification method.

All owner/adapter receipts below are synthetic test data. None is execution or
cleanup evidence. No product entry, native image, compiler or h tool is run.
"""
from __future__ import annotations
import ast
import argparse
import copy
from contextlib import redirect_stdout
from hashlib import sha256
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parent
SOURCE = BASE / "source"
COUNTS = {"named_library": 0, "current_process_handle": 0, "mmap": 0, "child": 0}

def source_only_audit(event, args):
    if event == "ctypes.dlopen":
        key = "current_process_handle" if not args or args[0] is None else "named_library"
        COUNTS[key] += 1
        if key == "named_library":
            raise AssertionError("Source control cannot load a named library")
    if event == "mmap.__new__":
        COUNTS["mmap"] += 1
        raise AssertionError("Source control cannot map an image or region")
    if event in ("subprocess.Popen", "os.system", "os.fork", "os.forkpty", "os.exec", "os.posix_spawn"):
        COUNTS["child"] += 1
        raise AssertionError("Source control cannot create or replace a process")

sys.addaudithook(source_only_audit)
spec = importlib.util.spec_from_file_location("resource_v2_public_method", BASE / "qualify_resource_v2_public.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
PLAN = json.loads((BASE / "resource-v2-public-plan.json").read_bytes())

def completed_owner():
    return {"status": "OWNED_PROCESS_COMPLETED", "returncode": 0, "supervisor_returncode": 0,
            "qualification_seconds": 2, "cleanup_seconds": 3,
            "exit_observed_before_deadline": True, "timed_out": False, "event_overflow": False,
            "cleanup": {"complete": True, "observed_echild": True}}

def synthetic_owned_fixture(folder, *, no_space=False):
    # Deliberately plain text, never machine code or a real compiler artifact.
    source = b"plain synthetic input"
    reference = b"plain synthetic output"
    emitted = {"build": m.pin(b"synthetic build record"), "entry_abi": {"synthetic": True},
               "workspace": m.pin(b"synthetic workspace"), "core": m.pin(b"synthetic core")}
    pins = {name: "1" * 64 for name in m.ADAPTER_SOURCES}
    request_path, request_pin, request, initial = m.make_owned_request(
        folder, folder, "small-bytesum", source, reference, emitted["build"], pins)
    if no_space:
        request["expectation"]["value"] = m.NO_SPACE
        request_path.write_bytes(m.wire(request))
        request_pin = m.pin(request_path.read_bytes())
    payloads = [source, b"\xa5" * len(initial[1]), bytes(initial[2])]
    if not no_space:
        payloads[1] = reference + payloads[1][len(reference):]
    payloads[2] = b"X" + payloads[2][1:]
    reports = []
    for index, (argument, original, payload) in enumerate(zip(request["arguments"], initial, payloads, strict=True)):
        guarded = m.CANARY_BEFORE + payload + m.CANARY_AFTER
        path = folder / argument["storage_name"]
        m.new_bytes(path, guarded)
        _, identity = m.read_file(path, m.PER_REGION + 32)
        created = {"schema": "hepta.audit.owned-resource-region-created.v1",
            "memory_authority": m.AUTHORITY, "logical_slot": index,
            "parameter_type": argument["type"], "region_authority": argument["authority"],
            "storage_name": argument["storage_name"], "guarded_bytes": len(original) + 32,
            "guarded_sha256": sha256(m.CANARY_BEFORE + original + m.CANARY_AFTER).hexdigest(),
            "payload_bytes": len(original), "input_sha256": argument["input_sha256"],
            "identity": identity, "new_exclusive_file": True,
            "actual_mapping_read_only": index == 0, "all_actual_regions_disjoint": True,
            "parent_observation_after_owned_cleanup_only": True}
        m.new_json(folder / (argument["storage_name"] + ".before.json"), created)
        reports.append({"logical_slot": index, "parameter_type": argument["type"],
            "storage_name": argument["storage_name"], "identity": identity,
            "payload_bytes": len(original), "guarded_after_sha256": sha256(guarded).hexdigest(),
            "payload_after_sha256": sha256(payload).hexdigest(),
            "read_only_bytes_equal": True if index == 0 else None,
            "canaries_equal": True, "new_exclusive_file": True})
    report = {"schema": "hepta.audit.owned-resource-result.v2", "status_u32": 0,
        "logical_result_type": "u32", "logical_u32_high_bits_zero": True,
        "actual_result_u64": m.NO_SPACE if no_space else len(reference),
        "expected": request["expectation"], "native_calls": 1,
        "build_sha256": request["build_sha256"], "request_sha256": request_pin["sha256"],
        "entry_abi": emitted["entry_abi"], "logical_argument_count": 3,
        "ordered_parameter_types": ["readbuf", "mutbuf", "mutbuf"], "regions": reports,
        "memory_authority": m.AUTHORITY, "result_canaries_equal": True,
        "all_actual_regions_disjoint": True, "mapping_before_after_identical": True,
        "retained_files_before_after_equal": True, "source_sha256": pins, "os_entry_called": False,
        "workspace_sha256": emitted["workspace"]["sha256"], "internal_core_sha256": emitted["core"]["sha256"],
        "core_scalar_exports": [], "logical_entry_source_name": "f0", "partial_store_is_atomic": False,
        "aggregate_resource_limit_bytes": m.AGGREGATE, "per_region_limit_bytes": m.PER_REGION}
    m.new_json(folder / "small-bytesum.stdout", report)
    m.new_bytes(folder / "small-bytesum.stderr", b"")
    args = (folder, "small-bytesum", request_pin, request, initial, completed_owner(), reference, emitted)
    return args, report

def synthetic_compilation_fixture(folder):
    # Plain-text sentinel bodies only. This function never constructs or loads
    # native code; it exercises the retained-file and digest verifier.
    label = "synthetic-compilation"
    compiler = folder / "synthetic-compiler.txt"
    compiler_raw = b"plain synthetic compiler sentinel"
    source = b"plain synthetic source sentinel"
    image = b"plain synthetic emitted-text sentinel"
    output = image + b"\xa5" * (m.PER_REGION - len(image))
    image_path = folder / (label + ".image.bin")
    request = {"format": "flat-x86-64", "image": str(compiler),
        "image_sha256": sha256(compiler_raw).hexdigest(),
        "source": str(folder / (label + ".input.bin")),
        "source_sha256": sha256(source).hexdigest(),
        "output": str(folder / (label + ".output.bin")),
        "capacity": m.PER_REGION, "workspace_size": m.PER_REGION, "workspace_fill": 0}
    child = {"status": "returned", "abi_status": 0, "core_u32": len(image),
        "source_unchanged": True, "forbidden_compiler_modules_loaded": [],
        "output_sha256": sha256(output).hexdigest()}
    receipt = dict(child, case=label, input_sha256=sha256(source).hexdigest(),
        input_bytes=len(source), artifact_sha256=sha256(compiler_raw).hexdigest(),
        produced_sha256=sha256(image).hexdigest(), produced_bytes=len(image),
        produced_image=str(image_path), format="flat-x86-64")
    for path, raw in ((compiler, compiler_raw), (image_path, image),
                      (folder / (label + ".input.bin"), source),
                      (folder / (label + ".output.bin"), output),
                      (folder / (label + ".request.json"), m.wire(request)),
                      (folder / (label + ".receipt.json"), m.wire(receipt)),
                      (folder / (label + ".stdout.log"), m.wire(child)),
                      (folder / (label + ".stderr.log"), b"")):
        m.new_bytes(path, raw)
    args = (folder, label, compiler, source)
    return args, image, output, child

class PublicResourceV2MethodSourceTests(unittest.TestCase):
    def test_two_disabled_gates_precede_every_execution_route(self):
        self.assertIs(m.EXECUTION_ENABLED, False)
        self.assertIs(PLAN["execution_enabled"], False)
        m.require_plan(PLAN)
        changed = copy.deepcopy(PLAN)
        changed["execution_enabled"] = True
        with self.assertRaises(m.Hold):
            m.require_plan(changed, execution=True)
        with patch.object(m, "EXECUTION_ENABLED", True), self.assertRaises(m.Hold):
            m.require_plan(PLAN, execution=True)
        with patch.object(m, "source_binding", side_effect=AssertionError("must not read product")):
            with self.assertRaises(m.Hold):
                m.compiler_phase(BASE / "source", BASE / "never-created", BASE / "resource-v2-public-plan.json",
                                 m.pin((BASE / "resource-v2-public-plan.json").read_bytes())["sha256"],
                                 BASE / "product-source-map.json")
        self.assertFalse((BASE / "never-created").exists())

    def test_fixed_identity_and_each_budget_change_are_rejected(self):
        for key in ("product_commit", "product_tree"):
            changed = copy.deepcopy(PLAN)
            changed[key] = "0" * 40
            with self.subTest(key=key), self.assertRaises(ValueError):
                m.require_plan(changed)
        for key, value in PLAN["bounds"].items():
            for replacement in (value + 1, float(value)):
                changed = copy.deepcopy(PLAN)
                changed["bounds"][key] = replacement
                with self.subTest(bound=key, value=replacement), self.assertRaises(ValueError):
                    m.require_plan(changed)

    def test_full_and_small_rww_layouts_keep_exact_original_order(self):
        for size, expected in ((1116, (1116, 1047460, 1048576)),
                               (466227, (466227, 582349, 1048576))):
            actual = m.resource_layout(size)
            self.assertEqual(actual, expected)
            self.assertEqual(sum(actual), 2097152)
        for value in (True, 0, -1, 1.5, (1 << 20) + 1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                m.resource_layout(value)
        with self.assertRaises(m.Hold):
            m.resource_layout(1 << 20)

    def test_reference_size_is_not_zero_or_wrapper_status(self):
        self.assertEqual(m.expected_result(123, 124), 123)
        self.assertEqual(m.expected_result(673413, 582349), m.NO_SPACE)
        for value in (True, 0, -1, (1 << 20) + 1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                m.expected_result(value, 582349)
        with self.assertRaises(ValueError):
            m.classify_result(0, b"\xa5" * 10, b"text", 10)

    def test_capacity_and_invalid_are_not_promoted_by_zero_owner_status(self):
        for code, status in ((m.NO_SPACE, "CAPACITY_HOLD"), (m.INVALID, "COMPILER_INVALID")):
            result = m.classify_result(code, b"\xa5" * 8, b"plain", 8)
            self.assertEqual(result["status"], status)
            self.assertIs(result["target_compilation_pass"], False)

    def test_finite_success_requires_full_prefix_and_untouched_suffix(self):
        reference = b"plain output"
        expected = reference + b"\xa5" * 8
        self.assertTrue(m.classify_result(len(reference), expected, reference, len(expected))["target_compilation_pass"])
        for value in (b"wrong output" + b"\xa5" * 8, expected[:-1] + b"X"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                m.classify_result(len(reference), value, reference, len(expected))
        for result in (True, 1 << 32, -1, float(len(reference))):
            with self.subTest(result=result), self.assertRaises(ValueError):
                m.classify_result(result, expected, reference, len(expected))

    def test_unconfirmed_or_late_owner_is_rejected_before_region_read(self):
        mutations = [("status", "OWNER_UNCONFIRMED_HOLD"), ("returncode", None), ("returncode", True),
                     ("supervisor_returncode", 1), ("timed_out", True), ("event_overflow", True),
                     ("exit_observed_before_deadline", False), ("qualification_seconds", 3)]
        cases = []
        for key, value in mutations:
            owner = completed_owner(); owner[key] = value; cases.append(owner)
        for key in ("complete", "observed_echild"):
            owner = completed_owner(); owner["cleanup"][key] = False; cases.append(owner)
        for owner in cases:
            with self.subTest(owner=owner), patch.object(m, "read_file") as read:
                with self.assertRaises(m.Hold):
                    m.read_owned_observation(BASE, "small-bytesum", {}, {}, (), owner, b"text", {})
                read.assert_not_called()

    def test_parent_accepts_synthetic_complete_bytes_after_confirmed_cleanup(self):
        with tempfile.TemporaryDirectory() as name:
            args, _ = synthetic_owned_fixture(Path(name))
            result = m.read_owned_observation(*args)
            self.assertEqual(result["status"], "FINITE_INPUT_COMPILATION_PASS")
            self.assertIs(result["parent_read_after_ECHILD"], True)
            self.assertEqual(sum(result["resource_sizes_in_original_order"]), 2 << 20)

    def test_parent_keeps_synthetic_no_space_as_capacity_hold(self):
        with tempfile.TemporaryDirectory() as name:
            args, _ = synthetic_owned_fixture(Path(name), no_space=True)
            result = m.read_owned_observation(*args)
            self.assertEqual(result["status"], "CAPACITY_HOLD")
            self.assertIs(result["target_compilation_pass"], False)

    def test_parent_rejects_actual_canary_corruption_despite_claimed_success(self):
        with tempfile.TemporaryDirectory() as name:
            args, _ = synthetic_owned_fixture(Path(name))
            path = args[0] / args[3]["arguments"][1]["storage_name"]
            body = path.read_bytes(); path.write_bytes(b"X" + body[1:])
            with self.assertRaises(ValueError):
                m.read_owned_observation(*args)

    def test_parent_rejects_observer_identity_and_pointer_authority_substitution(self):
        with tempfile.TemporaryDirectory() as name:
            args, report = synthetic_owned_fixture(Path(name))
            for key, value in (("build_sha256", "0" * 64), ("ordered_parameter_types", ["readbuf", "mutbuf"]),
                               ("logical_u32_high_bits_zero", False), ("memory_authority", "unowned"),
                               ("native_calls", 2), ("os_entry_called", True)):
                changed = copy.deepcopy(report); changed[key] = value
                (args[0] / "small-bytesum.stdout").write_bytes(m.wire(changed))
                with self.subTest(key=key), self.assertRaises(ValueError):
                    m.read_owned_observation(*args)

    def test_owned_request_is_exclusive_and_preserves_three_typed_arguments(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            result = m.make_owned_request(folder, folder, "full-selfhost", b"i" * 466227, b"plain",
                                          m.pin(b"build"), {p: "1" * 64 for p in m.ADAPTER_SOURCES})
            request = result[2]
            self.assertEqual([x["type"] for x in request["arguments"]], ["readbuf", "mutbuf", "mutbuf"])
            self.assertEqual(tuple(map(len, result[3])), (466227, 582349, 1048576))
            self.assertEqual(request["expectation"], {"mode": "value", "type": "u32", "value": 5})
            with self.assertRaises(FileExistsError):
                m.make_owned_request(folder, folder, "full-selfhost", b"i" * 466227, b"plain",
                                     m.pin(b"build"), {p: "1" * 64 for p in m.ADAPTER_SOURCES})

    def test_same_fd_file_guard_refuses_alias_and_writable_input(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            path = folder / "source.txt"
            m.new_bytes(path, b"public source text")
            self.assertEqual(m.read_file(path, 18)[0], b"public source text")
            with self.assertRaises(ValueError):
                m.read_file(path, 17)
            with self.assertRaises(ValueError):
                m.read_file(path, 18, m.pin(b"wrong identity"))
            link = folder / "alias.txt"
            link.symlink_to(path)
            with self.assertRaises(ValueError):
                m.read_file(link, 18)
            link.unlink()
            os.link(path, link)
            with self.assertRaises(ValueError):
                m.read_file(path, 18)
            link.unlink()
            path.chmod(0o666)
            with self.assertRaises(ValueError):
                m.read_file(path, 18)

    def test_owner_return_joins_original_request_receipt_and_streams(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            path = folder / "owner.json"
            implementation = "2" * 64
            command = ["synthetic-not-executed", "argument"]
            request = {"implementation_sha256": implementation, "command": command,
                "qualification_seconds": 2, "cleanup_seconds": 3,
                "receipt_path": str(path), "started_ns": 123, "deadline_ns": 2000000123,
                "stdout_path": str(folder / "stdout"), "stderr_path": str(folder / "stderr")}
            request_raw = m.wire(request)
            receipt = completed_owner(); del receipt["supervisor_returncode"]
            receipt.update({"request_sha256": sha256(request_raw).hexdigest(),
                            "implementation_sha256": implementation})
            receipt_raw = m.wire(receipt)
            owned = dict(receipt, supervisor_returncode=0, receipt_sha256=sha256(receipt_raw).hexdigest())
            m.new_bytes(path, receipt_raw)
            m.new_bytes(Path(str(path) + ".request.json"), request_raw)
            for p in (folder / "stdout", folder / "stderr", Path(str(path) + ".stdout.log"),
                      Path(str(path) + ".stderr.log")):
                m.new_bytes(p, b"")
            self.assertEqual(m.owner_evidence(path, owned, 2, implementation, command)["receipt"], m.pin(receipt_raw))
            with self.assertRaises(ValueError):
                m.owner_evidence(path, owned, 2, implementation, ["wrong-not-executed"])
            request["deadline_ns"] += 1
            Path(str(path) + ".request.json").write_bytes(m.wire(request))
            with self.assertRaises(ValueError):
                m.owner_evidence(path, owned, 2, implementation, command)

    def test_graph_normalization_preserves_body_effects_and_rejects_other_module(self):
        fn = {"name": "original", "params": [{"name": "r", "type": "readbuf"}],
              "returns": ["u32"], "effects": ["read", "write", "trap"],
              "blocks": [{"id": "b0", "params": [], "ops": [
                  {"op": "call", "attrs": {"function": "original"}, "args": ["r"],
                   "out": [{"name": "answer", "type": "u32"}]}],
                  "term": {"op": "ret", "values": ["answer"]}}]}
        linked = copy.deepcopy(fn); linked["name"] = "renamed"
        linked["blocks"][0]["ops"][0]["attrs"]["function"] = "renamed"
        graph = {"function_names": [{"module_index": 0, "source_name": "original", "linked_name": "renamed"}]}
        self.assertEqual(m.normalize_linked_functions({"functions": [linked]}, graph), [fn])
        graph["function_names"][0]["module_index"] = 1
        with self.assertRaises(ValueError):
            m.normalize_linked_functions({"functions": [linked]}, graph)

    def test_failure_evidence_is_exclusive_and_never_upgrades_status(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "failure.json"
            m.preserve_failure(path, "full-selfhost", m.Hold("NO_SPACE"), {"case": "full-selfhost"})
            observed = json.loads(path.read_bytes())
            self.assertEqual(observed["status"], "HOLD")
            self.assertIs(observed["native_qualification"], False)
            self.assertIs(observed["automatic_retry"], False)
            with self.assertRaises(FileExistsError):
                m.preserve_failure(path, "changed", ValueError("new error"), {})
            self.assertEqual(json.loads(path.read_bytes()), observed)

    def test_phase_deadline_rejects_exact_and_late_boundaries(self):
        with patch.object(m.time, "monotonic", return_value=10):
            m.check_time(11)
            for deadline in (10, 9):
                with self.subTest(deadline=deadline), self.assertRaises(m.Hold):
                    m.check_time(deadline)

    def test_complete_fixed_source_map_and_method_pins_are_actual(self):
        actual = m.source_binding(SOURCE, PLAN, BASE / "product-source-map.json")
        self.assertEqual(len(actual), 3377)
        self.assertEqual(sum(row["bytes"] for row in actual.values()), 91439731)
        self.assertEqual(actual[m.SELFHOST]["bytes"], 466227)
        self.assertEqual(actual[m.SELFHOST]["sha256"], m.SELFHOST_SHA)
        self.assertEqual(m.pin((BASE / "qualify_resource_v2_public.py").read_bytes()), PLAN["method"])
        self.assertEqual(m.pin((BASE / "product-source-map.json").read_bytes()), PLAN["source_map"])

    def test_registered_authority_keeps_public_builder_inputs(self):
        current = m.attach_source(SOURCE)()
        self.assertEqual(len(current), 1179)
        for path in (*m.OWNER_SOURCES.values(), m.SELFHOST, m.SMALL, *m.ADAPTER_SOURCES):
            self.assertEqual(current[path], PLAN["required_sources"][path]["sha256"])

    def test_actual_public_api_checks_remain_in_the_frozen_product(self):
        root = SOURCE
        public = ast.parse((root / "hepta/hia_resource_modules_v2.py").read_bytes())
        build = next(n for n in public.body if isinstance(n, ast.FunctionDef) and n.name == "build_resource_workspace")
        calls = [n.func.id for n in ast.walk(build) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
        self.assertEqual(calls.count("current_sources"), 4)
        source = (BASE / "qualify_resource_v2_public.py").read_text()
        method = ast.parse(source)
        all_names = {n.id for n in ast.walk(method) if isinstance(n, ast.Name)}
        self.assertNotIn("emit_child", all_names)
        self.assertIn("admit_cold_build", all_names)
        self.assertIn("build_resource_workspace", all_names)
        phase = next(n for n in method.body if isinstance(n, ast.FunctionDef) and n.name == "compiler_phase")
        invoked = {n.func.id for n in ast.walk(phase) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        self.assertNotIn("owned_phase", invoked)
        self.assertEqual(m.ROLES[1][1], "resource-module-object-v2")

    def test_final_record_write_crossing_deadline_preserves_record_and_refuses(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "compile-result.json"
            result = {"status": "synthetic-result-only"}
            now = [1.0]
            actual_write = m.new_json
            def delayed_write(destination, value):
                observed = actual_write(destination, value)
                now[0] = 10.0
                return observed
            with patch.object(m.time, "monotonic", side_effect=lambda: now[0]), \
                    patch.object(m, "new_json", side_effect=delayed_write), \
                    patch("builtins.print") as printed:
                with self.assertRaises(m.Hold):
                    m.finish_record(path, result, {"synthetic_marker": True}, 10.0)
                printed.assert_not_called()
            self.assertEqual(json.loads(path.read_bytes()), result)

    def test_final_stdout_flush_crossing_deadline_preserves_record_and_refuses(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "owned-result.json"
            result = {"status": "synthetic-result-only"}
            marker = {"synthetic_marker": True}
            now = [1.0]
            class DelayedFlush(io.StringIO):
                def flush(self):
                    super().flush()
                    now[0] = 10.0
            stream = DelayedFlush()
            with patch.object(m.time, "monotonic", side_effect=lambda: now[0]), redirect_stdout(stream):
                with self.assertRaises(m.Hold):
                    m.finish_record(path, result, marker, 10.0)
            self.assertEqual(json.loads(path.read_bytes()), result)
            self.assertEqual(json.loads(stream.getvalue()), marker)

    def test_recorded_compile_failure_blocks_later_owned_admission(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            m.new_json(folder / "compile-result.json", {"status": "synthetic-success-marker"})
            m.require_no_compile_failure(folder)
            m.new_json(folder / "compile-failure.json", {"status": "HOLD", "late_success_accepted": False})
            with self.assertRaises(m.Hold):
                m.require_no_compile_failure(folder)
            self.assertTrue((folder / "compile-result.json").is_file())
            module = ast.parse((BASE / "qualify_resource_v2_public.py").read_bytes())
            function = next(n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == "owned_phase")
            guard = next(n.lineno for n in ast.walk(function) if isinstance(n, ast.Call)
                         and isinstance(n.func, ast.Name) and n.func.id == "require_no_compile_failure")
            operations = [n.lineno for n in ast.walk(function) if isinstance(n, ast.Call)
                          and isinstance(n.func, ast.Name) and n.func.id in ("load_cold", "run_owned")]
            self.assertTrue(operations)
            self.assertLess(guard, min(operations))

    def test_combined_binding_rejects_previous_product_and_map(self):
        self.assertEqual(m.PRODUCT_COMMIT, "96c2c0279c2390e3c3d67d52ac36b7d648a289d6")
        self.assertEqual(m.PRODUCT_TREE, "839cfc87b7d5bbc8f28bfb975df7167ac28e6626")
        for field, previous in (("product_commit", "9d87be7625333676c0329cc8d88abfb2f1f0b236"),
                                ("product_tree", "ea390edf74822af3ada980a661a5ee21261d3f26")):
            changed = copy.deepcopy(PLAN); changed[field] = previous
            with self.subTest(field=field), self.assertRaises(ValueError):
                m.require_plan(changed)
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "previous-map.json"
            previous_map = {"candidate_tree": "ea390edf74822af3ada980a661a5ee21261d3f26",
                            "file_count": 3377, "total_bytes": 91437554, "files": []}
            raw = m.wire(previous_map); m.new_bytes(path, raw)
            changed = copy.deepcopy(PLAN); changed["source_map"] = m.pin(raw)
            with self.assertRaisesRegex(ValueError, "fixed full source map differs"):
                m.source_binding(SOURCE, changed, path)

    def test_complete_compilation_buffer_rejects_truncated_tail(self):
        with tempfile.TemporaryDirectory() as name:
            args, image, output, _ = synthetic_compilation_fixture(Path(name))
            self.assertEqual(m.read_compilation(*args)["output_buffer"], m.pin(output))
            (args[0] / (args[1] + ".output.bin")).write_bytes(image)
            with self.assertRaisesRegex(ValueError, "complete public compiler"):
                m.read_compilation(*args)

    def test_complete_compilation_buffer_rejects_tampered_unused_tail(self):
        with tempfile.TemporaryDirectory() as name:
            args, _, output, _ = synthetic_compilation_fixture(Path(name))
            self.assertEqual(m.read_compilation(*args)["output_buffer"], m.pin(output))
            (args[0] / (args[1] + ".output.bin")).write_bytes(output[:-1] + b"X")
            with self.assertRaisesRegex(ValueError, "complete public compiler"):
                m.read_compilation(*args)

    def test_original_compiler_stdout_binds_complete_output_digest(self):
        with tempfile.TemporaryDirectory() as name:
            args, _, output, child = synthetic_compilation_fixture(Path(name))
            self.assertEqual(m.read_compilation(*args)["output_buffer"], m.pin(output))
            child["output_sha256"] = "0" * 64
            (args[0] / (args[1] + ".stdout.log")).write_bytes(m.wire(child))
            with self.assertRaisesRegex(ValueError, "stdout and retained receipt disagree"):
                m.read_compilation(*args)

EXPECTED_METHODS = {
    "test_two_disabled_gates_precede_every_execution_route",
    "test_fixed_identity_and_each_budget_change_are_rejected",
    "test_full_and_small_rww_layouts_keep_exact_original_order",
    "test_reference_size_is_not_zero_or_wrapper_status",
    "test_capacity_and_invalid_are_not_promoted_by_zero_owner_status",
    "test_finite_success_requires_full_prefix_and_untouched_suffix",
    "test_unconfirmed_or_late_owner_is_rejected_before_region_read",
    "test_parent_accepts_synthetic_complete_bytes_after_confirmed_cleanup",
    "test_parent_keeps_synthetic_no_space_as_capacity_hold",
    "test_parent_rejects_actual_canary_corruption_despite_claimed_success",
    "test_parent_rejects_observer_identity_and_pointer_authority_substitution",
    "test_owned_request_is_exclusive_and_preserves_three_typed_arguments",
    "test_same_fd_file_guard_refuses_alias_and_writable_input",
    "test_owner_return_joins_original_request_receipt_and_streams",
    "test_graph_normalization_preserves_body_effects_and_rejects_other_module",
    "test_failure_evidence_is_exclusive_and_never_upgrades_status",
    "test_phase_deadline_rejects_exact_and_late_boundaries",
    "test_complete_fixed_source_map_and_method_pins_are_actual",
    "test_registered_authority_keeps_public_builder_inputs",
    "test_actual_public_api_checks_remain_in_the_frozen_product",
}

ADDITIONAL_METHODS = {
    "test_final_record_write_crossing_deadline_preserves_record_and_refuses",
    "test_final_stdout_flush_crossing_deadline_preserves_record_and_refuses",
    "test_recorded_compile_failure_blocks_later_owned_admission",
    "test_combined_binding_rejects_previous_product_and_map",
    "test_complete_compilation_buffer_rejects_truncated_tail",
    "test_complete_compilation_buffer_rejects_tampered_unused_tail",
    "test_original_compiler_stdout_binds_complete_output_digest",
}
REBIND_METHODS = ADDITIONAL_METHODS | {
    "test_complete_fixed_source_map_and_method_pins_are_actual",
    "test_registered_authority_keeps_public_builder_inputs",
    "test_actual_public_api_checks_remain_in_the_frozen_product",
}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--selection", choices=("rebind", "all"), default="rebind")
    arguments = parser.parse_args()
    SOURCE = arguments.source.resolve(strict=True)
    selected = REBIND_METHODS if arguments.selection == "rebind" else EXPECTED_METHODS | ADDITIONAL_METHODS
    class RecordedResult(unittest.TextTestResult):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.seen = []
            self.passed = []
        def startTest(self, test):
            self.seen.append(test.id())
            super().startTest(test)
        def addSuccess(self, test):
            self.passed.append(test.id())
            super().addSuccess(test)
    loaded = set(unittest.defaultTestLoader.getTestCaseNames(PublicResourceV2MethodSourceTests))
    if loaded != EXPECTED_METHODS | ADDITIONAL_METHODS:
        raise ValueError("exact Source control selection changed")
    started = time.monotonic()
    suite = unittest.TestSuite(PublicResourceV2MethodSourceTests(name) for name in sorted(selected))
    result = unittest.TextTestRunner(verbosity=2, resultclass=RecordedResult).run(suite)
    elapsed = time.monotonic() - started
    summary = {"schema": "hepta.audit.resource-v2-public-method-source-controls.v1",
        "source_only": True, "synthetic_owner_and_adapter_receipts": True,
        "selected": sorted(selected), "selection": arguments.selection,
        "defined_control_count": len(loaded), "seen": result.seen, "passed": result.passed,
        "tests_run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
        "skips": len(result.skipped), "expected_failures": len(result.expectedFailures),
        "unexpected_successes": len(result.unexpectedSuccesses), "elapsed_seconds": elapsed,
        "method": PLAN["method"], "product_commit": m.PRODUCT_COMMIT, "product_tree": m.PRODUCT_TREE,
        "runtime": sys.version, "audit": COUNTS,
        "native_qualification": False, "actual_compiler_or_target_execution": False,
        "installed_qualification": False, "mcp_qualification": False}
    print(json.dumps(summary, indent=2, sort_keys=True), flush=True)
    passed = (result.wasSuccessful() and result.testsRun == len(selected)
              and len(set(result.seen)) == len(selected) and set(result.seen) == set(result.passed)
              and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses
              and elapsed < 120 and not any(COUNTS.values()))
    raise SystemExit(0 if passed else 1)
