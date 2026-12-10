"""Current inventory and immutable historical custody endpoints stay distinct."""
import ast
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest

from tools import hia_native_package_development_successor as successor
from tools.hia_native_package_cli_history import _Capture
from tools import hia_native_package_source_history as history

ROOT = Path(__file__).resolve().parents[1]
SELECTORS = (
    "tests.test_hia_native_package_custody",
    "tests.test_hia_native_package_imports",
    "tests.test_hia_native_package_source_history",
    "tests.test_hia_native_package_development",
    "tests.test_hia_native_package_cli_history",
)


def methods(raw):
    lines = raw.splitlines(keepends=True)
    return {node.name: (node, b"".join(lines[node.lineno - 1:node.end_lineno]))
            for node in ast.walk(ast.parse(raw))
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")}


class DevelopmentSourceSuccessorTests(unittest.TestCase):
    def view(self, root=ROOT):
        return successor.HistoricalInputs(_Capture(root))

    def fixture(self, directory):
        view = self.view()
        root = Path(directory)
        for source in view.capture.files:
            path = root / source.relative_to(ROOT)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(source.read_bytes())
            path.chmod(0o644)
        return root

    def test_actual_inputs_roundtrip_to_unchanged_complete_historical_endpoints(self):
        view = self.view()
        optional = json.loads((ROOT / successor.OPTIONAL_PROFILE).read_bytes())
        for name in successor.RELATION_PATHS:
            with self.subTest(name=name):
                actual = (ROOT / name).read_bytes()
                self.assertEqual(view.current[name], actual)
                prior = successor.project(actual, view.relations[name], reverse=True)
                self.assertEqual(successor.project(prior, view.relations[name], reverse=False), actual)
                expected = (optional["unchanged_inputs"][name]
                            if name in (successor.AUTHORITY, successor.COLD)
                            else optional["support_sources"][name] if name == successor.OPTIONAL_TEST
                            else optional["source_relations"][name]["current_source"])
                self.assertEqual(history.pin(prior), expected)
                self.assertEqual(view.take(name), prior)
                self.assertEqual((ROOT / name).read_bytes(), actual)
        self.assertEqual(len(json.loads(view.current[successor.AUTHORITY])["paths"]), 1924)
        self.assertEqual(len(json.loads(view.previous[successor.AUTHORITY])["paths"]), 1912)
        self.assertEqual(len(json.loads(view.current[successor.COLD])["files"]), 1923)
        self.assertEqual(len(json.loads(view.previous[successor.COLD])["files"]), 1911)
        for key in ("physical_sources_rewritten", "historical_native_qualification_reused",
                    "native_execution_claimed", "whole_native_delivery_qualified"):
            self.assertIs(view.selected[key], False)
        view.verify()

    def test_original_77_test_identities_are_complete_and_unchanged(self):
        from tools.run_hia_unittest_gate import load_declared_suite
        suite, planned = load_declared_suite(SELECTORS)
        self.assertEqual(suite.countTestCases(), 77)
        self.assertEqual(sorted(planned), self.view().selected["original_test_ids"])
        optional, optional_ids = load_declared_suite((
            "tests.test_hia_native_package_optional_target_successor",))
        self.assertEqual(optional.countTestCases(), 9)
        self.assertEqual(sorted(optional_ids), self.view().selected["original_optional_test_ids"])

    def test_original_method_bytes_retained_and_current_predicates_only_update_counts(self):
        view = self.view()
        old = methods(view.previous[successor.DEVELOPMENT])
        current = methods(view.current[successor.DEVELOPMENT])
        self.assertEqual({name: sha256(value[1]).hexdigest() for name, value in old.items()},
                         view.selected["original_development_method_sha256"])
        self.assertEqual(set(current), set(old))
        changed = {name for name in old if ast.dump(old[name][0], include_attributes=False)
                   != ast.dump(current[name][0], include_attributes=False)}
        target = "test_current_complete_manifest_is_classified_without_expanding_native_authority"
        self.assertEqual(changed, {target})
        normalized = deepcopy(current[target][0])
        counts = []
        for node in ast.walk(normalized):
            if isinstance(node, ast.Constant) and type(node.value) is int and node.value in (1924, 1923):
                counts.append(node.value)
                node.value = {1924: 1912, 1923: 1911}[node.value]
        self.assertEqual(sorted(counts), [1923, 1923, 1924, 1924])
        self.assertEqual(ast.dump(normalized, include_attributes=False),
                         ast.dump(old[target][0], include_attributes=False))
        old_optional = methods(view.previous[successor.OPTIONAL_TEST])
        current_optional = methods(view.current[successor.OPTIONAL_TEST])
        self.assertEqual({name: sha256(value[1]).hexdigest() for name, value in old_optional.items()},
                         view.selected["original_optional_method_sha256"])
        self.assertEqual(set(current_optional), set(old_optional))

        class RestorePhysicalReads(ast.NodeTransformer):
            replacements = 0

            def visit_Call(self, node):
                self.generic_visit(node)
                if isinstance(node.func, ast.Name) and node.func.id == "retained_comparison_source":
                    if node.keywords or len(node.args) not in (1, 2):
                        raise ValueError("optional comparison changed the original read contract")
                    self.replacements += 1
                    root = node.args[1] if len(node.args) == 2 else ast.Name(id="ROOT", ctx=ast.Load())
                    return ast.Call(func=ast.Attribute(value=ast.BinOp(
                        left=root, op=ast.Div(), right=node.args[0]), attr="read_bytes", ctx=ast.Load()),
                        args=[], keywords=[])
                return node

        replacements = 0
        for name in old_optional:
            normalizer = RestorePhysicalReads()
            normalized = normalizer.visit(deepcopy(current_optional[name][0]))
            replacements += normalizer.replacements
            self.assertEqual(ast.dump(normalized, include_attributes=False),
                             ast.dump(old_optional[name][0], include_attributes=False), name)
        self.assertEqual(replacements, 5)

    def test_current_classifier_changes_only_the_four_declared_data_paths(self):
        view = self.view()
        before, after = view.previous[successor.CLASSIFIER], view.current[successor.CLASSIFIER]
        bodies = lambda raw: {n.name: ast.dump(n, include_attributes=False)
            for n in ast.parse(raw).body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
        self.assertEqual(bodies(before), bodies(after))
        def names(raw):
            node = next(n.value for n in ast.parse(raw).body if isinstance(n, ast.Assign)
                        and any(isinstance(t, ast.Name) and t.id == "DEVELOPMENT_PACKAGE_SOURCES"
                                for t in n.targets))
            return set(ast.literal_eval(node.args[0]))
        self.assertEqual(len(names(before)), 22)
        self.assertEqual(len(names(after)), 26)
        self.assertEqual(names(after) - names(before), set(successor.DEVELOPMENT_ADDITIONS))
        self.assertFalse(set(successor.DEVELOPMENT_ADDITIONS)
                         & set(json.loads(view.current[successor.AUTHORITY])["paths"]))

    def test_changed_mutable_or_partial_classifier_cannot_enter_either_direction(self):
        view = self.view()
        for reverse, raw in ((True, view.current[successor.CLASSIFIER]),
                             (False, view.previous[successor.CLASSIFIER])):
            for changed in (raw + b"\n", raw[:-1], bytearray(raw)):
                with self.subTest(reverse=reverse, kind=type(changed).__name__), self.assertRaises(ValueError):
                    successor.classifier(changed, reverse=reverse)
        raw = view.current[successor.CLASSIFIER]
        changed = raw.replace(("    \"" + successor.DEVELOPMENT_ADDITIONS[0] + "\",\n").encode(), b"")
        with self.assertRaises(ValueError):
            successor.classifier(changed, reverse=True)

    def test_every_complete_support_source_and_relation_is_pinned(self):
        names = [p.relative_to(ROOT).as_posix() for p in self.view().capture.files]
        for name in names:
            with tempfile.TemporaryDirectory(prefix="hia-development-source-drift-") as directory:
                root = self.fixture(directory)
                path = root / name
                path.write_bytes(path.read_bytes() + b"\n")
                with self.subTest(name=name), self.assertRaises(ValueError):
                    self.view(root)

    def test_missing_mode_symlink_and_hardlink_sources_are_refused(self):
        for kind in ("missing", "mode", "symlink", "hardlink"):
            with tempfile.TemporaryDirectory(prefix="hia-development-source-physical-") as directory:
                root = self.fixture(directory)
                path = root / successor.AUTHORITY
                if kind == "missing":
                    path.unlink()
                elif kind == "mode":
                    path.chmod(0o600)
                elif kind == "symlink":
                    saved = path.with_suffix(".saved")
                    path.rename(saved)
                    path.symlink_to(saved.name)
                else:
                    os.link(path, path.with_suffix(".hardlink"))
                with self.subTest(kind=kind), self.assertRaises(ValueError):
                    self.view(root)

    def test_late_bytes_and_parent_changes_are_refused_at_terminal_readback(self):
        for kind in ("bytes", "parent"):
            with tempfile.TemporaryDirectory(prefix="hia-development-source-late-") as directory:
                root = self.fixture(directory)
                view = self.view(root)
                if kind == "bytes":
                    path = root / successor.COLD
                    path.write_bytes(path.read_bytes() + b"\n")
                else:
                    parent = root / "docs"
                    parent.chmod(0o755 if parent.stat().st_mode & 0o777 == 0o700 else 0o700)
                with self.subTest(kind=kind), self.assertRaises(ValueError):
                    view.verify()


if __name__ == "__main__":
    unittest.main()
