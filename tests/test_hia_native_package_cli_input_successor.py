"""Complete historical comparisons remain separate from current file custody."""
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_cli_assembly_source_history as assembly
from tools import hia_native_package_cli_history as reader
from tools import hia_native_package_cli_input_successor as successor
from tools import hia_native_package_source_history as history

ROOT = Path(__file__).resolve().parents[1]


class PackageCliInputSuccessorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_profile = reader.load_profile(ROOT)
        cls.selected = json.loads((ROOT / successor.PROFILE).read_bytes())
        cls.inputs = {name: (ROOT / name).read_bytes()
                      for name in cls.old_profile["current_input_sources"]}
        cls.support = {name: (ROOT / name).read_bytes() for name in (
            successor.SELF, successor.PROFILE, successor.TEST, successor.READER,
            successor.RETAINED_PROFILE, history.SELF)}

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-cli-input-successor-")
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)
        self.serial = 0

    def physical(self, contents):
        self.serial += 1
        root = self.folder / str(self.serial)
        for name, raw in contents.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)
        return root

    def comparison(self, root=None, support=None):
        root = self.physical(self.inputs) if root is None else root
        capture = reader._Capture(root)
        inputs = {name: capture.take(name) for name in self.inputs}
        result = successor.InputComparison(capture, inputs, self.old_profile,
                                           support_root=ROOT if support is None else support)
        return result, inputs

    def test_exact_two_predecessors_match_independent_existing_assembly_relations(self):
        value, inputs = self.comparison()
        prior_cli = assembly.predecessor(ROOT, "hepta/cli.py", inputs["hepta/cli.py"])
        prior_native, capture = assembly.native_bridge_predecessor(
            ROOT, inputs["hepta/hia_cli_native.py"])
        self.assertEqual(value.sources["hepta/cli.py"], prior_cli)
        self.assertEqual(value.sources["hepta/hia_cli_native.py"], prior_native)
        capture.verify()
        for name in successor.PATHS:
            relation = self.selected["source_relations"][name]
            self.assertEqual(history.rewrite(value.sources[name], relation), inputs[name])
            self.assertEqual(history.pin(value.sources[name]),
                             self.old_profile["current_input_sources"][name])
        self.assertEqual(set(self.selected["source_relations"]), set(successor.PATHS))
        value.verify()

    def test_complete_old_reader_replays_with_only_four_explicit_custody_call_sites(self):
        raw = (ROOT / successor.READER).read_bytes()
        previous = history.original_source(raw, self.selected["reader_relation"])
        self.assertEqual(history.pin(previous), successor.PREVIOUS_READER_PIN)
        self.assertEqual(successor.compose_reader(previous), raw)
        self.assertEqual(history.rewrite(previous, self.selected["reader_relation"]), raw)
        self.assertEqual(history.pin((ROOT / reader.PROFILE).read_bytes()), reader.PROFILE_PIN)
        self.assertEqual(history.pin((ROOT / history.SELF).read_bytes()), successor.ENGINE_PIN)

    def test_original_guard_materializes_actual_current_owners_and_retains_old_assertions(self):
        expected = dict(self.inputs)
        with reader.original_cli_guard_view(ROOT, install=False) as (_, record, view):
            projected = record["retained_input_comparison"]
            self.assertEqual(record["projected_source_paths"], [reader.SOURCE])
            self.assertEqual(projected["comparison_projected_paths"], list(successor.PATHS))
            for name in self.old_profile["owner_files"]:
                raw = reader.original_cli_source(expected[name], self.old_profile) if name == reader.SOURCE else expected[name]
                self.assertEqual((view / name).read_bytes(), raw)
                self.assertEqual(record["materialized_owner_sources"][name], history.pin(raw))
            self.assertEqual(record["physical_current_sources"],
                             {name: history.pin(raw) for name, raw in expected.items()})
            for flag in ("physical_capture_rewritten", "original_assertions_rewritten",
                         "native_authority_changed", "native_execution_claimed",
                         "whole_native_delivery_qualified"):
                self.assertIs(projected[flag], False)
        self.assertTrue(record["terminal_reread_identical"])
        self.assertEqual({name: (ROOT / name).read_bytes() for name in expected}, expected)

    def test_original_minimal_fixture_enters_view_before_late_source_mutation(self):
        # Original retained tests supply their complete 16-file fixture, not
        # the new implementation support. A positive entry prevents an early
        # missing-support refusal from masquerading as a late-tamper control.
        files = {**self.inputs, reader.SELF: (ROOT / reader.SELF).read_bytes(),
                 reader.PROFILE: (ROOT / reader.PROFILE).read_bytes()}
        root = self.physical(files)
        entered = False
        with self.assertRaises(ValueError):
            with reader.original_cli_guard_view(root, install=False):
                entered = True
                path = root / "hepta/cli.py"
                path.write_bytes(path.read_bytes() + b"\n")
        self.assertTrue(entered)

    def test_comparison_does_not_rewrite_real_capture_or_input_dictionary(self):
        value, inputs = self.comparison()
        self.assertEqual(inputs, self.inputs)
        for name, raw in inputs.items():
            self.assertEqual(value.current.files[value.current.root / name][0], raw)
            self.assertEqual((value.current.root / name).read_bytes(), raw)
            if name not in successor.PATHS:
                self.assertEqual(value.sources[name], raw)
        with self.assertRaises(TypeError):
            value.sources[successor.PATHS[0]] = b"forged"
        value.verify()

    def test_changed_current_or_historical_product_bytes_are_not_accepted(self):
        for name in successor.PATHS:
            prior = history.original_source(self.inputs[name], self.selected["source_relations"][name])
            for raw in (self.inputs[name] + b"\n", self.inputs[name][:-1], prior):
                root = self.physical({**self.inputs, name: raw})
                with self.subTest(name=name, length=len(raw)), self.assertRaises(ValueError):
                    self.comparison(root)

    def test_all_support_and_profile_bytes_are_bound_before_comparison(self):
        for name in self.support:
            support = self.physical(self.support)
            path = support / name
            path.write_bytes(path.read_bytes() + b"\n")
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.comparison(support=support)

    def test_each_relation_hunk_endpoint_and_forward_replay_remain_mandatory(self):
        for name in successor.PATHS:
            original = self.selected["source_relations"][name]
            for mutation in ("missing", "offset", "new-byte", "old-pin", "new-pin"):
                relation = deepcopy(original)
                if mutation == "missing":
                    relation["hunks"].pop()
                elif mutation == "offset":
                    relation["hunks"][0]["new_offset"] += 1
                elif mutation == "new-byte":
                    relation["hunks"][0]["new_hex"] += "00"
                else:
                    relation["original_source" if mutation == "old-pin" else "current_source"]["sha256"] = "0" * 64
                with self.subTest(name=name, mutation=mutation), self.assertRaises(ValueError):
                    history.original_source(self.inputs[name], relation)

    def test_late_product_and_support_bytes_modes_inodes_and_parents_are_bound(self):
        for domain in ("product", "support"):
            for mutation in ("bytes", "mode", "file", "parent", "hardlink", "symlink"):
                root = self.physical(self.inputs)
                support = self.physical(self.support)
                value, _ = self.comparison(root, support)
                path = root / "hepta/hia_cli_native.py" if domain == "product" else support / successor.PROFILE
                if mutation == "bytes":
                    path.write_bytes(path.read_bytes() + b"\n")
                elif mutation == "mode":
                    path.chmod(0o600)
                elif mutation == "file":
                    raw = path.read_bytes()
                    path.unlink()
                    path.write_bytes(raw)
                elif mutation == "parent":
                    old = path.parent.with_name(path.parent.name + "-retained")
                    path.parent.rename(old)
                    shutil.copytree(old, path.parent)
                elif mutation == "hardlink":
                    os.link(path, path.with_name(path.name + "-alias"))
                else:
                    old = path.with_name(path.name + "-retained")
                    path.rename(old)
                    path.symlink_to(old.name)
                with self.subTest(domain=domain, mutation=mutation), self.assertRaises(ValueError):
                    value.verify()

    def test_forged_read_callback_cannot_replace_actual_current_file_bytes(self):
        root = self.physical(self.inputs)
        capture = reader._Capture(root)
        inputs = {name: capture.take(name) for name in self.inputs}
        path = root / successor.PATHS[0]
        path.write_bytes(path.read_bytes() + b"\n")
        with patch.object(capture, "take", side_effect=lambda name: inputs[name]):
            with self.assertRaisesRegex(ValueError, "physical capture"):
                successor.InputComparison(capture, inputs, self.old_profile)

    def test_review_tampering_refuses_without_publishing_qualification(self):
        value, _ = self.comparison()
        value.review["whole_native_delivery_qualified"] = True
        with self.assertRaisesRegex(ValueError, "comparison record changed"):
            value.verify()


from tools.hia_native_package_cli_additional_successor import bind_retained_original_scope
bind_retained_original_scope(globals())


if __name__ == "__main__":
    unittest.main()
