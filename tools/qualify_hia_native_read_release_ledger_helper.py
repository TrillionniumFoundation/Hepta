"""Finite real native helper controls; no Worker dispatch or release removal.

Uses the pinned deidentified v2 native identity source-fixture bytes and an explicitly
pinned native image with a fresh local operator authority/journal. It does not infer actual installed-Worker lifecycle
qualification from pure native ledger transitions.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools.run_hia_unittest_gate import complete_result

MODULES = (
    "hia_loaded_source", "hia_native_admission_io", "hia_json_preflight_native",
    "hia_installed_release_ledger_protocol", "hia_installed_release_ledger_native",
    "hia_installed_release_journal", "hia_native_read_release_subject",
    "hia_native_read_release_journal", "hia_native_read_release_helper_ops",
)
SUBJECT_PIN = "15642a47a96737ca6644764750a64f57e84e0e10a62d0ce73c68290d53be482a"
IMAGE_PIN = "7c686dc9677a38bad9b6be18799d3e7349fa6614351e5b88d8cee474813117d1"
SOURCE_PIN = "699fc626434ab5420a938e6565a05e8c71f2add1697e2c970908b331b48eb46d"
OUTPUT = None
SUBJECT = IMAGE = None
OBSERVATIONS = []


def wire(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":")) + "\n").encode()


def pin(path):
    raw = path.read_bytes()
    return {"path": str(path), "sha256": sha256(raw).hexdigest()}


def owner(operation="bind_first_owner", **changes):
    result = {"schema": "hepta.hia.installed-release-ledger-helper-request.v2",
              "operation": operation, "subject_sha256": SUBJECT_PIN,
              "lease_sha256": "12" * 32, "body_sha256": "34" * 32,
              "job_sha256": "56" * 32}
    result.update(changes)
    return result


class HelperControls(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp(prefix=self._testMethodName+"-", dir=OUTPUT))
        self.source = self.directory / "source"
        (self.source / "hepta").mkdir(parents=True)
        (self.source / "tools").mkdir()
        self.helper = self.source / "tools/hia_native_read_release_ledger_helper.py"
        shutil.copyfile(ROOT / "tools/hia_native_read_release_ledger_helper.py", self.helper)
        for name in MODULES:
            shutil.copyfile(ROOT / ("hepta/"+name+".py"), self.source / ("hepta/"+name+".py"))
        self.subject = self.directory / "subject.json"
        self.subject.write_bytes(SUBJECT)
        self.image = self.directory / "policy.flat"
        self.image.write_bytes(IMAGE)
        self.native_source = self.directory / "installed_release_ledger.hepta"
        shutil.copyfile(ROOT / "examples/hia_bootstrap/installed_release_ledger.hepta", self.native_source)
        self.config = {
            "schema": "hepta.hia.installed-release-ledger-helper-config.v2",
            "helper": pin(self.helper), "subject": pin(self.subject),
            "policy_image": pin(self.image), "policy_source": pin(self.native_source),
            "authority_sha256": "78" * 32, "journal_root": str(self.directory / "journal"),
            "modules": {"hepta."+name: pin(self.source / ("hepta/"+name+".py")) for name in MODULES},
        }
        self.config_path = self.directory / "config.json"
        self.write_config()

    def write_config(self):
        self.config_raw = wire(self.config)
        self.config_path.write_bytes(self.config_raw)
        self.config_pin = sha256(self.config_raw).hexdigest()

    def invoke(self, request=None, *, initialize=False, success=True, flags=None, env=None, raw=None):
        command = [sys.executable, *(flags if flags is not None else ("-I", "-S", "-B")),
                   str(self.helper), "--config", str(self.config_path),
                   "--config-sha256", self.config_pin]
        if initialize:
            command.append("--initialize-offline")
        if raw is None:
            raw = b"" if request is None else wire(request)
        started = time.monotonic()
        completed = subprocess.run(command, input=raw, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, timeout=20,
                                   cwd=self.directory, env=env)
        call = len(OBSERVATIONS)
        prefix = self.directory / ("call-"+str(call))
        prefix.with_suffix(".stdout").write_bytes(completed.stdout)
        prefix.with_suffix(".stderr").write_bytes(completed.stderr)
        OBSERVATIONS.append({"test": self._testMethodName, "returncode": completed.returncode,
                             "elapsed_seconds": time.monotonic()-started,
                             "argv": command, "timeout_seconds": 20,
                             "stdout_bytes": len(completed.stdout), "stderr_bytes": len(completed.stderr),
                             "stdout_sha256": sha256(completed.stdout).hexdigest(),
                             "stderr_sha256": sha256(completed.stderr).hexdigest()})
        if success:
            self.assertEqual(completed.returncode, 0, completed.stderr.decode())
            self.assertEqual(completed.stderr, b"")
            value = json.loads(completed.stdout)
            self.assertEqual(value["schema"], "hepta.hia.installed-release-ledger-helper-result.v2")
            self.assertEqual(value["subject_sha256"], SUBJECT_PIN)
            self.assertEqual(value["config_sha256"], self.config_pin)
            self.assertEqual(value["helper_sha256"], self.config["helper"]["sha256"])
            self.assertEqual(value["policy_image_sha256"], IMAGE_PIN)
            self.assertEqual(value["policy_source_sha256"], SOURCE_PIN)
            self.assertEqual(value["module_sha256"], {name: row["sha256"] for name, row in self.config["modules"].items()})
            self.assertTrue(value["native_policy"])
            self.assertTrue(value["captured_sources_rechecked"])
            self.assertFalse(value["pending_intent"])
            self.assertFalse(value["recovered_original_update"])
            self.assertFalse(value["process_launch_authorized"])
            self.assertFalse(value["installed_release_deletion_authorized"])
            return value
        self.assertEqual(completed.returncode, 2, completed.stderr.decode())
        self.assertEqual(completed.stdout, b"")
        value = json.loads(completed.stderr)
        self.assertFalse(value["process_launch_authorized"])
        self.assertFalse(value["installed_release_deletion_authorized"])
        self.assertFalse(value["automatic_recovery"])
        return value

    def snapshot(self):
        root = Path(self.config["journal_root"])
        return {p.name: p.read_bytes() for p in sorted(root.iterdir())} if root.exists() else None

    def initialize(self):
        value = self.invoke(initialize=True)
        self.assertEqual(value["status"], "INITIALIZED")
        self.assertEqual(value["sequence"], 1)
        self.assertTrue(value["current_reference"])
        return value

    def test_real_native_bind_observe_reopen_and_same_owner(self):
        self.initialize()
        first = self.invoke(owner())
        self.assertEqual((first["status"], first["sequence"]), ("BOUND", 3))
        self.assertEqual(first["retained_lease"]["state"], 2)
        snapshot = self.snapshot()
        repeated = self.invoke(owner())
        self.assertFalse(repeated["changed"])
        self.assertEqual(repeated["state_sha256"], first["state_sha256"])
        observed = self.invoke(owner("observe"))
        self.assertEqual(observed["retained_lease"], first["retained_lease"])
        self.assertEqual(self.snapshot(), snapshot)

    def test_changed_original_body_or_job_refuses_without_rebinding(self):
        self.initialize()
        self.invoke(owner())
        original = self.snapshot()
        for changed in ({"body_sha256": "ab"*32}, {"job_sha256": "cd"*32}):
            for operation in ("bind_first_owner", "observe", "fence_original"):
                self.invoke(owner(operation, **changed), success=False)
                self.assertEqual(self.snapshot(), original)

    def test_unknown_retains_original_job_and_no_release_operation_exists(self):
        self.initialize()
        first = self.invoke(owner())
        fenced = self.invoke(owner("fence_original"))
        self.assertEqual((fenced["status"], fenced["retained_lease"]["state"]), ("FENCED", 4))
        self.assertEqual(fenced["retained_lease"]["job"], first["retained_lease"]["job"])
        original = self.snapshot()
        self.assertFalse(self.invoke(owner("fence_original"))["changed"])
        self.invoke(owner(), success=False)
        for operation in ("release", "no_effect", "retire", "reclaim", "absent", "recover", "initialize"):
            self.invoke(owner(operation), success=False)
        self.assertEqual(self.snapshot(), original)

    def test_closed_request_duplicate_fields_and_subject_selector(self):
        self.initialize()
        original = self.snapshot()
        changed = owner(); changed["journal_root"] = str(self.directory / "other")
        self.invoke(changed, success=False)
        self.invoke(owner(subject_sha256="ef"*32), success=False)
        self.invoke(owner(lease_sha256="0"*64), success=False)
        self.invoke(raw=wire(owner())[:-2]+b',"operation":"observe"}\n', success=False)
        self.invoke(raw=b"x"*4097, success=False)
        self.invoke(owner(), initialize=True, success=False)
        self.assertEqual(self.snapshot(), original)

    def test_pending_intent_is_retained_without_automatic_recovery(self):
        self.initialize()
        self.invoke(owner())
        root = Path(self.config["journal_root"])
        pending = {"schema": "hepta.hia.installed-release-ledger-intent.v1",
                   "identity_sha256": sha256((root/"identity.json").read_bytes()).hexdigest(),
                   "previous_sha256": sha256((root/"ledger.bin").read_bytes()).hexdigest(),
                   "next_sha256": "11"*32, "next_bytes": len((root/"ledger.bin").read_bytes()),
                   "request_hex": "00"*256}
        target = root / "intent.json"
        target.write_bytes(wire(pending)); target.chmod(0o600)
        original = self.snapshot()
        for operation in ("bind_first_owner", "observe", "fence_original"):
            result = self.invoke(owner(operation), success=False)
            self.assertEqual(result["error_type"], "LedgerRecoveryRequired")
            self.assertEqual(self.snapshot(), original)

    def test_missing_original_journal_or_snapshot_never_reinitializes(self):
        self.invoke(owner(), success=False)
        self.assertFalse(Path(self.config["journal_root"]).exists())
        self.initialize()
        self.invoke(owner())
        (Path(self.config["journal_root"])/"ledger.bin").unlink()
        original = self.snapshot()
        self.invoke(owner(), success=False)
        self.invoke(initialize=True, success=False)
        self.assertEqual(self.snapshot(), original)

    def test_pinned_module_image_config_and_running_entry_are_enforced(self):
        self.initialize()
        original = self.snapshot()
        for key in ("policy_image", "subject"):
            path = Path(self.config[key]["path"])
            data = path.read_bytes(); path.write_bytes(data+b" ")
            self.invoke(owner(), success=False)
            path.write_bytes(data)
        path = Path(self.config["modules"]["hepta.hia_native_read_release_helper_ops"]["path"])
        data = path.read_bytes(); path.write_bytes(data+b"\n# harmless mismatched fixture\n")
        self.invoke(owner(), success=False); path.write_bytes(data)
        self.config_path.write_bytes(self.config_raw+b" ")
        self.invoke(owner(), success=False); self.config_path.write_bytes(self.config_raw)
        alternative = self.directory / "entry-with-different-constant.py"
        alternative.write_bytes(self.helper.read_bytes().replace(b"MAX_INPUT_BYTES = 4096", b"MAX_INPUT_BYTES = 4095"))
        self.config["helper"] = pin(alternative); self.write_config()
        error = self.invoke(owner(), success=False)
        self.assertIn("executing helper entry differs", error["message"])
        self.assertEqual(self.snapshot(), original)

    def test_isolation_and_captured_package_exclude_search_path_fallback(self):
        self.initialize()
        original = self.snapshot()
        self.invoke(owner(), success=False, flags=("-I", "-B"))
        self.assertEqual(self.snapshot(), original)
        package = self.directory / "hepta"
        package.mkdir(); (package/"__init__.py").write_text("raise RuntimeError('unselected package imported')\n")
        environment = dict(os.environ, PYTHONPATH=str(self.directory))
        result = self.invoke(owner(), env=environment)
        self.assertEqual(result["status"], "BOUND")

    def test_held_lock_descriptor_custody_and_apply_observed(self):
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from hepta.hia_installed_release_ledger_native import NativeInstalledReleaseLedger
        from hepta.hia_installed_release_journal import LedgerCustodyError
        from hepta.hia_native_read_release_journal import NativeReadReleaseJournal
        from hepta import hia_installed_release_ledger_protocol as p
        policy = NativeInstalledReleaseLedger(IMAGE, IMAGE_PIN, SOURCE_PIN)
        with NativeReadReleaseJournal(self.directory/"direct-journal", SUBJECT, "78"*32, policy, create=True) as journal:
            receipt = journal.apply_observed(p.ACQUIRE, lease=bytes.fromhex("12"*32), body=bytes.fromhex("34"*32))
            self.assertEqual(receipt.sequence, 2)
            original = journal.observe()["state"]
            wrong = self.directory / "owned-unrelated-lock"
            wrong.write_bytes(b""); wrong.chmod(0o600)
            descriptor = os.open(wrong, os.O_RDWR)
            held = journal.lock_descriptor
            try:
                journal.lock_descriptor = descriptor
                with self.assertRaises(LedgerCustodyError):
                    journal.observe()
            finally:
                journal.lock_descriptor = held
                os.close(descriptor)
            self.assertEqual(journal.observe()["state"], original)



    def test_v1_request_and_config_do_not_select_v2(self):
        self.initialize()
        original = self.snapshot()
        value = owner(); value["schema"] = "hepta.hia.installed-release-ledger-helper-request.v1"
        self.invoke(value, success=False)
        self.assertEqual(self.snapshot(), original)
        self.config["schema"] = "hepta.hia.installed-release-ledger-helper-config.v1"
        self.write_config()
        self.invoke(owner(), success=False)
        self.assertEqual(self.snapshot(), original)

    def test_original_v1_constructor_and_new_v2_constructor_are_distinct(self):
        from hepta.hia_installed_release_ledger_native import NativeInstalledReleaseLedger
        from hepta.hia_installed_release_journal import InstalledReleaseJournal
        from hepta.hia_native_read_release_journal import NativeReadReleaseJournal
        policy = NativeInstalledReleaseLedger(IMAGE, IMAGE_PIN, SOURCE_PIN)
        with self.assertRaises(ValueError):
            InstalledReleaseJournal(self.directory / "wrong-v1", SUBJECT, "78"*32, policy, create=True)
        self.assertFalse((self.directory / "wrong-v1").exists())
        old = wire({"schema":"hepta.hia.worker-release-subject.v1",
                    "selection_kind":"operator-pinned-manifest-v1",
                    "collection":{"sha256":"11"*32},"worker":{"inventory_sha256":"22"*32}})
        with self.assertRaises(ValueError):
            NativeReadReleaseJournal(self.directory / "wrong-v2", old, "78"*32, policy, create=True)
        self.assertFalse((self.directory / "wrong-v2").exists())

def main():
    global OUTPUT, SUBJECT, IMAGE, IMAGE_PIN
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subject", type=Path, required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--image-sha256", default=IMAGE_PIN,
                        help="explicit image identity; default retains the original observed image")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if (len(args.image_sha256) != 64
            or any(c not in "0123456789abcdef" for c in args.image_sha256)):
        raise ValueError("explicit lowercase native image SHA-256 required")
    IMAGE_PIN = args.image_sha256
    SUBJECT, IMAGE = args.subject.read_bytes(), args.image.read_bytes()
    if sha256(SUBJECT).hexdigest() != SUBJECT_PIN or sha256(IMAGE).hexdigest() != IMAGE_PIN:
        raise ValueError("exact deidentified native identity source fixture and explicitly pinned native policy image required")
    source_paths = [ROOT/("hepta/"+name+".py") for name in MODULES]
    source_paths += [ROOT/"tools/hia_native_read_release_ledger_helper.py", Path(__file__),
                     ROOT/"tools/run_hia_unittest_gate.py",
                     ROOT/"examples/hia_bootstrap/installed_release_ledger.hepta"]
    before = {str(path.relative_to(ROOT)): pin(path) for path in source_paths}
    args.output.mkdir(mode=0o700)
    OUTPUT = args.output
    log = io.StringIO(); started = time.monotonic()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(HelperControls)
    expected = suite.countTestCases()
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    after = {str(path.relative_to(ROOT)): pin(path) for path in source_paths}
    report = {"schema": "hepta.audit.native-read-release-helper-finite-controls.v2",
              "passed": complete_result(result, expected) and before == after,
              "tests_expected": expected, "complete": expected > 0 and result.testsRun == expected,
              "tests": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
              "expected_failures": len(result.expectedFailures),
              "unexpected_successes": len(result.unexpectedSuccesses),
              "skips": len(result.skipped), "elapsed_seconds": time.monotonic()-started,
              "subject_sha256": SUBJECT_PIN, "image_sha256": IMAGE_PIN,
              "source_sha256": SOURCE_PIN, "source_before": before, "source_after": after,
              "source_unchanged": before == after, "actual_native_identity_source_fixture_bytes": False, "deidentified_source_fixture_bytes": True, "subject_issued": False,
              "synthetic_local_operator_authority_and_journal": True,
              "worker_business_executed": False, "production_activated": False,
              "retirement_or_deletion_executed": False, "full_worker_lifecycle_qualified": False,
              "observations": OBSERVATIONS}
    (OUTPUT/"RESULT.json").write_bytes(wire(report))
    (OUTPUT/"tests.stdout").write_text(log.getvalue())
    print(log.getvalue(), end="")
    print(json.dumps({k: v for k, v in report.items() if k not in ("source_before", "source_after", "observations")}, sort_keys=True))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
