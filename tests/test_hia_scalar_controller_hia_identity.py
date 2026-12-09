"""Retain the complete S4 HIA identity and lazy-source controls.

The original controller tests and fixtures remain their physical source.
"""
from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import unittest
from unittest.mock import patch

from tests import test_hia_scalar_controller_controls as original

study = original.study


class ScalarControllerNativeEvidenceTests(unittest.TestCase):
    setUp = original.ScalarControllerEvidenceTests.setUp
    fixture = original.ScalarControllerEvidenceTests.fixture
    retain = original.ScalarControllerEvidenceTests.retain

    def hia_fixture(self):
        case, plan, row, result, observation = self.fixture()
        identity = {"upstream_commit": "authored-test-only", "implementation": "HIA",
                    "response_schema": "hepta.hia.ndu-native-response.v1",
                    "entry_point": "hepta.hia.ndu_evaluator.v1",
                    "reference_entry_point": "codex_hepta_ndu::evaluate_candidates_with_policy"}
        plan["native"]["identity"] = identity
        result["native_identity"] = identity
        observation["native_identity"] = identity
        response = result["native_response"]
        response.update(schema=identity["response_schema"], entry_point=identity["entry_point"],
                        reference_entry_point=identity["reference_entry_point"],
                        global_optimality_established=False)
        return case, plan, row, result, observation


    def test_current_hia_reply_uses_the_exact_admitted_native_domain(self):
        case, plan, row, result, observation = self.hia_fixture()
        result["selection_resolution"]["native_response_sha256"] = study.digest(result["native_response"])
        observation["pump"]["stdout"] = study.wire(result["native_response"]) + b"\n"
        self.retain(row, result, observation)
        self.assertEqual(study.audit_completed(row, case, plan, self.store), case["expected_id"])


    def test_hia_reply_cannot_select_legacy_or_self_described_schema_and_claims(self):
        mutations = (("reply", "schema", "hepta.hia.ndu-response.v1"),
                     ("reply", "entry_point", "unreviewed.entry"),
                     ("reply", "reference_entry_point", "unreviewed.reference"),
                     ("reply", "global_optimality_established", True),
                     ("identity", "response_schema", "self-described.response.v1"),
                     ("identity", "entry_point", "unreviewed.entry"),
                     ("identity", "reference_entry_point", "unreviewed.reference"),
                     ("identity", "implementation", "unreviewed"))
        for target, field, value in mutations:
            case, plan, row, result, observation = self.hia_fixture()
            if target == "identity":
                plan["native"]["identity"][field] = value
                if field in ("response_schema", "entry_point", "reference_entry_point"):
                    result["native_response"]["schema" if field == "response_schema" else field] = value
            else:
                result["native_response"][field] = value
            result["selection_resolution"]["native_response_sha256"] = study.digest(result["native_response"])
            observation["pump"]["stdout"] = study.wire(result["native_response"]) + b"\n"
            self.retain(row, result, observation)
            with self.subTest(target=target, field=field), self.assertRaises(ValueError):
                study.audit_completed(row, case, plan, self.store)



class ScalarControllerLazyInputTests(unittest.TestCase):
    """Freeze code that first-call native admission may load, without running it."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.source = Path(temporary.name)
        (self.source / "tools").mkdir()
        (self.source / "tools/build_hia_ndu_bridge.py").write_bytes(b"# builder fixture\n")
        (self.source / "hepta").mkdir()
        self.lazy = {}
        for name in ("hia_ndu_evaluator_native.py", "hia_ndu_native_policy.py", "hia_ndu_rank_native.py",
                     "hia_rust_crosscheck.py"):
            path = self.source / "hepta" / name
            raw = ("# not imported or executed: " + name + "\n").encode()
            path.write_bytes(raw)
            self.lazy[str(path)] = raw

    def test_native_lazy_sources_are_frozen_before_any_import_or_native_call(self):
        observed = study.execution_inputs(self.source)
        self.assertEqual({path: observed.get(path) for path in self.lazy}, self.lazy)
        path = next(iter(self.lazy))
        changed = b"# changed after initial capture\n"
        Path(path).write_bytes(changed)
        self.assertNotEqual(observed[path], study.execution_inputs(self.source)[path])

    def test_known_lazy_imports_preserve_closure_and_unknown_imports_expand_it(self):
        before = study.execution_inputs(self.source)
        modules = {"authored_lazy_fixture_" + str(i): SimpleNamespace(__file__=path)
                   for i, path in enumerate(self.lazy)}
        with patch.dict(sys.modules, modules):
            self.assertEqual(study.execution_inputs(self.source), before)
            extra = self.source / "hepta/unplanned_helper.py"
            extra.write_bytes(b"# unplanned helper fixture\n")
            with patch.dict(sys.modules, {"authored_unplanned_fixture": SimpleNamespace(__file__=str(extra))}):
                self.assertNotEqual(set(study.execution_inputs(self.source)), set(before))



if __name__ == "__main__":
    unittest.main()
