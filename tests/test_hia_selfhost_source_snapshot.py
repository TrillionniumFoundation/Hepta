"""Fresh source-snapshot admission and mutation timing; no native execution."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_selfhost_contract as contract


class SourceSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-fresh-source-snapshot-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        # A small real filesystem fixture uses the production inventory walker,
        # contract builder and validator. No fixture file is executed or imported.
        for name, value in (
            ("SOURCE_FILES", ("tools/seed.py",)),
            ("CURRENT_MODULE_FILES", ()),
            ("CURRENT_MODULE_DIRECTORIES", ("hepta", "tools")),
        ):
            inventory = patch.object(contract, name, value)
            inventory.start()
            self.addCleanup(inventory.stop)
        for name, raw in {
            "tools/seed.py": b"seed = 17\n",
            "hepta/__init__.py": b"",
            "hepta/checker.py": b"value = 29\n",
            "rust/hia-core-shadow/Cargo.toml": b"[package]\nname = 'fixture'\n",
            "rust/hia-core-shadow/Cargo.lock": b"version = 3\n",
        }.items():
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        self.contract_path = self.root / contract.CONTRACT_PATH
        self.contract_path.parent.mkdir(parents=True, exist_ok=True)
        self.write_contract()

    def write_contract(self):
        value = contract.support_contract(self.root)
        self.contract_path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")
        return value

    def manifest(self):
        return {**contract.file_digests(self.root),
                contract.CONTRACT_PATH: sha256(self.contract_path.read_bytes()).hexdigest()}

    def snapshot(self):
        return contract.validated_snapshot(self.root)

    def test_one_content_scan_produces_legacy_equal_manifest_and_detached_values(self):
        expected = self.manifest()
        legacy = contract.validate_contract(self.root)
        with patch.object(contract, "file_digests", wraps=contract.file_digests) as scan:
            declared, manifest = self.snapshot()
        self.assertEqual(scan.call_count, 1)
        self.assertEqual(declared, legacy)
        self.assertEqual(manifest, expected)
        declared["source_identity"]["files"]["tools/seed.py"] = "0" * 64
        self.assertEqual(manifest, expected)

    def test_new_calls_rescan_and_cannot_reuse_a_modified_returned_manifest(self):
        _, first = self.snapshot()
        first["hepta/checker.py"] = "0" * 64
        real_scan = contract.file_digests
        with patch.object(contract, "file_digests", wraps=real_scan) as scan:
            _, second = self.snapshot()
            (self.root / "hepta/checker.py").write_bytes(b"value = 31\n")
            self.write_contract()
            _, third = self.snapshot()
        self.assertEqual(scan.call_count, 3)  # two snapshots plus explicit fixture regeneration
        self.assertNotEqual(first, second)
        self.assertNotEqual(second, third)
        self.assertEqual(third, self.manifest())

    def test_every_bootstrap_hia_source_is_in_the_cold_and_release_inventory(self):
        names = set(contract.bootstrap_source_files(contract.ROOT))
        disk = {p.relative_to(contract.ROOT).as_posix()
                for p in (contract.ROOT / "examples/hia_bootstrap").rglob("*.hepta")}
        for name in ("agent_schema", "agent_verify_response_schema", "controller_install", "worker_prepare"):
            self.assertIn("examples/hia_bootstrap/"+name+".hepta", disk)
        self.assertFalse(disk - names)

    def test_bootstrap_membership_and_same_size_content_are_bound(self):
        key = "examples/hia_bootstrap/nested/consumer.hepta"
        path = self.root / key
        path.parent.mkdir(parents=True)
        path.write_bytes(b"first")
        with self.assertRaisesRegex(ValueError, "source closure"):
            self.snapshot()
        self.write_contract()
        self.assertEqual(self.snapshot()[1][key], sha256(b"first").hexdigest())
        path.write_bytes(b"other")
        with self.assertRaisesRegex(ValueError, "source closure"):
            self.snapshot()
        path.unlink()
        with self.assertRaisesRegex(ValueError, "source closure"):
            self.snapshot()

    def test_bootstrap_membership_change_during_capture_is_rejected(self):
        path = self.root / "examples/hia_bootstrap/late.hepta"
        path.parent.mkdir(parents=True)
        with self.change_after_hash(lambda: path.write_bytes(b"late")):
            with self.assertRaisesRegex(ValueError, "source changed"):
                self.snapshot()

    def test_bootstrap_symlink_is_not_a_release_member(self):
        path = self.root / "examples/hia_bootstrap/alias.hepta"
        path.parent.mkdir(parents=True)
        path.symlink_to(self.root / "tools/seed.py")
        with self.assertRaisesRegex(ValueError, "ordinary bootstrap"):
            self.snapshot()

    def test_changed_source_before_snapshot_is_rejected(self):
        (self.root / "tools/seed.py").write_bytes(b"seed = 18\n")
        with self.assertRaisesRegex(ValueError, "source closure"):
            self.snapshot()

    def test_broadened_contract_is_rejected(self):
        declared = json.loads(self.contract_path.read_bytes())
        declared["limits"]["functions"] += 1
        self.contract_path.write_text(json.dumps(declared))
        with self.assertRaisesRegex(ValueError, "source closure"):
            self.snapshot()

    def test_added_and_removed_dynamic_python_members_are_rejected(self):
        new = self.root / "hepta/new_checker.py"
        new.write_bytes(b"new = 1\n")
        with self.assertRaisesRegex(ValueError, "source closure"):
            self.snapshot()
        new.unlink()
        (self.root / "hepta/checker.py").unlink()
        with self.assertRaisesRegex(ValueError, "source closure"):
            self.snapshot()

    def change_after_hash(self, action):
        real_scan = contract.file_digests
        def changed(root):
            result = real_scan(root)
            action()
            return result
        return patch.object(contract, "file_digests", side_effect=changed)

    def test_source_changed_after_its_hash_is_rejected_before_admission(self):
        source = self.root / "tools/seed.py"
        with self.change_after_hash(lambda: source.write_bytes(b"seed = 19\n")):
            with self.assertRaisesRegex(ValueError, "source changed"):
                self.snapshot()

    def test_same_byte_file_replacement_during_scan_is_rejected(self):
        source = self.root / "tools/seed.py"
        def replace():
            other = source.with_suffix(".replacement")
            other.write_bytes(source.read_bytes())
            other.replace(source)
        with self.change_after_hash(replace):
            with self.assertRaisesRegex(ValueError, "source changed"):
                self.snapshot()

    def test_source_permission_change_during_scan_is_rejected(self):
        source = self.root / "tools/seed.py"
        original = source.stat().st_mode & 0o777
        with self.change_after_hash(lambda: source.chmod(original ^ 0o100)):
            with self.assertRaisesRegex(ValueError, "source changed"):
                self.snapshot()

    def test_new_python_module_after_inventory_hash_is_rejected(self):
        added = self.root / "hepta/late_checker.py"
        with self.change_after_hash(lambda: added.write_bytes(b"late = 1\n")):
            with self.assertRaisesRegex(ValueError, "source changed"):
                self.snapshot()

    def test_exact_contract_bytes_cannot_change_during_scan(self):
        before = self.contract_path.read_bytes()
        with self.change_after_hash(lambda: self.contract_path.write_bytes(before + b"\n")):
            with self.assertRaisesRegex(ValueError, "contract bytes changed"):
                self.snapshot()

    def produce_reference(self, builder):
        from tools import hia_selfhost_references as refs
        with patch.object(refs, "validated_snapshot", side_effect=self.snapshot), \
                patch.object(refs.importlib, "import_module",
                             return_value=SimpleNamespace(independent_reference=builder)):
            return refs.produce("names")

    def test_reference_has_two_independent_complete_scans_and_no_cached_result(self):
        built = []
        def builder():
            built.append(len(built))
            return {"fixture_result": len(built)}
        with patch.object(contract, "file_digests", wraps=contract.file_digests) as scan:
            first = self.produce_reference(builder)
            second = self.produce_reference(builder)
        self.assertEqual(scan.call_count, 4)
        self.assertEqual(len(built), 2)
        self.assertEqual(first["source_manifest_sha256"], second["source_manifest_sha256"])
        self.assertNotEqual(first["reference_sha256"], second["reference_sha256"])

    def test_reference_rejects_a_new_matching_contract_after_work(self):
        def builder():
            (self.root / "tools/seed.py").write_bytes(b"seed = 23\n")
            self.write_contract()
            return {"fixture_result": 1}
        with self.assertRaisesRegex(ValueError, "reference source changed"):
            self.produce_reference(builder)

    def test_reference_keeps_exact_contract_byte_identity_after_work(self):
        def builder():
            self.contract_path.write_bytes(self.contract_path.read_bytes() + b"\n")
            return {"fixture_result": 1}
        with self.assertRaisesRegex(ValueError, "reference source changed"):
            self.produce_reference(builder)

    def phase_request(self):
        from tools import qualify_hia_selfhost as qualifier
        inputs = {}
        for name in ("native_observer", "compiler", "source", "sample", "modified_source", "reference"):
            path = self.root / ("input-" + name)
            raw = b"{}" if name == "reference" else name.encode()
            path.write_bytes(raw)
            inputs[name] = {"path": str(path), "sha256": sha256(raw).hexdigest()}
        request = {"schema": "hepta.hia.selfhost-phase-request.v1", "family": "names",
                   "compiler_label": "original", "directory": str(self.root / "phase"),
                   "inputs": inputs, "source_manifest_sha256": qualifier._phase_manifest_digest(self.manifest())}
        path = self.root / "request.json"
        path.write_text(json.dumps(request))
        return path, request

    def run_phase(self, request, action=None):
        from tools import qualify_hia_selfhost as qualifier
        from tools import hia_selfhost_names as names
        def family(directory, compiler, checks, reference, label):
            if action is not None:
                action()
            checks["synthetic_source_admission_only"] = True
            return []
        with patch.object(qualifier, "validated_snapshot", side_effect=self.snapshot), \
                patch.object(qualifier, "source_manifest", side_effect=self.manifest), \
                patch.object(qualifier, "NATIVE_OBSERVER", None), \
                patch.object(names, "qualify", side_effect=family):
            return qualifier.qualification_phase(request)

    def test_phase_keeps_parent_manifest_and_independent_after_scan(self):
        request, document = self.phase_request()
        with patch.object(contract, "file_digests", wraps=contract.file_digests) as scan:
            result = self.run_phase(request)
        self.assertEqual(scan.call_count, 2)
        self.assertEqual(result["source_manifest_sha256"], document["source_manifest_sha256"])
        self.assertEqual(result["status"], "PASS")
        document["source_manifest_sha256"] = "0" * 64
        request.write_text(json.dumps(document))
        with self.assertRaisesRegex(ValueError, "phase source identity differs"):
            self.run_phase(request, lambda: self.fail("family ran before parent admission"))

    def test_phase_rejects_source_and_contract_changes_after_family(self):
        for filename, addition in (("tools/seed.py", b"# changed\n"),
                                   (contract.CONTRACT_PATH, b"\n")):
            with self.subTest(filename=filename):
                path = self.root / filename
                original = path.read_bytes()
                request, _ = self.phase_request()
                try:
                    with self.assertRaisesRegex(ValueError, "phase source changed"):
                        self.run_phase(request, lambda: path.write_bytes(original + addition))
                finally:
                    path.write_bytes(original)

    def test_phase_keeps_both_input_byte_checks(self):
        request, document = self.phase_request()
        path = Path(document["inputs"]["compiler"]["path"])
        with self.assertRaisesRegex(ValueError, "phase input changed: compiler"):
            self.run_phase(request, lambda: path.write_bytes(b"changed compiler input"))


class RepositorySourceSnapshotTests(unittest.TestCase):
    def test_complete_current_closure_matches_the_existing_manifest(self):
        from tools.qualify_hia_selfhost import source_manifest, QUALIFICATION_WORKERS, QUALIFICATION_FAMILIES
        from tools.hia_selfhost_references import snapshot, BUILDERS
        declared, actual = contract.validated_snapshot()
        self.assertEqual(actual, source_manifest())
        self.assertEqual(actual, snapshot())
        self.assertEqual(set(actual) - {contract.CONTRACT_PATH}, set(declared["source_identity"]["files"]))
        self.assertIn("tests/test_hia_selfhost_source_snapshot.py", actual)
        self.assertEqual(QUALIFICATION_WORKERS, 2)
        self.assertEqual(len(QUALIFICATION_FAMILIES) * 2, 38)
        self.assertEqual(len(BUILDERS), 17)


if __name__ == "__main__":
    unittest.main()
