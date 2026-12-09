"""New native CI controls outside the frozen original393 selector domain.

These real process and portable metadata controls retain failure and custody
checks; they do not qualify the cold compiler or native release.
"""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import build_hia_native_distribution as distribution


class NativeTransportCampaignRegressionTests(unittest.TestCase):
    def test_canonical_budget_reaches_real_child_timeout_and_retains_hold(self):
        from tools import qualify_hia_cold_native_transport as driver
        from tools.hia_cold_native_transport_evidence import run_owned
        with tempfile.TemporaryDirectory(prefix="hia-native-ci-budget-") as temporary:
            output = Path(temporary) / "campaign"
            def run(command, **kwargs):
                self.assertEqual(Path(command[4]).name, "replay_hia_native_cold.py")
                # This real sleeping process isolates the outer lifecycle. It
                # supplies no compiler, cold PASS, or transport authority.
                return run_owned(
                    [sys.executable, "-I", "-S", "-B", "-c",
                     "import time; time.sleep(2)"], **kwargs)
            with patch.object(distribution, "native_distribution_observer_timeout",
                              return_value=1) as budget, \
                    patch.object(driver, "run_owned", side_effect=run) as owned:
                with self.assertRaisesRegex(ValueError, "native source cold replay did not qualify"):
                    driver.qualify(output, scope="cold")
            budget.assert_called_once_with(cold_only=True)
            self.assertEqual(owned.call_count, 1)
            report = json.loads((output / "report.json").read_text())
            child = report["commands"][0]
            self.assertEqual(child["command"]["timeout_seconds"], 1)
            self.assertTrue(child["timed_out"])
            self.assertNotEqual(child["exit_code"], 0)
            self.assertTrue(child["owned_cleanup"]["reaped"])
            self.assertEqual(child["owned_cleanup"]["after"], [])
            self.assertEqual(report["status"], "HOLD")
            self.assertFalse(report["whole_native"])
            self.assertFalse(report["qualification_complete"])
            self.assertFalse((output / "native-transport-build").exists())



def _metadata_contract_control(root, declared):
    """Complete only the isolated metadata fixture; no native admission claim."""
    from tools.hia_selfhost_contract import CONTRACT_PATH
    value = {"scope": "synthetic metadata fixture, not cold qualification",
             "source_identity": {"files": {
                 name: sha256((root / name).read_bytes()).hexdigest() for name in declared}}}
    path = root / CONTRACT_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value) + "\n")
    return value


class NativeSourceSnapshotMetadataTests(unittest.TestCase):
    def test_actual_setuptools_metadata_uses_discovered_package_build_helper(self):
        from tools import hia_native_sdist as snapshot
        from tools import hia_selfhost_contract as contract
        root = Path(__file__).resolve().parents[1]
        declared = ("setup.py", "pyproject.toml", "hepta/native/slot_mechanical.c")
        helper = "hepta/native/slot_mechanical_build.py"
        with tempfile.TemporaryDirectory(prefix="hia-source-metadata-") as temporary:
            base = Path(temporary)
            authoring, staged, metadata = (base / name for name in ("authoring", "staged", "metadata"))
            for directory in (authoring, staged, metadata):
                directory.mkdir()
            for name in (*declared, "hepta/__init__.py", helper):
                target = authoring / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((root / name).read_bytes())
            fixture_contract = _metadata_contract_control(authoring, declared)
            for args in (("init", "-q"), ("add", "."),
                         ("-c", "user.name=Control", "-c", "user.email=control@example.invalid",
                          "commit", "-qm", "Source metadata control, no native qualification")):
                subprocess.run(["git", *args], cwd=authoring, check=True,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            # Keep the actual setup/build helper, with a minimal declared fixture
            # domain. The helper must be discovered as package source, not
            # supplied by the static contract or the native frontend whitelist.
            with patch.object(contract, "SOURCE_FILES", declared), \
                    patch.object(snapshot, "REQUIRED", declared), \
                    patch("tools.hia_release_contract.validate_release_contract",
                          return_value=fixture_contract):
                record = snapshot.stage_source_snapshot(staged, authoring)
            result = subprocess.run(
                [sys.executable, "-I", "-B", "-c",
                 "import sys; from setuptools.build_meta import prepare_metadata_for_build_wheel; "
                 "print(prepare_metadata_for_build_wheel(sys.argv[1]))", str(metadata)],
                cwd=staged, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
            self.assertEqual(result.returncode, 0,
                             (result.stdout + result.stderr).decode(errors="replace"))
            self.assertEqual((staged / helper).read_bytes(), (root / helper).read_bytes())
            self.assertEqual(record["files"][helper]["sha256"],
                             sha256((root / helper).read_bytes()).hexdigest())
            generated, = metadata.glob("*.dist-info/METADATA")
            self.assertIn(b"Name: hia-core", generated.read_bytes())
            self.assertTrue(record["reference_profile_requires_explicit_selection"])
            self.assertTrue(record["source_archive_contains_development_inputs"])

    def test_discovered_python_symlink_and_fifo_are_refused_before_staging(self):
        from tools import hia_native_sdist as snapshot
        from tools import hia_selfhost_contract as contract
        import os
        for kind in ("symlink", "fifo"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory(prefix="hia-source-path-") as temporary:
                base = Path(temporary)
                root, staged = base / "authoring", base / "staged"
                (root / "hepta").mkdir(parents=True)
                staged.mkdir()
                target = root / "hepta/new_build_helper.py"
                if kind == "symlink":
                    outside = base / "outside.py"
                    outside.write_bytes(b"raise AssertionError('must never be imported')\n")
                    target.symlink_to(outside)
                else:
                    os.mkfifo(target)
                fixture_contract = _metadata_contract_control(root, ())
                with patch.object(contract, "SOURCE_FILES", ()), \
                        patch.object(snapshot, "REQUIRED", ()), \
                        patch("tools.hia_release_contract.validate_release_contract",
                              return_value=fixture_contract):
                    with self.assertRaisesRegex(ValueError, "redirected|not a file"):
                        snapshot.stage_source_snapshot(staged, root)
                self.assertFalse((staged / snapshot.MARKER).exists())


def _observe_native_chain(scenario, directory):
    """Reuse the real isolated descendant fixture, without claiming a native run."""
    from tests import test_hia_native_default_process_group as fixture
    from tools import hia_native_cold_chain as chain

    def capture(output, label, command, *, timeout):
        row = {"passed": False}
        def save():
            (output / (label + ".json")).write_text(json.dumps(row))
        chain.capture_chain_command(command, output, output, label, row, save,
                                    timeout=timeout)
        return row

    with patch.object(fixture.subject, "capture", capture):
        return fixture.observe(scenario, directory)


class NativeReleaseChainProcessTests(unittest.TestCase):
    def observation(self, scenario):
        with tempfile.TemporaryDirectory(prefix="hia-chain-process-") as temporary:
            process = subprocess.run([
                sys.executable, "-B", "-c",
                "import json,sys; from pathlib import Path; "
                "from tests.test_hia_native_cold_ci_regressions import _observe_native_chain; "
                "print(json.dumps(_observe_native_chain(sys.argv[1],Path(sys.argv[2]))))",
                scenario, temporary], cwd=Path(__file__).resolve().parents[1],
                capture_output=True, text=True, timeout=12)
            self.assertEqual(process.returncode, 0, process.stderr)
            self.assertEqual(process.stderr, "")
            return json.loads(process.stdout)

    def test_release_chain_waits_for_actual_delayed_descendant_output(self):
        from tests.test_hia_native_default_process_group import LATE_OUTPUT
        observed = self.observation("delayed")
        row = observed["row"]
        self.assertTrue(observed["returned"])
        self.assertEqual(observed["descendant"]["returncode"], 0)
        self.assertEqual(observed["output_at_return"], LATE_OUTPUT.hex())
        self.assertEqual(observed["output_after_reap"], LATE_OUTPUT.hex())
        self.assertEqual(row["stdout"], {"bytes": len(LATE_OUTPUT),
                                        "sha256": sha256(LATE_OUTPUT).hexdigest()})
        self.assertTrue(row["terminal"])
        self.assertTrue(row["process_group_terminal"])
        self.assertTrue(row["observed_entry_process_terminal"])
        self.assertFalse(row["passed"], "process capture alone cannot qualify a native chain")

    def test_release_chain_zero_leader_does_not_hide_term_ignoring_child(self):
        import signal
        observed = self.observation("timeout")
        row = observed["row"]
        self.assertFalse(observed["returned"])
        self.assertEqual(observed["error"], "TimeoutExpired")
        self.assertEqual(row["returncode"], 0)
        self.assertEqual(observed["descendant"]["returncode"], -signal.SIGKILL)
        self.assertTrue(row["observer_timeout"])
        self.assertTrue(row["cleanup_confirmed"])
        self.assertEqual(row["cleanup_wall_limit_seconds"], 3)
        self.assertLess(row["cleanup_elapsed_ns"], 3_000_000_000)
        self.assertTrue(row["terminal"])
        self.assertFalse(row["passed"])

    def test_release_chain_interruption_reaps_descendant_and_keeps_original_error(self):
        import signal
        observed = self.observation("interrupt")
        row = observed["row"]
        self.assertFalse(observed["returned"])
        self.assertEqual(observed["error"], "KeyboardInterrupt")
        self.assertTrue(observed["original_interruption"])
        self.assertEqual(observed["descendant"]["returncode"], -signal.SIGTERM)
        self.assertTrue(row["cleanup_confirmed"])
        self.assertTrue(row["terminal"])
        self.assertFalse(row.get("observer_timeout", False))
        self.assertFalse(row["passed"])

    def test_release_chain_unknown_group_never_pins_potentially_growing_output(self):
        from tools import hia_native_cold_chain as chain
        original = subprocess.TimeoutExpired(["release-chain"], 360)
        def uncertain_wait(child, *_args):
            child.wait(timeout=2)
            raise original
        with tempfile.TemporaryDirectory(prefix="hia-chain-unconfirmed-") as temporary:
            output = Path(temporary)
            row = {"passed": False}
            with patch.object(distribution, "_wait_process_group", uncertain_wait), \
                    patch.object(distribution, "_cleanup_process_group", return_value=False):
                with self.assertRaises(subprocess.TimeoutExpired) as error:
                    chain.capture_chain_command(["/usr/bin/true"], output, output,
                                                "unconfirmed", row, lambda: None, timeout=360)
            self.assertIs(error.exception, original)
            self.assertTrue(row["leader_terminal"])
            self.assertFalse(row["process_group_terminal"])
            self.assertFalse(row["terminal"])
            self.assertNotIn("stdout", row)
            self.assertNotIn("stderr", row)
            self.assertTrue((output / "unconfirmed.stdout").is_file())

    def test_release_chain_original_deadline_covers_packet_and_group_wait(self):
        from tools import hia_native_cold_chain as chain
        original_wait = distribution._wait_process_group
        observed = []
        def wait(child, command, deadline_ns, timeout):
            observed.append((deadline_ns, timeout))
            return original_wait(child, command, deadline_ns, timeout)
        packet = b"complete finite packet\0" * 4096
        for kind in ("memory", "path"):
            with self.subTest(input=kind), tempfile.TemporaryDirectory(prefix="hia-chain-packet-") as temporary:
                output = Path(temporary)
                row = {"passed": False}
                if kind == "path":
                    path = output / "input.bin"
                    path.write_bytes(packet)
                    option = {"packet_path": path}
                else:
                    option = {"packet": packet}
                with patch.object(distribution, "_wait_process_group", wait):
                    child = chain.capture_chain_command([
                        sys.executable, "-B", "-c",
                        "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"],
                        output, output, kind, row, lambda: None, timeout=360, **option)
                self.assertEqual(child.returncode, 0)
                self.assertEqual(observed[-1], (row["observer_started_ns"] + 360_000_000_000, 360))
                self.assertEqual(row["observer_deadline_ns"], observed[-1][0])
                self.assertEqual((output / (kind + ".stdout")).read_bytes(), packet)
                self.assertEqual(row["stdout"], {"bytes": len(packet), "sha256": sha256(packet).hexdigest()})
                self.assertTrue(row["terminal"])
                self.assertFalse(row["passed"])

    def test_release_chain_observer_start_failure_still_cleans_launched_group(self):
        from tools import hia_native_cold_chain as chain
        original = RuntimeError("resource observer setup failure")
        with tempfile.TemporaryDirectory(prefix="hia-chain-observer-error-") as temporary:
            output = Path(temporary)
            row = {"passed": False}
            with patch.object(chain, "ResourceObserver", side_effect=original):
                with self.assertRaises(RuntimeError) as error:
                    chain.capture_chain_command([
                        sys.executable, "-B", "-c", "import time; time.sleep(30)"],
                        output, output, "observer-error", row, lambda: None, timeout=360)
            self.assertIs(error.exception, original)
            self.assertTrue(row["cleanup_confirmed"])
            self.assertTrue(row["terminal"])
            self.assertFalse(row["passed"])

    def test_release_chain_spawn_failure_cannot_claim_process_termination(self):
        from tools import hia_native_cold_chain as chain
        with tempfile.TemporaryDirectory(prefix="hia-chain-spawn-") as temporary:
            output = Path(temporary)
            row = {"passed": False}
            with self.assertRaises(FileNotFoundError):
                chain.capture_chain_command([str(output / "absent-command")],
                                            output, output, "spawn", row, lambda: None, timeout=360)
            self.assertIsNone(row["returncode"])
            self.assertFalse(row["leader_terminal"])
            self.assertFalse(row["process_group_terminal"])
            self.assertFalse(row["terminal"])
            self.assertNotIn("stdout", row)
            self.assertNotIn("stderr", row)


if __name__ == "__main__":
    unittest.main()
