"""Two closed evidence domains; source fixtures never authorize a live lease."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest
from hepta import hia_native_read_release_subject as contract

FIXTURES = Path(__file__).parent / "fixtures"
FIXTURE_ROWS = (
    ("native_read_subject_v2_source_fixture.json", 11926,
     "15642a47a96737ca6644764750a64f57e84e0e10a62d0ce73c68290d53be482a"),
    ("native_read_subject_v2_core82624_source_fixture.json", 11957,
     "698db960598660bf561af47363eea1109bee73d3fac0b424de5a01d5f47d3696"),
)


class NativeReadEvidenceDomainSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.originals = tuple((FIXTURES / row[0]).read_bytes() for row in FIXTURE_ROWS)
        for raw, (_, size, digest) in zip(cls.originals, FIXTURE_ROWS):
            assert len(raw) == size and sha256(raw).hexdigest() == digest
        cls.subjects = tuple(json.loads(raw) for raw in cls.originals)

    @staticmethod
    def rebound(value):
        # Keep the mutation internally consistent. A stale derived digest
        # must not be the reason a mixed or unknown source domain is refused.
        material = contract._native_identity(value)
        value["identity"] = material["bindings"]
        encoded = contract.canonical(material, newline=False)
        value["native_identity"]["bytes"] = len(encoded)
        value["native_identity"]["sha256"] = sha256(encoded).hexdigest()
        return contract.canonical(value)

    def test_both_deidentified_source_fixtures_preserve_wire_and_four_domains(self):
        old, new = self.subjects
        for raw, row in zip(self.originals, FIXTURE_ROWS):
            self.assertEqual(contract.canonical(contract.validate_subject(raw)), raw)
            self.assertEqual(contract.journal_binding(raw).subject_sha256, row[2])
        binding = contract.journal_binding(self.originals[1])
        self.assertEqual(binding.collection_sha256, old["collection"]["sha256"])
        self.assertEqual(binding.inventory_sha256, old["installation"]["inventory_sha256"])
        material = contract._native_identity(new)
        encoded = contract.canonical(material, newline=False)
        self.assertEqual(len(encoded), 7768)
        self.assertEqual(sha256(encoded).hexdigest(),
                         "21907de51d92eace49aba92fda05de6445135082480bd9a01bbb642057ddd625")
        self.assertEqual(material["bindings"], new["identity"])
        for key in ("backend_sha256", "worker_sha256"):
            self.assertNotEqual(old["identity"][key], new["identity"][key])
        self.assertEqual(old["identity"]["native_helpers_sha256"], new["identity"]["native_helpers_sha256"])
        self.assertEqual(new["limits"], contract.LIMITS)
        self.assertEqual(len(new["roles"]), 19)
        self.assertEqual(len(new["installation"]["inventory"]["files"]), 27)
        for key in ("cold_qualified", "final_release_pair_qualified", "installed_worker_qualified",
                    "ordinary_mcp_worker_qualified", "release_or_recovery_qualified",
                    "subject_publication_authorized", "whole_worker_release_qualified"):
            self.assertIs(material[key], False)

    def test_every_mixed_three_schema_tuple_is_rejected(self):
        for index, original in enumerate(self.subjects):
            other = self.subjects[1 - index]
            for mask in range(1, 7):
                value = deepcopy(original)
                for bit, name in enumerate(contract.EVIDENCE_ORDER):
                    if mask & (1 << bit):
                        value["evidence"][name]["schema"] = other["evidence"][name]["schema"]
                with self.subTest(domain=index, mask=mask), self.assertRaisesRegex(ValueError, "schema domain"):
                    contract.validate_subject(contract.canonical(value))

    def test_complete_relabel_without_its_original_source_is_rejected(self):
        for index, original in enumerate(self.subjects):
            value = deepcopy(original)
            for name in contract.EVIDENCE_ORDER:
                value["evidence"][name]["schema"] = self.subjects[1 - index]["evidence"][name]["schema"]
            with self.subTest(domain=index), self.assertRaisesRegex(ValueError, "source domain"):
                contract.validate_subject(self.rebound(value))

    def test_cross_domain_sources_refuse_even_after_identity_is_rebound(self):
        for index, original in enumerate(self.subjects):
            other = self.subjects[1 - index]
            for field in ("core", "core_snapshot", "source_profiles"):
                value = deepcopy(original)
                value["source"][field] = deepcopy(other["source"][field])
                with self.subTest(domain=index, field=field), self.assertRaisesRegex(ValueError, "source domain"):
                    contract.validate_subject(self.rebound(value))
            for component in contract.COMPONENTS:
                value = deepcopy(original)
                value["source"]["source_profiles"][component] = deepcopy(other["source"]["source_profiles"][component])
                with self.subTest(domain=index, component=component), self.assertRaisesRegex(ValueError, "source domain"):
                    contract.validate_subject(self.rebound(value))

    def test_unknown_source_refs_and_snapshot_refuse_after_identity_is_rebound(self):
        for index, original in enumerate(self.subjects):
            paths = [
                ("core", "commit"), ("core", "tree"), ("core_snapshot", "sha256"),
                *(("source_profiles", name, key) for name in contract.COMPONENTS for key in ("commit", "tree")),
            ]
            for path in paths:
                value = deepcopy(original)
                target = value["source"]
                for part in path[:-1]:
                    target = target[part]
                target[path[-1]] = "9" * len(target[path[-1]])
                with self.subTest(domain=index, path=path), self.assertRaisesRegex(ValueError, "source domain"):
                    contract.validate_subject(self.rebound(value))
            value = deepcopy(original)
            value["source"]["core_snapshot"]["bytes"] += 1
            with self.subTest(domain=index, field="snapshot bytes"), self.assertRaisesRegex(ValueError, "source domain"):
                contract.validate_subject(self.rebound(value))

    def test_unknown_profiles_and_similar_schema_names_remain_closed(self):
        for index, original in enumerate(self.subjects):
            for profile in ("core82624-native-word-read-worker-development-v1",
                            "linux-x86_64-native-worker-operator-snapshot-v1",
                            "linux-x86_64-native-read-word-operator-snapshot-v3"):
                value = deepcopy(original)
                value["profile"] = profile
                with self.subTest(domain=index, profile=profile), self.assertRaises(ValueError):
                    contract.validate_subject(contract.canonical(value))
            for name in contract.EVIDENCE_ORDER:
                value = deepcopy(original)
                value["evidence"][name]["schema"] += ".retained"
                with self.subTest(domain=index, stage=name), self.assertRaisesRegex(ValueError, "schema domain"):
                    contract.validate_subject(contract.canonical(value))

    def test_report_references_do_not_gain_a_profile_or_launch_flag(self):
        for index, original in enumerate(self.subjects):
            for name in contract.EVIDENCE_ORDER:
                for field, content in (("profile", "development-v1"), ("qualified", True)):
                    value = deepcopy(original)
                    value["evidence"][name][field] = content
                    with self.subTest(domain=index, stage=name, field=field), self.assertRaises(ValueError):
                        contract.validate_subject(contract.canonical(value))
        # Actual report profiles and execution facts are authenticated from
        # captured BUILD bytes, not extra declarations added to this subject.

    def test_retained_catalog_data_projection_does_not_grant_current_admission(self):
        for index, original in enumerate(self.subjects):
            value = deepcopy(original)
            value["source"]["catalog"] = {"bytes": 451039, "sha256": "e" * 64}
            raw = self.rebound(value)
            with self.subTest(domain=index):
                self.assertEqual(contract.canonical(contract.validate_subject(raw)), raw)
                material = contract._native_identity(json.loads(raw))
                self.assertIs(material["subject_publication_authorized"], False)
                self.assertIs(material["release_or_recovery_qualified"], False)
        # Synthetic retained data only; no current-catalog, captured evidence,
        # filesystem, launch or lease authority is implied.


if __name__ == "__main__":
    unittest.main()
