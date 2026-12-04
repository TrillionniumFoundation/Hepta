"""Complete inverse for the explicit 1907 normal delivery caller.

All old steps, roots, checks and time bounds survive in the fixed predecessor.
The original 1898 capture/prepare tools and historical fixture bodies are not
modified by this workflow bridge.
"""
from pathlib import Path
from hashlib import sha256
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ".github/workflows/hia-native-source-derivation.yml"
ORIGINAL_PIN = (26757, "76354145e9db199a90045182ddf15e9070bfd4bd5f9c084904880136c698e2de")
REPLACEMENTS = (("      - '.github/workflows/hia-native-source-derivation.yml'\n",
  "      - '.github/workflows/hia-native-source-derivation.yml'\n"
  "      - 'tools/hia_front_inline_c2_profile.py'\n"
  "      - 'tools/hia_native_front_inline_c2_prepare.py'\n"
  "      - 'tools/capture_hia_front_inline_c2_source_manifest.py'\n"
  "      - 'tools/generate_hia_front_inline_c2_profile.py'\n"
  "      - 'examples/hia_bootstrap/seed_front_inline_reads/**'\n"
  "      - 'examples/hia_bootstrap/cold_front_inline_c2/**'\n"
  "      - 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'\n"
  "      - 'tests/test_hia_front_inline_c2_derivation_workflow.py'\n"
  "      - 'tests/test_hia_front_inline_c2_source_capture.py'\n"
  "      - 'tests/hia_front_inline_c2_retained_scope.py'\n"),
 ('python -I -B tools/capture_hia_native_source_manifest.py \\\n'
  '            --authority-profile common-1898',
  'python -I -B tools/capture_hia_front_inline_c2_source_manifest.py \\\n'
  '            --authority-profile inline-read-c2-1907'),
 ('            tests.test_hia_native_source_manifest_scope \\\n',
  '            tests.test_hia_front_inline_c2_source_capture \\\n'
  '            tests.test_hia_front_inline_c2_profile tests.test_hia_front_inline_reads \\\n'
  '            tests.test_hia_front_inline_c2_derivation_workflow \\\n'),
 ('python -I -B tools/hia_native_cold_prepare.py \\\n',
  'python -I -B tools/hia_native_front_inline_c2_prepare.py \\\n'
  '            --frontend-profile inline-read-c2-v1 \\\n'),
 ("assert prep['passed'] and not prep['changed_sources'] and prep['source_count'] == 1898",
  "assert prep['passed'] and not prep['changed_sources'] and prep['source_count'] == 1907\n"
  "          assert not prep['changed_development_artifacts']\n"
  "          assert prep['frontend_profile'] == 'inline-read-c2-v1'\n"
  "          assert captured_profile == {'name': 'inline-read-c2-1907', 'paths': 1907,\n"
  "          'complete_authority': {'bytes': 114858, 'sha256': "
  "'25d77c145eaac707b54b9c2da7cf28e4f6baf0f2c66a354d32c91e45a1f1a3a1'}}"),
 ("          prep = json.loads((root / 'preparation/report.json').read_bytes())\n",
  "          prep = json.loads((root / 'preparation/report.json').read_bytes())\n"
  '          captured_profile = json.loads((root / '
  "'source-input/report.json').read_bytes())['authority_profile']\n"))


def inverse(raw):
    if type(raw) is not bytes:
        raise ValueError("complete workflow bytes required")
    value = raw.decode("utf-8")
    for prior, selected in reversed(REPLACEMENTS):
        if value.count(selected) != 1:
            raise ValueError("explicit workflow replacement inventory differs")
        value = value.replace(selected, prior)
    result = value.encode("utf-8")
    if (len(result), sha256(result).hexdigest()) != ORIGINAL_PIN:
        raise ValueError("complete original delivery workflow differs")
    return result


class CurrentDerivationWorkflowTests(unittest.TestCase):
    def test_whole_original_workflow_bytes_restore(self):
        raw = (ROOT / WORKFLOW).read_bytes()
        restored = inverse(raw)
        self.assertEqual((len(restored), sha256(restored).hexdigest()), ORIGINAL_PIN)

    def test_unrelated_roots_budgets_trace_and_delivery_changes_refuse(self):
        raw = (ROOT / WORKFLOW).read_bytes()
        for prior, mutant in ((b"timeout-minutes: 20", b"timeout-minutes: 21"),
                              (b"--kill-after=3s 240s", b"--kill-after=3s 241s"),
                              (b"trace=execve,execveat", b"trace=execve"),
                              (b"assert len(files) == 13", b"assert len(files) == 12"),
                              (b"'hia-seed-assembly', 2253647", b"'hia-seed-assembly', 2253648")):
            self.assertIn(prior, raw)
            with self.subTest(mutant=mutant), self.assertRaises(ValueError):
                inverse(raw.replace(prior, mutant, 1))

    def test_profile_count_or_incomplete_authority_cannot_be_substituted(self):
        raw = (ROOT / WORKFLOW).read_bytes()
        for prior, mutant in ((b"--authority-profile inline-read-c2-1907", b"--authority-profile common-1898"),
                              (b"--frontend-profile inline-read-c2-v1", b"--frontend-profile current"),
                              (b"prep['source_count'] == 1907", b"prep['source_count'] >= 1898"),
                              (b"'paths': 1907", b"'paths': 1906"),
                              (b"25d77c145eaac707b54b9c2da7cf28e4f6baf0f2c66a354d32c91e45a1f1a3a1", b"0" * 64)):
            self.assertIn(prior, raw)
            with self.subTest(mutant=mutant), self.assertRaises(ValueError):
                inverse(raw.replace(prior, mutant, 1))

    def test_all_original_steps_and_existing_native_programs_remain(self):
        raw = (ROOT / WORKFLOW).read_bytes()
        old = inverse(raw)
        names = lambda value: [line for line in value.splitlines() if line.startswith(b"      - name:")]
        self.assertEqual(names(raw), names(old))
        for marker in (b"tools/hia_native_cold_preseed.py", b"tools/qualify_hia_seed_endian_composition.py",
                       b"tools/hia_native_cold_construct.py", b"tools/export_hia_native_cold_bootstrap.py",
                       b"tools/construct_hia_native_distribution_frontend.py", b"479882",
                       b"whole_cold_qualified", b"tests.test_hia_artifact_page_native_source_profile"):
            self.assertEqual(raw.count(marker), old.count(marker))
        self.assertIn(b"tests.test_hia_front_inline_c2_source_capture", raw)
        self.assertNotIn(b"tests.test_hia_native_source_manifest_scope \\\n", raw)


if __name__ == "__main__":
    unittest.main()
