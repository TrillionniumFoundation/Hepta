"""Reproduce loss of actual returned calls at a controlled deadline boundary.

All four validations, sealed mappings and scalar calls use the unchanged
historical ELF. Only the monotonic observation after the first 64 ABBA calls
is fault-injected. This is a refusal/receipt component control, never timing
evidence or qualification of a maintenance task or installed MCP parent.
"""
from copy import deepcopy
from hashlib import sha256
import errno
import json
import os
from pathlib import Path
import resource
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch

from tools.hia_maintenance_evidence import encoded

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = os.environ.get("HIA_MAINTENANCE_LOADED_FIXTURES")
CONTROLS = os.environ.get("HIA_MAINTENANCE_AUDIT_REVIEW_OUTPUT")
SOURCE = os.environ.get("HIA_MAINTENANCE_AUDIT_REVIEW_SOURCE", str(ROOT / "tools/hia_maintenance_audit_loaded.py"))
PINS = {"program.json": (427, "18e87ce97ca8473508ccf95b8554aec10c04ebd2f8df2b3a77af627a1595ee8a"),
        "candidate.o": (992, "59f74cdcf2ffe1690c5b61913c6521b1e8d1e37178a3298cdfe532b999037158"),
        "candidate.so": (13720, "9f18eeff48339f49d4699513966e5b354a4a478725f2f7c84eda4f0bff584686")}
NAMES = ("retain", "candidate.1", "candidate.2", "candidate.3")


def child(root_path, source_path, source_sha, mode):
    root, source = Path(root_path), Path(source_path)
    raw = source.read_bytes()
    assert sha256(raw).hexdigest() == source_sha
    audit = types.ModuleType("_hia_frozen_audit_review")
    audit.__file__ = str(source)
    exec(compile(raw, str(source), "exec"), audit.__dict__)
    from hepta import hia_native_differential as differential
    original_pin, original_workload = differential._pin_native_artifact, audit.call_workload
    resource.setrlimit(resource.RLIMIT_AS, (512 << 20, 512 << 20))
    request = json.loads((root / "request.json").read_bytes())
    descriptors, returns, workloads = [], [], []
    original_clock = time.monotonic_ns
    def pin(*args, **kwargs):
        value = original_pin(*args, **kwargs)
        info = os.fstat(value[2]); descriptors.append((value[2], info.st_dev, info.st_ino))
        return value
    def workload(function, cases, repetitions, deadline):
        workloads.append(True)
        def counted(*args):
            result = function(*args)
            returns.append(result)
            return result
        if len(workloads) != 5:
            return original_workload(counted, cases, repetitions, deadline)
        clock_calls = 0
        def at_deadline():
            nonlocal clock_calls
            clock_calls += 1
            # start, first 64-case check, then either end or next block check.
            return original_clock() if clock_calls < 3 else deadline + 1
        with patch.object(audit.time, "monotonic_ns", side_effect=at_deadline):
            return original_workload(counted, cases, repetitions, deadline)
    observed = {"mode": mode, "source_sha256": source_sha, "accepted": False,
                "clock_fault_injected": True, "whole_task_qualified": False}
    try:
        with patch.object(differential, "_pin_native_artifact", pin), \
                patch.object(audit, "call_workload", workload):
            observed["report"] = audit.observe(request, root / "inputs", root / "observation")
            observed["accepted"] = True
    except BaseException as error:
        observed["error"] = {"type": type(error).__name__, "message": str(error)}
    result_path = root / "observation/RESULT.json"
    if result_path.exists(): observed["report"] = json.loads(result_path.read_bytes())
    maps = Path("/proc/self/maps").read_text().splitlines()
    closed = []
    for descriptor, device, inode in descriptors:
        try:
            os.fstat(descriptor); fd_closed = False
        except OSError as error:
            fd_closed = error.errno == errno.EBADF
        live = []
        for line in maps:
            fields = line.split()
            if len(fields) >= 5:
                major, minor = (int(x, 16) for x in fields[3].split(":"))
                if (major, minor, int(fields[4])) == (os.major(device), os.minor(device), inode):
                    live.append(line)
        closed.append({"fd_closed": fd_closed, "live_maps": live})
    observed.update(actual_returned_native_calls=len(returns), workload_invocations=len(workloads),
        transferred_descriptors=len(descriptors), descriptor_observations=closed,
        source_unchanged=source.read_bytes() == raw)
    (root / "CHILD-RESULT.json").write_bytes(encoded(observed))


@unittest.skipUnless(FIXTURES, "explicit unchanged historical ELF fixture required")
class DeadlineReceiptControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = {}
        for name, (size, digest) in PINS.items():
            value = (Path(FIXTURES) / name).read_bytes()
            if len(value) != size or sha256(value).hexdigest() != digest:
                raise ValueError("historical artifact differs: " + name)
            cls.original[name] = value
        cls.temporary = tempfile.TemporaryDirectory() if not CONTROLS else None
        cls.output = Path(CONTROLS or cls.temporary.name).absolute()
        cls.output.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        if cls.temporary is not None: cls.temporary.cleanup()

    def run_case(self, mode):
        from tools.hia_selfhost_process_owner import run_owned
        root = Path(tempfile.mkdtemp(prefix=mode + "-", dir=self.output)); (root / "inputs").mkdir()
        values = (0, 1, 127, 255, 65535, 2**31 - 1, 2**31, 2**32 - 1)
        cases = [{"function": "calculate", "arguments": [a, b],
                  "expected": {"status": "returned", "values": [(a + b) & 0xffffffff]}}
                 for a in values for b in values]
        now = time.monotonic_ns()
        request = {"schema": "hepta.hia.maintenance-audit-loaded.v3", "variants": [],
            "export_abi": {"function": "calculate", "params": ["u32", "u32"], "returns": ["u32"]},
            "oracle_cases": cases, "workload_cases": deepcopy(cases),
            "repetitions": 1 if mode == "late-full" else 2,
            "original_deadline_ns": now + 180_000_000_000,
            "native_deadline_ns": now + 10_000_000_000, "native_allowance_ns": 10_000_000_000,
            "original_boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
            "affinity": sorted(os.sched_getaffinity(0)),
            **{key: sha256(("UNAUTHENTICATED_FIXTURE_" + key).encode()).hexdigest()
               for key in ("parent_binding_sha256", "registration_sha256", "submissions_sha256")}}
        for index, name in enumerate(NAMES):
            directory = root / "inputs" / name; directory.mkdir()
            program = json.loads(self.original["program.json"]); program["module"] = "deadline_fixture_" + str(index)
            row = {"id": name}
            for field, filename in (("program_sha256", "program.json"), ("object_sha256", "candidate.o"),
                                    ("final_sha256", "candidate.so")):
                raw = encoded(program) if filename == "program.json" else self.original[filename]
                (directory / filename).write_bytes(raw); (directory / filename).chmod(0o400)
                row[field] = sha256(raw).hexdigest()
            request["variants"].append(row)
        (root / "request.json").write_bytes(encoded(request))
        source_sha = sha256(Path(SOURCE).read_bytes()).hexdigest()
        code = ("import sys;sys.path.insert(0," + repr(str(ROOT)) + ");"
                "from tests.test_hia_maintenance_audit_loaded_review import child;child(" +
                ",".join(map(repr, (str(root), SOURCE, source_sha, mode))) + ")")
        owner = run_owned([sys.executable, "-I", "-B", "-c", code], cwd=ROOT,
            env={key: os.environ[key] for key in ("PATH", "LANG", "LC_ALL") if key in os.environ}
                | {"PYTHONDONTWRITEBYTECODE": "1"},
            stdout_path=root / "stdout", stderr_path=root / "stderr", receipt_path=root / "OWNER.json",
            qualification_seconds=10, cleanup_seconds=3)
        self.assertEqual(owner["returncode"], 0, (root / "stderr").read_text())
        self.assertIs(owner["cleanup"]["complete"], True)
        self.assertIs(owner["cleanup"]["observed_echild"], True)
        observed = json.loads((root / "CHILD-RESULT.json").read_bytes())
        self.assertFalse(observed["accepted"])
        self.assertEqual(observed["actual_returned_native_calls"], 320)
        self.assertEqual(observed["transferred_descriptors"], 4)
        self.assertTrue(all(row["fd_closed"] and not row["live_maps"]
                            for row in observed["descriptor_observations"]))
        self.assertTrue(observed["source_unchanged"])
        report = observed["report"]
        self.assertEqual(report["status"], "failed")
        self.assertTrue(report["resources_closed"])
        # This is the pre-fix regression: actual 320 returned calls versus
        # silently reported 256 and no retained first-ABBA event.
        self.assertEqual(report["native_calls"], observed["actual_returned_native_calls"], observed)
        self.assertEqual(len(report["blocks"]), 1)
        self.assertEqual(len(report["blocks"][0]["events"]), 1)
        entry = report["blocks"][0]["events"][0]
        self.assertFalse(entry["loaded_bytes_checked_after_call"])
        self.assertIsNone(entry["receipt_sha256"])
        self.assertEqual(entry["event"]["native_calls"], 64)
        self.assertEqual(entry["event"]["hashed_results"], 64)
        self.assertIs(entry["event"]["inflight_call_outcome_unknown"], False)
        self.assertEqual(entry["event"]["status"], "timed_out")
        raw = (root / "observation/objects" / entry["original_call_receipt_sha256"]).read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), entry["original_call_receipt_sha256"])
        self.assertEqual(json.loads(raw), entry["event"])
        return entry["event"]

    def test_late_complete_native_call_retains_all_returned_work_without_qualifying(self):
        event = self.run_case("late-full")
        self.assertIs(event["full_workload_completed"], True)
        self.assertEqual(event["expected_native_calls"], 64)

    def test_partial_second_repetition_retains_exact_first_64_returned_calls(self):
        event = self.run_case("partial")
        self.assertIs(event["full_workload_completed"], False)
        self.assertEqual(event["expected_native_calls"], 128)


if __name__ == "__main__":
    unittest.main()
