"""Scope and failure controls for the explicit old service-method command."""
from pathlib import Path
import unittest

from tools import run_hia_service_profile_compatibility as runner


def successful_log(ids):
    return ("\n".join(name.rsplit(".", 1)[1] + " (" + name + ") ... ok" for name in ids)
            + "\n\nRan " + str(len(ids)) + " tests in 1.000s\n\nOK\n").encode()


class ServiceProfileCompatibilityTests(unittest.TestCase):
    def test_fixed_105_and_capture18_are_exact_distinct_scopes(self):
        selectors, ids = runner.selected_group("all")
        self.assertEqual(selectors, runner.SELECTORS)
        self.assertEqual(ids, tuple(sorted(set(ids))))
        self.assertEqual(len(ids), 105)
        capture, selected = runner.selected_group("capture")
        self.assertEqual(capture, runner.SELECTORS[:1])
        self.assertEqual(len(selected), 18)
        self.assertTrue(set(selected) < set(ids))
        with self.assertRaises(ValueError):
            runner.selected_group("current")

    def test_complete_report_requires_all_original_ids_and_exact_success_states(self):
        ids = runner.EXPECTED_IDS
        raw = successful_log(ids)
        self.assertEqual(runner.validate_result(0, raw), [(name, "ok") for name in ids])
        cases = (
            raw.replace(b" ... ok", b" ... skipped 'missing dependency'", 1),
            raw.replace(b" ... ok", b" ... expected failure", 1),
            raw.replace(b" ... ok", b" ... ERROR", 1),
            successful_log(ids[:-1]),
            successful_log((*ids[:-1], ids[0])),
            successful_log((*ids[:-1], "tests.other.Test.test_unrelated")),
            raw.replace(b"Ran 105 tests", b"Ran 104 tests"),
            raw.replace(b"\nOK\n", b"\nFAILED (errors=1)\n"),
        )
        for index, altered in enumerate(cases):
            with self.subTest(case=index), self.assertRaises(ValueError):
                runner.validate_result(0, altered)
        with self.assertRaises(ValueError):
            runner.validate_result(1, raw)

    def test_current_full_declared_source_and_executing_callers_are_in_custody(self):
        names = runner.names()
        self.assertEqual(tuple(sorted(set(names))), names)
        self.assertTrue(set(runner.SOURCE_FILES) <= set(names))
        self.assertIn(runner.contract.CONTRACT_PATH, names)
        self.assertIn(runner.SELF, names)
        self.assertIn(runner.GATE, names)
        self.assertTrue(set(runner.ORIGINAL_MODULE_PINS) <= set(names))
        raw = (runner.ROOT / runner.current_profile.AUTHORITY).read_bytes()
        native = runner.native_paths(raw)
        self.assertEqual(len(native), 1918)
        self.assertEqual(native, tuple(sorted(set(native))))
        self.assertTrue(set(native) <= set(names))
        self.assertTrue(set(runner.current_profile.ADDITIONS) <= set(native))
        for altered in (raw + b"\n", raw[:-1],
                        runner.current_profile.inverse_authority(raw)):
            with self.subTest(authority=runner.prior.pin(altered)), self.assertRaises(ValueError):
                runner.native_paths(altered)
        for name, expected in runner.ORIGINAL_MODULE_PINS.items():
            self.assertEqual(runner.prior.pin((runner.ROOT / name).read_bytes()), expected)

    def test_private_provider_retains_the_complete_original_body_and_globals(self):
        original = dict(vars(runner.provider))
        self.assertEqual(runner.prior.pin(Path(runner.provider.__file__).read_bytes()), runner.PROVIDER_PIN)
        held = runner.compatibility_root(runner.ROOT)
        # Entering and closing is exercised by the complete 105-method command,
        # not mocked here.  Construction itself must not rewrite the provider.
        self.assertEqual(vars(runner.provider), original)
        self.assertTrue(hasattr(held, "__enter__"))
        self.assertTrue(hasattr(held, "__exit__"))


if __name__ == "__main__":
    unittest.main()
