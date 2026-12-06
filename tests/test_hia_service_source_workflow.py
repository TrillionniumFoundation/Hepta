"""Complete predecessor workflow controls and strict new workflow mutations."""
from pathlib import Path
import re
import unittest

from tools import hia_front_word_c2_service_profile as current
from tools import hia_service_source_history as history
from tests.hia_service_source_retained_scope import scope

ROOT = Path(__file__).resolve().parents[1]
_retained = scope("workflow")
RetainedFrontendWorkflowTests = _retained["RetainedFrontendWorkflowTests"]
CombinedFrontendWordC2WorkflowTests = _retained["CombinedFrontendWordC2WorkflowTests"]


class ServiceSourceWorkflowTests(unittest.TestCase):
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
                self.assertEqual(names(raw), names(predecessor))

    def test_current_workflow_refuses_old_profile_changed_budget_and_omitted_tests(self):
        name = ".github/workflows/hia-native-source-derivation.yml"
        raw = (ROOT / name).read_bytes()
        for old, new in ((b"timeout-minutes: 20", b"timeout-minutes: 21"),
                         (b"--kill-after=3s 120s", b"--kill-after=3s 121s"),
                         (b"prep['source_count'] == 1911", b"prep['source_count'] == 1910"),
                         (current.AUTHORITY_PROFILE.encode(), b"inline-read-guarded-word-c2-1910"),
                         (b"tests.test_hia_service_source_capture", b""),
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
