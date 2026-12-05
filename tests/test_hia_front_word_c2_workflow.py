"""Full workflow inverses and exact copied component/source boundaries."""
from pathlib import Path
from hashlib import sha256
import unittest
from tests.hia_front_word_c2_retained_scope import scope
from tools import hia_c2_source_history as history

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ".github/workflows/hia-native-source-derivation.yml"
COLD_WORKFLOW = ".github/workflows/hia-front-word-c2-cold-profile.yml"
NORMAL_PIN = (28000, '3b22c8d1616ed5b9f932416723fa088328bee32a853cfd6510ef26c28c2d8ac6')
COLD_PIN = (18171, '9661b7793011b22c2460244895b3dc691dae0fe9858360c76b4bf3c1e847d40a')
NORMAL_REPLACEMENTS = (("      - '.github/workflows/hia-native-source-derivation.yml'\n",
  "      - '.github/workflows/hia-native-source-derivation.yml'\n"
  "      - 'tools/hia_front_word_c2_profile.py'\n"
  "      - 'tools/hia_native_front_word_c2_prepare.py'\n"
  "      - 'tools/capture_hia_front_word_c2_source_manifest.py'\n"
  "      - 'tools/generate_hia_front_word_c2_profile.py'\n"
  "      - 'tools/hia_reference_word_access.py'\n"
  "      - 'tools/hia_reference_word_cold_profile.py'\n"
  "      - 'examples/hia_bootstrap/cold_reference_word/**'\n"
  "      - 'examples/hia_bootstrap/cold_front_word_c2/**'\n"
  "      - 'tests/test_hia_front_word_c2_profile.py'\n"
  "      - 'tests/test_hia_front_word_c2_source_capture.py'\n"
  "      - 'tests/test_hia_front_word_c2_workflow.py'\n"
  "      - 'tests/hia_front_word_c2_retained_scope.py'\n"),
 ('python -I -B tools/capture_hia_front_inline_c2_source_manifest.py \\\n'
  '            --authority-profile inline-read-c2-1907',
  'python -I -B tools/capture_hia_front_word_c2_source_manifest.py \\\n'
  '            --authority-profile inline-read-guarded-word-c2-1910'),
 ('            tests.test_hia_front_inline_c2_source_capture \\\n',
  '            tests.test_hia_front_word_c2_source_capture \\\n'),
 ('            tests.test_hia_front_inline_c2_profile tests.test_hia_front_inline_reads \\\n',
  '            tests.test_hia_front_word_c2_profile tests.test_hia_front_inline_reads \\\n'
  '            tests.test_hia_reference_word_access \\\n'),
 ('            tests.test_hia_front_inline_c2_derivation_workflow \\\n',
  '            tests.test_hia_front_word_c2_workflow \\\n'),
 ('python -I -B tools/hia_native_front_inline_c2_prepare.py \\\n'
  '            --frontend-profile inline-read-c2-v1 \\\n',
  'python -I -B tools/hia_native_front_word_c2_prepare.py \\\n'
  '            --frontend-vm-profile inline-read-guarded-word-c2-v1 \\\n'),
 ("prep['source_count'] == 1907", "prep['source_count'] == 1910"),
 ("prep['frontend_profile'] == 'inline-read-c2-v1'",
  "prep['frontend_vm_profile'] == 'inline-read-guarded-word-c2-v1'"),
 ("{'name': 'inline-read-c2-1907', 'paths': 1907,\n"
  "          'complete_authority': {'bytes': 114858, 'sha256': "
  "'25d77c145eaac707b54b9c2da7cf28e4f6baf0f2c66a354d32c91e45a1f1a3a1'}}",
  "{'name': 'inline-read-guarded-word-c2-1910', 'paths': 1910,\n"
  "          'complete_authority': {'bytes': 115086, 'sha256': "
  "'6c78183b76f8e322552a43a31c5be2a3fa9cafd94ec64a939c06411d5e377e45'}}"))
COLD_REPLACEMENTS = (('name: HIA c2 frontend-only current cold profile',
  'name: HIA c2 frontend and guarded-VM current cold profile',
  1),
 ('codex/hia-cold-front-inline-c2-20261204-b1359', 'codex/hia-cold-front-word-c2-20261204-b1359', 1),
 ('hia-front-inline-c2-current-cold', 'hia-front-word-c2-current-cold', 2),
 ('tests.test_hia_front_inline_c2_profile', 'tests.test_hia_front_word_c2_profile', 1),
 ('tests.test_hia_front_inline_c2_source_capture', 'tests.test_hia_front_word_c2_source_capture', 1),
 ('            tests.test_hia_front_inline_reads \\\n',
  '            tests.test_hia_front_inline_reads \\\n'
  '            tests.test_hia_reference_word_access tests.test_hia_front_word_c2_workflow \\\n',
  1),
 ('capture_hia_front_inline_c2_source_manifest.py', 'capture_hia_front_word_c2_source_manifest.py', 1),
 ('inline-read-c2-1907', 'inline-read-guarded-word-c2-1910', 1),
 ('hia_native_front_inline_c2_prepare.py', 'hia_native_front_word_c2_prepare.py', 1),
 ('--frontend-profile', '--frontend-vm-profile', 1),
 ('frontend_profile', 'frontend_vm_profile', 1),
 ('inline-read-c2-v1', 'inline-read-guarded-word-c2-v1', 4),
 ("prep['source_count'] == 1907", "prep['source_count'] == 1910", 1),
 ("chain['source_count'] == 1907", "chain['source_count'] == 1910", 1),
 ("          assert captured['all_git_blob_and_descriptor_bytes_verified'] is True\n",
  "          assert captured['all_git_blob_and_descriptor_bytes_verified'] is True\n"
  "          assert captured['authority_profile'] == {'name': 'inline-read-guarded-word-c2-1910', 'paths': "
  '1910,\n'
  "          'complete_authority': {'bytes': 115086, 'sha256': "
  "'6c78183b76f8e322552a43a31c5be2a3fa9cafd94ec64a939c06411d5e377e45'}}\n",
  1),
 ('Bind all four original and two new complete native images',
  'Bind all six predecessor and two new complete native images',
  1),
 ("              ('artifact-056-inline_read_projector', 198748, "
  "'665594af87440092a9121724e42e74458c0d73d2fa3c1e6962adacffed11c209'),\n",
  "              ('artifact-056-inline_read_projector', 198748, "
  "'665594af87440092a9121724e42e74458c0d73d2fa3c1e6962adacffed11c209'),\n"
  "              ('artifact-057-reference_word_vm', 721640, "
  "'28462635b84b92bcb18a20e801c0f867603bb0c26a44841b1aff7358f5841a03'),\n"
  "              ('artifact-058-reference_word_vm_30m', 721640, "
  "'2e3e2e2c525ec3a4f01cb357403be46917476d86ee7cb8d327ecd6fee45ac24e'),\n",
  1),
 ("'independent_component_sources': {'frontend': '1a2a8ebdeebcafb78d307c1a484fec11265f2fda'},",
  "'independent_component_sources': {'frontend': '1a2a8ebdeebcafb78d307c1a484fec11265f2fda',\n"
  "                                                      'reference_vm': "
  "'4821f9b8c6c0541c13276521e58c056c30078897'},",
  1),
 ('all_four_original_complete_images_retained', 'all_six_predecessor_complete_images_retained', 1),
 ('      - name: Capture the complete committed source inputs before preparation\n',
  '      - name: Reconstruct both original and guarded VMs through the original roots\n'
  '        id: vm_component_build\n'
  '        shell: bash\n'
  '        run: |\n'
  '          set -euo pipefail\n'
  '          timeout --signal=TERM --kill-after=3s 240s \\\n'
  '            python -I -B tools/build_hia_reference_words_native.py \\\n'
  '            --bootstrap "$HIA_DERIVATION/original-roots" \\\n'
  '            --output "$HIA_DERIVATION/reference-word-component-build" \\\n'
  '            --expected-head "$HIA_EXPECTED_HEAD" \\\n'
  '            2>&1 | tee "$HIA_DERIVATION/reference-word-component-build.log"\n'
  '      - name: Retain every original guarded-word native boundary and partial write\n'
  '        id: vm_component_boundaries\n'
  '        shell: bash\n'
  '        run: |\n'
  '          set -euo pipefail\n'
  '          timeout --signal=TERM --kill-after=3s 240s \\\n'
  '            python -I -B tools/qualify_hia_reference_word_boundaries.py \\\n'
  '            --construction "$HIA_DERIVATION/reference-word-component-build" \\\n'
  '            --output "$HIA_DERIVATION/reference-word-component-boundaries" \\\n'
  '            --expected-head "$HIA_EXPECTED_HEAD" \\\n'
  '            2>&1 | tee "$HIA_DERIVATION/reference-word-component-boundaries.log"\n'
  '      - name: Capture the complete committed source inputs before preparation\n',
  1))
COMPONENT_PINS = {'examples/hia_bootstrap/cold_export_reference_vm.hepta': {'bytes': 285403,
                                                           'git_blob': '4b9dc526b84fcf57df659b4213b70568ac5e8679',
                                                           'sha256': '8f4b483eb94d8c67962317be8fe564dfe9d1b786f4d37c40cdf91075ccfda160'},
 'examples/hia_bootstrap/cold_reference_kernel_linker.hepta': {'bytes': 65411,
                                                               'git_blob': '8cda072664c278b18c574913834263f505f83e42',
                                                               'sha256': '6baae7f94a1e09abaae1c5e0b5d3e86935b6c686a1656e240ffdc82fc574c014'},
 'examples/hia_bootstrap/cold_reference_word/cold_export_reference_vm.hepta': {'bytes': 287951,
                                                                               'git_blob': '8ddc30f0d80eab1f351060bda898a8eea977552f',
                                                                               'sha256': 'c19b28fbb3e895602bfdbe20debe12147fc106f816a541c9a3a883468b86e93b'},
 'examples/hia_bootstrap/cold_reference_word/owned_reference.hepta': {'bytes': 287942,
                                                                      'git_blob': '12f85a8f0e116956876244387427faa49390a04f',
                                                                      'sha256': '1c02032030248239a41eda6ab26c4afcbaf6c9946829b430990d1a788dc4b1e9'},
 'examples/hia_bootstrap/owned_reference.hepta': {'bytes': 285394,
                                                  'git_blob': '67709630ff1163ba03b26683e837c146dab6346a',
                                                  'sha256': '5106673b05282dab7db39a5af431699de2e978ee6197c9291089fa616e872dbe'},
 'examples/hia_bootstrap/owned_reference_cli_packer.hepta': {'bytes': 21007,
                                                             'git_blob': '547b984c9eb50359f3538537e047ccab3c70bc8e',
                                                             'sha256': '5814eb7b384c615ac5c3fffe217dde64fbbd781ac137940b0a12f66eb5438cca'},
 'examples/hia_bootstrap/seed_backend_filter_packer.hepta': {'bytes': 14278,
                                                             'git_blob': '5f5287f57a72597cb98f4205bd6aff5ba064bdd9',
                                                             'sha256': 'f41a8c261e8e0fee158b7c932745249f64a9190cba8f00eb2266ace0259c2633'},
 'examples/hia_bootstrap/seed_vm_backend.hepta': {'bytes': 188706,
                                                  'git_blob': 'f52c94944f51180d86f6b62006e75f522f2f544b',
                                                  'sha256': 'd8e9c492cf91f8c962186cccbfd9adb2177852aa01b21f9440f6d664e549f251'},
 'hepta/hia_agent_assembly.py': {'bytes': 20612,
                                 'git_blob': '2abf20d39bad748500a1a0fab462761c9cd099c1',
                                 'sha256': '507f6f2e8f79167bf2cf38254d75753d2e700db34519623620f830afe58ea2ab'},
 'hepta/hia_program_runtime.py': {'bytes': 52550,
                                  'git_blob': '54a54bc2268877202063c9a063c7ede7f116dba7',
                                  'sha256': '639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca'},
 'tests/test_hia_reference_word_access.py': {'bytes': 8218,
                                             'git_blob': 'f47a9ec286cb39b8bc575ad9ecc37832b56998c7',
                                             'sha256': '9c240708f97ae862027851cb3a79451bb7d36137100d573d8d9e1c56bf8d2dbc'},
 'tools/build_hia_reference_words_native.py': {'bytes': 13877,
                                               'git_blob': 'fe572402b04611bd5d731516627711566ee24069',
                                               'sha256': '80a45684ab33858ed18822d7accbb442fc01921fa2a624d85ab92809b919dda9'},
 'tools/generate_hia_cold_reference_words.py': {'bytes': 960,
                                                'git_blob': 'a88f9943d3f95b04fb46efc3407e98cc0f5364c9',
                                                'sha256': '7f00f5acea6b3d9915b4c4e051014e3c732ce700feedb4b67c83f494810e9baa'},
 'tools/generate_hia_worker_config_json.py': {'bytes': 30768,
                                              'git_blob': '5dc20f3138956d55a85ef03beb56b4a216af589d',
                                              'sha256': 'df8cac19b22a667f7fe34adc9bdb0e3036465debf350ca861908b9fa17da16f5'},
 'tools/hia_native_seed_test_support.py': {'bytes': 3887,
                                           'git_blob': 'be04dbeb937d5d184616ff53a44fe505394c38eb',
                                           'sha256': 'de616fcd3f1a8b2b1fabb0deb0bbae41b5262e9600eb58f590c93e8903a49359'},
 'tools/hia_reference_word_access.py': {'bytes': 8778,
                                        'git_blob': '74fc8a8bf012230e19082ca3206be65a649770b5',
                                        'sha256': 'c852df0f82a002f3c124f7915648e4835924c696003e7a029f0ad2b001148f3d'},
 'tools/hia_reference_word_cold_profile.py': {'bytes': 10806,
                                              'git_blob': 'f6bac8d29d17090c3125e72ddd02e9a36c6cded3',
                                              'sha256': 'a6684a4d168b18ae3a6cbc0db8ed9105b27bbc21ff867e852a03d8dac067cb16'},
 'tools/hia_reference_word_controls.py': {'bytes': 5990,
                                          'git_blob': '878df2730a538379128ed1a33b87684171ae75ee',
                                          'sha256': 'c9d6a560a8793186b10f0dcca806d4da809c19791196659b2014516c63c04642'},
 'tools/qualify_hia_reference_word_boundaries.py': {'bytes': 18553,
                                                    'git_blob': '280c96ad943aa983a74a432d65cc2cdf96e45b09',
                                                    'sha256': '1eb10f0ad9c194b7f1f7ec3cc14f7ad8dd48bc07a3f5eff20e32a76eff282d8a'}}


def inverse(raw, replacements, expected):
    if type(raw) is not bytes:
        raise ValueError("complete workflow bytes required")
    value = raw.decode("utf-8")
    for row in reversed(replacements):
        before, selected = row[:2]
        count = row[2] if len(row) == 3 else 1
        if value.count(selected) != count:
            raise ValueError("complete explicit workflow replacement inventory differs")
        value = value.replace(selected, before)
    restored = value.encode("utf-8")
    if (len(restored), sha256(restored).hexdigest()) != expected:
        raise ValueError("complete retained workflow inverse differs")
    return restored


def inverse_normal(raw):
    return inverse(history.workflow_predecessor(WORKFLOW, raw), NORMAL_REPLACEMENTS, NORMAL_PIN)


def inverse_cold(raw):
    return inverse(history.workflow_predecessor(COLD_WORKFLOW, raw), COLD_REPLACEMENTS, COLD_PIN)


_retained = scope("front_workflow", workflow_inverse=inverse_normal)
RetainedFrontendWorkflowTests = _retained["CurrentDerivationWorkflowTests"]


class CombinedFrontendWordC2WorkflowTests(unittest.TestCase):
    def test_complete_normal_and_cold_workflow_inverses(self):
        normal = (ROOT / WORKFLOW).read_bytes()
        predecessor = inverse_normal(normal)
        self.assertEqual((len(predecessor), sha256(predecessor).hexdigest()), NORMAL_PIN)
        self.assertEqual((len(_retained["inverse"](predecessor)),
                          sha256(_retained["inverse"](predecessor)).hexdigest()),
                         _retained["ORIGINAL_PIN"])
        old_cold = inverse_cold((ROOT / COLD_WORKFLOW).read_bytes())
        self.assertEqual(old_cold, (ROOT / ".github/workflows/hia-front-inline-c2-cold-profile.yml").read_bytes())

    def test_budget_root_phase_trace_and_delivery_mutations_refuse(self):
        cases = ((WORKFLOW, inverse_normal), (COLD_WORKFLOW, inverse_cold))
        for name, restore in cases:
            raw = (ROOT / name).read_bytes()
            for old, bad in ((b"timeout-minutes: 20", b"timeout-minutes: 21"),
                             (b"trace=execve,execveat", b"trace=execve"),
                             (b"'hia-seed-assembly', 2253647", b"'hia-seed-assembly', 2253648"),
                             (b"479890", b"479881"),
                             (b"prep['source_count'] == 1910", b"prep['source_count'] >= 1898")):
                self.assertIn(old, raw)
                with self.subTest(name=name, mutation=bad), self.assertRaises(ValueError):
                    restore(raw.replace(old, bad, 1))

    def test_only_explicit_whole_authority_and_profile_are_accepted(self):
        for name, restore in ((WORKFLOW, inverse_normal), (COLD_WORKFLOW, inverse_cold)):
            raw = (ROOT / name).read_bytes()
            for old, bad in ((b"--authority-profile inline-read-guarded-word-c2-1910", b"--authority-profile common-1898"),
                             (b"--frontend-vm-profile inline-read-guarded-word-c2-v1", b"--frontend-vm-profile current"),
                             (b"'paths': 1910", b"'paths': 1907"),
                             (b"6c78183b76f8e322552a43a31c5be2a3fa9cafd94ec64a939c06411d5e377e45", b"0" * 64)):
                self.assertIn(old, raw)
                with self.subTest(name=name, mutation=bad), self.assertRaises(ValueError):
                    restore(raw.replace(old, bad, 1))

    def test_all_retained_steps_and_original_native_programs_remain(self):
        raw = (ROOT / WORKFLOW).read_bytes()
        parent = inverse_normal(raw)
        names = lambda value: [line for line in value.splitlines() if line.startswith(b"      - name:")]
        retained = history.workflow_predecessor(WORKFLOW, raw)
        self.assertEqual(names(retained), names(parent))
        for marker in (b"tools/hia_native_cold_preseed.py", b"tools/qualify_hia_seed_endian_composition.py",
                       b"tools/hia_native_cold_construct.py", b"tools/export_hia_native_cold_bootstrap.py",
                       b"tools/construct_hia_native_distribution_frontend.py",
                       b"tests.test_hia_artifact_page_native_source_profile", b"assert len(files) == 13"):
            self.assertEqual(raw.count(marker), parent.count(marker))
        cold = (ROOT / COLD_WORKFLOW).read_bytes()
        self.assertIn(b"tools/build_hia_reference_words_native.py", cold)
        self.assertIn(b"tools/qualify_hia_reference_word_boundaries.py", cold)
        self.assertEqual(cold.count(b"timeout --signal=TERM --kill-after=3s 240s"), 2)
        for name, digest in (
            (b"artifact-007-vm", b"1f164447c5407662ccf2b4829189adab51d2cd7bcfa023785902e9607c94af69"),
            (b"artifact-033-vm_30m", b"86bb8987049bc6a5b6b18deddbcaecfd41f56198fd5bda1559e7ccc1610f5d42"),
            (b"artifact-055-inline_read_assembly", b"6f84f559510aeb55096dc2ffb72f36dbfb4ffa68801dff2e399e188aff2f528f"),
            (b"artifact-056-inline_read_projector", b"665594af87440092a9121724e42e74458c0d73d2fa3c1e6962adacffed11c209"),
            (b"artifact-057-reference_word_vm", b"28462635b84b92bcb18a20e801c0f867603bb0c26a44841b1aff7358f5841a03"),
            (b"artifact-058-reference_word_vm_30m", b"2e3e2e2c525ec3a4f01cb357403be46917476d86ee7cb8d327ecd6fee45ac24e")):
            self.assertIn(name, cold)
            self.assertIn(digest, cold)

    def test_all_nineteen_complete_original_component_and_parent_sources_match(self):
        from hashlib import sha1
        self.assertEqual(len(COMPONENT_PINS), 19)
        for name, expected in COMPONENT_PINS.items():
            raw = (ROOT / name).read_bytes()
            actual = {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
                      "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
            self.assertEqual(actual, expected, name)


if __name__ == "__main__":
    unittest.main()
