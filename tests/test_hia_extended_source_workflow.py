"""Current1918 workflow/parser/report/budget controls, with full old inverses."""
import ast
from pathlib import Path
import re
import shlex
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_front_word_c2_extended_profile as current
from tools import hia_native_front_word_c2_extended_prepare as prepare
from tools import hia_extended_source_history as history
from tools import run_hia_service_profile_compatibility as compatibility

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ".github/workflows/hia-native-source-derivation.yml"
DECLARED = ('tools/hia_front_word_c2_extended_profile.py',
 'tools/hia_native_front_word_c2_extended_prepare.py',
 'tools/capture_hia_front_word_c2_extended_source_manifest.py',
 'tools/capture_hia_native_extended_preparation_products.py',
 'tools/run_hia_service_profile_compatibility.py',
 'tools/hia_extended_source_history.py',
 'tests/test_hia_extended_source_profile.py',
 'tests/test_hia_extended_source_capture.py',
 'tests/test_hia_extended_source_workflow.py',
 'tests/test_hia_extended_preparation_products.py',
 'tests/test_hia_service_profile_compatibility.py',
 'tests/fixtures/hia_extended_source_profile_v1.json')


def preparation_ast():
    selected = []
    original = prepare.prior.source_builder_preparation
    def observe(node):
        result = original(node)
        selected.append(result)
        return result
    with patch.object(prepare.prior, "source_builder_preparation", observe):
        prepare.preparation_function()
    if len(selected) != 1:
        raise ValueError("actual extended preparation main inventory differs")
    return selected[0]


class ExtendedSourceWorkflowTests(unittest.TestCase):
    def test_real_extended_parser_workflow_argument_and_report_assertion_agree(self):
        main = preparation_ast()
        arguments = [node for node in ast.walk(main) if isinstance(node, ast.Call)
                     and isinstance(node.func, ast.Attribute) and node.func.attr == "add_argument"
                     and node.args and isinstance(node.args[0], ast.Constant)
                     and node.args[0].value == "--frontend-vm-profile"]
        self.assertEqual(len(arguments), 1)
        choices = [node.value for node in arguments[0].keywords if node.arg == "choices"]
        self.assertEqual(len(choices), 1)
        allowed = ast.literal_eval(choices[0])
        self.assertEqual(allowed, (current.PROFILE,))
        reports = [node.value for node in ast.walk(main) if isinstance(node, ast.Assign)
                   and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                   and node.targets[0].id == "report"]
        self.assertEqual(len(reports), 1)
        fields = [value for key, value in zip(reports[0].keys, reports[0].values)
                  if isinstance(key, ast.Constant) and key.value == "frontend_vm_profile"]
        self.assertEqual(len(fields), 1)
        self.assertEqual(ast.dump(fields[0], include_attributes=False),
            ast.dump(ast.parse("args.frontend_vm_profile", mode="eval").body, include_attributes=False))

        def validate(raw):
            lines = raw.decode().splitlines()
            starts = [i for i, line in enumerate(lines) if line.strip().startswith(
                "python -I -B tools/hia_native_front_word_c2_extended_prepare.py ")]
            if len(starts) != 1:
                raise ValueError("actual extended workflow command inventory differs")
            index = starts[0]
            command = []
            while lines[index].rstrip().endswith("\\"):
                command.append(lines[index].strip()[:-1])
                index += 1
            command.append(lines[index].strip())
            argv = shlex.split(" ".join(command))
            if argv.count("--frontend-vm-profile") != 1:
                raise ValueError("extended workflow profile argument inventory differs")
            argument = argv[argv.index("--frontend-vm-profile") + 1]
            if argument not in allowed:
                raise ValueError("actual extended parser refuses workflow profile")
            report = {"frontend_vm_profile": eval(compile(ast.Expression(fields[0]),
                "<actual-extended-report-field>", "eval"),
                {"args": SimpleNamespace(frontend_vm_profile=argument)})}
            checks = [line.strip() for line in lines if line.strip().startswith("assert prep['frontend_vm_profile']")]
            if len(checks) != 1:
                raise ValueError("actual workflow report assertion inventory differs")
            exec(compile(ast.parse(checks[0]), "<actual-extended-workflow-assertion>", "exec"), {"prep": report})
            return report["frontend_vm_profile"]

        raw = (ROOT / NATIVE).read_bytes()
        self.assertEqual(validate(raw), current.PROFILE)
        cli = b"--frontend-vm-profile " + current.PROFILE.encode()
        assertion = b"prep['frontend_vm_profile'] == '" + current.PROFILE.encode() + b"'"
        old = current.prior.PROFILE.encode()
        for changed in (raw.replace(cli, b"--frontend-vm-profile " + old, 1),
                        raw.replace(assertion, b"prep['frontend_vm_profile'] == '" + old + b"'", 1),
                        raw.replace(current.PROFILE.encode(), old)):
            with self.assertRaises((ValueError, AssertionError)):
                validate(changed)

    def test_all_original_native_author_calls_and_controls_remain_in_actual_main(self):
        main = preparation_ast()
        calls = [node for node in ast.walk(main) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == "module"
                 and len(node.args) >= 3 and isinstance(node.args[0], ast.Constant)]
        expected = {
            "source-builder-bindings": ("tools.hia_native_generation_catalog_binding", '["--root", str(source), "--write"]'),
            "source-builder-bindings-check": ("tools.hia_native_generation_catalog_binding", '["--root", str(source)]'),
            "source-builder-binding-controls": ("unittest", '["-v", "tests.test_hia_native_generation_catalog_binding", "tests.test_hia_generation_identity_catalog_author", "tests.test_hia_scalar_reference_sealing"]'),
        }
        for label, (module, argv) in expected.items():
            matches = [node for node in calls if node.args[0].value == label]
            self.assertEqual(len(matches), 1)
            self.assertEqual(ast.literal_eval(matches[0].args[1]), module)
            self.assertEqual(ast.dump(matches[0].args[2], include_attributes=False),
                             ast.dump(ast.parse(argv, mode="eval").body, include_attributes=False))
        self.assertEqual(prepare.prior.source_builder_preparation.__module__,
                         "tools.hia_native_front_word_c2_service_prepare")

    def test_complete_workflow_relations_preserve_all_old_limits_and_stage_names(self):
        for name, endpoints in history.IDENTITIES.items():
            raw = (ROOT / name).read_bytes()
            old = history.workflow_predecessor(name, raw)
            self.assertEqual(history.complete._identity(raw), endpoints["current"])
            self.assertEqual(history.complete._identity(old), endpoints["prior"])
            self.assertEqual(re.findall(rb"timeout-minutes: [0-9]+", raw), re.findall(rb"timeout-minutes: [0-9]+", old))
            self.assertEqual(re.findall(rb"timeout --signal=TERM --kill-after=3s [0-9]+s", raw),
                             re.findall(rb"timeout --signal=TERM --kill-after=3s [0-9]+s", old))
            self.assertEqual([line for line in raw.splitlines() if line.startswith(b"      - name:")],
                             [line for line in old.splitlines() if line.startswith(b"      - name:")])
            for marker in (b"--qualification-seconds 180", b"trace=execve,execveat", b"--kill-after=3s"):
                self.assertEqual(raw.count(marker), old.count(marker))
            with self.assertRaises(ValueError):
                history.workflow_predecessor(name, old)

    def test_wrong_current_domain_budget_or_omitted_control_cannot_match_workflow(self):
        raw = (ROOT / NATIVE).read_bytes()
        for old, new in ((b"timeout-minutes: 20", b"timeout-minutes: 21"),
                         (b"--kill-after=3s 120s", b"--kill-after=3s 121s"),
                         (b"prep['source_count'] == 1918", b"prep['source_count'] == 1911"),
                         (current.AUTHORITY_PROFILE.encode(), current.prior.AUTHORITY_PROFILE.encode()),
                         (b"run_hia_service_profile_compatibility.py", b"omitted.py"),
                         (b"tests.test_hia_extended_source_capture", b""),
                         (b"tests.test_hia_extended_preparation_products", b""),
                         (b"len(seeds['sources']) == 16", b"len(seeds['sources']) == 14"),
                         (b"len(seeds['invocations']) == 61", b"len(seeds['invocations']) == 53"),
                         (b"prep['phase_count'] == 60", b"prep['phase_count'] == 59"),
                         (b"prep['qualification_nodes'] == 479890", b"prep['qualification_nodes'] == 1"),
                         (b"jsonschema==4.26.0", b"jsonschema==4.25.0"),
                         (current.AUTHORITY_PIN[1].encode(), b"0" * 64)):
            self.assertIn(old, raw)
            with self.subTest(marker=old), self.assertRaises(ValueError):
                history.workflow_predecessor(NATIVE, raw.replace(old, new, 1))

    def test_complete_new_callers_and_controls_are_declared_and_old_methods_remain_exact(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        for name in DECLARED:
            self.assertEqual(SOURCE_FILES.count(name), 1)
            self.assertTrue((ROOT / name).is_file())
            for workflow in history.IDENTITIES:
                self.assertIn(("      - '" + name + "'\n").encode(), (ROOT / workflow).read_bytes())
        for name, expected in compatibility.ORIGINAL_MODULE_PINS.items():
            self.assertEqual(current.pin((ROOT / name).read_bytes()), expected)
        native = (ROOT / NATIVE).read_bytes()
        self.assertIn(b"--group all", native)
        self.assertNotIn(b"tests.test_hia_service_source_capture", native)
        release = (ROOT / ".github/workflows/hia-release-input-custody.yml").read_bytes()
        self.assertIn(b"--group capture", release)
        self.assertIn(b"selected_extended_authority_paths(authority_raw, authority_profile)", release)


if __name__ == "__main__":
    unittest.main()
