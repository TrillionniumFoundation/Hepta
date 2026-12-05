"""Actual inherited-environment admission controls; no native client or model."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools import hia_maintenance_current_coordinator as coordinator
from tools import hia_maintenance_current_runner as runner

ROOT = Path(coordinator.__file__).resolve().parents[1]
KEYS = {"PATH", "HOME", "CODEX_HOME", "LANG", "LC_ALL", "XDG_CONFIG_HOME", "TMPDIR"}
CHILD = r"""
import json,pathlib,sys
sys.path.insert(0,sys.argv[1])
from tools import hia_maintenance_current_coordinator as coordinator
from tools import hia_maintenance_current_runner as runner
selected=json.loads(pathlib.Path(sys.argv[2]).read_bytes())
files=coordinator.boundary._OriginalFiles()
environment,observation=coordinator._normal_environment({"provider":selected},files)
original=json.loads(pathlib.Path(selected["normal_environment"]["path"]).read_bytes())
assert environment=={**original["variables"],"PYTHONDONTWRITEBYTECODE":"1"}
if sys.argv[3]=="replace":
 path=pathlib.Path(selected["normal_environment"]["path"])
 raw=path.read_bytes();path.rename(path.with_name("displaced-original"))
 path.write_bytes(raw);path.chmod(0o600)
 files.check()
else:
 files.check()
print(json.dumps({"environment_sha256":observation["environment_sha256"],
 "environment_names":observation["environment_names"],"same_original_HOME":True,
 "credential_files_read":observation["credential_files_read"],
 "credential_values_copied":observation["credential_values_copied"],
 "model_calls":0,"parent_qualified":False,"actual_study":False},sort_keys=True))
"""


class CurrentEnvironmentControls(unittest.TestCase):
    def setUp(self):
        retained = os.environ.get("HIA_CURRENT_CONTROL_EVIDENCE")
        if retained:
            self.root = Path(tempfile.mkdtemp(prefix="actual-current-environment-", dir=retained)).resolve()
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-current-environment-")
            self.addCleanup(temporary.cleanup)
            self.root = Path(temporary.name).resolve()
        self.variables = {name: os.environ[name] for name in KEYS if name in os.environ}
        self.assertTrue({"PATH", "HOME"} <= self.variables.keys())
        self.selected = {"binary": self.file("neutral-provider", b"not-executed", mode=0o500),
                         "version_observation": self.file("neutral-version", b'{"development_only":true}')}
        observation = {"schema": "hepta.hia.maintenance-normal-client-environment.v1",
            "variables": deepcopy(self.variables),
            "cli_identity": {key: self.selected["binary"][key] for key in ("path", "bytes", "sha256")},
            "version_observation_sha256": self.selected["version_observation"]["sha256"],
            "source_job": {"kind": "development-inherited-environment-control",
                           "actual_native_account_authorized": False, "model_calls": 0}}
        self.selected["normal_environment"] = self.file("NORMAL.json", runner.encoded(observation))
        self.selection = self.file("SELECTION.json", runner.encoded(self.selected))
        (self.root / "CHILD.py").write_text(CHILD)

    def file(self, name, raw, mode=0o600):
        path = self.root / name
        path.write_bytes(raw); path.chmod(mode)
        return {"path": str(path), **runner.pin(raw), "mode": mode}

    def child(self, label, environment, mode="read"):
        command = [str(Path(sys.executable).resolve()), "-I", "-B", "-c", CHILD,
                   str(ROOT), self.selection["path"], mode]
        observed = subprocess.run(command, env=environment, cwd=self.root,
                                  capture_output=True, timeout=5)
        (self.root / (label+".stdout")).write_bytes(observed.stdout)
        (self.root / (label+".stderr")).write_bytes(observed.stderr)
        (self.root / (label+".RESULT.json")).write_text(json.dumps({
            "returncode": observed.returncode, "command": command,
            "environment_names": sorted(environment),
            "environment_sha256": sha256(runner.encoded(environment)).hexdigest(),
            "stdout": runner.pin(observed.stdout), "stderr": runner.pin(observed.stderr),
            "native_client_calls": 0, "model_calls": 0, "parent_qualified": False}, sort_keys=True) + "\n")
        return observed

    def test_original_minimal_dispatch_environment_refuses_and_inherited_projection_passes(self):
        # The earlier current coordinator used this exact historical minimal
        # environment; no HOME or CODEX_HOME is invented for either process.
        rejected = self.child("old-minimal", deepcopy(runner.ENVIRONMENT))
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn(b"normal HOME/CODEX_HOME and allowed environment must be inherited unchanged",
                      rejected.stderr)
        passed = self.child("current-inherited", {**self.variables, "PYTHONDONTWRITEBYTECODE":"1"})
        self.assertEqual(passed.returncode, 0, passed.stderr)
        record = json.loads(passed.stdout)
        self.assertTrue(record["same_original_HOME"])
        self.assertFalse(record["credential_files_read"])
        self.assertFalse(record["credential_values_copied"])
        self.assertEqual(record["environment_sha256"], sha256(runner.encoded(self.variables)).hexdigest())
        (self.root / "CONTROL-OBSERVATION.json").write_text(json.dumps({
            "actual_two_subprocess_environment_control": True,
            "old_minimal_returncode": rejected.returncode,
            "preserved_inherited_returncode": passed.returncode,
            "actual_HOME_changed": False, "native_account_authorized": False,
            "model_calls": 0, "positive_study_admission": False}, sort_keys=True) + "\n")

    def test_changed_allowed_environment_refuses_instead_of_defaulting(self):
        altered = {**self.variables, "PYTHONDONTWRITEBYTECODE":"1"}
        altered["LANG"] = "C.UTF-8" if altered.get("LANG") != "C.UTF-8" else "C"
        observed = self.child("changed-environment", altered)
        self.assertNotEqual(observed.returncode, 0)
        self.assertIn(b"must be inherited unchanged", observed.stderr)

    def test_same_bytes_new_inode_invalidates_captured_environment_observation(self):
        observed = self.child("same-byte-replacement",
            {**self.variables, "PYTHONDONTWRITEBYTECODE":"1"}, mode="replace")
        self.assertNotEqual(observed.returncode, 0)
        self.assertIn(b"original", observed.stderr)
        self.assertNotIn(b"must be inherited unchanged", observed.stderr)


if __name__ == "__main__":
    unittest.main()
