"""Exact source projection and closed request transport controls."""
import ast
import copy
import json
from pathlib import Path
import unittest

from experiments.hia_native_worker_read_recovery_v1 import request_author as author

HERE = Path(__file__).resolve().parent


class RequestSourceControls(unittest.TestCase):
    def setUp(self):
        self.original = (HERE / "historical" / author.WORKER).read_bytes()
        self.filter_raw = (HERE / "historical" / author.FILTER).read_bytes()
        self.stdio_raw = (HERE / "historical" / author.STDIO).read_bytes()

    def scopes(self):
        native, _ = author.template_namespace(self.filter_raw, author.FILTER_FUNCTIONS,
                                              extra={"LINK_SOURCE": ""})
        stdio, _ = author.template_namespace(self.stdio_raw, author.STDIO_FUNCTIONS, extra={
            "WORKER_WORKSPACE_BYTES": native["WORKER_WORKSPACE_BYTES"],
            "WORKER_PRIVATE_BYTES": native["WORKER_PRIVATE_BYTES"]})
        return native, stdio

    def test_original_source_bytes_and_closed_role_inventory(self):
        manifest = json.loads((HERE / "REQUEST_SOURCE_PINS.json").read_bytes())
        self.assertEqual(tuple(manifest["historical_files"]), author.HISTORICAL)
        self.assertEqual(manifest["role_programs"], author.ROLE_PROGRAMS)
        self.assertEqual(manifest["role_modes"], author.ROLE_MODES)
        self.assertEqual(manifest["programs"], list(author.PROGRAMS))
        self.assertEqual(manifest["input_schema_migration"], author.INPUT_SCHEMA_MIGRATION)
        self.assertEqual(len(manifest["current_files"]), 225)
        self.assertEqual(set(author.ROLE_PROGRAMS), set(author.ROLE_MODES) | {"hia-worker-admit"})
        for name, pin in manifest["historical_files"].items():
            author.admission.capture(HERE / "historical", name, pin)
        for key in author.FALSE_BOUNDARIES:
            self.assertIs(manifest[key], False)

    def test_only_four_explicit_projections_change_and_inverse_is_exact(self):
        changed, relation = author.derive_worker_request(self.original)
        inverse = changed
        for before, after in reversed(author.ADAPTATIONS):
            inverse = inverse.replace(after, before)
        self.assertEqual(inverse, self.original)
        self.assertEqual(relation["changed_declarations"],
                         ["terminal_frame_program", "source_program", "document"])
        self.assertTrue(relation["word_memory_operations_expanded"])
        self.assertFalse(relation["header_only_migration"])
        original = ast.parse(self.original)
        derived = ast.parse(changed)
        for before, after in zip(original.body, derived.body, strict=True):
            if isinstance(before, ast.FunctionDef) and before.name in ("terminal_frame_program", "source_program", "document"):
                continue
            self.assertEqual(ast.dump(before, include_attributes=False),
                             ast.dump(after, include_attributes=False))

    def test_request_program_selects_existing_byte_helper_and_current_builder(self):
        changed, _ = author.derive_worker_request(self.original)
        source = author.named(changed, "source_program")
        calls = [node.func.id for node in ast.walk(source)
                 if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)]
        self.assertEqual(calls.count("hash_program"), 1)
        self.assertNotIn("worker_hash_program", calls)
        document = author.named(changed, "document")
        calls = [node.func.id for node in ast.walk(document)
                 if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)]
        self.assertEqual(calls.count("Builder"), 1)
        self.assertNotIn("WorkerRequestBuilder", calls)
        self.assertIn("hepta.hia.program.v8",
                      [node.value for node in ast.walk(document) if isinstance(node, ast.Constant)])
        for name in ("ENTRY", "RESPONSE", "JOURNAL_PROJECTION"):
            old = [n for n in ast.parse(self.original).body if isinstance(n, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
            new = [n for n in ast.parse(changed).body if isinstance(n, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
            self.assertEqual(ast.dump(old[0], include_attributes=False),
                             ast.dump(new[0], include_attributes=False))

    def test_terminal_frame_word_expands_all_eight_original_bytes(self):
        changed, _ = author.derive_worker_request(self.original)
        node = author.named(changed, "terminal_frame_program")
        values = [n.value for n in ast.walk(node) if isinstance(n, ast.Constant)
                  and type(n.value) is str and "def frame_word" in n.value]
        self.assertEqual(len(values), 1)
        helper = author.named(values[0], "frame_word")
        self.assertNotIn("word_load", ast.dump(helper))
        loop = [n for n in helper.body if isinstance(n, ast.While)]
        self.assertEqual(len(loop), 1)
        self.assertEqual(ast.literal_eval(loop[0].test.comparators[0]), 8)
        self.assertIn("byte(s, at + i)", ast.unparse(helper))

    def test_header_only_change_or_missing_expansion_marker_is_refused(self):
        for before, after in author.ADAPTATIONS:
            with self.subTest(marker=before):
                modified = self.original.replace(before, after)
                self.assertNotEqual(modified, self.original)
                with self.assertRaises(author.admission.SourceRefused):
                    author.derive_worker_request(modified)

    def test_ambiguous_request_declarations_are_refused(self):
        for name in ("source_program", "document", "hash_program", "worker_hash_program"):
            with self.subTest(name=name), self.assertRaises(author.admission.SourceRefused):
                author.derive_worker_request(self.original + ("\ndef " + name + "(): pass\n").encode())

    def test_selected_transports_keep_original_complete_prefix_and_hole(self):
        native, stdio = self.scopes()
        self.assertEqual(author.MODES, (5, 6, 18, 19, 20, 26))
        for mode in author.MODES:
            self.assertEqual(author.closed_template(stdio, mode), stdio["template"](mode))
        prefix, holes = native["template"](worker_request=True,
            workspace_bytes=native["WORKER_WORKSPACE_BYTES"])
        self.assertEqual(author.validate_prefix(prefix, holes), (prefix, holes[0]))
        self.assertEqual(native["WORKER_WORKSPACE_BYTES"], 64 + 262144 * 56 + (8 << 20) + 16384)

    def test_other_profiles_and_boolean_modes_are_not_enabled(self):
        _, stdio = self.scopes()
        for mode in (True, 5.0, "5", None, -1, 0, 1, 4, 7, 16, 17, 21, 22, 23, 24, 25, 45):
            with self.subTest(mode=mode), self.assertRaises(author.admission.SourceRefused):
                author.closed_template(stdio, mode)

    def test_changed_prefix_or_noncanonical_hole_is_refused(self):
        _, stdio = self.scopes()
        prefix, hole = author.closed_template(stdio, 6)
        for body, holes in ((b"wrong" + prefix[5:], (hole,)),
                            (prefix, (hole, hole)), (prefix, (False,)), (prefix, (len(prefix),)),
                            (prefix[:hole] + b"\x01" + prefix[hole + 1:], (hole,)),
                            (prefix[:hole - 1] + b"\x90" + prefix[hole:], (hole,))):
            with self.subTest(holes=holes), self.assertRaises(author.admission.SourceRefused):
                author.validate_prefix(body, holes)

    def test_closed_packer_dispatch_preserves_six_modes_without_worker_port(self):
        _, stdio = self.scopes()
        text, prefixes = author.closed_packer_source(stdio, writes=lambda _: "",
            helpers="\ndef read_word(s:readbuf, at:u64) -> u64:\n    return 0\n", limit=1 << 20)
        tree = ast.parse(text)
        branches = [n.test.comparators[0].value for n in tree.body[0].body
                    if isinstance(n, ast.If) and isinstance(n.test, ast.Compare)
                    and isinstance(n.test.left, ast.Name) and n.test.left.id == "mode"]
        self.assertEqual(tuple(branches), author.MODES)
        self.assertEqual(set(prefixes), set(author.MODES))
        self.assertNotIn("pack_worker_port", text)
        self.assertNotIn("mode == 22", text)

    def test_bound_and_helper_ambiguity_are_refused(self):
        _, stdio = self.scopes()
        for limit in (True, 0, 1 << 21, float(1 << 20)):
            with self.assertRaises(author.admission.SourceRefused):
                author.closed_packer_source(stdio, writes=lambda _: "",
                    helpers="\ndef read_word(): pass\n", limit=limit)
        for helpers in ("", "\ndef read_word(): pass\n\ndef read_word(): pass\n"):
            with self.assertRaises(author.admission.SourceRefused):
                author.closed_packer_source(stdio, writes=lambda _: "", helpers=helpers, limit=1 << 20)

    def test_template_assignment_or_function_ambiguity_is_refused(self):
        for suffix in (b"\nMAGIC = 0\n", b"\ndef template(mode): pass\n"):
            with self.assertRaises(author.admission.SourceRefused):
                author.template_namespace(self.stdio_raw + suffix, author.STDIO_FUNCTIONS)

    def test_current_schema_inverse_preserves_all_twelve_callers_and_every_other_field(self):
        root = HERE.parents[1]
        current_raw = author.admission.read_regular(root / author.current_author.CATALOG)
        old_raw = author.legacy_input_catalog(current_raw)
        old, current = json.loads(old_raw), json.loads(current_raw)
        self.assertEqual(len(old["tools"]), 12)
        self.assertEqual([v["name"] for v in old["tools"]], [v["name"] for v in current["tools"]])
        target = old
        for part in author.INPUT_SCHEMA_MIGRATION["json_path"][:-1]:
            target = target[part]
        self.assertEqual(target["enum"], author.INPUT_SCHEMA_MIGRATION["original_formats"])
        target["enum"] = author.INPUT_SCHEMA_MIGRATION["current_formats"]
        self.assertEqual(old, current)
        self.assertEqual(author.admission.pin(old_raw), author.INPUT_SCHEMA_MIGRATION["original_catalog"])

    def test_foreign_catalog_or_just_relabelled_old_catalog_is_refused(self):
        root = HERE.parents[1]
        raw = author.admission.read_regular(root / author.current_author.CATALOG)
        old = author.legacy_input_catalog(raw)
        cases = (old, raw + b" ", raw.replace(b'"hia-asm.v2"', b'"hia-asm.v3"'),
                 raw.replace(b'"hia_describe"', b'"hia_destroy"'))
        for changed in cases:
            self.assertNotEqual(changed, raw)
            with self.assertRaises(author.admission.SourceRefused):
                author.legacy_input_catalog(changed)


if __name__ == "__main__":
    unittest.main()
