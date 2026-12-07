"""Exercise capture-to-freeze byte custody; fixtures do not claim native execution."""
from pathlib import Path
from hashlib import sha256
import copy
import json
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import build_hia_source_freeze as subject
from tools import capture_hia_native_preparation_products as capture

ROOT = Path(__file__).resolve().parents[1]


class FreezeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-source-freeze-")
        cls.root = Path(cls.temporary.name)
        cls.source = cls.root / "source"
        cls.source.mkdir()
        authority = (ROOT / capture.AUTHORITY).read_bytes()
        cls.paths = json.loads(authority)["paths"]
        for name in [*cls.paths, *capture.DEVELOPMENT, capture.DEVELOPMENT_ALIAS]:
            path = cls.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(("source fixture: " + name + "\n").encode())
        (cls.source / capture.AUTHORITY).write_bytes(authority)
        (cls.source / capture.DEVELOPMENT_ALIAS).write_bytes((cls.source / capture.ALIAS_NATIVE_SOURCE).read_bytes())
        metadata = {"schema": "fixture-native-metadata", "source_identity": {"files": {}}, "retained": True}
        (cls.source / subject.METADATA).write_bytes(subject.encoded(metadata))
        expected = {name: sha256((cls.source / name).read_bytes()).hexdigest()
                    for name in cls.paths if name != subject.CONTRACT}
        old = copy.deepcopy(metadata)
        old["source_identity"]["files"] = dict(expected)
        # The source repair is already committed; the previous contract still has its old digest.
        old["source_identity"]["files"][subject.PROTECTED[0]] = "0" * 64
        (cls.source / subject.CONTRACT).write_bytes(subject.encoded(old))
        cls.git("init", "--quiet")
        cls.git("add", ".")
        cls.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                "commit", "--quiet", "-m", "immutable source fixture")
        cls.head = cls.git("rev-parse", "HEAD").decode().strip()
        cls.derivation = cls.root / "derivation"
        cls.derivation.mkdir()
        prep = cls.derivation / "preparation"
        inputs = cls.derivation / "source-input"
        prep.mkdir()
        inputs.mkdir()
        names = sorted([*cls.paths, *capture.DEVELOPMENT])
        before = {name: subject.pin((cls.source / name).read_bytes()) for name in names}
        identity = capture._identity(cls.source, cls.head)
        input_rows = []
        for name in cls.paths:
            raw = (cls.source / name).read_bytes()
            input_rows.append({"path": name, "git_mode": "100644", "git_blob": subject.blob(raw), **subject.pin(raw)})
        manifest = b"HIASXM01" + struct.pack("<3Q", len(cls.paths), 1, 0) + b"".join(
            struct.pack("<2Q", len(row["path"].encode()), row["bytes"])
            + bytes.fromhex(row["sha256"]) + row["path"].encode() for row in input_rows)
        input_report = {"schema": "hepta.hia.committed-native-input-manifest.v1",
                        "source_before": identity, "source_after": identity,
                        "all_git_blob_and_descriptor_bytes_verified": True,
                        "authority": subject.pin(authority), "files": input_rows,
                        "manifest": subject.pin(manifest),
                        "authority_profile": {"name": capture.PROFILE, "paths": 1910,
                                              "complete_authority": capture.AUTHORITY_PIN}}
        (inputs / "report.json").write_bytes(subject.encoded(input_report))
        (inputs / "source-manifest.hiasxm").write_bytes(manifest)
        new = copy.deepcopy(old)
        new["source_identity"]["files"] = expected
        native = subject.encoded(new)
        (cls.source / subject.CONTRACT).write_bytes(native)
        after = {name: subject.pin((cls.source / name).read_bytes()) for name in names}
        inventory = b"HIASPI01" + struct.pack("<Q", len(cls.paths)) + b"".join(
            struct.pack("<Q", len(name.encode()))
            + bytes.fromhex(before[name]["sha256"] if name == subject.CONTRACT else after[name]["sha256"])
            + name.encode() for name in cls.paths)
        meta = (cls.source / subject.METADATA).read_bytes()
        wire = b"HIASCG01" + struct.pack("<3Q", len(meta), len(inventory), 0) + meta + inventory
        prep_report = {"schema": "hepta.hia.current-native-source-preparation.v1", "passed": True,
                       "source": str(cls.source), "base_commit": cls.head,
                       "frontend_vm_profile": "inline-read-guarded-word-c2-v1", "source_count": 1910,
                       "phase_count": 60, "qualification_nodes": 479890,
                       "plan_regeneration_twice_exact": True, "development_authoring": True,
                       "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
                       "changed_sources": [subject.CONTRACT], "changed_development_artifacts": [],
                       "native_contract": subject.pin(native),
                       "calls": [{"label": "native-contract-producer", "returncode": 0,
                                  "input": subject.pin(wire), "stdout": subject.pin(native)}]}
        for name, value in (("before-source-pins.json", before), ("after-source-pins.json", after),
                            ("report.json", prep_report)):
            (prep / name).write_bytes(subject.encoded(value))
        (prep / "native-contract-producer.stdout").write_bytes(native)
        (prep / "contract-producer-input.hiascg").write_bytes(wire)
        capture.capture(cls.source, prep, inputs, cls.head, cls.derivation / "preparation-products")
        cls.git("restore", "--source=HEAD", "--worktree", ".")

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    @classmethod
    def git(cls, *arguments):
        return subprocess.check_output(["/usr/bin/git", *arguments], cwd=cls.source, stderr=subprocess.PIPE)

    def run_freeze(self, derivation=None):
        output = self.root / ("export-" + self.id().rsplit(".", 1)[-1])
        return subject.freeze(self.source, derivation or self.derivation, self.head, output), output

    def mutated(self, member, transform):
        destination = self.root / ("mutation-" + self.id().rsplit(".", 1)[-1])
        shutil.copytree(self.derivation, destination)
        path = destination / member
        raw = path.read_bytes()
        path.chmod(0o600)
        path.write_bytes(transform(raw))
        return destination

    def test_complete_capture_exports_actual_contract_and_preserves_repairs(self):
        result, output = self.run_freeze()
        self.assertEqual([row["path"] for row in result["files"]], [subject.CONTRACT])
        self.assertEqual((output / result["files"][0]["member"]).read_bytes(),
                         (self.derivation / "preparation/native-contract-producer.stdout").read_bytes())
        self.assertFalse(result["whole_cold_qualified"])
        self.assertFalse(result["whole_native_delivery_qualified"])
        self.assertEqual(self.git("status", "--porcelain=v1", "--untracked-files=no"), b"")

    def test_native_producer_output_substitution_refuses(self):
        changed = self.mutated("preparation/native-contract-producer.stdout", lambda raw: raw + b" ")
        with self.assertRaisesRegex(ValueError, "captured native producer output"):
            self.run_freeze(changed)

    def test_native_producer_input_substitution_refuses(self):
        changed = self.mutated("preparation/contract-producer-input.hiascg", lambda raw: raw[:-1] + bytes([raw[-1] ^ 1]))
        with self.assertRaisesRegex(ValueError, "native producer input"):
            self.run_freeze(changed)

    def test_foreign_base_refuses(self):
        with self.assertRaisesRegex(ValueError, "different Git head"):
            subject.freeze(self.source, self.derivation, "0" * 40, self.root / "foreign-export")

    def test_partial_capture_refuses(self):
        def edit(raw):
            report = json.loads(raw)
            report["complete_preparation_snapshot"] = False
            return subject.encoded(report)
        changed = self.mutated("preparation-products/report.json", edit)
        with self.assertRaisesRegex(ValueError, "incomplete or foreign"):
            self.run_freeze(changed)

    def test_product_path_escape_refuses_before_any_write(self):
        def edit(raw):
            report = json.loads(raw)
            report["files"][0]["path"] = "../outside"
            return subject.encoded(report)
        changed = self.mutated("preparation-products/report.json", edit)
        with self.assertRaises(ValueError):
            self.run_freeze(changed)
        self.assertFalse((self.root / "outside").exists())

    def test_product_payload_substitution_refuses(self):
        changed = self.mutated("preparation-products/product-000000.bin", lambda raw: raw + b"forged")
        with self.assertRaisesRegex(ValueError, "captured product bytes"):
            self.run_freeze(changed)


if __name__ == "__main__":
    unittest.main()
