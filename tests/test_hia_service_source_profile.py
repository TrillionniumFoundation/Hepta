"""Retained original C2 controls and strict physical service-authority controls."""
import ast
import json
from pathlib import Path
import unittest

from tools import hia_front_word_c2_service_profile as current
from tools import hia_native_front_word_c2_service_prepare as prepare
from tools import hia_native_front_word_c2_prepare as prior_prepare
from tests.hia_service_source_retained_scope import scope

ROOT = Path(__file__).resolve().parents[1]
_retained = scope("profile")
C2SourceHistoryTests = _retained["C2SourceHistoryTests"]
RetainedFrontendProfileTests = _retained["RetainedFrontendProfileTests"]
CombinedFrontendWordC2ProfileTests = _retained["CombinedFrontendWordC2ProfileTests"]


class ServiceSourceProfileTests(unittest.TestCase):
    def test_complete_1911_authority_has_one_entry_and_exact_1910_inverse(self):
        raw = (ROOT / current.AUTHORITY).read_bytes()
        parent = current.inverse_authority(raw)
        self.assertEqual(current.pin(raw), current.AUTHORITY_PIN)
        self.assertEqual(current.pin(parent), current.PRIOR_AUTHORITY_PIN)
        self.assertEqual(current.compose_authority(parent), raw)
        self.assertEqual(current.compose_authority(raw), raw)
        self.assertEqual(json.loads(raw)["paths"], sorted([*json.loads(parent)["paths"], current.SERVICE]))
        self.assertEqual(current.prior.compose_authority(parent), parent)
        with self.assertRaises(ValueError):
            current.prior.compose_authority(raw)

    def test_missing_extra_relabelled_duplicate_and_noncanonical_paths_are_refused(self):
        raw = (ROOT / current.AUTHORITY).read_bytes()
        value = json.loads(raw)
        cases = [current.inverse_authority(raw), raw + b"\n", raw[:-1], bytearray(raw)]
        for path in (current.SERVICE, value["paths"][0], current.prior.EXTRA_SOURCES[0]):
            cases.append(current.encoded(dict(value, paths=[p for p in value["paths"] if p != path])))
        for paths in ([*value["paths"], "examples/hia_bootstrap/unreviewed.hepta"],
                      [*value["paths"], current.SERVICE], list(reversed(value["paths"])),
                      [p + ".replacement" if p == current.SERVICE else p for p in value["paths"]]):
            cases.append(current.encoded(dict(value, paths=paths)))
        for index, changed in enumerate(cases):
            with self.subTest(case=index), self.assertRaises(ValueError):
                current.inverse_authority(changed)

    def test_complete_original_author_globals_and_functions_are_not_modified(self):
        before = dict(vars(current.prior))
        function = current.retained_function(current.prior, "generate", current.PRIOR_PROFILE_PIN,
                                              {"compose_authority": current.compose_authority,
                                               "PROFILE": current.PROFILE})
        self.assertEqual(vars(current.prior), before)
        self.assertIsNot(function.__globals__, vars(current.prior))
        self.assertEqual({key for key in before if function.__globals__[key] is not before[key]},
                         {"generate", "compose_authority", "PROFILE"})
        self.assertIs(function.__globals__["graph"], current.prior.graph)
        old_globals = dict(vars(prior_prepare))
        fn = prepare.preparation_function()
        self.assertEqual(vars(prior_prepare), old_globals)
        self.assertIn(current.PROFILE, str(fn.__code__.co_consts))
        self.assertIn("tools.hia_front_word_c2_service_profile", fn.__code__.co_names)
        self.assertIn("source-qualification-phases", fn.__code__.co_consts)
        self.assertIn("source-qualification-phases-check", fn.__code__.co_consts)
        self.assertIn("source-builder-bindings", fn.__code__.co_consts)
        self.assertIn("source-builder-bindings-check", fn.__code__.co_consts)
        self.assertIn("source-builder-binding-controls", fn.__code__.co_consts)

    def test_private_selections_require_complete_inventory_and_inverse(self):
        tree = ast.parse("value = 1910\nother = 1910\n")
        changed = current.replace_constants(tree, ((1910, 1911, 2),))
        self.assertEqual(ast.dump(tree), ast.dump(ast.parse("value = 1910\nother = 1910\n")))
        self.assertEqual(ast.dump(changed), ast.dump(ast.parse("value = 1911\nother = 1911\n")))
        with self.assertRaises(ValueError):
            current.replace_constants(tree, ((1910, 1911, 1),))
        with self.assertRaises(ValueError):
            current.replace_constants(ast.parse("value = 1910\nother = 1911\n"), ((1910, 1911, 1),))


if __name__ == "__main__":
    unittest.main()
