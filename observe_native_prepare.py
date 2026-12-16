"""Observe final common-source fresh native entry tools and exact normal regeneration.

Only the final actual package source may bind this gate. The original
61 native preseed calls and 11 normal calls use unchanged owners and
limits. Every source byte and the complete Git state must remain
unchanged. Cold, export, installation and Worker remain separate.
"""
from pathlib import Path
from copy import deepcopy
import argparse, binascii, gzip, hashlib, importlib.metadata, io, json, os, platform, re, signal
import stat, subprocess, sys, time, traceback, urllib.parse, urllib.request, zipfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', required=True, type=Path)
parser.add_argument('--audit-root', required=True, type=Path)
parser.add_argument('--evidence', required=True, type=Path)
args = parser.parse_args()
SOURCE = args.source.absolute()
AUDIT = args.audit_root.absolute()
OUT = args.evidence.absolute()
TMP = OUT.parent / 'tmp'
SUPPLIER = OUT / 'inputs'
PRESEED = OUT / 'fresh-preseed'
CORE_COMPONENT_PROFILE = 'current-budgeted-core-components-v1'
CORE_PIPELINE_PROFILE = 'current-core-native-pipeline-v1'
PRIVATE_HEADER_PROFILE = 'private-header-core-native-pipeline-v1'
NATIVE_BUDGETED_PROFILE = 'native-budgeted-core-native-pipeline-v1'
OPTIMIZED_SOURCE_PROFILE = 'native-budgeted-core-emit64-raw32-v1'
BOUND_INPUTS = {'root_transport': {'commit': 'a9796f70e97bf96363186886ad62233e89bb18bf', 'path': 'docs/audit/evidence/current1913-short-arguments-preseed-inputs-38b4/v1/preseed-inputs-v1/original-seven-roots-transport.zip', 'bytes': 325975, 'sha256': '4404c61a68198f65cfa3dbb43ac2fe9803a6ae912f8da635275b473e7ca4f37f', 'git_blob': '6ccdbcba26b6527c4e5d707437167e86371ee3dd'}}
ROOT_RECEIPT_PIN = {'bytes': 2059, 'sha256': 'be2029ae3dc8301a852db910ba4ef02b0424951941fc6f2a8464c4ecb321258e', 'git_blob': '2254b7c3c626ee9773fbf4d17011c5b9e41787d5'}
PREPARATION = OUT / 'preparation'
# Bind all four source literals only after the actual normal package outputs are publicly read back.
HEAD = '0e39dbabec4b511d4a8a13148b266f203929b949'
SOURCE_COUNT = 11495
SOURCE_BYTES = 728308734
TREE = '7cd49d61b219eb1deb62cf366d4f8b1026594dfb'
PROFILE = 'current-emit64-ndu-v1'
SOURCE_PHASE_PROFILE = 'current-source-length-frame-v1'
FACTORY_PROFILE = 'current-word-factory-v1'
REFERENCE_VM_PROFILE = 'current-guarded-word-v1'

NATIVE_AUTHORITY_PIN = {'bytes': 115470, 'sha256': '4d7df54ab5947f0a41b29fc1d3198080ee245e3020aad0b48688f5e36be847d3'}
NATIVE_AUTHORITY_COUNT = 1920
# These three real normal writers rewrite pre-existing identical bytes.
# Only mtime/ctime may differ; content, inode, mode, links and all other source
# identity remain required. This does not change the earlier 1918 FAIL result.
NORMAL_SAME_BYTES_WRITES = frozenset((
    'docs/HIA_ARTIFACT_PAGE_MANIFEST_RECORDS.json',
    'examples/hia_bootstrap/cold_plans/base.json',
    'examples/hia_bootstrap/cold_plans/reference-names.json'))
SAME_BYTES_WRITE_AUTHOR_PINS = {'tools/generate_hia_native_budgeted_optimized_worker_sources.py': {'bytes': 3503,
                                                                    'sha256': 'c1165405d09e2905255c4d9991084192bd1901c95c9746d424b93edf20a5cc29'},
 'tools/generate_hia_artifact_page_manifest.py': {'bytes': 11241,
                                                  'sha256': 'befc2e35842d9dde75b47b19889674902714422345fe855f887a17b8d33a2617'},
 'tools/generate_hia_cold_source_phase_plans.py': {'bytes': 24643,
                                                   'sha256': '3ae19f0411932047956eb5b1e6948a0917e8f96fe389353de0c407535fd11ba6'}}
RUNNER_BRANCH = 'audit/hia-current-emit64-final-same-head-38b4-v1'
RUNNER_FILES = ('.github/workflows/hia-current-emit64-final-same-head.yml', 'observe_native_prepare.py')
PREPARATION_OWNER_PIN = {'bytes': 1347, 'sha256': '70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259'}







EXPECTED_CALL_LABELS = (
    'release-source-dependencies', 'release-stage-recipes', 'worker-native-authority',
    'source-qualification-phases', 'native-contract-producer', 'worker-native-authority-check',
    'source_release_cold_admit-check', 'cold_report_admit-check',
    'release-stage-recipes-check', 'source-qualification-phases-check', 'release-contract-check')

ROOT_ROWS = [{'name': 'hia-seed-assembly', 'bytes': 2253647, 'sha256': '671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c'}, {'name': 'hia-seed-projector', 'bytes': 418284, 'sha256': 'bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369'}, {'name': 'hia-seed-backend', 'bytes': 150975, 'sha256': 'd7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb'}, {'name': 'hia-seed-filter-pack', 'bytes': 14373, 'sha256': 'bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0'}, {'name': 'hia-cold-qualification-driver', 'bytes': 515477, 'sha256': 'a741e4a0bc27f7f5bd4820080913f80a999957e4fa51b49df1655c26977693de'}, {'name': 'hia-independent-subprocess', 'bytes': 155730, 'sha256': '85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b'}, {'name': 'hia-cold-process-owner', 'bytes': 169691, 'sha256': 'c1afe45376530e8a59b40164b85ee54a129d158fccf33fc45d0f7f91818d49c6'}]
EXPECTED_SEED_SOURCES = {'examples/hia_bootstrap/cold_build_entry.hepta': {'bytes': 427812,
                                                   'sha256': '8384e2d9a88958b33b4e30be36de58d81562a4843023d26a62ae65a790f3c71d'},
 'examples/hia_bootstrap/cold_build_entry_packer.hepta': {'bytes': 26815,
                                                          'sha256': '13fbecda8df44d6baa0524e7cf200ad9d3da9c481f48cbc86c6e26834d428326'},
 'examples/hia_bootstrap/cold_qualification_driver.hepta': {'bytes': 386764,
                                                            'sha256': 'c1b38b792e50de452ad26e34e01f6fcaeceeac9741b7bdac9563b3843bd9d058'},
 'examples/hia_bootstrap/cold_qualification_driver_packer.hepta': {'bytes': 21675,
                                                                   'sha256': 'ef03ea3c8ba5d4f2beb9140f5363b8d2f2afe94f0d943ba4eab527c4a33e741a'},
 'examples/hia_bootstrap/cold_replay_owner.hepta': {'bytes': 142391,
                                                    'sha256': '20f77455c9890c377da01ab215b11b8bfaf9e11c5f5cbacb42184f70d62ea3c4'},
 'examples/hia_bootstrap/cold_replay_owner_packer.hepta': {'bytes': 18767,
                                                           'sha256': '38042b0e5789148bd36155d59e986d6a09c5a0821b80755639b968fcb84ab4fc'},
 'examples/hia_bootstrap/cold_sha256_alias_packer.hepta': {'bytes': 9032,
                                                           'sha256': '71e4d062e30c03d436ed1b7651652331b3dc5030929d02c69caeb485623274f7'},
 'examples/hia_bootstrap/cold_sha256_nonalias_rolling.hepta': {'bytes': 57761,
                                                               'sha256': '4f357a9d36c14aad381b9b35440fae48f7f656251954d576ad4487660f0fa6a0'},
 'examples/hia_bootstrap/cold_sha256_stream.hepta': {'bytes': 73499,
                                                     'sha256': 'd2edf6e888abc06ae9dae60ee36f84772d5f9b49b52a40d0dc510265acbf955f'},
 'examples/hia_bootstrap/cold_source_bootstrap_entry.hepta': {'bytes': 433463,
                                                              'sha256': '93f60d8015e92b3b7ace51c0d3a7354b236daa77af4c54ccc8d75a0d71e00fb7'},
 'examples/hia_bootstrap/cold_source_bootstrap_entry_packer.hepta': {'bytes': 26826,
                                                                     'sha256': '9f81a2b07e0aa89c9725e70eb967c7171ab26ea6e9e4d64a7882b321ec77b2a1'},
 'examples/hia_bootstrap/seed_backend_filter_packer.hepta': {'bytes': 14278,
                                                             'sha256': 'f41a8c261e8e0fee158b7c932745249f64a9190cba8f00eb2266ace0259c2633'},
 'examples/hia_bootstrap/seed_cold_bulk_word_backend.hepta': {'bytes': 177218,
                                                              'sha256': '33732eea6047b6a6289dc9d9f8cd4844036fc18206c9ae85967b50eab6e6b4f5'},
 'examples/hia_bootstrap/seed_cold_endian_shift_backend.hepta': {'bytes': 178161,
                                                                 'sha256': '3779169e35d69f5a4bb081fd95b0fa9a7b539ed4e2fd850f644940cbdd46b166'},
 'examples/hia_bootstrap/seed_word_backend.hepta': {'bytes': 122554,
                                                    'sha256': 'dd4f080c48475fa10ac069b94991bf43b265a658a335039240db692c51d85329'},
 'examples/hia_bootstrap/source_contract_generate.hepta': {'bytes': 107617,
                                                           'sha256': '3e5d2eac075e0ab85ac22fa8cd1bde0c34ca9635d0cc520affe8db81504561ff'}}
EXPECTED_SEED_CALLS = ('source_contract_generate-core', 'source_contract_generate-project', 'seed_cold_bulk_word_backend-core', 'seed_cold_bulk_word_backend-project', 'seed_cold_bulk_word_backend-flat-v1', 'seed_backend_filter_packer-core', 'seed_backend_filter_packer-project', 'seed_backend_filter_packer-flat-v1', 'seed_backend_filter_packer-v1-filter', 'seed-cold-bulk-word-transport', 'source_contract_generate-flat-cold-bulk-word', 'source_contract_generate-cold-bulk-word-filter', 'cold_sha256_stream-core', 'cold_sha256_stream-project', 'seed_word_backend-core', 'seed_word_backend-project', 'seed_word_backend-flat-v1', 'seed-word-transport', 'cold_sha256_stream-flat-word', 'cold_sha256_nonalias_rolling-core', 'cold_sha256_nonalias_rolling-project', 'seed_cold_endian_shift_backend-core', 'seed_cold_endian_shift_backend-project', 'seed_cold_endian_shift_backend-flat-v1', 'seed-cold-endian-shift-transport', 'cold_sha256_nonalias_rolling-flat-cold-endian-shift', 'cold_sha256_alias_packer-core', 'cold_sha256_alias_packer-project', 'cold_sha256_alias_packer-flat-word', 'cold_sha256_alias_packer-word-filter', 'cold-sha-dispatch', 'cold_qualification_driver-core', 'cold_qualification_driver-project', 'cold_qualification_driver-flat-cold-bulk-word', 'cold_qualification_driver_packer-core', 'cold_qualification_driver_packer-project', 'cold_qualification_driver_packer-flat-v1', 'cold_qualification_driver_packer-v1-filter', 'current-qualification-driver', 'cold_replay_owner-core', 'cold_replay_owner-project', 'cold_replay_owner-flat-v1', 'cold_replay_owner_packer-core', 'cold_replay_owner_packer-project', 'cold_replay_owner_packer-flat-v1', 'cold_replay_owner_packer-v1-filter', 'current-process-owner', 'cold_build_entry-core', 'cold_build_entry-project', 'cold_build_entry-flat-cold-bulk-word', 'cold_build_entry_packer-core', 'cold_build_entry_packer-project', 'cold_build_entry_packer-flat-v1', 'cold_build_entry_packer-v1-filter', 'cold_source_bootstrap_entry-core', 'cold_source_bootstrap_entry-project', 'cold_source_bootstrap_entry-flat-cold-bulk-word', 'cold_source_bootstrap_entry_packer-core', 'cold_source_bootstrap_entry_packer-project', 'cold_source_bootstrap_entry_packer-flat-v1', 'cold_source_bootstrap_entry_packer-v1-filter')
EXPECTED_PRODUCTS = ('hia-source-contract', 'tmp-build-entry-packer', 'tmp-build-entry-policy', 'tmp-cold-sha256-flat', 'tmp-source-bootstrap-entry-packer', 'tmp-source-bootstrap-entry-policy')
# Exact current declaration domains; the complete source snapshot is broader.
CURRENT_NDU_INPUTS = {'docs/HIA_NATIVE_NDU_EVALUATOR_QUALIFICATION.json': {'bytes': 9964,
                                                      'sha256': '3490bccebce7cb0dbd484bf6f47c3dc31f99ae06d5e95e27a06a6f0944427edd'},
 'docs/HIA_NATIVE_NDU_EVALUATOR_RECIPE.json': {'bytes': 4778,
                                               'sha256': 'ad1c64521d9a99fce1512dd233e4019218d4026801d9c320bededeeaeaa31d09'},
 'examples/hia_bootstrap/agent_binary64.hepta': {'bytes': 43375,
                                                 'sha256': 'e0d7095abb649dd5f043bba8b6ee92bd7a841a78cae362ff652f1b0c942acb6a'},
 'examples/hia_bootstrap/agent_binary64_format.hepta': {'bytes': 50025,
                                                        'sha256': '911f7613e47197b91ffb7afea9d7adc77602f999aa8d45fc53592f9310b2b421'},
 'examples/hia_bootstrap/background_optimizer_freeze.hepta': {'bytes': 286446,
                                                              'sha256': 'dae5919eeec287d6b7867099f5ffe5168ff8eef6ac7484c4aae6253a462438be'},
 'examples/hia_bootstrap/background_optimizer_json_capture.hepta': {'bytes': 155832,
                                                                    'sha256': '63785d2131b898e45586eb72eb2952daad073a5d48029a9f9c6193ae0d254ff3'},
 'examples/hia_bootstrap/background_optimizer_structure.hepta': {'bytes': 191602,
                                                                 'sha256': '662db0f84d1899954077d0654402cc1868ee3a930e2cd10676d98ad5516a7978'},
 'examples/hia_bootstrap/bounded_unroll_interface.hepta': {'bytes': 190265,
                                                           'sha256': '0ecb1cf323b87fe322dddb51cab4d2aa6a2c28c9623e711042f6a5d7ce2e5046'},
 'examples/hia_bootstrap/bounded_unroll_receipt.hepta': {'bytes': 345980,
                                                         'sha256': 'aec653959eac0d99ade2823ab08b98cb7555aa7db5bb35ff1c0e233baefa9ec3'},
 'examples/hia_bootstrap/bounded_unroll_solver.hepta': {'bytes': 82467,
                                                        'sha256': '5eb6c5cf8162cf48ada2ff6e7248f2d993d4ddc8972c96ee0b345290f300b96f'},
 'examples/hia_bootstrap/bounded_unroll_transform.hepta': {'bytes': 308910,
                                                           'sha256': '87617c24c920fc5ae28d43eb11c103f982195d320611c8fed1839bceb8f08078'},
 'examples/hia_bootstrap/bounded_unroll_workflow.hepta': {'bytes': 112371,
                                                          'sha256': 'f9e8ddd86bd252eb66f369b678f23fb7c5e493ed809525534cc1582196c3b581'},
 'examples/hia_bootstrap/cnf.hepta': {'bytes': 464347,
                                      'sha256': '35458bb2e81bb2262172b465db79626e6da871abf139107e8c6d18c1fdaf9e7c'},
 'examples/hia_bootstrap/core_admission.hepta': {'bytes': 449947,
                                                 'sha256': '43bc2e8bb490f50327427b760d0ffd5d4367cbc286bd1080e1f266ef8be5d8e3'},
 'examples/hia_bootstrap/evaluate_reference_wire.hepta': {'bytes': 335455,
                                                          'sha256': '5523b76f7d33f6392a1e362d6cf23eb751cad3cc4f2111ee5e862a2c69f87489'},
 'examples/hia_bootstrap/general_call_cnf.hepta': {'bytes': 416699,
                                                   'sha256': '75235b250357625c032f21e976b0c71f82da56686a66c30cdb1d6e0cd7c83a6e'},
 'examples/hia_bootstrap/general_cnf.hepta': {'bytes': 375940,
                                              'sha256': 'cfa0efc88f6ba4d27fb53786c1b0e7cb372051c85f41e5159af97bd21e66d404'},
 'examples/hia_bootstrap/json_canonical.hepta': {'bytes': 113760,
                                                 'sha256': 'a04967ccb25f17dc90c65b14acf7a9a5d4af812c15375404fe5fb761c271b092'},
 'examples/hia_bootstrap/multiversion_background_payload.hepta': {'bytes': 61590,
                                                                  'sha256': '58b1ea0ec97e0d5e7e88118dfd6fb076218bc9df736a1afe889acb89d115591f'},
 'examples/hia_bootstrap/multiversion_prepare_process.hepta': {'bytes': 129245,
                                                               'sha256': 'da2082de342ae77e36eb6c374c9c4d77160b6489b0e14fe24380b932c5860ec9'},
 'examples/hia_bootstrap/multiversion_proof_graph.hepta': {'bytes': 227439,
                                                           'sha256': '11dac39ff134cb913f0b92ca7e3def515be9b53c6bedf1a141bd72dd2e758b9f'},
 'examples/hia_bootstrap/native_call_closure_graph.hepta': {'bytes': 265576,
                                                            'sha256': '6c0376ed7c77a53e408202a806c879e0d82a9b23d4bd6cf1f2580fe5a5103998'},
 'examples/hia_bootstrap/native_call_graph_linker.hepta': {'bytes': 65596,
                                                           'sha256': '7c9fe8d29623d966f4c45ecf73fb7fe96051947311a47800b9fe687433813fbd'},
 'examples/hia_bootstrap/native_call_proof_packer.hepta': {'bytes': 26501,
                                                           'sha256': 'cd7c8978dfba93b259ec659d9ec69ea9476411ef43ef7dfe5d559c7acfc70676'},
 'examples/hia_bootstrap/native_call_proof_policy.hepta': {'bytes': 425695,
                                                           'sha256': '29ea0ae86e834389770b3d0e39bdfe28d025fb3295fd96f3e63755e57e3b89b2'},
 'examples/hia_bootstrap/native_filter_packer.hepta': {'bytes': 14265,
                                                       'sha256': '63ec799f8b427e089c2a66bc345c1ca1ed6b022c12e6af5bfebd6953d66b4c2d'},
 'examples/hia_bootstrap/native_path_resolve.hepta': {'bytes': 169152,
                                                      'sha256': '60a2258d42356ede3b70aa405becb0bcf15927718fce6f3cdc8321188a93d31c'},
 'examples/hia_bootstrap/native_public_call_proof_receipt.hepta': {'bytes': 445821,
                                                                   'sha256': 'a2dd83c120cead9e8b34fd5158cae72c1dd72f6a8ac08585d9a6b933871ce376'},
 'examples/hia_bootstrap/native_public_proof_json.hepta': {'bytes': 93843,
                                                           'sha256': 'acaf99643b90a2a9d6108d824c2e7f23263c870f25f6e21eca43aaf07a3f014e'},
 'examples/hia_bootstrap/native_public_proof_receipt.hepta': {'bytes': 442692,
                                                              'sha256': '83c1681946cb16010a77ee8a17879cb689e52f456e314729e854f26f3abd8fe6'},
 'examples/hia_bootstrap/native_scalar_proof_hash.hepta': {'bytes': 42570,
                                                           'sha256': '5a373c2a3f35ad17baa48658f84791aadc59df24332efd2b68d5685686f1d18a'},
 'examples/hia_bootstrap/native_scalar_proof_packer.hepta': {'bytes': 26326,
                                                             'sha256': '302ec8499851730a8213fe1beedcfc1f438cebb06f489c699c2460b7c063be89'},
 'examples/hia_bootstrap/native_scalar_proof_policy.hepta': {'bytes': 423307,
                                                             'sha256': 'c6132e6e4d251956086c6e5de2cac49c0fea40a09ed92f8790b25ab58af5063c'},
 'examples/hia_bootstrap/ndu_evaluator.hepta': {'bytes': 367661,
                                                'sha256': '310489853d91e0c92ab8ad2067a00a4a8eeb9c5b39fa91f492e2d7962e45e1d1'},
 'examples/hia_bootstrap/ndu_evaluator_debug.hepta': {'bytes': 168780,
                                                      'sha256': '5b28bb82bceb75756c4d3ffca19d721e2f34f56b45fdcb90cdb441bb40cb6db0'},
 'examples/hia_bootstrap/ndu_evaluator_number.hepta': {'bytes': 138850,
                                                       'sha256': '75ee094b8e1532dd3f59991739e1d53f3cd3a1bbf633a4721881fc9cbd9b71c9'},
 'examples/hia_bootstrap/ndu_evaluator_packer.hepta': {'bytes': 29689,
                                                       'sha256': '89ce0355eb32f7100eee7dc454807e877b8a4dc4949354f9b98da8f028659ec0'},
 'examples/hia_bootstrap/ndu_evaluator_transport.hepta': {'bytes': 98924,
                                                          'sha256': '13de51360d17a2e35bee3e85633895281d8d944000645fd58dbb18c6b2147e0d'},
 'examples/hia_bootstrap/ndu_evaluator_unicode.hiadat': {'bytes': 7352,
                                                         'sha256': 'c80193ba6c434cd1f5b0e28108d0ab65f9af8acaace8a005109cd4cab2dbc3ae'},
 'examples/hia_bootstrap/ndu_rank_admission.hepta': {'bytes': 204406,
                                                     'sha256': '658f98feb744e0689f0a7874cece1e30d9f4eb4b399a551012d19572d8c3f21e'},
 'examples/hia_bootstrap/ndu_rank_binding.hepta': {'bytes': 204677,
                                                   'sha256': '54b61875b8113c99a420c864732bf999a631fd35dba4d8be3d1320b3d54c806f'},
 'examples/hia_bootstrap/ndu_rank_canonical.hepta': {'bytes': 152933,
                                                     'sha256': 'b69afb7c3637a5c06c59d3673813b5f4f8fdd26d5ac1e164ce80ccd5fb0f02ff'},
 'examples/hia_bootstrap/ndu_rank_clock_budget.hepta': {'bytes': 19776,
                                                        'sha256': '64925ff7fe551be2352cc2c54a840d348c77f604a4475f60500f31c55741d3ce'},
 'examples/hia_bootstrap/ndu_rank_context_payload_packer.hepta': {'bytes': 26269,
                                                                  'sha256': 'd60546c16c0d89006fbb6c36d6e0b115f87841ce6942c6bd83a28568a8f3e43a'},
 'examples/hia_bootstrap/ndu_rank_context_records.hepta': {'bytes': 112687,
                                                           'sha256': '4dbc7319d62217e7d3c43589f0f705b303b5313a4a352ba64c2d5152d79beaaf'},
 'examples/hia_bootstrap/ndu_rank_context_records_packer.hepta': {'bytes': 41316,
                                                                  'sha256': '145fa13bda04fddf796724597d27c353f4b3b39cfd0fd7a8b987f846582b5e24'},
 'examples/hia_bootstrap/ndu_rank_cost.hepta': {'bytes': 25053,
                                                'sha256': '7183f16c2121fb4fe1bd70a0adfff76d7753f812ccf9c3e512e28f3b1dc8948a'},
 'examples/hia_bootstrap/ndu_rank_engine_packer.hepta': {'bytes': 92324,
                                                         'sha256': 'a0424e50a6c1e3f944bf3fdcbc52a97ac1b9fcf1e173d47ce7335244c0dc3abe'},
 'examples/hia_bootstrap/ndu_rank_json.hepta': {'bytes': 107493,
                                                'sha256': 'febffbd5f6a98a7a95d9edf2e747f1b2e43fce47d779b5994875e03e2f6500af'},
 'examples/hia_bootstrap/ndu_rank_main.hepta': {'bytes': 367526,
                                                'sha256': 'f0dfe34ab470daf657aaca3f158ea790acab2dcab6c85c441093eb2298f6032d'},
 'examples/hia_bootstrap/ndu_rank_native_owner.hepta': {'bytes': 138198,
                                                        'sha256': 'bad1a84f24453178cb7a77bd2af3a82fe249ebf08aad74e6bbd05514089af53a'},
 'examples/hia_bootstrap/ndu_rank_native_owner_error.hepta': {'bytes': 222909,
                                                              'sha256': '1fff2f746a4c91a82ace7cc57a1d0ef12f000af81a51009676e58bbcaea91d55'},
 'examples/hia_bootstrap/ndu_rank_native_owner_error_packer.hepta': {'bytes': 3421,
                                                                     'sha256': '7b0bb170416eefe7741c01edf4bc3c47622215814b78906f0e89c14db71ef961'},
 'examples/hia_bootstrap/ndu_rank_native_owner_identity.hepta': {'bytes': 258018,
                                                                 'sha256': '57a4cd782dad8fdaef758a91d311b572bcba886da9ca8a7424df15af1f6bf0e7'},
 'examples/hia_bootstrap/ndu_rank_native_owner_json.hepta': {'bytes': 92672,
                                                             'sha256': 'f665a5e37e7f24289e593a372beaf2d446bfeb835d7c2dafa894a879674d802a'},
 'examples/hia_bootstrap/ndu_rank_native_owner_packer.hepta': {'bytes': 46484,
                                                               'sha256': '5b7722b5889ef0e073e5727c2d8b10fa9a135cdc95ab2d2a1f39364d9af9848c'},
 'examples/hia_bootstrap/ndu_rank_native_owner_pump.hepta': {'bytes': 103493,
                                                             'sha256': '1cb6c0a33ed2ce6a3d6ea499d65994e799fbb33485d2ef34e25da29bd8031955'},
 'examples/hia_bootstrap/ndu_rank_process_current.hepta': {'bytes': 147575,
                                                           'sha256': '5a87c7ac5a5a80d4c91fe30dad6a72ad61ef9081672e03af31783243353cdf9d'},
 'examples/hia_bootstrap/ndu_rank_proof_facade.hepta': {'bytes': 342612,
                                                        'sha256': 'aec73a6c670531b6f6b0018696095f77bb200a9468fb0be5d8b1a4df1ea99305'},
 'examples/hia_bootstrap/ndu_rank_proof_facade_packer.hepta': {'bytes': 53238,
                                                               'sha256': '5e81e0fde4126fb18b2760f59642f37250f0aa7199374bcc94a0759384ce05cd'},
 'examples/hia_bootstrap/ndu_rank_report.hepta': {'bytes': 325246,
                                                  'sha256': 'e939322d06d1436930722c7a4eace9657ab8143b0b2ea0822ea9393b80a84748'},
 'examples/hia_bootstrap/ndu_rank_selection.hepta': {'bytes': 233224,
                                                     'sha256': '0f47c4cf059720b3607f0d90c2a15460b755a22934d813b1c445af4445e137d4'},
 'examples/hia_bootstrap/ndu_rank_sha_stream_private.hepta': {'bytes': 77034,
                                                              'sha256': '82ee9d89e907fc9a0a2a806d11dc3d679009b9c1d96d8aea5272e5b1229d27af'},
 'examples/hia_bootstrap/ndu_rank_snapshot.hepta': {'bytes': 62409,
                                                    'sha256': '43e6233594631c10171ab1060c9dcdc3789d6a239593965b0bbb13fffa5e3105'},
 'examples/hia_bootstrap/ndu_rank_source_kit_packer.hepta': {'bytes': 23194,
                                                             'sha256': 'bf2c6448a29921a57f85de292712aa38b03e824d492ab6aa8505bd882c25f6cf'},
 'examples/hia_bootstrap/ndu_rank_tasks_current.hepta': {'bytes': 103843,
                                                         'sha256': 'a91103accf2ec31675820e62a34c2eac2a90f126559e19fb36459dc0e458f7ca'},
 'examples/hia_bootstrap/ndu_rank_threshold_00.hiadat': {'bytes': 1000000,
                                                         'sha256': 'f0c400cd0df041f65922fa66ad2ab305dea0e66ab65c1751de4396b32dd940fc'},
 'examples/hia_bootstrap/ndu_rank_threshold_01.hiadat': {'bytes': 1000000,
                                                         'sha256': '78aeddfe1d0e8b8939452165e5e169fad65e949b783a9bbf6c35adb6052dd984'},
 'examples/hia_bootstrap/ndu_rank_threshold_02.hiadat': {'bytes': 1000000,
                                                         'sha256': 'fbff7a02376856d9250cd31d7dc1d43ca10c0d7665600b17ded9936ef5f362cf'},
 'examples/hia_bootstrap/ndu_rank_threshold_03.hiadat': {'bytes': 1000000,
                                                         'sha256': 'b9fe7d1fafb5360c941345fc048ef771c0c97b5c23d4afe146cee6a93c23e78a'},
 'examples/hia_bootstrap/ndu_rank_threshold_04.hiadat': {'bytes': 1000000,
                                                         'sha256': '92fd058a0ea216f236b76bf3e594a48851ecf85b9b453667f607ba2ea4a215cb'},
 'examples/hia_bootstrap/ndu_rank_threshold_05.hiadat': {'bytes': 1000000,
                                                         'sha256': '37f11de4a5dc76736b5b790a6323a0dce5900839ee272a7e96c139f4eb6f3289'},
 'examples/hia_bootstrap/ndu_rank_threshold_06.hiadat': {'bytes': 1000000,
                                                         'sha256': 'd7ac592f31705bc00271e325d51075b5d5b136d0108d4d14932eb568ddd9ab9f'},
 'examples/hia_bootstrap/ndu_rank_threshold_07.hiadat': {'bytes': 1000000,
                                                         'sha256': '691ea3b7433d33a7d40ec107aedc0ae4e1dd71e35b9cdb9476080473e697f194'},
 'examples/hia_bootstrap/ndu_rank_threshold_08.hiadat': {'bytes': 1000000,
                                                         'sha256': '547667cbee2d9cb8f43e174c3072a620e75f5ff195aebb02d1a37d6ad5ccfb87'},
 'examples/hia_bootstrap/ndu_rank_threshold_09.hiadat': {'bytes': 1000000,
                                                         'sha256': 'd882a14a1f86e080898f1fd7c93bc46c451d8ed64af60949025f120fc6f8c0b8'},
 'examples/hia_bootstrap/ndu_rank_threshold_10.hiadat': {'bytes': 100891,
                                                         'sha256': 'a387cf1f28a6d821f0f38d6f765544f36fd3f8a971601548f3735f75ca7db8ff'},
 'examples/hia_bootstrap/ndu_rank_unchanged.hepta': {'bytes': 74037,
                                                     'sha256': '76d325e5f11fdf3aac830618e99e5a80b8afe5d1b1e6fe4ddbd610152820ba30'},
 'examples/hia_bootstrap/public_proof_typed.hepta': {'bytes': 11400,
                                                     'sha256': '7595a008a89b9a19d8f5608a70a888d9a90ec6c1e7fb6250e56147f0207dc414'},
 'examples/hia_bootstrap/public_proof_values.hepta': {'bytes': 85982,
                                                      'sha256': '8842ecea7565c24bf067aa0a16b9d9e87b10b120ce95ff383720b8df0b36946d'},
 'examples/hia_bootstrap/scalar_reference.hepta': {'bytes': 192296,
                                                   'sha256': '44d8be8654fb415d3426f0d82f4812d8b1d5ceaf1cfaf627a016cab42fd7c999'},
 'examples/hia_bootstrap/selfhost.hepta': {'bytes': 477501,
                                           'sha256': '18382c05e9ec42e0fdad06f03be6c4aacfd164dbd190b0a6b8a35a11df93dd23'},
 'examples/hia_bootstrap/sha256_stream.hepta': {'bytes': 31728,
                                                'sha256': '80df3148e5dc8df8ab4c43e5d1edd1b4057dcdcffe5a06c3635bfee17a779054'},
 'examples/hia_bootstrap/source_build_packer.hepta': {'bytes': 23189,
                                                      'sha256': '7e57561ac5623e662b86549bdcf02c673f1192aadedebb69a7344b0f51616d69'},
 'examples/hia_bootstrap/source_ndu_rank_pack.hepta': {'bytes': 23159,
                                                       'sha256': 'b4db116b5cc8ad2d2779f88d7694c0ab6d3c752eb708f5e7369d55fbd689a57d'},
 'examples/hia_bootstrap/source_ndu_rank_release_kit.hepta': {'bytes': 99474,
                                                              'sha256': '55ebff83aaef4d6c71528836faeceab4098ffd461dc797e646b1261ed73ddc48'},
 'examples/hia_bootstrap/source_release_kit.hepta': {'bytes': 99472,
                                                     'sha256': 'c7f634307652438f8fa4ded55d6a16fd018adb74b77526de49bdfaefd21c962b'},
 'tools/hia_ndu_evaluator_join.S': {'bytes': 1425,
                                    'sha256': '970ea7d9821f54941ec0db2f9946c547e6b550c17171500f09cb711c77df7103'},
 'tools/hia_ndu_evaluator_syscalls.S': {'bytes': 2428,
                                        'sha256': 'd3f354e8b02f65d47fe3844baa4327743f821edf77edf0aa79a21844d114332c'}}
CURRENT_PRESEED_INPUTS = {'examples/hia_bootstrap/cold_build_entry.hepta': {'bytes': 427812,
                                                   'sha256': '8384e2d9a88958b33b4e30be36de58d81562a4843023d26a62ae65a790f3c71d'},
 'examples/hia_bootstrap/cold_build_entry_packer.hepta': {'bytes': 26815,
                                                          'sha256': '13fbecda8df44d6baa0524e7cf200ad9d3da9c481f48cbc86c6e26834d428326'},
 'examples/hia_bootstrap/cold_qualification_driver.hepta': {'bytes': 386764,
                                                            'sha256': 'c1b38b792e50de452ad26e34e01f6fcaeceeac9741b7bdac9563b3843bd9d058'},
 'examples/hia_bootstrap/cold_qualification_driver_packer.hepta': {'bytes': 21675,
                                                                   'sha256': 'ef03ea3c8ba5d4f2beb9140f5363b8d2f2afe94f0d943ba4eab527c4a33e741a'},
 'examples/hia_bootstrap/cold_replay_owner.hepta': {'bytes': 142391,
                                                    'sha256': '20f77455c9890c377da01ab215b11b8bfaf9e11c5f5cbacb42184f70d62ea3c4'},
 'examples/hia_bootstrap/cold_replay_owner_packer.hepta': {'bytes': 18767,
                                                           'sha256': '38042b0e5789148bd36155d59e986d6a09c5a0821b80755639b968fcb84ab4fc'},
 'examples/hia_bootstrap/cold_sha256_alias_packer.hepta': {'bytes': 9032,
                                                           'sha256': '71e4d062e30c03d436ed1b7651652331b3dc5030929d02c69caeb485623274f7'},
 'examples/hia_bootstrap/cold_sha256_nonalias_rolling.hepta': {'bytes': 57761,
                                                               'sha256': '4f357a9d36c14aad381b9b35440fae48f7f656251954d576ad4487660f0fa6a0'},
 'examples/hia_bootstrap/cold_sha256_stream.hepta': {'bytes': 73499,
                                                     'sha256': 'd2edf6e888abc06ae9dae60ee36f84772d5f9b49b52a40d0dc510265acbf955f'},
 'examples/hia_bootstrap/cold_source_bootstrap_entry.hepta': {'bytes': 433463,
                                                              'sha256': '93f60d8015e92b3b7ace51c0d3a7354b236daa77af4c54ccc8d75a0d71e00fb7'},
 'examples/hia_bootstrap/cold_source_bootstrap_entry_packer.hepta': {'bytes': 26826,
                                                                     'sha256': '9f81a2b07e0aa89c9725e70eb967c7171ab26ea6e9e4d64a7882b321ec77b2a1'},
 'examples/hia_bootstrap/seed_backend_filter_packer.hepta': {'bytes': 14278,
                                                             'sha256': 'f41a8c261e8e0fee158b7c932745249f64a9190cba8f00eb2266ace0259c2633'},
 'examples/hia_bootstrap/seed_cold_bulk_word_backend.hepta': {'bytes': 177218,
                                                              'sha256': '33732eea6047b6a6289dc9d9f8cd4844036fc18206c9ae85967b50eab6e6b4f5'},
 'examples/hia_bootstrap/seed_cold_endian_shift_backend.hepta': {'bytes': 178161,
                                                                 'sha256': '3779169e35d69f5a4bb081fd95b0fa9a7b539ed4e2fd850f644940cbdd46b166'},
 'examples/hia_bootstrap/seed_word_backend.hepta': {'bytes': 122554,
                                                    'sha256': 'dd4f080c48475fa10ac069b94991bf43b265a658a335039240db692c51d85329'},
 'examples/hia_bootstrap/source_contract_generate.hepta': {'bytes': 107617,
                                                           'sha256': '3e5d2eac075e0ab85ac22fa8cd1bde0c34ca9635d0cc520affe8db81504561ff'},
 'tools/generate_hia_cold_qualification_driver.py': {'bytes': 52046,
                                                     'sha256': '9911b68616cf474077bafac7320b308bdea92eb4ac9895cb63e1a38c4c405b54'},
 'tools/generate_hia_cold_replay_owner.py': {'bytes': 28345,
                                             'sha256': 'cc5a678d05c20cbf4e835ca3209dc4774f8bbccfd2bce2157a822ddec89428b1'},
 'tools/hia_cold_owner_source_root.py': {'bytes': 14452,
                                         'sha256': '191bdc0c5608fb0976d8c64c9e7f5cc82d2263936ae79a660e93b9ae10520286'},
 'tools/hia_cold_raw_index_samples.py': {'bytes': 5582,
                                         'sha256': 'cf3e928b06f48f0f8bb31efdf4e66edb9049efbd67ec7e0a8d8ff37d11a2f525'},
 'tools/hia_cold_replay_owner_syscalls.S': {'bytes': 2997,
                                            'sha256': 'fb9ee2f05627c6e5c59f51cc9c2f0c3bac8cbbad0764d0a46be8b07ff378a55e'},
 'tools/hia_native_cold_preseed.py': {'bytes': 17142,
                                      'sha256': '60b2c24d6a7592f38cfde3d2c4dd08acfaecd9255401344706ab3c1118e83bdb'}}
if not (type(HEAD) is str and re.fullmatch('[0-9a-f]{40}', HEAD)
        and type(TREE) is str and re.fullmatch('[0-9a-f]{40}', TREE)
        and type(SOURCE_COUNT) is int and SOURCE_COUNT > 0
        and type(SOURCE_BYTES) is int and SOURCE_BYTES > 0):
    raise ValueError('final exact emit64/raw32 source is unbound; no product may run')
if OUT.exists() or TMP.exists():
    raise ValueError('unique preparation evidence and temporary directories must be absent')
os.umask(0o022)
OUT.mkdir(mode=0o700, parents=True)
TMP.mkdir(mode=0o700)
SUPPLIER.mkdir(mode=0o700)
os.environ['TMPDIR'] = str(TMP)
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
os.environ['PYTHONNOUSERSITE'] = '1'
sys.dont_write_bytecode = True
(OUT / 'DRIVER.py').write_bytes(Path(__file__).read_bytes())
started = time.monotonic()
env = dict(os.environ)
env.pop('HIA_ARTIFACT_TOKEN', None)
env.pop('GITHUB_TOKEN', None)
env.pop('GH_TOKEN', None)
for key in ('PYTHONPATH', 'PYTHONHOME', 'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE',
            'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES'):
    env.pop(key, None)
env.update(PYTHONDONTWRITEBYTECODE='1', GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1',
           GIT_TERMINAL_PROMPT='0', GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null',
           TMPDIR=str(TMP))


report = {'schema': 'hepta.audit.emit64-raw32-final-same-head-normal.v1',
    'status': 'RUNNING', 'source': str(SOURCE), 'source_head': HEAD, 'before_source_tree': TREE,
    'ndu_construction_profile': PROFILE, 'source_phase_recipe_profile': SOURCE_PHASE_PROFILE,
    'qualification_factory_profile': FACTORY_PROFILE, 'reference_vm_profile': REFERENCE_VM_PROFILE,
    'source_control_tests_reexecuted': False,
    'fresh_preseed_attempted': False, 'fresh_preseed_passed': False,
    'native_preparation_attempted': False, 'prior_preseed_execution_reused': False,
    'core_component_profile': CORE_COMPONENT_PROFILE, 'core_pipeline_profile': CORE_PIPELINE_PROFILE,
    'private_header_profile': PRIVATE_HEADER_PROFILE,
    'native_budgeted_profile': NATIVE_BUDGETED_PROFILE,
    'optimized_source_profile': OPTIMIZED_SOURCE_PROFILE,
    'development_source_authoring': True,
    'final_same_head_zero_delta_qualified': False,
    'outer_historical_descendant_inventory_complete': False,
    'old_physical_identity_reused': False,
    'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    'prior_qualification_transferred': False, 'calls': [],
    'limits': {'original_native_preseed_invocation_seconds': 30, 'original_module_seconds': 120,
               'original_contract_producer_seconds': 30, 'outer_preseed_seconds': 600,
               'outer_preparation_seconds': 600, 'term_wait_seconds': 3, 'kill_wait_seconds': 3}}
before = None
runner_before = None
captured = {}
source_physical_before = {}
allowed = set()
authority_raw = None
fresh_seed = None

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def git_at(directory, *args, data=None, timeout=30):
    result = subprocess.run(['/usr/bin/git', '--no-replace-objects', '-C', str(directory), *args],
        input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=timeout)
    assert result.returncode == 0, (args, result.stderr.decode(errors='replace'))
    return result.stdout


def git(*args, **kwargs):
    return git_at(SOURCE, *args, **kwargs)


def save():
    (OUT / 'RESULT.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')


def state(directory):
    return {'head': git_at(directory, 'rev-parse', 'HEAD').decode().strip(),
            'head_tree': git_at(directory, 'rev-parse', 'HEAD^{tree}').decode().strip(),
            'index': pin(git_at(directory, 'ls-files', '--stage', '-z')),
            'status': git_at(directory, 'status', '--porcelain=v1').decode()}


def stamp(value):
    return (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns,
            value.st_ctime_ns, value.st_mode, value.st_nlink)


def ordinary(path):
    path = Path(path)
    assert path.is_absolute() and not any(p.is_symlink() for p in (path, *path.parents)), path
    first = path.lstat()
    assert stat.S_ISREG(first.st_mode) and first.st_nlink == 1, path
    raw = path.read_bytes()
    last = path.lstat()
    assert stamp(first) == stamp(last) and len(raw) == last.st_size, path
    return raw, last


def capture(label, original):
    rows, errors, physical = [], [], {}
    for entry in git('ls-tree', '-r', '-z', '--full-tree', TREE).split(b'\0'):
        if not entry:
            continue
        metadata, name = entry.split(b'\t', 1)
        mode, kind, expected = metadata.decode().split()
        relative = Path(name.decode())
        assert kind == 'blob' and mode in ('100644', '100755')
        assert not relative.is_absolute() and '..' not in relative.parts
        row = {'path': relative.as_posix(), 'mode': mode}
        try:
            raw, info = ordinary(SOURCE / relative)
            assert stat.S_IMODE(info.st_mode) == (0o755 if mode == '100755' else 0o644), relative
            actual = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
            assert not original or actual == expected, relative
            if not original and row['path'] in NORMAL_SAME_BYTES_WRITES:
                assert actual == expected, ('normal same-bytes writer changed content', relative)
            row.update(git_blob=actual, **pin(raw))
            physical[row['path']] = stamp(info)
        except BaseException as error:
            row['error'] = type(error).__name__ + ': ' + str(error)
            errors.append({'path': relative.as_posix(), 'error': row['error']})
        rows.append(row)
    rows.sort(key=lambda row: row['path'])
    assert len(rows) == SOURCE_COUNT
    unknown = [raw.decode() for raw in git('ls-files', '--others', '-z').split(b'\0') if raw]
    raw = (json.dumps(rows, sort_keys=True, indent=2) + '\n').encode()
    (OUT / (label + '.json.gz')).write_bytes(gzip.compress(raw, mtime=0))
    physical_raw = canonical(physical)
    physical_packed = gzip.compress(physical_raw, mtime=0)
    physical_name = label + '_PHYSICAL.json.gz'
    with (OUT / physical_name).open('xb') as stream:
        stream.write(physical_packed)
    physical_changes = []
    if original:
        assert not source_physical_before
        source_physical_before.update(physical)
    else:
        if set(physical) != set(source_physical_before):
            errors.append({'path': None, 'error': 'complete physical source inventory differs'})
        for name, actual in sorted(physical.items()):
            previous = source_physical_before.get(name)
            if actual != previous:
                same_bytes_rewrite = (name in NORMAL_SAME_BYTES_WRITES and previous is not None
                    and all(actual[i] == previous[i] for i in (0, 1, 2, 5, 6)))
                physical_changes.append({'path': name, 'before': previous, 'after': actual,
                    'declared_output_domain': name in allowed,
                    'declared_same_bytes_write_domain': name in NORMAL_SAME_BYTES_WRITES,
                    'same_bytes_metadata_change_admitted': same_bytes_rewrite})
                if name not in allowed and not same_bytes_rewrite:
                    errors.append({'path': name, 'error': 'source physical identity changed outside normal output domain'})
    record = {'path': label + '.json.gz', 'files': len(rows), 'errors': errors,
              'unknown': unknown, 'source_bytes': sum(row.get('bytes', 0) for row in rows), **pin(raw),
              'physical_source': {'path': physical_name, 'files': len(physical), **pin(physical_raw),
                                  'compressed': pin(physical_packed), 'changes': physical_changes,
                                  'fields': ['dev', 'ino', 'bytes', 'mtime_ns', 'ctime_ns', 'mode', 'nlink']}}
    if original:
        assert not errors and not unknown and record['source_bytes'] == SOURCE_BYTES
    return rows, record


def retain(path, expected=None, *, identity=True):
    raw, info = ordinary(path)
    if expected is not None:
        assert pin(raw) == {key: expected[key] for key in ('bytes', 'sha256')}, path
    value = {'pin': pin(raw), 'stamp': stamp(info), 'physical_identity_required': identity}
    if str(path) in captured:
        assert value == captured[str(path)], path
    captured[str(path)] = value
    return raw


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def blob(raw, kind='blob'):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def runner_snapshot(label):
    head = git_at(AUDIT, "rev-parse", "HEAD").decode().strip()
    require(re.fullmatch(r"[0-9a-f]{40}", head) is not None
            and head == os.environ.get("GITHUB_SHA"), "runner HEAD differs from the triggering commit")
    commit = git_at(AUDIT, "cat-file", "commit", head)
    require(blob(commit, "commit") == head, "runner commit bytes differ")
    rows = {}
    for entry in git_at(AUDIT, "ls-tree", "-r", "-z", "--full-tree", "HEAD").split(b"\0"):
        if not entry:
            continue
        metadata, path = entry.split(b"\t", 1)
        mode, kind, expected = metadata.decode().split()
        name = path.decode()
        require(name in RUNNER_FILES and mode == "100644" and kind == "blob",
                "runner tree has an extra workflow or source file")
        raw, info = ordinary(AUDIT / name)
        require(stat.S_IMODE(info.st_mode) == 0o644 and blob(raw) == expected,
                "runner file mode or complete Git bytes differ")
        rows[name] = {**pin(raw), "git_blob": expected, "git_mode": mode}
        if label == "RUNNER_BEFORE":
            target = OUT / "runner" / name
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            target.write_bytes(raw)
    require(set(rows) == set(RUNNER_FILES), "runner tree is not the exact two-file runner")
    require(git_at(AUDIT, "status", "--porcelain=v1") == b""
            and git_at(AUDIT, "ls-files", "--others", "-z") == b"", "runner checkout is dirty")
    value = {"head": head, "tree": git_at(AUDIT, "rev-parse", "HEAD^{tree}").decode().strip(),
             "commit": pin(commit), "files": rows,
             "index": pin(git_at(AUDIT, "ls-files", "--stage", "-z"))}
    (OUT / (label + ".json")).write_bytes(canonical(value))
    return value


def setup_runner():
    require(sys.platform == "linux" and sys.version_info[:2] == (3, 12) and platform.machine() == "x86_64",
            "this source observation requires the declared Linux CPython 3.12 runner")
    require(os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("GITHUB_EVENT_NAME") == "push"
            and os.environ.get("GITHUB_REF") == "refs/heads/" + RUNNER_BRANCH
            and os.environ.get("GITHUB_RUN_ATTEMPT") == "1",
            "not the first push attempt on the dedicated runner branch")
    require(not SOURCE.is_relative_to(AUDIT) and not AUDIT.is_relative_to(SOURCE)
            and not OUT.is_relative_to(SOURCE) and not TMP.is_relative_to(SOURCE)
            and not OUT.is_relative_to(AUDIT) and not TMP.is_relative_to(AUDIT),
            "runner, product and writable evidence must be separate")
    require(Path(__file__).absolute() == AUDIT / "observe_native_prepare.py",
            "observer was not loaded from the runner checkout")
    available = sorted(os.sched_getaffinity(0))
    require(bool(available), "runner has no allowed CPU")
    selected_cpu = available[0]
    os.sched_setaffinity(0, {selected_cpu})
    require(os.sched_getaffinity(0) == {selected_cpu}, "actual single-CPU affinity was not applied")
    original_nice = os.getpriority(os.PRIO_PROCESS, 0)
    if original_nice < 10:
        os.nice(10 - original_nice)
    report["environment"] = {
        "provider": "GitHub Actions",
        "runner_os": os.environ.get("RUNNER_OS"),
        "runner_arch": os.environ.get("RUNNER_ARCH"),
        "image_os": os.environ.get("ImageOS"),
        "image_version": os.environ.get("ImageVersion"),
        "run_id": os.environ.get("GITHUB_RUN_ID"),
        "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "repository": os.environ.get("GITHUB_REPOSITORY"),
        "trigger_head": os.environ.get("GITHUB_SHA"),
        "python": sys.version,
        "executable": sys.executable,
        "platform": platform.platform(),
        "cpu_affinity_before": available,
        "cpu_affinity_actual": sorted(os.sched_getaffinity(0)),
        "selected_cpu": selected_cpu,
        "logical_cpus": os.cpu_count(),
        "nice_before": original_nice,
        "nice_actual": os.getpriority(os.PRIO_PROCESS, 0),
        "cpu_quota_changed": False,
        "new_memory_limit": None,
        "dependencies": sorted(
            ({"name": item.metadata["Name"], "version": item.version}
             for item in importlib.metadata.distributions()),
            key=lambda item: (item["name"].lower(), item["version"])),
    }
    for name, version in (("jsonschema", "4.26.0"), ("setuptools", "78.1.1"),
                          ("z3-solver", "4.15.4.0")):
        require(importlib.metadata.version(name) == version, "declared dependency version differs: " + name)









def physical_source_snapshot(label, source_rows):
    physical = {}
    for row in source_rows:
        raw, info = ordinary(SOURCE / row['path'])
        require(pin(raw) == {key: row[key] for key in ('bytes', 'sha256')}
                and blob(raw) == row['git_blob'], 'source changed before preseed: ' + row['path'])
        physical[row['path']] = stamp(info)
    data = canonical(physical)
    packed = gzip.compress(data, mtime=0)
    target = OUT / (label + '.json.gz')
    with target.open('xb') as stream:
        stream.write(packed)
    return {'path': str(target), 'files': len(physical), **pin(data),
            'compressed': pin(packed)}

def download_bound_zip(label, declaration, names):
    require(type(declaration) is dict and set(declaration) == {
        'commit', 'path', 'bytes', 'sha256', 'git_blob'}, label + ' transport is UNBOUND')
    require(re.fullmatch(r'[0-9a-f]{40}', declaration['commit']) is not None,
            label + ' transport commit is not fixed')
    path = declaration['path']
    require(type(path) is str and not Path(path).is_absolute()
            and all(part not in ('', '.', '..') for part in path.split('/')),
            label + ' public path is unsafe')
    require(type(declaration['bytes']) is int and 0 < declaration['bytes'] <= 16 * 1024 * 1024,
            label + ' ZIP is outside its bound')
    url = ('https://raw.githubusercontent.com/TrillionniumFoundation/Hepta/' +
           declaration['commit'] + '/' + path)
    with urllib.request.urlopen(urllib.request.Request(url, headers={
            'User-Agent': 'Hepta-fixed-preseed-input-reader'}), timeout=30) as response:
        raw = response.read(declaration['bytes'] + 1)
    require(pin(raw) == {key: declaration[key] for key in ('bytes', 'sha256')}
            and blob(raw) == declaration['git_blob'], label + ' transport bytes differ')
    archive_path = SUPPLIER / (label + '.zip')
    with archive_path.open('xb') as stream:
        stream.write(raw)
    retain(archive_path, declaration)
    root = SUPPLIER / label
    root.mkdir(mode=0o700)
    members = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        require(len(infos) == len(names) and {item.filename for item in infos} == set(names),
                label + ' transport member inventory differs')
        require(sum(item.file_size for item in infos) <= 32 * 1024 * 1024,
                label + ' expanded transport exceeds its bound')
        for item in infos:
            name = item.filename
            require(not item.is_dir() and not item.flag_bits & 1
                    and ((item.external_attr >> 16) & 0o170000) in (0, stat.S_IFREG),
                    label + ' transport contains a nonregular member')
            value = archive.read(item)
            require(len(value) == item.file_size
                    and binascii.crc32(value) & 0xffffffff == item.CRC,
                    label + ' member CRC or length differs')
            target = root / name
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(value)
            os.chmod(target, 0o500 if label == 'original-roots' and name != 'original-roots.json' else 0o400)
            retain(target, pin(value))
            members[name] = {**pin(value), 'git_blob': blob(value)}
    report.setdefault('transport_inputs', {})[label] = {
        'archive': dict(declaration), 'members': members,
        'old_execution_reused': False, 'new_physical_custody': True}
    return root

def project_original_roots():
    names = tuple(row['name'] for row in ROOT_ROWS) + ('original-roots.json',)
    root = download_bound_zip('original-roots', BOUND_INPUTS['root_transport'], names)
    raw = ordinary(root / 'original-roots.json')[0]
    require(pin(raw) == {key: ROOT_RECEIPT_PIN[key] for key in ('bytes', 'sha256')}
            and blob(raw) == ROOT_RECEIPT_PIN['git_blob'], 'complete original root receipt differs')
    original = json.loads(raw)
    require(original['schema'] == 'hepta.hia.native-cold-bootstrap-inputs.v1'
            and original['historical_qualification_reused'] is False
            and [{key: row[key] for key in ('name', 'bytes', 'sha256')}
                 for row in original['bootstrap']] == ROOT_ROWS,
            'fixed original seven root declarations differ')
    require(canonical(original) == raw, 'original root receipt serialization differs')
    selected = deepcopy(original)
    for actual, wanted in zip(selected['bootstrap'], ROOT_ROWS):
        target = root / wanted['name']
        retain(target, wanted)
        actual['path'] = str(target)
    inverse = deepcopy(selected)
    for actual, prior in zip(inverse['bootstrap'], original['bootstrap']):
        actual['path'] = prior['path']
    require(canonical(inverse) == raw, 'seven root locator projection is not completely reversible')
    projected_raw = canonical(selected)
    target = SUPPLIER / 'root-transport-locators.json'
    with target.open('xb') as stream:
        stream.write(projected_raw)
    os.chmod(target, 0o400)
    retain(target, pin(projected_raw))
    report['initial_root_transport'] = {
        'original': {'path': str(root / 'original-roots.json'), **ROOT_RECEIPT_PIN},
        'projected': {'path': str(target), **pin(projected_raw), 'git_blob': blob(projected_raw)},
        'path_fields_changed': 7, 'all_non_path_fields_unchanged': True,
        'complete_inverse_matches_original': True, 'old_qualification_reused': False}
    return target

def validate_fresh_preseed():
    raw = ordinary(PRESEED / 'report.json')[0]
    value = json.loads(raw)
    require(value['schema'] == 'hepta.hia.current-independent-entry-tools.v1'
            and value['passed'] is True and value['source'] == str(SOURCE)
            and value['current_source_pins_preserved'] is True,
            'fresh original preseed did not complete')
    require(all(value[name] is False for name in (
        'whole_cold_qualified', 'whole_native_delivery_qualified',
        'target_or_successor_compiler_used', 'historical_qualification_reused')),
        'fresh preseed has an expanded qualification claim')
    require(value['sources'] == EXPECTED_SEED_SOURCES, 'fresh preseed complete 16 input sources differ')
    require(tuple(row['label'] for row in value['invocations']) == EXPECTED_SEED_CALLS,
            'fresh original 61 invocation inventory differs')
    require(tuple(sorted(value['products'])) == EXPECTED_PRODUCTS,
            'fresh original six inventory products differ')
    require(value['driver']['path'] == str(SOURCE / 'tools/hia_native_cold_preseed.py')
            and pin(ordinary(SOURCE / 'tools/hia_native_cold_preseed.py')[0])
            == {key: value['driver'][key] for key in ('bytes', 'sha256')},
            'fresh preseed author does not belong to actual source')
    require(value['initial_root_receipt']['path'] == str(SUPPLIER / 'root-transport-locators.json')
            and pin(ordinary(SUPPLIER / 'root-transport-locators.json')[0])
            == {key: value['initial_root_receipt'][key] for key in ('bytes', 'sha256')},
            'fresh preseed did not consume the original-root locator manifest')
    require([{key: row[key] for key in ('name', 'bytes', 'sha256')}
             for row in value['historical_bootstrap_inputs']] == ROOT_ROWS,
            'fresh preseed replaced an original root')
    require([row['name'] for row in value['initial_roots']] == [row['name'] for row in ROOT_ROWS],
            'fresh current-root inventory or order differs')
    current_roots = {row['name']: row for row in value['initial_roots']}
    for original in ROOT_ROWS:
        if original['name'] not in ('hia-cold-qualification-driver', 'hia-cold-process-owner'):
            require({key: current_roots[original['name']][key] for key in ('name', 'bytes', 'sha256')}
                    == original, 'one of the five unchanged roots differs')
    for name, expected in value['sources'].items():
        retain(SOURCE / name, expected, identity=False)
    for number, call in enumerate(value['invocations']):
        require(call['returncode'] == 0, 'fresh native preseed invocation failed')
        prefix = PRESEED / 'calls' / ('%03d-' % number + call['label'])
        for suffix, field in (('.stdin.bin', 'input'), ('.stdout.bin', 'stdout'), ('.stderr.bin', 'stderr')):
            retain(prefix.with_suffix(suffix), call[field])
        require(call['stderr'] == pin(b''), 'fresh native preseed emitted stderr')
        executable = Path(call['executable'])
        require(executable.is_relative_to(PRESEED), 'fresh preseed invoked an external executable')
        retain(executable, call['executable_pin'])
    for row in value['historical_bootstrap_inputs'] + value['initial_roots']:
        path = Path(row['path'])
        require(path.is_relative_to(PRESEED), 'fresh preseed root escaped its output')
        retain(path, row)
    for name, row in value['products'].items():
        path = Path(row['path'])
        require(path == PRESEED / 'products' / name, 'fresh preseed product locator differs')
        retain(path, row)
    derivation = value['current_root_derivations']['hia-cold-qualification-driver']
    require(derivation['source_path'] == 'examples/hia_bootstrap/cold_qualification_driver.hepta'
            and derivation['source'] == EXPECTED_SEED_SOURCES[derivation['source_path']]
            and derivation['independent_complete_byte_comparison'] is True
            and derivation['whole_cold_qualification_claimed'] is False,
            'fresh qualification driver construction or full comparison differs')
    require(derivation['product'] == {key: current_roots['hia-cold-qualification-driver'][key]
                                    for key in ('bytes', 'sha256')},
            'fresh driver derivation does not bind the actual current root')
    require(pin(ordinary(SOURCE / 'tools/generate_hia_cold_qualification_driver.py')[0])
            == {key: derivation['independent_reference_author'][key] for key in ('bytes', 'sha256')},
            'fresh driver comparison used a different current author')
    owner_derivation = value['current_root_derivations']['hia-cold-process-owner']
    require(owner_derivation['schema'] == 'hepta.hia.current-owner-root-derivation.v1'
            and owner_derivation['helper_source_head'] == HEAD
            and owner_derivation['native_profile'] == 'v1'
            and owner_derivation['whole_cold_qualification_claimed'] is False
            and all(owner_derivation[name] is True for name in (
                'historical_complete_byte_comparison', 'independent_complete_byte_comparison',
                'native_stdout_selected', 'policy_source_generation_equal', 'unchanged_packer_source'))
            and owner_derivation['product'] == {key: current_roots['hia-cold-process-owner'][key]
                                               for key in ('bytes', 'sha256')},
            'fresh owner construction or complete comparison differs')
    for name, expected in owner_derivation['authoring_inputs'].items():
        retain(SOURCE / name, expected, identity=False)
    retain(PRESEED / 'report.json', pin(raw))
    report['fresh_preseed'] = {'path': str(PRESEED / 'report.json'), **pin(raw),
        'invocations': 61, 'sources': 16, 'inventory_products': 6,
        'initial_roots': 7, 'current_root_derivations': value['current_root_derivations'],
        'whole_cold_qualified': False, 'prior_execution_reused': False}
    report['fresh_preseed_passed'] = True
    return value

def run_fresh_preseed(root_receipt):
    OUT = globals()['OUT'] / 'preseed-owner'
    OUT.mkdir(mode=0o700)
    report['fresh_preseed_attempted'] = True
    save()
    argv = [sys.executable, '-B', '-m', 'tools.hia_native_cold_preseed',
            '--source', str(SOURCE), '--output', str(PRESEED),
            '--root-receipt', str(root_receipt)]
    begin, timed = time.monotonic(), False
    with (OUT / 'stdout').open('xb') as stdout, (OUT / 'stderr').open('xb') as stderr:
        child = subprocess.Popen(argv, cwd=SOURCE, env=env, stdin=subprocess.DEVNULL,
            stdout=stdout, stderr=stderr, start_new_session=True)
        try:
            code = child.wait(timeout=600)
        except subprocess.TimeoutExpired:
            timed = True
            os.killpg(child.pid, signal.SIGTERM)
            try:
                code = child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                code = child.wait(timeout=3)
    try:
        os.killpg(child.pid, 0)
        absent = False
    except ProcessLookupError:
        absent = True
    try:
        waitpid = os.waitpid(-1, os.WNOHANG)
        echild = False
    except ChildProcessError:
        waitpid, echild = None, True
    report['calls'].append({'argv': argv, 'returncode': code, 'timed_out': timed,
        'wall_seconds': time.monotonic() - begin, 'leader_reaped': child.returncode is not None,
        'process_group_absent': absent, 'echild': echild, 'waitpid': waitpid,
        'stdout': pin((OUT / 'stdout').read_bytes()), 'stderr': pin((OUT / 'stderr').read_bytes())})
    save()
    assert code == 0 and not timed and absent and echild


try:
    setup_runner()
    runner_before = runner_snapshot('RUNNER_BEFORE')
    report['runner_before'] = runner_before
    own_raw = ordinary(AUDIT / 'observe_native_prepare.py')[0]
    marker = b'    begin, timed = time.monotonic(), False\n'
    starts = [match.start() for match in re.finditer(re.escape(marker), own_raw)]
    require(len(starts) == 2 and all(pin(own_raw[at:at + 1347]) == {
        key: PREPARATION_OWNER_PIN[key] for key in ('bytes', 'sha256')} for at in starts),
        'the original two 600+3+3 process owner blocks differ')
    report['original_preseed_and_preparation_owner'] = PREPARATION_OWNER_PIN
    report['state_before'] = state(SOURCE)
    require(report['state_before']['head'] == HEAD and report['state_before']['head_tree'] == TREE
            and report['state_before']['status'] == '', 'actual source Git state differs')
    before, report['source_before'] = capture('SOURCE_BEFORE', True)
    authority_raw = ordinary(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')[0]
    require(pin(authority_raw) == NATIVE_AUTHORITY_PIN,
        'actual normal-author authority bytes differ')
    authority = json.loads(authority_raw)
    require(set(authority) == {'paths', 'schema'} and len(authority['paths']) == NATIVE_AUTHORITY_COUNT
            and authority['paths'] == sorted(set(authority['paths'])), 'authority domain differs')
    allowed = set(authority['paths']) | {
        'examples/hia_bootstrap/cold_build_plans/build-plan.json',
        'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json',
        'examples/hia_bootstrap/cold_plans/reference-core.json',
        'examples/hia_bootstrap/cold_plans/reference-exports.json',
        'examples/hia_bootstrap/cold_plans/original-exports.json',
        'examples/hia_bootstrap/cold_plans/modified-exports.json',
        'examples/hia_bootstrap/cold_report_admit.hepta'}
    require(not NORMAL_SAME_BYTES_WRITES.intersection(allowed),
            'same-bytes writers must remain outside the content-output domain')
    for name, expected in SAME_BYTES_WRITE_AUTHOR_PINS.items():
        retain(SOURCE / name, expected)
    report['same_bytes_writer_domain'] = {
        'paths': sorted(NORMAL_SAME_BYTES_WRITES), 'authors': SAME_BYTES_WRITE_AUTHOR_PINS,
        'allowed_changed_stat_fields': ['mtime_ns', 'ctime_ns'],
        'whole_current_bytes_required_unchanged': True,
        'previous_1918_outer_failure_reclassified': False}
    report['authority_before'] = {'path': 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json',
                                  'paths': NATIVE_AUTHORITY_COUNT, **pin(authority_raw)}
    require(len(CURRENT_NDU_INPUTS) == 89 and len(CURRENT_PRESEED_INPUTS) == 22,
            'complete current declared source domains differ')
    for name, expected in {**CURRENT_NDU_INPUTS, **CURRENT_PRESEED_INPUTS}.items():
        retain(SOURCE / name, expected, identity=False)
    report['current_declared_source_domains'] = {
        'ndu': CURRENT_NDU_INPUTS, 'preseed_retained_plus_raw32_helper': CURRENT_PRESEED_INPUTS,
        'entire_transitive_python_dependency_claimed': False,
        'complete_source_snapshot_required': True}
    root_receipt = project_original_roots()
    report['preseed_source_physical_before'] = physical_source_snapshot('PRESEED_PHYSICAL_BEFORE', before)
    first_error = None
    preseed_after_error = None
    try:
        run_fresh_preseed(root_receipt)
        fresh_seed = validate_fresh_preseed()
    except BaseException:
        first_error = sys.exc_info()
    finally:
        try:
            if (PRESEED / 'report.json').is_file():
                partial_raw = ordinary(PRESEED / 'report.json')[0]
                report['original_preseed_terminal_report'] = {
                    'path': str(PRESEED / 'report.json'), **pin(partial_raw)}
        except BaseException:
            preseed_after_error = sys.exc_info()
            report['preseed_report_read_error'] = traceback.format_exc()
        try:
            preseed_after, report['preseed_source_after'] = capture('PRESEED_SOURCE_AFTER', False)
            require(preseed_after == before and state(SOURCE) == report['state_before'],
                    'preseed changed current source bytes or Git state')
            report['preseed_source_physical_after'] = physical_source_snapshot(
                'PRESEED_PHYSICAL_AFTER', preseed_after)
            first_physical = report['preseed_source_physical_before']
            final_physical = report['preseed_source_physical_after']
            require({k: v for k, v in first_physical.items() if k != 'path'} ==
                    {k: v for k, v in final_physical.items() if k != 'path'},
                    'preseed changed actual source physical identity')
            report['preseed_source_unchanged'] = True
        except BaseException:
            if preseed_after_error is None:
                preseed_after_error = sys.exc_info()
            report['preseed_source_after_error'] = traceback.format_exc()
            report['preseed_source_unchanged'] = False
    if first_error is not None:
        raise first_error[1].with_traceback(first_error[2])
    if preseed_after_error is not None:
        raise preseed_after_error[1].with_traceback(preseed_after_error[2])
    report['native_preparation_attempted'] = True
    save()
    argv = [sys.executable, '-B', '-m', 'tools.hia_native_budgeted_core_optimized_prepare',
        '--source', str(SOURCE), '--base', HEAD, '--preseed', str(PRESEED),
        '--output', str(PREPARATION), '--ndu-profile', PROFILE,
        '--source-phase-profile', SOURCE_PHASE_PROFILE,
        '--qualification-factory-profile', FACTORY_PROFILE,
        '--reference-vm-profile', REFERENCE_VM_PROFILE,
        '--core-components-profile', CORE_COMPONENT_PROFILE,
        '--core-pipeline-profile', CORE_PIPELINE_PROFILE,
        '--private-header-profile', PRIVATE_HEADER_PROFILE,
        '--native-budgeted-profile', NATIVE_BUDGETED_PROFILE,
        '--optimized-source-profile', OPTIMIZED_SOURCE_PROFILE]
    begin, timed = time.monotonic(), False
    with (OUT / 'stdout').open('xb') as stdout, (OUT / 'stderr').open('xb') as stderr:
        child = subprocess.Popen(argv, cwd=SOURCE, env=env, stdin=subprocess.DEVNULL,
            stdout=stdout, stderr=stderr, start_new_session=True)
        try:
            code = child.wait(timeout=600)
        except subprocess.TimeoutExpired:
            timed = True
            os.killpg(child.pid, signal.SIGTERM)
            try:
                code = child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                code = child.wait(timeout=3)
    try:
        os.killpg(child.pid, 0)
        absent = False
    except ProcessLookupError:
        absent = True
    try:
        waitpid = os.waitpid(-1, os.WNOHANG)
        echild = False
    except ChildProcessError:
        waitpid, echild = None, True
    report['calls'].append({'argv': argv, 'returncode': code, 'timed_out': timed,
        'wall_seconds': time.monotonic() - begin, 'leader_reaped': child.returncode is not None,
        'process_group_absent': absent, 'echild': echild, 'waitpid': waitpid,
        'stdout': pin((OUT / 'stdout').read_bytes()), 'stderr': pin((OUT / 'stderr').read_bytes())})
    save()
    assert code == 0 and not timed and absent and echild
    raw = (PREPARATION / 'report.json').read_bytes()
    body = json.loads(raw)
    assert body['passed'] and body['source'] == str(SOURCE) and body['base_commit'] == HEAD
    assert body['ndu_construction_profile'] == PROFILE
    assert body['source_phase_recipe_profile'] == SOURCE_PHASE_PROFILE
    assert body['qualification_factory_profile'] == FACTORY_PROFILE
    assert body['reference_vm_profile'] == REFERENCE_VM_PROFILE
    assert body['core_component_profile'] == CORE_COMPONENT_PROFILE
    assert body['core_pipeline_profile'] == CORE_PIPELINE_PROFILE
    assert body['private_header_profile'] == PRIVATE_HEADER_PROFILE
    assert body['native_budgeted_profile'] == NATIVE_BUDGETED_PROFILE
    assert body['optimized_source_profile'] == OPTIMIZED_SOURCE_PROFILE
    assert tuple(row['label'] for row in body['calls']) == EXPECTED_CALL_LABELS
    assert body['native_producer'] == fresh_seed['products']['hia-source-contract']
    assert body['source_count'] == NATIVE_AUTHORITY_COUNT and body['phase_count'] == 60 and body['plan_regeneration_twice_exact']
    require(body['changed_sources'] == [] and body['changed_development_artifacts'] == [],
            'same-HEAD construction preparation changed a native or development input')
    assert not body['whole_cold_qualified'] and not body['whole_native_delivery_qualified']
    assert not body['target_or_successor_compiler_used']
    assert all(row['returncode'] == 0 and row['process_ownership']['preparation_completed']
        and not row['process_ownership'].get('timed_out', False) for row in body['calls'])
    assert pin((SOURCE / 'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()) == body['native_contract']
    report['preparation_report'] = {'path': str(PREPARATION / 'report.json'), **pin(raw)}
    report['native_contract'] = body['native_contract']
    report['native_source_count'] = body['source_count']
    report['normal_preparation_calls'] = len(body['calls'])
    report['native_contract_generated'] = True
    report['status'] = 'PASS'
except BaseException:
    report['status'] = 'FAIL'
    report['error'] = traceback.format_exc()
    traceback.print_exc()
finally:
    post_errors = []
    report['source_modified'] = None
    changes = []
    if before is not None:
        try:
            after, report['source_after'] = capture('SOURCE_AFTER', False)
            assert [row['path'] for row in before] == [row['path'] for row in after]
            changes = [{'path': a['path'], 'before': b, 'after': a}
                       for b, a in zip(before, after) if 'error' not in a and a != b]
            report['changed_sources'] = changes
            for change in changes:
                value = change['after']
                raw = ordinary(SOURCE / value['path'])[0]
                assert pin(raw) == {key: value[key] for key in ('bytes', 'sha256')}
                target = OUT / 'generated' / value['path']
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with target.open('xb') as stream:
                    stream.write(raw)
                os.chmod(target, 0o755 if value['mode'] == '100755' else 0o644)
            report['changed_source_bytes_preserved'] = len(changes)
            after_errors = report['source_after']['errors']
            unknown = report['source_after']['unknown']
            if changes or unknown:
                report['source_modified'] = True
            report['state_after'] = state(SOURCE)
            report['head_index_unchanged'] = all(report['state_before'][key] == report['state_after'][key]
                                                for key in ('head', 'head_tree', 'index'))
            report['source_modified'] = (True if changes or unknown or not report['head_index_unchanged']
                                          else None if after_errors else False)
            report['all_changes_within_original_native_prepare_outputs'] = all(
                row['path'] in allowed for row in changes)
            report['authority_unchanged'] = ordinary(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')[0] == authority_raw
            assert not after_errors and not unknown
            assert report['all_changes_within_original_native_prepare_outputs']
            assert report['head_index_unchanged'] and report['authority_unchanged']
        except BaseException as error:
            post_errors.append({'phase': 'complete-source-after', 'error': repr(error)})
    captured_after = {}
    for path, expected in captured.items():
        try:
            raw, info = ordinary(Path(path))
            actual = {'pin': pin(raw), 'stamp': stamp(info),
                      'physical_identity_required': expected['physical_identity_required']}
            captured_after[path] = actual
            assert actual['pin'] == expected['pin'], path
            assert not expected['physical_identity_required'] or actual['stamp'] == expected['stamp'], path
        except BaseException as error:
            post_errors.append({'phase': 'captured-input-after', 'path': path, 'error': repr(error)})
    report['captured_inputs_before'] = captured
    report['captured_inputs_after'] = captured_after
    report['all_captured_inputs_attempted'] = True
    report['preseed_unchanged'] = (None if str(PRESEED / 'report.json') not in captured else
        not any(row['phase'] == 'captured-input-after' for row in post_errors))
    if runner_before is not None:
        try:
            report['runner_after'] = runner_snapshot('RUNNER_AFTER')
            report['runner_unchanged'] = report['runner_after'] == runner_before
            assert report['runner_unchanged']
        except BaseException as error:
            post_errors.append({'phase': 'runner-after', 'error': repr(error)})
    if (PREPARATION / 'report.json').is_file():
        try:
            raw = ordinary(PREPARATION / 'report.json')[0]
            report['preparation_report'] = {'path': str(PREPARATION / 'report.json'), **pin(raw)}
            report['inner_preparation_passed'] = json.loads(raw)['passed']
        except BaseException as error:
            post_errors.append({'phase': 'original-inner-report', 'error': repr(error)})
    if report['status'] == 'PASS' and not post_errors:
        try:
            env['GIT_INDEX_FILE'] = str(OUT / 'prepared.index')
            git('read-tree', TREE)
            for row in changes:
                value = row['after']
                actual_blob = git('hash-object', '-w', '--', value['path']).decode().strip()
                assert actual_blob == value['git_blob']
                git('update-index', '--add', '--cacheinfo', value['mode'], actual_blob, value['path'])
            report['prepared_tree'] = git('write-tree').decode().strip()
        except BaseException as error:
            post_errors.append({'phase': 'prepared-tree', 'error': repr(error)})
        finally:
            env.pop('GIT_INDEX_FILE', None)
    if post_errors:
        report['status'] = 'FAIL'
    report['postflight_errors'] = post_errors
    report['wall_seconds'] = time.monotonic() - started
    save()
    print(json.dumps({key: report.get(key) for key in (
        'status', 'source_head', 'before_source_tree', 'prepared_tree', 'native_source_count',
        'normal_preparation_calls', 'wall_seconds', 'whole_cold_qualified')}, sort_keys=True), flush=True)
if report['status'] == 'PASS':
    try:
        require(report['source_modified'] is False and report['changed_sources'] == []
                and report['prepared_tree'] == TREE and report['state_after'] == report['state_before']
                and report['fresh_preseed_passed'] is True and report['preseed_source_unchanged'] is True
                and report['prior_preseed_execution_reused'] is False,
                'final same-HEAD complete source, Git or fresh-input postcondition differs')
        report['same_head_preseed_and_preparation'] = True
        report['final_same_head_zero_delta_qualified'] = True
    except BaseException:
        report['status'] = 'FAIL'
        report['postflight_errors'].append({'phase': 'same-head-complete-source', 'error': traceback.format_exc()})
    save()
    print('FRESH_SAME_HEAD_FINAL', report['status'], flush=True)
raise SystemExit(0 if report['status'] == 'PASS' else 1)
