"""Controls for the M3 chain driver. Fixtures never qualify an installation."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import qualify_hia_m3_chain as chain


class ChainTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.head = "a" * 40
        self.hold = dict(head=self.head, status="HOLD", controlled_interrupt_requested=True,
                         manifest_published=False, reason="CONTROLLED_INTERRUPTION_OBSERVED_NOT_ADMITTED",
                         original_guarded_storage_reconciled_after_ECHILD=True,
                         original_generation_native_calls_reconciled=175, installation_native_calls_reconciled=16)

    def test_expected_interruption_requires_original_counts_and_cleanup(self):
        def admit(**changes):
            return chain.installation("m3", self.root, {**self.hold, **changes}, self.head, True)
        self.assertIsNone(admit())
        for key, value in self.hold.items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                admit(**{key: int(value) if type(value) is bool else None})
        for key in ("manifest", "manifest_sha256"):
            with self.assertRaises(ValueError):
                admit(**{key: "unexpected"})

    def test_interrupted_path_cannot_be_selectable_or_staged(self):
        for leaf in ("installation-files", ".installation-files-staging"):
            path = self.root / leaf
            path.symlink_to(self.root / "missing")
            with self.assertRaises(ValueError):
                chain.installation("m3", self.root, self.hold, self.head, True)
            path.unlink()

    def test_late_cold_success_never_starts_m0(self):
        runner = chain.Chain(self.root, self.root, self.head)
        record = dict(status="COLD_SELFHOST_REPLAY_PASS", qualification_wall_limit_seconds=180,
                      checks={str(i): True for i in range(11)}, generation_sha256=["e" * 64] * 3)
        for elapsed in (None, False, True, 0, -1, 0.5, "123", 180_000_000_000, 190_396_096_378):
            with self.subTest(elapsed=elapsed):
                cold = dict(record)
                if elapsed is not None:
                    cold["wall_elapsed_ns"] = elapsed
                with patch.object(runner, "call", return_value=cold) as call:
                    with self.assertRaisesRegex(ValueError, "cold replay must finish"):
                        runner.build()
                    call.assert_called_once_with("cold", "tools/replay_hia_selfhost_cold.py", [], site=True)
        cold = dict(record, wall_elapsed_ns=179_999_999_999)
        with patch.object(runner, "call", side_effect=[cold, RuntimeError("entered M0")]) as call:
            with self.assertRaisesRegex(RuntimeError, "entered M0"):
                runner.build()
            self.assertEqual([item.args[0] for item in call.call_args_list], ["cold", "m0"])

    def test_later_compositions_require_actual_m3_execution(self):
        for stage in ("core", "json"):
            fields = dict(self.hold, original_installation_native_calls_reconciled=16)
            if stage == "core":
                fields.update(core_native_calls_reconciled=1, actual_m3_core_compiler_executed=True)
            else:
                fields.update(original_core_native_calls_reconciled=1, json_native_calls_reconciled=2,
                              actual_m3_json_compiler_executed=True)
            self.assertIsNone(chain.installation(stage, self.root, fields, self.head, True))
            for key in (stage + "_native_calls_reconciled", "actual_m3_" + stage + "_compiler_executed"):
                with self.subTest(stage=stage, key=key), self.assertRaises(ValueError):
                    chain.installation(stage, self.root, {**fields, key: False}, self.head, True)

    def test_success_requires_pinned_manifest_in_expected_location(self):
        path = self.root / "installation-files" / chain.BUILDERS["m3"][1]
        path.parent.mkdir()
        path.write_bytes(b"testOnly")
        value = dict(self.hold, controlled_interrupt_requested=False, manifest_published=True,
                     status=chain.BUILDERS["m3"][2], manifest=str(path), manifest_sha256=chain.digest(path))
        value.pop("reason")
        self.assertEqual(chain.installation("m3", self.root, value, self.head, False),
                         (path, value["manifest_sha256"]))
        path.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            chain.installation("m3", self.root, value, self.head, False)
        path.rename(self.root / "another")
        path.symlink_to(self.root / "another")
        value["manifest_sha256"] = chain.digest(path)
        with self.assertRaises(ValueError):
            chain.installation("m3", self.root, value, self.head, False)

    def test_child_exit_alone_never_qualifies_interruption(self):
        runner = chain.Chain(self.root, self.root, self.head)
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 1)):
            with self.assertRaises(FileNotFoundError):
                runner.call("interrupt", "fixture.py", [], interrupted=True)
            with self.assertRaisesRegex(ValueError, "exit 1"):
                runner.call("positive", "fixture.py", [])
        self.assertEqual([row["returncode"] for row in runner.rows], [1, 1])

    def test_independent_worker_gates_survive_one_failure(self):
        runner = chain.Chain(self.root, self.root, self.head)
        manifests = dict.fromkeys(chain.BUILDERS, (self.root / "fixture", "f" * 64))
        with patch.object(runner, "call", side_effect=ValueError("failure")) as call:
            with self.assertRaises(ValueError):
                runner.observe(manifests)
        self.assertEqual([args.args[0] for args in call.call_args_list],
                         ["core-controls", "json-controls", "m3-worker", "core-worker", "json-worker"])

    def test_dirty_wrong_or_promisor_checkout_refused(self):
        def git(*args):
            return subprocess.check_output(["git", "-C", self.root, *args], text=True).strip()
        git("init", "-q")
        git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "-q", "--allow-empty", "-m", "fixture")
        head = git("rev-parse", "HEAD")
        chain.check_checkout(self.root, head)
        with self.assertRaises(ValueError):
            chain.check_checkout(self.root, self.head)
        file = self.root / "extra"
        file.touch()
        with self.assertRaises(ValueError):
            chain.check_checkout(self.root, head)
        file.unlink()
        git("config", "remote.origin.promisor", "true")
        with self.assertRaises(ValueError):
            chain.check_checkout(self.root, head)
