"""Actual historical-ELF controls for the independent batch observer only.

Four distinct Core module names describe the same historical scalar-add
machine bytes. This deliberately neutral fixture is not a maintenance task,
adoption opportunity, model run or qualification of the installed parent.
Every successful native validation and call below uses the real checker/ELF.
"""
from __future__ import annotations

from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import sys
import tempfile
import time
import unittest
from unittest import mock

from tools import hia_maintenance_audit_loaded as audit
from tools.hia_maintenance_evidence import encoded

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = os.environ.get("HIA_MAINTENANCE_LOADED_FIXTURES")
CONTROLS = os.environ.get("HIA_MAINTENANCE_AUDIT_CONTROL_OUTPUT")
PINS = {
    "program.json": (427, "18e87ce97ca8473508ccf95b8554aec10c04ebd2f8df2b3a77af627a1595ee8a"),
    "candidate.o": (992, "59f74cdcf2ffe1690c5b61913c6521b1e8d1e37178a3298cdfe532b999037158"),
    "candidate.so": (13720, "9f18eeff48339f49d4699513966e5b354a4a478725f2f7c84eda4f0bff584686"),
}


def request():
    values = (0, 1, 127, 255, 65535, 2**31 - 1, 2**31, 2**32 - 1)
    cases = [{"function": "calculate", "arguments": [a, b],
              "expected": {"status": "returned", "values": [(a + b) & 0xffffffff]}}
             for a in values for b in values]
    now = time.monotonic_ns()
    return {"schema": audit.SCHEMA,
        "variants": [{"id": name, **{field: sha256((name + field).encode()).hexdigest()
                                     for field in audit.FILES}} for name in audit.VARIANTS],
        "export_abi": {"function": "calculate", "params": ["u32", "u32"], "returns": ["u32"]},
        "oracle_cases": cases, "workload_cases": deepcopy(cases), "repetitions": 1,
        "original_deadline_ns": now + 180_000_000_000,
        "native_deadline_ns": now + audit.NATIVE_NS, "native_allowance_ns": audit.NATIVE_NS,
        "original_boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
        "affinity": sorted(os.sched_getaffinity(0)),
        **{key: sha256(("UNAUTHENTICATED_CONTROL_" + key).encode()).hexdigest()
           for key in ("parent_binding_sha256", "registration_sha256", "submissions_sha256")}}


class RequestControls(unittest.TestCase):
    def test_complete_domain_and_original_remainder(self):
        r = request()
        self.assertIs(audit.checked_request(r), r)

    def test_no_missing_duplicate_reordered_or_extra_domain_member(self):
        changes = (lambda r: r["variants"].pop(),
                   lambda r: r["variants"].reverse(),
                   lambda r: r["variants"].append(deepcopy(r["variants"][-1])),
                   lambda r: r["variants"][1].update(program_sha256=r["variants"][0]["program_sha256"]),
                   lambda r: r["variants"][2].update(id="candidate.8"))
        for change in changes:
            r = request(); change(r)
            with self.assertRaises(ValueError): audit.checked_request(r)

    def test_no_additional_allowance_partial_identity_or_boolean_counter(self):
        changes = (lambda r: r.update(native_allowance_ns=audit.NATIVE_NS + 1),
                   lambda r: r.update(native_deadline_ns=r["original_deadline_ns"] + 1),
                   lambda r: r.update(native_deadline_ns=True),
                   lambda r: r.update(native_allowance_ns=True),
                   lambda r: r.update(affinity=[True]),
                   lambda r: r.update(repetitions=True),
                   lambda r: r.update(extra_allowance=1),
                   lambda r: r.update(registration_sha256="0" * 64),
                   lambda r: r["variants"][2].update(final_sha256="short"))
        for change in changes:
            r = request(); change(r)
            with self.assertRaises(ValueError): audit.checked_request(r)

    def test_oracle_and_workload_both_require_complete_typed_returns(self):
        for key in ("oracle_cases", "workload_cases"):
            for change in (lambda r: r[key][0]["expected"].update(status="unknown"),
                           lambda r: r[key][0]["arguments"].__setitem__(0, True),
                           lambda r: r.update({key: []})):
                r = request(); change(r)
                with self.assertRaises(ValueError): audit.checked_request(r)


def child(root_path, mode):
    """Fault injection only refuses or changes real bytes; no success mocks."""
    import ctypes
    import errno
    from hepta import hia_native_differential as differential
    from hepta import hia_safe_core as safe
    root = Path(root_path)
    r = json.loads((root / "request.json").read_bytes())
    resource.setrlimit(resource.RLIMIT_AS, (audit.MEMORY_BYTES, audit.MEMORY_BYTES))
    if mode == "wrong_memory":
        resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    descriptors, validations, calls = [], [], []
    original_pin, original_validate, original_call = (
        differential._pin_native_artifact, safe.validate_safe_core_artifact, audit.call_workload)
    observed = {"scope": "historical ELF component control; no task or same-parent qualification",
                "mode": mode, "accepted": False, "live_bytes_mutated": False,
                "original_bytes_mutated": False}

    def pin(*args, **kwargs):
        result = original_pin(*args, **kwargs)
        info = os.fstat(result[2])
        descriptors.append((result[2], info.st_dev, info.st_ino))
        return result

    def validate(*args, **kwargs):
        validations.append(True)
        if mode == "third_checker_unknown" and len(validations) == 3:
            return {"status": "unknown", "ok": False, "complete": False}
        return original_validate(*args, **kwargs)

    def call(function, *args, **kwargs):
        value = original_call(function, *args, **kwargs)
        calls.append(value)
        if mode == "actual_cow_after_first_block" and len(calls) == 8:
            address = ctypes.cast(function, ctypes.c_void_p).value
            pagesize = os.sysconf("SC_PAGE_SIZE"); base = address & ~(pagesize - 1)
            libc = ctypes.CDLL(None, use_errno=True)
            libc.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
            libc.mprotect.restype = ctypes.c_int
            if libc.mprotect(base, pagesize, 7) != 0:
                raise OSError(ctypes.get_errno(), "control mprotect RWX refused")
            try:
                byte = ctypes.c_ubyte.from_address(address); byte.value ^= 1
            finally:
                if libc.mprotect(base, pagesize, 5) != 0:
                    raise OSError(ctypes.get_errno(), "control mprotect RX restore refused")
            observed["live_bytes_mutated"] = True
        if mode == "original_changes_after_all_calls" and len(calls) == 52:
            path = root / "inputs" / "candidate.2" / "candidate.o"
            raw = path.read_bytes(); path.chmod(0o600)
            path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1])); path.chmod(0o400)
            observed["original_bytes_mutated"] = True
        return value

    try:
        with ExitStack() as stack:
            stack.enter_context(mock.patch.object(differential, "_pin_native_artifact", pin))
            stack.enter_context(mock.patch.object(safe, "validate_safe_core_artifact", validate))
            stack.enter_context(mock.patch.object(audit, "call_workload", call))
            report = audit.observe(r, root / "inputs", root / "observed")
            observed.update(accepted=True, report=report)
    except BaseException as error:
        observed.update(error={"type": type(error).__name__, "message": str(error)})
    maps = Path("/proc/self/maps").read_text().splitlines()
    observations = []
    for fd, device, inode in descriptors:
        try:
            os.fstat(fd); closed = False
        except OSError as error:
            closed = error.errno == errno.EBADF
        live = []
        for line in maps:
            fields = line.split()
            if len(fields) >= 5:
                major, minor = (int(x, 16) for x in fields[3].split(":"))
                if (major, minor, int(fields[4])) == (os.major(device), os.minor(device), inode):
                    live.append(line)
        observations.append({"fd_closed": closed, "live_maps": live})
    observed.update(transferred_descriptors=len(descriptors), descriptor_observations=observations,
                    actual_checker_calls=len(validations), actual_workload_calls=len(calls))
    result = root / "observed" / "RESULT.json"
    if result.is_file():
        observed["retained_report"] = json.loads(result.read_bytes())
    (root / "CHILD-RESULT.json").write_bytes(encoded(observed) + b"\n")


@unittest.skipUnless(FIXTURES, "explicit previously verified historical ELF fixture required")
class NativeControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = {}
        for name, (size, digest) in PINS.items():
            raw = (Path(FIXTURES) / name).read_bytes()
            if len(raw) != size or sha256(raw).hexdigest() != digest:
                raise ValueError("historical fixture bytes differ: " + name)
            cls.original[name] = raw
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-audit-controls-") if not CONTROLS else None
        cls.output = Path(CONTROLS or cls.temporary.name).absolute()
        cls.output.mkdir(exist_ok=True, parents=True)

    @classmethod
    def tearDownClass(cls):
        if cls.temporary is not None: cls.temporary.cleanup()

    def run_case(self, mode):
        from tools.hia_selfhost_process_owner import run_owned
        root = Path(tempfile.mkdtemp(prefix=self._testMethodName + "-", dir=self.output))
        (root / "inputs").mkdir()
        r = request()
        for index, name in enumerate(audit.VARIANTS):
            destination = root / "inputs" / name; destination.mkdir()
            program = json.loads(self.original["program.json"])
            program["module"] = "independent_batch_control_" + str(index)
            for field, filename in audit.FILES.items():
                raw = encoded(program) if filename == "program.json" else self.original[filename]
                (destination / filename).write_bytes(raw)
                (destination / filename).chmod(0o400)
                r["variants"][index][field] = sha256(raw).hexdigest()
        if mode == "third_subject_changed":
            path = root / "inputs" / "candidate.2" / "candidate.o"
            raw = path.read_bytes(); path.chmod(0o600)
            path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1])); path.chmod(0o400)
        elif mode == "wrong_oracle":
            r["oracle_cases"][0]["expected"]["values"][0] = 1
        elif mode == "expired":
            r["native_deadline_ns"] = time.monotonic_ns() - 1
        elif mode == "renewed":
            r["native_deadline_ns"] = time.monotonic_ns() + audit.NATIVE_NS * 2
        elif mode == "wrong_boot":
            r["original_boot_id"] = "different-boot"
        (root / "request.json").write_bytes(encoded(r))
        code = "import sys;sys.path.insert(0," + repr(str(ROOT)) + ");from tests.test_hia_maintenance_audit_loaded import child;child(" + repr(str(root)) + "," + repr(mode) + ")"
        environment = {key: os.environ[key] for key in (
            "PATH", "LANG", "LC_ALL", "PYTHONDONTWRITEBYTECODE", "HIA_MAINTENANCE_LOADED_FIXTURES",
            "HIA_MAINTENANCE_AUDIT_CONTROL_OUTPUT") if key in os.environ}
        owner = run_owned([sys.executable, "-I", "-B", "-c", code], cwd=ROOT,
            env=environment, stdout_path=root / "stdout.log", stderr_path=root / "stderr.log",
            receipt_path=root / "OWNER.json", qualification_seconds=10, cleanup_seconds=3)
        self.assertEqual(owner["returncode"], 0, (root / "stderr.log").read_text())
        self.assertTrue(owner["cleanup"]["complete"])
        observed = json.loads((root / "CHILD-RESULT.json").read_bytes())
        self.assertTrue(all(row["fd_closed"] and not row["live_maps"]
                            for row in observed["descriptor_observations"]), observed)
        return observed

    def test_actual_four_images_and_all_48_chronological_workloads(self):
        value = self.run_case("original")
        self.assertTrue(value["accepted"], value.get("error"))
        report = value["report"]
        self.assertEqual(value["actual_checker_calls"], 4)
        self.assertEqual(value["transferred_descriptors"], 4)
        self.assertEqual(value["actual_workload_calls"], 52)
        self.assertEqual(report["native_calls"], 52 * 64)
        self.assertEqual(report["status"], "completed")
        self.assertTrue(report["resources_closed"])
        self.assertFalse(report["parent_and_submissions_authenticated_by_this_child"])
        self.assertEqual(report["qualified_task_label"], "UNSETTLED")
        events = [entry["event"] for block in report["blocks"] for entry in block["events"]]
        self.assertEqual(len(events), 48)
        for alternative in audit.VARIANTS[1:]:
            blocks = [block for block in report["blocks"] if block["alternative_id"] == alternative]
            self.assertEqual([block["index"] for block in blocks], list(range(4)))
            for block in blocks:
                self.assertEqual([entry["event"]["variant_id"] for entry in block["events"]],
                                 ["retain", alternative, alternative, "retain"])
        self.assertTrue(all(a["end_ns"] <= b["start_ns"] for a, b in zip(events, events[1:])))
        self.assertTrue(all(row["loaded_before_sha256"] == row["loaded_after_sha256"]
                            for row in report["variants"]))

    def test_partial_third_subject_failure_retains_first_two_and_closes_both(self):
        value = self.run_case("third_subject_changed")
        self.assertFalse(value["accepted"])
        self.assertEqual(value["transferred_descriptors"], 2)
        self.assertEqual(value["retained_report"]["status"], "failed")
        self.assertEqual(value["retained_report"]["native_calls"], 128)
        self.assertEqual(len(value["retained_report"]["variants"]), 3)

    def test_checker_unknown_is_not_a_semantic_refusal_or_load_permission(self):
        value = self.run_case("third_checker_unknown")
        self.assertFalse(value["accepted"])
        self.assertEqual(value["transferred_descriptors"], 2)
        self.assertEqual(value["retained_report"]["variants"][2]["status"], "unknown")
        self.assertEqual(value["retained_report"]["blocks"], [])

    def test_actual_live_cow_mutation_is_detected_during_first_block(self):
        value = self.run_case("actual_cow_after_first_block")
        self.assertFalse(value["accepted"])
        self.assertTrue(value["live_bytes_mutated"])
        self.assertEqual(value["actual_workload_calls"], 8)
        self.assertTrue(value["retained_report"]["resources_closed"])
        self.assertEqual(value["retained_report"]["status"], "failed")
        partial = value["retained_report"]["blocks"][0]["events"]
        self.assertEqual(len(partial), 4)
        self.assertIsNone(partial[-1]["receipt_sha256"])
        self.assertIsNotNone(partial[-1]["original_call_receipt_sha256"])
        self.assertFalse(partial[-1]["loaded_bytes_checked_after_call"])

    def test_changed_original_bytes_after_all_workloads_are_still_rejected(self):
        value = self.run_case("original_changes_after_all_calls")
        self.assertFalse(value["accepted"])
        self.assertTrue(value["original_bytes_mutated"])
        self.assertEqual(value["actual_workload_calls"], 52)
        self.assertEqual(value["retained_report"]["status"], "failed")

    def test_actual_incorrect_original_stops_before_comparison(self):
        value = self.run_case("wrong_oracle")
        self.assertFalse(value["accepted"])
        self.assertEqual(value["actual_workload_calls"], 1)
        self.assertEqual(value["retained_report"]["variants"][0]["status"], "refused")
        self.assertEqual(value["retained_report"]["blocks"], [])

    def test_original_memory_boot_and_absolute_remainder_refuse_before_native(self):
        for mode in ("wrong_memory", "expired", "renewed", "wrong_boot"):
            with self.subTest(mode=mode):
                value = self.run_case(mode)
                self.assertFalse(value["accepted"])
                self.assertEqual(value["transferred_descriptors"], 0)
                self.assertEqual(value["actual_checker_calls"], 0)


if __name__ == "__main__":
    unittest.main()
