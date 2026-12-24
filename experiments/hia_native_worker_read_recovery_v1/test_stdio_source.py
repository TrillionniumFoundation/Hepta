"""Closed transport vocabulary and unchanged original-prefix source controls."""
import ast
import copy
import json
from pathlib import Path
import unittest

from experiments.hia_native_worker_read_recovery_v1 import stdio_author as author

HERE = Path(__file__).resolve().parent


class ReadStdioSourceControls(unittest.TestCase):
    def setUp(self):
        self.raw = (HERE / "historical" / author.STDIO).read_bytes()
        self.scope, self.identities = author.template_namespace(self.raw)

    def test_both_template_inputs_match_the_exact_original_git_objects(self):
        manifest = json.loads((HERE / "STDIO_SOURCE_PINS.json").read_bytes())
        self.assertEqual(tuple(manifest["historical_files"]), author.TEMPLATES)
        self.assertEqual(manifest["role_modes"], author.ROLE_MODES)
        for name, expected in manifest["historical_files"].items():
            author.admission.capture(HERE / "historical", name, expected)

    def test_seven_modes_preserve_original_complete_prefixes_and_call_holes(self):
        self.assertEqual(author.MODES, (4, 16, 17, 21, 23, 24, 25))
        expected = {4: (506, 400), 16: (508, 400), 17: (1581, 615),
                    21: (514, 401), 23: (526, 367), 24: (506, 400), 25: (519, 411)}
        for mode, extent in expected.items():
            prefix, call = author.closed_template(self.scope, mode)
            self.assertEqual((len(prefix), call), extent)
            self.assertEqual((prefix, call), self.scope["template"](mode))
        self.assertEqual(set(self.identities), set(author.STDIO_FUNCTIONS))

    def test_other_historical_modes_are_not_implicitly_enabled(self):
        for mode in (-1, 0, 1, 5, 6, 7, 18, 19, 20, 22, 26, 45, True, 4.0, "4", None):
            with self.subTest(mode=mode):
                with self.assertRaises(author.admission.SourceRefused):
                    author.closed_template(self.scope, mode)

    def test_malformed_elf_or_changed_call_placeholder_is_refused(self):
        prefix, call = author.closed_template(self.scope, 4)
        cases = [(b"badmagic" + prefix[8:], call), (prefix, len(prefix)), (prefix, 0),
                 (prefix[:call] + b"\x01" + prefix[call + 1:], call),
                 (prefix[:call - 1] + b"\x90" + prefix[call:], call)]
        for result in cases:
            with self.subTest(call=result[1]):
                with self.assertRaises(author.admission.SourceRefused):
                    author.closed_template({"template": lambda _, result=result: result}, 4)

    def test_ambiguous_original_definition_or_constant_is_refused(self):
        for suffix in (b"\ndef template(mode): pass\n", b"\nMAGIC=0\n"):
            with self.assertRaises(author.admission.SourceRefused):
                author.template_namespace(self.raw + suffix)

    def test_packer_dispatch_contains_only_the_declared_seven_modes(self):
        helpers = "\ndef read_word(s:readbuf, start:u64) -> u64:\n    return 0\n"
        source, prefixes = author.closed_packer_source(self.scope, writes=lambda _: "",
                                                      helper_source=helpers, limit=1 << 20)
        tree = ast.parse(source)
        pack = tree.body[0]
        branches = [node for node in pack.body if isinstance(node, ast.If)
                    and isinstance(node.test, ast.Compare)
                    and isinstance(node.test.left, ast.Name) and node.test.left.id == "mode"]
        self.assertEqual(tuple(node.test.comparators[0].value for node in branches), author.MODES)
        self.assertEqual(set(prefixes), set(author.MODES))
        self.assertFalse(any(isinstance(node, ast.FunctionDef) and node.name == "pack_worker_port"
                             for node in tree.body))

    def test_changed_image_limit_and_ambiguous_helper_boundary_are_refused(self):
        for limit in (0, (1 << 20) + 1, float(1 << 20), True):
            with self.assertRaises(author.admission.SourceRefused):
                author.closed_packer_source(self.scope, writes=lambda _: "",
                                           helper_source="\ndef read_word(): pass\n", limit=limit)
        for helper in ("", "\ndef read_word(): pass\n\ndef read_word(): pass\n"):
            with self.assertRaises(author.admission.SourceRefused):
                author.closed_packer_source(self.scope, writes=lambda _: "", helper_source=helper,
                                           limit=1 << 20)


if __name__ == "__main__":
    unittest.main()
