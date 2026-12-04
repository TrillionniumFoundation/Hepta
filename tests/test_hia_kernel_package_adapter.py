"""Neutral data/file controls. No native build, kernel, owner spawn or model.

Synthetic sample/owner/map records below are parser counterexamples only.
They are never a PackageReadback, OwnedCommand, original experiment or proof.
"""
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import benchmark_hia_kernel_package as adapter
import hia_kernel_package_profile as profile


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def ordinary_request():
    return {
        "schema": adapter.REQUEST_SCHEMA, "request_id": "neutral-data-only",
        "package_path": "/neutral/data/package", "depot_path": "/neutral/data/depot",
        "output_dir": "/neutral/data/result", "cpu": 2,
        "tools": {name: {"path": "/neutral/tools/" + name, "sha256": "1" * 64}
                  for name in ("cc", "cxx", "rustc", "objdump")},
        "environment": {"PATH": "/neutral/tools:/usr/bin", "LC_ALL": "C", "LANG": "C", "TZ": "UTC"},
        "adapter_sha256": "2" * 64,
        "operator_window": {"identity": "neutral-parser-control",
            "scope": "operator-coordinated native timing window; no host exclusivity proof"},
    }


def closed_failure():
    # Neutral description of a failed ordinary command. No process is spawned.
    command = ["/neutral/not-an-executable"]
    request = {"schema": "hepta.hia.selfhost-process-owner.v1", "command": command,
        "cwd": "/neutral", "env": {}, "parent_pid": 11, "started_ns": 100,
        "deadline_ns": 120000000100, "qualification_seconds": 120, "cleanup_seconds": 3,
        "implementation_sha256": adapter.OWNER_SHA256}
    original = {"schema": request["schema"], "status": "QUALIFICATION_FAILED",
        "request_sha256": sha256(encoded(request)).hexdigest(),
        "implementation_sha256": adapter.OWNER_SHA256, "supervisor_pid": 12,
        "parent_pid": 11, "qualification_pid": 13, "qualification_seconds": 120,
        "cleanup_seconds": 3, "qualification_started": True, "subreaper_enabled": True,
        "event_overflow": False, "returncode": 1, "exit_observed_before_deadline": True,
        "timed_out": False, "events": [
            {"kind": "qualification_started", "pid": 13, "monotonic_ns": 101},
            {"kind": "owned_child_observed", "pid": 13, "ppid": 12, "start_ticks": 5, "monotonic_ns": 102},
            {"kind": "qualification_exit_observed", "pid": 13, "si_code": 1, "si_status": 1, "monotonic_ns": 103},
            {"kind": "owned_child_reaped", "pid": 13, "start_ticks": 5, "returncode": 1, "monotonic_ns": 104}],
        "cleanup": {"complete": True, "observed_echild": True, "leader_reaped": True,
            "deadline_exceeded": False, "remaining_direct_children": [], "errors": [],
            "started_ns": 103, "elapsed_ns": 1}}
    return request, original, command


def projection_result(original):
    raw = encoded(original)
    result = dict(deepcopy(original), receipt_sha256=sha256(raw).hexdigest(), supervisor_returncode=1)
    return result, raw


def neutral_runtime(libraries=None):
    libraries = [] if libraries is None else libraries
    document = {"schema": "hepta.hia.kernel-package-runtime.v1", "affinity": [2],
        "cpuid": [{"cpu": 2, "max_leaf": 7, "ecx": 0, "xcr0": 0, "ebx": 0}],
        "glibc_version": "2.39", "memcpy_path": "/neutral/libc.so.6",
        "memcpy_ifunc_offset": 128, "libraries": libraries}
    rows = ["1000-2000 r-xp 0000 00:01 7 /neutral/libc.so.6"]
    for i, name in enumerate(libraries):
        rows.append(f"{0x3000 + i * 0x2000:x}-{0x4000 + i * 0x2000:x} r-xp 0000 00:01 {8+i} {name}")
    return encoded(document).rstrip(b"\n") + b"\n---ORIGINAL-PROCESS-MAPS---\n" + ("\n".join(rows) + "\n").encode()


class RequestControls(unittest.TestCase):
    def test_data_request_is_not_a_package_or_command_capability(self):
        value = adapter.frozen_request(encoded(ordinary_request()))
        self.assertIs(type(value), dict)
        self.assertIsNot(type(value), profile.PackageReadback)
        self.assertIsNot(type(value), adapter.OwnedCommand)

    def test_loader_or_ifunc_environment_override_rejected(self):
        for name in ("LD_PRELOAD", "LD_LIBRARY_PATH", "GLIBC_TUNABLES", "RUSTFLAGS", "COMPILER_PATH"):
            value = ordinary_request()
            value["environment"][name] = "neutral"
            with self.assertRaises(adapter.CampaignError):
                adapter.frozen_request(encoded(value))

    def test_boolean_cpu_and_missing_tool_not_silently_admitted(self):
        for change in ("bool", "missing"):
            value = ordinary_request()
            if change == "bool":
                value["cpu"] = True
            else:
                del value["tools"]["cxx"]
            with self.assertRaises(adapter.CampaignError):
                adapter.frozen_request(encoded(value))

    def test_request_cannot_add_a_larger_time_or_model_allowance(self):
        for name, value in (("command_seconds", 181), ("model_turns", 4), ("retry", True)):
            request = ordinary_request()
            request[name] = value
            with self.assertRaises(adapter.CampaignError):
                adapter.frozen_request(encoded(request))

    def test_noncanonical_path_or_unproved_host_exclusivity_rejected(self):
        request = ordinary_request()
        request["output_dir"] = "/neutral/../replacement"
        with self.assertRaises(profile.ProfileError):
            adapter.frozen_request(encoded(request))
        request = ordinary_request()
        request["operator_window"]["scope"] = "exclusive host proved"
        with self.assertRaises(adapter.CampaignError):
            adapter.frozen_request(encoded(request))

    def test_duplicate_json_members_and_nonfinite_numbers_rejected(self):
        for raw in (b'{"a":1,"a":2}', b'{"x":NaN}', b'{"x":Infinity}'):
            with self.assertRaises(adapter.CampaignError):
                adapter.strict_json(raw)


class OwnerProjectionControls(unittest.TestCase):
    def check(self, request, original, command):
        result, raw = projection_result(original)
        return adapter._owner_closed(result, original, raw, request, command, adapter.OWNER_SHA256)

    def test_closed_failed_projection_stays_failed_and_cannot_mint_capability(self):
        request, original, command = closed_failure()
        self.assertIs(self.check(request, original, command), False)
        physical = profile._Physical()
        try:
            with self.assertRaises(adapter.CampaignError):
                adapter.OwnedCommand(None, original, b"", b"", physical, True)
        finally:
            physical.close()

    def test_cleanup_boolean_without_kernel_echild_rejected(self):
        request, original, command = closed_failure()
        original["cleanup"]["observed_echild"] = False
        with self.assertRaises(adapter.CampaignError):
            self.check(request, original, command)

    def test_leader_reap_must_match_original_start_identity(self):
        request, original, command = closed_failure()
        original["events"][-1]["start_ticks"] = 6
        with self.assertRaises(adapter.CampaignError):
            self.check(request, original, command)

    def test_missing_reap_or_wrong_command_cannot_be_a_closed_cost(self):
        request, original, command = closed_failure()
        original["events"] = original["events"][:-1]
        with self.assertRaises(adapter.CampaignError):
            self.check(request, original, command)
        request, original, command = closed_failure()
        with self.assertRaises(adapter.CampaignError):
            self.check(request, original, ["/neutral/replacement"])

    def test_unknown_terminal_and_mutated_original_request_rejected(self):
        request, original, command = closed_failure()
        original["status"] = "OWNER_UNCONFIRMED_HOLD"
        with self.assertRaises(adapter.CampaignError):
            self.check(request, original, command)
        request, original, command = closed_failure()
        request["env"]["CHANGED"] = "yes"
        with self.assertRaises(adapter.CampaignError):
            self.check(request, original, command)

    def test_returned_result_must_be_complete_original_receipt(self):
        request, original, command = closed_failure()
        result, raw = projection_result(original)
        result["cleanup"]["complete"] = False
        with self.assertRaises(adapter.CampaignError):
            adapter._owner_closed(result, original, raw, request, command, adapter.OWNER_SHA256)

    def test_deadline_cannot_be_used_as_an_observed_exit(self):
        request, original, command = closed_failure()
        original["status"] = "OWNED_PROCESS_COMPLETED"
        original["returncode"] = 0
        original["events"][-1]["returncode"] = 0
        original["events"][2]["si_status"] = 0
        original["events"][2]["monotonic_ns"] = request["deadline_ns"]
        original["events"][-1]["monotonic_ns"] = request["deadline_ns"] + 1
        result, raw = projection_result(original)
        result["supervisor_returncode"] = 0
        with self.assertRaises(adapter.CampaignError):
            adapter._owner_closed(result, original, raw, request, command, adapter.OWNER_SHA256)


class SampleProjectionControls(unittest.TestCase):
    def scalar_case(self):
        return next(r for r in profile.inventory() if r["mode"] == "scalar" and r["arm"] == "cpp")

    def samples(self, case):
        calls = case["calls_per_batch"]
        return [{"batch": i, "calls": calls, "elapsed_ns": calls * 2,
                 "ns_per_call": 2.0, "checksum": adapter.expected_checksum(case["mode"], case["length"], calls)}
                for i in range(21)]

    def raw(self, rows):
        return b"".join(encoded(r) for r in rows)

    def test_affine_scalar_checksum_matches_independent_small_recurrences(self):
        for count in (1, 2, 3, 17, 257, 4097):
            expected = adapter.SEED
            for i in range(count):
                expected = (expected * 0x9E3779B97F4A7C15 + i) & adapter.MASK
            self.assertEqual(adapter.expected_checksum("scalar", 0, count), expected)

    def test_complete_neutral_samples_remain_only_a_data_projection(self):
        case = self.scalar_case()
        layout, samples = adapter.parse_samples(self.raw(self.samples(case)), case, 2)
        self.assertIsNone(layout)
        self.assertEqual(len(samples), 21)
        self.assertIs(type(samples), list)

    def test_truncated_and_reordered_samples_rejected(self):
        case = self.scalar_case()
        rows = self.samples(case)
        for raw in (self.raw(rows)[:-1], self.raw(rows[:-1]), self.raw(list(reversed(rows)))):
            with self.assertRaises(adapter.CampaignError):
                adapter.parse_samples(raw, case, 2)

    def test_checksum_boolean_and_timing_division_cannot_self_certify(self):
        case = self.scalar_case()
        for key, value in (("checksum", 0), ("calls", True), ("elapsed_ns", True), ("ns_per_call", 3.0)):
            rows = self.samples(case)
            rows[0][key] = value
            with self.assertRaises(adapter.CampaignError):
                adapter.parse_samples(self.raw(rows), case, 2)

    def test_controlled_layout_must_keep_exact_original_gap_and_cpu(self):
        case = next(r for r in profile.inventory() if r["phase"] == "controlled-layout" and r["mode"] == "copy")
        fake = {"record": "layout", "schema": "hia.kernel-layout.phase0.v1", "mode": "copy",
                "length": case["length"], "gap": case["gap"], "address_order": case["address_order"],
                "arena_allocated_before_dlopen": True, "validation_only": False, "cpu": 3,
                "arena_bytes": 262144, "page_bytes": 4096, "relative_offsets": [1, 16]}
        with self.assertRaises(adapter.CampaignError):
            adapter.parse_samples(self.raw([fake, *self.samples(case)]), case, 2)


class NativeReportControls(unittest.TestCase):
    def test_summary_five_without_original_image_and_validation_is_refused(self):
        source = (ROOT / "examples/hia_verified_kernels/multiply_add.hepta").read_bytes()
        artifact = b"\x7fELFneutral ordinary data; not an executable image"
        case = next(r for r in profile.inventory() if r["arm"] == "scalar-verified")
        packed = {"attached_prover": {"sha256": "3" * 64}}
        data = {"schema": "hepta.hia.verified-scalar-build.v1", "selected_strategy": "scalar",
                "ok": True, "export": "multiply_add",
                "source_identity": {"supplied_safe_core_prover_sha256": "3" * 64},
                "machine_proof": {"obligations_proven": 5},
                "artifact_sha256": sha256(artifact).hexdigest(), "artifact_bytes": len(artifact),
                "core_sha256": sha256(adapter.canonical(json.loads(source))).hexdigest()}
        with self.assertRaises(adapter.CampaignError):
            adapter.inspect_native_report(encoded(data), case, artifact, source, packed)

    def test_no_original_builder_marker_or_unbounded_expansion_is_accepted(self):
        for raw in (b"\x7fELFdata", b"\x7fELF" + b"HIAECP01" + struct.pack("<Q", 1 << 40)):
            with self.assertRaises(adapter.CampaignError):
                adapter.unpack_builder(raw)

    def test_short_or_non_elf_file_is_not_a_function_binding(self):
        for raw in (b"ordinary bytes", b"\x7fELF", b"\x7fELF\x02\x01\x01" + b"\0" * 57):
            with self.assertRaises(adapter.CampaignError):
                adapter.elf_function(raw, "multiply_add")

    def test_benchmark_adapter_imports_no_python_kernel_generator(self):
        import ast
        syntax = ast.parse((ROOT / "tools/benchmark_hia_kernel_package.py").read_bytes())
        names = [node.module or "" for node in ast.walk(syntax) if isinstance(node, ast.ImportFrom)]
        names += [alias.name for node in ast.walk(syntax) if isinstance(node, ast.Import) for alias in node.names]
        self.assertFalse(any(name.startswith(("hepta.hia_program_native", "hepta.hia_verified_kernel",
                                             "hepta.hia_verified_simd")) for name in names))


class RuntimeProjectionControls(unittest.TestCase):
    def test_neutral_map_projection_has_no_execution_or_package_authority(self):
        data, rows, isa = adapter.runtime_projection(neutral_runtime(), [], 2)
        self.assertEqual(isa, "sse2")
        self.assertEqual(rows[0]["inode"], 7)
        self.assertIs(type(data), dict)
        self.assertIsNot(type(data), profile.PackageReadback)

    def test_expected_library_must_have_an_original_file_mapping(self):
        raw = neutral_runtime(["/neutral/lib.so"])
        raw = raw.replace(b"3000-4000 r-xp 0000 00:01 8 /neutral/lib.so\n", b"")
        with self.assertRaises(adapter.CampaignError):
            adapter.runtime_projection(raw, ["/neutral/lib.so"], 2)

    def test_deleted_or_truncated_maps_not_admitted(self):
        for raw in (neutral_runtime().replace(b"/neutral/libc.so.6", b"/neutral/libc.so.6 (deleted)"),
                    neutral_runtime()[:-1]):
            with self.assertRaises(adapter.CampaignError):
                adapter.runtime_projection(raw, [], 2)

    def test_changed_affinity_and_injected_libraries_not_admitted(self):
        with self.assertRaises(adapter.CampaignError):
            adapter.runtime_projection(neutral_runtime(), [], 3)
        with self.assertRaises(adapter.CampaignError):
            adapter.runtime_projection(neutral_runtime(), ["/neutral/not-original.so"], 2)


class OrdinaryFileAndCostControls(unittest.TestCase):
    def test_authored_receipt_same_bytes_new_inode_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "ordinary-data"
            authored = adapter._create(path, b"neutral")
            replacement = root / "replacement"
            replacement.write_bytes(b"neutral")
            os.replace(replacement, path)
            physical = profile._Physical()
            try:
                with self.assertRaises(adapter.CampaignError):
                    adapter._Campaign.capture(SimpleNamespace(physical=physical), path,
                        expected=profile.pin(b"neutral"), authored=authored)
            finally:
                physical.close()

    def test_authored_ordinary_file_binding_requires_original_descriptor_tuple(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ordinary-data"
            authored = adapter._create(path, b"neutral")
            physical = profile._Physical()
            try:
                raw = adapter._Campaign.capture(SimpleNamespace(physical=physical), path,
                    expected=profile.pin(b"neutral"), authored=authored, retain=True)
                self.assertEqual(raw, b"neutral")
                self.assertEqual(list(physical.files[str(path)].physical), authored["physical"])
            finally:
                physical.close()

    def test_journal_keeps_original_unknown_and_writes_only_changed_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            # This is only the ordinary journal serializer, not a campaign or
            # a fabricated package/command capability.
            data = SimpleNamespace(output=Path(tmp), raw=b"neutral request",
                report={"status": "UNSETTLED", "cases": [{"key": ["neutral", 0], "status": "UNKNOWN"},
                                                       {"key": ["neutral", 1], "status": "NOT_ATTEMPTED"}],
                        "commands": [], "complete_economic_cost": None},
                _saved_rows={}, _saved_commands={}, _saved_fields={}, _journal_sequence=0)
            adapter._Campaign.save(data)
            first = (data.output / "projection-00000.json").read_bytes()
            data.report["cases"][0]["status"] = "FAILED"
            adapter._Campaign.save(data)
            second = json.loads((data.output / "projection-00001.json").read_bytes())
            self.assertEqual((data.output / "projection-00000.json").read_bytes(), first)
            self.assertEqual(len(second["cases"]), 1)
            self.assertEqual(second["cases"][0]["index"], 0)
            self.assertEqual(json.loads(first)["cases"][0]["value"]["status"], "UNKNOWN")

    def test_nested_original_command_and_observer_spans_count_once(self):
        result = adapter.interval_union([{"start_ns": 10, "end_ns": 100},
                                         {"start_ns": 20, "end_ns": 70},
                                         {"start_ns": 90, "end_ns": 120},
                                         {"start_ns": 150, "end_ns": 160}])
        self.assertEqual(result["covered_ns"], 120)
        self.assertEqual(result["intervals"], [{"start_ns": 10, "end_ns": 120}, {"start_ns": 150, "end_ns": 160}])
        self.assertIsNone(result["complete_economic_cost"])

    def test_missing_endpoint_is_not_filled_from_deadline(self):
        for row in ({"start_ns": 1, "end_ns": None}, {"start_ns": 10, "end_ns": 9},
                    {"start_ns": True, "end_ns": 10}):
            with self.assertRaises(adapter.CampaignError):
                adapter.interval_union([row])

    def test_all_original_source_dependencies_have_exact_frozen_bytes(self):
        for relative, expected in adapter.FROZEN_INPUTS.items():
            raw = (ROOT / relative).read_bytes()
            self.assertEqual(profile.pin(raw), expected, relative)


if __name__ == "__main__":
    unittest.main()
