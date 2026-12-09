"""Execute the unchanged 1911 controls on explicitly reconstructed F5 data.

The physical current source is held before any predecessor test is imported.
This command grants compatibility observations only.  Current 1918 controls
run separately, against the real current files and original custody readers.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools import hia_front_word_c2_service_profile as prior
from tools import hia_front_word_c2_extended_profile as current_profile
from tools import hia_selfhost_contract as contract
SOURCE_FILES = contract.SOURCE_FILES
from tests import test_hia_merge_source_history_v1_compat as provider

SELF = "tools/run_hia_service_profile_compatibility.py"
PROVIDER_PIN = (9326, "8150437c8ae1fd8cae90a5a48ca3e3a503d6338e11876aecf579359b86b47254")
GATE = "tools/run_hia_unittest_gate.py"
GATE_PIN = (2935, "3adb7e277e8b5b6dbfb4b7225c84b6c1b73fa98ff7fe32f34bf01a46c74b7fa4")
SELECTORS = (
    "tests.test_hia_service_source_capture",
    "tests.test_hia_service_source_profile",
    "tests.test_hia_service_source_workflow",
    "tests.test_hia_service_preparation_products",
)
ORIGINAL_MODULE_PINS = {'tests/test_hia_service_preparation_products.py': (7935,
                                                    'adf313689cb2726b455c679e9ca08189f439cd0d2619659fa2736e266d8ad82e'),
 'tests/test_hia_service_source_capture.py': (4416,
                                              '1519062499c2016844eefe66a4748ae5c785c57348e8078b8a699b86dfdc15ba'),
 'tests/test_hia_service_source_profile.py': (4604,
                                              '7874cb3014a5ab22e4320e556fe1c66ac96327fef90d01b3aab7dd19e7229711'),
 'tests/test_hia_service_source_workflow.py': (12588,
                                               'e0735e511649ea4cec7bf8d054cb9f8165b96248e7a1cb06f2aa9095314b495a')}
EXPECTED_IDS = ('tests._front_word_retained_common.NativeSourceManifestScopeTests.test_common_scope_retains_physical_git_blob_check_for_hidden_worktree_changes',
 'tests._front_word_retained_common.NativeSourceManifestScopeTests.test_current_authority_requires_explicit_cli_selection',
 'tests._front_word_retained_common.NativeSourceManifestScopeTests.test_explicit_current_cli_captures_every_committed_descriptor_and_manifest_byte',
 'tests._front_word_retained_common.NativeSourceManifestScopeTests.test_original_default_domain_and_report_shape_are_retained',
 'tests._front_word_retained_common.NativeSourceManifestScopeTests.test_same_count_or_committed_relabeling_cannot_select_another_current_authority',
 'tests._front_word_retained_front_capture.CurrentFrontendC2SourceCaptureTests.test_current_authority_and_hidden_physical_changes_are_refused',
 'tests._front_word_retained_front_capture.CurrentFrontendC2SourceCaptureTests.test_explicit_cli_captures_every_1907_committed_file',
 'tests._front_word_retained_front_capture.CurrentFrontendC2SourceCaptureTests.test_new_authority_requires_new_caller_and_explicit_profile',
 'tests._front_word_retained_front_capture.CurrentFrontendC2SourceCaptureTests.test_original_capture_globals_and_all_prior_domains_remain_exact',
 'tests._front_word_retained_front_capture.CurrentFrontendC2SourceCaptureTests.test_preparation_caller_rejects_implicit_or_other_frontend_selection',
 'tests._front_word_retained_front_profile.CurrentFrontendC2ProfileTests.test_all_55_roots_all_60_phases_and_original_budgets_are_retained',
 'tests._front_word_retained_front_profile.CurrentFrontendC2ProfileTests.test_changed_original_or_current_bundle_fields_are_refused',
 'tests._front_word_retained_front_profile.CurrentFrontendC2ProfileTests.test_complete_fixed_parent_recipe_and_authority_inverses',
 'tests._front_word_retained_front_profile.CurrentFrontendC2ProfileTests.test_every_original_plan_node_publication_and_binding_is_preserved',
 'tests._front_word_retained_front_profile.CurrentFrontendC2ProfileTests.test_only_exact_104_frontend_aliases_change',
 'tests._front_word_retained_front_profile.CurrentFrontendC2ProfileTests.test_partial_same_count_and_unrelated_authority_changes_are_refused',
 'tests._front_word_retained_front_profile.CurrentFrontendC2ProfileTests.test_prior_preparation_bytes_globals_and_complete_AST_are_retained',
 'tests._front_word_retained_front_profile.CurrentFrontendC2ProfileTests.test_ten_frontends_use_original_native_projection_and_fresh_cold_backend',
 'tests._front_word_retained_front_workflow.CurrentDerivationWorkflowTests.test_all_original_steps_and_existing_native_programs_remain',
 'tests._front_word_retained_front_workflow.CurrentDerivationWorkflowTests.test_profile_count_or_incomplete_authority_cannot_be_substituted',
 'tests._front_word_retained_front_workflow.CurrentDerivationWorkflowTests.test_unrelated_roots_budgets_trace_and_delivery_changes_refuse',
 'tests._front_word_retained_front_workflow.CurrentDerivationWorkflowTests.test_whole_original_workflow_bytes_restore',
 'tests._service_retained_capture.CombinedFrontendWordC2SourceCaptureTests.test_current_authority_and_hidden_physical_changes_are_refused',
 'tests._service_retained_capture.CombinedFrontendWordC2SourceCaptureTests.test_explicit_cli_captures_every_1910_committed_file',
 'tests._service_retained_capture.CombinedFrontendWordC2SourceCaptureTests.test_new_authority_requires_new_caller_and_explicit_profile',
 'tests._service_retained_capture.CombinedFrontendWordC2SourceCaptureTests.test_original_capture_globals_and_all_prior_domains_remain_exact',
 'tests._service_retained_capture.CombinedFrontendWordC2SourceCaptureTests.test_preparation_caller_rejects_implicit_or_other_frontend_selection',
 'tests._service_retained_history.C2SourceHistoryTests.test_actual_recipe_only_cli_writes_checks_and_refuses_bad_source_before_write',
 'tests._service_retained_history.C2SourceHistoryTests.test_changed_relation_or_retained_fixture_cannot_authorize_a_projection',
 'tests._service_retained_history.C2SourceHistoryTests.test_complete_original_workflow_test_is_retained_with_reviewed_current_control',
 'tests._service_retained_history.C2SourceHistoryTests.test_complete_preparation_and_frontend_author_have_exact_source_inverses',
 'tests._service_retained_history.C2SourceHistoryTests.test_current_cold_readback_binds_independently_declared_source_and_compiler',
 'tests._service_retained_history.C2SourceHistoryTests.test_current_cold_readback_refuses_wrong_source_compiler_and_missing_binding',
 'tests._service_retained_history.C2SourceHistoryTests.test_current_recipe_counts_have_complete_two_field_historical_inverses',
 'tests._service_retained_history.C2SourceHistoryTests.test_current_recipes_bind_all_sixty_source_phase_node_counts',
 'tests._service_retained_history.C2SourceHistoryTests.test_current_workflows_require_new_nodes_and_run_framing_and_ownership_controls',
 'tests._service_retained_history.C2SourceHistoryTests.test_current_wrappers_keep_source_phase_calls_and_owned_invocation',
 'tests._service_retained_history.C2SourceHistoryTests.test_every_original_combined_test_byte_and_ast_remains_recoverable',
 'tests._service_retained_history.C2SourceHistoryTests.test_physical_metadata_binds_all_sixty_phases_and_the_eight_added_nodes',
 'tests._service_retained_history.C2SourceHistoryTests.test_recipe_only_author_preserves_the_complete_default_author',
 'tests._service_retained_history.C2SourceHistoryTests.test_reviewed_catalog_requires_all_fields_order_and_actual_metadata',
 'tests._service_retained_history.C2SourceHistoryTests.test_stale_partial_and_unrelated_recipe_changes_cannot_be_current',
 'tests._service_retained_history.C2SourceHistoryTests.test_unreviewed_physical_inputs_and_historical_substitution_are_refused',
 'tests._service_retained_products.PreparationProductCaptureTests.test_actual_development_alias_replays_without_changing_original_pin_domains',
 'tests._service_retained_products.PreparationProductCaptureTests.test_actual_file_and_directory_symlinks_are_refused',
 'tests._service_retained_products.PreparationProductCaptureTests.test_actual_products_replay_from_git_including_both_untracked_extras_and_modes',
 'tests._service_retained_products.PreparationProductCaptureTests.test_development_alias_mismatch_or_symlink_is_refused',
 'tests._service_retained_products.PreparationProductCaptureTests.test_file_replacement_after_first_read_is_refused',
 'tests._service_retained_products.PreparationProductCaptureTests.test_interrupted_preparation_retains_partial_real_bytes_without_complete_claim',
 'tests._service_retained_products.PreparationProductCaptureTests.test_missing_before_is_explicit_not_started_without_a_complete_snapshot',
 'tests._service_retained_products.PreparationProductCaptureTests.test_mode_only_native_change_is_preserved_separately_from_content_delta',
 'tests._service_retained_products.PreparationProductCaptureTests.test_receipt_cannot_expand_the_known_domain_or_supply_another_host_source',
 'tests._service_retained_products.PreparationProductCaptureTests.test_receipt_replacement_during_product_read_is_refused',
 'tests._service_retained_products.PreparationProductCaptureTests.test_stale_after_pins_and_undeclared_delta_cannot_claim_complete_products',
 'tests._service_retained_products.PreparationProductCaptureTests.test_synchronized_false_before_records_cannot_hide_actual_git_content_change',
 'tests._service_retained_products.PreparationProductCaptureTests.test_unreviewed_tracked_change_cannot_be_silently_omitted',
 'tests._service_retained_products.PreparationProductCaptureTests.test_wrong_base_and_output_inside_source_are_refused',
 'tests._service_retained_products.PreparationProductWorkflowTests.test_both_workflows_keep_the_gate_and_always_capture_before_successors',
 'tests._service_retained_products_1911.PreparationProductCaptureTests.test_actual_development_alias_replays_without_changing_original_pin_domains',
 'tests._service_retained_products_1911.PreparationProductCaptureTests.test_actual_file_and_directory_symlinks_are_refused',
 'tests._service_retained_products_1911.PreparationProductCaptureTests.test_actual_products_replay_from_git_including_both_untracked_extras_and_modes',
 'tests._service_retained_products_1911.PreparationProductCaptureTests.test_development_alias_mismatch_or_symlink_is_refused',
 'tests._service_retained_products_1911.PreparationProductCaptureTests.test_file_replacement_after_first_read_is_refused',
 'tests._service_retained_products_1911.PreparationProductCaptureTests.test_interrupted_preparation_retains_partial_real_bytes_without_complete_claim',
 'tests._service_retained_products_1911.PreparationProductCaptureTests.test_missing_before_is_explicit_not_started_without_a_complete_snapshot',
 'tests._service_retained_products_1911.PreparationProductCaptureTests.test_mode_only_native_change_is_preserved_separately_from_content_delta',
 'tests._service_retained_products_1911.PreparationProductCaptureTests.test_receipt_cannot_expand_the_known_domain_or_supply_another_host_source',
 'tests._service_retained_products_1911.PreparationProductCaptureTests.test_receipt_replacement_during_product_read_is_refused',
 'tests._service_retained_products_1911.PreparationProductCaptureTests.test_stale_after_pins_and_undeclared_delta_cannot_claim_complete_products',
 'tests._service_retained_products_1911.PreparationProductCaptureTests.test_synchronized_false_before_records_cannot_hide_actual_git_content_change',
 'tests._service_retained_products_1911.PreparationProductCaptureTests.test_unreviewed_tracked_change_cannot_be_silently_omitted',
 'tests._service_retained_products_1911.PreparationProductCaptureTests.test_wrong_base_and_output_inside_source_are_refused',
 'tests._service_retained_profile.CombinedFrontendWordC2ProfileTests.test_all_57_roots_60_phases_and_original_limits_remain',
 'tests._service_retained_profile.CombinedFrontendWordC2ProfileTests.test_all_prior_nodes_bindings_and_publications_are_retained',
 'tests._service_retained_profile.CombinedFrontendWordC2ProfileTests.test_complete_frontend_bundle_and_authority_inverses',
 'tests._service_retained_profile.CombinedFrontendWordC2ProfileTests.test_every_extension_member_and_whole_prior_authority_are_required',
 'tests._service_retained_profile.CombinedFrontendWordC2ProfileTests.test_only_47_vm_and_two_30m_role_fields_change',
 'tests._service_retained_profile.CombinedFrontendWordC2ProfileTests.test_original_preparation_full_source_globals_and_ast_are_retained',
 'tests._service_retained_profile.CombinedFrontendWordC2ProfileTests.test_prior_vm_frontend_current_roots_phases_and_extents_cannot_change',
 'tests._service_retained_profile.CombinedFrontendWordC2ProfileTests.test_private_vm_author_preserves_old_scope_and_all_native_sources',
 'tests._service_retained_workflow.CombinedFrontendWordC2WorkflowTests.test_all_nineteen_complete_original_component_and_parent_sources_match',
 'tests._service_retained_workflow.CombinedFrontendWordC2WorkflowTests.test_all_retained_steps_and_original_native_programs_remain',
 'tests._service_retained_workflow.CombinedFrontendWordC2WorkflowTests.test_budget_root_phase_trace_and_delivery_mutations_refuse',
 'tests._service_retained_workflow.CombinedFrontendWordC2WorkflowTests.test_complete_normal_and_cold_workflow_inverses',
 'tests._service_retained_workflow.CombinedFrontendWordC2WorkflowTests.test_only_explicit_whole_authority_and_profile_are_accepted',
 'tests.test_hia_service_preparation_products.ServiceDevelopmentRecordTests.test_actual_changed_record_replays_from_complete_git_before',
 'tests.test_hia_service_preparation_products.ServiceDevelopmentRecordTests.test_complete_actual_record_has_independent_custody_and_original_pin_domain',
 'tests.test_hia_service_preparation_products.ServiceDevelopmentRecordTests.test_complete_five_field_inverse_refuses_unrelated_or_partial_records',
 'tests.test_hia_service_preparation_products.ServiceDevelopmentRecordTests.test_complete_record_must_match_actual_native_policy_and_table',
 'tests.test_hia_service_preparation_products.ServiceDevelopmentRecordTests.test_development_record_symlink_and_hardlink_are_refused',
 'tests.test_hia_service_preparation_products.ServiceDevelopmentRecordTests.test_mode_only_record_change_is_preserved',
 'tests.test_hia_service_preparation_products.ServiceDevelopmentRecordTests.test_record_replacement_after_first_descriptor_read_is_refused',
 'tests.test_hia_service_preparation_products.ServiceDevelopmentRecordTests.test_unreviewed_git_record_before_is_refused_even_with_current_after',
 'tests.test_hia_service_source_capture.ServiceSourceCaptureTests.test_actual_cli_captures_all_1911_git_blobs_and_exact_authority',
 'tests.test_hia_service_source_capture.ServiceSourceCaptureTests.test_each_profile_refuses_the_other_domain_and_unknown_profile',
 'tests.test_hia_service_source_capture.ServiceSourceCaptureTests.test_missing_service_and_hidden_changed_service_fail_without_publication',
 'tests.test_hia_service_source_profile.ServiceSourceProfileTests.test_complete_1911_authority_has_one_entry_and_exact_1910_inverse',
 'tests.test_hia_service_source_profile.ServiceSourceProfileTests.test_complete_original_author_globals_and_functions_are_not_modified',
 'tests.test_hia_service_source_profile.ServiceSourceProfileTests.test_missing_extra_relabelled_duplicate_and_noncanonical_paths_are_refused',
 'tests.test_hia_service_source_profile.ServiceSourceProfileTests.test_private_selections_require_complete_inventory_and_inverse',
 'tests.test_hia_service_source_workflow.ServiceSourceWorkflowTests.test_all_new_authors_and_controls_belong_to_declared_source_closure',
 'tests.test_hia_service_source_workflow.ServiceSourceWorkflowTests.test_both_complete_workflow_inverses_and_original_budgets',
 'tests.test_hia_service_source_workflow.ServiceSourceWorkflowTests.test_catalog_author_is_selected_in_real_preparation_and_workflow',
 'tests.test_hia_service_source_workflow.ServiceSourceWorkflowTests.test_current_workflow_refuses_old_profile_changed_budget_and_omitted_tests',
 'tests.test_hia_service_source_workflow.ServiceSourceWorkflowTests.test_workflow_argument_real_report_source_and_assertion_agree')
_EXECUTED_SOURCE = Path(__file__).read_bytes()


def native_paths(raw):
    """Select only the complete fixed 1918 authority and its exact predecessor."""
    current_profile.inverse_authority(raw)
    return tuple(json.loads(raw)["paths"])


def names():
    """Retain both complete declared Python and native source/data domains."""
    declared = contract.source_file_digests(ROOT)
    native = native_paths((ROOT / current_profile.AUTHORITY).read_bytes())
    result = tuple(sorted({*provider._names(), *declared, contract.CONTRACT_PATH,
                           *native, current_profile.AUTHORITY,
                           SELF, GATE, *ORIGINAL_MODULE_PINS}))
    prior.require(0 < len(result) <= 10000 and all(
        type(name) is str and str(Path(name)) == name and not name.startswith("/")
        and all(part not in ("", ".", "..", ".git", "__pycache__")
                for part in name.split("/")) for name in result),
        "complete compatibility source path inventory differs")
    return result


def compatibility_root(root):
    # Only this private function receives a wider, fully captured source list.
    # The existing physical owner, inverse, forward and terminal checks stay
    # byte-for-byte identical.  The original provider module is not modified.
    before = dict(vars(provider))
    selected = prior.retained_function(provider, "compatibility_root", PROVIDER_PIN,
                                       {"_names": names})
    prior.require(vars(provider) == before, "compatibility provider globals changed")
    return selected(root)


def observed_ids(stderr):
    lines = stderr.decode("utf-8").splitlines()
    rows = []
    for line in lines:
        match = re.fullmatch(r"(test_[^ ]+) \(([^)]+)\) \.\.\. (.+)", line)
        if match:
            method, owner, status = match.groups()
            identity = owner if owner.endswith("." + method) else owner + "." + method
            rows.append((identity, status))
    return rows


def validate_result(returncode, stderr, expected=EXPECTED_IDS):
    rows = observed_ids(stderr)
    prior.require(returncode == 0 and len(rows) == len(expected) > 0
                  and len({name for name, _ in rows}) == len(expected)
                  and tuple(sorted(name for name, _ in rows)) == expected
                  and all(status == "ok" for _, status in rows)
                  and re.search(rb"(?m)^Ran " + str(len(expected)).encode() + rb" tests in [0-9.]+s$", stderr)
                  and re.search(rb"(?m)^OK$", stderr),
                  "original service compatibility methods did not complete cleanly")
    return rows


def write_new(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)
    path.chmod(0o400)
    prior.require(path.read_bytes() == raw and path.stat().st_nlink == 1,
                  "compatibility evidence publication changed")


def selected_group(group):
    if group == "all":
        return SELECTORS, EXPECTED_IDS
    prior.require(group == "capture", "registered service compatibility group required")
    prefixes = ("tests._service_retained_capture.", "tests._front_word_retained_common.",
                "tests._front_word_retained_front_capture.", "tests.test_hia_service_source_capture.")
    expected = tuple(name for name in EXPECTED_IDS if name.startswith(prefixes))
    prior.require(len(expected) == 18, "complete original capture method inventory differs")
    return SELECTORS[:1], expected


def run(root, output, group="all"):
    selectors, expected = selected_group(group)
    root = root.resolve(strict=True)
    output = output.absolute()
    prior.require(output != root and root not in output.parents,
                  "compatibility output must be outside the current source")
    output.mkdir(mode=0o700)
    report = {
        "schema": "hepta.hia.service-profile-compatibility.v1",
        "scope": "UNCHANGED_SERVICE_METHODS_ON_EXPLICIT_F5_DATA_ENDPOINTS",
        "selected_group": group,
        "selectors": list(selectors), "expected_methods": len(expected),
        "current_1918_product_qualified": False, "passed": False,
        "original_methods_modified": False,
        "source_capture_precedes_predecessor_test_imports": True,
    }
    status = 1
    try:
        with compatibility_root(root) as (stage, data_review, held):
            current_native = native_paths(held.captures[current_profile.AUTHORITY])
            prior.require(set(current_native) <= set(held.captures),
                          "complete physical current native data was not captured")
            prior.require(held.captures[SELF] == _EXECUTED_SOURCE
                          and Path(__file__).read_bytes() == _EXECUTED_SOURCE,
                          "executing compatibility caller changed")
            prior.require(prior.pin((stage / GATE).read_bytes()) == GATE_PIN,
                          "original complete test gate changed")
            for name, pin in ORIGINAL_MODULE_PINS.items():
                prior.require(prior.pin(held.captures[name]) == pin
                              and prior.pin((stage / name).read_bytes()) == pin,
                              "original complete service test changed: " + name)
            authority = (stage / prior.AUTHORITY).read_bytes()
            prior.require(prior.pin(authority) == prior.AUTHORITY_PIN
                          and prior.compose_authority(authority) == authority,
                          "compatibility data did not recover complete 1911 authority")
            # The unchanged 1911 product reader independently binds all three
            # complete old Worker records in the child, including physical Git
            # custody and terminal-read negative controls.
            command = [sys.executable, "-I", "-B", str(stage / GATE), *selectors]
            result = subprocess.run(command, cwd=stage, capture_output=True)
            write_new(output / "stdout", result.stdout)
            write_new(output / "stderr", result.stderr)
            sys.stdout.buffer.write(result.stdout)
            sys.stderr.buffer.write(result.stderr)
            report.update({"command": command, "returncode": result.returncode,
                "stdout": {"bytes": len(result.stdout), "sha256": sha256(result.stdout).hexdigest()},
                "stderr": {"bytes": len(result.stderr), "sha256": sha256(result.stderr).hexdigest()},
                "physical_current_native_authority_paths": len(current_native),
                "data_projection": data_review,
                "data_provider_report_is_not_an_executed_25_method_result": True})
            report["methods"] = validate_result(result.returncode, result.stderr, expected)
        # Mark success only after both current and comparison terminal custody.
        report["passed"] = True
        status = 0
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        write_new(output / "report.json", (json.dumps(report, indent=2, sort_keys=True) + "\n").encode())
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--group", choices=("all", "capture"), default="all")
    args = parser.parse_args()
    raise SystemExit(run(args.source, args.output, args.group))


if __name__ == "__main__":
    main()
