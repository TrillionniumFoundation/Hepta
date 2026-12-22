"""Pure native Read subject projection controls; no native policy calls."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest
from hepta import hia_native_read_release_subject as contract

FIXTURE = Path(__file__).parent / "fixtures/native_read_subject_v2_source_fixture.json"
FIXTURE_SHA256 = "6969391955b14d9740406cfac5c5e0cf14c5c50e587d72837d1e82f3207cc15d"


class NativeReadSubjectSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = FIXTURE.read_bytes()
        assert len(cls.raw) == 11890 and sha256(cls.raw).hexdigest() == FIXTURE_SHA256
        cls.subject = json.loads(cls.raw)

    def reject(self, value):
        with self.assertRaises((ValueError, TypeError)):
            contract.validate_subject(contract.canonical(value))

    def changes(self, path, replacements):
        for replacement in replacements:
            changed = deepcopy(self.subject)
            target = changed
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = replacement
            self.reject(changed)

    def test_real_source_fixture_roundtrip_and_exact_journal_bindings(self):
        self.assertEqual(contract.canonical(contract.validate_subject(self.raw)), self.raw)
        binding = contract.journal_binding(self.raw)
        self.assertEqual(binding.subject_sha256, FIXTURE_SHA256)
        self.assertEqual(binding.collection_sha256, "6f2479b8e827dafbbb9c073b39448bab1efba9be34aaa96f79460413d24e66f8")
        self.assertEqual(binding.inventory_sha256, "953fccab394ff7b6f0213b11f9c80f51a15dfdf7404fb0b37c1568bdd82569ff")

    def test_original_native_identity_wire_and_false_qualification_flags(self):
        value = contract._native_identity(self.subject)
        encoded = contract.canonical(value, newline=False)
        self.assertEqual(len(encoded), 7768)
        self.assertEqual(sha256(encoded).hexdigest(), "a658851fdf7646c725677ba10fbe0c58e1f7fb768527992430258b3461370f4d")
        self.assertIn("retained_B3", value["backend"])
        self.assertNotIn("retained_b3", value["backend"])
        for key in ("python_installation_identity_used", "cold_qualified", "final_release_pair_qualified",
                    "installed_worker_qualified", "ordinary_mcp_worker_qualified", "release_or_recovery_qualified",
                    "subject_publication_authorized", "whole_worker_release_qualified"):
            self.assertIs(value[key], False)

    def test_v1_and_python_profiles_are_not_reinterpreted(self):
        for field, value in (("schema", "hepta.hia.worker-release-subject.v1"),
                             ("selection_kind", "operator-pinned-manifest-v1"),
                             ("profile", "linux-x86_64-native-worker-operator-snapshot-v1"),
                             ("implementation", "python-source-worker")):
            self.changes([field], [value])

    def test_top_level_unknown_and_missing_fields(self):
        for key in ("python_executable", "fallback", "qualified", "argv", "artifact_roots"):
            changed = deepcopy(self.subject)
            changed[key] = True
            self.reject(changed)
        for key in contract.SUBJECT_FIELDS:
            changed = deepcopy(self.subject)
            del changed[key]
            self.reject(changed)

    def test_duplicate_noncanonical_and_nonfinite_json(self):
        for raw in (self.raw + b"\n", self.raw[:-1], b" " + self.raw,
                    self.raw.replace(b'"schema":', b'"schema":"duplicate","schema":', 1), b'{"schema":NaN}\n'):
            with self.assertRaises(ValueError):
                contract.validate_subject(raw)

    def test_every_original_resource_value_and_type(self):
        for key, value in contract.LIMITS.items():
            self.changes(["limits", key], [value + 1 if type(value) is int else "fallback", True])

    def test_full_inventory_order_count_mode_kind_and_extent(self):
        rows = self.subject["installation"]["inventory"]["files"]
        self.changes(["installation", "inventory", "files"], [rows[:-1], list(reversed(rows))])
        for key, bad in (("path", "../other"), ("mode", 0o700), ("bytes", True),
                         ("kind", "Store-module"), ("component", "artifact"), ("sha256", "0" * 64)):
            self.changes(["installation", "inventory", "files", 0, key], [bad])

    def test_complete_inventory_digest_and_launcher_binding(self):
        self.changes(["installation", "inventory_sha256"], ["a" * 64])
        self.changes(["installation", "launcher", "sha256"], ["b" * 64])
        self.changes(["installation", "inventory", "directories"], [[], [{"path": "other", "mode": 0o500}]])

    def test_original_single_volume_collection_extent(self):
        for key in ("bytes", "volumes", "members", "manifest_bytes"):
            self.changes(["collection", key], [self.subject["collection"][key] + 1, True])
        self.changes(["collection", "format"], ["HIAREL01"])

    def test_all_original_roles_order_and_complete_image_identity(self):
        for index in range(19):
            for key, bad in (("ordinal", True), ("name", "other"), ("bytes", 64), ("sha256", "d" * 64)):
                self.changes(["roles", index, key], [bad])
        self.changes(["roles"], [self.subject["roles"][:-1]])

    def test_source_and_identity_cannot_alias_python_or_change_original_domains(self):
        for key in ("worker_sha256", "backend_sha256", "catalog_sha256", "native_helpers_sha256"):
            self.changes(["identity", key], ["a" * 64])
        changed = deepcopy(self.subject)
        del changed["source"]["source_profiles"]["carrier"]
        self.reject(changed)
        self.changes(["source", "core", "tree"], ["b" * 40])

    def test_external_paths_remain_canonical_distinct_and_outside_installation(self):
        for name in ("capsule", "native_identity"):
            self.changes([name, "path"], [self.subject["installation"]["root"] + "/external"])
        self.changes(["native_identity", "path"], [self.subject["capsule"]["path"]])
        self.changes(["capsule", "path"], ["relative", "/", "/bad/../path", "/bad//path", "/bad\0path"])

    def test_all_three_report_obligations_remain_explicit(self):
        for name in ("installation", "capsule", "ordinary_read"):
            changed = deepcopy(self.subject)
            del changed["evidence"][name]
            self.reject(changed)
            self.changes(["evidence", name, "schema"], ["hepta.hia.native-worker-install.v1"])
        self.changes(["evidence", "ordinary_read", "report", "sha256"], ["0" * 64])

    def test_original_platform_and_whole_authority_length(self):
        self.changes(["launcher_platform", "sha256"], ["a" * 64])
        self.changes(["capsule_authority", "bytes"], [self.subject["capsule_authority"]["bytes"] + 1])


if __name__ == "__main__":
    unittest.main()
