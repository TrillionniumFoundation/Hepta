"""Run explicit retained source-control domains from complete current custody.

The four product/source successors and the appended composition reader have
explicit fixed complete predecessors. Original test IDs, method bodies,
assertions, all 47 selectors and the original 900-second budget are retained.
The explicit Store view restores reviewed Store, Budget, lifecycle selector
and Journal predecessors while retaining complete live inputs through readback.
A separate caller-qualifier domain runs its two fixed methods and all 278
original observations through the existing cold-to-installed source relation.
The evaluation-worker domain retains the four exact terminal source methods
with an exact reader-import relation back to the complete original module.
Its existing Journal predecessor path and 900-second observer budget are retained.
A successful historical gate does not qualify current product execution.
"""
from __future__ import annotations
import argparse
import ast
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

SELECTORS = (
    "tests.test_hia_cold_caller_selection_history",
    "tests.test_hia_store_source_history",
    "tests.test_hia_store_native_delivery.StoreNativeDeliverySourceTests",
    "tests.test_hia_caller_terminal_admission.CallerTerminalAdmissionSourceTests",
    "tests.test_hia_caller_terminal_readback.CallerTerminalReadbackSourceTests",
    "tests.test_hia_release_contract",
    "tests.test_hia_store_file_capture_native_readback",
    "tests.test_hia_history_fixture_custody",
    "tests.test_hia_integrated_caller_history",
    "tests.test_hia_integrated_caller_source_admission",
    "tests.test_hia_current_caller_source_history",
    "tests.test_hia_native_result_caller_history",
    "tests.test_hia_artifact_caller_source_history",
    "tests.test_hia_cost_artifact_caller_admission",
    "tests.test_hia_caller_diagnostics_admission",
    "tests.test_hia_current_terminal_admission_history",
    "tests.test_hia_service_bootstrap_caller_admission",
    "tests.test_hia_scoped_caller_source_history",
    "tests.test_hia_evaluation_window_history",
    "tests.test_hia_installed_evaluation_source_history",
    "tests.test_hia_evaluation_caller_capture_history",
    "tests.test_hia_evaluation_caller_admission",
    "tests.test_hia_current_store_source_history",
    "tests.test_hia_cold_compiler",
    "tests.test_hia_native_cold_ci",
    "tests.test_hia_component_input_custody",
    "tests.test_hia_native_cold_custody_readers",
    "tests.test_hia_cold_native_transport.ColdNativeTransportSourceTests",
    "tests.test_hia_cold_native_transport.ColdNativeTransportLibraryPathTests",
    "tests.test_hia_cold_native_transport_controls.ColdNativeTransportControlsSourceTests",
    "tests.test_hia_component_cold_readback",
    "tests.test_hia_current_component_authoring_history",
    "tests.test_hia_evaluation_cold_source_history",
    "tests.test_hia_current_store_broad_cold",
    "tests.test_hia_native_cold_caller_sources",
    "tests.test_hia_native_cold_caller_integration",
    "tests.test_hia_transport_native_cold_source_admission",
    "tests.test_hia_native_cold_caller_physical_history",
    "tests.test_hia_slot_cold_selection_history",
    "tests.test_hia_slot_integration_component_history",
    "tests.test_hia_native_cold_composition_history",
    "tests.test_hia_native_cold_original_fixture",
    "tests.test_hia_worker_install_owner_generation",
    "tests.test_hia_scoped_evaluation_cold_admission",
    "tests.test_hia_transport_history_views",
    "tests.test_hia_scoped_caller_admission_history",
    "tests.test_hia_scoped_store_diagnostic_history",
)
EXPECTED_TESTS = 393
ORIGINAL_TIMEOUT = 900

QUALIFIER_SELECTOR = "tests.test_hia_caller_qualifier_successor.CallerQualifierSuccessorSourceTests"
QUALIFIER_SOURCE = "tests/test_hia_caller_qualifier_successor.py"
QUALIFIER_PIN = {"bytes": 34209,
                 "sha256": "3d3ef94e841a7b3e29da749993b7d85e2aae7361d0602b0ca470353b529aeb2a"}
QUALIFIER_METHODS = (
    "test_01_complete_qualifier_matrix_and_absent_authority_preserve_old_boundary",
    "test_02_whole_source_authorities_exact_splices_and_actual_terminal_rereads",
)
QUALIFIER_IDS = tuple(QUALIFIER_SELECTOR + "." + name for name in QUALIFIER_METHODS)
QUALIFIER_SUBTESTS = dict(zip(QUALIFIER_IDS, (108, 170)))

EVALUATION_WORKER_SELECTOR = "tests.test_hia_evaluation_worker_successor.EvaluationWorkerSuccessorSourceTests"
EVALUATION_WORKER_SOURCE = "tests/test_hia_evaluation_worker_successor.py"

# Explicit original inventory controls retain their complete physical and
# historical modules and every original method byte. Current VM and product
# controls remain in the physical Core source suite.
CORE_SOURCE_METHODS = {
    "core-original-inventory": {
        "tests.test_hia_evaluation_caller_admission.EvaluationCallerAdmissionSourceTests.test_complete_original_and_current_sources_keep_all_original_method_ids": {
            "method": {
                "bytes": 2643,
                "sha256": "f92a3220d0ef059fbaa830fc6040f9a10ecd52adc8a3f5b2230a21821e76022b"
            },
            "path": "tests/test_hia_evaluation_caller_admission.py",
            "physical_module": {
                "bytes": 10195,
                "sha256": "0797baa7a1dc92c4d5b1383b6cc475e433b03d349d3add00e42b00610cca5e87"
            },
            "retained_module": {
                "bytes": 10195,
                "sha256": "0797baa7a1dc92c4d5b1383b6cc475e433b03d349d3add00e42b00610cca5e87"
            }
        },
        "tests.test_hia_evaluation_native.EvaluationSourceTests.test_source_retained_body_value_helper_and_original_inventory_are_exact": {
            "method": {
                "bytes": 2746,
                "sha256": "511058796f56b252faa1ba52a51982a0a092f4e06fce0d60726922879ed6a64f"
            },
            "path": "tests/test_hia_evaluation_native.py",
            "physical_module": {
                "bytes": 50368,
                "sha256": "8e55e6c0adda8629c5c484173262b63f726c727b2eeefbaf4926622e59a6cec0"
            },
            "retained_module": {
                "bytes": 50368,
                "sha256": "8e55e6c0adda8629c5c484173262b63f726c727b2eeefbaf4926622e59a6cec0"
            }
        },
        "tests.test_hia_native_delivery.NativeDeliverySourceTests.test_original_component_modules_fixtures_and_callers_remain_exact": {
            "method": {
                "bytes": 305,
                "sha256": "1cc309f89b542d26f077de6e32ea2eef477bd026fe5247f6ddcbdfd8154b61e7"
            },
            "path": "tests/test_hia_native_delivery.py",
            "physical_module": {
                "bytes": 13403,
                "sha256": "f3ce861a16923a264becff4002c73c0c198c0579d75eeea8a5b7e92dabf369a8"
            },
            "retained_module": {
                "bytes": 13403,
                "sha256": "f3ce861a16923a264becff4002c73c0c198c0579d75eeea8a5b7e92dabf369a8"
            }
        },
        "tests.test_hia_native_delivery.NativeDeliverySourceTests.test_sql_calls_keep_original_method_binding_and_argument_order": {
            "method": {
                "bytes": 1300,
                "sha256": "bdd6d7d4053189cb8dcd45a6fae5359bfd340477b05313f2ed610057bb8667f7"
            },
            "path": "tests/test_hia_native_delivery.py",
            "physical_module": {
                "bytes": 13403,
                "sha256": "f3ce861a16923a264becff4002c73c0c198c0579d75eeea8a5b7e92dabf369a8"
            },
            "retained_module": {
                "bytes": 13403,
                "sha256": "f3ce861a16923a264becff4002c73c0c198c0579d75eeea8a5b7e92dabf369a8"
            }
        },
        "tests.test_hia_store_native_delivery.StoreNativeDeliverySourceTests.test_all_original_component_callers_and_fixtures_remain_exact": {
            "method": {
                "bytes": 634,
                "sha256": "56579638f003ba84ce3cef1a17474b9a94bdd6f9ff7d54e5565ad6b1c9222aaf"
            },
            "path": "tests/test_hia_store_native_delivery.py",
            "physical_module": {
                "bytes": 17260,
                "sha256": "6e307f7360021c68d2538141f928832396a6cff94e846774487076625e62545b"
            },
            "retained_module": {
                "bytes": 17260,
                "sha256": "6e307f7360021c68d2538141f928832396a6cff94e846774487076625e62545b"
            }
        },
        "tests.test_hia_store_native_delivery.StoreNativeDeliverySourceTests.test_original_control_graph_literal_effects_and_object_protocols_are_unchanged": {
            "method": {
                "bytes": 799,
                "sha256": "d8cbc0f49363ba8d59002c442a298e464013db549ccff99e3e285c6c095bbbc5"
            },
            "path": "tests/test_hia_store_native_delivery.py",
            "physical_module": {
                "bytes": 17260,
                "sha256": "6e307f7360021c68d2538141f928832396a6cff94e846774487076625e62545b"
            },
            "retained_module": {
                "bytes": 17260,
                "sha256": "6e307f7360021c68d2538141f928832396a6cff94e846774487076625e62545b"
            }
        },
        "tests.test_hia_store_native_delivery.StoreNativeDeliverySourceTests.test_shared_api_custody_and_new_controls_are_component_inputs": {
            "method": {
                "bytes": 790,
                "sha256": "d9b93cfa31c6a8b59b5e66f13311013cd34d56a6fcfe68d102bd772d83662ab3"
            },
            "path": "tests/test_hia_store_native_delivery.py",
            "physical_module": {
                "bytes": 17260,
                "sha256": "6e307f7360021c68d2538141f928832396a6cff94e846774487076625e62545b"
            },
            "retained_module": {
                "bytes": 17260,
                "sha256": "6e307f7360021c68d2538141f928832396a6cff94e846774487076625e62545b"
            }
        }
    },
    "core-caller-inventory": {
        "tests.test_hia_native_build_admission_native.NativeBuildAdmissionSourceTests.test_source_four_complete_bodies_and_original_callers_are_exact": {
            "method": {
                "bytes": 2627,
                "sha256": "1f67381c9f4680b633c2e8208d8936f13ec5110b1e8ae8679837ba3780ba7d6d"
            },
            "path": "tests/test_hia_native_build_admission_native.py",
            "physical_module": {
                "bytes": 47949,
                "sha256": "397d3466a30bbe4cfab9c9ce66f1554348b04f631feae1ffd9f78d44c9ae818a"
            },
            "retained_module": {
                "bytes": 48018,
                "sha256": "c46859c1a1e7d1a06a8a1c03d6da12adcd6785b24e5657cd3e727dddace8b342"
            }
        },
        "tests.test_hia_native_transport_failures.NativeTransportSourceTests.test_rejection_family_and_original_component_tests_are_exact": {
            "path": "tests/test_hia_native_transport_failures.py",
            "physical_module": {
                "bytes": 39809,
                "sha256": "5573ffa450ff517a9193913c9b26dfb95dd7d9c46fd42b81758b4c93f7807ba9"
            },
            "retained_module": {
                "bytes": 39878,
                "sha256": "6a796f3dcaaa17a778d51caa84f0630e9c37780361b24fdca4414e7e8a53733d"
            },
            "method": {
                "bytes": 2087,
                "sha256": "6f618e005e456398613705344d8a60683a063b74b9f9804c61c67c41bf25ca89"
            }
        },
        "tests.test_hia_service_bootstrap_journal_preparation.ServiceBootstrapJournalPreparationTests.test_all_old_current_source_combinations_preserve_every_original_scope": {
            "path": "tests/test_hia_service_bootstrap_journal_preparation.py",
            "physical_module": {
                "bytes": 18934,
                "sha256": "5859a18ae259dfdc015273a3282e0982f95f3b4cc70900de55d83c28b3af57e2"
            },
            "retained_module": {
                "bytes": 18934,
                "sha256": "5859a18ae259dfdc015273a3282e0982f95f3b4cc70900de55d83c28b3af57e2"
            },
            "method": {
                "bytes": 4006,
                "sha256": "f5b47067ba72e7a27a2adfab6c68aedf78a44bb096714cced048181cb9f68caa"
            }
        },
        "tests.test_hia_service_bootstrap_journal_preparation.ServiceBootstrapJournalPreparationTests.test_complete_raw_inverse_and_both_terminal_custody_boundaries_reject": {
            "path": "tests/test_hia_service_bootstrap_journal_preparation.py",
            "physical_module": {
                "bytes": 18934,
                "sha256": "5859a18ae259dfdc015273a3282e0982f95f3b4cc70900de55d83c28b3af57e2"
            },
            "retained_module": {
                "bytes": 18934,
                "sha256": "5859a18ae259dfdc015273a3282e0982f95f3b4cc70900de55d83c28b3af57e2"
            },
            "method": {
                "bytes": 2786,
                "sha256": "1dd40eb50691ded21c2f45a208e1836ceb2138df0f5c238572990c868a001b7a"
            }
        },
        "tests.test_hia_service_bootstrap_journal_preparation.ServiceBootstrapJournalPreparationTests.test_every_journal_proof_claim_and_source_capture_gap_is_rejected": {
            "path": "tests/test_hia_service_bootstrap_journal_preparation.py",
            "physical_module": {
                "bytes": 18934,
                "sha256": "5859a18ae259dfdc015273a3282e0982f95f3b4cc70900de55d83c28b3af57e2"
            },
            "retained_module": {
                "bytes": 18934,
                "sha256": "5859a18ae259dfdc015273a3282e0982f95f3b4cc70900de55d83c28b3af57e2"
            },
            "method": {
                "bytes": 3677,
                "sha256": "6a8ba94c80c80642934fece56a440bdb62c8a7634f3b7aed76abe088728bfecc"
            }
        },
        "tests.test_hia_service_bootstrap_journal_preparation.ServiceBootstrapJournalPreparationTests.test_missing_drift_refreshed_authority_and_cached_inputs_are_rejected": {
            "path": "tests/test_hia_service_bootstrap_journal_preparation.py",
            "physical_module": {
                "bytes": 18934,
                "sha256": "5859a18ae259dfdc015273a3282e0982f95f3b4cc70900de55d83c28b3af57e2"
            },
            "retained_module": {
                "bytes": 18934,
                "sha256": "5859a18ae259dfdc015273a3282e0982f95f3b4cc70900de55d83c28b3af57e2"
            },
            "method": {
                "bytes": 3038,
                "sha256": "022c055293ee1f32fbdea270318b4cec243e7020a0c3a5dfd434c5ea29506714"
            }
        }
    }
}
CORE_SOURCE_METHODS["core-artifact-inventory"] = {
    "tests.test_hia_artifact_delivery.ArtifactDeliverySourceTests.test_original_complete_63_ids_bodies_and_public_policy_are_preserved": {
        "path": "tests/test_hia_artifact_delivery.py",
        "physical_module": {
            "bytes": 13064,
            "sha256": "11865a8a64addd4a4bbc71674572945f7150ea6d9274209489f30f5fc65d4cba"
        },
        "retained_module": {
            "bytes": 13064,
            "sha256": "11865a8a64addd4a4bbc71674572945f7150ea6d9274209489f30f5fc65d4cba"
        },
        "method": {
            "bytes": 2122,
            "sha256": "6cfacd8d31b07cbde0a5736b0ef942c66ff0a6e7b3a84895b65f78a2d6bfbb6a"
        }
    }
}
CORE_SOURCE_METHODS["core-delivery-source"] = {
    "tests.test_hia_delivery_diagnostic_sources.DeliveryDiagnosticSourceTests.test_01_actual_and_every_exact_old_current_map_reach_original_outer_guards": {
        "path": "tests/test_hia_delivery_diagnostic_sources.py",
        "physical_module": {
            "bytes": 25162,
            "sha256": "f8c993362dccdec1658f43f9ca81f7f7f661664810fbc238ab7b060fc063d489"
        },
        "retained_module": {
            "bytes": 25162,
            "sha256": "f8c993362dccdec1658f43f9ca81f7f7f661664810fbc238ab7b060fc063d489"
        },
        "method": {
            "bytes": 1348,
            "sha256": "2cfd6045585ba6189e4e85a62296c608d84fce46bf7229a9a0574fcf2a9707d6"
        }
    },
    "tests.test_hia_delivery_diagnostic_sources.DeliveryDiagnosticSourceTests.test_02_fixed_sources_missing_authorities_rereads_and_no_cache_reject_drift": {
        "path": "tests/test_hia_delivery_diagnostic_sources.py",
        "physical_module": {
            "bytes": 25162,
            "sha256": "f8c993362dccdec1658f43f9ca81f7f7f661664810fbc238ab7b060fc063d489"
        },
        "retained_module": {
            "bytes": 25162,
            "sha256": "f8c993362dccdec1658f43f9ca81f7f7f661664810fbc238ab7b060fc063d489"
        },
        "method": {
            "bytes": 3408,
            "sha256": "44826b42729c6b32f98e915a53d7057cb8a2834423fb5ca016118ca2898ec2c2"
        }
    },
    "tests.test_hia_delivery_diagnostic_sources.DeliveryDiagnosticSourceTests.test_03_original_outer_map_checks_and_typed_inverse_negative_controls": {
        "path": "tests/test_hia_delivery_diagnostic_sources.py",
        "physical_module": {
            "bytes": 25162,
            "sha256": "f8c993362dccdec1658f43f9ca81f7f7f661664810fbc238ab7b060fc063d489"
        },
        "retained_module": {
            "bytes": 25162,
            "sha256": "f8c993362dccdec1658f43f9ca81f7f7f661664810fbc238ab7b060fc063d489"
        },
        "method": {
            "bytes": 4669,
            "sha256": "bd9d93818470a874838a2cf270bf527bb7023fec8cf2a7d55c594436cb620ddf"
        }
    },
    "tests.test_hia_cost_context_caller_delivery_source.CostContextCallerDeliverySourceTests.test_01_both_complete_inventories_keep_all_cost_context_and_journal_combinations": {
        "path": "tests/test_hia_cost_context_caller_delivery_source.py",
        "physical_module": {
            "bytes": 18676,
            "sha256": "6a8a52f6a4222ad67e360e85733b300436ddf3f5f9c004e03d5bb276874f5a26"
        },
        "retained_module": {
            "bytes": 18676,
            "sha256": "6a8a52f6a4222ad67e360e85733b300436ddf3f5f9c004e03d5bb276874f5a26"
        },
        "method": {
            "bytes": 4141,
            "sha256": "4900135751d9b64d470e2d5b8cda1068db0e7e43b9f81fb9519c869159dec3e6"
        }
    },
    "tests.test_hia_cost_context_caller_delivery_source.CostContextCallerDeliverySourceTests.test_02_all_fixed_captures_refuse_missing_drift_cache_and_terminal_mutation": {
        "path": "tests/test_hia_cost_context_caller_delivery_source.py",
        "physical_module": {
            "bytes": 18676,
            "sha256": "6a8a52f6a4222ad67e360e85733b300436ddf3f5f9c004e03d5bb276874f5a26"
        },
        "retained_module": {
            "bytes": 18676,
            "sha256": "6a8a52f6a4222ad67e360e85733b300436ddf3f5f9c004e03d5bb276874f5a26"
        },
        "method": {
            "bytes": 1603,
            "sha256": "e724991dd0461a57fa3145569b8e2c12c9eadda86e9f0fdba17ddcb937e9413c"
        }
    },
    "tests.test_hia_cost_context_caller_delivery_source.CostContextCallerDeliverySourceTests.test_03_actual_outer_maps_and_prior_valid_source_swaps_remain_bound": {
        "path": "tests/test_hia_cost_context_caller_delivery_source.py",
        "physical_module": {
            "bytes": 18676,
            "sha256": "6a8a52f6a4222ad67e360e85733b300436ddf3f5f9c004e03d5bb276874f5a26"
        },
        "retained_module": {
            "bytes": 18676,
            "sha256": "6a8a52f6a4222ad67e360e85733b300436ddf3f5f9c004e03d5bb276874f5a26"
        },
        "method": {
            "bytes": 3446,
            "sha256": "6ce92a075bb80ef47105b7f2755631f408c4e4f29d725748ab85944f28ea8180"
        }
    },
    "tests.test_hia_cost_context_caller_delivery_source.CostContextCallerDeliverySourceTests.test_04_whole_inverse_and_forward_require_exact_paths_and_typed_splices": {
        "path": "tests/test_hia_cost_context_caller_delivery_source.py",
        "physical_module": {
            "bytes": 18676,
            "sha256": "6a8a52f6a4222ad67e360e85733b300436ddf3f5f9c004e03d5bb276874f5a26"
        },
        "retained_module": {
            "bytes": 18676,
            "sha256": "6a8a52f6a4222ad67e360e85733b300436ddf3f5f9c004e03d5bb276874f5a26"
        },
        "method": {
            "bytes": 3179,
            "sha256": "95bfc9e7e45ea39e668d0674d23eabd1f98959f7caadef507fbe41c4743f066c"
        }
    },
    "tests.test_hia_delivery_journal_preparation.DeliveryJournalPreparationSourceTests.test_01_complete_original_guards_consume_exact_current_proof_and_keep_literal_authority": {
        "path": "tests/test_hia_delivery_journal_preparation.py",
        "physical_module": {
            "bytes": 10783,
            "sha256": "a4c223eed405174f2843e186525fbd33755b41bd5679bb8766d1b9b50c51ec99"
        },
        "retained_module": {
            "bytes": 10783,
            "sha256": "a4c223eed405174f2843e186525fbd33755b41bd5679bb8766d1b9b50c51ec99"
        },
        "method": {
            "bytes": 2915,
            "sha256": "5f5f0862e086b5d88e8012404386c9d69962238e4200175eaedb1ec9851479bb"
        }
    },
    "tests.test_hia_delivery_journal_preparation.DeliveryJournalPreparationSourceTests.test_02_all_new_captures_prior_gap_and_actual_outer_map_fail_closed": {
        "path": "tests/test_hia_delivery_journal_preparation.py",
        "physical_module": {
            "bytes": 10783,
            "sha256": "a4c223eed405174f2843e186525fbd33755b41bd5679bb8766d1b9b50c51ec99"
        },
        "retained_module": {
            "bytes": 10783,
            "sha256": "a4c223eed405174f2843e186525fbd33755b41bd5679bb8766d1b9b50c51ec99"
        },
        "method": {
            "bytes": 3725,
            "sha256": "3f13d83045ab957d14717f3a1d3ab12cf1a723fe7b0dc346f4a3feb11a9b3ea8"
        }
    }
}
CORE_SOURCE_CLASS_SELECTORS = [
    "tests.test_hia_delivery_diagnostic_sources.DeliveryDiagnosticSourceTests",
    "tests.test_hia_cost_context_caller_delivery_source.CostContextCallerDeliverySourceTests",
    "tests.test_hia_delivery_journal_preparation.DeliveryJournalPreparationSourceTests",
    "tests.test_hia_artifact_delivery.ArtifactDeliverySourceTests",
    "tests.test_hia_evaluation_caller_admission",
    "tests.test_hia_evaluation_native.EvaluationSourceTests",
    "tests.test_hia_native_build_admission_native.NativeBuildAdmissionSourceTests",
    "tests.test_hia_native_delivery.NativeDeliverySourceTests",
    "tests.test_hia_native_transport_failures.NativeTransportSourceTests",
    "tests.test_hia_service_bootstrap_journal_preparation.ServiceBootstrapJournalPreparationTests",
    "tests.test_hia_store_native_delivery.StoreNativeDeliverySourceTests"
]


def _core_method_source(raw, identity):
    parts = identity.split('.')
    if len(parts) != 4:
        raise ValueError('retained Core identity is not one exact method')
    text = raw.decode('utf-8')
    classes = [node for node in ast.parse(text).body
               if isinstance(node, ast.ClassDef) and node.name == parts[2]]
    if len(classes) != 1:
        raise ValueError('retained Core class is missing or repeated')
    methods = [node for node in classes[0].body
               if isinstance(node, ast.FunctionDef) and node.name == parts[3]]
    if len(methods) != 1:
        raise ValueError('retained Core method is missing or repeated')
    return ast.get_source_segment(text, methods[0]).encode('utf-8')


def verify_core_source_domain(domain, sources, *, retained=False):
    from tools.hia_current_source_generation import pin
    expected = CORE_SOURCE_METHODS[domain]
    if set(sources) != {row['path'] for row in expected.values()}:
        raise ValueError('retained Core complete module set differs')
    selected = 'retained_module' if retained else 'physical_module'
    for identity, row in expected.items():
        raw = sources[row['path']]
        if type(raw) is not bytes or pin(raw) != row[selected]:
            raise ValueError('retained Core complete module identity differs: ' + row['path'])
        if pin(_core_method_source(raw, identity)) != row['method']:
            raise ValueError('retained Core original method bytes differ: ' + identity)
    return {'method_ids': list(expected),
            'method_pins': {identity: row['method'] for identity, row in expected.items()},
            'module_pins': {name: pin(raw) for name, raw in sources.items()},
            'original_method_bytes_verified': True}


def audit_core_source_partition(workflow):
    """Check the actual workflow and real unittest inventory without running cases."""
    from tools.run_hia_unittest_gate import load_declared_suite
    text = Path(workflow).read_text()
    start = text.index('      - name: Core source and independent reference controls\n')
    end = text.find('\n      - ', start + 1)
    block = text[start:end if end >= 0 else len(text)]
    body = block.split("          python -B - <<'PY'\n", 1)[1].rsplit('\n          PY', 1)[0]
    code = '\n'.join(line[10:] for line in body.splitlines())
    assignments = [node for node in ast.parse(code).body if isinstance(node, ast.Assign)
                   and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                   and node.targets[0].id == 'names']
    if len(assignments) != 1:
        raise ValueError('Core workflow must retain its explicit source selector inventory')
    names = ast.literal_eval(assignments[0].value)
    if not isinstance(names, tuple) or not all(type(name) is str for name in names):
        raise ValueError('Core workflow source selector inventory differs')
    physical = tuple(name for name in names if any(
        name == prefix or name.startswith(prefix + '.') or prefix.startswith(name + '.')
        for prefix in CORE_SOURCE_CLASS_SELECTORS))
    _, original_ids = load_declared_suite(tuple(CORE_SOURCE_CLASS_SELECTORS))
    _, physical_ids = load_declared_suite(physical)
    retained_ids = tuple(identity for methods in CORE_SOURCE_METHODS.values() for identity in methods)
    if (len(original_ids) != 32 or len(physical_ids) != 9 or len(retained_ids) != 23
            or len(set(retained_ids)) != len(retained_ids)
            or set(physical_ids) & set(retained_ids)
            or set(physical_ids) | set(retained_ids) != set(original_ids)):
        raise ValueError('Core physical and retained source methods are incomplete or overlap')
    for domain in CORE_SOURCE_METHODS:
        if text.count('--domain ' + domain + ' ') != 1:
            raise ValueError('Core retained domain must have exactly one mandatory workflow entry: ' + domain)
    return {'original_class_selectors': list(CORE_SOURCE_CLASS_SELECTORS),
            'original_method_ids': list(original_ids),
            'physical_selectors': list(physical), 'physical_method_ids': list(physical_ids),
            'retained_method_ids': list(retained_ids),
            'complete_disjoint_partition': True}

# Every domain keeps its own exact selectors, count, budget, and qualification
# scope. No historical result qualifies current product execution.
DOMAINS = {
    "original393": (SELECTORS, EXPECTED_TESTS, ORIGINAL_TIMEOUT,
        "hepta.hia.current-physical-original393-source-controls.v1",
        "EXPLICIT_RETAINED_393_SOURCE_CONTROL_DOMAIN"),
    "caller-qualifier": ((QUALIFIER_SELECTOR,), 2, 1800,
        "hepta.hia.current-physical-original-caller-qualifier-source2.v1",
        "EXPLICIT_ORIGINAL_CALLER_QUALIFIER_SOURCE2_DOMAIN"),
    "evaluation-worker": ((EVALUATION_WORKER_SELECTOR,), 4, ORIGINAL_TIMEOUT,
        "hepta.hia.current-physical-original-evaluation-worker-source4.v1",
        "EXPLICIT_ORIGINAL_EVALUATION_WORKER_SOURCE4_DOMAIN"),
    "core-original-inventory": (tuple(CORE_SOURCE_METHODS["core-original-inventory"]), 7, ORIGINAL_TIMEOUT,
        "hepta.hia.current-physical-core-original-inventory-source7.v1",
        "EXPLICIT_RETAINED_CORE_ORIGINAL_INVENTORY_SOURCE7_DOMAIN"),
    "core-caller-inventory": (tuple(CORE_SOURCE_METHODS["core-caller-inventory"]), 6, ORIGINAL_TIMEOUT,
        "hepta.hia.current-physical-core-caller-inventory-source6.v1",
        "EXPLICIT_RETAINED_CORE_CALLER_INVENTORY_SOURCE6_DOMAIN"),
    "core-delivery-source": (tuple(CORE_SOURCE_METHODS["core-delivery-source"]), 9, ORIGINAL_TIMEOUT,
        "hepta.hia.current-physical-original-delivery-source9.v1",
        "EXPLICIT_ORIGINAL_DELIVERY_SOURCE9_ONLY"),
    "core-artifact-inventory": (tuple(CORE_SOURCE_METHODS["core-artifact-inventory"]), 1, ORIGINAL_TIMEOUT,
        "hepta.hia.current-physical-core-artifact-inventory-source1.v1",
        "EXPLICIT_RETAINED_CORE_ARTIFACT_INVENTORY_SOURCE1_DOMAIN"),
}


class _QualifierEvents(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.started, self.finished, self.successes, self.subtests = [], [], [], []

    def startTest(self, test):
        self.started.append(test.id())
        super().startTest(test)

    def stopTest(self, test):
        self.finished.append(test.id())
        super().stopTest(test)

    def addSuccess(self, test):
        self.successes.append(test.id())
        super().addSuccess(test)

    def addSubTest(self, test, subtest, err):
        self.subtests.append({"test_id": test.id(), "subtest_id": subtest.id(),
                             "status": "success" if err is None else "failed"})
        super().addSubTest(test, subtest, err)


def _qualifier_complete(record):
    return (all(record.get(name) == list(QUALIFIER_IDS) for name in
                ("planned", "started", "finished", "successes"))
            and type(record.get("tests_run")) is int and record["tests_run"] == 2
            and not any(record.get(name) for name in
                        ("errors", "failures", "skipped", "expected_failures", "unexpected_successes"))
            and isinstance(record.get("subtests"), list)
            and Counter(row.get("test_id") for row in record["subtests"]) == QUALIFIER_SUBTESTS
            and all(row.get("status") == "success" for row in record["subtests"]))


def _run_qualifier_suite(suite, *, stream=None):
    def flatten(group):
        for item in group:
            if isinstance(item, unittest.TestSuite):
                yield from flatten(item)
            elif isinstance(item, unittest.TestCase):
                yield item.id()
            else:
                raise ValueError("non-TestCase qualifier source plan")
    planned = list(flatten(suite))
    if planned != list(QUALIFIER_IDS):
        raise ValueError("qualifier source entry requires its exact original two method IDs")
    actual = unittest.TextTestRunner(verbosity=2, stream=stream,
                                     resultclass=_QualifierEvents).run(suite)
    record = {"schema": "hepta.hia.original-caller-qualifier-source-consumption.v1",
              "planned": planned, "started": actual.started, "finished": actual.finished,
              "successes": actual.successes, "tests_run": actual.testsRun,
              "subtests": actual.subtests,
              "errors": [(test.id(), text) for test, text in actual.errors],
              "failures": [(test.id(), text) for test, text in actual.failures],
              "skipped": [(test.id(), text) for test, text in actual.skipped],
              "expected_failures": [(test.id(), text) for test, text in actual.expectedFailures],
              "unexpected_successes": [test.id() for test in actual.unexpectedSuccesses]}
    record["complete_pass"] = _qualifier_complete(record)
    return record


def _qualifier_child(receipt):
    from tools.run_hia_unittest_gate import load_declared_suite
    path = ROOT / QUALIFIER_SOURCE
    before = path.read_bytes()
    if {"bytes": len(before), "sha256": sha256(before).hexdigest()} != QUALIFIER_PIN:
        raise ValueError("original qualifier complete module changed")
    suite, planned = load_declared_suite((QUALIFIER_SELECTOR,))
    if planned != QUALIFIER_IDS:
        raise ValueError("original qualifier declared inventory changed")
    module = sys.modules["tests.test_hia_caller_qualifier_successor"]
    if Path(module.__file__).resolve() != path:
        raise ValueError("original qualifier imported outside its physical view")
    record = _run_qualifier_suite(suite)
    if path.read_bytes() != before:
        raise ValueError("original qualifier module changed during execution")
    record["original_module"] = QUALIFIER_PIN
    with Path(receipt).open("x") as stream:
        json.dump(record, stream, sort_keys=True, indent=2)
        stream.write("\n")
    return 0 if record["complete_pass"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--domain', choices=tuple(DOMAINS), default='original393')
    parser.add_argument('--child-qualifier', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--python', type=Path, default=Path(sys.executable))
    args = parser.parse_args()
    if args.child_qualifier is not None:
        if args.source is not None or args.output is not None or args.domain != 'original393':
            parser.error('inconsistent private qualifier child arguments')
        raise SystemExit(_qualifier_child(args.child_qualifier))
    if args.source is None or args.output is None:
        parser.error('--source and --output are required')
    selectors, expected_tests, timeout_seconds, schema, scope = DOMAINS[args.domain]
    source = args.source.resolve(strict=True)
    output = args.output.absolute()
    output.mkdir(mode=0o700, exist_ok=False)
    from tools import hia_current_source_generation as history
    if (source / history.SELF).read_bytes() != Path(history.__file__).read_bytes():
        raise ValueError('original-source supervisor loaded another current reader')
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=source).decode().strip()
    paths = [p.decode() for p in subprocess.check_output(
        ['git', 'ls-files', '-z'], cwd=source).split(b'\0') if p]
    # The new source files may be under review before a normal commit. They
    # are named actual inputs, and are captured like every tracked input.
    extra = (history.SELF, history.FIXTURE, 'tools/qualify_hia_current_source_generation.py',
             'tests/test_hia_current_source_generation.py',
             'tests/test_hia_core_source_domains.py',
             'tests/test_hia_retained_control_reader_successor.py',
             'tools/hia_artifact_inventory_source_history.py',
             'tests/test_hia_artifact_inventory_source_history.py',
             'tools/hia_delivery_source9_history.py',
             'tests/test_hia_delivery_source9_history.py',
             'tests/fixtures/hia_delivery_source9_current_to_original_v1.json',
             'tests/hia_bootstrap_historical_matrix.py',
             'tests/test_hia_service_bootstrap_historical_matrix.py',
             'tests/fixtures/hia_bootstrap_historical_matrix_sources_v1.json',
             'tests/fixtures/hia_bootstrap_current_caller_reader_sources_v1.json',
             history.STORE_TEST_ENTRY_READER_NDU_FIXTURE,
             'tests/test_hia_retained_fixture_ndu_reader_source.py',
             history.STDIO_SOURCE_FIXTURE,
             'tests/test_hia_retained_stdio_source.py',
             history.COMPONENT_ENTRY_NDU_READER,
             'tests/test_hia_component_ndu_reader_source.py',
             history.ADDITIVE_GATE_HISTORY,
             'tests/fixtures/hia_additive_caller_gate_sources_v1.json',
             'tests/test_hia_additive_caller_gate_history.py',
             'tests/test_hia_additive_caller_generation.py',
             'tests/hia_retained_solver_contract_data.py',
             'tests/test_hia_retained_solver_contract_data.py',
             'tests/hia_retained_metadata_data.py',
             'tests/test_hia_retained_metadata_data.py',
             'tests/test_hia_retained_additive_gate_data.py')
    paths = sorted(set(paths) | set(extra) | {history.ORIGINAL393_INSTALL_FIXTURE})
    modules = sorted(set('/'.join(name.split('.')[:2]) + '.py' for name in selectors))
    raw_modules = {n: (source / n).read_bytes() for n in modules}
    physical_modules = dict(raw_modules)
    matrix_history = history.PhysicalHistory(source, Path.read_bytes)
    matrix_sources, matrix_relation = history.bootstrap_matrix_source_predecessors(
        matrix_history, raw_modules)
    for name, raw in matrix_sources.items():
        raw_modules[name] = raw
    from tests import hia_caller_original_preparation as entry
    entry.verify_executed_source(source)
    for name, raw in raw_modules.items():
        if name in entry.ENTRIES:
            raw_modules[name] = entry.original_control_source(name, raw)
    if args.domain == 'original393':
        for name in raw_modules.keys() & history.NATIVE_COLD_CI_PREDECESSORS.keys():
            raw_modules[name] = history.original_native_cold_ci_source(name, raw_modules[name])
    if args.domain == 'caller-qualifier' and history.pin(raw_modules[QUALIFIER_SOURCE]) != QUALIFIER_PIN:
        raise ValueError('original qualifier source module is not its complete fixed bytes')
    evaluation_worker_relation = None
    if args.domain == 'evaluation-worker':
        _, evaluation_worker_relation = history.evaluation_worker_source_predecessor(
            raw_modules[EVALUATION_WORKER_SOURCE])
    core_domain = args.domain in CORE_SOURCE_METHODS
    if core_domain:
        verify_core_source_domain(args.domain, raw_modules)
    result = {'schema': schema, 'domain': args.domain, 'source_head': head,
              'scope': scope,
              'original_selectors': list(selectors), 'expected_tests': expected_tests,
              'original_timeout_seconds': timeout_seconds,
              'bootstrap_matrix_source_relation': matrix_relation,
              'physical_current_source_qualified': False,
              'current_product_execution_qualified': False,
              'whole_native_stack_qualified': False, 'passed': False}
    def save():
        (output / 'result.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
    save()
    try:
        history._terminal_physical(matrix_history)
        if core_domain:
            result['core_source_partition'] = audit_core_source_partition(source / '.github/workflows/hia-core.yml')
        with history.original_source_view(
                source, output / 'source-view', paths,
                project_registration=args.domain not in ('core-artifact-inventory', 'core-delivery-source'),
                project_store_sources=args.domain not in ('core-artifact-inventory', 'core-delivery-source'),
                project_qualifier_caller=args.domain in ('caller-qualifier', 'core-caller-inventory'),
                project_caller_entries=args.domain not in ('core-artifact-inventory', 'core-delivery-source'),
                project_artifact_inventory=args.domain == 'core-artifact-inventory',
                project_delivery_source9=args.domain == 'core-delivery-source',
                project_native_cold_ci=args.domain == 'original393') as (view, review, custody):
            result['source_preparation'] = review
            history._terminal_physical(matrix_history)
            view_modules = {name: (view / name).read_bytes() for name in raw_modules}
            if core_domain:
                result['core_source_methods'] = verify_core_source_domain(args.domain, view_modules, retained=True)
                result['all_original_test_methods_byte_identical'] = True
            else:
                for name, raw in raw_modules.items():
                    if view_modules[name] != raw:
                        raise ValueError('original source test module changed during preparation: ' + name)
            result['original_test_modules'] = {n: history.pin(raw) for n, raw in view_modules.items()}
            result['physical_test_modules'] = {n: history.pin(raw) for n, raw in physical_modules.items()}
            result['physical_modules_projected'] = physical_modules != view_modules
            result['all_original_test_modules_byte_identical'] = (evaluation_worker_relation is None
                                                                and view_modules == raw_modules)
            if evaluation_worker_relation is not None:
                result['original_test_modules'][EVALUATION_WORKER_SOURCE] = evaluation_worker_relation['original_module']
                result['executed_test_modules'] = {n: history.pin(raw) for n, raw in raw_modules.items()}
                result['evaluation_worker_reader_import_relation'] = evaluation_worker_relation
                result['all_original_test_methods_byte_identical'] = True
            # Invoke the requested venv entrypoint. Resolving its symlink first
            # selects the base interpreter and loses the original Z3 environment.
            python_entry = args.python.absolute()
            resolved_entry = python_entry.resolve(strict=True)
            if not resolved_entry.is_file() or not os.access(python_entry, os.X_OK):
                raise ValueError('original source gate interpreter is not executable')
            result['python_entrypoint'] = {'invoked': str(python_entry),
                                          'resolved_binary': str(resolved_entry)}
            argv = ([str(python_entry), '-B', 'tools/run_hia_unittest_gate.py', *selectors]
                    if args.domain != 'caller-qualifier' else
                    [str(python_entry), '-I', '-B', str(view / 'tools/qualify_hia_current_source_generation.py'),
                     '--child-qualifier', str(output / 'consumption.json')])
            result['argv'] = argv
            save()
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
            if args.domain == 'caller-qualifier':
                env.setdefault('HEPTA_HIA_CALLER_QUALIFIER_SOURCE_EVIDENCE', str(output / 'observations'))
            if args.domain == 'core-delivery-source':
                env['HEPTA_HIA_DELIVERY_DIAGNOSTIC_SOURCE_EVIDENCE'] = str(output / 'observations')
            started = time.monotonic()
            with (output / 'tests.stdout').open('xb') as stdout, (output / 'tests.stderr').open('xb') as stderr:
                child = subprocess.Popen(argv, cwd=view, env=env, stdout=stdout,
                                         stderr=stderr, start_new_session=True)
                result['pid'] = child.pid
                save()
                timeout = False
                try:
                    code = child.wait(timeout=timeout_seconds)
                except subprocess.TimeoutExpired:
                    timeout = True
                    os.killpg(child.pid, signal.SIGKILL)
                    code = child.wait(timeout=3)
                result.update(returncode=code, timed_out=timeout,
                              elapsed_seconds=time.monotonic()-started)
            data = (output / 'tests.stderr').read_bytes()
            match = re.search(rb'^Ran ([0-9]+) tests? in ([0-9.]+)s$', data, re.M)
            result['reported_tests'] = int(match.group(1)) if match else None
            result['reported_unittest_seconds'] = float(match.group(2)) if match else None
            result['stderr'] = history.pin(data)
            result['stdout'] = history.pin((output / 'tests.stdout').read_bytes())
            result['passed'] = (code == 0 and not timeout
                                and result['reported_tests'] == expected_tests
                                and re.search(rb'^OK$', data, re.M) is not None)
            if args.domain == 'caller-qualifier':
                receipt = output / 'consumption.json'
                consumption = json.loads(receipt.read_bytes()) if receipt.is_file() else None
                result['consumption'] = consumption
                result['passed'] = result['passed'] and consumption is not None and _qualifier_complete(consumption)
                if receipt.is_file():
                    result['consumption_pin'] = history.pin(receipt.read_bytes())
            history.verify_unchanged(custody)
            history._terminal_physical(matrix_history)
        result['source_preparation'] = review
        save()
    except BaseException as error:
        result['error'] = repr(error)
        result['passed'] = False
        save()
        raise
    print(json.dumps({k: v for k, v in result.items()
                      if k not in ('source_preparation', 'original_test_modules', 'original_selectors')},
                     sort_keys=True), flush=True)
    raise SystemExit(0 if result['passed'] else 1)


if __name__ == '__main__':
    main()
