"""Shared source membership for cold identity and the current module selector.

The generated support contract is additionally pinned by the selector. It is
excluded here because a generated contract cannot contain its own digest.
"""

DIRECTORIES = ("hepta", "tools", "experiments/hia_compiler_modules_v4",
    "experiments/hia_compiler_modules_v5", "experiments/hia_compiler_modules_v5_workspace",
    "experiments/hia_compiler_modules_v5_install", "experiments/hia_compiler_modules_v5_worker",
    "experiments/hia_compiler_owners_modular",
    "experiments/hia_word64_consumers", "experiments/hia_compiler_modules_v9_worker",
    "experiments/hia_compiler_modules_v9_generations")

EXTRA = (
    "hepta/hia_binary64_gemm2x128_reference.hepta",
    "hepta/hia_binary64_r50_reference.hepta",
    "examples/hia_bootstrap/selfhost.hepta",
    "examples/hia_bootstrap/core_admission.hepta",
    "examples/hia_bootstrap/json_decode.hepta",
    "examples/hia_bootstrap/json_canonical.hepta",
    "examples/hia_bootstrap/core_json_frontend.hepta",
    "examples/hia_bootstrap/core_json_cli_packer.hepta",
    "examples/hia_bootstrap/core_module_graph.hepta",
    "examples/hia_bootstrap/bytesum.hepta",
    "experiments/hia_compiler_owners_modular/frontend_bool_ops.hepta",
    "experiments/hia_compiler_owners_modular/frontend_bool_ops.json",
    "experiments/hia_compiler_owners_modular/frontend_bool_word64_ops.hepta",
    "experiments/hia_compiler_owners_modular/frontend_bool_word64_ops.json",
    "experiments/hia_word64_consumers/word64_sources/object_precise_word64.hepta",
    "experiments/hia_word64_consumers/word64_sources/object_precise_word64.json",
    "experiments/hia_word64_consumers/word64_sources/object_recursive_bool_word64.hepta",
    "experiments/hia_word64_consumers/word64_sources/object_recursive_bool_word64.json",
    "experiments/hia_compiler_modules_v5/sources/compiler_module_v5_linker.hepta",
    "experiments/hia_compiler_modules_v5_install/bridge_packer.hepta",
    "experiments/hia_compiler_modules_v9_worker/README.md",
    "experiments/hia_compiler_modules_v9_generations/README.md",
    "tests/test_hia_module_compiler_v9_generations.py",
    "tests/test_hia_module_compiler_v9_generation_installation.py",
    "tests/test_hia_module_mcp_generational.py",
    "tests/test_hia_module_mcp_catalog.py",
    "tests/hia_borrowed_cfg_owned_adapter.py",
    "tests/test_hia_module_compiler_v9_producer.py",
    "tests/test_hia_module_compiler_v9_core_producer.py",
    "tests/test_hia_module_compiler_v9_generation_core.py",
    "docs/HIA_M3_NATIVE_CORE_COMPOSITION.md",
    "tests/test_hia_module_compiler_v9_generation_json.py",
    "tests/test_hia_agent_runner_storage.py",
    "docs/HIA_M3_NATIVE_JSON_CORE_COMPOSITION.md",
    "tests/test_hia_current_module_build.py",
    "docs/HIA_CURRENT_MODULE_BUILD.md",
)


# One source declaration drives worker choices, dispatch and producer identity.
# These immutable rows do not import producers, read installations or run probes.
CURRENT_MODULE_BUILD_BACKEND = "current-module"
LEGACY_MODULE_WORKER_PROFILE = "module-built-classic-object-development-v1"
MODULE_CORE_SCHEMAS = ("hepta.hia.program.v8", "hepta.hia.program.v9")
MODULE_TARGET = "x86_64-unknown-linux-gnu"
_MODULE_PROFILE_FIELDS = (
    "key", "profile", "producer_module", "producer_class", "scope_function",
    "worker_dispatch", "native_core_admission", "native_json_intake",
)
_MODULE_PROFILE_ROWS = (
    ("classic-v9", "module-built-classic-v9-object-development-v1",
     "hia_module_compiler_v9_producer", "ModuleV9Producer", "module_compiler_v9_scope",
     "ordinary", False, False),
    ("classic-v9-native-core", "module-built-classic-v9-native-core-object-development-v1",
     "hia_module_compiler_v9_core_producer", "ModuleV9CoreProducer", "module_compiler_v9_core_scope",
     "paired-native-core", True, False),
    ("classic-v9-generational", "module-built-classic-v9-generational-object-development-v1",
     "hia_module_compiler_v9_generation_producer", "ModuleV9GenerationProducer",
     "module_compiler_v9_generation_scope", "ordinary", False, False),
    ("classic-v9-generational-native-core",
     "module-built-classic-v9-generational-native-core-object-development-v1",
     "hia_module_compiler_v9_generation_core_producer", "ModuleV9GenerationCoreProducer",
     "module_compiler_v9_generation_core_scope", "paired-native-core", True, False),
    ("classic-v9-generational-native-json-core",
     "module-built-classic-v9-generational-native-json-core-object-development-v1",
     "hia_module_compiler_v9_generation_json_producer", "ModuleV9GenerationJsonProducer",
     "module_compiler_v9_generation_json_scope", "paired-native-core", True, True),
)


# v1 bounds the complete cold source member set. v2 explicitly composes the
# original bounded module set and the independently regenerated full cold
# identity. Both retain the single-map byte bound and require complete capture.
MODULE_CORE_SOURCE_COUNT_V1 = "cold-source-members-v1"
MODULE_CORE_SOURCE_COUNT_V2 = "module-and-cold-source-domains-v2"
# v3 additionally bounds the complete capture, including the unique contract.
# This is explicit because v2 retains its original byte-only cold bound.
MODULE_CORE_SOURCE_COUNT_V3 = "module-and-cold-source-domains-v3"


def module_native_core_source_count_contract(selection):
    if type(selection) is not str or selection not in (
            MODULE_CORE_SOURCE_COUNT_V1, MODULE_CORE_SOURCE_COUNT_V2,
            MODULE_CORE_SOURCE_COUNT_V3):
        raise ValueError("unknown native Core composition source-count contract")
    result = {"selection": selection, "module_maximum_files": 2048,
        "maximum_source_file_bytes": 4 << 20, "maximum_source_map_bytes": 1 << 20,
        "maximum_manifest_bytes": 65536,
        "generated_contract_path": "docs/HIA_SELFHOST_CORE_SUPPORT.json",
        "generated_contract_files": 1, "complete_cold_capture_required": True,
        "source_declaration_is_qualification": False}
    if selection == MODULE_CORE_SOURCE_COUNT_V1:
        result.update(schema="hepta.audit.native-core-source-count.v1",
            cold_maximum_files=2048, generated_contract_outside_cold_member_count=True)
    elif selection == MODULE_CORE_SOURCE_COUNT_V2:
        result.update(schema="hepta.audit.native-core-source-count.v2",
            module_membership="current_module_source_paths",
            cold_membership="same_validated_selfhost_source_identity",
            cold_bound="complete_single_source_map_bytes",
            module_and_cold_overlap="exact_current_module_members_in_complete_capture",
            generated_contract_outside_cold_member_set=True)
    else:
        result.update(schema="hepta.audit.native-core-source-count.v3",
            module_membership="current_module_source_paths",
            cold_membership="same_validated_selfhost_source_identity",
            cold_bound="complete_capture_files_and_single_source_map_bytes",
            module_and_cold_overlap="exact_current_module_members_in_complete_capture",
            generated_contract_outside_cold_member_set=True,
            complete_capture_maximum_files=4096,
            generated_contract_included_in_complete_capture_count=True)
    return result


def current_module_profiles():
    """Return independent public declarations from the closed source table."""
    rows = [dict(zip(_MODULE_PROFILE_FIELDS, row, strict=True)) for row in _MODULE_PROFILE_ROWS]
    for field in ("key", "profile", "producer_module"):
        if len({row[field] for row in rows}) != len(rows):
            raise ValueError("duplicate current module " + field)
    for row in rows:
        if row["worker_dispatch"] not in ("ordinary", "paired-native-core"):
            raise ValueError("undeclared current module worker dispatch")
        row.update(core_schemas=list(MODULE_CORE_SCHEMAS), target=MODULE_TARGET,
            kinds=["object"], codegen_kinds=["canonical"],
            available_in_current_source=True, requires_operator_manifest=True,
            default_selected=False, installed_identity_verified=False,
            target_probe_performed=False, release_qualified=False, execution_authority=False,
            whole_worker_self_hosted=False, general_refinement_proved=False)
    for row in rows:
        if row["producer_module"] == "hia_module_compiler_v9_core_producer":
            row["native_core_source_count_contracts"] = [
                module_native_core_source_count_contract(selection) for selection in
                (MODULE_CORE_SOURCE_COUNT_V1, MODULE_CORE_SOURCE_COUNT_V2,
                 MODULE_CORE_SOURCE_COUNT_V3)]
            row["current_native_core_build_source_count_contract"] = MODULE_CORE_SOURCE_COUNT_V3
            row["current_native_core_build_arguments"] = [
                "--source-count-contract", MODULE_CORE_SOURCE_COUNT_V3]
    return rows


def current_module_profile(profile):
    """Resolve only a current declared selector; unknown selectors never fall back."""
    for row in current_module_profiles():
        if type(profile) is str and row["profile"] == profile:
            return row
    raise ValueError("unknown current module profile")


def module_profile_for_producer(producer_module):
    """Bind each implementation's Worker identity to the same declaration."""
    for row in current_module_profiles():
        if type(producer_module) is str and row["producer_module"] == producer_module:
            return row
    raise ValueError("undeclared current module producer")


def module_worker_profiles():
    return (LEGACY_MODULE_WORKER_PROFILE, *(row["profile"] for row in current_module_profiles()))


def module_build_profile_registry():
    return {"schema": "hepta.hia.module-build-profiles.v1",
        "declaration_source": "hepta.hia_current_module_sources",
        "worker_selector": "--selfhost-module-profile",
        "ordinary_build_core_profiles": True,
        "ordinary_build_backend": CURRENT_MODULE_BUILD_BACKEND,
        "ordinary_build_profile_option": "module_profile",
        "ordinary_cli_profile_option": "--module-profile",
        "ordinary_cli_owner": "hosted-python",
        "native_cli_supported": False,
        "profiles": current_module_profiles(),
        "legacy_worker_profiles": [LEGACY_MODULE_WORKER_PROFILE],
        "registry_grants_admission": False, "registry_grants_execution": False,
        "source_support_implies_installation_or_qualification": False}
