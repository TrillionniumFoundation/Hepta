"""Source-domain staging controls; these do not grant cold qualification."""
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_native_sdist as staging
from tools.hia_selfhost_contract import CONTRACT_PATH
from tools.hia_release_contract import validate_release_contract as actual_contract_reader


class SourceSnapshotAuthorityTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-snapshot-authority-")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / "source"
        self.root.mkdir()
        self.contents = {
            "Makefile": b"# declared native build input\n",
            "native/owner.hepta": b"synthetic native source; never compiled\n",
            "rust/hia-core-shadow/src/extra.rs": b"// declared hosted source\n",
            "tools/author.py": b"# explicit development input\n",
            "hepta/extra.py": b"# complete Python package input\n",
            "pyproject.toml": b"# frontend input\n",
        }
        for name, raw in self.contents.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        self.contract = {"source_identity": {"files": {
            name: sha256(self.contents[name]).hexdigest()
            for name in ("Makefile", "native/owner.hepta", "rust/hia-core-shadow/src/extra.rs")
        }}}
        self.contract_path = self.root / CONTRACT_PATH
        self.contract_path.parent.mkdir(parents=True)
        self.contract_path.write_text(json.dumps(self.contract))
        self.git("init", "-q")
        self.git("add", "--all")
        self.git("-c", "user.name=Snapshot control", "-c",
                 "user.email=snapshot@example.invalid", "commit", "-qm", "Snapshot controls")
        self.stack = self.enterContext(ExitStack())
        self.stack.enter_context(patch("tools.hia_selfhost_contract.SOURCE_FILES",
                                       ("tools/author.py",)))
        self.stack.enter_context(patch.object(staging, "REQUIRED",
                                             ("pyproject.toml", CONTRACT_PATH)))
        self.validation = self.stack.enter_context(patch(
            "tools.hia_release_contract.validate_release_contract",
            return_value=deepcopy(self.contract)))
        self.counter = 0

    def git(self, *args):
        return subprocess.check_output(["/usr/bin/git", *args], cwd=self.root,
                                       stderr=subprocess.PIPE, text=True)

    def destination(self):
        self.counter += 1
        path = self.base / ("snapshot-" + str(self.counter))
        path.mkdir()
        return path

    def test_native_and_hosted_declared_members_survive_materialization(self):
        for domain in ("native", "hosted-reference"):
            with self.subTest(domain=domain):
                contract = deepcopy(self.contract)
                contract["control_source_domain"] = domain
                self.contract_path.write_text(json.dumps(contract))
                self.validation.return_value = contract
                destination = self.destination()
                record = staging.stage_source_snapshot(destination, root=self.root)
                self.validation.assert_called_with(self.root)
                self.assertEqual(set(record["files"]), set(self.contents) | {CONTRACT_PATH})
                for name, raw in self.contents.items():
                    self.assertEqual((destination / name).read_bytes(), raw, name)
                    self.assertEqual(record["files"][name]["sha256"], sha256(raw).hexdigest())
                with staging.materialized_source(destination) as (source, identity):
                    self.assertNotEqual(identity["new_build_source_head"], record["origin_head"])
                    self.assertFalse(identity["historical_commit_recovered"])
                    self.assertEqual(json.loads((source / CONTRACT_PATH).read_bytes()), contract)
                    for name, raw in self.contents.items():
                        self.assertEqual((source / name).read_bytes(), raw, name)

    def test_contract_refusal_precedes_copy_and_marker(self):
        destination = self.destination()
        self.validation.side_effect = ValueError("control contract is incomplete")
        with self.assertRaisesRegex(ValueError, "contract is incomplete"):
            staging.stage_source_snapshot(destination, root=self.root)
        self.assertEqual(list(destination.iterdir()), [])

    def test_change_after_contract_admission_is_not_relabelled_as_valid_source(self):
        destination = self.destination()
        def admit_then_change(root):
            (root / "Makefile").write_bytes(b"changed after admission\n")
            return deepcopy(self.contract)
        self.validation.side_effect = admit_then_change
        with self.assertRaisesRegex(ValueError, "differs from the admitted contract"):
            staging.stage_source_snapshot(destination, root=self.root)
        self.assertFalse((destination / staging.MARKER).exists())

    def test_contract_itself_changed_after_validation_cannot_enter_snapshot(self):
        destination = self.destination()
        def admit_then_replace_contract(root):
            changed = deepcopy(self.contract)
            changed["unvalidated_control"] = True
            (root / CONTRACT_PATH).write_text(json.dumps(changed))
            return deepcopy(self.contract)
        self.validation.side_effect = admit_then_replace_contract
        with self.assertRaisesRegex(ValueError, "source contract changed during admission"):
            staging.stage_source_snapshot(destination, root=self.root)
        self.assertEqual(list(destination.iterdir()), [])
        self.assertFalse((destination / staging.MARKER).exists())

    def test_missing_or_redirected_declared_member_cannot_disappear_from_snapshot(self):
        original = self.root / "Makefile"
        for redirected in (False, True):
            with self.subTest(redirected=redirected):
                destination = self.destination()
                original.unlink()
                if redirected:
                    outside = self.base / "outside"
                    outside.write_bytes(self.contents["Makefile"])
                    original.symlink_to(outside)
                with self.assertRaises((ValueError, FileNotFoundError)):
                    staging.stage_source_snapshot(destination, root=self.root)
                self.assertFalse((destination / staging.MARKER).exists())
                if original.is_symlink():
                    original.unlink()
                original.write_bytes(self.contents["Makefile"])

    def test_change_during_actual_copy_is_refused_before_snapshot_marker(self):
        destination = self.destination()
        copy = shutil.copyfileobj
        def copy_then_change(inp, out, length):
            copy(inp, out, length)
            if Path(inp.name).name == "Makefile":
                Path(inp.name).write_bytes(b"changed during copying\n")
        with patch.object(staging.shutil, "copyfileobj", side_effect=copy_then_change):
            with self.assertRaisesRegex(ValueError, "changed during staging"):
                staging.stage_source_snapshot(destination, root=self.root)
        self.assertFalse((destination / staging.MARKER).exists())

    def test_complete_snapshot_rejects_later_native_file_tampering(self):
        destination = self.destination()
        staging.stage_source_snapshot(destination, root=self.root)
        (destination / "native/owner.hepta").write_bytes(b"replacement\n")
        with self.assertRaisesRegex(ValueError, "source changed"):
            with staging.materialized_source(destination):
                self.fail("a changed native input reached the portable build")

    def test_actual_domain_reader_refuses_incomplete_or_foreign_contract_before_copy(self):
        self.validation.side_effect = actual_contract_reader
        for roles in (None, {"authoring_authority": "foreign-authority.json"}):
            with self.subTest(roles=roles):
                contract = deepcopy(self.contract)
                if roles is not None:
                    contract["source_identity"]["roles"] = roles
                self.contract_path.write_text(json.dumps(contract))
                destination = self.destination()
                with self.assertRaisesRegex(ValueError, "source roles|source contract domain"):
                    staging.stage_source_snapshot(destination, root=self.root)
                self.assertEqual(list(destination.iterdir()), [])

    def test_same_bytes_contract_inode_or_mode_change_during_validation_is_refused(self):
        raw = self.contract_path.read_bytes()
        for kind in ("inode", "mode"):
            with self.subTest(kind=kind):
                self.contract_path.write_bytes(raw)
                self.contract_path.chmod(0o644)
                def admit_then_change(root):
                    if kind == "inode":
                        replacement = self.base / "contract-replacement"
                        replacement.write_bytes(raw)
                        replacement.replace(root / CONTRACT_PATH)
                    else:
                        (root / CONTRACT_PATH).chmod(0o600)
                    return deepcopy(self.contract)
                self.validation.side_effect = admit_then_change
                destination = self.destination()
                with self.assertRaisesRegex(ValueError, "source contract changed during admission"):
                    staging.stage_source_snapshot(destination, root=self.root)
                self.assertEqual(list(destination.iterdir()), [])

    def test_final_source_readback_refuses_before_publishing_snapshot_marker(self):
        destination = self.destination()
        copy = shutil.copyfileobj
        def copy_last_then_change_prior_input(inp, out, length):
            copy(inp, out, length)
            if Path(inp.name).name == "author.py":
                (self.root / "Makefile").write_bytes(b"changed after its earlier copy\n")
        with patch.object(staging.shutil, "copyfileobj", side_effect=copy_last_then_change_prior_input):
            with self.assertRaisesRegex(ValueError, "source input changed at staging readback"):
                staging.stage_source_snapshot(destination, root=self.root)
        self.assertFalse((destination / staging.MARKER).exists())


if __name__ == "__main__":
    unittest.main()
