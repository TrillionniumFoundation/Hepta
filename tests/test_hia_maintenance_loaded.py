"""Independent loaded-observer controls, distinct from same-MCP qualification.

Native controls require HIA_MAINTENANCE_LOADED_FIXTURES pointing to the three
exact scalar_add members of the already verified historical formal archive,
plus their complete canonical Core serialization. No emitter/compiler is used.
Fault injection below causes real file/mapping changes or a checker UNKNOWN;
it never manufactures a successful validation, mapping or native result.
"""
from __future__ import annotations

from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from tools import hia_maintenance_loaded as loaded

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ROOT = os.environ.get("HIA_MAINTENANCE_LOADED_FIXTURES")
CONTROL_ROOT = os.environ.get("HIA_MAINTENANCE_LOADED_CONTROL_OUTPUT")
PINS = {
    "source.core.hepta": (1131, "a4b603a4aab5b62e90b8109290f2e69d7310d36cd4188be54f5985cc83185db3"),
    "program.json": (427, "18e87ce97ca8473508ccf95b8554aec10c04ebd2f8df2b3a77af627a1595ee8a"),
    "candidate.o": (992, "59f74cdcf2ffe1690c5b61913c6521b1e8d1e37178a3298cdfe532b999037158"),
    "candidate.so": (13720, "9f18eeff48339f49d4699513966e5b354a4a478725f2f7c84eda4f0bff584686"),
}


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def request():
    # Same 64 original finite scalar cases, including both unsigned boundaries.
    values = (0, 1, 127, 255, 65535, 2**31 - 1, 2**31, 2**32 - 1)
    return {
        "schema": loaded.SCHEMA,
        "program_sha256": PINS["program.json"][1], "object_sha256": PINS["candidate.o"][1],
        "final_sha256": PINS["candidate.so"][1],
        "export_abi": {"function": "calculate", "params": ["u32", "u32"], "returns": ["u32"]},
        "cases": [{"function": "calculate", "arguments": [a, b],
                   "expected": {"status": "returned", "values": [(a + b) & 0xffffffff]}}
                  for a in values for b in values],
        "repetitions": 1, "original_deadline_ns": time.monotonic_ns() + loaded.NATIVE_WALL_NS,
        "original_boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
        "affinity": sorted(os.sched_getaffinity(0)),
        # Deliberate untrusted association claims; the observer must never
        # certify adoption/parent merely because these strings were supplied.
        "parent_binding_sha256": sha256(b"UNAUTHENTICATED_TEST_PARENT").hexdigest(),
        "mcp_adoption_receipt_sha256": sha256(b"UNAUTHENTICATED_TEST_ADOPTION").hexdigest(),
    }


class LoadedRequestControls(unittest.TestCase):
    def test_complete_typed_finite_scalar_request(self):
        r = request()
        self.assertIs(loaded.checked_request(r), r)
        self.assertEqual(len(r["cases"]), 64)

    def test_bool_is_not_an_integer_argument_counter_or_cpu(self):
        mutations = (
            lambda r: r.update(repetitions=True),
            lambda r: r.update(original_deadline_ns=True),
            lambda r: r.update(affinity=[True]),
            lambda r: r["cases"][0]["arguments"].__setitem__(0, True),
            lambda r: r["cases"][0]["expected"]["values"].__setitem__(0, True),
        )
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                r = request(); mutate(r)
                with self.assertRaises(ValueError): loaded.checked_request(r)

    def test_bool_abi_requires_bool_not_one(self):
        r = request(); r["export_abi"] = {"function": "calculate", "params": ["bool"], "returns": ["bool"]}
        r["cases"] = [{"function": "calculate", "arguments": [True], "expected": {"status": "returned", "values": [False]}}]
        loaded.checked_request(r)
        r["cases"][0]["arguments"] = [1]
        with self.assertRaises(ValueError): loaded.checked_request(r)

    def test_unknown_outcomes_and_partial_or_extended_case_shapes_refuse(self):
        mutations = (
            lambda r: r["cases"][0]["expected"].update(status="unknown"),
            lambda r: r["cases"][0]["expected"].update(values=[]),
            lambda r: r["cases"][0].update(untrusted_pass=True),
            lambda r: r["cases"][0]["arguments"].pop(),
            lambda r: r.update(extra_allowance_ns=1),
        )
        for mutate in mutations:
            r = request(); mutate(r)
            with self.assertRaises(ValueError): loaded.checked_request(r)

    def test_unknown_abi_or_out_of_range_values_never_reach_native(self):
        mutations = (
            lambda r: r["export_abi"]["params"].__setitem__(0, "pointer"),
            lambda r: r["export_abi"].update(function="invalid/path"),
            lambda r: r["export_abi"].update(returns=["u64"]),
            lambda r: r["cases"][0]["arguments"].__setitem__(0, -1),
            lambda r: r["cases"][0]["arguments"].__setitem__(0, 1 << 32),
        )
        for mutate in mutations:
            r = request(); mutate(r)
            with self.assertRaises(ValueError): loaded.checked_request(r)

    def test_case_and_repetition_limits_are_not_relaxed(self):
        for mutate in (lambda r: r.update(repetitions=10001), lambda r: r.update(cases=[]),
                       lambda r: r.update(cases=r["cases"] * 9), lambda r: r.update(affinity=[])):
            r = request(); mutate(r)
            with self.assertRaises(ValueError): loaded.checked_request(r)


def child(case_root, mode):
    """An owned test child; all injected mutations remain in its new directory."""
    import errno
    import ctypes
    from hepta import hia_native_differential as differential
    from hepta import hia_safe_core_loaded as binding
    if mode == "preloaded_solver":
        # Preserve the original v1 harness failure as a deliberate refusal
        # control. Every positive path lets the real monitor import Z3 first.
        import z3
    from hepta import hia_safe_core as safe

    root = Path(case_root)
    r = json.loads((root / "request.json").read_bytes())
    program = (root / "program.json").read_bytes()
    obj, final = (root / "candidate.o").read_bytes(), (root / "candidate.so").read_bytes()
    resource.setrlimit(resource.RLIMIT_AS, (loaded.MEMORY_BYTES, loaded.MEMORY_BYTES))
    if mode == "wrong_memory":
        resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    descriptors, map_calls = [], []
    observed = {"scope": "observer component control; same-MCP qualification is false",
                "fault_mode": mode, "source_sha256": sha256(Path(loaded.__file__).read_bytes()).hexdigest(),
                "accepted": False, "before_pin_file_mutated": False, "live_mapping_mutated": False,
                "solver_unknown_injected": mode == "solver_unknown"}
    original_pin, original_bind = differential._pin_native_artifact, binding.bind_loaded_safe_core_artifact

    def pin(path, **kwargs):
        if mode == "before_pin_mutation":
            raw = Path(path).read_bytes(); changed = raw[:-1] + bytes([raw[-1] ^ 1])
            Path(path).chmod(0o600); Path(path).write_bytes(changed); Path(path).chmod(0o400)
            observed["before_pin_file_mutated"] = True
            observed["mutated_file_sha256"] = sha256(changed).hexdigest()
        result = original_pin(path, **kwargs)
        info = os.fstat(result[2])
        descriptors.append({"fd": result[2], "device": info.st_dev, "inode": info.st_ino})
        return result

    def bind(*args, **kwargs):
        map_calls.append(True)
        if mode == "live_cow_mutation" and len(map_calls) == 2:
            entry = args[4]
            address = ctypes.cast(entry, ctypes.c_void_p).value
            pagesize = os.sysconf("SC_PAGE_SIZE"); base = address & ~(pagesize - 1)
            libc = ctypes.CDLL(None, use_errno=True)
            libc.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
            libc.mprotect.restype = ctypes.c_int
            if libc.mprotect(base, pagesize, 7) != 0: raise OSError(ctypes.get_errno(), "test mprotect RWX refused")
            try:
                byte = ctypes.c_ubyte.from_address(address); byte.value ^= 1
            finally:
                if libc.mprotect(base, pagesize, 5) != 0: raise OSError(ctypes.get_errno(), "test mprotect RX restore refused")
            observed["live_mapping_mutated"] = True
        return original_bind(*args, **kwargs)

    try:
        with ExitStack() as stack:
            stack.enter_context(mock.patch.object(differential, "_pin_native_artifact", pin))
            stack.enter_context(mock.patch.object(binding, "bind_loaded_safe_core_artifact", bind))
            if mode == "solver_unknown":
                # A refusal injection only; never a fabricated successful
                # checker report or a changed Z3 loaded-source admission.
                stack.enter_context(mock.patch.object(safe, "validate_safe_core_artifact",
                    side_effect=safe.SafeCoreRejected("injected solver unknown; no completed proof",
                                                      validation={"status": "unknown", "complete": False})))
            if mode.startswith("validation_return_"):
                invalid = {"ok": True, "complete": True, "status": "smt_validated"}
                suffix = mode.removeprefix("validation_return_")
                if suffix in {"unknown", "refuted"}: invalid["status"] = suffix
                elif suffix == "false": invalid["ok"] = False
                elif suffix == "integer": invalid["ok"] = 1
                elif suffix == "complete_integer": invalid["complete"] = 1
                else: raise AssertionError("unregistered negative returned-validation control")
                stack.enter_context(mock.patch.object(safe, "validate_safe_core_artifact", return_value=invalid))
            report = loaded.observe(r, program, obj, final, root / "observed")
            observed.update(accepted=True, status=report["status"], native_calls=report["native_calls"],
                            report=report)
    except Exception as error:
        observed.update(error_type=type(error).__name__, error=str(error))
    observed["binding_calls"] = len(map_calls)
    observed["transferred_descriptors"] = len(descriptors)
    observations = []
    maps = Path("/proc/self/maps").read_text()
    for row in descriptors:
        try:
            os.fstat(row["fd"]); closed = False
        except OSError as error:
            closed = error.errno == errno.EBADF
        target = (os.major(row["device"]), os.minor(row["device"]), row["inode"])
        live = []
        for line in maps.splitlines():
            fields = line.split(None, 5)
            major, minor = (int(value, 16) for value in fields[3].split(":"))
            if (major, minor, int(fields[4])) == target:
                live.append({"permissions": fields[1], "offset": fields[2]})
        observations.append({"closed": closed, "remaining_mappings": live})
    observed["descriptor_observations"] = observations
    observed["all_transferred_descriptors_closed"] = all(row["closed"] for row in observations)
    observed["all_candidate_mappings_released"] = all(not row["remaining_mappings"] for row in observations)
    (root / "CHILD-RESULT.json").write_bytes(encoded(observed) + b"\n")
    return 0


@unittest.skipUnless(FIXTURE_ROOT, "explicit historical scalar ELF fixture directory required")
class LoadedNativeControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = Path(FIXTURE_ROOT).resolve(strict=True)
        cls.raw = {name: (cls.fixture / name).read_bytes() for name in PINS}
        for name, raw in cls.raw.items():
            if (len(raw), sha256(raw).hexdigest()) != PINS[name]:
                raise AssertionError("historical fixture complete bytes differ: " + name)
        if json.loads(cls.raw["source.core.hepta"]) != json.loads(cls.raw["program.json"]):
            raise AssertionError("canonical complete Core changed semantic fields")
        if CONTROL_ROOT:
            cls.controls = Path(CONTROL_ROOT).resolve(strict=True)
        else:
            cls.controls = Path(tempfile.mkdtemp(prefix="hia-loaded-controls-"))

    def run_control(self, *, mode="normal", mutate=None, program=None, obj=None, final=None):
        directory = Path(tempfile.mkdtemp(prefix=self._testMethodName + "-", dir=self.controls))
        r = request()
        inputs = {"program.json": self.raw["program.json"] if program is None else program,
                  "candidate.o": self.raw["candidate.o"] if obj is None else obj,
                  "candidate.so": self.raw["candidate.so"] if final is None else final}
        if mutate is not None: mutate(r)
        (directory / "request.json").write_bytes(encoded(r) + b"\n")
        for name, raw in inputs.items():
            (directory / name).write_bytes(raw); (directory / name).chmod(0o400)
        argv = [sys.executable, "-B", "-m", "tests.test_hia_maintenance_loaded", "--observe-child", str(directory), mode]
        started = time.monotonic_ns()
        process = subprocess.Popen(argv, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        timed_out = False
        try:
            stdout, stderr = process.communicate(timeout=max(0.001, (r["original_deadline_ns"] - time.monotonic_ns()) / 1e9)
                                                 if r["original_deadline_ns"] > started else 10)
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(process.pid, signal.SIGKILL)
            stdout, stderr = process.communicate(timeout=3)
        ended = time.monotonic_ns()
        (directory / "stdout").write_bytes(stdout); (directory / "stderr").write_bytes(stderr)
        try:
            os.waitpid(process.pid, os.WNOHANG); echild = False
        except ChildProcessError:
            echild = True
        owner = {"returncode": process.returncode, "timed_out": timed_out,
                 "started_ns": started, "ended_ns": ended, "elapsed_ns": ended - started,
                 "work_limit_ns": loaded.NATIVE_WALL_NS, "cleanup_limit_ns": 3_000_000_000,
                 "child_reaped_echild": echild, "stdout_bytes": len(stdout), "stderr_bytes": len(stderr)}
        (directory / "OWNER.json").write_bytes(encoded(owner) + b"\n")
        self.assertFalse(timed_out, (directory, owner, stderr.decode(errors="replace")))
        self.assertEqual(process.returncode, 0, (directory, stderr.decode(errors="replace")))
        self.assertTrue(echild)
        self.assertEqual(stderr, b"", (directory, stderr.decode(errors="replace")))
        result = json.loads((directory / "CHILD-RESULT.json").read_bytes())
        self.assertTrue(result["all_transferred_descriptors_closed"], result)
        self.assertTrue(result["all_candidate_mappings_released"], result)
        for name, raw in inputs.items(): self.assertEqual((directory / name).read_bytes(), raw)
        return r, result, directory

    def test_actual_original_64_calls_bind_both_elfs_and_release_resources(self):
        r, result, directory = self.run_control()
        self.assertTrue(result["accepted"], result)
        report = result["report"]
        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["native_calls"], 64)
        self.assertEqual(report["loaded_before"], report["loaded_after"])
        self.assertEqual(report["subject"]["object_sha256"], PINS["candidate.o"][1])
        self.assertEqual(report["subject"]["final_sha256"], PINS["candidate.so"][1])
        self.assertEqual(report["original_deadline_ns"], r["original_deadline_ns"])
        self.assertEqual(report["effective_native_deadline_ns"], min(r["original_deadline_ns"], report["started_ns"] + loaded.NATIVE_WALL_NS))
        self.assertTrue(report["resources_closed"])
        self.assertTrue(report["validation"]["ok"])
        self.assertTrue(report["validation"]["complete"])
        self.assertFalse(report["adoption_authenticated_by_this_observer"])
        self.assertFalse(report["normal_generation_lease_path_exercised"])
        self.assertFalse(report["end_to_end_budget_established"])
        self.assertEqual(result["transferred_descriptors"], 1)
        self.assertEqual(result["binding_calls"], 2)
        self.assertEqual(json.loads((directory / "observed/RESULT.json").read_bytes()), report)

    def test_wrong_expected_value_is_actual_incorrect_result(self):
        _, result, _ = self.run_control(mutate=lambda r: r["cases"][0]["expected"]["values"].__setitem__(0, 1))
        self.assertTrue(result["accepted"], result)
        self.assertEqual(result["status"], "incorrect")
        self.assertEqual(result["native_calls"], 64)
        self.assertFalse(result["report"]["finite_cases_passed"])

    def test_noncanonical_original_text_is_not_silently_rewritten(self):
        _, result, _ = self.run_control(program=self.raw["source.core.hepta"],
            mutate=lambda r: r.update(program_sha256=PINS["source.core.hepta"][1]))
        self.assertFalse(result["accepted"])
        self.assertIn("complete canonical Core bytes", result["error"])
        self.assertEqual(result["transferred_descriptors"], 0)

    def test_actual_input_hash_tamper_never_reaches_pin(self):
        changed = self.raw["candidate.so"][:-1] + bytes([self.raw["candidate.so"][-1] ^ 1])
        _, result, _ = self.run_control(final=changed)
        self.assertFalse(result["accepted"])
        self.assertIn("complete subject bytes differ", result["error"])
        self.assertEqual(result["transferred_descriptors"], 0)

    def test_rebinding_hash_of_bad_elf_does_not_replace_fresh_checker(self):
        changed = b"X" + self.raw["candidate.so"][1:]
        _, result, _ = self.run_control(final=changed, mutate=lambda r: r.update(final_sha256=sha256(changed).hexdigest()))
        self.assertFalse(result["accepted"])
        self.assertEqual(result["transferred_descriptors"], 0)

    def test_wrong_public_abi_cannot_call_a_different_export(self):
        def mutate(r):
            r["export_abi"]["function"] = "other"
            for case in r["cases"]: case["function"] = "other"
        _, result, _ = self.run_control(mutate=mutate)
        self.assertFalse(result["accepted"])
        self.assertIn("Core and public scalar ABI differ", result["error"])
        self.assertEqual(result["binding_calls"], 0)

    def test_solver_unknown_cannot_load_or_claim_semantic_refusal(self):
        _, result, _ = self.run_control(mode="solver_unknown")
        self.assertFalse(result["accepted"])
        self.assertTrue(result["solver_unknown_injected"])
        self.assertIn("unknown", result["error"].lower())
        self.assertEqual(result["transferred_descriptors"], 0)
        self.assertEqual(result["binding_calls"], 0)

    def test_preloaded_solver_is_still_rejected_by_original_identity_monitor(self):
        _, result, _ = self.run_control(mode="preloaded_solver")
        self.assertFalse(result["accepted"])
        self.assertIn("Z3 was imported before controlled admission", result["error"])
        self.assertEqual(result["transferred_descriptors"], 0)

    def test_returned_unknown_refuted_or_nonboolean_flags_never_authorize_load(self):
        for kind in ("unknown", "refuted", "false", "integer", "complete_integer"):
            with self.subTest(kind=kind):
                _, result, _ = self.run_control(mode="validation_return_" + kind)
                self.assertFalse(result["accepted"])
                self.assertIn("fresh checker did not establish complete exact-image validation", result["error"])
                self.assertEqual(result["transferred_descriptors"], 0)
                self.assertEqual(result["binding_calls"], 0)

    def test_actual_pre_pin_file_mutation_refuses_and_closes_transferred_fd(self):
        _, result, _ = self.run_control(mode="before_pin_mutation")
        self.assertFalse(result["accepted"])
        self.assertTrue(result["before_pin_file_mutated"])
        self.assertIn("image changed before sealing", result["error"])
        self.assertEqual(result["transferred_descriptors"], 1)
        self.assertEqual(result["binding_calls"], 0)

    def test_actual_live_cow_byte_change_is_detected_after_calls_and_unmapped(self):
        _, result, _ = self.run_control(mode="live_cow_mutation")
        self.assertFalse(result["accepted"])
        self.assertTrue(result["live_mapping_mutated"], result)
        self.assertIn("actual executable mapping bytes differ", result["error"])
        self.assertEqual(result["binding_calls"], 2)
        self.assertEqual(result["transferred_descriptors"], 1)

    def test_expired_original_deadline_refuses_before_validation(self):
        _, result, _ = self.run_control(mutate=lambda r: r.update(original_deadline_ns=time.monotonic_ns() - 1))
        self.assertFalse(result["accepted"])
        self.assertIn("original allowance expired", result["error"])
        self.assertEqual(result["transferred_descriptors"], 0)

    def test_wrong_original_boot_and_affinity_refuse(self):
        for mutate in (lambda r: r.update(original_boot_id="another-boot"),
                       lambda r: r.update(affinity=[max(r["affinity"]) + 1])):
            _, result, _ = self.run_control(mutate=mutate)
            self.assertFalse(result["accepted"])
            self.assertIn("actual host/boot/ISA/affinity differs", result["error"])
            self.assertEqual(result["transferred_descriptors"], 0)

    def test_original_memory_limit_is_required(self):
        _, result, _ = self.run_control(mode="wrong_memory")
        self.assertFalse(result["accepted"])
        self.assertIn("original 512 MiB process limit", result["error"])
        self.assertEqual(result["transferred_descriptors"], 0)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--observe-child":
        raise SystemExit(child(sys.argv[2], sys.argv[3]))
    unittest.main()
