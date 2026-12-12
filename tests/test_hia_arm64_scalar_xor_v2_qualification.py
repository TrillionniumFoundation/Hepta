"""Source-only inventory and unchanged-budget controls for v2 qualifiers."""
import ast
import contextlib
from hashlib import sha256
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_arm64_scalar_xor_v2_fixtures as fixture
from tools import qualify_hia_macos_arm64_scalar as old_mac
from tools import qualify_hia_android_arm64_scalar as old_android
from tools import qualify_hia_macos_arm64_scalar_xor_v2 as new_mac
from tools import qualify_hia_android_arm64_scalar_xor_v2 as new_android

ROOT = Path(__file__).resolve().parents[1]


def tree(module):
    return ast.parse(Path(module.__file__).read_text())


def function(module, name):
    matches = [node for node in ast.walk(tree(module))
               if isinstance(node, ast.FunctionDef) and node.name == name]
    if len(matches) != 1:
        raise AssertionError("one exact function required: " + name)
    return matches[0]


class Arm64ScalarXorV2QualificationSourceTests(unittest.TestCase):
    def test_fixed_legacy_prefix_and_exact_new_256_input_denominator(self):
        workload = fixture.fixtures()
        self.assertEqual(workload[:11], old_mac.fixtures())
        self.assertEqual(len(workload), 12)
        self.assertEqual(sum(len(row["cases"]) for row in workload), 1124)
        new = workload[11]
        self.assertEqual((new["name"], new["type"], new["domain"]),
                         ("hia_audit_transform", "u8", "all-u8-xor-v2"))
        self.assertEqual(new["cases"], [
            {"arguments": [value], "expected": ((value ^ 90) + 17) & 255}
            for value in range(256)])
        all_files = fixture.fixture_files()
        old_files = old_mac.fixture_files()
        self.assertEqual({name: all_files[name] for name in old_files}, old_files)
        self.assertEqual(len(all_files), 24)
        self.assertEqual(all_files[fixture.FRESH_NAME + ".core.json"], fixture.fresh_core_bytes())
        self.assertEqual(sha256(fixture.fresh_core_bytes()).hexdigest(), fixture.FRESH_CORE_SHA256)
        scope = fixture.qualification_scope()
        self.assertEqual((scope["legacy"]["cases"], scope["xor"]["cases"]), (868, 256))
        self.assertFalse(scope["new_platform_execution_implied_by_historical_evidence"])

    def test_fresh_core_identity_rejects_even_semantically_irrelevant_newline(self):
        original = fixture.fresh_core_bytes()
        with tempfile.TemporaryDirectory(prefix="xor-fixture-identity-") as temporary:
            root = Path(temporary)
            path = root / fixture.FRESH_CORE_PATH
            path.parent.mkdir(parents=True)
            path.write_bytes(original + b"\n")
            with patch.object(fixture, "ROOT", root), self.assertRaises(ValueError):
                fixture.fresh_core_bytes()

    def test_prepare_only_cli_has_exact_24_files_and_no_target_execution(self):
        with tempfile.TemporaryDirectory(prefix="xor-qualifier-prepare-") as temporary:
            output = Path(temporary) / "fixtures"
            self.assertEqual(new_mac.main(["--prepare-fixtures", str(output)]), 0)
            self.assertEqual({path.name: path.read_bytes() for path in output.iterdir()},
                             fixture.fixture_files())
            refused = Path(temporary) / "refused"
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                new_mac.main(["--prepare-fixtures", str(refused), "--mode", old_mac.MODES[1]])
            self.assertFalse(refused.exists())

    def test_new_observers_only_add_or_replace_the_explicit_denominator(self):
        original = (ROOT / "tools/macos_arm64_scalar_observer.c").read_text()
        revised = (ROOT / "tools/macos_arm64_scalar_xor_v2_observer.c").read_text()
        added = ('_Static_assert(sizeof(targets)/sizeof(targets[0]) == 12\n'
                 '               && sizeof(cases)/sizeof(cases[0]) == 1124, "frozen finite XOR v2 workload");\n')
        self.assertEqual(original.count('#include "fixture.inc"\n'), 1)
        self.assertEqual(revised, original.replace('#include "fixture.inc"\n',
                                                   '#include "fixture.inc"\n' + added))
        original = (ROOT / "tools/android_arm64_scalar_observer.c").read_text()
        revised = (ROOT / "tools/android_arm64_scalar_xor_v2_observer.c").read_text()
        before = '_Static_assert(COUNT(targets) == 11 && COUNT(cases) == 868, "frozen finite workload");'
        after = '_Static_assert(COUNT(targets) == 12 && COUNT(cases) == 1124, "frozen finite workload");'
        self.assertEqual(original.count(before), 1)
        self.assertEqual(revised, original.replace(before, after))

    def test_original_capture_cleanup_and_deadline_controls_are_preserved(self):
        for previous, current in ((old_mac, new_mac), (old_android, new_android)):
            for name in ("save", "capture"):
                self.assertEqual(ast.dump(function(previous, name)), ast.dump(function(current, name)))
            def captures(module):
                return [ast.dump(node) for node in ast.walk(function(module, "main"))
                        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                        and node.func.id == "capture"]
            self.assertEqual(captures(previous), captures(current))
        for name in ("remaining", "device_binding", "device_artifact"):
            self.assertEqual(ast.dump(function(old_android, name)),
                             ast.dump(function(new_android, name)))
        def final_body(module):
            blocks = [node for node in function(module, "main").body if isinstance(node, ast.Try)]
            self.assertEqual(len(blocks), 1)
            return ast.dump(ast.Module(body=blocks[0].finalbody, type_ignores=[]))
        self.assertEqual(final_body(old_android), final_body(new_android))
        self.assertEqual((new_android.WHOLE_SECONDS, new_android.CLEANUP_RESERVE_SECONDS), (240, 45))
        module = tree(new_android)
        clock = next(node for node in module.body if isinstance(node, ast.Assign)
                     and any(isinstance(target, ast.Name) and target.id == "MODULE_STARTED"
                             for target in node.targets))
        helper = next(node for node in module.body if isinstance(node, ast.ImportFrom)
                      and node.module == "tools.hia_arm64_scalar_xor_v2_fixtures")
        self.assertLess(clock.lineno, helper.lineno)
        self.assertEqual(new_mac.MODES, ("macos-arm64-scalar-xor-v2-object-hosted",))
        for relative, expected in LEGACY_FILE_SHA256.items():
            self.assertEqual(sha256((ROOT / relative).read_bytes()).hexdigest(), expected)

    def test_every_new_nonpackage_input_is_in_the_frozen_source_closure(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        expected = {
            ".github/workflows/hia-core.yml",
            "docs/HIA_PORTABLE_SCALAR_XOR_V2.md",
            "tests/test_hia_arm64_scalar_xor_v2.py",
            "tests/test_hia_arm64_scalar_xor_v2_qualification.py",
            "tools/hia_arm64_scalar_xor_v2_fixtures.py",
            "tools/qualify_hia_macos_arm64_scalar_xor_v2.py",
            "tools/qualify_hia_android_arm64_scalar_xor_v2.py",
            "tools/macos_arm64_scalar_xor_v2_observer.c",
            "tools/android_arm64_scalar_xor_v2_observer.c",
            "examples/hia_portable_scalar_xor_v2/fresh_agent.core.hepta",
            "examples/hia_portable_scalar_xor_v2/provenance.json",
            "examples/hia_portable_scalar_xor_v2/android_v1_objects.json",
            "examples/hia_portable_scalar_xor_v2/macos_v1_objects.json",
        }
        self.assertTrue(expected <= set(SOURCE_FILES))
        workflow = (ROOT / ".github/workflows/hia-core.yml").read_text()
        self.assertIn("python -B tools/run_hia_unittest_gate.py "
                      "tests.test_hia_arm64_scalar_xor_v2_qualification\n", workflow)


LEGACY_FILE_SHA256 = {
    "tests/test_hia_android_arm64_scalar.py": "39852b6a5aae563a0a31ff6f2e8a07f5b225f2e54c2724b08d15d710acf4dcf1",
    "tests/test_hia_arm64_scalar.py": "ced52cbd8ffb39db159f87e6e3c06b6ccb787789b64dac2824509e42ccd4502b",
    "tools/android_arm64_scalar_link.ld": "2ffc67e742725b167384334e5670ce534ef948eaff327da57145df9eaf5e0fa8",
    "tools/android_arm64_scalar_observer.S": "2a449cd7c0f10fa6ae6f232feee20eb9b2731adcadc33fec16c7f3997643eb2f",
    "tools/android_arm64_scalar_observer.c": "f46a76065c632ba6e6aeedf91b188a4e919db687d67c70841b4952c924d71b08",
    "tools/macos_arm64_scalar_observer.S": "5f1b9b777c5821d80205b826f1dc84eebd2b55c7a4a4ee82b6ad02525bf4f6f0",
    "tools/macos_arm64_scalar_observer.c": "af05550d9f373322b668ca410124fcecf5ef3ae0965a71ceee54fe22b51705e3",
    "tools/qualify_hia_android_arm64_scalar.py": "a965570b12710b2abc0354db1419eb6976047a3a00fd4c3d0b7d02e31d0699e5",
    "tools/qualify_hia_macos_arm64_scalar.py": "44035426b0179efa0c859db61a56534dfb6ad7500b9f1ff995adbe42e6090810"
}


if __name__ == "__main__":
    unittest.main()
