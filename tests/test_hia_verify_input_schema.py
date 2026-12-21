"""Regression controls for the equivalent explicit HIA verify input schema.

These tests exercise JSON validation only. No HIA tool, compiler, native image,
candidate, proof checker, process owner, or execution profile is invoked.
"""
from __future__ import annotations

import copy
import hashlib
import itertools
import json
import os
from pathlib import Path
import unittest

# The unchanged validator can delegate JSON encoding to a native owner.
# This metadata-only test refuses that scope before subject imports.
# Never clear a selector or substitute another owner.
_NATIVE_JSON_SELECTORS = (
    "HEPTA_HIA_AGENT_BINARY64_FORMAT_MANIFEST",
    "HEPTA_HIA_JSON_WIRE_MANIFEST",
)


def require_plain_json_scope():
    selected = tuple(name for name in _NATIVE_JSON_SELECTORS if os.environ.get(name))
    if selected:
        raise RuntimeError("JSON_ONLY_SCOPE_UNKNOWN: native JSON owner selected: "
                           + ", ".join(selected))


require_plain_json_scope()

from jsonschema import Draft202012Validator
from hepta.hia_agent_contract import validate
from hepta.hia_agent_store import AgentRejected

ROOT = Path(__file__).resolve().parents[1]
LEGACY_PATH = ROOT / "tests/fixtures/hia_verify_input_legacy.schema.json"
LEGACY_SHA256 = "420ebc3b1b75ebfd139595c26e899d0de4587cf1344023976667a88ca96d2e97"
CLAIMS = ("core_admission", "behavior_equivalence",
          "lowering_refinement", "encoding_check")
REF = {"id": "fixture:artifact", "sha256": "a" * 64,
       "uri": "hia://artifacts/fixture-artifact"}
PROFILE = {"id": "fixture:profile", "sha256": "b" * 64}
CONTEXT = {"id": "fixture:context", "sha256": "c" * 64}


def worker_accepts(value, schema):
    require_plain_json_scope()
    try:
        validate(value, schema)
    except AgentRejected:
        return False
    return True


def request(subject, base, claims):
    return {"catalog_sha256": "d" * 64, "context": copy.deepcopy(CONTEXT),
            "request_key": "fixture:request", "candidate": copy.deepcopy(REF),
            "base_program": copy.deepcopy(base),
            "validation_profile": copy.deepcopy(PROFILE),
            "subject": copy.deepcopy(subject), "claims": list(claims)}


def subjects():
    return (
        {"kind": "core"},
        {"kind": "canonical_lowering", "backend_profile": copy.deepcopy(PROFILE),
         "lowering_profile": copy.deepcopy(PROFILE)},
        {"kind": "agent_machine_plan", "backend_profile": copy.deepcopy(PROFILE),
         "plan_profile": copy.deepcopy(PROFILE), "plan": copy.deepcopy(REF)},
        {"kind": "native_artifact", "backend_profile": copy.deepcopy(PROFILE),
         "native_artifact": copy.deepcopy(REF), "build_receipt": copy.deepcopy(REF)},
    )


class VerifyExplicitInputSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = LEGACY_PATH.read_bytes()
        if hashlib.sha256(raw).hexdigest() != LEGACY_SHA256:
            raise AssertionError("independent old input schema fixture changed")
        cls.old = json.loads(raw)
        catalog = json.loads((ROOT / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes())
        matches = [tool for tool in catalog["tools"] if tool["name"] == "hia_verify"]
        if len(matches) != 1:
            raise AssertionError("expected exactly one verify tool")
        cls.new = matches[0]["inputSchema"]
        Draft202012Validator.check_schema(cls.old)
        Draft202012Validator.check_schema(cls.new)
        cls.old_validator = Draft202012Validator(cls.old)
        cls.new_validator = Draft202012Validator(cls.new)

    def assert_equivalent(self, value, expected=None):
        old = self.old_validator.is_valid(value)
        if expected is not None:
            self.assertEqual(old, expected, "old reference expectation")
        self.assertEqual(self.new_validator.is_valid(value), old)
        self.assertEqual(worker_accepts(value, self.old), old)
        self.assertEqual(worker_accepts(value, self.new), old)
        matches = sum(Draft202012Validator(branch).is_valid(value)
                      for branch in self.new["oneOf"])
        self.assertEqual(matches, 1 if old else 0)
        return old

    def test_complete_disjoint_object_shapes(self):
        self.assertEqual(self.new["type"], "object")
        self.assertNotIn("allOf", self.new)
        self.assertEqual(len(self.new["oneOf"]), 6)
        old_root = {key: value for key, value in self.old.items() if key != "allOf"}
        new_root = {key: value for key, value in self.new.items() if key != "oneOf"}
        self.assertEqual(old_root, new_root)
        for branch in self.new["oneOf"]:
            self.assertEqual(branch["type"], "object")
            self.assertEqual(branch["required"], self.old["required"])
            self.assertIs(branch["additionalProperties"], False)
            self.assertEqual(set(branch["properties"]), set(self.old["properties"]))
            for name in set(self.old["properties"]) - {"base_program", "subject", "claims"}:
                self.assertEqual(branch["properties"][name], self.old["properties"][name])
            without_items = lambda value: {key: item for key, item in value.items()
                                           if key != "items"}
            self.assertEqual(without_items(branch["properties"]["claims"]),
                             without_items(self.old["properties"]["claims"]))
            self.assertTrue(set(branch["properties"]["claims"]["items"]["enum"]) <= set(CLAIMS))

    def test_every_claim_membership_combination(self):
        accepted, total = 0, 0
        for subject, base, mask in itertools.product(subjects(), (None, REF), range(16)):
            chosen = [claim for index, claim in enumerate(CLAIMS) if mask & (1 << index)]
            with self.subTest(subject=subject["kind"], base=base is not None, mask=mask):
                accepted += int(self.assert_equivalent(request(subject, base, chosen)))
                total += 1
        self.assertEqual(total, 128)
        self.assertEqual(accepted, 46)

    def test_missing_unknown_and_malformed_fields_remain_rejected(self):
        good = request({"kind": "core"}, None, ("core_admission",))
        cases = []
        for name in self.old["required"]:
            bad = copy.deepcopy(good)
            del bad[name]
            cases.append(("missing_" + name, bad))
        for name, value in (
                ("unexpected", "fixture"), ("catalog_sha256", "not-a-sha"),
                ("context", None), ("candidate", None), ("base_program", {}),
                ("validation_profile", None), ("subject", {}),
                ("subject", {"kind": "unknown"}), ("subject", {"kind": "core", "extra": 1}),
                ("claims", []), ("claims", ["core_admission", "core_admission"]),
                ("claims", ["unknown"]), ("claims", [True]), ("claims", "core_admission")):
            bad = copy.deepcopy(good)
            bad[name] = value
            cases.append((name + "_invalid", bad))
        bad = copy.deepcopy(good)
        del bad["candidate"]["uri"]
        cases.append(("incomplete_candidate", bad))
        bad = request(subjects()[3], REF, ("encoding_check",))
        del bad["subject"]["build_receipt"]
        cases.append(("missing_build_receipt", bad))
        bad = request({"kind": "core"}, None, ("behavior_equivalence",))
        cases.append(("equivalence_without_base", bad))
        bad = request({"kind": "core"}, REF, ("lowering_refinement",))
        cases.append(("refinement_core_subject", bad))
        bad = request(subjects()[1], REF, ("encoding_check",))
        cases.append(("encoding_non_native_subject", bad))
        for label, bad in cases:
            with self.subTest(case=label):
                self.assert_equivalent(bad, expected=False)
        for value in (None, False, 0, [], "fixture"):
            with self.subTest(non_object=type(value).__name__):
                self.assert_equivalent(value, expected=False)


if __name__ == "__main__":
    unittest.main()
