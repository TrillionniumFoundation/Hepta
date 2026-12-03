"""Real file/Git boundary tests with an explicitly synthetic parent authority.

The trusted ParentAdmission callback and small installer are fixtures here.
They authorize only dummy, non-executable resource bytes, never a real native
qualification. No model, HIA native image, wheel or production install is run.
"""
from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_maintenance_support as support
from tools.hia_maintenance_parent import ParentAdmission, encoded, pin


class SupportControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source"; self.source.mkdir()
        self.campaign = self.root / "campaign"; self.campaign.mkdir()
        self.runtime = self.root / "runtime"; self.runtime.mkdir()
        self.package_sha = "8" * 64
        self.depot = self.campaign / "native/acceptance/default-distribution/omitted/ordinary-depot" / self.package_sha
        self.depot.mkdir(parents=True)
        self.output = self.root / "support"
        self.members = {}
        for role, public, resource, mode in support.NDU_NAMES:
            raw = ("EXPLICIT_DUMMY_NOT_EXECUTABLE:" + role).encode()
            self.write(self.depot / public, raw, mode)
            self.members[public] = {**pin(raw), "role": role, "resource": resource, "mode": mode}
        self.source_file("hepta/__init__.py", b"raise RuntimeError('staged hepta must not be imported by support')\n")
        self.source_file("hepta/hia_ndu_native_policy.py", b"FIXTURE_POLICY = True\n")
        self.source_file("hepta/module.py", b"FIXTURE = 1\n")
        self.source_file("pyproject.toml", b"# explicit source fixture\n")
        self.source_file("examples/hia_bootstrap/a.hepta", b"EXPLICIT_SOURCE_FIXTURE\n")
        self.source_file(support.CORE_CONTRACT, encoded({"fixture_only": True}))
        self.source_file(support.AUTHORITY, encoded({"schema": "hepta.hia.native-source-authority.v1",
            "paths": ["examples/hia_bootstrap/a.hepta", "pyproject.toml"]}))
        source_pins = {"examples/hia_bootstrap/a.hepta": sha256(b"EXPLICIT_SOURCE_FIXTURE\n").hexdigest()}
        leaf = encoded({"source_files": source_pins, "members": self.members})
        self.source_file(support.LEAF_CONTRACT, leaf)
        self.source_file(support.RANK_CONTRACT, encoded({"source_files": source_pins}))
        installer = '''# Explicit synthetic fixture installer. Not the production native installer.
from pathlib import Path
import json
import os
MEMBERS = %s
def expected_members(leaf_raw, rank_raw):
    return json.loads(leaf_raw)['members']
def install(release, package):
    rows = json.loads((package / '_data' / %r).read_bytes())['members']
    for public, row in rows.items():
        target = package / row['resource']
        with target.open('xb') as stream:
            stream.write((release / public).read_bytes())
            stream.flush(); os.fchmod(stream.fileno(), row['mode']); os.fsync(stream.fileno())
    return {'component_installation': True, 'whole_native_delivery_qualified': False, 'products': rows}
''' % (repr(support.NDU_NAMES), support.LEAF_CONTRACT)
        self.source_file(support.INSTALLER, installer.encode())
        self.git("init", "-q")
        self.git("add", ".")
        self.git("-c", "user.name=Source fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "Explicit source fixture only")
        self.head = self.git("rev-parse", "HEAD").strip()
        self.tree = self.git("rev-parse", "HEAD^{tree}").strip()
        selected = {"depot": str(self.depot), "package_sha256": self.package_sha,
                    "members": {k: {a: v[a] for a in ("bytes", "sha256")} for k, v in self.members.items()}}
        self.report = {"distribution_inputs": [selected, deepcopy(selected)], "synthetic_fixture_only": True}
        self.report_path = self.campaign / "native/acceptance/report.json"
        self.write(self.report_path, encoded(self.report), 0o600)
        binding = {"sources": {"hepta": {"commit": self.head, "tree": self.tree}},
                   "campaign": str(self.campaign), "acceptance_report": pin(encoded(self.report)),
                   "fixture_only_not_a_qualified_parent": True}
        self.admission = ParentAdmission(binding, ["not-executed"], str(self.runtime), {}, b"{}",
            _request={"hepta_source": str(self.source)})
        self.checks = 0
        def explicit_fixture_check(admission):
            self.assertIs(admission, self.admission)
            self.checks += 1
            return deepcopy(admission.binding)
        patched = patch.object(ParentAdmission, "check_parent", explicit_fixture_check)
        patched.start(); self.addCleanup(patched.stop)

    def git(self, *args):
        env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null", GIT_OPTIONAL_LOCKS="0")
        return subprocess.check_output(["git", "-C", str(self.source), *args], env=env).decode()

    @staticmethod
    def write(path, raw, mode):
        path.parent.mkdir(parents=True, exist_ok=True)
        # Only this test's owned temporary fixtures are made writable to
        # construct real byte-tamper inputs; restore the declared final mode.
        if path.exists():
            path.chmod(mode | 0o200)
        path.write_bytes(raw); path.chmod(mode)

    def source_file(self, name, raw):
        self.write(self.source / name, raw, 0o644)

    def repin_report(self):
        raw = encoded(self.report)
        self.write(self.report_path, raw, 0o600)
        self.admission.binding["acceptance_report"] = pin(raw)

    def stage(self):
        return support.stage_support(self.admission, self.source, self.output)

    def test_exact_roundtrip_reconstructs_every_file_and_only_explicit_resources(self):
        result = self.stage()
        reloaded = support.read_support(self.admission, self.source, self.output)
        self.assertEqual(reloaded.binding, result.binding)
        self.assertEqual(reloaded.check_files(), result.binding)
        self.assertGreaterEqual(self.checks, 4)
        self.assertEqual(result.package_root, self.output / "package")
        self.assertFalse((result.package_root / "pyproject.toml").exists())
        self.assertFalse(result.binding["native_code_executed_by_this_adapter"])
        self.assertFalse(result.binding["whole_cell_qualified"])
        for role, public, resource, mode in support.NDU_NAMES:
            destination = result.package_root / "hepta" / resource
            self.assertEqual(destination.read_bytes(), (self.depot / public).read_bytes())
            self.assertEqual(destination.stat().st_mode & 0o777, mode)
        for name in ("hepta/__init__.py", "hepta/module.py", "examples/hia_bootstrap/a.hepta"):
            self.assertEqual((result.package_root / "hepta/_data" / name).read_bytes(), (self.source / name).read_bytes())
        mutated = result.binding; mutated["source"]["commit"] = "0" * 40
        self.assertEqual(result.binding["source"]["commit"], self.head)

    def test_structural_parent_object_cannot_replace_explicit_admission(self):
        fake = SimpleNamespace(binding=self.admission.binding, check_parent=lambda: self.admission.binding)
        with self.assertRaises(ValueError): support.stage_support(fake, self.source, self.output)
        self.assertFalse(self.output.exists())

    def test_source_bytes_changed_but_git_head_preserved_refuses_before_publish(self):
        self.source_file("hepta/module.py", b"FIXTURE = 2\n")
        with self.assertRaises(ValueError): self.stage()
        self.assertFalse(self.output.exists())

    def test_source_identity_or_same_bytes_inode_replacement_refuses(self):
        result = self.stage()
        path = self.source / "hepta/module.py"; raw = path.read_bytes()
        path.unlink(); self.write(path, raw, 0o644)
        with self.assertRaises(ValueError): result.check_files()
        with self.assertRaises(ValueError): support.read_support(self.admission, self.source, self.output)

    def test_private_byte_change_and_same_bytes_replacement_both_refuse(self):
        result = self.stage()
        path = result.package_root / "hepta/module.py"
        self.write(path, b"FIXTURE = 2\n", 0o400)
        with self.assertRaises(ValueError): result.check_files()
        self.write(path, b"FIXTURE = 1\n", 0o400)
        with self.assertRaises(ValueError): result.check_files()

    def test_private_import_injection_and_bytecode_cache_refuse(self):
        result = self.stage()
        injected = result.package_root / "hepta/__pycache__"
        injected.mkdir()
        self.write(injected / "module.fake.pyc", b"never executed", 0o400)
        with self.assertRaises(ValueError): result.check_files()
        with self.assertRaises(ValueError): support.read_support(self.admission, self.source, self.output)

    def test_private_resource_mode_drift_is_not_accepted_as_same_bytes(self):
        result = self.stage()
        (result.package_root / "hepta/_hia_ndu_rank_engine.bin").chmod(0o444)
        with self.assertRaises(ValueError): result.check_files()
        with self.assertRaises(ValueError): support.read_support(self.admission, self.source, self.output)

    def test_source_symlink_and_output_symlink_ancestry_refuse(self):
        original = self.source / "hepta/module.py"
        outside = self.root / "outside.py"; outside.write_bytes(original.read_bytes())
        original.unlink(); original.symlink_to(outside)
        with self.assertRaises((ValueError, OSError)): self.stage()
        original.unlink(); self.source_file("hepta/module.py", outside.read_bytes())
        link = self.root / "link"; link.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises((ValueError, OSError)):
            support.stage_support(self.admission, self.source, link / "new-output")
        self.assertFalse((self.root / "new-output").exists())

    def test_another_source_directory_or_source_overlap_is_rejected(self):
        other = self.root / "other"; other.mkdir()
        with self.assertRaises(ValueError): support.stage_support(self.admission, other, self.output)
        with self.assertRaises(ValueError): support.stage_support(self.admission, self.source, self.source / "private")
        self.assertFalse((self.source / "private").exists())

    def test_actual_depot_member_corruption_is_not_satisfied_by_contract_hash(self):
        public = support.NDU_NAMES[0][1]
        self.write(self.depot / public, b"different bytes", 0o500)
        with self.assertRaises(ValueError): self.stage()
        self.assertFalse(self.output.exists())

    def test_wrong_parent_distribution_location_refuses_even_if_self_consistent(self):
        self.report["distribution_inputs"][0]["depot"] = str(self.root / "other" / self.package_sha)
        self.repin_report()
        with self.assertRaises(ValueError): self.stage()

    def test_boolean_member_size_and_missing_member_refuse(self):
        public = support.NDU_NAMES[0][1]
        self.report["distribution_inputs"][0]["members"][public]["bytes"] = True
        self.repin_report()
        with self.assertRaises(ValueError): self.stage()
        del self.report["distribution_inputs"][0]["members"][public]
        self.repin_report()
        with self.assertRaises((ValueError, KeyError)): self.stage()

    def test_manifest_rewrite_is_recomputed_and_not_a_bearer_receipt(self):
        result = self.stage()
        altered = result.binding; altered["whole_cell_qualified"] = True
        self.write(self.output / "SUPPORT.json", encoded(altered), 0o400)
        with self.assertRaises(ValueError): result.check_files()
        with self.assertRaises(ValueError): support.read_support(self.admission, self.source, self.output)

    def test_report_bytes_cannot_change_under_a_self_reported_pin(self):
        self.write(self.report_path, encoded(self.report) + b"\n", 0o600)
        with self.assertRaises(ValueError): self.stage()
        self.assertFalse(self.output.exists())

    def test_parent_terminal_change_leaves_no_support_success_manifest(self):
        first = deepcopy(self.admission.binding)
        def change(admission):
            self.checks += 1
            result = deepcopy(first)
            if self.checks > 1: result["changed_after_staging"] = True
            return result
        with patch.object(ParentAdmission, "check_parent", change):
            with self.assertRaises(ValueError): self.stage()
        self.assertFalse((self.output / "SUPPORT.json").exists())

    def test_existing_output_is_not_overwritten_or_resumed(self):
        self.output.mkdir(); marker = self.output / "original"
        marker.write_bytes(b"keep original failed evidence")
        with self.assertRaises(FileExistsError): self.stage()
        self.assertEqual(marker.read_bytes(), b"keep original failed evidence")

    def test_manifest_unknown_fields_and_trailing_newline_are_rejected(self):
        result = self.stage()
        path = self.output / "SUPPORT.json"; original = path.read_bytes()
        self.write(path, original + b"\n", 0o400)
        with self.assertRaises(ValueError): support.read_support(self.admission, self.source, self.output)
        extended = result.binding; extended["unregistered"] = True
        self.write(path, encoded(extended), 0o400)
        with self.assertRaises(ValueError): support.read_support(self.admission, self.source, self.output)


if __name__ == "__main__":
    unittest.main()
