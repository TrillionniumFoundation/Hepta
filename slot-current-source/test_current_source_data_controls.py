"""Pure source/data controls for current Slot predecessor relations.

No Slot execution, native executable, Worker, wheel, or installed artifact is run.
The unchanged original four Source methods are validated separately.
"""
from pathlib import Path
from contextlib import contextmanager
from copy import deepcopy
from unittest import mock
import hashlib
import json
import shutil
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parent
ROOT = BASE / "after-source"
BEFORE = BASE / "before-source"
sys.path.insert(0, str(ROOT))
from tests import hia_slot_worker_terminal as producer
from tools import read_hia_slot_worker_terminal as reader
from tools.read_hia_slot_mechanical_installed import Captures
from tests import hia_installed_distribution_history as installed
from tests import hia_component_authoring_history as component
from tests import hia_slot_terminal_source_fixture as retained

RELATIONS = json.loads((BASE / "current-relations.json").read_bytes())
BASELINE = producer.SourceAuthority(ROOT)
SOURCE_NAMES = tuple(sorted(BASELINE.originals))
CAPTURED_NAMES = tuple(sorted(BASELINE.captured))
BASELINE.finish()


@contextmanager
def copied_source():
    with tempfile.TemporaryDirectory(prefix="slot-current-source-negative-") as d:
        target = Path(d) / "source"
        shutil.copytree(ROOT, target)
        yield target


def independent(root):
    captures = Captures()
    result = reader.admit_source_authority(captures, root)
    captures.stable()
    return result


class SlotCurrentSourceDataControls(unittest.TestCase):
    def test_00_complete_two_middle_endpoints_and_all_eight_originals(self):
        self.assertEqual(len(SOURCE_NAMES), 8)
        self.assertEqual(len(CAPTURED_NAMES), 14)
        self.assertEqual(producer.CURRENT_RELATIONS_JSON, reader.CURRENT_RELATIONS_JSON)
        self.assertEqual(producer.CURRENT_RELATIONS_JSON, (BASE / "current-relations.json").read_bytes())
        authority = producer.SourceAuthority(ROOT)
        self.assertEqual(authority.summary(), independent(ROOT))
        for name, relation in RELATIONS["files"].items():
            with self.subTest(name=name):
                current = (ROOT / name).read_bytes()
                original = (BASE / "terminal-current" / name).read_bytes()
                self.assertEqual(producer.inverse(current, relation), original)
                self.assertEqual(reader.original_source(current, relation), original)
                self.assertEqual(producer.pin(original),
                    authority.value["source_successors"][name]["current"])
        for name in SOURCE_NAMES:
            with self.subTest(original=name):
                original = (BASE / "current-source-after/recovered-originals" / name).read_bytes()
                self.assertEqual(authority.originals[name], original)
                self.assertEqual(producer.pin(original),
                    authority.value["source_successors"][name]["original"])
                self.assertEqual(authority.summary()["current_sources"][name],
                    producer.pin((ROOT / name).read_bytes()))
        authority.finish()

    def test_01_every_captured_source_and_fixture_rejects_unknown_bytes(self):
        with copied_source() as root:
            for name in CAPTURED_NAMES:
                path = root / name
                original = path.read_bytes()
                try:
                    path.write_bytes(original + b"\n")
                    for label, admit in (("producer", producer.SourceAuthority),
                                         ("reader", independent)):
                        with self.subTest(name=name, reader=label):
                            with self.assertRaises(ValueError):
                                admit(root)
                finally:
                    path.write_bytes(original)
            self.assertEqual(producer.SourceAuthority(root).summary(), independent(root))

    def test_02_selected_root_history_is_captured_and_not_global_fallback(self):
        with copied_source() as root:
            absent = root / "nonexistent-global-root"
            with mock.patch.object(installed, "ROOT", absent), mock.patch.object(component, "ROOT", absent):
                authority = producer.SourceAuthority(root)
                self.assertEqual(authority.summary(), independent(root))
                self.assertIn(installed.FIXTURE, authority.captured)
                self.assertIn(component.FIXTURE, authority.captured)
                authority.finish()
            for name in (installed.FIXTURE, component.FIXTURE):
                path = root / name
                original = path.read_bytes()
                try:
                    path.write_bytes(original + b" ")
                    for label, admit in (("producer", producer.SourceAuthority),
                                         ("reader", independent)):
                        with self.subTest(history=name, reader=label):
                            with self.assertRaises(ValueError):
                                admit(root)
                finally:
                    path.write_bytes(original)

    def test_03_every_captured_input_is_rechecked_after_admission(self):
        with copied_source() as root:
            for name in CAPTURED_NAMES:
                authority = producer.SourceAuthority(root)
                captures = Captures()
                self.assertEqual(authority.summary(), reader.admit_source_authority(captures, root))
                path = root / name
                original = path.read_bytes()
                try:
                    path.write_bytes(original + b"\n")
                    with self.subTest(name=name, reader="producer"):
                        with self.assertRaises(ValueError):
                            authority.finish()
                    with self.subTest(name=name, reader="reader"):
                        with self.assertRaises(ValueError):
                            captures.stable()
                finally:
                    path.write_bytes(original)

    def test_04_relation_bytes_are_fixed_and_inverse_implementations_are_independent(self):
        for owner, admit in ((producer, producer.SourceAuthority), (reader, independent)):
            original = owner.CURRENT_RELATIONS_JSON
            for bad in (original + b"\n", original.decode(), bytearray(original)):
                with self.subTest(owner=owner.__name__, type=type(bad).__name__):
                    with mock.patch.object(owner, "CURRENT_RELATIONS_JSON", bad):
                        with self.assertRaises(ValueError):
                            admit(ROOT)
        with mock.patch.object(producer, "inverse", side_effect=AssertionError("producer inverse consulted")):
            self.assertEqual(BASELINE.summary(), independent(ROOT))
        with mock.patch.object(reader, "original_source", side_effect=AssertionError("reader inverse consulted")):
            actual = producer.SourceAuthority(ROOT)
            self.assertEqual(BASELINE.summary(), actual.summary())
            actual.finish()

    def test_05_both_original_inverse_algorithms_reject_bad_typed_relations(self):
        for name, valid in RELATIONS["files"].items():
            current = (ROOT / name).read_bytes()
            bad_specs = {}
            for label, key, value in (
                ("bool-offset", "offset", True),
                ("negative-offset", "offset", -1),
                ("string-offset", "offset", "0"),
                ("past-end-offset", "offset", len(current) + 1),
                ("bytes-before", "before", b"x"),
                ("bytes-after", "after", b"x"),
                ("wrong-before", "before", "UNDECLARED_PREDECESSOR"),
                ("wrong-after", "after", "UNDECLARED_SUCCESSOR"),
            ):
                bad = deepcopy(valid)
                bad["splices"][0][key] = value
                bad_specs[label] = bad
            bad = deepcopy(valid)
            bad["splices"][0]["extra"] = 0
            bad_specs["extra-field"] = bad
            bad = deepcopy(valid)
            bad["splices"][0]["after"] = bad["splices"][0]["before"]
            bad_specs["empty-change"] = bad
            bad = deepcopy(valid)
            bad["splices"] = list(reversed(bad["splices"]))
            bad_specs["reverse-order"] = bad
            bad = deepcopy(valid)
            bad["splices"].insert(1, deepcopy(bad["splices"][0]))
            bad_specs["overlap"] = bad
            for end in ("current", "original"):
                for field, value in (("bytes", -1), ("sha256", "0" * 64)):
                    bad = deepcopy(valid)
                    bad[end][field] = value
                    bad_specs[end + "-" + field] = bad
            for label, bad in bad_specs.items():
                for inverse in (producer.inverse, reader.original_source):
                    with self.subTest(name=name, case=label, inverse=inverse.__module__):
                        with self.assertRaises(ValueError):
                            inverse(current, bad)

    def test_06_original_sources_methods_old_fixtures_and_scope_are_unchanged(self):
        old = {p.relative_to(BEFORE).as_posix(): p.read_bytes()
               for p in BEFORE.rglob("*") if p.is_file()}
        new = {p.relative_to(ROOT).as_posix(): p.read_bytes()
               for p in ROOT.rglob("*") if p.is_file()}
        changed = {name for name in set(old) | set(new) if old.get(name) != new.get(name)}
        self.assertEqual(changed, {
            "tests/hia_slot_worker_terminal.py",
            "tools/read_hia_slot_worker_terminal.py",
            "tests/hia_slot_terminal_source_fixture.py",
            "tests/fixtures/hia_slot_terminal_source_fixture_v2.json",
        })
        for name in SOURCE_NAMES:
            self.assertEqual(old[name], new[name], name)
        for name in ("tests/test_hia_slot_worker_terminal.py",
                     "tests/fixtures/hia_slot_terminal_source_fixture_v1.json",
                     "tests/fixtures/slot_worker_terminal_v2.json",
                     installed.FIXTURE, component.FIXTURE):
            self.assertEqual(old[name], new[name], name)
        for owner, fn in ((producer, "inverse"), (reader, "original_source")):
            import ast
            relative = "tests/hia_slot_worker_terminal.py" if owner is producer else "tools/read_hia_slot_worker_terminal.py"
            segments = []
            for text in (old[relative].decode(), new[relative].decode()):
                node, = [n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == fn]
                segments.append(ast.get_source_segment(text, node))
            self.assertEqual(*segments)
        self.assertIs(BASELINE.summary()["legacy_pass_transferred"], False)
        self.assertIs(BASELINE.summary()["original_Native6_replaced"], False)

    def test_07_retained_controls_bind_both_executing_source_readers(self):
        fixture = retained.SlotTerminalFixture(ROOT)
        fixture.close()
        for owner, path in (
            (producer, "tests/hia_slot_worker_terminal.py"),
            (reader, "tools/read_hia_slot_worker_terminal.py"),
        ):
            with self.subTest(module=owner.__name__):
                with mock.patch.object(owner, "__file__", str(BEFORE / path)):
                    with self.assertRaisesRegex(ValueError, "executed reader differs"):
                        retained.SlotTerminalFixture(ROOT)


if __name__ == "__main__":
    unittest.main(verbosity=2)
