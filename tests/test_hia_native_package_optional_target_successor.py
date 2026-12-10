"""Two Apple package targets retain exact source custody and no native authority."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_native_package_custody as custody
from tools import hia_native_package_optional_target_successor as successor
from tools import hia_native_package_source_history as history
from tools import hia_native_package_development_successor as development_successor
from tools.hia_native_package_cli_history import _Capture
from tests import test_hia_native_package_custody as original

ROOT = Path(__file__).resolve().parents[1]


def retained_comparison_source(name, root=ROOT):
    """Reconstruct the optional epoch from verified complete current files."""
    view = development_successor.HistoricalInputs(_Capture(root))
    raw = view.take(name)
    view.verify()
    return raw


class AppleOptionalTargetCustodyTests(unittest.TestCase):
    setUp = original.NativePackageCustodyTests.setUp
    git = original.NativePackageCustodyTests.git
    commit = original.NativePackageCustodyTests.commit
    capture = original.NativePackageCustodyTests.capture
    _builder_fixture = original.NativePackageCustodyTests._builder_fixture
    _verify_builder_fixture = original.NativePackageCustodyTests._verify_builder_fixture

    def add_targets(self, names=successor.ADDITIONS):
        for name in names:
            source = ROOT / name
            self.captured[name] = source.read_bytes() if source.is_file() else b"unknown data-only fixture\n"
        self.captured["MANIFEST.in"] = "".join("include " + name + "\n" for name in names).encode()
        for name, raw in self.captured.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        self.names = tuple(sorted(self.captured))
        self.commit()

    def test_only_two_exact_optional_paths_are_added_with_unchanged_classifier_bodies(self):
        current = retained_comparison_source(successor.SOURCE)
        previous = successor.project(current, reverse=True)
        self.assertEqual(successor.compose_classifier(previous), current)
        self.assertEqual(successor.project(previous), current)
        tree = ast.parse(previous)
        entry = next(node.value for node in tree.body if isinstance(node, ast.Assign)
                     and any(isinstance(target, ast.Name) and target.id == "OPTIONAL_TARGET_SOURCES"
                             for target in node.targets))
        before = set(ast.literal_eval(entry.args[0]))
        self.assertEqual(custody.OPTIONAL_TARGET_SOURCES, before | set(successor.ADDITIONS))
        self.assertEqual(custody.OPTIONAL_TARGET_SOURCES - before, set(successor.ADDITIONS))
        bodies = lambda raw: {node.name: ast.dump(node, include_attributes=False)
            for node in ast.parse(raw).body if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        self.assertEqual(bodies(previous), bodies(current))

    def test_both_complete_apple_sources_have_disjoint_real_git_package_custody(self):
        self.add_targets()
        value = self.capture()
        self.assertEqual(set(value["optional_target_package_inputs"]), set(successor.ADDITIONS))
        self.assertEqual(set(value["native_inputs"]), set(self.sources))
        self.assertFalse(value["optional_target_package_is_native_qualified"])
        self.assertFalse(value["whole_native_delivery_qualified"])
        for name in successor.ADDITIONS:
            raw = (ROOT / name).read_bytes()
            self.assertEqual(self.captured[name], raw)
            row = value["optional_target_package_inputs"][name]
            self.assertEqual(self.git("cat-file", "blob", row["git_blob"]), raw)
            self.assertNotIn(name, value["native_inputs"])
            self.assertNotIn(name, value["development_package_inputs"])
            self.assertNotIn(name, value["host_package_and_authoring_inputs"])

    def test_each_new_path_requires_one_exact_manifest_and_package_membership(self):
        self.add_targets()
        for name in successor.ADDITIONS:
            line = ("include " + name + "\n").encode()
            for manifest in (self.captured["MANIFEST.in"].replace(line, b""),
                             self.captured["MANIFEST.in"] + line):
                with self.subTest(name=name, declaration=manifest), self.assertRaisesRegex(
                        ValueError, "exact declared package member"):
                    self.capture(captured={**self.captured, "MANIFEST.in": manifest})
            with self.subTest(name=name, missing_member=True), self.assertRaisesRegex(
                    ValueError, "exact declared package member"):
                self.capture(names=tuple(path for path in self.names if path != name))

    def test_unknown_adjacent_target_names_remain_outside_all_native_or_optional_scope(self):
        for name in ("examples/hia_bootstrap/selfhost_aarch64_macos_macho_extra.hepta",
                     "examples/hia_bootstrap/selfhost_aarch64_ios_unknown.hepta"):
            self.add_targets((name,))
            self.assertNotIn(name, custody.OPTIONAL_TARGET_SOURCES)
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "absent from native authority"):
                self.capture()

    def test_packaged_apple_sources_cannot_be_used_as_current_native_builder_inputs(self):
        self.add_targets()
        value = self._builder_fixture()
        with self.assertRaisesRegex(ValueError, "outside this native builder authority"):
            self._verify_builder_fixture(value)


class AppleOptionalTargetRetainedViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selected = json.loads((ROOT / successor.PROFILE).read_bytes())

    def fixture(self, directory):
        names = {successor.SELF, successor.PROFILE,
                 *self.selected["source_relations"], *self.selected["unchanged_inputs"],
                 *self.selected["support_sources"]}
        view = development_successor.HistoricalInputs(_Capture(ROOT))
        names.update(path.relative_to(ROOT).as_posix() for path in view.capture.files)
        view.verify()
        root = Path(directory)
        for name in names:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / name).read_bytes())
            path.chmod(0o644)
        return root

    def test_retained_control_method_hashes_and_whole_source_relations_remain_exact(self):
        suffix = json.loads((ROOT / "tests/fixtures/hia_authoring_source_suffix_v1.json").read_bytes())
        control = suffix["retained_development_control"]
        raw = successor.retained_source(ROOT, control["path"])
        lines = raw.splitlines(keepends=True)
        methods = {node.name: sha256(b"".join(lines[node.lineno - 1:node.end_lineno])).hexdigest()
                   for node in ast.walk(ast.parse(raw))
                   if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")}
        self.assertEqual(methods, control["test_method_sha256"])
        for name, relation in self.selected["source_relations"].items():
            current = retained_comparison_source(name)
            previous = history.original_source(current, relation)
            self.assertEqual(history.rewrite(previous, relation), current)
        current = (ROOT / successor.DEVELOPMENT).read_bytes()
        self.assertNotEqual(raw, current)
        self.assertIn(b'self.assertEqual(set(sources), set(native))', current)
        self.assertIn(b'self.assertEqual(outside, set(EXPECTED))', current)
        for key in ("native_authority_changed", "native_execution_claimed", "whole_native_delivery_qualified"):
            self.assertIs(self.selected[key], False)

    def test_changed_or_mutable_current_classifier_cannot_enter_either_history_direction(self):
        current = retained_comparison_source(successor.SOURCE)
        previous = successor.project(current, reverse=True)
        for reverse, raw in ((True, current), (False, previous)):
            for changed in (raw + b"\n", raw[:-1], bytearray(raw)):
                with self.subTest(reverse=reverse, kind=type(changed).__name__), self.assertRaises(ValueError):
                    successor.project(changed, reverse=reverse)

    def test_all_complete_support_and_current_reader_bytes_remain_pinned(self):
        names = {successor.SELF, successor.PROFILE, *self.selected["source_relations"],
                 *self.selected["unchanged_inputs"], *self.selected["support_sources"]}
        raw = retained_comparison_source(successor.SOURCE)
        for name in names:
            with tempfile.TemporaryDirectory(prefix="hia-optional-target-source-") as directory:
                root = self.fixture(directory)
                path = root / name
                path.write_bytes(path.read_bytes() + b"\n")
                with self.subTest(name=name), self.assertRaises(ValueError):
                    successor.project(raw, reverse=True, root=root)

    def test_late_relation_source_change_is_refused_by_terminal_physical_capture(self):
        original = history.original_source
        with tempfile.TemporaryDirectory(prefix="hia-optional-target-late-") as directory:
            root = self.fixture(directory)
            calls = []
            def altered(raw, relation):
                result = original(raw, relation)
                if not calls:
                    calls.append(True)
                    path = root / successor.PROFILE
                    path.write_bytes(path.read_bytes() + b"\n")
                return result
            with patch.object(history, "original_source", side_effect=altered):
                with self.assertRaises(ValueError):
                    successor.project(retained_comparison_source(successor.SOURCE, root), reverse=True, root=root)
            self.assertEqual(calls, [True])


if __name__ == "__main__":
    unittest.main()
