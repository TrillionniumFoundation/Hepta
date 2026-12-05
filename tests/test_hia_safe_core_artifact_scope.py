"""Test-only D selection retains the original SafeCore and hosted proof domains.

The fixtures exercise real public bundle admission and unittest module cleanup.
Their image bytes are never invoked and are not cold compiler/proof evidence.
"""
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from hepta import hia_native_helpers as helpers
from hepta import hia_cnf_native as cnf
from hepta import hia_safe_core_x64_decode_native as decoder
from tests import test_hia_safe_core_artifact as artifact


BUNDLE = "HIA_SAFE_CORE_ARTIFACT_NATIVE_BUNDLE"
DIGEST = "HIA_SAFE_CORE_ARTIFACT_NATIVE_BUNDLE_SHA256"
SELECTORS = {decoder.SELECTOR, cnf.SELECTOR}


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


class SafeCoreArtifactModuleScopeTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNone(helpers._ACTIVE)
        self.assertIsNone(helpers._SCOPE_OWNER)
        clean = {name: value for name, value in os.environ.items()
                 if name not in {BUNDLE, DIGEST}
                 and not (name.startswith("HEPTA_HIA_") and name.endswith("_MANIFEST"))}
        self.environment = patch.dict(os.environ, clean, clear=True)
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-artifact-module-scope-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def bundle(self, modules=(decoder, cnf)):
        directory = self.root / ("bundle-" + str(len(list(self.root.iterdir()))))
        directory.mkdir()
        # Mapping these private transport fixtures checks admission only. No
        # _entry, proof, solver or generated-code call is made by this suite.
        image = directory / "never-invoked.image.bin"
        image.write_bytes(b"scope admission fixture; never invoked")
        rows = []
        for index, module in enumerate(modules):
            manifest = directory / (str(index) + ".manifest.json")
            manifest.write_bytes(encoded({
                "schema": module.SCHEMA,
                "source_sha256": sha256(module.SOURCE.read_bytes()).hexdigest(),
                "image_path": image.name,
                "image_sha256": sha256(image.read_bytes()).hexdigest(),
                "compiler_sha256": "0" * 64,
            }))
            rows.append({"selector": module.SELECTOR, "manifest_path": str(manifest),
                         "manifest_sha256": sha256(manifest.read_bytes()).hexdigest()})
        bundle = directory / "bundle.json"
        bundle.write_bytes(encoded({"schema": helpers.SCHEMA, "target": helpers.TARGET,
                                    "abi": helpers.ABI, "helpers": rows}))
        return {BUNDLE: str(bundle), DIGEST: sha256(bundle.read_bytes()).hexdigest()}

    def assert_unselected(self):
        self.assertIsNone(helpers._ACTIVE)
        self.assertIsNone(helpers._SCOPE_OWNER)
        self.assertEqual(helpers.native_helpers_identity(), {})
        self.assertIsNone(cnf.selected_cnf())
        self.assertIsNone(decoder.selected_safe_core_x64_decode())
        self.assertTrue(all(selector not in os.environ for selector in SELECTORS))

    def run_modules(self, selected_check):
        """Let real unittest own setup failure and cross-module cleanup order."""
        selected_name = "_hia_artifact_selected_control"
        hosted_name = "_hia_artifact_following_hosted_control"
        selected = types.ModuleType(selected_name)
        # Before this change unittest had no setUpModule; retain that baseline
        # behavior so negative controls fail on missing routing, not on import.
        selected.setUpModule = getattr(artifact, "setUpModule", lambda: None)
        hosted = types.ModuleType(hosted_name)
        observed = []
        outer = self

        class Selected(unittest.TestCase):
            def test_selected(self):
                observed.append("selected")
                selected_check()

        class Hosted(unittest.TestCase):
            def test_following_hosted(self):
                outer.assert_unselected()
                observed.append("hosted")

        Selected.__module__, Hosted.__module__ = selected_name, hosted_name
        with patch.dict(sys.modules, {selected_name: selected, hosted_name: hosted}):
            result = unittest.TextTestRunner(stream=io.StringIO(), verbosity=2).run(
                unittest.TestSuite([Selected("test_selected"), Hosted("test_following_hosted")]))
        self.assertEqual(result.skipped, [])
        self.assertEqual(result.expectedFailures, [])
        self.assertEqual(result.unexpectedSuccesses, [])
        self.assertIn("hosted", observed)
        self.assert_unselected()
        return result, observed

    def test_unconfigured_module_preserves_existing_routing_without_opening_scope(self):
        before = dict(os.environ, HEPTA_HIA_CNF_MANIFEST="existing-workflow-selection")
        with patch.dict(os.environ, before, clear=True), patch.object(
                helpers, "native_helpers_scope", side_effect=AssertionError("unconfigured scope opened")):
            getattr(artifact, "setUpModule", lambda: None)()
            self.assertEqual(dict(os.environ), before)

    def test_partial_or_empty_configuration_is_a_setup_error_never_a_skip(self):
        for values in ({BUNDLE: "unused"}, {DIGEST: "a" * 64},
                       {BUNDLE: "", DIGEST: "a" * 64}, {BUNDLE: "unused", DIGEST: ""}):
            with self.subTest(values=values), patch.dict(os.environ, values):
                result, observed = self.run_modules(lambda: self.fail("invalid configuration ran a test"))
                self.assertEqual(len(result.errors), 1)
                self.assertEqual(result.failures, [])
                self.assertEqual(observed, ["hosted"])
                self.assertIn("must be supplied together", result.errors[0][1])

    def test_bad_bundle_or_digest_is_a_setup_error_and_cleans_the_owner(self):
        valid = self.bundle()
        invalid = self.root / "invalid.json"
        invalid.write_bytes(b"not JSON")
        variants = (
            ({BUNDLE: valid[BUNDLE], DIGEST: "0" * 64}, "identity mismatch"),
            ({BUNDLE: valid[BUNDLE], DIGEST: "invalid"}, "exact native helper bundle SHA256"),
            ({BUNDLE: str(invalid), DIGEST: sha256(invalid.read_bytes()).hexdigest()}, "JSON"),
            ({BUNDLE: str(self.root / "missing.json"), DIGEST: "a" * 64}, "No such file"),
        )
        for values, message in variants:
            with self.subTest(values=values), patch.dict(os.environ, values):
                result, observed = self.run_modules(lambda: self.fail("bad bundle ran a test"))
                self.assertEqual(len(result.errors), 1)
                self.assertEqual(result.failures, [])
                self.assertEqual(observed, ["hosted"])
                self.assertIn(message, result.errors[0][1])

    def test_incomplete_admitted_bundle_is_an_error_instead_of_missing_helper_skips(self):
        for modules in ((cnf,), (decoder,)):
            with self.subTest(selected=modules[0].SELECTOR), patch.dict(os.environ, self.bundle(modules)):
                result, observed = self.run_modules(lambda: self.fail("incomplete proof pair ran a test"))
            self.assertEqual(len(result.errors), 1)
            self.assertEqual(result.failures, [])
            self.assertEqual(observed, ["hosted"])
            self.assertIn("exact decoder and CNF pair", result.errors[0][1])

    def test_real_module_cleanup_restores_hosted_routing_after_success(self):
        values = self.bundle()

        def selected():
            self.assertEqual(set(helpers._ACTIVE.selections), SELECTORS)
            self.assertEqual(helpers.native_helpers_identity(), {"native_helpers_sha256": values[DIGEST]})
            self.assertIsNotNone(cnf.selected_cnf())
            self.assertIsNotNone(decoder.selected_safe_core_x64_decode())

        with patch.dict(os.environ, values):
            result, observed = self.run_modules(selected)
        self.assertTrue(result.wasSuccessful())
        self.assertEqual(result.testsRun, 2)
        self.assertEqual(observed, ["selected", "hosted"])

    def test_real_module_cleanup_restores_hosted_routing_after_a_test_error(self):
        def selected():
            self.assertEqual(set(helpers._ACTIVE.selections), SELECTORS)
            raise RuntimeError("controlled selected-module error")

        with patch.dict(os.environ, self.bundle()):
            result, observed = self.run_modules(selected)
        self.assertEqual(len(result.errors), 1)
        self.assertEqual(result.failures, [])
        self.assertIn("controlled selected-module error", result.errors[0][1])
        self.assertEqual(observed, ["selected", "hosted"])

    def test_hook_and_scope_controls_remain_in_the_declared_hosted_source_domain(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        self.assertEqual(SOURCE_FILES.count("tests/test_hia_safe_core_artifact_scope.py"), 1)


if __name__ == "__main__":
    unittest.main()
