"""Direct current 1918 profile controls; old 1911 methods run separately."""
import ast
import json
from pathlib import Path
import unittest

from tools import hia_front_word_c2_extended_profile as current
from tools import hia_native_front_word_c2_extended_prepare as prepare

ROOT = Path(__file__).resolve().parents[1]


class ExtendedSourceProfileTests(unittest.TestCase):
    def test_complete_current_domain_preserves_every_old_path_and_exact_seven(self):
        raw = (ROOT / current.AUTHORITY).read_bytes()
        old = current.inverse_authority(raw)
        self.assertEqual(current.pin(raw), current.AUTHORITY_PIN)
        self.assertEqual(current.pin(old), current.PRIOR_AUTHORITY_PIN)
        self.assertEqual(len(json.loads(raw)["paths"]), 1918)
        self.assertEqual(len(json.loads(old)["paths"]), 1911)
        self.assertEqual(json.loads(raw)["paths"], sorted([*json.loads(old)["paths"], *current.ADDITIONS]))
        self.assertEqual(len(current.ADDITIONS), 7)
        self.assertEqual(len(set(current.ADDITIONS)), 7)
        self.assertEqual(current.compose_authority(old), raw)
        self.assertEqual(current.compose_authority(raw), raw)
        self.assertEqual(current.prior.compose_authority(old), old)
        with self.assertRaises(ValueError):
            current.prior.compose_authority(raw)

    def test_every_added_member_and_old_members_are_required_with_complete_canonical_bytes(self):
        raw = (ROOT / current.AUTHORITY).read_bytes()
        value = json.loads(raw)
        old = current.inverse_authority(raw)
        cases = [old, raw + b"\n", raw[:-1], bytearray(raw),
                 current.encoded(dict(value, unknown=True))]
        paths = value["paths"]
        for name in (*current.ADDITIONS, json.loads(old)["paths"][0], current.prior.SERVICE):
            cases.extend((
                current.encoded(dict(value, paths=[p for p in paths if p != name])),
                current.encoded(dict(value, paths=sorted([*paths, name]))),
                current.encoded(dict(value, paths=[p + ".other" if p == name else p for p in paths])),
            ))
        cases.extend((current.encoded(dict(value, paths=list(reversed(paths)))),
                      current.encoded(dict(value, paths=[7, *paths[1:]])),
                      current.encoded(dict(value, paths=sorted([*paths, "unreviewed.hepta"])))))
        for index, changed in enumerate(cases):
            with self.subTest(case=index), self.assertRaises(ValueError):
                current.inverse_authority(changed)
            if changed != old:
                with self.subTest(compose_case=index), self.assertRaises(ValueError):
                    current.compose_authority(changed)

    def test_both_retained_author_layers_and_real_preparation_bindings_are_private(self):
        before = dict(vars(current.prior))
        lower_before = dict(vars(current.prior.prior))
        fn = current.retained_function(current.prior, "generate", current.PRIOR_PROFILE_PIN,
            {"compose_authority": current.compose_authority, "PROFILE": current.PROFILE})
        self.assertEqual(vars(current.prior), before)
        self.assertEqual(vars(current.prior.prior), lower_before)
        self.assertIsNot(fn.__globals__, vars(current.prior))
        self.assertEqual({key for key in before if fn.__globals__[key] is not before[key]},
                         {"generate", "compose_authority", "PROFILE"})
        self.assertIs(fn.__globals__["prior"], current.prior.prior)
        service_before = dict(vars(prepare.prior))
        lower_prepare_before = dict(vars(prepare.prior.prior))
        selected = prepare.preparation_function()
        self.assertEqual(vars(prepare.prior), service_before)
        self.assertEqual(vars(prepare.prior.prior), lower_prepare_before)
        self.assertIn(current.PROFILE, str(selected.__code__.co_consts))
        self.assertIn("tools.hia_front_word_c2_extended_profile", selected.__code__.co_names)
        for label in ("source-qualification-phases", "source-qualification-phases-check",
                      "source-builder-bindings", "source-builder-bindings-check",
                      "source-builder-binding-controls"):
            self.assertIn(label, selected.__code__.co_consts)

    def test_full_constant_inverse_rejects_wrong_count_and_overlapping_successor(self):
        original = ast.parse("value = 1911\nother = 1911\n")
        before = ast.dump(original)
        changed = current.replace_constants(original, ((1911, 1918, 2),))
        self.assertEqual(ast.dump(original), before)
        self.assertEqual(ast.dump(changed), ast.dump(ast.parse("value = 1918\nother = 1918\n")))
        with self.assertRaises(ValueError):
            current.replace_constants(original, ((1911, 1918, 1),))
        with self.assertRaises(ValueError):
            current.replace_constants(ast.parse("value = 1911\nother = 1918\n"), ((1911, 1918, 1),))


if __name__ == "__main__":
    unittest.main()
