"""Test observations of the complete native-resource domain.

The original 494aa runtime bridges remain explicit. Current native recipes,
ABI descriptions, assembly and data are Worker identity inputs; they are not
invented Python SOURCE adapters. The same observer runs in a checkout and in
an isolated installed child, forwarding every production read and serializer.
"""
from __future__ import annotations

LEGACY_RUNTIME_RESOURCES = (
    "examples/hia_bootstrap/service_verification.hepta",
    "examples/hia_bootstrap/service_artifact.hepta",
    "examples/hia_bootstrap/machine_plan.hepta",
    "examples/hia_bootstrap/machine_encoding.hepta",
    "examples/hia_bootstrap/safe_core_x64_decode.hepta",
    "examples/hia_bootstrap/core_proof_wire.hepta",
    "examples/hia_bootstrap/safe_core_elf_inventory.hepta",
    "examples/hia_bootstrap/machine_state.hepta",
    "examples/hia_bootstrap/machine_instructions.hepta",
    "examples/hia_bootstrap/worker_report.hepta",
    "examples/hia_bootstrap/json_wire.hepta",
    "examples/hia_bootstrap/cli_control.hepta",
    "examples/hia_bootstrap/cli_format.hepta",
    "examples/hia_bootstrap/candidate_budget.hepta",
    "examples/hia_bootstrap/slot_ledger.hepta",
    "examples/hia_bootstrap/slot_operations.hepta",
    "examples/hia_bootstrap/nominal_json.hepta",
    "examples/hia_bootstrap/agent_journal.hepta",
    "examples/hia_bootstrap/execution_budget.hepta",
    "examples/hia_bootstrap/execution_ledger.hepta",
    "examples/hia_bootstrap/worker_request.hepta",
    "examples/hia_bootstrap/agent_identity.hepta",
    "examples/hia_bootstrap/elf_shared_linker.hepta",
    "examples/hia_bootstrap/elf_verified_linker.hepta",
    "examples/hia_bootstrap/evaluate_reference_wire.hepta",
    "examples/hia_bootstrap/scalar_reference.hepta",
    "examples/hia_bootstrap/owned_reference.hepta",
    "examples/hia_bootstrap/scalar_symbolic.hepta",
    "examples/hia_bootstrap/cnf.hepta",
    "examples/hia_bootstrap/agent_slice.hepta",
    "examples/hia_bootstrap/agent_read_page.hepta",
    "examples/hia_bootstrap/agent_read_request.hepta",
    "examples/hia_bootstrap/agent_store_transport.hepta",
    "examples/hia_bootstrap/agent_inspection.hepta",
    "examples/hia_bootstrap/worker_inspection_request.hepta",
    "examples/hia_bootstrap/agent_discovery.hepta",
    "examples/hia_bootstrap/agent_describe_answer.hepta",
    "examples/hia_bootstrap/agent_schema.hepta",
    "examples/hia_bootstrap/agent_payload_schema.hepta",
    "examples/hia_bootstrap/agent_plan_schema.hepta",
    "examples/hia_bootstrap/agent_response_schema.hepta",
    "examples/hia_bootstrap/agent_verify_response_schema.hepta",
    "examples/hia_bootstrap/agent_artifact_capture.hepta",
    "examples/hia_bootstrap/agent_data_json.hepta",
    "examples/hia_bootstrap/agent_binary64.hepta",
    "examples/hia_bootstrap/agent_snapshot_json.hepta",
    "examples/hia_bootstrap/agent_snapshot.hepta",
    "examples/hia_bootstrap/capability_renaming.hepta",
    "examples/hia_bootstrap/core_json_frontend.hepta",
    "examples/hia_bootstrap/core_module_graph.hepta",
    "examples/hia_bootstrap/core_workspace_facts.hepta",
    "examples/hia_bootstrap/core_workspace_json.hepta",
    "examples/hia_bootstrap/core_workspace_materialize.hepta",
    "examples/hia_bootstrap/function_shape.hepta",
    "examples/hia_bootstrap/instruction_policy.hepta",
    "examples/hia_bootstrap/json_canonical.hepta",
    "examples/hia_bootstrap/json_decode.hepta",
    "examples/hia_bootstrap/json_preflight.hepta",
    "examples/hia_bootstrap/program_shape.hepta",
    "examples/hia_bootstrap/sha256.hepta",
    "examples/hia_bootstrap/sha256_stream.hepta",
    "examples/hia_bootstrap/agent_binary64_format.hepta",
    "examples/hia_bootstrap/core_admission.hepta",
    "examples/hia_bootstrap/core_patch.hepta",
    "examples/hia_bootstrap/composite_types.hepta",
    "examples/hia_bootstrap/task_helpers.hepta",
    "examples/hia_bootstrap/composite_function_admit.hepta",
    "examples/hia_bootstrap/composite_function_records.hepta",
    "examples/hia_bootstrap/composite_function_advanced.hepta",
    "examples/hia_bootstrap/composite_function_terms.hepta",
    "examples/hia_bootstrap/composite_function_render.hepta",
    "examples/hia_bootstrap/composite_constructor_owner.hepta",
    "examples/hia_bootstrap/composite_constructor_render.hepta",
    "examples/hia_bootstrap/composite_outer_owner.hepta",
    "examples/hia_bootstrap/composite_outer_render.hepta",
    "examples/hia_bootstrap/retirement_state.hepta",
    "examples/hia_bootstrap/native_mapping.hepta",
    "examples/hia_bootstrap/publication_measurement.hepta",
    "examples/hia_bootstrap/scalar_profile.hepta",
    "examples/hia_bootstrap/generation_retention.hepta",
    "examples/hia_bootstrap/bounded_memory.hepta",
    "examples/hia_bootstrap/full_cost.hepta",
    "examples/hia_bootstrap/store_lifecycle.hepta",
    "examples/hia_bootstrap/service_context.hepta",
    "examples/hia_bootstrap/cost_ledger.hepta",
    "examples/hia_bootstrap/evaluation.hepta",
    "examples/hia_bootstrap/native_build_admission.hepta",
    "examples/hia_bootstrap/emission.hepta",
    "examples/hia_bootstrap/service_read.hepta",
    "examples/hia_bootstrap/store_artifact_profile.hepta",
    "examples/hia_bootstrap/store_transaction.hepta",
    "examples/hia_bootstrap/patch_impact.hepta",
    "examples/hia_bootstrap/static_budget.hepta",
    "examples/hia_bootstrap/cli_discovery_json.hepta",
    "examples/hia_bootstrap/service_slot.hepta",
    "examples/hia_bootstrap/service_inspection.hepta",
    "examples/hia_bootstrap/service_lease.hepta",
    "examples/hia_bootstrap/store_file_capture.hepta",
    "examples/hia_bootstrap/service_discovery.hepta",
    "examples/hia_bootstrap/service_bootstrap.hepta",
)

ADDED_RUNTIME_RESOURCES = (
    "examples/hia_bootstrap/agent_native_metadata.hepta",
    "examples/hia_bootstrap/agent_json_wire.hepta",
    "examples/hia_bootstrap/agent_query.hepta",
    "examples/hia_bootstrap/cli_inspect.hepta",
    "examples/hia_bootstrap/artifact_page.hepta",
    "examples/hia_bootstrap/bounded_read.hepta",
    "examples/hia_bootstrap/json_pretty.hepta",
    "examples/hia_bootstrap/service_bootstrap_word.hepta",
)

CUSTODY_NATIVE_RESOURCES = (
    "examples/hia_bootstrap/release_stage_worker_compat.hiastd",
    "examples/hia_bootstrap/carrier_cell_policy.hepta",
    "examples/hia_bootstrap/carrier_image_policy.hepta",
    "examples/hia_bootstrap/release_stage_carrier_policies.hiastd",
    "docs/HIA_NATIVE_NDU_EVALUATOR_BUILD.json",
    "docs/HIA_NATIVE_NDU_EVALUATOR_QUALIFICATION.json",
    "docs/HIA_NATIVE_NDU_EVALUATOR_RECIPE.json",
    "examples/hia_bootstrap/native_filter_packer.hepta",
    "examples/hia_bootstrap/ndu_evaluator.hepta",
    "examples/hia_bootstrap/ndu_evaluator_debug.hepta",
    "examples/hia_bootstrap/ndu_evaluator_number.hepta",
    "examples/hia_bootstrap/ndu_evaluator_packer.hepta",
    "examples/hia_bootstrap/ndu_evaluator_transport.hepta",
    "examples/hia_bootstrap/ndu_evaluator_unicode.hiadat",
    "examples/hia_bootstrap/release_stage_ndu_evaluator.hiastd",
    "examples/hia_bootstrap/source_ndu_evaluator.hepta",
    "tools/hia_ndu_evaluator_join.S",
    "tools/hia_ndu_evaluator_syscalls.S",
    "docs/HIA_WORKER_MANIFEST_COMPAT_V1_RECORDS.json",
    "docs/HIA_WORKER_MANIFEST_DEFAULT_RECORDS.json",
    "examples/hia_bootstrap/source_worker_continuation_pack_v2.hepta",
    "examples/hia_bootstrap/source_worker_install_bind_v1.hepta",
    "examples/hia_bootstrap/source_worker_manifest_compat_v1.hepta",
    "examples/hia_bootstrap/source_worker_manifest_default.hepta",
    "examples/hia_bootstrap/worker_install_v1_byte_wrapper.hiastd",
    "examples/hia_bootstrap/worker_install_v1_core_emitter.hiastd",
    "examples/hia_bootstrap/worker_install_v1_core_lowering.hiastd",
    "examples/hia_bootstrap/worker_install_v1_dag.hepta",
    "examples/hia_bootstrap/worker_install_v1_entry.hepta",
    "examples/hia_bootstrap/worker_install_v1_entry.hiastd",
    "examples/hia_bootstrap/worker_install_v1_entry_bind.hepta",
    "examples/hia_bootstrap/worker_install_v1_entry_packer.hepta",
    "examples/hia_bootstrap/worker_install_v1_evaluate_full.hiastd",
    "examples/hia_bootstrap/worker_install_v1_evaluate_intake.hiastd",
    "examples/hia_bootstrap/worker_install_v1_evaluate_replay.hiastd",
    "examples/hia_bootstrap/worker_install_v1_execution_observation.hiastd",
    "examples/hia_bootstrap/worker_install_v1_helpers.hiastd",
    "examples/hia_bootstrap/worker_install_v1_identity.hiastd",
    "examples/hia_bootstrap/worker_install_v1_machine_object.hiastd",
    "examples/hia_bootstrap/worker_install_v1_native.hiastd",
    "examples/hia_bootstrap/worker_install_v1_owner.hepta",
    "examples/hia_bootstrap/worker_install_v1_owner_packer.hepta",
    "examples/hia_bootstrap/worker_install_v1_profile.hiastd",
    "examples/hia_bootstrap/worker_install_v1_read.hiastd",
    "examples/hia_bootstrap/worker_install_v1_readonly.hiastd",
    "examples/hia_bootstrap/worker_install_v1_report.hiastd",
    "examples/hia_bootstrap/worker_install_v2_byte_wrapper.hiastd",
    "examples/hia_bootstrap/worker_install_v2_core_emitter.hiastd",
    "examples/hia_bootstrap/worker_install_v2_core_lowering.hiastd",
    "examples/hia_bootstrap/worker_install_v2_dag.hepta",
    "examples/hia_bootstrap/worker_install_v2_entry.hepta",
    "examples/hia_bootstrap/worker_install_v2_entry.hiastd",
    "examples/hia_bootstrap/worker_install_v2_entry_bind.hepta",
    "examples/hia_bootstrap/worker_install_v2_entry_packer.hepta",
    "examples/hia_bootstrap/worker_install_v2_evaluate_full.hiastd",
    "examples/hia_bootstrap/worker_install_v2_evaluate_intake.hiastd",
    "examples/hia_bootstrap/worker_install_v2_evaluate_replay.hiastd",
    "examples/hia_bootstrap/worker_install_v2_execution_observation.hiastd",
    "examples/hia_bootstrap/worker_install_v2_helpers.hiastd",
    "examples/hia_bootstrap/worker_install_v2_identity.hiastd",
    "examples/hia_bootstrap/worker_install_v2_machine_object.hiastd",
    "examples/hia_bootstrap/worker_install_v2_native.hiastd",
    "examples/hia_bootstrap/worker_install_v2_owner.hepta",
    "examples/hia_bootstrap/worker_install_v2_owner_packer.hepta",
    "examples/hia_bootstrap/worker_install_v2_profile.hiastd",
    "examples/hia_bootstrap/worker_install_v2_read.hiastd",
    "examples/hia_bootstrap/worker_install_v2_readonly.hiastd",
    "examples/hia_bootstrap/worker_install_v2_report.hiastd",
    "examples/hia_bootstrap/worker_manifest_compat_v1_tables.hiastd",
    "examples/hia_bootstrap/worker_manifest_default_tables.hiastd",
    "examples/hia_bootstrap/continuation_inprocess_packer_v2.hepta",
    "examples/hia_bootstrap/continuation_policy_v2.hepta",
    "examples/hia_bootstrap/core_lowering_v2_000.hepta",
    "examples/hia_bootstrap/core_lowering_v2_001.hepta",
    "examples/hia_bootstrap/core_lowering_v2_002.hepta",
    "examples/hia_bootstrap/core_lowering_v2_003.hepta",
    "examples/hia_bootstrap/core_lowering_v2_004.hepta",
    "examples/hia_bootstrap/core_lowering_v2_005.hepta",
    "examples/hia_bootstrap/core_lowering_v2_006.hepta",
    "examples/hia_bootstrap/core_lowering_v2_007.hepta",
    "examples/hia_bootstrap/core_lowering_v2_008.hepta",
    "examples/hia_bootstrap/core_lowering_v2_009.hepta",
    "examples/hia_bootstrap/core_lowering_v2_010.hepta",
    "examples/hia_bootstrap/core_lowering_v2_011.hepta",
    "examples/hia_bootstrap/core_lowering_v2_012.hepta",
    "examples/hia_bootstrap/core_lowering_v2_013.hepta",
    "examples/hia_bootstrap/core_lowering_v2_014.hepta",
    "examples/hia_bootstrap/core_lowering_v2_015.hepta",
    "examples/hia_bootstrap/core_lowering_v2_016.hepta",
    "examples/hia_bootstrap/core_lowering_v2_017.hepta",
    "examples/hia_bootstrap/core_lowering_v2_018.hepta",
    "examples/hia_bootstrap/core_lowering_v2_019.hepta",
    "examples/hia_bootstrap/core_lowering_v2_020.hepta",
    "examples/hia_bootstrap/core_lowering_v2_021.hepta",
    "examples/hia_bootstrap/core_lowering_v2_022.hepta",
    "examples/hia_bootstrap/core_lowering_v2_023.hepta",
    "examples/hia_bootstrap/core_lowering_v2_024.hepta",
    "examples/hia_bootstrap/core_lowering_v2_025.hepta",
    "examples/hia_bootstrap/core_lowering_v2_026.hepta",
    "examples/hia_bootstrap/core_lowering_v2_027.hepta",
    "examples/hia_bootstrap/core_lowering_v2_028.hepta",
    "examples/hia_bootstrap/core_lowering_v2_029.hepta",
    "examples/hia_bootstrap/core_lowering_v2_030.hepta",
    "examples/hia_bootstrap/core_lowering_v2_031.hepta",
    "examples/hia_bootstrap/core_lowering_v2_032.hepta",
    "examples/hia_bootstrap/core_lowering_v2_033.hepta",
    "examples/hia_bootstrap/core_lowering_v2_034.hepta",
    "examples/hia_bootstrap/core_lowering_v2_035.hepta",
    "examples/hia_bootstrap/core_lowering_v2_036.hepta",
    "examples/hia_bootstrap/core_lowering_v2_037.hepta",
    "examples/hia_bootstrap/core_lowering_v2_038.hepta",
    "examples/hia_bootstrap/core_lowering_v2_pool.hepta",
    "docs/HIA_CORE_CONTINUATION_ABI_V2.json",
    "docs/HIA_CORE_LOWERING_ABI_V2.json",
    "examples/hia_bootstrap/core_host_custody.hiadat",
    "examples/hia_bootstrap/source_core_host_custody.hepta",
    "examples/hia_bootstrap/core_companion_worker_manifest_tables.hiastd",
    "examples/hia_bootstrap/release_stage_core_companions.hiastd",
    "examples/hia_bootstrap/source_core_companion_manifest.hepta",
    "examples/hia_bootstrap/source_core_companion_stage.hepta",
    "examples/hia_bootstrap/source_core_companion_worker_manifest.hepta",
    "examples/hia_bootstrap/core_compare.hepta",
    "hepta/hia_core_compare_abi.json",
    "examples/hia_bootstrap/core_integer.hepta",
    "hepta/hia_core_integer_abi.json",
    "examples/hia_bootstrap/core_unpack.hepta",
    "hepta/hia_core_unpack_abi.json",
    "examples/hia_bootstrap/source_agent_helper_manifest.hepta",
    "examples/hia_bootstrap/source_agent_helper_stage.hepta",
    "examples/hia_bootstrap/release_stage_agent_helpers.hiastd",
    "examples/hia_bootstrap/source_helper_extension_stage.hepta",
    "examples/hia_bootstrap/release_stage_helper_extensions.hiastd",
    "examples/hia_bootstrap/source_worker_manifest_current.hepta",
    "examples/hia_bootstrap/worker_manifest_current_tables.hiastd",
    "hepta/hia_bounded_read_abi.json",
    "examples/hia_bootstrap/source_artifact_page_manifest.hepta",
    "examples/hia_bootstrap/artifact_page_manifest_tables.hiastd",
    "examples/hia_bootstrap/ndu_package_members.hepta",
)

EXPECTED_BUNDLED_SOURCE_BINDINGS = {
    'owned_reference':('hepta.hia_scalar_reference_native','owned'),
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


def observe_native_source_bindings(resource_root, bundled):
    from hashlib import sha256
    from importlib import import_module
    import json
    from pathlib import Path
    from hepta import hia_agent_contract as contract

    root = Path(resource_root).resolve(strict=True)
    runtime = (*LEGACY_RUNTIME_RESOURCES, *ADDED_RUNTIME_RESOURCES)
    declared = (*runtime, *CUSTODY_NATIVE_RESOURCES)
    assert len(LEGACY_RUNTIME_RESOURCES) == 100
    assert len(ADDED_RUNTIME_RESOURCES) == 8
    assert len(CUSTODY_NATIVE_RESOURCES) == 138
    assert len(declared) == len(set(declared)) == 246
    assert len(contract.NATIVE_SOURCE_FILES) == len(declared)
    assert set(contract.NATIVE_SOURCE_FILES) == set(declared)
    assert bundled == EXPECTED_BUNDLED_SOURCE_BINDINGS
    assert set(bundled) <= {Path(name).stem for name in runtime}

    direct = {}
    legacy_bootstrap = 'examples/hia_bootstrap/service_bootstrap.hepta'
    word_bootstrap = 'examples/hia_bootstrap/service_bootstrap_word.hepta'
    for resource in runtime:
        name = Path(resource).stem
        if resource == legacy_bootstrap:
            module = import_module('hepta.hia_service_bootstrap_native')
            protocol = import_module('hepta.hia_service_bootstrap_protocol')
            assert module.ORIGINAL_SOURCE_NAME == protocol.SOURCE_NAME == resource
            assert module.SOURCE_NAME == word_bootstrap
            assert module.SOURCE == root / word_bootstrap
            assert module.SOURCE.is_file(), module.SOURCE
            continue
        if resource == word_bootstrap:
            source = import_module('hepta.hia_service_bootstrap_native').SOURCE
        elif name in bundled:
            module_name, key = bundled[name]
            source = import_module(module_name).SOURCES[key]
        elif name == 'native_mapping':
            source = import_module('hepta.native_mapping_native').SOURCE
        else:
            source = import_module('hepta.hia_' + name + '_native').SOURCE
        assert source == root / resource, (resource, source)
        assert source.is_file(), source
        direct[resource] = source
    assert len(direct) == 107

    # Observe the actual Worker identity producer. Each hook forwards the
    # original operation and original return value. No resource, digest,
    # SOURCE attribute, serializer output or manifest is synthesized.
    original_resource = contract._agent_resource_path
    original_read = Path.read_bytes
    original_wire = contract.wire
    expected = {name: root / name for name in declared}
    by_path = {path: name for name, path in expected.items()}
    resolved, reads, frames = {}, {}, []

    def capture_resource(name):
        source = original_resource(name)
        if name in expected:
            assert source == expected[name], (name, source)
            assert source.is_file(), source
            assert name not in resolved, name
            resolved[name] = source
        return source

    def capture_read(path):
        raw = original_read(path)
        name = by_path.get(path)
        if name is not None:
            reads.setdefault(name, []).append(sha256(raw).hexdigest())
        return raw

    def capture_wire(entries):
        before = dict(entries)
        raw = original_wire(entries)
        assert entries == before
        assert type(raw) is bytes
        # Independently decode the actual serializer output; omitting an
        # entry from the wire must not pass merely because its hash agrees.
        def unique(pairs):
            result = {}
            for name, value in pairs:
                assert name not in result, name
                result[name] = value
            return result
        assert json.loads(raw, object_pairs_hook=unique) == before
        frames.append((before, raw))
        return raw

    contract._agent_resource_path = capture_resource
    Path.read_bytes = capture_read
    contract.wire = capture_wire
    try:
        manifest = contract.installation_manifest()
    finally:
        contract._agent_resource_path = original_resource
        Path.read_bytes = original_read
        contract.wire = original_wire

    assert len(frames) == 1, len(frames)
    entries, wire_raw = frames[0]
    assert set(resolved) == set(reads) == set(declared)
    assert manifest['worker_sha256'] == sha256(wire_raw).hexdigest()
    for resource in declared:
        source = resolved[resource]
        actual = sha256(original_read(source)).hexdigest()
        assert reads[resource] and set(reads[resource]) == {actual}, resource
        assert entries[resource] == actual, resource
        if resource in direct:
            assert source == direct[resource]
    # Full paths retain both .hepta and .hiastd Worker entry resources.
    assert len(resolved) == len(contract.NATIVE_SOURCE_FILES)
    return resolved


def observer_source():
    """Embed this exact observer in the isolated child without importing tests."""
    from inspect import getsource
    names = (
        'LEGACY_RUNTIME_RESOURCES', 'ADDED_RUNTIME_RESOURCES',
        'CUSTODY_NATIVE_RESOURCES', 'EXPECTED_BUNDLED_SOURCE_BINDINGS',
    )
    return ('\n'.join(name + ' = ' + repr(globals()[name]) for name in names)
            + '\n\n' + getsource(observe_native_source_bindings) + '\n')
