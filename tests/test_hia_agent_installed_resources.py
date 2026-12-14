"""Actual sdist/wheel/installed native-worker resources, not source-path borrowing."""
from pathlib import Path
from hashlib import sha256
import json,os,shutil,subprocess,sys,tarfile,tempfile,unittest,zipfile
from hepta.hia_agent_contract import DISCOVERY_FILES, NATIVE_SOURCE_FILES, SOURCE_BUILD_FILES, COMPILER_BUILD_FILES, SCALAR_LEAF_BUILD_FILES, PUBLICATION_BUILD_FILES, installation_manifest, BACKEND_BUILD_FILES, EMITTER_BUILD_FILES, BYTE_WRAPPER_BUILD_FILES, MACHINE_OBJECT_BUILD_FILES, EXECUTION_OBSERVATION_BUILD_FILES, CONTINUATION_BUILD_FILES, OBJECT_VALIDATION_FILES
from hepta.hia_agent_store import wire
from tools.hia_selfhost_contract import (
    ARTIFACT_CAPTURE_SDIST_FILES, CORE_EDIT_SDIST_FILES, CORE_NORMALIZE_SDIST_FILES,
    EXECUTION_LEDGER_SDIST_FILES, MCP_WIRE_SDIST_FILES, NATIVE_LINKER_SDIST_FILES,
    SCALAR_REFERENCE_SDIST_FILES, NATIVE_RELEASE_LIFECYCLE_FILES,
    NATIVE_WORKER_MANIFEST_FILES, NATIVE_CONTROLLER_INSTALL_FILES,
    NATIVE_WORKER_INSTALL_ENTRY_FILES, NATIVE_WORKER_INSTALL_OWNER_FILES,
    NATIVE_JOB_LIFECYCLE_FILES,
    SQLITE_SNAPSHOT_SDIST_FILES, WORKER_REQUEST_SDIST_FILES,
)
ROOT=Path(__file__).resolve().parents[1]
RESOURCES=(tuple('docs/'+n for n in DISCOVERY_FILES)+NATIVE_SOURCE_FILES+SOURCE_BUILD_FILES+COMPILER_BUILD_FILES+SCALAR_LEAF_BUILD_FILES+PUBLICATION_BUILD_FILES) + BACKEND_BUILD_FILES + EMITTER_BUILD_FILES + BYTE_WRAPPER_BUILD_FILES + MACHINE_OBJECT_BUILD_FILES + EXECUTION_OBSERVATION_BUILD_FILES + CONTINUATION_BUILD_FILES + OBJECT_VALIDATION_FILES
# Additional explicit sdist inputs stay separate from Agent RESOURCES.
# The two declared native package files also belong in the actual wheel;
# all other support paths remain absent from its package root.
SDIST_SUPPORT_FILES=(
    'docs/HIA_NATIVE_SCALAR_LEAF_V1.md',
    'docs/HIA_ARM64_SUPPLIED_OBJECT_VALIDATION.md',
    'docs/HIA_ARM64_LINKED_FUNCTION_V1.md',
    'tests/fixtures/hia_arm64_linked_retained.json.gz',
    'hepta/hia_agent_contract_profile.py',
    'tools/generate_hia_agent_native_contract_c703.py',
    'tools/generate_hia_agent_native_contract_extended.py',
    'docs/HIA_AGENT_INSTALLED_CONTRACT_PROFILES.md',
    'tests/fixtures/hia_retained393_unified_sources_v1.json',
    'tests/fixtures/hia_retained_caller_source_fixture_v1.json',
    'tests/hia_caller_original_preparation.py',
    'tests/hia_retained_caller_source_fixture.py',
    'tests/test_hia_behavior_original_entry.py',
    'tests/test_hia_caller_original_entry.py',
    'tests/test_hia_retained_caller_source_fixture.py',
    'tests/fixtures/hia_scoped_evaluation_cold_preparation_v2.json',
    'hepta/hia_current_checker_identity.py',
    'hepta/hia_current_checker_sources.py',
    'hepta/hia_exception_delivery.py',
    'hepta/hia_machine_transport.py',
    'tests/fixtures/hia_http_capacity_original/diagnostic_author_v1.py.txt',
    'tests/fixtures/hia_http_capacity_original/events_author_v1.py.txt',
    'tests/fixtures/hia_http_capacity_original/historical-capacity-report.json',
    'tests/fixtures/hia_http_capacity_original/original-source-build.elf.gz',
    'tests/fixtures/hia_http_capacity_original/original-sources-21.stdin.gz',
    'tests/fixtures/hia_http_capacity_original/qualifier_v1.py.txt',
    'tests/fixtures/hia_journal_caller_source_history_v1.json',
    'tests/fixtures/hia_original_qualifier_source_domain_v1.json',
    'tests/fixtures/hia_retained393_store_sources_v1.json',
    'tests/fixtures/hia_retained_control_sources_v1.json',
    'tests/fixtures/hia_runtime_dispatch_observer_successor_v1.json',
    'tests/hia_hosted_contract_source_fixture.py',
    'tests/hia_runtime_dispatch_source_history.py',
    'tests/hia_slot_observer_capture.py',
    'tests/test_hia_agent_identity_image_custody.py',
    'tests/test_hia_artifact_terminal_cold_custody.py',
    'tests/test_hia_behavior_import_gate.py',
    'tests/test_hia_behavior_verification_source_gate.py',
    'tests/test_hia_caller_qualifier_source_gate.py',
    'tests/test_hia_cli_cold_source_custody.py',
    'tests/test_hia_cold_driver_frame.py',
    'tests/test_hia_cold_driver_frame_current.py',
    'tests/test_hia_cold_guarded_read.py',
    'tests/test_hia_cold_guarded_write.py',
    'tests/test_hia_component_reader_source.py',
    'tests/test_hia_component_reader_successor_source.py',
    'tests/test_hia_core_emitter_global_lookup.py',
    'tests/test_hia_current_checker_consumers.py',
    'tests/test_hia_current_checker_identity.py',
    'tests/test_hia_executable_capture_cold_custody.py',
    'tests/test_hia_hosted_contract_source_fixture.py',
    'tests/test_hia_journal_caller_source_history.py',
    'tests/test_hia_journal_evidence_custody.py',
    'tests/test_hia_machine_code_composition.py',
    'tests/test_hia_mcp_http_capacity_current.py',
    'tests/test_hia_owned_reference_entry_guard.py',
    'tests/test_hia_program_runtime_dispatch.py',
    'tests/test_hia_release_owner_constants.py',
    'tests/test_hia_retained393_store_sources.py',
    'tests/test_hia_retained_control_source_history.py',
    'tests/test_hia_selfhost_native_observer_transport.py',
    'tests/test_hia_store_transaction_source_custody.py',
    'tests/test_hia_vm_integer_prepared_boundary.py',
    'tests/test_hia_worker_installed_workload_source.py',
    'tools/generate_hia_cold_document.py',
    'tools/generate_hia_cold_report_admit.py',
    'tools/hia_cold_driver_frame.py',
    'tools/hia_cold_guarded_read.py',
    'tools/hia_cold_guarded_write.py',
    'tools/hia_component_reader_source.py',
    'tools/hia_exception_delivery.py',
    'tools/hia_journal_caller_source_history.py',
    'tools/hia_native_cold_admission.py',
    'tools/hia_release_contract.py',
    'tools/hia_retained_control_source_history.py',
    'tools/hia_worker_installed_workload_source.py',
    'tools/qualify_hia_behavior_imports.py',
    'tools/qualify_hia_cold_driver_frame.py',
    'tools/qualify_hia_mcp_http_capacity_current.py',
    'native/bootstrap/linux-x86_64/bin/hia-cold-build',
    'native/bootstrap/linux-x86_64/bin/hia-cold-process-owner',
    'native/bootstrap/linux-x86_64/bin/hia-cold-qualification-driver',
    'native/bootstrap/linux-x86_64/bin/hia-independent-subprocess',
    'native/bootstrap/linux-x86_64/bin/hia-seed-assembly',
    'native/bootstrap/linux-x86_64/bin/hia-seed-backend',
    'native/bootstrap/linux-x86_64/bin/hia-seed-filter-pack',
    'native/bootstrap/linux-x86_64/bin/hia-seed-projector',
    'native/bootstrap/linux-x86_64/evidence/construction-report.json',
    'native/bootstrap/linux-x86_64/evidence/custody.json',
    'native/bootstrap/linux-x86_64/evidence/entry-packet.hiaqbe',
    'native/bootstrap/linux-x86_64/evidence/initial-tools-report.json',
    'native/bootstrap/linux-x86_64/evidence/published-build-campaign.json',
    'native/bootstrap/linux-x86_64/evidence/source-manifest.json',
    'native/bootstrap/linux-x86_64/manifest.json',
    'docs/HIA_INSTALLED_RESOURCE_CONTINUITY.md',
    'tests/hia_installed_resource_history.py',
    'tests/hia_native_resource_bindings.py',
    'tests/test_hia_installed_resource_history.py',
    'tests/fixtures/hia_installed_resource_successors.json',
    'tests/fixtures/hia_installed_resource_successors_v2.json',
    'tests/fixtures/hia_installed_resource_component_history_v1.json',
    'docs/HIA_CORE_COMPANION_WORKER_MANIFEST_RECORDS.json',
    'docs/HIA_CURRENT_SOURCE_GENERATION.md',
    'docs/HIA_KERNEL_RFLAGS_EXPERIMENT.md',
    'docs/HIA_NATIVE_COMMAND_WHEEL.md',
    'docs/HIA_NATIVE_COMMAND_WHEEL_COLLECTION.md',
    'docs/HIA_NATIVE_COMMAND_WHEEL_QUALIFICATION.json',
    'docs/HIA_NATIVE_EXCEPTION_COMPONENT.md',
    'docs/HIA_NATIVE_EXCEPTION_COMPONENT_QUALIFICATION.json',
    'docs/HIA_NATIVE_MANAGED_WORKER_STATE.md',
    'docs/HIA_NATIVE_METADATA_IDENTITY_COMPONENT.md',
    'docs/HIA_NATIVE_NDU_RANK_BUILD.json',
    'docs/HIA_NATIVE_PYTHON_DISTRIBUTION.md',
    'docs/HIA_NATIVE_RECORD_COMPONENT.md',
    'docs/HIA_NATIVE_RECORD_QUALIFICATION.json',
    'docs/HIA_NATIVE_RELEASE_COLLECTION.md',
    'docs/HIA_NDU_NATIVE_WHEEL.md',
    'docs/HIA_NDU_RELEASE_MEMBERS.md',
    'docs/HIA_SQLITE_CONNECTION.md',
    'docs/HIA_SQLITE_CONNECTION_CATALOG.json',
    'docs/HIA_SQLITE_CURRENT_REFERENCE.md',
    'docs/HIA_SQLITE_DEFAULT_PACKAGE.md',
    'docs/HIA_SQLITE_PLATFORM.md',
    'docs/HIA_WORKER_COMPAT_NATIVE_RELEASE.md',
    'docs/HIA_WORKER_MANIFEST_CURRENT_RECORDS.json',
    'docs/evidence/native_command_wheel/archive_component.json',
    'docs/evidence/native_command_wheel/archive_envelope.json',
    'docs/evidence/native_command_wheel/archive_process.json',
    'docs/evidence/native_command_wheel/current_installation.json',
    'docs/evidence/native_command_wheel/preflight_count_failure.json',
    'docs/evidence/native_command_wheel/replay_current_installation.py',
    'docs/evidence/native_command_wheel/transition_boundaries.json',
    'docs/evidence/native_command_wheel/transition_component.json',
    'docs/evidence/native_command_wheel/transition_process.json',
    'docs/evidence/native_exception/build.json',
    'docs/evidence/native_exception/complete-manifest.json',
    'docs/evidence/native_exception/local-readback.json',
    'docs/evidence/native_exception/object-protocol.json.gz',
    'docs/evidence/native_exception/policy-controls.json.gz',
    'docs/evidence/native_exception/retention.json',
    'docs/evidence/native_exception/target.json',
    'docs/evidence/native_record/argument-lifetime-original-failure.json',
    'docs/evidence/native_record/build-v2.json',
    'docs/evidence/native_record/objects-v2.json.gz',
    'docs/evidence/native_record/policy-v2.json',
    'docs/evidence/native_record/private-original-failure.json',
    'docs/evidence/native_record/private-v2.json',
    'docs/evidence/native_record/readback-v1.json',
    'docs/evidence/native_record/retention-v1.json',
    'docs/evidence/native_record/target-v2.json',
    'examples/hia_bootstrap/background_optimizer_freeze.hepta',
    'examples/hia_bootstrap/background_optimizer_json_capture.hepta',
    'examples/hia_bootstrap/background_optimizer_structure.hepta',
    'examples/hia_bootstrap/bounded_unroll_interface.hepta',
    'examples/hia_bootstrap/bounded_unroll_receipt.hepta',
    'examples/hia_bootstrap/bounded_unroll_solver.hepta',
    'examples/hia_bootstrap/bounded_unroll_transform.hepta',
    'examples/hia_bootstrap/bounded_unroll_workflow.hepta',
    'examples/hia_bootstrap/core_exception.hepta',
    'examples/hia_bootstrap/core_json_bytes.hepta',
    'examples/hia_bootstrap/elf_static_linker.hepta',
    'examples/hia_bootstrap/general_call_cnf.hepta',
    'examples/hia_bootstrap/general_cnf.hepta',
    'examples/hia_bootstrap/mcp_request_audit_batch.hepta',
    'examples/hia_bootstrap/mcp_request_audit_index.hepta',
    'examples/hia_bootstrap/mcp_request_audit_index_tree.hepta',
    'examples/hia_bootstrap/multiversion_background_payload.hepta',
    'examples/hia_bootstrap/multiversion_prepare_process.hepta',
    'examples/hia_bootstrap/multiversion_proof_graph.hepta',
    'examples/hia_bootstrap/native_call_closure_graph.hepta',
    'examples/hia_bootstrap/native_call_graph_linker.hepta',
    'examples/hia_bootstrap/native_call_proof_packer.hepta',
    'examples/hia_bootstrap/native_call_proof_policy.hepta',
    'examples/hia_bootstrap/native_path_resolve.hepta',
    'examples/hia_bootstrap/native_public_call_proof_receipt.hepta',
    'examples/hia_bootstrap/native_public_proof_json.hepta',
    'examples/hia_bootstrap/native_public_proof_receipt.hepta',
    'examples/hia_bootstrap/native_scalar_proof_hash.hepta',
    'examples/hia_bootstrap/native_scalar_proof_packer.hepta',
    'examples/hia_bootstrap/native_scalar_proof_policy.hepta',
    'examples/hia_bootstrap/native_wheel_archive.hepta',
    'examples/hia_bootstrap/native_wheel_collection.hepta',
    'examples/hia_bootstrap/native_wheel_collection_packer.hepta',
    'examples/hia_bootstrap/native_wheel_packer.hepta',
    'examples/hia_bootstrap/native_wheel_release.hepta',
    'examples/hia_bootstrap/native_wheel_release_packer.hepta',
    'examples/hia_bootstrap/native_wheel_request.hepta',
    'examples/hia_bootstrap/ndu_rank_admission.hepta',
    'examples/hia_bootstrap/ndu_rank_binding.hepta',
    'examples/hia_bootstrap/ndu_rank_canonical.hepta',
    'examples/hia_bootstrap/ndu_rank_clock_budget.hepta',
    'examples/hia_bootstrap/ndu_rank_context_payload_packer.hepta',
    'examples/hia_bootstrap/ndu_rank_context_records.hepta',
    'examples/hia_bootstrap/ndu_rank_context_records_packer.hepta',
    'examples/hia_bootstrap/ndu_rank_cost.hepta',
    'examples/hia_bootstrap/ndu_rank_engine_packer.hepta',
    'examples/hia_bootstrap/ndu_rank_json.hepta',
    'examples/hia_bootstrap/ndu_rank_main.hepta',
    'examples/hia_bootstrap/ndu_rank_native_owner.hepta',
    'examples/hia_bootstrap/ndu_rank_native_owner_error.hepta',
    'examples/hia_bootstrap/ndu_rank_native_owner_error_packer.hepta',
    'examples/hia_bootstrap/ndu_rank_native_owner_identity.hepta',
    'examples/hia_bootstrap/ndu_rank_native_owner_json.hepta',
    'examples/hia_bootstrap/ndu_rank_native_owner_packer.hepta',
    'examples/hia_bootstrap/ndu_rank_native_owner_pump.hepta',
    'examples/hia_bootstrap/ndu_rank_process_current.hepta',
    'examples/hia_bootstrap/ndu_rank_proof_facade.hepta',
    'examples/hia_bootstrap/ndu_rank_proof_facade_packer.hepta',
    'examples/hia_bootstrap/ndu_rank_report.hepta',
    'examples/hia_bootstrap/ndu_rank_selection.hepta',
    'examples/hia_bootstrap/ndu_rank_sha_stream_private.hepta',
    'examples/hia_bootstrap/ndu_rank_snapshot.hepta',
    'examples/hia_bootstrap/ndu_rank_source_kit_packer.hepta',
    'examples/hia_bootstrap/ndu_rank_tasks_current.hepta',
    'examples/hia_bootstrap/ndu_rank_threshold_00.hiadat',
    'examples/hia_bootstrap/ndu_rank_threshold_01.hiadat',
    'examples/hia_bootstrap/ndu_rank_threshold_02.hiadat',
    'examples/hia_bootstrap/ndu_rank_threshold_03.hiadat',
    'examples/hia_bootstrap/ndu_rank_threshold_04.hiadat',
    'examples/hia_bootstrap/ndu_rank_threshold_05.hiadat',
    'examples/hia_bootstrap/ndu_rank_threshold_06.hiadat',
    'examples/hia_bootstrap/ndu_rank_threshold_07.hiadat',
    'examples/hia_bootstrap/ndu_rank_threshold_08.hiadat',
    'examples/hia_bootstrap/ndu_rank_threshold_09.hiadat',
    'examples/hia_bootstrap/ndu_rank_threshold_10.hiadat',
    'examples/hia_bootstrap/ndu_rank_unchanged.hepta',
    'examples/hia_bootstrap/nominal_tokens.hepta',
    'examples/hia_bootstrap/public_proof_typed.hepta',
    'examples/hia_bootstrap/public_proof_values.hepta',
    'examples/hia_bootstrap/release_collection_admit.hepta',
    'examples/hia_bootstrap/release_collection_directory_packer.hepta',
    'examples/hia_bootstrap/release_collection_directory_policy.hepta',
    'examples/hia_bootstrap/release_collection_finalize.hepta',
    'examples/hia_bootstrap/release_collection_install_packer.hepta',
    'examples/hia_bootstrap/release_collection_install_policy.hepta',
    'examples/hia_bootstrap/release_collection_make.hepta',
    'examples/hia_bootstrap/release_collection_plan.hepta',
    'examples/hia_bootstrap/release_stage_collection.hiastd',
    'examples/hia_bootstrap/seed_cold_endian_shift_backend.hepta',
    'examples/hia_bootstrap/source_ndu_rank_pack.hepta',
    'examples/hia_bootstrap/source_ndu_rank_release_kit.hepta',
    'examples/hia_bootstrap/source_release_kit.hepta',
    'examples/hia_bootstrap/sqlite_agent_transaction.hepta',
    'examples/hia_bootstrap/sqlite_connection.hepta',
    'examples/hia_bootstrap/sqlite_rollback_policy.hepta',
    'examples/hia_bootstrap/sqlite_store.hepta',
    'examples/hia_bootstrap/subprocess_collection.hepta',
    'examples/hia_bootstrap/verified_record.hepta',
    'examples/hia_bootstrap/worker_install_v1_service_slot_lease.hiastd',
    'examples/hia_bootstrap/worker_install_v2_service_slot_lease.hiastd',
    'hepta/hia_agent_json_wire_native.py',
    'hepta/hia_agent_macro_discovery.py',
    'hepta/hia_agent_native_metadata_native.py',
    'hepta/hia_carrier_build_identity.py',
    'hepta/hia_carrier_cell_abi.json',
    'hepta/hia_carrier_default.py',
    'hepta/hia_carrier_image_abi.json',
    'hepta/hia_carrier_policy_release.py',
    'hepta/hia_cell_frame.py',
    'hepta/hia_core_lowering_native.py',
    'hepta/hia_core_lowering_selection.py',
    'hepta/hia_current_carrier_worker_bundle.py',
    'hepta/hia_native_carrier_worker_bundle.py',
    'hepta/hia_native_continuation_inprocess.py',
    'hepta/hia_native_continuation_selection.py',
    'hepta/hia_native_helpers.py',
    'hepta/hia_native_image.py',
    'hepta/hia_ndu_evaluator_native.py',
    'hepta/hia_ndu_optimizer.py',
    'hepta/hia_ndu_persistent_ranker.py',
    'hepta/hia_ndu_prepared_ranker.py',
    'hepta/hia_program_native.py',
    'hepta/hia_service_artifact_bridge.py',
    'hepta/hia_service_artifact_native.py',
    'hepta/hia_service_verification_native.py',
    'hepta/hia_sqlite_cold_admission.py',
    'hepta/hia_sqlite_connection_native.py',
    'hepta/hia_sqlite_connection_selection.py',
    'hepta/hia_sqlite_default.py',
    'hepta/hia_sqlite_store_native.py',
    'hepta/hia_worker_scheduling_bundle.py',
    'hepta/native/CORE_EXCEPTION_CPYTHON_NOTICE.txt',
    'hepta/native/CPYTHON_LICENSE.txt',
    'hepta/native/VERIFIED_RECORD_CPYTHON_NOTICE.txt',
    'hepta/native/carrier_cell_abi.c',
    'hepta/native/carrier_cell_dispatch.inc',
    'hepta/native/carrier_image_abi.c',
    'hepta/native/carrier_image_dispatch.inc',
    'hepta/native/core_exception_mechanical.c',
    'hepta/native/native_carrier_build.py',
    'hepta/native/verified_record_mechanical.c',
    'tests/fixtures/hia_agent_stdio_catalog_v8.json',
    'tests/fixtures/hia_behavior_input_history_v7.json',
    'tests/fixtures/hia_bootstrap_carrier_service_predecessor_v1.json',
    'tests/fixtures/hia_bootstrap_case_terminal_original_source_v1.json',
    'tests/fixtures/hia_bootstrap_current_service_composition_v1.json',
    'tests/fixtures/hia_bootstrap_observer_metadata_successor_v1.json',
    'tests/fixtures/hia_caller_view_source_history_v1.json',
    'tests/fixtures/hia_caller_view_source_history_v2.json',
    'tests/fixtures/hia_continuation_inprocess_v1_before_core39.py.txt',
    'tests/fixtures/hia_controller_catalog_author_original_v1.json',
    'tests/fixtures/hia_controller_catalog_merge_9cd_b7_v1.json',
    'tests/fixtures/hia_core_control_v1_originals_v1.json.gz',
    'tests/fixtures/hia_current_source_generation_v1.json',
    'tests/fixtures/hia_default_worker_manifest_qualification_v1.json',
    'tests/fixtures/hia_distribution_fixture_a13b.py.txt',
    'tests/fixtures/hia_http_catalog_original/post_v1.hepta.txt',
    'tests/fixtures/hia_index_word_original/index_state_author_v1.py',
    'tests/fixtures/hia_mcp_sdk_wire_cases.json',
    'tests/fixtures/hia_mcp_sdk_wire_profiles.json',
    'tests/fixtures/hia_metadata_batch_original/source-project-v1.json.gz',
    'tests/fixtures/hia_metadata_batch_original/tests-v1.receipt.json',
    'tests/fixtures/hia_metadata_batch_original/tests-v1.stderr.gz',
    'tests/fixtures/hia_metadata_batch_original/tests-v1.stdout.gz',
    'tests/fixtures/hia_native_default_source_predecessors.json',
    'tests/fixtures/hia_package_resource_inventory_cdc4.py.txt',
    'tests/fixtures/hia_reference_profile_current_sources.json',
    'tests/fixtures/hia_reference_profile_native_base_sources.json',
    'tests/fixtures/hia_reference_profile_successors.json',
    'tests/fixtures/hia_release_stage_current_9cd_sources.tsv.txt',
    'tests/fixtures/hia_service_describe_0ae_originals_v1.json.gz',
    'tests/fixtures/hia_sqlite_connection_source_successor_v1.json',
    'tests/fixtures/hia_sqlite_original_preflight_831110.py.txt',
    'tests/fixtures/hia_system_jobctl_diagnostic_json_pre_compaction.py',
    'tests/fixtures/hia_worker_entry_protocol_original_v1.json',
    'tests/fixtures/hia_worker_protocol_original_manifest_v1.json',
    'tests/hia_agent_stdio_catalog_history.py',
    'tests/hia_bootstrap_observer_recovery_history.py',
    'tests/hia_carrier_policy_controls.py',
    'tests/hia_current_carrier_controls.py',
    'tests/hia_current_carrier_verification_controls.py',
    'tests/hia_mcp_stream_cases.py',
    'tests/hia_metadata_batch_native_support.py',
    'tests/hia_native_default_source_history.py',
    'tests/hia_native_observer_v64_reference.py',
    'tests/hia_ndu_native_controls.py',
    'tests/hia_reference_profile_history.py',
    'tests/hia_reference_profile_migration.py',
    'tests/hia_reference_profile_native_history.py',
    'tests/hia_service_describe_current_replay.py',
    'tests/hia_sqlite_connection_reference.py',
    'tests/hia_sqlite_current_reference.py',
    'tests/test_hia_agent_helper_catalog.py',
    'tests/test_hia_agent_json_wire.py',
    'tests/test_hia_agent_native_metadata.py',
    'tests/test_hia_agent_native_metadata_integration.py',
    'tests/test_hia_bootstrap_carrier_predecessor.py',
    'tests/test_hia_bootstrap_case_terminal.py',
    'tests/test_hia_bootstrap_current_service_history.py',
    'tests/test_hia_bootstrap_generator_frame_lifetime.py',
    'tests/test_hia_bootstrap_observer_exception_retention.py',
    'tests/test_hia_bootstrap_observer_recovery_history.py',
    'tests/test_hia_bootstrap_observer_source_custody.py',
    'tests/test_hia_bounded_read_inspect_history.py',
    'tests/test_hia_caller_view_source_history.py',
    'tests/test_hia_carrier_default_install.py',
    'tests/test_hia_cold_bulk_scalar_cache.py',
    'tests/test_hia_cold_construction_front.py',
    'tests/test_hia_cold_scalar_cache.py',
    'tests/test_hia_compile_stage_receipt_identity.py',
    'tests/test_hia_controller_catalog_preservation.py',
    'tests/test_hia_core_companion_release_source.py',
    'tests/test_hia_core_control_v2.py',
    'tests/test_hia_core_host_custody.py',
    'tests/test_hia_current_source_generation.py',
    'tests/test_hia_distribution_pin_successor.py',
    'tests/test_hia_machine_abort_observer.py',
    'tests/test_hia_mcp_protocol_comparison.py',
    'tests/test_hia_native_collection_readback.py',
    'tests/test_hia_native_command_wheel.py',
    'tests/test_hia_native_default_distribution.py',
    'tests/test_hia_native_observer_custody_source_history.py',
    'tests/test_hia_native_package_custody.py',
    'tests/test_hia_native_package_imports.py',
    'tests/test_hia_native_release_dependencies.py',
    'tests/test_hia_native_wheel_collection.py',
    'tests/test_hia_ndu_package_members.py',
    'tests/test_hia_ndu_package_sources.py',
    'tests/test_hia_ndu_release_members.py',
    'tests/test_hia_package_resource_inventory.py',
    'tests/test_hia_program_runtime_opcode_membership.py',
    'tests/test_hia_reference_distribution.py',
    'tests/test_hia_reference_profile_history.py',
    'tests/test_hia_release_collection.py',
    'tests/test_hia_release_collection_transport.py',
    'tests/test_hia_seed_constant_access.py',
    'tests/test_hia_seed_word_reads.py',
    'tests/test_hia_selfhost_native_observer_custody.py',
    'tests/test_hia_service_describe_current_replay.py',
    'tests/test_hia_sqlite_agent_store_connection.py',
    'tests/test_hia_sqlite_connection.py',
    'tests/test_hia_sqlite_connection_reference.py',
    'tests/test_hia_sqlite_current_reference.py',
    'tests/test_hia_sqlite_default_cold_admission.py',
    'tests/test_hia_sqlite_default_package.py',
    'tests/test_hia_sqlite_store.py',
    'tests/test_hia_sqlite_store_integration.py',
    'tests/test_hia_store_registration_source_history.py',
    'tests/test_hia_worker_collection_controller_binding.py',
    'tests/test_hia_worker_entry_protocol_fixture.py',
    'tests/test_hia_worker_protocol_domains.py',
    'tools/build_hia_agent_json_wire.py',
    'tools/build_hia_agent_native_metadata.py',
    'tools/build_hia_core_companion_worker.py',
    'tools/build_hia_core_json_bytes.py',
    'tools/build_hia_core_lowering.py',
    'tools/build_hia_native_command_wheel.py',
    'tools/build_hia_native_continuation.py',
    'tools/build_hia_native_distribution.py',
    'tools/build_hia_ndu_evaluator.py',
    'tools/build_hia_nominal_tokens.py',
    'tools/build_hia_reference_release.py',
    'tools/build_hia_sqlite_connection.py',
    'tools/build_hia_sqlite_store.py',
    'tools/capture_hia_current_carrier_bundle.py',
    'tools/capture_hia_native_carrier_bundle.py',
    'tools/generate_hia_agent_helper_recipe.py',
    'tools/generate_hia_agent_json_wire.py',
    'tools/generate_hia_agent_native_metadata.py',
    'tools/generate_hia_carrier_cell_policy.py',
    'tools/generate_hia_carrier_image_policy.py',
    'tools/generate_hia_carrier_policy_release.py',
    'tools/generate_hia_continuation_v2.py',
    'tools/generate_hia_core_companion_manifest.py',
    'tools/generate_hia_core_companion_recipe.py',
    'tools/generate_hia_core_companion_stage.py',
    'tools/generate_hia_core_companion_worker_manifest.py',
    'tools/generate_hia_core_exception.py',
    'tools/generate_hia_core_host_custody.py',
    'tools/generate_hia_core_lowering_v2.py',
    'tools/generate_hia_mcp_metadata_channel.py',
    'tools/generate_hia_mcp_request_audit_batch.py',
    'tools/generate_hia_mcp_request_audit_batch_common.py',
    'tools/generate_hia_mcp_request_audit_index.py',
    'tools/generate_hia_mcp_request_audit_index_state.py',
    'tools/generate_hia_mcp_request_audit_index_tree.py',
    'tools/generate_hia_mcp_request_audit_observation.py',
    'tools/generate_hia_native_wheel_archive.py',
    'tools/generate_hia_native_wheel_collection.py',
    'tools/generate_hia_native_wheel_collection_packer.py',
    'tools/generate_hia_native_wheel_packer.py',
    'tools/generate_hia_native_wheel_release.py',
    'tools/generate_hia_native_wheel_release_packer.py',
    'tools/generate_hia_native_wheel_request.py',
    'tools/generate_hia_ndu_evaluator_recipe.py',
    'tools/generate_hia_ndu_evaluator_release.py',
    'tools/generate_hia_ndu_package_members.py',
    'tools/generate_hia_release_collection.py',
    'tools/generate_hia_release_collection_directory.py',
    'tools/generate_hia_release_collection_finalize.py',
    'tools/generate_hia_release_collection_release.py',
    'tools/generate_hia_release_collection_subprocess.py',
    'tools/generate_hia_release_collection_transport.py',
    'tools/generate_hia_seed_cold_endian_shift_backend.py',
    'tools/generate_hia_source_agent_helper_manifest.py',
    'tools/generate_hia_sqlite_connection.py',
    'tools/generate_hia_sqlite_connection_platform.py',
    'tools/generate_hia_sqlite_store.py',
    'tools/generate_hia_store_path_transport.py',
    'tools/generate_hia_system_jobctl_control.py',
    'tools/generate_hia_system_jobctl_diagnostic_json.py',
    'tools/generate_hia_system_jobctl_start.py',
    'tools/generate_hia_system_jobctl_worker_profile.py',
    'tools/generate_hia_verified_record.py',
    'tools/generate_hia_worker_compat_release.py',
    'tools/generate_hia_worker_install_service_slot_lease.py',
    'tools/generate_hia_worker_protocol_manifest.py',
    'tools/generate_hia_worker_protocol_sources.py',
    'tools/hia_bootstrap_carrier_predecessor.py',
    'tools/hia_caller_view_source_history.py',
    'tools/hia_core_companion_release.py',
    'tools/hia_core_companion_worker_recipe.py',
    'tools/hia_core_host_custody.py',
    'tools/hia_core_lowering_v2_ir.py',
    'tools/hia_core_lowering_v2_policy.py',
    'tools/hia_current_source_generation.py',
    'tools/hia_machine_abort_observer.py',
    'tools/hia_native_package_custody.py',
    'tools/hia_native_package_entry.py',
    'tools/hia_native_package_imports.py',
    'tools/hia_native_sdist.py',
    'tools/hia_native_wheel_collection_syscalls.S',
    'tools/hia_native_wheel_release_syscalls.S',
    'tools/hia_native_wheel_syscalls.S',
    'tools/hia_native_worker_source_authority.py',
    'tools/hia_ndu_evaluator_release.py',
    'tools/hia_ndu_package.py',
    'tools/hia_ndu_release_members.py',
    'tools/hia_open_nofollow.S',
    'tools/hia_release_collection_directory_syscalls.S',
    'tools/hia_release_collection_install_syscalls.S',
    'tools/hia_seed_constant_access.py',
    'tools/hia_seed_constant_access_controls.py',
    'tools/hia_seed_word_reads.py',
    'tools/hia_sqlite_connection_platform.S',
    'tools/hia_sqlite_connection_source.py.txt',
    'tools/hia_sqlite_package.py',
    'tools/hia_sqlite_platform.S',
    'tools/hia_store_registration_source_history.py',
    'tools/hia_system_jobctl_start_fixture.c',
    'tools/hia_worker_entry_protocol_fixture.py',
    'tools/hia_worker_protocol_model.py',
    'tools/hia_worker_protocols.py',
    'tools/install_hia_carrier_compat.py',
    'tools/install_hia_ndu_release.py',
    'tools/qualify_hia_cold_construction_front.py',
    'tools/qualify_hia_core_exception_build.py',
    'tools/qualify_hia_core_exception_objects.py',
    'tools/qualify_hia_core_exception_policy.py',
    'tools/qualify_hia_core_exception_target.py',
    'tools/qualify_hia_current_source_generation.py',
    'tools/qualify_hia_default_worker_manifest.py',
    'tools/qualify_hia_machine_object_callers_abort_v2.py',
    'tools/qualify_hia_mcp_http_catalog_frame.py',
    'tools/qualify_hia_mcp_index_cow_continuations.py',
    'tools/qualify_hia_mcp_index_incremental.py',
    'tools/qualify_hia_mcp_index_original_policy.py',
    'tools/qualify_hia_mcp_index_public.py',
    'tools/qualify_hia_mcp_index_state.py',
    'tools/qualify_hia_mcp_index_tree.py',
    'tools/qualify_hia_mcp_index_tree_faults.py',
    'tools/qualify_hia_mcp_index_tree_words.py',
    'tools/qualify_hia_mcp_line_bom.py',
    'tools/qualify_hia_mcp_metadata_batch.py',
    'tools/qualify_hia_mcp_metadata_batch_continuations.py',
    'tools/qualify_hia_mcp_metadata_batch_public.py',
    'tools/qualify_hia_mcp_metadata_late_fd.py',
    'tools/qualify_hia_mcp_metadata_projection.py',
    'tools/qualify_hia_mcp_metadata_queue.py',
    'tools/qualify_hia_mcp_record_observation.py',
    'tools/qualify_hia_mcp_service_owner.py',
    'tools/qualify_hia_mcp_service_protocol.py',
    'tools/qualify_hia_mcp_typed_initialization.py',
    'tools/qualify_hia_mcp_typed_projection.py',
    'tools/qualify_hia_native_default_distribution.py',
    'tools/qualify_hia_native_wheel_collection.py',
    'tools/qualify_hia_ndu_native_package.py',
    'tools/qualify_hia_ndu_native_wheel.py',
    'tools/qualify_hia_release_collection.py',
    'tools/qualify_hia_release_collection_finalize.py',
    'tools/qualify_hia_release_collection_owner.py',
    'tools/qualify_hia_release_collection_profiles.py',
    'tools/qualify_hia_seed_constant_access.py',
    'tools/qualify_hia_seed_word_reads.py',
    'tools/qualify_hia_store_loader_custody.py',
    'tools/qualify_hia_store_path_transport.py',
    'tools/qualify_hia_system_jobctl_diagnostic_compaction.py',
    'tools/qualify_hia_system_jobctl_real.py',
    'tools/qualify_hia_system_jobctl_visibility.py',
    'tools/qualify_hia_system_jobctl_worker_profile.py',
    'tools/qualify_hia_verified_record_build.py',
    'tools/qualify_hia_verified_record_objects.py',
    'tools/qualify_hia_verified_record_policy.py',
    'tools/qualify_hia_verified_record_private.py',
    'tools/qualify_hia_verified_record_target.py',
    'tools/qualify_hia_worker_compat_release.py',
    'tools/qualify_hia_worker_protocol_entry.py',
    'tools/qualify_hia_worker_release_custody.py',
    'tools/qualify_native_wheel_archive.py',
    'tools/qualify_native_wheel_build.py',
    'tools/qualify_native_wheel_dispatch.py',
    'tools/qualify_native_wheel_envelope.py',
    'tools/qualify_native_wheel_process.py',
    'tools/qualify_native_wheel_release.py',
    'tools/qualify_native_wheel_release_boundaries.py',
    'tools/qualify_native_wheel_release_build.py',
    'tools/read_hia_mcp_service_protocol.py',
    'tools/rebase_hia_agent_store_plan.py',
    *NATIVE_JOB_LIFECYCLE_FILES,
    *NATIVE_WORKER_INSTALL_OWNER_FILES,
    *NATIVE_WORKER_INSTALL_ENTRY_FILES,
    *NATIVE_CONTROLLER_INSTALL_FILES,
    *NATIVE_WORKER_MANIFEST_FILES,
    *NATIVE_RELEASE_LIFECYCLE_FILES,
    'tests/test_hia_default_assembly_bridge.py',
    'examples/hia_bootstrap/source_capture.hepta',
    'examples/hia_bootstrap/source_capture_packer.hepta',
    'tools/generate_hia_source_capture.py',
    'tools/hia_source_capture_syscalls.S',
    'tools/build_hia_source_capture.py',
    'tests/test_hia_source_capture.py',
    'examples/hia_bootstrap/continuation_guard_check.hepta',
    'examples/hia_bootstrap/wheel_record_row.hepta',
    'examples/hia_bootstrap/wheel_zip_directory.hepta',
    'examples/hia_bootstrap/wheel_inflate.hepta',
    'examples/hia_bootstrap/wheel_zip_local.hepta',
    'examples/hia_bootstrap/continuation_guarded_packer.hepta',
    'tools/hia_continuation_guard_syscalls.S',
    'tools/build_hia_default_release.py', 'tools/hia_wheel_backend.py',
    'examples/hia_bootstrap/source_filter_member.hepta',
    'examples/hia_bootstrap/source_helper_manifest.hepta',
    'examples/hia_bootstrap/source_compiler_manifest.hepta',
    'examples/hia_bootstrap/source_agent_stdio.hepta',
    'examples/hia_bootstrap/source_read_carrier.hepta',
    'examples/hia_bootstrap/source_owned_reference.hepta',
    'examples/hia_bootstrap/source_safe_proof.hepta',
    'examples/hia_bootstrap/source_core_application.hepta',
    'examples/hia_bootstrap/source_core_pin.hepta',
    'examples/hia_bootstrap/source_core_codec.hepta',
    'examples/hia_bootstrap/core_edit/source_codec_packer.hepta',
    'examples/hia_bootstrap/source_core_edit_link.hepta',
    'examples/hia_bootstrap/source_core_packed_assets.hepta',
    'examples/hia_bootstrap/source_wheel_layout.hepta',
    'examples/hia_bootstrap/owned_reference_entry_wrapper.hepta',
    'examples/hia_bootstrap/owned_reference_entry_stub.hepta',
    'examples/hia_bootstrap/source_sqlite_unit.hepta',
    'examples/hia_bootstrap/source_agent_store.hepta',
    'tests/test_hia_source_filter_member.py',
    'examples/hia_bootstrap/job_terminal_receipt.hepta',
    'tools/generate_hia_job_terminal_receipt.py',
    'tests/test_hia_job_terminal_receipt.py',
    'tests/test_hia_worker_stream.py',
    'tests/fixtures/store_delivery_composition_successor.json',
    'tests/fixtures/worker_report_stream_successor.json',
    'tests/fixtures/store_legacy_provider_successor.json',
    'tests/fixtures/store_worker_metadata_successor.json',
    'tests/fixtures/store_worker_cost_successor.json',
    'tests/fixtures/worker_journal_cost_successor.json',
    'tests/fixtures/store_retained_read_successor.json',
    'tests/fixtures/store_evaluate_delivery_successor.json',
    'tests/fixtures/delivery_typed_sql_source.json',
    'tests/fixtures/store_caller_worker_helpers_successor.json',
    'tests/hia_historical_diagnostic_controls.py',
    'tests/fixtures/caller_terminal_store_composition_v1.json',
    'hepta/hia_agent_store_transport_native.py',
    'tests/test_hia_agent_store_transport_native.py',
    'tools/generate_hia_store_transport.py',
    'tests/fixtures/hia_compiler_rename_reference.json.gz',
    *ARTIFACT_CAPTURE_SDIST_FILES,
    *CORE_NORMALIZE_SDIST_FILES,
    *CORE_EDIT_SDIST_FILES,
    *MCP_WIRE_SDIST_FILES,
    *EXECUTION_LEDGER_SDIST_FILES,
    *NATIVE_LINKER_SDIST_FILES,
    *SCALAR_REFERENCE_SDIST_FILES,
    *WORKER_REQUEST_SDIST_FILES,
    *SQLITE_SNAPSHOT_SDIST_FILES,
    'tools/build_hia_nominal_json.py',
    'tools/hia_nominal_json_stdio.S',
    'tools/build_hia_nominal_constructor.py',
    'tools/hia_nominal_constructor.S',
    'docs/HIA_SLOT_MECHANICAL_BOUNDARY.md',
    'docs/HIA_SLOT_MECHANICAL_V5.md',
    'hepta/native/slot_mechanical.c',
    'hepta/native/slot_mechanical_build.py',
    'tests/hia_slot_mechanical_admission_controls.py',
    'tests/hia_slot_mechanical_capsule_observer.py',
    'tests/hia_slot_mechanical_installed_probe.py',
    'tests/hia_slot_mechanical_worker_probe.py',
    'tests/test_hia_slot_mechanical_native.py',
    'tests/test_hia_slot_mechanical_heap_ownership.py',
    'tests/test_hia_slot_mechanical_file_observations.py',
    'tools/build_hia_slot_mechanical.py',
    'tools/build_hia_slot_mechanical_bundle.py',
    'tools/qualify_hia_slot_mechanical_admission.py',
    'tools/qualify_hia_slot_mechanical_installed.py',
    'tools/qualify_hia_slot_mechanical_observations.py',
    'tools/qualify_hia_slot_mechanical_public.py',
    'tools/read_hia_slot_mechanical_admission.py',
    'tools/read_hia_slot_mechanical_installed.py',
    'tools/read_hia_slot_mechanical_observations.py',
    'examples/hia_bootstrap/executable_capture.hepta',
    'tools/hia_executable_capture_syscalls.S',
    'tools/generate_hia_executable_capture.py',
    'tools/build_hia_executable_capture.py',
    'tools/qualify_hia_selfhost.py',
    'tools/build_hia_source_build.py',
    'tools/build_hia_json_preflight.py',
    'tools/qualify_hia_store_file_capture_originals.py',
    'tools/generate_hia_selfhost.py',
    'tests/fixtures/executable_capture_r19_original.py.txt',
    'tests/hia_executable_capture_originals.py',
    'tests/fixtures/executable_capture_cases.json',
    'tests/test_hia_executable_capture.py',
    'docs/HIA_EXECUTABLE_CAPTURE.md',
    'tests/hia_executable_capture_receipt_controls.py',
    'tests/test_hia_executable_capture_receipt.py',
    'tests/fixtures/executable_capture_receipt_controls_v2.json',
    'examples/hia_bootstrap/vm_integer_divrem.hepta',
    'tools/build_hia_vm_integer_divrem.py',
    'tools/qualify_hia_vm_integer_divrem.py',
    'tools/read_hia_vm_integer_divrem.py',
    'tests/hia_vm_integer_divrem_cases.py',
    'tests/hia_vm_integer_divrem_controls.py',
    'tests/test_hia_vm_integer_divrem_native.py',
    'tests/fixtures/vm_integer_divrem_inputs_v1.json',
    'tests/fixtures/vm_integer_divrem_runtime_ce39.py.txt',
    'docs/HIA_VM_INTEGER_DIVREM.md',
    'examples/hia_bootstrap/vm_integer_arithmetic.hepta',
    'tools/build_hia_vm_integer_arithmetic.py',
    'tools/qualify_hia_vm_integer_arithmetic.py',
    'tools/read_hia_vm_integer_arithmetic.py',
    'tests/hia_vm_integer_arithmetic_cases.py',
    'tests/hia_vm_integer_arithmetic_controls.py',
    'tests/test_hia_vm_integer_arithmetic_native.py',
    'tests/fixtures/vm_integer_arithmetic_inputs_v1.json',
    'docs/HIA_VM_INTEGER_ARITHMETIC.md',
    'examples/hia_bootstrap/vm_integer_scalar.hepta',
    'tools/build_hia_vm_integer_scalar.py',
    'tools/qualify_hia_vm_integer_scalar.py',
    'tools/read_hia_vm_integer_scalar.py',
    'tests/hia_vm_integer_scalar_cases.py',
    'tests/hia_vm_integer_scalar_controls.py',
    'tests/test_hia_vm_integer_scalar_native.py',
    'tests/fixtures/vm_integer_scalar_inputs_v1.json',
    'docs/HIA_VM_INTEGER_SCALAR.md',
    'tests/fixtures/caller_qualifier_successor_provenance_v1.json',
    'tests/fixtures/native_delivery_original_9c46166.json',
    'tests/fixtures/store_native_delivery_original_c019.json',
    'tests/hia_caller_terminal_admission.py',
    'tests/fixtures/hia_native_build_admission_callers_aac7550.json',
    'tests/fixtures/hia_emission_original_73f1634/original-freeze.json',
    'tests/fixtures/hia_store_artifact_profile_callers_73f1634.json',
    'tests/fixtures/native_transport_worker_terminal_v2_provenance.json',
    'tests/fixtures/evaluation_worker_terminal_v2_provenance.json',
    'tests/test_hia_native_delivery.py',
    'tests/test_hia_native_transport_failures.py',
    'tests/test_hia_evaluation_native.py',
    'tools/qualify_hia_native_build_admission_callers.py',
    'tools/qualify_hia_emission_callers.py',
    'tools/qualify_hia_store_artifact_profile_callers.py',
    'tests/hia_native_transport_worker_successor.py',
    'tests/hia_native_delivery_sql.py',
    'tests/test_hia_caller_qualifier_successor.py',
    'tests/test_hia_evaluation_worker_successor.py',
    'tests/test_hia_store_native_delivery.py',
    'tests/__init__.py',
    'examples/hia_bootstrap/exec_release_policy.hepta',
    'examples/hia_bootstrap/exec_release_packer.hepta',
    'tools/generate_hia_exec_release.py',
    'tools/hia_exec_release_syscalls.S',
    'tools/build_hia_exec_release.py',
    'tools/hia_exec_release_child.py',
    'tools/qualify_hia_exec_release.py',
    'tools/read_hia_exec_release.py',
    'tests/hia_exec_release_controls.py',
    'tests/test_hia_exec_release.py',
    'docs/HIA_EXEC_RELEASE_NATIVE.md',
    "tools/hia_cold_native_transport.h",
    "tools/hia_cold_native_transport.c",
    "tools/hia_cold_native_transport_driver.c",
    "tools/hia_cold_native_transport_python.c",
    "tools/hia_cold_native_transport_handoff_controls.c",
    "tools/hia_cold_native_transport_bridge.py",
    "tools/generate_hia_cold_native_transport.py",
    "tools/build_hia_cold_native_transport.py",
    "tools/hia_cold_native_transport_evidence.py",
    "tools/qualify_hia_cold_native_transport.py",
    "tools/read_hia_cold_native_transport.py",
    "tests/test_hia_cold_native_transport.py",
    "tests/fixtures/cold_native_transport_original_gates_v3.json",
    "tests/fixtures/cold_native_transport_controls_v3.json",
    "docs/HIA_COLD_NATIVE_TRANSPORT.md",
    "examples/hia_bootstrap/cold_native_transport.hepta",
    "tools/hia_cold_native_transport_reference_controls.c",
    "tools/qualify_hia_cold_native_transport_references.py",
    "tools/hia_cold_native_transport_fd_controls.c",
    "tools/qualify_hia_cold_native_transport_fds.py",
    "tests/fixtures/cold_native_transport_fd_successor_v1.json",
    "tests/fixtures/cold_native_transport_controls_v4.json",
    "tools/hia_cold_native_transport_control_target.c",
    "tools/hia_cold_native_transport_policy_controls.c",
    "tests/hia_cold_native_transport_control_cases.py",
    "tools/qualify_hia_cold_native_transport_controls.py",
    "tools/read_hia_cold_native_transport_controls.py",
    "tests/test_hia_cold_native_transport_controls.py",
    # Current source successors and the exact inputs read by their new controls.
    "tests/hia_caller_diagnostics_admission.py",
    "tests/fixtures/caller_deadline_diagnostics_v1.json",
    "tests/test_hia_caller_diagnostics_admission.py",
    "tests/fixtures/caller_terminal_diagnostics_dependency_v1.json",
    "tests/test_hia_evaluation_caller_admission.py",
    "tests/fixtures/slot_worker_terminal_v2.json",
    "tests/hia_slot_worker_terminal.py",
    "tests/test_hia_slot_worker_terminal.py",
    "tools/read_hia_slot_worker_terminal.py",
    "tests/fixtures/hia_cli_discovery_verified_build.json",
    "tests/fixtures/hia_cli_discovery_word_memory.json",
    "tests/fixtures/hia_cli_discovery_default_successor.json",
    "tests/fixtures/static_budget_word_memory_d998.py.txt",
    "tests/test_hia_slot_word_memory.py",
    "tests/fixtures/slot_operations_word_memory_v8.json",
    "tests/fixtures/worker_unknown_original_r17b/hia_agent_worker.py.txt",
    "tests/hia_slot_operations_qualification_support.py",
    "tests/hia_slot_operations_installed_observer.py",
    "tests/test_hia_slot_operations_native.py",
    "tools/build_hia_slot_operations.py",
    "tools/read_hia_slot_definition_lifetime.py",
    "tests/fixtures/evaluation_callers_19065.json",
    "tests/fixtures/evaluation_historical_controls_v1.json",
    "tools/qualify_hia_evaluation_callers.py",
    "tools/run_hia_unittest_gate.py",
    "tools/generate_hia_slot_operations.py",
    "tools/generate_hia_service_context.py",
    "tools/generate_hia_store_lifecycle.py",
    "tools/hia_service_context_arithmetic.py",
    "tests/test_hia_agent_buffer_lifecycle.py",
    "tests/test_hia_agent_external_roots.py",
    "tests/test_hia_agent_native_campaign.py",
    "tests/test_hia_agent_native_lease_snapshot.py",
    "tests/test_hia_agent_native_machine_validation.py",
    "tests/test_hia_agent_native_tools.py",
    "tests/test_hia_candidate_budget_native.py",
    "tests/test_hia_cost_ledger_native.py",
    "tests/test_hia_execution_budget_native.py",
    "tests/test_hia_first_use.py",
    "tests/test_hia_slot_ledger_native_integration.py",
    "tests/test_hia_worker_native_helpers.py",
    # Exact existing Delivery guards and their consumed original source data.
    "tests/fixtures/delivery_diagnostic_source_successors_v1.json",
    "tests/fixtures/delivery_sqlite_boundary_source_v3.json",
    "tests/test_hia_delivery_diagnostic_sources.py",
    "tests/hia_store_delivery_successor.py",
    "tests/fixtures/store_delivery_successor_provenance.json",
    "docs/HIA_NATIVE_DELIVERY_CAUSALITY.md",
    "tests/fixtures/AgentStore._ref.py.txt",
    "tests/fixtures/AgentStore.check_profile.py.txt",
    "tests/fixtures/AgentStore.get.py.txt",
    "tests/fixtures/AgentStore.get_json.py.txt",
    "tests/fixtures/AgentStore.json.py.txt",
    "tests/fixtures/AgentStore.profile.py.txt",
    "tests/fixtures/AgentStore.put.py.txt",
    "tests/fixtures/AgentStore.resolve_uri.py.txt",
    "tests/fixtures/cost_ledger_b569c210.py.txt",
    "tests/fixtures/cost_ledger_callers_b569c210.json",
    "tests/fixtures/hia_agent_store_73f1634.py.txt",
    "tests/fixtures/hia_emission_original_73f1634/cases.json",
    "tests/fixtures/hia_emission_original_73f1634/hia_emission_compile_73f1634.py.txt",
    "tests/fixtures/hia_emission_original_73f1634/hia_emission_emit_73f1634.py.txt",
    "tests/fixtures/hia_emission_original_73f1634/hia_emission_original_oracle.py",
    "tests/fixtures/hia_evaluation_value_19065.py.txt",
    "tests/fixtures/hia_native_build_dispatch_cases_aac7550.json",
    "tests/fixtures/hia_native_build_inputs_aac7550.py.txt",
    "tests/fixtures/hia_native_build_native_aac7550.py.txt",
    "tests/fixtures/hia_native_build_receipt_aac7550.py.txt",
    "tests/fixtures/hia_native_build_signatures_aac7550.py.txt",
    "tests/fixtures/hia_store_artifact_profile_cases_73f1634.json",
    "tests/fixtures/service_context_b569c21.py.txt",
    "tests/fixtures/service_context_callers_b569c21.json",
    "tests/fixtures/store_lifecycle_ad352ee.py.txt",
    "tests/fixtures/store_lifecycle_callers_ad352ee.json",
    "tests/hia_evaluation_oracle.py",
    "tests/hia_evaluation_scenarios.py",
    "tests/hia_native_build_admission_oracle.py",
    "tests/hia_native_build_admission_scenarios.py",
    "tests/hia_native_build_dispatch_oracle.py",
    "tests/hia_native_delivery_cases.py",
    "tests/hia_service_context_fixtures.py",
    "tests/hia_store_artifact_profile_oracle.py",
    "tests/hia_store_lifecycle_fixtures.py",
    "tests/hia_store_limit_oracle.py",
    "tests/hia_store_literal_call_oracle.py",
    "tests/test_hia_agent_artifact_store_native.py",
    "tests/test_hia_agent_journal_native.py",
    "tests/test_hia_agent_native_machine_choices.py",
    "tests/test_hia_agent_native_proof_contract.py",
    "tests/test_hia_emission_native.py",
    "tests/test_hia_execution_observation_native.py",
    "tests/test_hia_native_build_admission_native.py",
    "tests/test_hia_native_build_dispatch.py",
    "tests/test_hia_service_context_native.py",
    "tests/test_hia_store_artifact_profile_native.py",
    "tests/test_hia_store_lifecycle_native.py",
    "tools/build_hia_cost_ledger.py",
    "tools/build_hia_emission.py",
    "tools/build_hia_evaluation.py",
    "tools/build_hia_native_build_admission.py",
    "tools/build_hia_service_context.py",
    "tools/build_hia_store_lifecycle.py",
    "tools/generate_hia_store_artifact_profile.py",
    "tools/qualify_hia_agent_journal_callers.py",
    "tools/qualify_hia_cost_ledger_callers.py",
    "tools/qualify_hia_native_delivery.py",
    "tools/qualify_hia_service_context_callers.py",
    "tools/qualify_hia_store_lifecycle_callers.py",
    # Complete Bootstrap caller source admission; no native qualification claim.
    "tests/test_hia_service_bootstrap_caller_admission.py",
    "tools/qualify_hia_service_bootstrap_callers.py",
    "tests/fixtures/hia_service_bootstrap_original_r12/caller-scopes.json",
    # Independent Bootstrap caller readback and complete Source4 input closure.
    "tools/read_hia_service_bootstrap.py",
    "tests/hia_service_bootstrap_support.py",
    "tests/test_hia_service_bootstrap_caller_readback.py",
    # Versioned artifact preparation and the complete Source4 read closure.
    'tests/hia_service_artifact_preparation.py',
    'tests/test_hia_service_artifact_preparation.py',
    'tests/fixtures/hia_service_artifact_preparation_v2.json',
    'tests/fixtures/hia_service_artifact_original_5bf/oracle-preparation-v1.py.txt',
    'tests/hia_service_artifact_oracle.py',
    'tests/hia_service_artifact_observer.py',
    'tests/fixtures/hia_service_artifact_original_5bf/artifact.5bf.py.txt',
    'tests/fixtures/hia_service_artifact_original_5bf/profile.5bf.py.txt',
    'tests/fixtures/hia_service_artifact_original_5bf/cases.json',
    'tests/fixtures/hia_service_artifact_original_5bf/source-identity.json',
    'tests/fixtures/hia_service_artifact_original_5bf/freeze.json',
    # Complete original artifact Source3 and LocalRelease3.
    'tests/test_hia_service_artifact_local_release.py',
    'tests/hia_service_artifact_local_release_observer.py',
    'tests/test_hia_service_artifact_native.py',
    'tools/generate_hia_service_artifact.py',
    # Actual transitive authoring imports required by the original generator.
    'tools/hia_selfhost_chain_elf.py',
    'tools/hia_selfhost_cli.py',
    'tools/hia_selfhost_effects.py',
    'tools/hia_selfhost_exports.py',
    'tools/hia_selfhost_keywords.py',
    'tools/hia_selfhost_limits.py',
    'tools/hia_selfhost_multi_results.py',
    'tools/hia_selfhost_names.py',
    'tools/hia_selfhost_owned_elf.py',
    'tools/hia_selfhost_returned_loans.py',
    'tools/hia_selfhost_signed.py',
    'tools/hia_selfhost_traps.py',
    'tools/hia_selfhost_word_memory.py',
    # Journal preparation Source controls and their fixed complete caller input closure.
    'tests/fixtures/hia_service_discovery_original_r5/caller-scopes.json',
    'tests/fixtures/hia_service_verification_original_r12/caller-scopes.json',
    'tests/fixtures/hia_store_transaction_separate_5bf.json',
    'tests/fixtures/journal_installed_preparation_v1.py.txt',
    'tests/fixtures/journal_installed_preparation_v2.json',
    'tests/hia_journal_installed_preparation.py',
    'tests/test_hia_delivery_journal_preparation.py',
    'tests/test_hia_journal_caller_preparation.py',
    'tests/test_hia_journal_installed_preparation.py',
    'tests/test_hia_service_bootstrap_journal_preparation.py',
    'tests/test_hia_slot_ledger_native.py',
    'tools/qualify_hia_service_discovery_callers.py',
    'tools/qualify_hia_service_verification_callers.py',
    'tools/qualify_hia_store_transaction.py',
    'tests/hia_service_artifact_worker_terminal.py',
    'tools/read_hia_service_artifact_worker_terminal.py',
    'tests/test_hia_service_artifact_worker_terminal.py',
    'tests/fixtures/service_artifact_worker_terminal_v2.json',
    'tests/test_hia_service_context_caller_admission.py',
    'tools/build_hia_service_artifact.py',
    'tests/fixtures/cost_context_caller_source_successors_v1.json',
    'tests/fixtures/hia_artifact_delivery_callers_5bf69586.json',
    'tests/fixtures/hia_artifact_delivery_original_5da589f0.json',
    'tests/test_artifact_publication.py',
    'tests/test_hia_agent_assembly.py',
    'tests/test_hia_artifact_publication_native.py',
    'tests/test_hia_artifact_publication_route.py',
    'tests/test_hia_cost_artifact_caller_admission.py',
    'tests/test_hia_cost_context_caller_delivery_source.py',
    'tests/test_hia_ndu_bridge.py',
    'tools/qualify_hia_artifact_delivery_callers.py',
    'tests/test_hia_linked_observer_build_custody.py',
    'tests/test_hia_observer_stream_retention.py',
    'tests/test_hia_selfhost_linked_observer.py',
    'tests/test_hia_selfhost_native_observer.py',
    'tools/hia_selfhost_linked_observer.py',
    'tools/hia_selfhost_native_observer.py',
    # Complete current Record/Slot support, already declared by MANIFEST.in.
    'tests/fixtures/hia_verified_record_original_02230712.py.txt',
    'tools/hia_verified_record_reference.py',
    'tests/test_hia_verified_record_reference.py',
    'tests/fixtures/hia_slot_terminal_source_fixture_v1.json',
    'tests/hia_slot_terminal_source_fixture.py',
    'tests/test_hia_slot_terminal_source_fixture.py',
    # Complete installed-proof source relation; historical endpoints stay fixed.
    'tests/fixtures/hia_retained_installed_proof_source_v1.json',
    'tests/test_hia_retained_installed_proof_source.py',
    'tests/test_hia_cold_journal_raw_bypass.py',
    'tests/test_hia_cold_codec_word_reductions.py',
    'tests/test_hia_cold_lz_dictionary.py',
    'tests/fixtures/hia_cold_archive_codec_loops_original.py.txt',
    'tools/build_hia_worker_prepare_component.py',
    'tests/test_hia_worker_prepare_component.py',
)
SDIST_SUPPORT_FILES=tuple(dict.fromkeys(SDIST_SUPPORT_FILES))
from tests.hia_current_caller_input_profile import (
    additional_sdist_support, retained_resource_role_setup)
from tools.hia_native_final_component_package import current_sdist_support
SDIST_SUPPORT_FILES = current_sdist_support(SDIST_SUPPORT_FILES, additional_sdist_support())
WHEEL_PACKAGE_FILES=(
    'hepta/hia_agent_contract_profile.py',
    'hepta/hia_agent_store_transport_native.py',
    'hepta/native/slot_mechanical.c',
    'hepta/native/slot_mechanical_build.py',
)
# Independently selected executable-capture data; not Agent identity inputs.
EXECUTABLE_CAPTURE_RESOURCES=(
    'examples/hia_bootstrap/executable_capture.hepta',
    'tools/hia_executable_capture_syscalls.S',
    'tools/generate_hia_executable_capture.py',
    'tools/build_hia_executable_capture.py',
    'tools/qualify_hia_selfhost.py',
    'tools/build_hia_source_build.py',
    'tools/build_hia_json_preflight.py',
    'tools/qualify_hia_store_file_capture_originals.py',
    'tools/generate_hia_selfhost.py',
    'tests/fixtures/executable_capture_r19_original.py.txt',
    'tests/hia_executable_capture_originals.py',
    'tests/fixtures/executable_capture_cases.json',
    'tests/test_hia_executable_capture.py',
    'tests/hia_executable_capture_receipt_controls.py',
    'tests/test_hia_executable_capture_receipt.py',
    'tests/fixtures/executable_capture_receipt_controls_v2.json',
    'docs/HIA_EXECUTABLE_CAPTURE.md',
)
# Independent explicit div/rem data; no Agent helper/default selection.
VM_INTEGER_DIVREM_RESOURCES = ('examples/hia_bootstrap/vm_integer_divrem.hepta',)
VM_INTEGER_ARITHMETIC_RESOURCES = ('examples/hia_bootstrap/vm_integer_arithmetic.hepta',)
VM_INTEGER_SCALAR_RESOURCES = ('examples/hia_bootstrap/vm_integer_scalar.hepta',)
BUNDLED_SOURCE_BINDINGS={
    'owned_reference':('hepta.hia_scalar_reference_native','owned'),
    'borrowed_module_object':('hepta.hia_borrowed_module_native','borrowed-object'),
    'borrowed_module_frontend':('hepta.hia_borrowed_module_native','borrowed-module-frontend'),
    'borrowed_module_linker':('hepta.hia_borrowed_module_native','borrowed-linker'),
    'borrowed_write_module_object':('hepta.hia_borrowed_write_native','borrowed-write-object'),
    'borrowed_write_module_frontend':('hepta.hia_borrowed_write_native','borrowed-write-module-frontend'),
    'borrowed_write_module_linker':('hepta.hia_borrowed_write_native','borrowed-write-linker'),
    'borrowed_cfg_module_object':('hepta.hia_borrowed_cfg_native','borrowed-cfg-object'),
    'borrowed_cfg_module_frontend':('hepta.hia_borrowed_cfg_native','borrowed-cfg-module-frontend'),
    'borrowed_cfg_module_linker':('hepta.hia_borrowed_cfg_native','borrowed-cfg-linker'),
    'scalar_helper_module_object':('hepta.hia_scalar_module_object_native','helper-object'),
    'elf_static_linker':('hepta.hia_scalar_module_object_native','linker'),
    'cli_control':('hepta.hia_cli_native','control'),
    'cli_format':('hepta.hia_cli_native','format'),
    'composite_function_admit':('hepta.hia_composite_functions_native','admit'),
    'composite_function_records':('hepta.hia_composite_functions_native','records'),
    'composite_function_advanced':('hepta.hia_composite_functions_native','advanced'),
    'composite_function_terms':('hepta.hia_composite_functions_native','terms'),
    'composite_function_render':('hepta.hia_composite_functions_native','render'),
    'composite_constructor_owner':('hepta.hia_composite_constructor_native','owner'),
    'composite_constructor_render':('hepta.hia_composite_constructor_native','render'),
    'composite_outer_owner':('hepta.hia_composite_outer_native','owner'),
    'composite_outer_render':('hepta.hia_composite_outer_native','render'),
}

# Fresh installed processes separate the producer and independent consumer.
# Only the pinned copied Z3 dependency is added; no checkout path is admitted.
INSTALLED_PROOF_CHILD = r'''
import ctypes, importlib.abc, json, os, sys
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
installed, dependencies = map(Path, sys.argv[1:3])
sys.path[:0] = [str(installed), str(dependencies)]
class NoCheckout(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname in ('tools', 'tests') or fullname.startswith(('tools.', 'tests.')):
            raise AssertionError('installed proof imported checkout code: ' + fullname)
sys.meta_path.insert(0, NoCheckout())
import hepta
assert Path(hepta.__file__).resolve().parent == installed / 'hepta'
from hepta.hia_agent_contract import installation_manifest
from hepta.hia_program import verify_program
from hepta import hia_program_native as producer
document = json.loads(sys.stdin.buffer.read())
directory = Path(sys.argv[4])
if sys.argv[3] == 'produce':
    checked = verify_program(document)
    image = producer.emit_program_machine(checked)
    build = producer.compile_program_machine(image, program=checked,
        output=directory / 'program.so', linker=sys.argv[5])
    (directory / 'program.o').write_bytes(image.object_bytes)
    print(json.dumps({'installation': installation_manifest(), 'build': build}, sort_keys=True))
else:
    from hepta.hia_safe_core import validate_safe_core_artifact
    from hepta.hia_safe_core_elf import SafeCoreELFRejected, _ELF
    from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact, SafeCoreLoadedRejected
    from hepta.hia_agent_runner import _sealed_native_functions
    from hepta import native_mapping_identity
    object_bytes = (directory / 'program.o').read_bytes()
    final_bytes = (directory / 'program.so').read_bytes()
    def absent(*args, **kwargs):
        raise AssertionError('independent installed consumer invoked a producer or child')
    with (patch.object(producer, 'emit_program_machine', side_effect=absent),
          patch.object(producer, 'compile_program_machine', side_effect=absent),
          patch.object(producer._Emitter, 'render', side_effect=absent),
          patch('subprocess.Popen', side_effect=absent)):
        if sys.argv[3] == 'changed-final':
            changed = bytearray(final_bytes)
            changed[_ELF(final_bytes, 3).section('.text', 1)['offset']] ^= 1
            try:
                validate_safe_core_artifact(document, object_bytes, bytes(changed))
            except SafeCoreELFRejected:
                print(json.dumps({'changed_final_rejected': True}))
            else:
                raise AssertionError('changed installed final image received a proof')
        else:
            assert sys.argv[3] in ('consume', 'changed-live')
            proof = validate_safe_core_artifact(document, object_bytes, final_bytes)
            assert proof['ok'] and proof['complete']
            assert proof['checker']['producer_reemission_used'] is False
            assert proof['subject']['final_image_sha256'] == sha256(final_bytes).hexdigest()
            for name, digest in proof['checker']['source_identity'].items():
                assert sha256((installed / 'hepta' / name).read_bytes()).hexdigest() == digest
            mappings, descriptors, loaded_pages = [], [], []
            verify_mapping = native_mapping_identity.verify_loaded_symbols
            def observe(fd, functions):
                mapping = verify_mapping(fd, functions)
                mappings.append(mapping)
                descriptors.append(fd)
                loaded = bind_loaded_safe_core_artifact(
                    object_bytes, final_bytes, 'calculate', fd, functions['calculate'])
                assert loaded['image_binding'] == proof['image_binding']
                assert loaded['exact_live_executable_bytes_observed'] is True
                loaded_pages.append(loaded)
                return mapping
            signature = {'calculate': {'params': ['u32', 'u32'], 'returns': ['u32']}}
            values = (0, 1, 127, 255, 65535, 2**31 - 1, 2**31, 2**32 - 1)
            with patch.object(native_mapping_identity, 'verify_loaded_symbols', side_effect=observe):
                with _sealed_native_functions(final_bytes, signature) as functions:
                    assert len(descriptors) == len(loaded_pages) == 1
                    descriptor = descriptors[0]
                    changed_live_rejected = False
                    if sys.argv[3] == 'changed-live':
                        function = functions['calculate']
                        address = ctypes.cast(function, ctypes.c_void_p).value
                        page_size = os.sysconf('SC_PAGE_SIZE')
                        page = address // page_size * page_size
                        original = ctypes.string_at(address, 1)
                        libc = ctypes.CDLL(None, use_errno=True)
                        protect = libc.mprotect
                        protect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
                        protect.restype = ctypes.c_int
                        changed_memory = False
                        try:
                            assert protect(page, page_size, 3) == 0
                            ctypes.memmove(address, bytes([original[0] ^ 1]), 1)
                            changed_memory = True
                            assert protect(page, page_size, 5) == 0
                            assert os.pread(descriptor, len(final_bytes), 0) == final_bytes
                            assert verify_mapping(descriptor, functions) == mappings[0]
                            try:
                                bind_loaded_safe_core_artifact(
                                    object_bytes, final_bytes, 'calculate', descriptor, function)
                            except SafeCoreLoadedRejected as error:
                                assert 'actual executable mapping bytes differ' in str(error)
                                changed_live_rejected = True
                            else:
                                raise AssertionError('private executable COW escaped installed verification')
                        finally:
                            if changed_memory:
                                assert protect(page, page_size, 3) == 0
                                ctypes.memmove(address, original, 1)
                            assert protect(page, page_size, 5) == 0
                        # No altered instruction is invoked. Reobserve the
                        # restored RX pages before any finite native call.
                        restored = bind_loaded_safe_core_artifact(
                            object_bytes, final_bytes, 'calculate', descriptor, function)
                        assert restored == loaded_pages[0]
                    for left in values:
                        for right in values:
                            assert functions['calculate'](left, right) == (left + right) % 2**32
                    loaded_pages.append(bind_loaded_safe_core_artifact(
                        object_bytes, final_bytes, 'calculate', descriptor, functions['calculate']))
            assert functions == {} and len(mappings) == 1
            assert len(loaded_pages) == 2 and loaded_pages[0] == loaded_pages[1]
            print(json.dumps({'installation': installation_manifest(), 'proof': proof,
                              'loaded_mapping': mappings[0], 'loaded_pages': loaded_pages,
                              'changed_live_rejected': changed_live_rejected,
                              'native_cases': len(values)**2}, sort_keys=True))
for name, module in tuple(sys.modules.items()):
    if name == 'hepta' or name.startswith('hepta.'):
        assert installed in Path(module.__file__).resolve().parents, (name, module.__file__)
assert not any(name in ('tools', 'tests') or name.startswith(('tools.', 'tests.')) for name in sys.modules)
'''


class AgentInstalledResourceSourceTests(unittest.TestCase):
    def test_source_builder_roles_remain_closed_and_compiler_data_remains_packaged(self):
        self.assertEqual(SOURCE_BUILD_FILES,(
            'examples/hia_bootstrap/source_build_policy.hepta',
            'examples/hia_bootstrap/selfhost.hepta',
            'examples/hia_bootstrap/source_build_packer.hepta',
        ))
        self.assertEqual(COMPILER_BUILD_FILES,('examples/hia_bootstrap/core_json_cli_packer.hepta',))
        self.assertEqual(SCALAR_LEAF_BUILD_FILES,('examples/hia_bootstrap/scalar_leaf_native.hepta',))
        self.assertTrue(set(SCALAR_LEAF_BUILD_FILES).isdisjoint((*NATIVE_SOURCE_FILES,*SOURCE_BUILD_FILES,*COMPILER_BUILD_FILES)))
        self.assertTrue(set(COMPILER_BUILD_FILES).isdisjoint(
            (*NATIVE_SOURCE_FILES,*SOURCE_BUILD_FILES,*PUBLICATION_BUILD_FILES)))
        self.assertLessEqual(set(COMPILER_BUILD_FILES),set(RESOURCES))
        self.assertEqual(len(RESOURCES),len(set(RESOURCES)))
        from hepta.hia_core_lowering_selection import ABI_SOURCE, checked_abi, source_names
        backend_abi=checked_abi((ROOT/ABI_SOURCE).read_bytes())
        self.assertEqual(BACKEND_BUILD_FILES,(ABI_SOURCE,*source_names(backend_abi)))
        self.assertEqual(len(source_names(backend_abi)),33)
        self.assertTrue(set(BACKEND_BUILD_FILES).isdisjoint(
            (*NATIVE_SOURCE_FILES,*SOURCE_BUILD_FILES,*COMPILER_BUILD_FILES,*PUBLICATION_BUILD_FILES)))
        self.assertLessEqual(set(BACKEND_BUILD_FILES),set(RESOURCES))

    def test_actual_build_hook_uses_distinct_discovery_and_native_resource_paths(self):
        import ast
        source=ast.parse((ROOT/'setup.py').read_text())
        functions=[n for n in source.body if isinstance(n,ast.FunctionDef) and n.name=='agent_resources']
        self.assertEqual(len(functions),1)
        namespace={'ast':ast,'Path':Path,'ROOT':ROOT}
        exec(compile(ast.Module(body=functions,type_ignores=[]),'setup.py','exec'),namespace)
        self.assertEqual(namespace['agent_resources'](),RESOURCES)
        capture_functions=[n for n in source.body if isinstance(n,ast.FunctionDef) and n.name=='executable_capture_resources']
        self.assertEqual(len(capture_functions),1)
        exec(compile(ast.Module(body=capture_functions,type_ignores=[]),'setup.py','exec'),namespace)
        self.assertEqual(namespace['executable_capture_resources'](RESOURCES),EXECUTABLE_CAPTURE_RESOURCES)
        vm_resources=[node.value for node in source.body if isinstance(node,ast.Assign)
                      and any(isinstance(target,ast.Name) and target.id=='VM_INTEGER_DIVREM_RESOURCES'
                              for target in node.targets)]
        self.assertEqual(len(vm_resources),1)
        self.assertEqual(ast.literal_eval(vm_resources[0]),VM_INTEGER_DIVREM_RESOURCES)

    def test_sdist_manifest_explicitly_preserves_every_agent_resource(self):
        declared=[line.removeprefix('include ') for line in (ROOT/'MANIFEST.in').read_text().splitlines() if line.startswith('include ')]
        self.assertTrue(set(RESOURCES).isdisjoint(SDIST_SUPPORT_FILES))
        self.assertEqual(set(declared),set(RESOURCES)|set(SDIST_SUPPORT_FILES))
        self.assertEqual(len(declared),len(RESOURCES)+len(SDIST_SUPPORT_FILES))
        for name in SDIST_SUPPORT_FILES:
            self.assertTrue((ROOT/name).is_file(),name)

    def test_current_profile_resources_and_authors_have_complete_packaging_registration(self):
        from tools.hia_native_sdist import FRONTEND_MODULES
        from tools.hia_selfhost_contract import SOURCE_FILES
        profile = 'docs/HIA_AGENT_NATIVE_CONTRACT_PROFILE.json'
        reader = 'hepta/hia_agent_contract_profile.py'
        authors = (
            'tools/generate_hia_agent_native_contract_c703.py',
            'tools/generate_hia_agent_native_contract_extended.py',
        )
        self.assertEqual(RESOURCES.count(profile), 1)
        self.assertEqual(SOURCE_FILES.count(profile), 1)
        self.assertEqual(FRONTEND_MODULES.count(reader), 1)
        self.assertEqual(WHEEL_PACKAGE_FILES.count(reader), 1)
        self.assertEqual(SDIST_SUPPORT_FILES.count(reader), 1)
        for author in authors:
            self.assertEqual(SOURCE_FILES.count(author), 1)
            self.assertEqual(SDIST_SUPPORT_FILES.count(author), 1)
        self.assertTrue(set(authors).isdisjoint(RESOURCES))
        # Current roles are checked here; the retained-role method is unchanged.
        self.assertEqual(COMPILER_BUILD_FILES, (
            'examples/hia_bootstrap/core_json_cli_packer.hepta',
            'examples/hia_bootstrap/selfhost_aarch64.hepta',
        ))

    def test_every_actual_worker_asset_is_in_source_release_and_shared_identity(self):
        from tools.hia_selfhost_contract import SOURCE_FILES,CONTRACT_PATH
        from tools.hia_release import BOOTSTRAP_FILES
        for paths in ((*SOURCE_FILES,CONTRACT_PATH),BOOTSTRAP_FILES):
            self.assertLessEqual(set(RESOURCES),set(paths))

    def test_complete_source_binding_map_matches_each_actual_runtime_bridge(self):
        from tests.hia_native_resource_bindings import observe_native_source_bindings
        observed=observe_native_source_bindings(ROOT,BUNDLED_SOURCE_BINDINGS)
        self.assertEqual(set(observed),set(NATIVE_SOURCE_FILES))
        for resource,source in observed.items():
            self.assertEqual(source,ROOT/resource)
        self.assertEqual(len(observed),len(NATIVE_SOURCE_FILES))
        self.assertLessEqual(set(BUNDLED_SOURCE_BINDINGS),
                             {Path(name).stem for name in observed})

from tests.hia_native_final_resource_binding_scope import current_source_binding_setup
AgentInstalledResourceSourceTests.setUp = current_source_binding_setup(globals(), retained_resource_role_setup)


class AgentInstalledResourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.test_hia_agent_identity_native import witnesses
        witnesses() # Complete independent VM bytes precede native seed.
        from tests.test_hia_agent_slice_native import references
        references() # Graph result bytes also precede native seed.
        from tools.qualify_hia_selfhost import build_seed,compile_stage
        from hepta.hia_agent_identity_native import SOURCE,SCHEMA
        from tests.test_hia_agent_entry import CHILD
        from tests.test_hia_artifact_publication_native import observe,fields,vm_pack
        observe(b'abc',b'abc',fields(p0=3,p16=3,p24=3))
        vm_pack(b'\xc3',b'\xc3')  # Publication policy/packer VM before native seed.
        cls.temp=tempfile.TemporaryDirectory(prefix='hia-installed-resources-');cls.folder=Path(cls.temp.name)
        source=cls.folder/'source';source.mkdir();cls.source=source
        shutil.copytree(ROOT/'hepta',source/'hepta',ignore=shutil.ignore_patterns('__pycache__'))
        for name in (*RESOURCES,*SDIST_SUPPORT_FILES,'setup.py','pyproject.toml','MANIFEST.in'):
            target=source/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,target)
        def build(name,args):
            with (cls.folder/(name+'.log')).open('xb') as out:
                result=subprocess.run([sys.executable,'-B',*map(str,args)],cwd=source,
                    env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},stdout=out,stderr=subprocess.STDOUT)
            if result.returncode:raise AssertionError(name+': '+(cls.folder/(name+'.log')).read_text())
        # Exercise both source-distribution and wheel packaging, outside ROOT.
        from tests.hia_distribution_fixture import stage_cold_sources
        stage_cold_sources(source)
        build('sdist',['setup.py','sdist','--dist-dir',cls.folder/'sdist'])
        archive,=(cls.folder/'sdist').glob('*.tar.gz')
        with tarfile.open(archive) as tar:
            paths=tar.getnames();prefix=paths[0].split('/')[0]+'/'
            for name in (*RESOURCES,*SDIST_SUPPORT_FILES):
                assert tar.extractfile(prefix+name).read()==(ROOT/name).read_bytes()
        build('wheel',['-m','pip','wheel', '--no-index','--no-deps','--no-build-isolation',
                       '--config-settings','hia.reference-wheel=true','--wheel-dir',cls.folder/'wheels',archive])
        wheel,=(cls.folder/'wheels').glob('*.whl');cls.wheel=wheel;cls.installed=cls.folder/'installed'
        build('install',['-m','pip','install','--no-deps','--no-index','--target',cls.installed,wheel])
        cls.native=cls.folder/'native';cls.native.mkdir()
        seed,_=build_seed(cls.native);compiler=(ROOT/'examples/hia_bootstrap/selfhost.hepta').read_bytes()
        first,_=compile_stage(cls.native,'B1',seed,compiler,image_format='seed-shared')
        second,_=compile_stage(cls.native,'B2',first,compiler);assert first.read_bytes()==second.read_bytes()
        cls.compiler=second
        image,_=compile_stage(cls.native,'identity',second,SOURCE.read_bytes())
        cls.manifest=cls.native/'manifest.json';cls.manifest.write_text(json.dumps(dict(schema=SCHEMA,source_sha256=sha256(SOURCE.read_bytes()).hexdigest(),image_path=image.name,image_sha256=sha256(image.read_bytes()).hexdigest(),compiler_sha256=sha256(second.read_bytes()).hexdigest())))
        from hepta.hia_agent_slice_native import SOURCE as SLICE_SOURCE,SCHEMA as SLICE_SCHEMA
        slice_image,_=compile_stage(cls.native,'slice',second,SLICE_SOURCE.read_bytes())
        cls.slice_manifest=cls.native/'slice-manifest.json'
        cls.slice_manifest.write_text(json.dumps(dict(schema=SLICE_SCHEMA,
            source_sha256=sha256(SLICE_SOURCE.read_bytes()).hexdigest(),image_path=slice_image.name,
            image_sha256=sha256(slice_image.read_bytes()).hexdigest(),compiler_sha256=sha256(second.read_bytes()).hexdigest())))
        from hepta.hia_agent_data_json_native import SOURCE as DATA_SOURCE, SCHEMA as DATA_SCHEMA
        data_image,_=compile_stage(cls.native,'agent-data-json',second,DATA_SOURCE.read_bytes())
        cls.data_manifest=cls.native/'data-manifest.json'
        cls.data_manifest.write_text(json.dumps(dict(schema=DATA_SCHEMA,
            source_sha256=sha256(DATA_SOURCE.read_bytes()).hexdigest(),image_path=data_image.name,
            image_sha256=sha256(data_image.read_bytes()).hexdigest(),compiler_sha256=sha256(second.read_bytes()).hexdigest())))
        from hepta.hia_agent_binary64_native import SOURCE as FLOAT_SOURCE, SCHEMA as FLOAT_SCHEMA
        float_image,_=compile_stage(cls.native,'agent-binary64',second,FLOAT_SOURCE.read_bytes())
        cls.float_manifest=cls.native/'binary64-manifest.json'
        cls.float_manifest.write_text(json.dumps(dict(schema=FLOAT_SCHEMA,
            source_sha256=sha256(FLOAT_SOURCE.read_bytes()).hexdigest(),image_path=float_image.name,
            image_sha256=sha256(float_image.read_bytes()).hexdigest(),compiler_sha256=sha256(second.read_bytes()).hexdigest())))
        # These are the genuine B2-produced Core-policy images, not a fixture ABI.
        cls.core_manifests={}
        from importlib import import_module
        for key in ('program_shape','instruction_policy','core_admission'):
            module=import_module('hepta.hia_'+key+'_native')
            core_image,_=compile_stage(cls.native,key,second,module.SOURCE.read_bytes())
            core_manifest=cls.native/(key+'-manifest.json')
            core_manifest.write_text(json.dumps(dict(schema=module.SCHEMA,
                source_sha256=sha256(module.SOURCE.read_bytes()).hexdigest(),image_path=core_image.name,
                image_sha256=sha256(core_image.read_bytes()).hexdigest(),compiler_sha256=sha256(second.read_bytes()).hexdigest())))
            cls.core_manifests[key]=core_manifest
        from hepta.hia_agent_binary64_format_native import SOURCE as PRINT_SOURCE, SCHEMA as PRINT_SCHEMA
        print_image,_=compile_stage(cls.native,'agent-binary64-format',second,PRINT_SOURCE.read_bytes())
        cls.print_manifest=cls.native/'binary64-format-manifest.json'
        cls.print_manifest.write_text(json.dumps(dict(schema=PRINT_SCHEMA,
            source_sha256=sha256(PRINT_SOURCE.read_bytes()).hexdigest(),image_path=print_image.name,
            image_sha256=sha256(print_image.read_bytes()).hexdigest(),compiler_sha256=sha256(second.read_bytes()).hexdigest())))
        from hepta.hia_native_helpers import SCHEMA as HELPERS_SCHEMA, TARGET as HELPERS_TARGET, ABI as HELPERS_ABI
        cls.helpers_manifest=cls.native/'worker-helpers.json'
        cls.helpers_manifest.write_text(json.dumps({
            'schema':HELPERS_SCHEMA,'target':HELPERS_TARGET,'abi':HELPERS_ABI,
            'helpers':[{'selector':selector,'manifest_path':manifest.name,
                        'manifest_sha256':sha256(manifest.read_bytes()).hexdigest()}
                       for selector,manifest in (
                           ('HEPTA_HIA_AGENT_IDENTITY_MANIFEST',cls.manifest),
                           ('HEPTA_HIA_AGENT_SLICE_MANIFEST',cls.slice_manifest),
                           ('HEPTA_HIA_AGENT_DATA_JSON_MANIFEST',cls.data_manifest),
                           ('HEPTA_HIA_AGENT_BINARY64_MANIFEST',cls.float_manifest),
                           ('HEPTA_HIA_AGENT_BINARY64_FORMAT_MANIFEST',cls.print_manifest))]},
            sort_keys=True),encoding='utf-8')
        cls.helpers_sha256=sha256(cls.helpers_manifest.read_bytes()).hexdigest()
        cls.helper_flags=('--native-helpers-manifest',str(cls.helpers_manifest),
                          '--expected-native-helpers-sha256',cls.helpers_sha256)
        from tools.build_hia_artifact_publication import build,current_sources,SOURCES,OPERATIONS
        from tools.hia_selfhost_contract import PROFILE
        cls.publication=cls.native/'publication';cold_path=os.environ.get('HEPTA_HIA_ARTIFACT_PUBLICATION_COLD_REPORT')
        if cold_path:
            from tools.hia_cold_compiler import compiler_from_cold_report
            qualified=compiler_from_cold_report(Path(cold_path))
            assert qualified.read_bytes()==second.read_bytes()
            build(cls.publication,qualified,Path(cold_path))
        else:
            # Honest actual B2 development build; never invent a cold PASS.
            from tools.qualify_hia_selfhost import invoke
            from tools.generate_hia_artifact_publication import MAGIC
            from tools.qualify_hia_selfhost_cli import inspect_executable
            import struct
            cls.publication.mkdir();images={}
            for label,name in zip(('policy','packer','sha256'),SOURCES[:3]):
                images[label],_=compile_stage(cls.publication,label,second,(ROOT/name).read_bytes())
            policy=images['policy'].read_bytes();sha=images['sha256'].read_bytes()
            result,raw=invoke(cls.publication,'pack',images['packer'],struct.pack('<3Q',MAGIC,len(policy),len(sha))+policy+sha)
            assert result['status']=='returned' and 0<result['core_u32']<=len(raw)
            code=raw[:result['core_u32']];inspect_executable(code)
            app=cls.publication/'hia-artifact';app.write_bytes(code);app.chmod(0o700)
            (cls.publication/'build.json').write_text(json.dumps(dict(schema='hepta.hia.artifact-publication-build.v1',
                status='NATIVE_ARTIFACT_PUBLICATION_BUILT',profile=PROFILE,source_manifest=current_sources(),operations=OPERATIONS,
                executable_path='hia-artifact',executable_sha256=sha256(code).hexdigest(),
                source_sha256={name:sha256((ROOT/name).read_bytes()).hexdigest() for name in SOURCES},development_only=True)))
        # Reuse this actual sdist/wheel and genuine compiler for the two new
        # components. A configured cold path must use each strict real builder.
        from hepta.hia_nominal_json_native import SOURCE as NOMINAL_SOURCE,SCHEMA as NOMINAL_SCHEMA
        nominal_cold=os.environ.get('HEPTA_HIA_NOMINAL_JSON_COLD_REPORT')
        if nominal_cold:
            from tools.build_hia_nominal_json import build as build_nominal
            from tools.hia_cold_compiler import compiler_from_cold_report
            qualified=compiler_from_cold_report(Path(nominal_cold))
            assert qualified.read_bytes()==second.read_bytes()
            cls.nominal_manifest=build_nominal(cls.native/'nominal-cold',qualified,Path(nominal_cold))
        else:
            nominal_image,_=compile_stage(cls.native,'nominal-json',second,NOMINAL_SOURCE.read_bytes())
            cls.nominal_manifest=cls.native/'nominal-manifest.json'
            cls.nominal_manifest.write_text(json.dumps(dict(schema=NOMINAL_SCHEMA,
                source_sha256=sha256(NOMINAL_SOURCE.read_bytes()).hexdigest(),image_path=nominal_image.name,
                image_sha256=sha256(nominal_image.read_bytes()).hexdigest(),compiler_sha256=sha256(second.read_bytes()).hexdigest())))
        cls.source_build=cls.native/'source-build'
        source_build_cold=os.environ.get('HEPTA_HIA_SOURCE_BUILD_COLD_REPORT')
        if source_build_cold:
            from tools.build_hia_source_build import build as build_sources
            from tools.hia_cold_compiler import compiler_from_cold_report
            qualified=compiler_from_cold_report(Path(source_build_cold))
            assert qualified.read_bytes()==second.read_bytes()
            cls.source_builder=build_sources(cls.source_build,qualified,Path(source_build_cold))
        else:
            # Actual bootstrap development, with no fabricated cold receipt.
            from tools.qualify_hia_selfhost import invoke
            from tools.generate_hia_source_build import PACK_MAGIC
            from tests.test_hia_source_build import vm_packer,expected_elf
            import struct
            vm_packer()
            cls.source_build.mkdir()
            images=[]
            for name in ('source_build_policy','source_build_packer'):
                image,_=compile_stage(cls.source_build,name,second,
                    (ROOT/'examples/hia_bootstrap'/(name+'.hepta')).read_bytes())
                images.append(image)
            policy,packer=images
            parts=(policy.read_bytes(),second.read_bytes(),packer.read_bytes())
            packet=struct.pack('<4Q',PACK_MAGIC,*map(len,parts))+b''.join(parts)
            receipt,raw=invoke(cls.source_build,'bootstrap-pack',packer,packet)
            assert receipt['status']=='returned' and type(receipt['core_u32']) is int
            code=raw[:receipt['core_u32']]
            assert code==expected_elf(parts)
            cls.source_builder=cls.source_build/'hia-source-build'
            cls.source_builder.write_bytes(code);cls.source_builder.chmod(0o500)
        prefix=CHILD.split('from hepta.cli import')[0]
        from tests.hia_native_resource_bindings import observer_source
        cls.child='import sys\nsys.path.insert(0,sys.argv[1])\n'+prefix+'\nBUNDLED_SOURCE_BINDINGS='+repr(BUNDLED_SOURCE_BINDINGS)+'\n'+observer_source()+'''
from pathlib import Path
from hepta import hia_agent_store as store
from hepta.hia_agent_identity_native import SOURCE
assert Path(sys.argv[1]) in SOURCE.parents,SOURCE
assert not any('agent-identity-install-development' in p for p in sys.path)
def absent(*a,**kw):raise AssertionError('foreign scalar identity predicate')
store._reference_uint64=absent;store._reference_digest=absent
assert store.uint64('18446744073709551615','epoch')==18446744073709551615
assert store.canonical_digest('a'*64)
from hepta.hia_agent_contract import installation_manifest
from hepta.hia_agent_worker import main
if sys.argv[2]=='identity':print(__import__('json').dumps(installation_manifest()))
elif sys.argv[2]=='printing':
    from hepta.hia_agent_binary64_format_native import SOURCE as PRINT_SOURCE
    assert Path(sys.argv[1]) in PRINT_SOURCE.parents,PRINT_SOURCE
    import json
    json.JSONEncoder.iterencode=absent
    sys.stdout.buffer.write(store.wire({'zero':-0.0,'ratio':1.25,'tiny':5e-324,'large':1e16,'text':'中'}))
elif sys.argv[2] in ('publication','artifact-store'):
    import importlib.abc,os,inspect
    class NoBuildTools(importlib.abc.MetaPathFinder):
        def find_spec(self,fullname,path=None,target=None):
            if fullname=='tools' or fullname.startswith('tools.'):
                raise AssertionError('installed runtime tried to import checkout build tools')
    sys.meta_path.insert(0,NoBuildTools())
    manifest=sys.argv[3];case=Path(sys.argv[4]);payload=b'installed\\x00native\\xff'
    if sys.argv[2]=='publication':
        from hepta import artifact_publication as publication
        os.environ['HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST']=manifest
        publication._read_exact=absent;publication.sha256=absent
        stage=case/'stage';dest=case/'published'
        receipt=publication.publish_verified(stage,dest,payload)
        assert publication.verify_published(stage,dest,payload)==receipt
        assert stage.stat().st_ino==dest.stat().st_ino
        assert publication.withdraw_own_link(stage,dest) and not dest.exists()
        print(json.dumps(receipt,sort_keys=True))
    else:
        os.environ['HEPTA_HIA_AGENT_ARTIFACT_STORE_MANIFEST']=manifest
        original_hash=store.sha256;original_read=store.stable_read
        def guard_hash(data):
            if inspect.currentframe().f_back.f_code.co_name in ('put','get'):absent()
            return original_hash(data)
        def guard_read(*args,**kwargs):
            if inspect.currentframe().f_back.f_code.co_name in ('put','get'):absent()
            return original_read(*args,**kwargs)
        store.sha256=guard_hash;store.stable_read=guard_read
        state=store.AgentStore(case/'state')
        try:
            ref=state.put(payload,'input',{'installed':True})
            assert state.get(ref)==(payload,{'installed':True})
            assert state.put(payload,'input',{'installed':True})==ref
        finally:state.close()
        state=store.AgentStore(case/'state')
        try:assert state.get(ref)==(payload,{'installed':True})
        finally:state.close()
        print(json.dumps(ref,sort_keys=True))
    assert not any(n=='tools' or n.startswith('tools.') for n in sys.modules)
elif sys.argv[2]=='data':
    from hepta.hia_agent_data_json_native import SOURCE as DATA_SOURCE
    assert Path(sys.argv[1]) in DATA_SOURCE.parents,DATA_SOURCE
    import json
    json.loads=absent;store.re.compile=absent;store.preflight_hia_json=absent
    store.float=absent
    from hepta.hia_agent_binary64_native import SOURCE as FLOAT_SOURCE
    assert Path(sys.argv[1]) in FLOAT_SOURCE.parents,FLOAT_SOURCE
    print(json.dumps(store.decode_data(sys.stdin.buffer.read()),ensure_ascii=False,sort_keys=True))
elif sys.argv[2] in ('source-build','nominal-json'):
    import importlib.abc,struct,subprocess
    class NoBuildTools(importlib.abc.MetaPathFinder):
        def find_spec(self,fullname,path=None,target=None):
            if fullname=='tools' or fullname.startswith('tools.'):
                raise AssertionError('installed runtime tried to import checkout build tools')
    sys.meta_path.insert(0,NoBuildTools())
    if sys.argv[2]=='nominal-json':
        from hepta.hia_nominal_json_native import SOURCE,installed_nominal_json
        assert SOURCE==Path(sys.argv[1])/'hepta/_data/examples/hia_bootstrap/nominal_json.hepta'
        image=installed_nominal_json(sys.argv[3])
        import json
        from hepta import hia_instruction_policy_native as old_transport
        old_transport.transport=absent
        json.loads=absent;json.load=absent;json.dumps=absent;json.JSONDecoder.raw_decode=absent
        packet=image.constructor_packet(sys.stdin.buffer.read(),integer_digit_limit=4300)
        sys.stdout.buffer.write(packet)
    else:
        from hepta.hia_agent_contract import SOURCE_BUILD_FILES
        from hepta.artifact_publication_native import _installed_source_custody
        from hepta.hia_json_preflight_native import _source_resource_path
        _,source_pins=_installed_source_custody(Path(sys.argv[1]))
        from hashlib import sha256
        entries=[]
        for name in SOURCE_BUILD_FILES:
            source=_source_resource_path(name)
            assert source==Path(sys.argv[1])/'hepta/_data'/name
            assert source.suffix=='.hepta'
            raw=source.read_bytes();label=source.name.encode('ascii')
            assert sha256(raw).hexdigest()==source_pins[name]
            entries.append(struct.pack('<3Q',len(label),0o400,len(raw))+label+raw)
        wire=struct.pack('<3Q',int.from_bytes(b'HIAREL01','little'),len(entries),0)+b''.join(entries)
        executable=Path(sys.argv[3]);before=executable.read_bytes()
        built=subprocess.run([str(executable),'build'],input=wire,capture_output=True,env={'PATH':''},timeout=20)
        assert built.returncode==0 and not built.stderr,(built.returncode,built.stderr)
        packed=subprocess.run([str(executable),'pack'],input=built.stdout,capture_output=True,env={'PATH':''},timeout=20)
        assert packed.returncode==0 and not packed.stderr,(packed.returncode,packed.stderr)
        assert packed.stdout==before and executable.read_bytes()==before
        _installed_source_custody(Path(sys.argv[1]))
        sys.stdout.buffer.write(packed.stdout)
    assert not any(n=='tools' or n.startswith('tools.') for n in sys.modules)
elif sys.argv[2]=='source-bindings':
    bindings=observe_native_source_bindings(
        Path(sys.argv[1])/'hepta/_data',BUNDLED_SOURCE_BINDINGS)
    observed={}
    for resource,source in bindings.items():
        assert Path(sys.argv[1]) in source.parents,source
        assert source.is_file(),source
        observed[resource]=str(source.relative_to(Path(sys.argv[1])/'hepta/_data'))
    print(__import__('json').dumps(observed,sort_keys=True))
elif sys.argv[2] in ('native-Core','native-Core-whole'):
    import os
    from hepta import hia_program as Core
    from hepta.hia_program_tools import decode_json
    os.environ['HEPTA_HIA_PROGRAM_SHAPE_MANIFEST']=sys.argv[3]
    os.environ['HEPTA_HIA_INSTRUCTION_POLICY_MANIFEST']=sys.argv[4]
    Core._reference_primitive_structure=absent;Core._reference_function_shape=absent
    Core.opcode_spec=absent;Core.check_instruction=absent
    if sys.argv[2]=='native-Core-whole':
        os.environ['HEPTA_HIA_CORE_ADMISSION_MANIFEST']=sys.argv[5]
        Core._verify_function=absent
    checked=Core.verify_program(decode_json(sys.stdin.buffer.read()))
    print(__import__('json').dumps(Core.execute_program(checked,'answer',[])))
elif sys.argv[2]=='slice':
    from hepta import hia_edit_query as editing
    from hepta.hia_agent_slice_native import SOURCE as SLICE_SOURCE
    assert Path(sys.argv[1]) in SLICE_SOURCE.parents,SLICE_SOURCE
    editing._reference_edit_slice=absent;editing._cfg_downstream_slice=absent
    doc=__import__('json').loads(sys.stdin.buffer.read())
    print(__import__('json').dumps(editing.prepare_edit(doc,function='calculate',block='entry',output='y',fields=['op'])))
else:
    # Direct installed-helper controls above keep their explicit selectors.
    # Worker entry receives only the administrator-pinned CLI bundle.
    import os
    for key in tuple(os.environ):
        if key.startswith('HEPTA_HIA_') and key.endswith('_MANIFEST'):
            del os.environ[key]
    result=main(['--state-root',sys.argv[2],'--request-json-stdin',*sys.argv[3:]])
    assert not blocked.intersection(sys.modules)
    raise SystemExit(result)
assert not blocked.intersection(sys.modules)
'''
        cls.identity=json.loads(cls.invoke('identity',b'').stdout)
        cls.request=dict(schema='hia-agent-worker-request-v1',tool='hia_describe',arguments={'section':'language'},profile_sha256='a'*64,catalog_sha256=cls.identity['catalog_sha256'])
        cls.request['request_sha256']=sha256(wire(cls.request)).hexdigest()

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    @classmethod
    def invoke(cls,state,request,extra=(),timeout=15):
        if str(state) not in ('identity','printing','publication','artifact-store','data',
                              'source-build','nominal-json','source-bindings',
                              'native-Core','native-Core-whole','slice'):
            extra=(*cls.helper_flags,*extra)
        return subprocess.run([sys.executable,'-I','-S','-B','-c',cls.child,str(cls.installed),str(state),*extra],input=request,capture_output=True,timeout=timeout,cwd=cls.folder,
            env={'PATH':'','LANG':'C','LC_ALL':'C','HEPTA_HIA_AGENT_IDENTITY_MANIFEST':str(cls.manifest),'HEPTA_HIA_AGENT_SLICE_MANIFEST':str(cls.slice_manifest),
                 'HEPTA_HIA_AGENT_DATA_JSON_MANIFEST':str(cls.data_manifest),
                 'HEPTA_HIA_AGENT_BINARY64_MANIFEST':str(cls.float_manifest),
                 'HEPTA_HIA_AGENT_BINARY64_FORMAT_MANIFEST':str(cls.print_manifest)})

    def publication_case(self,label):
        case=self.folder/label;case.mkdir()
        (case/'stage').write_bytes(b'installed\x00native\xff')
        return case

    def test_installed_source_builder_uses_exact_wheel_inputs_for_native_build_and_pack(self):
        before=self.source_builder.read_bytes()
        result=self.invoke('source-build',b'',(str(self.source_builder),),timeout=60)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stderr,b'')
        self.assertEqual(result.stdout,before)
        self.assertEqual(self.source_builder.read_bytes(),before)

    def test_installed_source_builder_refuses_missing_or_changed_package_inputs(self):
        for name in SOURCE_BUILD_FILES:
            source=self.installed/'hepta/_data'/name
            original=source.read_bytes()
            held=source.with_suffix('.held')
            for action in ('missing','changed'):
                with self.subTest(source=name,action=action):
                    if action=='missing':source.rename(held)
                    else:source.write_bytes(original+b'\n')
                    try:
                        result=self.invoke('source-build',b'',(str(self.source_builder),))
                        self.assertNotEqual(result.returncode,0)
                        self.assertEqual(result.stdout,b'')
                    finally:
                        if action=='missing':held.rename(source)
                        else:source.write_bytes(original)

    def test_installed_nominal_packet_has_no_host_payload_parser_or_missing_source_fallback(self):
        from hepta.hia_instruction_policy_native import transport
        raw=b'{"z":[null,true,-0,18446744073709551616],"a":"\\ud83d\\ude00"}'
        expected=transport([json.loads(raw),False])
        result=self.invoke('nominal-json',raw,(str(self.nominal_manifest),))
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stderr,b'')
        self.assertEqual(result.stdout,expected)
        source=self.installed/'hepta/_data/examples/hia_bootstrap/nominal_json.hepta'
        original=source.read_bytes();held=source.with_suffix('.held')
        for action in ('missing','changed'):
            with self.subTest(action=action):
                if action=='missing':source.rename(held)
                else:source.write_bytes(original+b'\n')
                try:
                    refused=self.invoke('nominal-json',raw,(str(self.nominal_manifest),))
                    self.assertNotEqual(refused.returncode,0)
                    self.assertEqual(refused.stdout,b'')
                finally:
                    if action=='missing':held.rename(source)
                    else:source.write_bytes(original)

    def test_actual_installed_native_publication_and_store_without_tools_or_host_payload_fallback(self):
        for mode in ('publication','artifact-store'):
            case=self.publication_case('installed-'+mode)
            result=self.invoke(mode,b'',(str(self.publication/'build.json'),str(case)))
            self.assertEqual(result.returncode,0,result.stderr)
            value=json.loads(result.stdout)
            self.assertEqual(value['sha256'],sha256(b'installed\x00native\xff').hexdigest())
            self.assertFalse((case/'published').exists())

    def test_installed_publication_missing_build_assets_refuse_before_filesystem_effects(self):
        for index,name in enumerate(PUBLICATION_BUILD_FILES):
            source=self.installed/'hepta/_data'/name;held=source.with_suffix(source.suffix+'.held')
            source.rename(held)
            try:
                case=self.publication_case('missing-publication-input-'+str(index))
                result=self.invoke('publication',b'',(str(self.publication/'build.json'),str(case)))
                self.assertNotEqual(result.returncode,0);self.assertEqual(result.stdout,b'')
                self.assertFalse((case/'published').exists())
                self.assertEqual((case/'stage').read_bytes(),b'installed\x00native\xff')
            finally:held.rename(source)

    def test_installed_publication_rejects_tampered_package_contract_code_and_inventory(self):
        manifest=self.publication/'build.json';original_manifest=manifest.read_bytes()
        targets=[self.installed/'hepta/artifact_publication_native.py',
                 self.installed/'hepta/_data/docs/HIA_SELFHOST_CORE_SUPPORT.json',
                 self.publication/'hia-artifact']
        for index,target in enumerate(targets):
            original=target.read_bytes();target.write_bytes(original+b'\n')
            try:
                case=self.publication_case('tampered-publication-'+str(index))
                result=self.invoke('publication',b'',(str(manifest),str(case)))
                self.assertNotEqual(result.returncode,0);self.assertEqual(result.stdout,b'')
                self.assertFalse((case/'published').exists())
            finally:target.write_bytes(original)
        extra=self.installed/'hepta/unexpected_installed_module.py';extra.write_text('# unbound production module\n')
        try:
            case=self.publication_case('extra-publication-module')
            result=self.invoke('publication',b'',(str(manifest),str(case)))
            self.assertNotEqual(result.returncode,0);self.assertEqual(result.stdout,b'')
            self.assertFalse((case/'published').exists())
        finally:extra.unlink()
        record=json.loads(original_manifest);record['source_sha256']['tools/hia_artifact_publication_syscalls.S']='0'*64
        manifest.write_text(json.dumps(record))
        try:
            case=self.publication_case('mismatched-publication-source')
            result=self.invoke('publication',b'',(str(manifest),str(case)))
            self.assertNotEqual(result.returncode,0);self.assertEqual(result.stdout,b'')
            self.assertFalse((case/'published').exists())
        finally:manifest.write_bytes(original_manifest)

    def test_installed_binary64_printing_has_no_host_printer_or_checkout_fallback(self):
        result=self.invoke('printing',b'')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,'{"large":1e+16,"ratio":1.25,"text":"中","tiny":5e-324,"zero":-0.0}'.encode())
        source=self.installed/'hepta/_data/examples/hia_bootstrap/agent_binary64_format.hepta'
        held=source.with_suffix('.held');source.rename(held)
        try:
            result=self.invoke('printing',b'')
            self.assertNotEqual(result.returncode,0);self.assertEqual(result.stdout,b'')
        finally:held.rename(source)

    def test_all_native_Source_bindings_are_actual_installed_package_bytes(self):
        result=self.invoke('source-bindings',b'')
        self.assertEqual(result.returncode,0,result.stderr)
        observed=json.loads(result.stdout)
        self.assertEqual(set(observed.values()),set(NATIVE_SOURCE_FILES))
        self.assertEqual(len(observed),len(NATIVE_SOURCE_FILES))
        for name in observed.values():
            self.assertEqual((self.installed/'hepta/_data'/name).read_bytes(),(ROOT/name).read_bytes())

    def test_actual_installed_native_Core_policies_preserve_body_guards_and_missing_source_refusal(self):
        from tests.test_hia_program import b,c,f,m,ret
        doc=m(f('answer',[],['u32'],[],[b('entry',[],[c('v','u32',42)],ret('v'))]))
        doc['schema']='hepta.hia.program.v8'
        manifests=tuple(str(self.core_manifests[key]) for key in ('program_shape','instruction_policy'))
        result=self.invoke('native-Core',wire(doc),manifests)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)['result'],42)
        # Existing body type obligations remain mandatory after native shape.
        doc['functions'][0]['blocks'][0]['ops'][0]['out'][0]['type']='u64'
        refused=self.invoke('native-Core',wire(doc),manifests)
        self.assertNotEqual(refused.returncode,0)
        self.assertEqual(refused.stdout,b'')
        self.assertIn(b'E_HIA_TYPE',refused.stderr)
        doc['functions'][0]['blocks'][0]['ops'][0]['out'][0]['type']='u32'
        resource=self.installed/'hepta/_data/examples/hia_bootstrap/program_shape.hepta'
        held=resource.with_suffix('.held');resource.rename(held)
        try:
            refused=self.invoke('native-Core',wire(doc),manifests)
            self.assertNotEqual(refused.returncode,0)
            self.assertEqual(refused.stdout,b'')
        finally:held.rename(resource)

    def test_actual_installed_whole_native_Core_preserves_body_guards_and_missing_source_refusal(self):
        from tests.test_hia_program import b,c,f,m,ret
        doc=m(f('answer',[],['u32'],[],[b('entry',[],[c('v','u32',42)],ret('v'))]))
        doc['schema']='hepta.hia.program.v8'
        manifests=tuple(str(self.core_manifests[key]) for key in ('program_shape','instruction_policy','core_admission'))
        result=self.invoke('native-Core-whole',wire(doc),manifests)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)['result'],42)
        # Existing body type obligations remain mandatory inside the selected native whole-body kernel.
        doc['functions'][0]['blocks'][0]['ops'][0]['out'][0]['type']='u64'
        refused=self.invoke('native-Core-whole',wire(doc),manifests)
        self.assertNotEqual(refused.returncode,0)
        self.assertEqual(refused.stdout,b'')
        self.assertIn(b'E_HIA_TYPE',refused.stderr)
        doc['functions'][0]['blocks'][0]['ops'][0]['out'][0]['type']='u32'
        resource=self.installed/'hepta/_data/examples/hia_bootstrap/core_admission.hepta'
        held=resource.with_suffix('.held');resource.rename(held)
        try:
            refused=self.invoke('native-Core-whole',wire(doc),manifests)
            self.assertNotEqual(refused.returncode,0)
            self.assertEqual(refused.stdout,b'')
        finally:held.rename(resource)

    def test_installed_binary64_source_has_no_decimal_converter_or_checkout_fallback(self):
        source=self.installed/'hepta/_data/examples/hia_bootstrap/agent_binary64.hepta'
        held=source.with_suffix('.held');source.rename(held)
        try:
            result=self.invoke('data',b'1.25e-3')
            self.assertNotEqual(result.returncode,0)
            self.assertEqual(result.stdout,b'')
        finally:held.rename(source)

    def test_installed_data_decoder_has_no_payload_parser_or_source_fallback(self):
        wire=b'{"ratio":1.25e-3,"negative_zero":-0.0,"n":18446744073709551616}'
        result=self.invoke('data',wire)
        self.assertEqual(result.returncode,0,result.stderr)
        value=json.loads(result.stdout)
        self.assertEqual(value['ratio'],0.00125)
        self.assertEqual(value['negative_zero'].hex(),'-0x0.0p+0')
        self.assertEqual(value['n'],18446744073709551616)
        source=self.installed/'hepta/_data/examples/hia_bootstrap/agent_data_json.hepta'
        held=source.with_suffix('.held');source.rename(held)
        try:
            rejected=self.invoke('data',wire)
            self.assertNotEqual(rejected.returncode,0)
        finally:held.rename(source)

    def test_wheel_resources_are_exact_and_worker_identity_matches_source(self):
        from hepta.hia_default_native import CORE_ELF_OWNERS, CORE_PROOF_OWNERS, CORE_WIRE_OWNER

        full = 'native/default/full_cost/'
        cli = 'native/default/cli/'
        native = {full + name for name in ('bundle.json', 'proof-bundle.json', 'manifest.json',
                                             'full-cost.image.bin', 'hia-safe-core-bind', 'provenance.json',
                                             'cold-report.json', 'component-build.json')}
        native.add(cli + 'manifest.json')
        for _, role in (*CORE_ELF_OWNERS, *CORE_PROOF_OWNERS, CORE_WIRE_OWNER):
            native.update((full + role + '/manifest.json', full + role + '/' + role + '.image.bin'))
        for role, image in [('control', 'cli-control'), ('format', 'cli-format'), ('discovery', 'cli-discovery-json')]:
            native.update((cli + role + '/manifest.json', cli + role + '/' + image + '.image.bin'))
        with zipfile.ZipFile(self.wheel) as z:
            from tests.hia_distribution_fixture import derived_python_pin
            derived_python_pin(z)
            if 'hepta/_data/' + full + 'integer-bundle.json' in z.namelist():
                native.update((full + 'integer-bundle.json', full + 'scalar-reference/manifest.json',
                               full + 'scalar-reference/scalar-reference.image.bin'))
            if 'hepta/_data/' + full + 'ledger-bundle.json' in z.namelist():
                native.update((full + 'ledger-bundle.json', full + 'execution-ledger/manifest.json',
                               full + 'execution-ledger/execution-ledger.image.bin'))
            if 'hepta/_data/' + full + 'reference-graph-bundle.json' in z.namelist():
                native.update((full + 'reference-graph-bundle.json', full + 'hia-owned-reference-wire',
                               full + 'evaluate-reference-wire/manifest.json',
                               full + 'evaluate-reference-wire/evaluate-reference-wire.image.bin'))
            if 'hepta/_data/' + full + 'core-admission-bundle.json' in z.namelist():
                native.update((full + 'core-admission-bundle.json', full + 'core-admission/manifest.json',
                               full + 'core-admission/core-admission.image.bin'))
            provenance = json.loads(z.read('hepta/_data/' + full + 'provenance.json'))
            if 'derived_pin_resource' in provenance:
                self.assertEqual(provenance['derived_pin_resource'], 'hepta/_data/' + full + 'pin.json')
                native.add(full + 'pin.json')
            bundled={name.removeprefix('hepta/_data/') for name in z.namelist()
                     if name.startswith('hepta/_data/') and not name.endswith('/')}
            from tests.hia_installed_resource_history import assembly_identity, ndu_identity
            from tools.hia_borrowed_u64_ndu import current_package_inventory as reviewed_inventory
            baseline=native|set(RESOURCES)|set(EXECUTABLE_CAPTURE_RESOURCES)|set(VM_INTEGER_DIVREM_RESOURCES)|set(VM_INTEGER_ARITHMETIC_RESOURCES)|set(VM_INTEGER_SCALAR_RESOURCES)
            more_sources,more_images,expected=reviewed_inventory(ROOT,baseline)
            self.assertEqual(len(baseline),408)
            self.assertEqual(len(expected),495)
            self.assertEqual(bundled,expected)
            assembly_identity(z,ROOT)
            ndu_identity(z,self.installed,ROOT)
            native.update(more_images)
            for name in (*RESOURCES,*EXECUTABLE_CAPTURE_RESOURCES,*VM_INTEGER_DIVREM_RESOURCES,*VM_INTEGER_ARITHMETIC_RESOURCES,*VM_INTEGER_SCALAR_RESOURCES,*more_sources):
                self.assertEqual(z.read('hepta/_data/'+name),(ROOT/name).read_bytes())
                self.assertEqual((self.installed/'hepta/_data'/name).read_bytes(),(ROOT/name).read_bytes())
            for name in native:
                raw = z.read('hepta/_data/' + name)
                self.assertEqual((self.installed / 'hepta/_data' / name).read_bytes(), raw)
                if name.endswith('/manifest.json'):
                    recorded = json.loads(raw)
                    if 'image_path' in recorded:
                        member = str(Path(name).parent / recorded['image_path'])
                        self.assertIn(member, native)
                        self.assertEqual(sha256(z.read('hepta/_data/' + member)).hexdigest(),
                                         recorded['image_sha256'])
            for name in SDIST_SUPPORT_FILES:
                if name in WHEEL_PACKAGE_FILES:
                    self.assertEqual(z.read(name),(ROOT/name).read_bytes())
                    self.assertEqual((self.installed/name).read_bytes(),(ROOT/name).read_bytes())
                else:
                    self.assertNotIn(name,z.namelist())
                    self.assertFalse((self.installed/name).exists())
        self.assertEqual(self.identity,installation_manifest())

    def test_installed_default_vm_executes_integer_instructions_and_refuses_missing_image(self):
        from tests.hia_vm_integer_scalar_cases import operation_arguments, operation_program
        from hepta.hia_program import execute_program
        from hepta.hia_vm_integer_divrem_protocol import DEFAULT_INTEGER_OPERATIONS

        rows = []
        for operation in sorted(DEFAULT_INTEGER_OPERATIONS):
            program = operation_program(operation, 'i32')
            entry = program['functions'][0]['name']
            arguments = operation_arguments(operation, 17, 2)
            rows.append([operation, program, entry, arguments, execute_program(program, entry, arguments)])
        from tests.test_hia_program import b, f, i, m, ret
        from hepta.hia_scalar_reference_native import OPCODES

        values = {'i64': -9, 'u8': 7, 'bool': True, 'unit': None}
        def scalar(operation, types, result_type):
            names = ('a', 'b', 'c')[:len(types)]
            params = list(zip(names, types))
            cast = operation.startswith('cast.')
            instruction = i('int.cast' if cast else operation, names, [('result', result_type)],
                            **({'mode': operation.split('.')[1]} if cast else {}))
            program = m(f('calculate', params, [result_type], ['trap'],
                          [b('entry', params, [instruction], ret('result'))]))
            arguments = [values[typ] for typ in types]
            rows.append([operation, program, 'calculate', arguments,
                         execute_program(program, 'calculate', arguments)])

        for relation in ('eq', 'ne', 'lt', 'le', 'gt', 'ge'):
            scalar('compare.' + relation, ('i64', 'i64'), 'bool')
        scalar('bool.not', ('bool',), 'bool')
        for operator in ('and', 'or'):
            scalar('bool.' + operator, ('bool', 'bool'), 'bool')
        for mode in ('wrap', 'checked'):
            scalar('cast.' + mode, ('u8',), 'i64')
        for typ in ('bool', 'i64', 'unit'):
            scalar('select', ('bool', typ, typ), typ)
        self.assertEqual({row[0] for row in rows}, set(OPCODES))
        from tests.hia_distribution_fixture import VM_EXECUTION_ROUTES
        script = VM_EXECUTION_ROUTES + """import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from hepta.hia_program import execute_program
from hepta.hia_scalar_reference_native import NativeScalarReference
seen = []
original = NativeScalarReference.operation
def observed(image, operation, typ, values):
    assert image._default_package_binding
    seen.append(operation)
    return original(image, operation, typ, values)
NativeScalarReference.operation = observed
inputs = json.load(sys.stdin)
def collect(check_primitive):
    reports = []
    for operation, program, entry, arguments, expected in inputs:
        report = execute_program(program, entry, arguments)
        assert report == expected
        assert seen == ([operation] if check_primitive else []), seen
        seen.clear()
        reports.append(report)
    return reports
compare_vm_routes(collect)
"""
        environment = {name: value for name, value in os.environ.items()
                       if not name.startswith(('HEPTA_HIA_', 'PYTHON'))}
        command = [sys.executable, '-I', '-B', '-c', script, str(self.installed)]
        def probe():
            return subprocess.run(command, input=json.dumps(rows).encode(), cwd=self.folder,
                                  env=environment, capture_output=True, timeout=60)
        good = probe()
        self.assertEqual((good.returncode, good.stdout, good.stderr), (0, b'', b''))
        directory = self.installed / 'hepta/_data/native/default/full_cost'
        for member in ('integer-bundle.json', 'scalar-reference/manifest.json',
                       'scalar-reference/scalar-reference.image.bin'):
            path = directory / member
            held = path.with_suffix('.held')
            path.rename(held)
            try:
                with self.subTest(member=member):
                    refused = probe()
                    self.assertNotEqual(refused.returncode, 0)
                    self.assertIn(b'FileNotFoundError', refused.stderr)
            finally:
                held.rename(path)

    def test_installed_final_image_is_independently_proved_and_actually_loaded(self):
        """One wheel supplies producer, checker and loader across fresh processes."""
        import importlib.util
        from tests.test_hia_program import arithmetic
        solver = importlib.util.find_spec('z3')
        self.assertIsNotNone(solver, 'the pinned verification dependency must be installed')
        directory = self.folder / 'installed-final-image'
        directory.mkdir()
        dependencies = directory / 'dependencies'
        shutil.copytree(Path(solver.origin).parent, dependencies / 'z3',
                        ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        linker = shutil.which('ld')
        self.assertIsNotNone(linker, 'the direct GNU linker must be available')
        document = wire(arithmetic('int.add.wrap', 'u32'))
        observations = {}
        for mode in ('produce', 'consume', 'changed-final', 'changed-live'):
            result = subprocess.run([sys.executable, '-I', '-S', '-B', '-c',
                INSTALLED_PROOF_CHILD, str(self.installed), str(dependencies), mode,
                str(directory), str(Path(linker).resolve())], input=document,
                cwd=directory, env={'PATH': '', 'LANG': 'C', 'LC_ALL': 'C'},
                capture_output=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(result.stderr, b'')
            observations[mode] = json.loads(result.stdout)
        produced, consumed = observations['produce'], observations['consume']
        self.assertEqual(produced['installation'], self.identity)
        self.assertEqual(consumed['installation'], self.identity)
        self.assertEqual(produced['build']['artifact_sha256'],
                         consumed['proof']['subject']['final_image_sha256'])
        self.assertEqual(produced['build']['object_sha256'],
                         consumed['proof']['subject']['object_sha256'])
        self.assertEqual(consumed['native_cases'], 64)
        self.assertEqual(observations['changed-final'], {'changed_final_rejected': True})
        for mode in ('consume', 'changed-live'):
            actual = observations[mode]
            self.assertEqual(actual['installation'], self.identity)
            self.assertEqual(actual['proof']['subject'], consumed['proof']['subject'])
            self.assertEqual(actual['native_cases'], 64)
            self.assertIs(actual['changed_live_rejected'], mode == 'changed-live')
            self.assertEqual(len(actual['loaded_pages']), 2)
            before, after = actual['loaded_pages']
            self.assertEqual(before, after)
            self.assertEqual(before['image_binding'], actual['proof']['image_binding'])
            self.assertTrue(before['exact_sealed_file_bytes_observed'])
            self.assertTrue(before['exact_live_executable_bytes_observed'])
            self.assertFalse(before['serialized_evidence_is_authority'])
        (directory / 'observations.json').write_text(json.dumps(observations, sort_keys=True, indent=2) + '\n')


    def test_real_installed_native_worker_without_checkout_or_reference_predicates(self):
        state=self.folder/'valid';r=self.invoke(state,wire(self.request))
        self.assertEqual(r.returncode,0,r.stderr.decode(errors='replace'));self.assertEqual(r.stderr,b'')
        report=json.loads(r.stdout)
        self.assertEqual(report['native_helpers_sha256'],self.helpers_sha256)
        self.assertEqual(report['response']['status'],'completed');self.assertTrue(state.is_dir())

    def test_real_installed_edit_query_without_reference_graph_algorithms(self):
        from tests.test_hia_edit_query import fixture
        from hepta.hia_edit_query import prepare_edit
        doc=fixture();expected=prepare_edit(doc,function='calculate',block='entry',output='y',fields=['op'])
        result=self.invoke('slice',wire(doc))
        self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
        self.assertEqual(result.stderr,b'');self.assertEqual(json.loads(result.stdout),expected)

    def test_missing_slice_source_refuses_before_state_without_checkout_fallback(self):
        p=self.installed/'hepta/_data/examples/hia_bootstrap/agent_slice.hepta';hold=p.with_suffix('.held');p.rename(hold)
        try:
            state=self.folder/'missing-slice';result=self.invoke(state,wire(self.request))
            self.assertNotEqual(result.returncode,0);self.assertEqual(result.stdout,b'');self.assertFalse(state.exists())
        finally:hold.rename(p)

    def test_missing_native_source_fails_before_service_no_source_fallback(self):
        p=self.installed/'hepta/_data/examples/hia_bootstrap/agent_identity.hepta';hold=p.with_suffix('.held');p.rename(hold)
        try:
            state=self.folder/'missing';r=self.invoke(state,wire(self.request))
            self.assertNotEqual(r.returncode,0);self.assertEqual(r.stdout,b'');self.assertFalse(state.exists())
        finally:hold.rename(p)

    def test_tampered_native_source_fails_before_service(self):
        p=self.installed/'hepta/_data/examples/hia_bootstrap/agent_identity.hepta';raw=p.read_bytes();p.write_bytes(raw+b'\n')
        try:
            state=self.folder/'tampered';r=self.invoke(state,wire(self.request))
            self.assertNotEqual(r.returncode,0);self.assertEqual(r.stdout,b'');self.assertFalse(state.exists())
            self.assertIn(b'source identity mismatch',r.stderr)
        finally:p.write_bytes(raw)

    def test_tampered_discovery_doc_invalidates_worker_pin_before_state(self):
        p=self.installed/'hepta/_data/docs/HIA_PROGRAM.md';raw=p.read_bytes();p.write_bytes(raw+b'\n')
        try:
            state=self.folder/'stale';r=self.invoke(state,wire(self.request),('--expected-worker-sha256',self.identity['worker_sha256']))
            self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'');self.assertFalse(state.exists())
            self.assertIn(b'administrator source pin differs',r.stderr)
        finally:p.write_bytes(raw)

    def test_missing_entire_installed_resource_root_has_no_cwd_fallback(self):
        p=self.installed/'hepta/_data';hold=p.with_name('_data-held');p.rename(hold)
        try:
            state=self.folder/'no-data';r=self.invoke(state,wire(self.request))
            self.assertNotEqual(r.returncode,0);self.assertEqual(r.stdout,b'');self.assertFalse(state.exists())
        finally:hold.rename(p)
