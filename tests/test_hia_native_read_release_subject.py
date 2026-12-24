"""Pure native Read subject projection controls; no native policy calls."""
from copy import deepcopy
import base64
from hashlib import sha256
import json
from pathlib import Path
import unittest
import zlib
from hepta import hia_native_read_release_subject as contract

FIXTURE = Path(__file__).parent / "fixtures/native_read_subject_v2_source_fixture.json"
FIXTURE_SHA256 = "15642a47a96737ca6644764750a64f57e84e0e10a62d0ce73c68290d53be482a"


class NativeReadSubjectSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = FIXTURE.read_bytes()
        assert len(cls.raw) == 11926 and sha256(cls.raw).hexdigest() == FIXTURE_SHA256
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

    def test_deidentified_source_fixture_roundtrip_and_exact_journal_bindings(self):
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


_DECLARED_DOMAIN_FIXTURE = "eNqlldtygjAQhu/7GLkWLXio9WWYmKwlU0hoEqiO47t3Ayhgx3HV/yrDZPfLHjkyqJUELYBtjkzw0lV5cyytkZUA23w2RaE82zBJFJswbwH9ME4UO00CcqcCnUkQObcgI829qiH6NVZGFriMuhdGEmrITVmA9lEdI8+JDAqOthmUnk8zxad3vUzRErlKO8/zHC8ZfTN0QVQf+idR1NAd+Kh76mPh33XR5QGvKc3tIQ13byYCiOoTsSWKmgg8fYN9Ngf/rZvwR+wOeb4vo4sfZyorsP1MwZW+iR3an+ers5m2No2bduSwGuYrHLcHD45tFst4vUjwTsaT5Qr9Ll9UyKswFkZljInqy5gQdcalTuOYZcYPYouT+WI5CG3+ogLLgse8gky38wFplazj9/UAtXhRAdWWLe0axQUct17tuPCj5K6I6pNLLge+Yls5jNe5EfKDqCfrya1VV4tgTVRPfKSqOa80DtYYSV6pF+Qj1bXwU4EbV5L8/7oQH5lK56/HkrwrLzxyr51OfQd37RvGcdDVsFP7sOH3JVgVNqOb4TZL222Wtouz+Tmk532Y1vGMnd7+AKZ5fF0="
_DECLARED_SUBJECT_FIXTURE = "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"


class DeclaredNativeReadSubjectSourceTests(unittest.TestCase):
    """Shared synthetic bytes test data admission, never installed qualification."""
    @classmethod
    def setUpClass(cls):
        cls.domain_raw = zlib.decompress(base64.b64decode(_DECLARED_DOMAIN_FIXTURE, validate=True))
        cls.raw = zlib.decompress(base64.b64decode(_DECLARED_SUBJECT_FIXTURE, validate=True))
        cls.domain_pin = "09d82c36bd126ae067b3e162dbaf4bc567880ae2c72eb94483b3f93155c5762a"
        assert len(cls.domain_raw) == 2118 and sha256(cls.domain_raw).hexdigest() == cls.domain_pin
        assert len(cls.raw) == 13933 and sha256(cls.raw).hexdigest() == "a8304f1e047e9f076cbb70b56db3ef668bbb250f69ac25ed9a83a471c4e07da8"
        cls.domain, cls.subject = json.loads(cls.domain_raw), json.loads(cls.raw)

    def reject(self, value, *, domain_raw=None, expected=None):
        with self.assertRaises((ValueError, TypeError)):
            contract.validate_subject_in_domain(contract.canonical(value),
                self.domain_raw if domain_raw is None else domain_raw,
                self.domain_pin if expected is None else expected)

    def reject_domain(self, value):
        raw = contract.canonical(value)
        pin = sha256(raw).hexdigest()
        # A later subject mismatch must not mask a declaration parser omission.
        with self.assertRaises(ValueError):
            contract._validate_declared_domain(raw, pin)
        self.reject(self.subject, domain_raw=raw, expected=pin)

    @staticmethod
    def at(value, path):
        for name in path:
            value = value[name]
        return value

    @staticmethod
    def repin_identity(subject):
        identity = contract._native_identity(subject)
        raw = contract.canonical(identity, newline=False)
        subject["identity"] = deepcopy(identity["bindings"])
        subject["native_identity"]["bytes"] = len(raw)
        subject["native_identity"]["sha256"] = sha256(raw).hexdigest()

    def bind(self, domain, subject=None):
        raw = contract.canonical(domain)
        pin = sha256(raw).hexdigest()
        value = deepcopy(self.subject if subject is None else subject)
        value["evidence_domain"] = {"bytes": len(raw), "sha256": pin, "declaration": deepcopy(domain)}
        return value, raw, pin

    def test_shared_synthetic_roundtrip_and_all_false_identity_flags(self):
        value = contract.validate_subject_in_domain(self.raw, self.domain_raw, self.domain_pin)
        self.assertEqual(contract.canonical(value), self.raw)
        self.assertEqual(value["evidence_domain"]["declaration"], self.domain)
        material = contract._native_identity(value)
        raw = contract.canonical(material, newline=False)
        self.assertEqual(len(raw), 7767)
        self.assertEqual(sha256(raw).hexdigest(), "70f80886aacf995680af63c15ef242dd033d8245f0042b9c35517c4a52fcfe1f")
        for name in ("python_installation_identity_used", "cold_qualified", "final_release_pair_qualified",
                     "installed_worker_qualified", "ordinary_mcp_worker_qualified", "release_or_recovery_qualified",
                     "subject_publication_authorized", "whole_worker_release_qualified"):
            self.assertIs(material[name], False)

    def test_legacy_and_declared_public_entries_never_cross(self):
        old = FIXTURE.read_bytes()
        self.assertEqual(sha256(old).hexdigest(), FIXTURE_SHA256)
        self.assertEqual(contract.canonical(contract.validate_subject(old)), old)
        for api in (contract.validate_subject, contract.journal_binding):
            with self.assertRaises(ValueError):
                api(self.raw)
        for api in (contract.validate_subject_in_domain, contract.journal_binding_in_domain):
            with self.assertRaises(ValueError):
                api(old, self.domain_raw, self.domain_pin)
            with self.assertRaises(TypeError):
                api(self.raw, self.domain_raw)
            for raw, pin in ((None, self.domain_pin), (self.domain_raw, None), (None, None)):
                with self.assertRaises(ValueError):
                    api(self.raw, raw, pin)
        relabeled = json.loads(old)
        relabeled["profile"] = self.subject["profile"]
        relabeled["selection_kind"] = self.subject["selection_kind"]
        relabeled["evidence_domain"] = deepcopy(self.subject["evidence_domain"])
        self.reject(relabeled)

    def test_every_declaration_object_is_closed(self):
        def objects(value, path=()):
            if type(value) is dict:
                yield path, tuple(value)
                for key, child in value.items():
                    yield from objects(child, (*path, key))
        for path, keys in objects(self.domain):
            for key in (*keys, "undeclared_field"):
                with self.subTest(path=path, key=key):
                    value = deepcopy(self.domain)
                    obj = self.at(value, path)
                    if key in keys:
                        del obj[key]
                    else:
                        obj[key] = False
                    self.reject_domain(value)

    def test_declared_schema_profile_prefix_and_report_protocol_are_exact(self):
        for key, bad in (("schema", "hepta.hia.native-read-evidence-domain.v2"),
                         ("profile", "c245"), ("source_prefix", "experiments/hia_native_worker_read_c245_v1/"),
                         ("source_prefix", "experiments/hia_native_worker_read_declared_v1/../")):
            value = deepcopy(self.domain)
            value[key] = bad
            self.reject_domain(value)
        for index, name in enumerate(contract.EVIDENCE_ORDER):
            for field, bad in (("schema", contract.EVIDENCE_DOMAINS[0]["schemas"][index]),
                               ("schema", contract.EVIDENCE_DOMAINS[1]["schemas"][index]),
                               ("schema", self.domain["evidence"][contract.EVIDENCE_ORDER[(index + 1) % 3]]["schema"]),
                               ("profile", "declared-native-word-read-development-v1")):
                value = deepcopy(self.domain)
                value["evidence"][name][field] = bad
                self.reject_domain(value)


    def test_declared_git_and_digest_fields_keep_strict_types_and_bounds(self):
        git_paths = [("source", "core")]
        git_paths += [("source", "source_profiles", name) for name in contract.COMPONENTS]
        git_paths += [("evidence", name, "producer") for name in contract.EVIDENCE_ORDER]
        for path in git_paths:
            for field in ("commit", "tree"):
                for bad in ("0" * 40, "a" * 39, "A" * 40, True, None):
                    value = deepcopy(self.domain)
                    self.at(value, path)[field] = bad
                    self.reject_domain(value)
        for name, maximum in (("core_snapshot", 8 << 20), ("retained_b3", 1 << 20), ("catalog", 1 << 20)):
            for field, bad in (("bytes", 0), ("bytes", -1), ("bytes", True), ("bytes", 1.0),
                               ("bytes", maximum + 1), ("sha256", "0" * 64),
                               ("sha256", "a" * 63), ("sha256", "A" * 64)):
                value = deepcopy(self.domain)
                value["source"][name][field] = bad
                self.reject_domain(value)

    def test_independent_source_count_is_strict_and_part_of_journal_identity(self):
        for bad in (0, -1, 100001, True, 1.0, "1234", None):
            value = deepcopy(self.domain)
            value["source_files"] = bad
            self.reject_domain(value)
        original = contract.journal_binding_in_domain(self.raw, self.domain_raw, self.domain_pin)
        for count in (1, 100000):
            # These are format boundaries, not assertions about captured files.
            value = deepcopy(self.domain)
            value["source_files"] = count
            subject, raw, pin = self.bind(value)
            actual = contract.journal_binding_in_domain(contract.canonical(subject), raw, pin)
            self.assertNotEqual(actual.subject_sha256, original.subject_sha256)
            self.assertEqual(actual.collection_sha256, original.collection_sha256)
            self.assertEqual(actual.inventory_sha256, original.inventory_sha256)
            self.assertEqual(subject["identity"], self.subject["identity"])
            self.reject(subject, domain_raw=raw, expected=self.domain_pin)

    def test_declaration_json_canonical_duplicate_finite_size_and_expected_pin(self):
        malformed = (self.domain_raw[:-1], self.domain_raw + b"\n", b" " + self.domain_raw,
                     json.dumps(self.domain, indent=2).encode() + b"\n",
                     self.domain_raw.replace(b'"source_files":1234', b'"source_files":1234,"source_files":1234'),
                     self.domain_raw.replace(b'"source_files":1234', b'"source_files":NaN'),
                     self.domain_raw.replace(b'"source_files":1234', b'"source_files":Infinity'),
                     b"\xff", b"", self.domain_raw + b" " * 65536)
        for raw in malformed:
            with self.subTest(bytes=len(raw)):
                with self.assertRaises(ValueError):
                    contract.validate_subject_in_domain(self.raw, raw, sha256(raw).hexdigest())
        for raw in (self.domain_raw.decode(), bytearray(self.domain_raw)):
            with self.assertRaises(ValueError):
                contract.validate_subject_in_domain(self.raw, raw, self.domain_pin)
        for pin in (None, True, "0" * 64, "A" * 64, "a" * 63, "b" * 64):
            with self.assertRaises(ValueError):
                contract.validate_subject_in_domain(self.raw, self.domain_raw, pin)

    def test_subject_embeds_the_exact_independently_captured_declaration(self):
        for key, bad in (("bytes", 2117), ("bytes", True), ("sha256", "a" * 64),
                         ("declaration", {}), ("declaration", [])):
            value = deepcopy(self.subject)
            value["evidence_domain"][key] = bad
            self.reject(value)
        for key in ("bytes", "sha256", "declaration"):
            value = deepcopy(self.subject)
            del value["evidence_domain"][key]
            self.reject(value)
        value = deepcopy(self.subject)
        value["evidence_domain"]["path"] = "/new/ambient/domain.json"
        self.reject(value)
        changed = deepcopy(self.domain)
        changed["source_files"] += 1
        value, _raw, _pin = self.bind(changed)
        self.reject(value)

    def test_rebinding_subject_identity_cannot_replace_declared_source(self):
        paths = [("core", "commit"), ("core", "tree")]
        paths += [(name, field) for name in ("core_snapshot", "retained_b3", "catalog")
                  for field in ("bytes", "sha256")]
        paths += [("source_profiles", name, field) for name in contract.COMPONENTS
                  for field in ("commit", "tree")]
        for path in paths:
            with self.subTest(path=path):
                value = deepcopy(self.subject)
                obj = self.at(value["source"], path[:-1])
                original = obj[path[-1]]
                obj[path[-1]] = original + 1 if type(original) is int else "f" * len(original)
                self.repin_identity(value)
                self.reject(value)

    def test_recomputed_embedded_domain_pin_cannot_replace_operator_pin(self):
        domain = deepcopy(self.domain)
        domain["source"]["core"]["commit"] = "f" * 40
        value, raw, pin = self.bind(domain)
        value["source"] = deepcopy(domain["source"])
        self.repin_identity(value)
        self.reject(value, domain_raw=raw, expected=self.domain_pin)
        self.reject(value)
        # This is a different explicit format-only domain, not qualification.
        admitted = contract.validate_subject_in_domain(contract.canonical(value), raw, pin)
        self.assertEqual(admitted["source"]["core"]["commit"], "f" * 40)
        self.assertIs(contract._native_identity(admitted)["whole_worker_release_qualified"], False)

    def test_each_report_schema_and_producer_is_bound_to_its_declared_slot(self):
        for index, name in enumerate(contract.EVIDENCE_ORDER):
            for field in ("commit", "tree"):
                value = deepcopy(self.subject)
                value["evidence"][name]["producer"][field] = "f" * 40
                self.reject(value)
            for schema in (contract.EVIDENCE_DOMAINS[0]["schemas"][index],
                           contract.EVIDENCE_DOMAINS[1]["schemas"][index],
                           self.domain["evidence"][contract.EVIDENCE_ORDER[(index + 1) % 3]]["schema"]):
                value = deepcopy(self.subject)
                value["evidence"][name]["schema"] = schema
                self.reject(value)

    def test_original_resource_contract_and_subject_wire_remain_closed(self):
        for key, value in contract.LIMITS.items():
            for bad in (value + 1 if type(value) is int else "fallback", True):
                changed = deepcopy(self.subject)
                changed["limits"][key] = bad
                self.reject(changed)
        for key in contract.SUBJECT_FIELDS | {"evidence_domain"}:
            changed = deepcopy(self.subject)
            del changed[key]
            self.reject(changed)
        changed = deepcopy(self.subject)
        changed["launch_authorized"] = True
        self.reject(changed)
        for key, bad in (("schema", "hepta.hia.worker-release-subject.v1"),
                         ("profile", contract.PROFILE),
                         ("selection_kind", "operator-pinned-native-read-v2")):
            changed = deepcopy(self.subject)
            changed[key] = bad
            self.reject(changed)

    def test_original_physical_role_extent_and_external_path_checks_still_apply(self):
        inventory = self.subject["installation"]["inventory"]["files"]
        changes = [
            (("installation", "inventory", "files"), list(reversed(inventory))),
            (("installation", "inventory", "files"), inventory[:-1]),
            (("roles",), list(reversed(self.subject["roles"]))),
            (("roles", 0, "ordinal"), True),
            (("collection", "members"), 26),
            (("collection", "manifest_bytes"), self.subject["collection"]["manifest_bytes"] + 1),
            (("capsule_authority", "bytes"), self.subject["capsule_authority"]["bytes"] + 1),
            (("launcher_platform", "sha256"), "f" * 64),
            (("native_identity", "sha256"), "f" * 64),
            (("capsule", "path"), self.subject["installation"]["root"] + "/external"),
            (("native_identity", "path"), self.subject["capsule"]["path"]),
            (("evidence", "ordinary_read", "report", "path"), self.subject["native_identity"]["path"]),
        ]
        for path, bad in changes:
            with self.subTest(path=path):
                changed = deepcopy(self.subject)
                self.at(changed, path[:-1])[path[-1]] = bad
                self.reject(changed)

    def test_exact_journal_subject_binding_includes_the_whole_declaration(self):
        binding = contract.journal_binding_in_domain(self.raw, self.domain_raw, self.domain_pin)
        self.assertEqual(binding.subject_sha256, sha256(self.raw).hexdigest())
        self.assertEqual(binding.collection_sha256, self.subject["collection"]["sha256"])
        self.assertEqual(binding.inventory_sha256, self.subject["installation"]["inventory_sha256"])
        changed = deepcopy(self.domain)
        changed["source_files"] += 1
        subject, raw, pin = self.bind(changed)
        changed_subject = contract.canonical(subject)
        for args in ((self.raw, raw, pin),
                     (changed_subject, self.domain_raw, self.domain_pin),
                     (changed_subject, raw, self.domain_pin)):
            with self.assertRaises(ValueError):
                contract.journal_binding_in_domain(*args)


import ast
import inspect

from copy import deepcopy

from hashlib import sha256

import json

import os

from pathlib import Path

import subprocess

import sys

import tempfile

import time

import unittest

from unittest import mock

from hepta import hia_native_read_release_helper_ops as ops

from hepta import hia_native_read_release_journal as journal

from tools import hia_native_read_release_ledger_helper as entry

ROOT = Path(__file__).resolve().parents[1]

OLD_OPS = {'request': 'f426daa6366eef18a21b01e9ae9549864ed407162ddbb0635ad12e9903c33628', '_observation': '7f9b5592645eaa216230965c5e4b4cf080ab0c169970dbcdf7f605ec7a85a1ef', 'operate': '626370d85febeb36be06ae30d8af02ae9e4ab33cde9b4c9458801f0fb6a14b11'}

OLD_ENTRY = {'_wire': '74394453156b6e21909dd8ac14e06e646bcba1587c3ae4b4e5256928177dca34', '_json': 'b3cdfa9f699f47aca362dbae32fb8a0f6aa89c4814688cb3a0dc8585eff7308f', '_pin': 'a6c9c727c471d55a36826d5c860ea8ae5d49987458f143647a82e8960b11551f', '_path': '974e0ecf3e37e28c3d2a34d466975e006321400305ad2171a0410c1e7899b0b5', '_stamp': 'd6de93b559cd37b2034ff423b36095bf941d75e82bf3ab2bcadebc09f3d142e4', '_open': '38932072a41f14dce636df2259deab69fbef3cea78d452a981c87bc2cb1e320e', 'Capture': 'aa4cad97f8aad4bc03ea264561c05f9c90d541cc231e4f87bd28c568550ae852', '_code': '5617c635c93d6473e7ed087d6298496966c3f35fef631dec1e6a66f0695d4c23', '_subject': '2b2c5ea8241aa754f4b035cd2a7f1e3674af01c1661decc65caf8c24d0907cb3', 'run': '660e8c09e91e6e8c386e42cdbc766cc33eb477b2fa94018a44a0b2b995733ebb'}

def definitions(path):
    return {n.name: n for n in ast.parse(path.read_bytes()).body
            if isinstance(n, (ast.FunctionDef, ast.ClassDef))}

def structural(value):
    # Python 3.13 added omitted empty-field output; keep the original full AST.
    options = {"show_empty": True} if "show_empty" in inspect.signature(ast.dump).parameters else {}
    return ast.dump(value, include_attributes=False, **options)

class DeclaredNativeReadHelperSourceTests(unittest.TestCase):
    def owner(self, *, declared):
        value = {"schema": ops.REQUEST_SCHEMA, "operation": "observe",
                 "subject_sha256": "a" * 64, "lease_sha256": "b" * 64,
                 "body_sha256": "c" * 64, "job_sha256": "d" * 64}
        if declared:
            value["schema"] = ops.DECLARED_REQUEST_SCHEMA
            value["evidence_domain_sha256"] = "e" * 64
        return value

    def test_original_v2_capture_and_operations_keep_complete_ast(self):
        for relative, expected in (("hepta/hia_native_read_release_helper_ops.py", OLD_OPS),
                                   ("tools/hia_native_read_release_ledger_helper.py", OLD_ENTRY)):
            actual = definitions(ROOT / relative)
            for name, digest in expected.items():
                with self.subTest(file=relative, definition=name):
                    self.assertEqual(sha256(structural(actual[name]).encode()).hexdigest(), digest)

    def test_journal_keeps_the_original_constructor_after_explicit_binding_choice(self):
        cls = definitions(ROOT / "hepta/hia_native_read_release_journal.py")["NativeReadReleaseJournal"]
        self.assertEqual(len([n for n in cls.body if isinstance(n, ast.FunctionDef)]), 1)
        projected = deepcopy(next(n for n in cls.body if isinstance(n, ast.FunctionDef)))
        self.assertEqual([n.arg for n in projected.args.kwonlyargs],
                         ["create", "declared_domain_raw", "expected_domain_sha256"])
        projected.args.kwonlyargs = projected.args.kwonlyargs[:1]
        projected.args.kw_defaults = projected.args.kw_defaults[:1]
        choice = projected.body[1]
        self.assertIsInstance(choice, ast.If)
        self.assertEqual(len(choice.body), 1)
        projected.body[1] = choice.body[0]
        self.assertEqual(sha256(structural(projected).encode()).hexdigest(),
                         "dcd9c898807aeeec5ceaa7d96e004b1f0537ddf511614d9eb6779f73534603f6")

    def test_declared_capture_preserves_original_deadline_and_guard_body(self):
        values = definitions(ROOT / "tools/hia_native_read_release_ledger_helper.py")
        projected = deepcopy(values["run_in_domain"])
        projected.name = "run"

        class Projection(ast.NodeTransformer):
            def visit_Name(self, node):
                if node.id in {"DECLARED_CONFIG_FIELDS", "DECLARED_CONFIG_SCHEMA"}:
                    node.id = node.id.removeprefix("DECLARED_")
                return node

            def visit_Assign(self, node):
                if (len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                        and node.targets[0].id == "domain"):
                    return None
                return self.generic_visit(node)

            def visit_Call(self, node):
                node = self.generic_visit(node)
                if isinstance(node.func, ast.Name) and node.func.id == "_subject_in_domain":
                    node.func.id = "_subject"
                    node.args = node.args[:1]
                elif isinstance(node.func, ast.Attribute) and node.func.attr == "request_in_domain":
                    node.func.attr = "request"
                    node.args = node.args[:2]
                elif isinstance(node.func, ast.Attribute) and node.func.attr == "operate_in_domain":
                    node.func.attr = "operate"
                    node.keywords = [k for k in node.keywords
                                     if k.arg not in {"domain_raw", "expected_domain_sha256"}]
                return node

        self.assertEqual(structural(Projection().visit(projected)), structural(values["run"]))
        self.assertEqual(entry.DEADLINE_SECONDS, 15)
        self.assertEqual(entry.MAX_INPUT_BYTES, 4096)
        self.assertEqual(len(entry.MODULES), 9)

    def test_declared_operations_preserve_every_native_transition(self):
        values = definitions(ROOT / "hepta/hia_native_read_release_helper_ops.py")
        original, projected = values["operate"], deepcopy(values["operate_in_domain"])
        start = next(i for i, n in enumerate(projected.body)
                     if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                     and n.targets[0].id == "policy")
        projected.body = [deepcopy(original.body[0]), *projected.body[start:]]
        projected.name, projected.args = "operate", deepcopy(original.args)

        class Projection(ast.NodeTransformer):
            def visit_Name(self, node):
                if node.id == "DECLARED_RESULT_SCHEMA":
                    node.id = "RESULT_SCHEMA"
                return node

            def visit_Call(self, node):
                node = self.generic_visit(node)
                if isinstance(node.func, ast.Name) and node.func.id == "NativeReadReleaseJournal":
                    node.keywords = [k for k in node.keywords
                                     if k.arg not in {"declared_domain_raw", "expected_domain_sha256"}]
                return node

            def visit_Dict(self, node):
                node = self.generic_visit(node)
                pairs = [(k, v) for k, v in zip(node.keys, node.values)
                         if not (isinstance(k, ast.Constant) and k.value == "evidence_domain")]
                node.keys, node.values = [p[0] for p in pairs], [p[1] for p in pairs]
                return node

        self.assertEqual(structural(Projection().visit(projected)), structural(original))

    def test_original_and_declared_requests_are_disjoint(self):
        old, new = self.owner(declared=False), self.owner(declared=True)
        self.assertEqual(ops.request(old, "a" * 64), old)
        self.assertEqual(ops.request_in_domain(new, "a" * 64, "e" * 64), new)
        with self.assertRaises(ValueError):
            ops.request(new, "a" * 64)
        with self.assertRaises(ValueError):
            ops.request_in_domain(old, "a" * 64, "e" * 64)
        for schema in (ops.REQUEST_SCHEMA, "hepta.hia.installed-release-ledger-helper-request.v4"):
            with self.subTest(schema=schema), self.assertRaises(ValueError):
                ops.request_in_domain({**new, "schema": schema}, "a" * 64, "e" * 64)

    def test_request_cannot_reselect_the_independent_domain_pin(self):
        value = self.owner(declared=True)
        for field in ("subject_sha256", "evidence_domain_sha256"):
            changed = {**value, field: sha256(b"different unadmitted content").hexdigest()}
            with self.subTest(field=field), self.assertRaises(ValueError):
                ops.request_in_domain(changed, "a" * 64, "e" * 64)
        for invalid in ("0" * 64, "E" * 64, True, "e" * 63):
            with self.subTest(expected=invalid), self.assertRaises((ValueError, TypeError)):
                ops.request_in_domain(value, "a" * 64, invalid)

    def test_declared_request_fields_and_operation_set_are_closed(self):
        value = self.owner(declared=True)
        for key in value:
            changed = dict(value)
            del changed[key]
            with self.subTest(missing=key), self.assertRaises(ValueError):
                ops.request_in_domain(changed, "a" * 64, "e" * 64)
        for operation in ("release", "recover", "launch", "initialize_offline"):
            with self.subTest(operation=operation), self.assertRaises(ValueError):
                ops.request_in_domain({**value, "operation": operation}, "a" * 64, "e" * 64)
        with self.assertRaises(ValueError):
            ops.request_in_domain({**value, "qualified": True}, "a" * 64, "e" * 64)

    def test_wrong_configuration_refuses_before_native_policy_or_guard(self):
        guard = mock.Mock(side_effect=AssertionError("unexpected guard/native work"))
        with mock.patch.object(ops, "NativeInstalledReleaseLedger",
                               side_effect=AssertionError("unexpected native policy construction")):
            for config in ({}, {"schema": entry.CONFIG_SCHEMA},
                           {"schema": ops.DECLARED_CONFIG_SCHEMA,
                            "evidence_domain": {"path": "/x", "sha256": "f" * 64}}):
                with self.subTest(config=config), self.assertRaises(ValueError):
                    ops.operate_in_domain(config, b"{}\n", b"", None, guard,
                        domain_raw=b"{}\n", expected_domain_sha256="e" * 64)
        guard.assert_not_called()

    def test_journal_requires_paired_domain_arguments_before_filesystem_actions(self):
        # An inert object of the required policy type is enough: admission must
        # refuse before reading any policy attribute or opening journal state.
        policy = object.__new__(journal.NativeInstalledReleaseLedger)
        with mock.patch.object(journal.os, "open", side_effect=AssertionError("unexpected journal I/O")) as opened:
            for kwargs in ({"declared_domain_raw": b"{}\n"},
                           {"expected_domain_sha256": "e" * 64}):
                with self.subTest(kwargs=kwargs), self.assertRaisesRegex(ValueError, "paired"):
                    journal.NativeReadReleaseJournal("/nonexistent-source-control", b"{}\n", "a" * 64,
                                                     policy, **kwargs)
        opened.assert_not_called()

    def test_journal_rejects_a_forged_declaration_before_opening_original_state(self):
        policy = object.__new__(journal.NativeInstalledReleaseLedger)
        with mock.patch.object(journal.os, "open", side_effect=AssertionError("unexpected journal I/O")) as opened:
            with self.assertRaises((ValueError, TypeError)):
                journal.NativeReadReleaseJournal("/nonexistent-source-control", b"{}\n", "a" * 64, policy,
                    declared_domain_raw=b"{}\n", expected_domain_sha256="e" * 64)
        opened.assert_not_called()

    def test_domain_capture_retains_original_held_and_path_identity(self):
        raw = b'{"synthetic":"inert declaration capture fixture"}\n'
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "domain.json"
            path.write_bytes(raw)
            path.chmod(0o600)
            with entry.Capture({"path": str(path), "sha256": sha256(raw).hexdigest()}, 65536,
                               time.monotonic() + 5) as captured:
                self.assertEqual(captured.raw, raw)
                captured.check()
                replacement = path.with_name("replacement.json")
                replacement.write_bytes(raw)
                replacement.chmod(0o600)
                os.replace(replacement, path)
                with self.assertRaises(ValueError):
                    captured.check()

    def test_domain_capture_rejects_repin_and_file_alias(self):
        raw = b'{"synthetic":"not live"}\n'
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "domain.json"
            path.write_bytes(raw)
            path.chmod(0o600)
            with self.assertRaises(ValueError):
                entry.Capture({"path": str(path), "sha256": "e" * 64}, 65536, time.monotonic() + 5)
            other = path.with_name("alias.json")
            os.link(path, other)
            with self.assertRaises(ValueError):
                entry.Capture({"path": str(path), "sha256": sha256(raw).hexdigest()}, 65536,
                              time.monotonic() + 5)

    def test_fresh_isolated_cli_does_not_fall_back_between_versions(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for declared in (False, True):
                # The opposite version must be refused before any nominated
                # module, subject, policy, or declaration file is opened.
                config = {key: None for key in entry.CONFIG_FIELDS}
                config["schema"] = entry.CONFIG_SCHEMA if declared else entry.DECLARED_CONFIG_SCHEMA
                config["modules"] = {name: None for name in entry.MODULES}
                if not declared:
                    config["evidence_domain"] = {"path": str(root / "not-opened"), "sha256": "e" * 64}
                raw = entry._wire(config)
                path = root / ("declared.json" if declared else "legacy.json")
                path.write_bytes(raw)
                path.chmod(0o600)
                argv = [sys.executable, "-I", "-S", "-B",
                        str(ROOT / "tools/hia_native_read_release_ledger_helper.py"),
                        "--config", str(path), "--config-sha256", sha256(raw).hexdigest()]
                if declared:
                    argv.append("--declared-domain")
                result = subprocess.run(argv, input=b"", stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    timeout=3, check=False, cwd=root,
                    env={"PATH": os.defpath, "LANG": "C", "LC_ALL": "C"})
                with self.subTest(declared=declared):
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, b"")
                    error = json.loads(result.stderr)
                    self.assertEqual(entry._wire(error), result.stderr)
                    self.assertEqual(error["schema"], entry.DECLARED_ERROR_SCHEMA if declared
                                     else "hepta.hia.installed-release-ledger-helper-error.v2")
                    self.assertIs(error["process_launch_authorized"], False)
                    self.assertIs(error["automatic_recovery"], False)
                    self.assertIs(error["installed_release_deletion_authorized"], False)


if __name__ == "__main__":
    unittest.main()
