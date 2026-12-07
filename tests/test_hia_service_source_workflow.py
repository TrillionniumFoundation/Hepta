"""Complete predecessor workflow controls and strict new workflow mutations."""
import ast
from pathlib import Path
import re
import shlex
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_front_word_c2_service_profile as current
from tools import hia_native_front_word_c2_service_prepare as prepare
from tools import hia_service_source_history as history
from tests.hia_service_source_retained_scope import scope

ROOT = Path(__file__).resolve().parents[1]
_retained = scope("workflow")
RetainedFrontendWorkflowTests = _retained["RetainedFrontendWorkflowTests"]
CombinedFrontendWordC2WorkflowTests = _retained["CombinedFrontendWordC2WorkflowTests"]


class ServiceSourceWorkflowTests(unittest.TestCase):
    def test_catalog_author_is_selected_in_real_preparation_and_workflow(self):
        from tools import hia_native_generation_catalog_binding as composite
        from tools.hia_selfhost_contract import SOURCE_FILES

        selected = []
        original = prepare.source_builder_preparation

        def observe(node):
            result = original(node)
            selected.append(result)
            return result

        with patch.object(prepare, "source_builder_preparation", observe):
            prepare.preparation_function()
        self.assertEqual(len(selected), 1)
        calls = [node for node in ast.walk(selected[0]) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == "module"
                 and len(node.args) >= 3 and isinstance(node.args[0], ast.Constant)]
        expected = {
            "source-builder-bindings": (composite.__name__, '["--root", str(source), "--write"]'),
            "source-builder-bindings-check": (composite.__name__, '["--root", str(source)]'),
            "source-builder-binding-controls": (
                "unittest", '["-v", "tests.test_hia_native_generation_catalog_binding", "tests.test_hia_generation_identity_catalog_author", "tests.test_hia_scalar_reference_sealing"]'),
        }
        for label, (module, argv) in expected.items():
            matches = [node for node in calls if node.args[0].value == label]
            self.assertEqual(len(matches), 1, label)
            self.assertEqual(ast.literal_eval(matches[0].args[1]), module)
            self.assertEqual(ast.dump(matches[0].args[2], include_attributes=False),
                             ast.dump(ast.parse(argv, mode="eval").body, include_attributes=False))
        names = ("tools/hia_native_generation_catalog_binding.py",
                 "tests/test_hia_native_generation_catalog_binding.py",
                 "docs/HIA_NATIVE_GENERATION_CATALOG_BINDING_V1.json")
        for name in names:
            self.assertEqual(SOURCE_FILES.count(name), 1)
            self.assertTrue((ROOT / name).is_file())
            for workflow in history.IDENTITIES:
                self.assertIn(("      - '" + name + "'\n").encode(), (ROOT / workflow).read_bytes())
        workflow = ".github/workflows/hia-native-source-derivation.yml"
        raw = (ROOT / workflow).read_bytes()
        selected_module = b"tests.test_hia_native_generation_catalog_binding"
        self.assertEqual(raw.count(selected_module), 1)
        self.assertNotIn(b"tests.test_hia_native_source_builder_binding", raw)
        for replacement in (b"tests.test_hia_native_source_builder_binding", b""):
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                history.workflow_predecessor(workflow, raw.replace(selected_module, replacement))

    def test_workflow_argument_real_report_source_and_assertion_agree(self):
        selected = []
        original = prepare.source_builder_preparation

        def observe(node):
            result = original(node)
            selected.append(result)
            return result

        # Observe the actual selected main before compilation. This retains the
        # author's complete inverse checks and does not run a native producer.
        with patch.object(prepare, "source_builder_preparation", observe):
            prepare.preparation_function()
        self.assertEqual(len(selected), 1)
        arguments = [node for node in ast.walk(selected[0]) if isinstance(node, ast.Call)
                     and isinstance(node.func, ast.Attribute) and node.func.attr == "add_argument"
                     and node.args and isinstance(node.args[0], ast.Constant)
                     and node.args[0].value == "--frontend-vm-profile"]
        self.assertEqual(len(arguments), 1)
        choices = [node.value for node in arguments[0].keywords if node.arg == "choices"]
        self.assertEqual(len(choices), 1)
        allowed = ast.literal_eval(choices[0])
        reports = [node.value for node in ast.walk(selected[0]) if isinstance(node, ast.Assign)
                   and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                   and node.targets[0].id == "report"]
        self.assertEqual(len(reports), 1)
        fields = [value for key, value in zip(reports[0].keys, reports[0].values)
                  if isinstance(key, ast.Constant) and key.value == "frontend_vm_profile"]
        self.assertEqual(len(fields), 1)
        self.assertEqual(ast.dump(fields[0], include_attributes=False),
                         ast.dump(ast.parse("args.frontend_vm_profile", mode="eval").body,
                                  include_attributes=False))

        def validate(raw):
            lines = raw.decode("utf-8").splitlines()
            starts = [index for index, line in enumerate(lines)
                      if line.strip().startswith("python -I -B tools/hia_native_front_word_c2_service_prepare.py ")]
            self.assertEqual(len(starts), 1)
            index = starts[0]
            command = []
            while lines[index].rstrip().endswith("\\"):
                command.append(lines[index].strip()[:-1])
                index += 1
            command.append(lines[index].strip())
            argv = shlex.split(" ".join(command))
            self.assertEqual(argv.count("--frontend-vm-profile"), 1)
            argument = argv[argv.index("--frontend-vm-profile") + 1]
            if argument not in allowed:
                raise ValueError("workflow profile is not admitted by the actual preparation parser")
            report = {"frontend_vm_profile": eval(compile(ast.Expression(fields[0]),
                      "<actual-preparation-report-field>", "eval"),
                      {"args": SimpleNamespace(frontend_vm_profile=argument)})}
            checks = [line.strip() for line in lines
                      if line.strip().startswith("assert prep['frontend_vm_profile']")]
            self.assertEqual(len(checks), 1)
            exec(compile(ast.parse(checks[0]), "<actual-workflow-profile-assertion>", "exec"),
                 {"prep": report})
            return report["frontend_vm_profile"]

        raw = (ROOT / ".github/workflows/hia-native-source-derivation.yml").read_bytes()
        self.assertEqual(validate(raw), current.PROFILE)
        cli = b"--frontend-vm-profile " + current.PROFILE.encode()
        assertion = b"prep['frontend_vm_profile'] == '" + current.PROFILE.encode() + b"'"
        old = b"inline-read-guarded-word-c2-v1"
        for index, changed in enumerate((raw.replace(cli, b"--frontend-vm-profile " + old, 1),
                        raw.replace(assertion, b"prep['frontend_vm_profile'] == '" + old + b"'", 1),
                        raw.replace(current.PROFILE.encode(), old))):
            with self.subTest(case=index), self.assertRaises((ValueError, AssertionError)):
                validate(changed)

    def test_both_complete_workflow_inverses_and_original_budgets(self):
        for name, (old_pin, new_pin) in history.IDENTITIES.items():
            raw = (ROOT / name).read_bytes()
            predecessor = history.workflow_predecessor(name, raw)
            with self.subTest(workflow=name):
                self.assertEqual(current.pin(raw), new_pin)
                self.assertEqual(current.pin(predecessor), old_pin)
                self.assertEqual(re.findall(rb"timeout-minutes: [0-9]+", raw),
                                 re.findall(rb"timeout-minutes: [0-9]+", predecessor))
                for marker in (b"--kill-after=3s", b"--qualification-seconds 180", b"trace=execve,execveat"):
                    self.assertEqual(raw.count(marker), predecessor.count(marker))
                names = lambda value: [line for line in value.splitlines() if line.startswith(b"      - name:")]
                expected_names = names(predecessor)
                if name == ".github/workflows/hia-native-source-derivation.yml":
                    anchor = b"      - name: Bind the clean exact source and original construction roots"
                    self.assertEqual(expected_names.count(anchor), 1)
                    expected_names.insert(expected_names.index(anchor),
                        b"      - name: Install declared source gate dependency")
                    dependency = (b"      - name: Install declared source gate dependency\n"
                        b"        id: source_gate_dependency\n"
                        b"        run: python -m pip install --disable-pip-version-check 'jsonschema==4.26.0'\n")
                    self.assertEqual(raw.count(dependency), 1)
                    self.assertNotIn(dependency, predecessor)
                self.assertEqual(names(raw), expected_names)

    def test_current_workflow_refuses_old_profile_changed_budget_and_omitted_tests(self):
        name = ".github/workflows/hia-native-source-derivation.yml"
        raw = (ROOT / name).read_bytes()
        for old, new in ((b"timeout-minutes: 20", b"timeout-minutes: 21"),
                         (b"--kill-after=3s 120s", b"--kill-after=3s 121s"),
                         (b"prep['source_count'] == 1911", b"prep['source_count'] == 1910"),
                         (current.AUTHORITY_PROFILE.encode(), b"inline-read-guarded-word-c2-1910"),
                         (b"tests.test_hia_service_source_capture", b""),
                         (b"len(seeds['sources']) == 16", b"len(seeds['sources']) == 14"),
                         (b"len(seeds['invocations']) == 61", b"len(seeds['invocations']) == 53"),
                         (b"tests.test_hia_cold_owner_source_root", b""),
                         (b"tests.test_hia_cold_owner_scan", b""),
                         (b"tests.test_hia_ndu_constructor_sealing", b""),
                         (b"jsonschema==4.26.0", b"jsonschema==4.25.0"),
                         (current.AUTHORITY_PIN[1].encode(), b"0" * 64)):
            self.assertIn(old, raw)
            with self.subTest(marker=old), self.assertRaises(ValueError):
                history.workflow_predecessor(name, raw.replace(old, new, 1))
        with self.assertRaises(ValueError):
            history.workflow_predecessor(name, history.workflow_predecessor(name, raw))

    def test_all_new_authors_and_controls_belong_to_declared_source_closure(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        names = ("tools/hia_front_word_c2_service_profile.py", "tools/hia_native_front_word_c2_service_prepare.py",
                 "tools/capture_hia_front_word_c2_service_source_manifest.py",
                 "tools/capture_hia_native_service_preparation_products.py", "tools/hia_service_source_history.py",
                 "tests/hia_service_source_retained_scope.py", "tests/test_hia_service_source_profile.py",
                 "tests/test_hia_service_source_capture.py", "tests/test_hia_service_source_workflow.py",
                 "tests/test_hia_service_preparation_products.py", history.FIXTURE,
                 "tools/hia_native_source_builder_binding.py", "tests/test_hia_native_source_builder_binding.py",
                 "docs/HIA_NATIVE_SOURCE_BUILDER_BINDING_V1.json", "tests/hia_expected_trap.py",
                 "tools/generate_hia_worker_install_workspace.py", "tests/test_hia_agent_workspace_loop.py",
                 "tests/test_hia_worker_finite_calls.py", "tests/test_hia_workspace_installed_entry.py",
                 "tests/test_hia_agent_workspace_import.py")
        for name in names:
            self.assertEqual(SOURCE_FILES.count(name), 1)
            self.assertTrue((ROOT / name).is_file())
            for workflow in history.IDENTITIES:
                self.assertIn(("      - '" + name + "'\n").encode(), (ROOT / workflow).read_bytes())


if __name__ == "__main__":
    unittest.main()
