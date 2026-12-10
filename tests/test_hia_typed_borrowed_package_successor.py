"""Current physical package sources and explicitly pending native authority."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from tools import hia_typed_borrowed_package_successor as successor
from tools import hia_native_package_custody as package
from tests import hia_current_caller_input_profile as custody
from tests import test_hia_native_package_custody as original

ROOT = Path(__file__).resolve().parents[1]


class TypedBorrowedPackageSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        capture = custody.Capture(ROOT)
        cls.selected = successor.profile(capture.read)
        capture.verify()
        cls.physical = {name: row[0] for name, row in capture.rows.items()}

    def test_complete_retained_package_matches_each_real_predecessor_git_object(self):
        retained = successor.retained_reader(self.physical.__getitem__, self.selected)
        successor.previous.profile(retained)
        for name, row in self.selected["source_relations"].items():
            with self.subTest(path=name):
                actual_git = subprocess.check_output(
                    ["git", "--no-replace-objects", "show", successor.BASE_COMMIT + ":" + name],
                    cwd=ROOT, timeout=30)
                self.assertEqual(retained(name), actual_git)
                self.assertEqual(successor.pin(self.physical[name]), row["after"])
                self.assertEqual(successor.pin(actual_git), row["before"])
        self.assertEqual(successor.compose_registration(retained),
                         {name: self.physical[name] for name in successor.REGISTRATION})
        self.assertEqual(successor.compose_classifier(retained(successor.CLASSIFIER)),
                         self.physical[successor.CLASSIFIER])

    def test_only_four_fixed_development_paths_change_the_classifier(self):
        retained = successor.retained_reader(self.physical.__getitem__, self.selected)
        before, after = map(ast.parse, (retained(successor.CLASSIFIER), self.physical[successor.CLASSIFIER]))
        functions = lambda tree: [ast.dump(n, include_attributes=False) for n in tree.body
                                  if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
        self.assertEqual(functions(before), functions(after))
        values = lambda tree: {node.targets[0].id: node.value for node in tree.body
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)}
        old = set(ast.literal_eval(values(before)["DEVELOPMENT_PACKAGE_SOURCES"].args[0]))
        self.assertEqual(package.DEVELOPMENT_PACKAGE_SOURCES, old | set(successor.DEVELOPMENT_ADDITIONS))
        self.assertEqual(len(old), 22)

    def test_actual_domains_are_exact_1924_1923_and_prior_contract_has_no_current_qualification(self):
        selected = self.selected
        native = set(json.loads(self.physical[successor.AUTHORITY])["paths"])
        cold = set(json.loads(self.physical[successor.COLD_FILES])["files"])
        retained = successor.retained_reader(self.physical.__getitem__, selected)
        old_native = set(json.loads(retained(successor.AUTHORITY))["paths"])
        self.assertEqual((len(native), len(cold), len(old_native)), (1924, 1923, 1912))
        self.assertEqual(native, cold | {successor.CONTRACT})
        self.assertEqual(native - old_native, set(successor.NATIVE_ADDITIONS))
        self.assertFalse(old_native - native)
        self.assertFalse(native.intersection(successor.DEVELOPMENT_ADDITIONS))
        self.assertEqual(set(selected["native_state"]["source_pins"]), cold)
        self.assertEqual(self.physical[successor.CONTRACT], retained(successor.CONTRACT))
        self.assertIsNone(selected["native_state"]["production_record"])
        self.assertIs(selected["native_state"]["existing_contract_qualifies_current_sources"], False)
        with self.assertRaisesRegex(ValueError, "pending an actual same-source native producer"):
            successor.require_current_native_production(self.physical.__getitem__)

    def test_current_caller_registers_actual_support_without_checkout_observers(self):
        capture = custody.Capture(ROOT)
        value = custody.profile(capture, current_package=True)
        names = [line[8:] for line in capture.read(successor.MANIFEST).decode().splitlines()
                 if line.startswith("include ")]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(set(successor.ADDITIONAL_SUPPORT) <= set(value["additional_sdist_support"]))
        self.assertTrue(set(successor.ADDITIONAL_SUPPORT) <= set(names))
        self.assertEqual(value["current_contract"], successor.pin(capture.read(successor.AGENT_CONTRACT)))
        self.assertEqual(value["current_manifest"], successor.pin(capture.read(successor.MANIFEST)))
        state = value["typed_borrowed_package_successor"]
        self.assertIs(state["native_production_pending"], True)
        self.assertIs(state["prior_production_is_current_authority"], False)
        self.assertFalse(set(capture.rows).intersection(successor.CHECKOUT_ONLY))
        capture.verify()

    def test_every_relation_and_support_source_refuses_initial_byte_tampering(self):
        names = set(successor.RELATION_PATHS) | set(successor.ADDITIONAL_SUPPORT)
        for target in sorted(names):
            with self.subTest(path=target):
                def read(name):
                    raw = self.physical[name]
                    return raw + b"\n" if name == target else raw
                with self.assertRaises(ValueError):
                    successor.profile(read)

    def test_profile_cannot_omit_inputs_or_reuse_old_execution_to_grant_current_qualification(self):
        for target in ("native_execution_claimed", "whole_cold_qualified",
                       "whole_native_delivery_qualified", "source_relations", "native_state"):
            value = deepcopy(self.selected)
            if target == "source_relations":
                value[target].pop(successor.CLASSIFIER)
            elif target == "native_state":
                value[target]["existing_contract_qualifies_current_sources"] = True
            else:
                value[target] = True
            with self.subTest(field=target):
                def read(name):
                    return successor.canonical(value) if name == successor.PROFILE else self.physical[name]
                with self.assertRaises(ValueError):
                    successor.profile(read)

    def test_terminal_reader_mutation_and_retained_reader_late_mutation_are_rejected(self):
        counts = {}
        def read(name):
            counts[name] = counts.get(name, 0) + 1
            raw = self.physical[name]
            return raw + b"\n" if name == successor.SELF and counts[name] > 1 else raw
        with self.assertRaisesRegex(ValueError, "terminal readback"):
            successor.profile(read)
        current = dict(self.physical)
        retained = successor.retained_reader(current.__getitem__, self.selected)
        current[successor.CLASSIFIER] += b"\n"
        with self.assertRaisesRegex(ValueError, "current package source changed"):
            retained(successor.CLASSIFIER)

    def test_physical_capture_refuses_fake_callback_and_equal_bytes_inode_replacement(self):
        with tempfile.TemporaryDirectory(prefix="hia-typed-borrowed-capture-") as temporary:
            root = Path(temporary)
            source = root / "source.py"
            source.write_bytes(b"physical source\n")
            forged = custody.Capture(root, take=lambda path: b"retained source\n")
            with self.assertRaisesRegex(ValueError, "callback differs from physical bytes"):
                forged.read("source.py")
            actual = custody.Capture(root)
            actual.read("source.py")
            replacement = root / "replacement.py"
            replacement.write_bytes(source.read_bytes())
            replacement.replace(source)
            with self.assertRaisesRegex(ValueError, "terminal physical source differs"):
                actual.verify()


class TypedBorrowedPackageClassifierTests(unittest.TestCase):
    setUp = original.NativePackageCustodyTests.setUp
    git = original.NativePackageCustodyTests.git
    commit = original.NativePackageCustodyTests.commit
    capture = original.NativePackageCustodyTests.capture
    _builder_fixture = original.NativePackageCustodyTests._builder_fixture
    _verify_builder_fixture = original.NativePackageCustodyTests._verify_builder_fixture

    def add_sources(self, names=successor.DEVELOPMENT_ADDITIONS):
        for name in names:
            self.captured[name] = b"package custody fixture only; never native execution\n"
        self.captured["MANIFEST.in"] = b"".join(("include " + name + "\n").encode() for name in names)
        for name, raw in self.captured.items():
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            target.chmod(0o644)
        self.names = tuple(sorted(self.captured))
        self.commit()

    def test_exact_four_development_sources_have_real_git_custody_and_no_native_qualification(self):
        self.add_sources()
        report = deepcopy(self.report)
        value = self.capture()
        self.assertEqual(self.report, report)
        self.assertEqual(set(value["development_package_inputs"]), set(successor.DEVELOPMENT_ADDITIONS))
        self.assertEqual(set(value["native_inputs"]), set(self.sources))
        self.assertEqual(value["optional_target_package_inputs"], {})
        domains = ("native_inputs", "optional_target_package_inputs", "development_package_inputs",
                   "host_package_and_authoring_inputs")
        self.assertEqual(sum(len(value[key]) for key in domains), len(self.captured))
        self.assertEqual(set().union(*(value[key] for key in domains)), set(self.captured))
        for name, row in value["development_package_inputs"].items():
            self.assertEqual(self.git("cat-file", "blob", row["git_blob"]), self.captured[name])
        for key in ("development_package_is_native_qualified", "whole_native_delivery_qualified"):
            self.assertIs(value[key], False)

    def test_four_paths_require_exact_manifest_membership_and_native_builder_still_refuses(self):
        self.add_sources()
        fixture = self._builder_fixture()
        for name in successor.DEVELOPMENT_ADDITIONS:
            with self.subTest(path=name):
                line = ("include " + name + "\n").encode()
                for manifest in (self.captured["MANIFEST.in"].replace(line, b""),
                                 self.captured["MANIFEST.in"] + line):
                    with self.assertRaisesRegex(ValueError, "exact declared package member"):
                        self.capture(captured={**self.captured, "MANIFEST.in": manifest})
                with self.assertRaisesRegex(ValueError, "exact declared package member"):
                    self.capture(names=tuple(n for n in self.names if n != name))
                with self.assertRaisesRegex(ValueError, "package-only development source is outside"):
                    self._verify_builder_fixture(fixture, captured={name: self.captured[name]})

    def test_unknown_hia_and_assembly_cannot_enter_via_optional_package_names(self):
        names = ("examples/hia_bootstrap/selfhost_borrowed_unknown.hepta",
                 "tools/hia_selfhost_borrowed_unknown.S")
        self.add_sources(names)
        for name in names:
            with self.subTest(path=name):
                captured = {n: raw for n, raw in self.captured.items() if n not in names or n == name}
                with self.assertRaisesRegex(ValueError, "absent from native authority"):
                    self.capture(captured=captured, names=tuple(sorted(captured)))


if __name__ == "__main__":
    unittest.main()
