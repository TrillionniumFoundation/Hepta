"""Controls for the explicit original SQLite reference domain."""
from __future__ import annotations

import ast
from hashlib import sha256
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests import hia_sqlite_current_reference as reference


class SqliteCurrentReferenceTests(unittest.TestCase):
    def test_complete_original_scanner_is_pinned_and_refuses_any_other_bytes(self):
        raw = reference.FIXTURE.read_bytes()
        self.assertEqual(len(raw), 9696)
        self.assertEqual(sha256(raw).hexdigest(), reference.PREFLIGHT_SHA)
        original = reference.retained_preflight(raw)
        with patch.dict(os.environ, {reference._SELECTOR: ""}):
            self.assertIsNone(original('{"a":[null,true,1]}', max_nodes=10, max_depth=3))
            with self.assertRaisesRegex(ValueError, "duplicate decoded object key"):
                original('{"a":0,"\\u0061":1}', max_nodes=10, max_depth=3)
            with self.assertRaisesRegex(ValueError, "expected object field name"):
                original("{", max_nodes=10, max_depth=3)
        for changed in (raw[:-1], raw + b"\n", b" " + raw[1:]):
            with self.subTest(length=len(changed)), self.assertRaises(ValueError):
                reference.retained_preflight(changed)

    def test_current_public_empty_selector_still_refuses_before_and_after_scope(self):
        from hepta import hia_json_preflight as current
        from hepta import hia_agent_store as store
        from tests import test_hia_sqlite_store as original_tests

        public = current.preflight_hia_json
        helper = original_tests.SqliteStoreNativeTests.assert_actual_artifact_metadata_chain
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {reference._SELECTOR: ""}):
                with self.assertRaisesRegex(ValueError, "^JSON preflight selector must not be empty$"):
                    public("{}", max_nodes=10, max_depth=3)
                with reference.original_metadata_reference(
                        original_tests, evidence=Path(directory) / "reference") as record:
                    self.assertIs(current.preflight_hia_json, public)
                    self.assertIs(store.preflight_hia_json, public)
                    with self.assertRaisesRegex(ValueError, "^JSON preflight selector must not be empty$"):
                        current.preflight_hia_json("{}", max_nodes=10, max_depth=3)
                self.assertTrue(record["source_unchanged"])
                self.assertTrue(record["dispatch_restored"])
                self.assertEqual(record["preflight_calls"], [])
                self.assertIs(original_tests.SqliteStoreNativeTests.assert_actual_artifact_metadata_chain, helper)
                self.assertIs(store.preflight_hia_json, public)
                with self.assertRaisesRegex(ValueError, "^JSON preflight selector must not be empty$"):
                    public("{}", max_nodes=10, max_depth=3)

    def test_scope_restores_current_dispatch_when_qualification_raises(self):
        from hepta import hia_json_preflight as current
        from hepta import hia_agent_store as store
        from tests import test_hia_sqlite_store as original_tests

        public = current.preflight_hia_json
        helper = original_tests.SqliteStoreNativeTests.assert_actual_artifact_metadata_chain
        marker = RuntimeError("qualification marker")
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(RuntimeError) as caught:
                with reference.original_metadata_reference(
                        original_tests, evidence=Path(directory) / "reference") as record:
                    raise marker
            self.assertIs(caught.exception, marker)
            self.assertIs(store.preflight_hia_json, public)
            self.assertIs(current.preflight_hia_json, public)
            self.assertIs(original_tests.SqliteStoreNativeTests.assert_actual_artifact_metadata_chain, helper)
            self.assertTrue(record["dispatch_restored"])

    def test_all_thirteen_original_methods_and_complete_helper_remain_fixed(self):
        raw = reference.ORIGINAL_TEST.read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), reference.TEST_SHA)
        methods = [
            function.name for cls in ast.parse(raw).body if isinstance(cls, ast.ClassDef)
            for function in cls.body
            if isinstance(function, ast.FunctionDef) and function.name.startswith("test_")
        ]
        self.assertEqual(len(methods), 11)
        integration = reference.ROOT / "tests/test_hia_sqlite_store_integration.py"
        self.assertEqual(sha256(integration.read_bytes()).hexdigest(),
                         "055de8c337d0b455d9605e3f36d19a90baaca2a9838c05c1f38605cc9aa7934c")
        others = [
            function.name for cls in ast.parse(integration.read_bytes()).body if isinstance(cls, ast.ClassDef)
            for function in cls.body
            if isinstance(function, ast.FunctionDef) and function.name.startswith("test_")
        ]
        self.assertEqual(len(methods) + len(others), 13)


if __name__ == "__main__":
    unittest.main()
