"""Source-only controls for the exact Journal/current-catalog relation."""
from pathlib import Path
import ast
import importlib.util
import json
import os
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("current_retained_read_author", HERE / "current_author.py")
author = importlib.util.module_from_spec(spec)
spec.loader.exec_module(author)
ROOT = Path(os.environ["HIA_READ_CORE_SOURCE_ROOT"])


class CurrentReadAuthorTests(unittest.TestCase):
    def setUp(self):
        self.old = (HERE / "historical" / author.JOURNAL).read_bytes()
        self.current = (ROOT / author.JOURNAL).read_bytes()
        self.catalog = (ROOT / author.CATALOG).read_bytes()

    def test_current_extension_preserves_every_original_ordinal_and_other_function(self):
        derived, record = author.derive_journal(self.old, self.current, self.catalog)
        _, old = author.literal_assignment(self.old, "TOOLS")
        _, new = author.literal_assignment(derived, "TOOLS")
        self.assertEqual(new[:-1], old)
        self.assertEqual(new[-1], "hia_slot_status")
        self.assertEqual(new.index("hia_resource_read"), 11)
        self.assertEqual(record["public_tools"], [row["name"] for row in json.loads(self.catalog)["tools"]])
        old_funcs = {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(self.old).body
                     if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name != "catalog_program"}
        new_funcs = {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(derived).body
                     if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name != "catalog_program"}
        self.assertEqual(old_funcs, new_funcs)

    def test_reordered_current_tool_cannot_reuse_the_old_private_abi(self):
        current = self.current.replace(b"'hia_describe', 'hia_artifact'", b"'hia_artifact', 'hia_describe'")
        self.assertNotEqual(current, self.current)
        with self.assertRaises(author.admission.SourceRefused):
            author.derive_journal(self.old, current, self.catalog)

    def test_extra_current_tool_cannot_silently_extend_the_profile(self):
        node, values = author.literal_assignment(self.current, "TOOLS")
        lines = self.current.splitlines(keepends=True)
        lines[node.lineno - 1:node.end_lineno] = [("TOOLS = " + repr(values + ("hia_future",)) + "\n").encode()]
        with self.assertRaises(author.admission.SourceRefused):
            author.derive_journal(self.old, b"".join(lines), self.catalog)

    def test_omitted_public_tool_is_refused(self):
        catalog = json.loads(self.catalog)
        catalog["tools"].pop()
        with self.assertRaises(author.admission.SourceRefused):
            author.derive_journal(self.old, self.current, json.dumps(catalog).encode())

    def test_duplicate_catalog_key_is_refused(self):
        raw = b'{"tools":[],' + self.catalog.lstrip()[1:]
        with self.assertRaises(author.admission.SourceRefused):
            author.derive_journal(self.old, self.current, raw)

    def test_private_resource_ordinal_cannot_move(self):
        old = self.old.replace(b"'hia_rollback', 'hia_resource_read'", b"'hia_resource_read', 'hia_rollback'")
        self.assertNotEqual(old, self.old)
        with self.assertRaises(author.admission.SourceRefused):
            author.derive_journal(old, self.current, self.catalog)

    def test_ambiguous_author_vocabulary_is_refused(self):
        with self.assertRaises(author.admission.SourceRefused):
            author.derive_journal(self.old + b"\nTOOLS = ('ambiguous',)\n", self.current, self.catalog)

    def test_altered_catalog_guard_is_refused(self):
        old = self.old.replace(b"!= TOOLS[:-1]:", b"== TOOLS[:-1]:")
        self.assertNotEqual(old, self.old)
        with self.assertRaises(author.admission.SourceRefused):
            author.derive_journal(old, self.current, self.catalog)


if __name__ == "__main__":
    unittest.main()
