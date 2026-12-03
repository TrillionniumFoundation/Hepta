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


if __name__ == "__main__":
    unittest.main()
