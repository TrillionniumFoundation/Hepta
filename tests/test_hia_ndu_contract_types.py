"""Typed NDU receipt and response admission, without executing an evaluator.

The local receipt fixture only supplies bytes for identity admission. These
controls make no native algorithm, optimization benefit, or safety claim.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from hepta.hia_ndu_optimizer import (
    ROOT, OptimizationRejected, _bridge_identity, _bytes,
    _validate_native_rank_response,
)


class NduResponseTypeTests(unittest.TestCase):
    def setUp(self):
        self.request = {
            "schema": "hepta.hia.ndu-request.v1", "objective_sha256": "1" * 64,
            "generation": 1, "candidates": [
                {"id": "abstain", "hard_violation": False},
                {"id": "unproved", "hard_violation": True},
            ],
        }
        self.raw_request = _bytes(self.request)
        self.identity = {"upstream_commit": "a" * 40}
        self.response = {
            "schema": "hepta.hia.ndu-response.v1",
            "upstream_commit": self.identity["upstream_commit"],
            "entry_point": "codex_hepta_ndu::evaluate_candidates_with_policy",
            "objective_sha256": self.request["objective_sha256"], "generation": 1,
            "request_sha256": sha256(self.raw_request).hexdigest(),
            "authority": "ADVISORY_ONLY", "proves_program_safety": False,
            "global_optimality_established": False,
            "evaluation_digest_v2": "2" * 64, "evaluation_policy_digest": "3" * 64,
            "utility_profile_digest": "4" * 64, "advisory_recommendation": "abstain",
        }

    def validate(self, response):
        return _validate_native_rank_response(
            self.request, self.raw_request, _bytes(response), self.identity)

    def test_original_reply_and_explicit_null_remain_admissible(self):
        for recommendation in ("abstain", None):
            value = {**self.response, "advisory_recommendation": recommendation}
            self.assertEqual(self.validate(value), value)

    def test_generation_is_an_exact_integer_not_an_equal_boolean_or_float(self):
        for value in (True, 1.0):
            with self.subTest(value=value), self.assertRaises(OptimizationRejected):
                self.validate({**self.response, "generation": value})

    def test_authority_claims_are_exact_booleans(self):
        for field in ("proves_program_safety", "global_optimality_established"):
            for value in (0, 0.0):
                with self.subTest(field=field, value=value), self.assertRaises(OptimizationRejected):
                    self.validate({**self.response, field: value})

    def test_omitted_recommendation_is_not_explicit_null(self):
        value = dict(self.response)
        del value["advisory_recommendation"]
        with self.assertRaises(OptimizationRejected):
            self.validate(value)

    def test_malformed_recommendation_has_a_contract_rejection(self):
        for value in ([], {}, False, 0, "unproved", "absent"):
            with self.subTest(value=value), self.assertRaises(OptimizationRejected):
                self.validate({**self.response, "advisory_recommendation": value})


class NduBuildReceiptTypeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-ndu-contract-types-")
        self.addCleanup(self.temporary.cleanup)
        directory = Path(self.temporary.name)
        self.binary = directory / "opaque-fixture-bytes"
        self.binary.write_bytes(b"identity admission fixture; never executed\n")
        self.receipt_path = directory / "receipt.json"
        adapter = ROOT / "rust/hia-ndu-bridge"
        files = {str(path.relative_to(adapter)): sha256(path.read_bytes()).hexdigest()
                 for path in sorted(adapter.rglob("*")) if path.is_file()}
        self.receipt = {
            "schema": "hepta.hia.ndu-build.v1",
            "upstream": json.loads((adapter / "upstream.json").read_bytes()),
            "original_rust_sources_unchanged": True,
            "all_original_non_manifest_inputs_unchanged": True,
            "build_inputs_unchanged": True, "locked_dependencies": True,
            "isolated_production_manifests": True, "source_extraction": "exact_git_blob_scope_v1",
            "production_activation": False,
            "adapter_files": files, "cargo_lock_sha256": files["Cargo.lock"],
            "builder_sha256": sha256((ROOT / "tools/build_hia_ndu_bridge.py").read_bytes()).hexdigest(),
            "binary_sha256": sha256(self.binary.read_bytes()).hexdigest(),
            "build_inputs": {"fixture": "identity-only"},
        }

    def admit(self, receipt):
        self.receipt_path.write_bytes(_bytes(receipt))
        return _bridge_identity({"binary": str(self.binary), "build_receipt": str(self.receipt_path)})

    def test_original_receipt_preserves_exact_binary_identity(self):
        image, identity = self.admit(self.receipt)
        self.assertEqual(image.data, self.binary.read_bytes())
        self.assertEqual(identity["binary_sha256"], self.receipt["binary_sha256"])

    def test_exact_scoped_extraction_profile_required(self):
        for replacement in (None, "legacy_archive", True, "exact_git_blob_scope_v2"):
            value = deepcopy(self.receipt)
            if replacement is None:
                del value["source_extraction"]
            else:
                value["source_extraction"] = replacement
            with self.subTest(replacement=replacement), self.assertRaises(OptimizationRejected):
                self.admit(value)

    def test_equal_numbers_cannot_substitute_for_build_gate_booleans(self):
        for field, original in self.receipt.items():
            if type(original) is not bool:
                continue
            for replacement in (int(original), float(original)):
                value = deepcopy(self.receipt)
                value[field] = replacement
                with self.subTest(field=field, value=replacement), self.assertRaises(OptimizationRejected):
                    self.admit(value)


if __name__ == "__main__":
    unittest.main()
