"""Actual bounded owner controls with no private task or qualified parent."""
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest


ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "tools/hia_maintenance_publication_owner.py"
SPEC = importlib.util.spec_from_file_location("_publication_owner_controls", PATH)
owner = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = owner
exec(compile(PATH.read_bytes(), str(PATH), "exec"), owner.__dict__)


class Controls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-publication-owner-control-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()

    def interval(self, remainder=5_000_000_000):
        deadline = time.monotonic_ns() + remainder
        return {"origin_ns": deadline - owner.WORK_NS, "deadline_ns": deadline,
                "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip()}

    def run_control(self, code, interval):
        return owner.run_until([sys.executable, "-I", "-B", "-c", code],
            owner_source=ROOT / "tools/hia_selfhost_process_owner.py", cwd=ROOT,
            env={"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"},
            output=self.root, audit_interval=interval)

    def test_real_original_supervisor_closes_with_the_exact_preexisting_deadline(self):
        interval = self.interval()
        result = self.run_control("print('neutral owner control')", interval)
        request_raw = (self.root / "owner.json.request.json").read_bytes()
        request = json.loads(request_raw)
        raw = (self.root / "owner.json").read_bytes()
        actual = json.loads(raw)
        self.assertEqual(result["status"], "OWNED_PROCESS_COMPLETED")
        self.assertEqual(result["returncode"], 0)
        self.assertEqual(result["supervisor_returncode"], 0)
        self.assertEqual(result["receipt_sha256"], sha256(raw).hexdigest())
        self.assertTrue(owner.complete_owner(actual, request_raw, interval))
        self.assertEqual(request["deadline_ns"], interval["deadline_ns"])
        self.assertLess(request["qualification_seconds"], 5.0)
        self.assertEqual(request["cleanup_seconds"], 3)
        self.assertTrue(actual["cleanup"]["observed_echild"])
        self.assertEqual((self.root / "stdout").read_bytes(), b"neutral owner control\n")
        self.assertEqual((self.root / "stderr").read_bytes(), b"")
        with self.assertRaises(FileExistsError):
            self.run_control("print('replacement')", interval)
        self.assertEqual((self.root / "owner.json").read_bytes(), raw)

    def test_late_real_child_is_stopped_by_original_remaining_time(self):
        interval = self.interval(180_000_000)
        result = self.run_control("import time;time.sleep(2)", interval)
        request_raw = (self.root / "owner.json.request.json").read_bytes()
        actual = json.loads((self.root / "owner.json").read_bytes())
        self.assertEqual(result["status"], "QUALIFICATION_TIMEOUT")
        self.assertTrue(result["timed_out"])
        self.assertNotEqual(result["returncode"], 0)
        self.assertTrue(owner.complete_owner(actual, request_raw, interval))
        self.assertEqual(json.loads(request_raw)["deadline_ns"], interval["deadline_ns"])
        self.assertTrue(result["cleanup"]["observed_echild"])
        self.assertFalse(result["cleanup"]["deadline_exceeded"])

    def test_expired_interval_cannot_create_a_fresh_owner(self):
        interval = self.interval(-1)
        with self.assertRaisesRegex(ValueError, "renew an expired"):
            self.run_control("raise SystemExit(0)", interval)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_changed_boot_or_original_work_allowance_refuses_before_dispatch(self):
        for field, value in (("boot_id", "changed"), ("origin_ns", True), ("deadline_ns", True)):
            interval = self.interval()
            interval[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.run_control("raise SystemExit(0)", interval)
        interval = self.interval(); interval["origin_ns"] -= 1
        with self.assertRaises(ValueError):
            self.run_control("raise SystemExit(0)", interval)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_request_deadline_is_integer_authority_not_rounded_seconds(self):
        interval = self.interval()
        self.run_control("raise SystemExit(0)", interval)
        request_raw = (self.root / "owner.json.request.json").read_bytes()
        request = json.loads(request_raw)
        for field, value in (("deadline_ns", request["deadline_ns"] + 1),
                             ("qualification_seconds", request["qualification_seconds"] + 1e-6),
                             ("cleanup_seconds", True), ("started_ns", True)):
            changed = deepcopy(request); changed[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                owner.request_interval(changed, interval)
        # The unique algorithm compares float metadata with the exact integer
        # difference. It never uses int(float_seconds * 1e9) as a new deadline.
        self.assertEqual(owner.request_interval(request, interval)["deadline_ns"], interval["deadline_ns"])

    def test_incomplete_cleanup_or_changed_owner_identity_never_closes(self):
        interval = self.interval()
        self.run_control("raise SystemExit(0)", interval)
        request_raw = (self.root / "owner.json.request.json").read_bytes()
        original = json.loads((self.root / "owner.json").read_bytes())
        changes = (lambda row: row["cleanup"].update(observed_echild=False),
                   lambda row: row["cleanup"].update(remaining_direct_children=[999999]),
                   lambda row: row["cleanup"].update(elapsed_ns=True),
                   lambda row: row.update(request_sha256="0" * 64),
                   lambda row: row.update(parent_pid=True),
                   lambda row: row.update(qualification_seconds=180.0))
        for change in changes:
            modified = deepcopy(original); change(modified)
            with self.subTest(change=change):
                self.assertFalse(owner.complete_owner(modified, request_raw, interval))


if __name__ == "__main__":
    unittest.main(verbosity=2)
