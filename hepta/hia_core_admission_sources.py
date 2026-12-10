"""Source inventory shared by Core consumers and scalar proof provenance.

This is metadata, not an admission implementation. It includes the current
primitive/composite parser, selected native bridges, and custody methods used
on an existing binding. Independent producer and binding-construction entry
points have separate contracts. The import-closure control records those
boundaries explicitly; this list is not a package-wide source scan.
"""

# Original forty admission sources plus eight explicit typed-custody sources.
CORE_ADMISSION_SOURCE_FILES = (
    "hia_artifact_page_worker_bundle.py",
    "hia_capability_flow.py",
    "hia_capability_renaming_native.py",
    "hia_carrier_build_identity.py",
    "hia_carrier_policy_release.py",
    "hia_composite_constructor_errors.py",
    "hia_composite_constructor_native.py",
    "hia_composite_function_tokens.py",
    "hia_composite_functions_errors.py",
    "hia_composite_functions_native.py",
    "hia_composite_outer_native.py",
    "hia_composite_types_native.py",
    "hia_core_admission_native.py",
    "hia_core_admission_sources.py",
    "hia_core_companion_worker_bundle.py",
    "hia_core_diagnostic_protocol.py",
    "hia_current_carrier_worker_bundle.py",
    "hia_default_native.py",
    "hia_function_shape_native.py",
    "hia_instruction_policy_native.py",
    "hia_json_canonical_native.py",
    "hia_json_decode.py",
    "hia_json_decode_native.py",
    "hia_json_preflight.py",
    "hia_json_preflight_native.py",
    "hia_loaded_source.py",
    "hia_native_admission_io.py",
    "hia_native_carrier_worker_bundle.py",
    "hia_native_helpers.py",
    "hia_nominal_selection.py",
    "hia_opcodes.py",
    "hia_program.py",
    "hia_program_composite.py",
    "hia_program_shape_native.py",
    "hia_release_image_custody.py",
    "hia_schema.py",
    "hia_selected_input.py",
    "hia_sha256_native.py",
    "hia_sha256_stream_native.py",
    "hia_task_helpers_native.py",
    "hia_typed_current_worker_bundle.py",
    "hia_typed_native_coordinator.py",
    "hia_typed_native_product.py",
    "hia_typed_program_worker_bundle.py",
    "hia_typed_workspace_worker_bundle.py",
    "hia_worker_bundle.py",
    "hia_worker_scheduling_bundle.py",
    "hia_worker_store_profile.py",
)


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
