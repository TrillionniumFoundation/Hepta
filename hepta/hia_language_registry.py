"""Live projections of HIA's canonical language, targets, proofs and Agent tools."""
from __future__ import annotations
from hashlib import sha256
import json
REGISTRY_SCHEMA = "hepta.hia.language-registry.v1"
CAPABILITIES_SCHEMA = "hepta.hia.capability-layers.v1"


def _json_value(value):
    return json.loads(json.dumps(value, sort_keys=True, allow_nan=False))


def opcode_schema_projection(schema=None):
    """Project the existing checker table for one exact primitive Core version."""
    from .hia_opcodes import opcode_catalog
    return _json_value(opcode_catalog(schema))


def opcode_document_projections():
    """Keep the existing catalog documents behind the common registry entry."""
    import json
    from .hia_opcodes import render_opcode_reference
    return {
        "docs/HIA_OPCODE_REFERENCE.md": render_opcode_reference(),
        **{"docs/hia-opcode-catalog.v" + str(version) + ".json": json.dumps(
            opcode_schema_projection("hepta.hia.program.v" + str(version)),
            indent=2, sort_keys=True) + "\n" for version in (8, 9)},
    }


def _opcode_catalog_index(versions):
    """Bind every declared primitive catalog without duplicating its full body."""
    catalogs = {}
    for version in versions["primitive"]:
        schema = version["schema"]
        catalog = opcode_schema_projection(schema)
        catalogs[schema] = {
            "catalog_schema": catalog["schema"], "profile": catalog["profile"],
            "catalog_sha256": catalog["catalog_sha256"],
            "instruction_count": len(catalog["instructions"]),
            "terminator_count": len(catalog["terminators"]),
        }
    return {
        "schema": "hepta.hia.opcode-catalog-index.v1",
        "projection": "hepta.hia_language_registry.opcode_schema_projection",
        "versions": catalogs,
        "registry_grants_admission": False, "registry_grants_execution": False,
    }


def assembly_input_formats():
    """Shared ordinary-import formats come from the parser's declared grammar."""
    from .hia_agent_assembly import assembly_language_profile
    return list(assembly_language_profile()["accepted_headers"])


def typed_workspace_input_formats():
    """Explicit workspace formats accepted by the fixed Typed producer."""
    from .hia_typed_workspace_producer import INPUT_FORMATS
    return list(INPUT_FORMATS)


def mcp_schema_projection(*, execution_mode=None):
    """Project the complete explicitly selected catalog; None preserves the native contract."""
    from .hia_agent_contract import catalog
    value, digest = catalog(execution_mode=execution_mode)
    result = {"schema": "hepta.hia.mcp-schema-projection.v1",
        "catalog_schema": value["schema"], "catalog_sha256": digest,
        "tools": value["tools"], "transport": value["transport"]}
    if execution_mode is not None:
        result["execution_mode"] = execution_mode
    return _json_value(result)


def _import_formats(tools):
    candidate = next(tool for tool in tools if tool["name"] == "hia_candidate")
    alternatives = candidate["inputSchema"]["properties"]["change"]["oneOf"]
    imported = next(row for row in alternatives
                    if row["properties"]["kind"].get("const") == "import")
    return list(imported["properties"]["format"]["enum"])


def _module_interface_declaration(import_formats):
    """Bind discovery to the existing Typed producer's actual import route.

    This is availability, not selection. No native owner is loaded or invoked.
    """
    from .hia_module_interface import module_interface_profile
    from .hia_typed_workspace_producer import INPUT_FORMATS, PROFILE, TARGET
    from .hia_typed_workspace_agent import MODULE_INPUT_FORMAT, MAX_MODULES
    modules = module_interface_profile()
    imported = modules.get("MCP_import")
    expected = {
        "format": MODULE_INPUT_FORMAT, "producer_profile": PROFILE,
        "target": TARGET, "max_modules": MAX_MODULES,
        "operator_selection_required": True, "compile_only": True,
        "whole_native_delivery_qualified": False,
    }
    if (modules.get("MCP_available") is not True or type(imported) is not dict
            or any(type(imported.get(key)) is not type(value) or imported[key] != value
                   for key, value in expected.items())
            or TARGET not in modules.get("targets", [])
            or MODULE_INPUT_FORMAT not in INPUT_FORMATS
            or not set(INPUT_FORMATS) <= set(import_formats)):
        raise RuntimeError("module interface declaration differs from the Typed MCP producer")
    return modules


def _capability_layers(data):
    """Project existing declarations; no schema grants the next layer's scope."""
    from .hia_assembly_native_profile import (native_assembly_frontend_profile,
        native_assembly_core_profile, native_assembly_renderer_profile)
    grammar, builds = data["grammar"], data["build_profiles"]
    return {
        "schema": CAPABILITIES_SCHEMA,
        "selection": "registry availability; read the issued manifest for the selected service",
        "frontend": {
            "assembly": {"source_formats": grammar["accepted_headers"],
                "core_schemas": grammar["core_schemas"],
                "canonical_output_format": grammar["canonical_header"],
                "parser_owner": "hosted-python",
                "api": "hepta.hia_agent_assembly.assemble_program_with_map",
                "native_compiler_text_contract": grammar["selfhost_compiler_text_input"]},
            "native_stdio": native_assembly_frontend_profile(),
            "native_assembly_core": native_assembly_core_profile(),
            "native_assembly_renderer": native_assembly_renderer_profile(),
            "core_json": {"source_formats": ["core-json"],
                "primitive_core_schemas": [row["schema"] for row in data["versions"]["primitive"]],
                "composite_schemas": [row["schema"] for row in data["versions"]["composite_versions"]],
                "admission_api": data["authority"]["core_admission"]},
            "module_interfaces": {key: data["module_interfaces"][key] for key in (
                "workspace_schema", "interface_schema", "core_schemas", "targets",
                "link_api", "build_api", "MCP_available", "selfhost_continuation")},
            "module_packages": data["module_packages"],
            "complete_source_maps": data["complete_source_maps"],
        },
        "compiler": {name: {key: row[key] for key in (
            "profile", "producer", "core_schemas", "assembly_core_schemas",
            "self_hosted_compiler", "hosted_admission_and_publication",
            "required_api_options", "whole_language_self_hosted")}
            | {"compiler_host": row.get("compiler_host"),
               "scope_reference": "#/build_profiles/" + name}
            for name, row in builds.items()},
        "backend": {name: {key: row[key] for key in (
            "target", "isa", "format", "kinds", "direct_machine_code",
            "external_linker_kinds", "native_execution_qualified",
            "backend_refinement_proved", "whole_native_delivery_qualified")}
            for name, row in builds.items()},
        "proof": {
            "scope": "only the separately listed checker profiles and their exact subjects",
            "machine_profiles": [{"artifact_profile": row["artifact_profile"],
                "core_schemas": row["scope"]["core_schemas"],
                "subject": row["scope"]["proved_subject"],
                "details_reference": "#/machine_proof_profiles/" + str(index)}
                for index, row in enumerate(data["machine_proof_profiles"])],
            "optimization_profiles_reference": "#/optimization_profiles",
            "selected_agent_profiles": "issued manifest profile_manifests.validation and validation_*",
            "schema_implies_proof": data["authority"]["schema_implies_backend_or_proof_support"],
            "execution_authority_granted": False,
        },
        "machine_plans": dict(data["machine_plans"]),
        "registry_grants_execution": data["authority"]["registry_grants_execution"],
    }


def selected_capabilities(*, registry, bodies, profiles, profile_artifacts,
                          target_execution_permitted):
    """Bind the layered discovery to the actual selected service profiles.

    This is additive to manifest.v1. Existing profile references remain the
    authority; no registry-wide language version enlarges a selected producer.
    """
    backend, grammar = bodies["backend"], registry["grammar"]
    if "candidate_import_formats" in backend:
        declared_formats = backend["candidate_import_formats"]
        if (type(declared_formats) is not list or not declared_formats
                or any(type(value) is not str or not value for value in declared_formats)
                or len(set(declared_formats)) != len(declared_formats)):
            raise RuntimeError("selected frontend formats must be a nonempty ordered list of unique strings")
        source_formats = list(declared_formats)
        if ("candidate_import_format" in backend
                and (type(backend["candidate_import_format"]) is not str
                     or backend["candidate_import_format"] not in source_formats)):
            raise RuntimeError("selected frontend formats differ from the compatibility import format")
    else:
        source_formats = ([backend["candidate_import_format"]]
                          if "candidate_import_format" in backend
                          else ["core-json", *grammar["accepted_headers"]])
    if not set(source_formats) <= set(registry["mcp"]["candidate_import_formats"]):
        raise RuntimeError("selected frontend formats differ from the MCP import contract")
    declarations = {name: {key: value for key, value in body.items()
                          if key not in {"implementation", "catalog_sha256"}}
                    for name, body in bodies.items() if name.startswith("validation")}
    from .hia_agent_assembly import _native_assembly_selection, _native_assembly_renderer_selection
    selected_assembly = _native_assembly_selection()
    selected_renderer = _native_assembly_renderer_selection()
    native_assembly_used = (selected_assembly is not None
                           and bool(set(source_formats) & set(grammar['accepted_headers'])))
    return _json_value({
        "schema": CAPABILITIES_SCHEMA, "selection": "this issued service manifest",
        "registry_sha256": registry["registry_sha256"],
        "frontend": {"source_formats": source_formats,
            "core_schemas": backend["core_schemas"],
            "assembly_core_schemas": sorted(set(backend["core_schemas"]) & set(grammar["core_schemas"]))
                if set(source_formats) & set(grammar["accepted_headers"]) else [],
            "assembly_parser_owner": "hia-native" if native_assembly_used else "hosted-python",
            "native_assembly_core_selected": native_assembly_used,
            "assembly_renderer_owner": "hia-native" if selected_renderer is not None else "hosted-python",
            "native_assembly_renderer_selected": selected_renderer is not None,
            "native_assembly_renderer_binding": ({"source_sha256": selected_renderer.admitted_source_sha256,
                "image_sha256": selected_renderer.image_sha256,
                "manifest_sha256": selected_renderer.admitted_manifest_sha256}
                if selected_renderer is not None else None),
            "assembly_source_positions_owner": "hia-native" if native_assembly_used else "hosted-python",
            "assembly_position_presentation_owner": "hosted-python",
            "native_assembly_binding": ({"source_sha256": selected_assembly.admitted_source_sha256,
                "image_sha256": selected_assembly.image_sha256,
                "manifest_sha256": selected_assembly.admitted_manifest_sha256}
                if native_assembly_used else None),
            "native_stdio_frontend_selected": False,
            "canonical_assembly_format": grammar["canonical_header"],
            "native_compiler_text_contract": grammar["selfhost_compiler_text_input"],
            "core_admission": bodies["validation"]["core_admission"],
            "module_interface_wrapper_available": registry["module_interfaces"]["MCP_available"]},
        "compiler": {"profile": profiles["compiler"], "manifest": profile_artifacts["compiler"],
            "backend": bodies["compiler"]["backend"],
            "producer": bodies["compiler"].get("producer"),
            "core_schemas": backend["core_schemas"], "worker_owner": "hosted-python",
            "whole_worker_self_hosted": backend.get("whole_worker_self_hosted", False)},
        "backend": {"profile": profiles["backend"], "manifest": profile_artifacts["backend"],
            "target": bodies["target"]["triple"],
            "output_kinds": backend.get("output_kinds", registry["build_profiles"]["native"]["kinds"]),
            "core_schemas": backend["core_schemas"],
            "machine_plan_schemas": bodies["plan"]["supported_schemas"],
            "machine_plan_target": bodies["target"]["triple"]
                if bodies["plan"]["supported_schemas"] else None,
            "universal_refinement_proved": backend["universal_backend_refinement_proved"]},
        "proof": {name: {"profile": profiles[name], "manifest": profile_artifacts[name],
                         "declaration": body} for name, body in declarations.items()},
        "execution": {"selected_profile_permits_target_execution": target_execution_permitted,
            "discovery_executed_target": False, "execution_authority_granted": False,
            "authority": "administrator selection and each operation's original admission gates",
            "whole_native_delivery_qualified": backend.get("whole_native_delivery_qualified", False)},
    })


def ordinary_execution_modes():
    """Project the finite implementation declaration; no admission or execution."""
    from .hia_macos_scalar_profile import declaration
    from .hia_linux_owned_profile import declaration as linux_owned_declaration
    return [declaration(), linux_owned_declaration()]


def language_registry():
    """Read declarations without compiling, solving or granting execution."""
    from .hia_agent_assembly import assembly_language_profile
    from .hia_core_api import build_profiles
    from .hia_current_module_sources import module_build_profile_registry
    from .hia_core_json_source_map import core_source_map_profile
    from .hia_complete_source_map import complete_source_map_profile
    from .hia_machine_plan import LAYOUT_V1, MACHINE_V2, MACHINE_V3, MACHINE_V4, MACHINE_V5
    from .hia_module_interface import module_interface_profile
    from .hia_composite_origin import composite_origin_profile
    from .hia_optimization import optimization_profiles, optimized_direct_build_profile, optimization_entrypoints
    from .hia_schema import schema_registry
    from .hia_core_upgrade import migration_declaration
    from .hia_cli_installation import native_cli_installation_profile
    from .hia_safe_core_discovery import (scalar_call_validation_description,
        borrowed_word64_validation_description, borrowed_word64_call_validation_description)
    from .hia_module_package import module_package_profile
    tools = mcp_schema_projection()
    grammar = assembly_language_profile()
    versions = schema_registry()
    backends = build_profiles()
    import_formats = _import_formats(tools["tools"])
    if set(grammar["accepted_headers"]) != {name for name in import_formats if name.startswith("hia-asm.")}:
        raise RuntimeError("public assembly formats differ from the MCP import contract")
    modules = _module_interface_declaration(import_formats)
    result = _json_value({
        "schema": REGISTRY_SCHEMA, "language": "HIA",
        "grammar": grammar, "versions": versions,
        "opcode_catalogs": _opcode_catalog_index(versions),
        "migrations": migration_declaration(),
        "cli_installation": native_cli_installation_profile(),
        "build_profiles": backends, "module_interfaces": modules,
        "ordinary_execution_modes": ordinary_execution_modes(),
        "ordinary_execution_catalogs": {mode["execution_mode"]: mcp_schema_projection(
            execution_mode=mode["execution_mode"]) for mode in ordinary_execution_modes()},
        "module_build_profiles": module_build_profile_registry(),
        "core_source_maps": core_source_map_profile(),
        "complete_source_maps": complete_source_map_profile(),
        "module_packages": module_package_profile(),
        "composite_origins": composite_origin_profile(),
        "optimization_profiles": optimization_profiles(),
        "optimization_entrypoints": optimization_entrypoints(),
        "optimized_direct_build": optimized_direct_build_profile(),
        "machine_proof_profiles": [scalar_call_validation_description(),
                                   borrowed_word64_validation_description(),
                                   borrowed_word64_call_validation_description()],
        "machine_plans": {"separate_from_portable_core": True, "core_changes_implied": False,
            "target": "x86_64-unknown-linux-gnu",
            "schemas": [LAYOUT_V1, MACHINE_V2, MACHINE_V3, MACHINE_V4, MACHINE_V5],
            "selector": "explicit machine_plan build option",
            "arm_register_plans_supported": backends["aarch64-direct"]["machine_plan"]["register_assignment"],
            "arm_register_plan_scope": "explicit hosted Linux AArch64 v2 only; no native owner or MCP emit fallback",
            "backend_profiles": {name: {"target": row["target"], "declaration": row["machine_plan"]}
                for name, row in backends.items() if "machine_plan" in row}},
        "mcp": {"catalog_schema": tools["catalog_schema"], "catalog_sha256": tools["catalog_sha256"],
            "tool_names": [tool["name"] for tool in tools["tools"]],
            "candidate_import_formats": import_formats,
            "schema_projection": "hepta.hia_language_registry.mcp_schema_projection",
            "transport": tools["transport"]["protocol"],
            "active_profile_selection": "read the issued hia_describe manifest"},
        "authority": {"core_admission": "hepta.hia_program.verify_program",
            "opcode_rules": "hepta.hia_opcodes.OPCODES",
            "target_admission": "the selected build profile's own checks",
            "proof_acceptance": "the explicitly selected checker and its exact subject",
            "registry_grants_admission": False, "registry_grants_execution": False,
            "schema_implies_backend_or_proof_support": False}})
    result["capability_layers"] = _capability_layers(result)
    result["registry_sha256"] = sha256(json.dumps(
        result, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    return result


def render_language_reference():
    """Render the same live declaration matrix exposed by CLI and MCP."""
    data = language_registry()
    lines = ["# HIA language and target registry", "",
        "Generated by python tools/generate_hia_language_registry.py. Change the "
        "implementation declarations and regenerate this projection.", "",
        "Each selected checker admits its exact subject. A Core schema version "
        "does not imply backend, proof, installation or execution qualification.", "",
        "The additive capability_layers declaration separates public source syntax, "
        "compiler ownership, target emission and proof domains. The Agent manifest's "
        "selected_capabilities binds those layers to its actual issued profiles. "
        "Read their immutable profile manifests before proposing a build or execution.", "",
        "## Ordinary CLI installation", "",
        "This declaration describes selection and retained owners. It does not inspect "
        "the current installation or activate a CLI, Worker or target.", "",
        "| Property | Ordinary CLI installation declaration |", "| --- | --- |"]
    for key, value in data["cli_installation"].items():
        encoded = json.dumps(value, ensure_ascii=False, sort_keys=True).replace("|", "\\|")
        lines.append("| " + key + " | " + encoded + " |")
    lines += ["", "## Assembly", "", "| Property | Implemented contract |", "| --- | --- |"]
    for key, value in data["grammar"].items():
        encoded = json.dumps(value, ensure_ascii=False, sort_keys=True).replace("|", "\\|")
        lines.append("| " + key + " | " + encoded + " |")
    lines += ["", "## Versioned opcode catalogs", "",
        "The common registry projects each catalog from the existing opcode checker table. "
        "The compact index binds the complete catalog returned by "
        "`hepta.hia_language_registry.opcode_schema_projection(schema)`. "
        "Catalog membership does not select a backend or prove a program.", "",
        "| Core schema | Instructions | Terminators | Catalog SHA-256 |",
        "| --- | --- | --- | --- |"]
    for schema, row in data["opcode_catalogs"]["versions"].items():
        lines.append("| " + schema + " | " + str(row["instruction_count"]) + " | "
                     + str(row["terminator_count"]) + " | " + row["catalog_sha256"] + " |")
    lines += ["", "## Explicit ordinary execution modes", "",
              "| Mode | Target | Contract |", "| --- | --- | --- |"]
    for mode in data["ordinary_execution_modes"]:
        encoded = json.dumps(mode, ensure_ascii=False, sort_keys=True).replace("|", "\\|")
        lines.append("| " + mode["execution_mode"] + " | " + mode["target"] + " | " + encoded + " |")
    lines += ["", "## Explicit hosted migrations", "",
        "The same declaration selects the SDK, hosted CLI and ordinary Agent candidate route. "
        "Original source and target admission, the adapter's own payload relation, and any "
        "separate behavioral proof are distinct. No behavioral proof is inferred here. "
        "The original native CLI grammar and selected native/producer Workers do not implement "
        "this migration path and never fall back to the hosted dispatcher.", "",
        "| Adapter | Target canonical Core | Explicit selection and relation |",
        "| --- | --- | --- |"]
    for migration in data["migrations"]["adapters"]:
        encoded = json.dumps(migration, ensure_ascii=False, sort_keys=True).replace("|", "\\|")
        lines.append("| " + migration["adapter"] + " | " + migration["target_core_schema"]
                     + " | " + encoded + " |")
    lines += ["", "Hosted responsibility remaining: " + json.dumps(
        data["migrations"]["self_hosting_remaining"], sort_keys=True), "",
        "Entry parameters and help: " + json.dumps(data["migrations"]["entrypoints"], sort_keys=True)]
    lines += ["", "## Original JSON Core positions", "",
        "The SDK, CLI refusals and ordinary MCP imports use original JSON byte spans. "
        "Function, block and value IDs retain their structural paths, including duplicate "
        "declarations and related loans. Mapping leaves canonical Core unchanged.", "",
        "| Property | Implemented contract |", "| --- | --- |"]
    for key, value in data["core_source_maps"].items():
        encoded = json.dumps(value, ensure_ascii=False, sort_keys=True).replace("|", "\\|")
        lines.append("| " + key + " | " + encoded + " |")
    lines += ["", "## Complete hosted source provenance", "",
        "The explicit hosted SDK and CLI map original source tokens, definition/use identities, "
        "loan relationships and actual parser/elaborator expansion. Ordinary unselected Agent "
        "imports publish the same bounded metadata as a separate diagnostics artifact. "
        "An unavailable selected owner or metadata budget is stated explicitly. "
        "These records change no canonical Core, machine proof or execution permission.", "",
        "| Property | Implemented contract |", "| --- | --- |"]
    for key, value in data["complete_source_maps"].items():
        encoded = json.dumps(value, ensure_ascii=False, sort_keys=True).replace("|", "\\|")
        lines.append("| " + key + " | " + encoded + " |")
    native = data["capability_layers"]["frontend"]["native_stdio"]
    lines += ["", "## Separate native assembly frontend", "",
        "The public assembly API above remains hosted. The explicit native stdio build "
        "publishes a separate frontend; its presence does not select it in an installed "
        "MCP worker. Its exact source and completed cold receipt must satisfy the builder.", "",
        "| Property | Native stdio declaration |", "| --- | --- |"]
    for key in ("profile", "source_formats", "core_schemas", "parser_owner", "host", "build_api",
                "commands", "frame_magic", "image_count", "selection", "default_mcp_selected",
                "installed_worker_handler", "whole_native_delivery_qualified"):
        encoded = json.dumps(native[key], ensure_ascii=False, sort_keys=True).replace("|", "\\|")
        lines.append("| " + key + " | " + encoded + " |")
    lines += ["", "## Build targets", "",
        "| Backend | Target | Core schemas | Output | Compiler owner |",
        "| --- | --- | --- | --- | --- |"]
    for name, row in data["build_profiles"].items():
        schemas = ", ".join(value.rsplit(".", 1)[-1] for value in row["core_schemas"])
        lines.append("| " + name + " | " + row["target"] + " | " + schemas
                     + " | " + ", ".join(row["kinds"]) + " | " + row["producer"] + " |")
    lines += ["", "Object generation and local-device execution have separate "
        "qualification. ARM objects alone do not establish installation, JNI/Bionic, "
        "GPU/NPU use or recovery."]
    module_builds = data["module_build_profiles"]
    lines += ["", "## Explicit module Worker profiles", "",
        "The same source declaration selects the Worker route and each producer identity. "
        "These operator-selected profiles require their own pinned installation manifests. "
        "Source availability does not verify an installation, probe a target or grant execution. "
        "They are separate from the ordinary build_core selections above.", "",
        "| Worker profile | Target | Core schemas | Output | Producer |",
        "| --- | --- | --- | --- | --- |"]
    for row in module_builds["profiles"]:
        schemas = ", ".join(value.rsplit(".", 1)[-1] for value in row["core_schemas"])
        lines.append("| " + row["profile"] + " | " + row["target"] + " | " + schemas
            + " | " + ", ".join(row["kinds"]) + " | hepta." + row["producer_module"]
            + "." + row["producer_class"] + " |")
    lines += ["", "Retained legacy Worker selector: `"
        + "`, `".join(module_builds["legacy_worker_profiles"]) + "`.",
        "", "## Optimization validation", "",
        "| Profile | Core schemas | Scope |", "| --- | --- | --- |"]
    for row in data["optimization_profiles"]:
        schemas = ", ".join(value.rsplit(".", 1)[-1] for value in row["core_schemas"])
        lines.append("| " + row["profile"] + " | " + schemas + " | " + row["scope"] + " |")
    entries = data["optimization_entrypoints"]
    lines += ["", "### Explicit hosted verification", "",
        "The installed hosted CLI and public SDK require a declared structural profile. "
        "That selection only restricts the independently admitted relation; it cannot select "
        "a different model or turn unknown into verified. Both exact inputs are admitted "
        "again. No receipt is accepted as a Core input or as execution authority.", "",
        "SDK: `" + entries["sdk"]["entry"] + "(base, candidate, profile=..., policy=...)`.",
        "CLI: `hia verify-optimization BEFORE --candidate AFTER --profile PROFILE [--policy POLICY]`.",
        "The selected native CLI has no hosted fallback. Existing native-helper selection "
        "is rejected by the hosted action, including changes observed during input reads "
        "or before publishing its result.", "",
        "Ordinary Agent `hia_verify` already reaches this relation through its existing "
        "behavior-equivalence fallback; no new MCP tool is added. The research CLI's "
        "`verify-optimization` route is unchanged. Legacy `validate_translation`, "
        "`verify-translation` and the finite cost-search route retain their narrower "
        "v1-v7 contract.", "",
        "The direct SDK builder may additionally require `required_profile`; its "
        "`machine_validation` selection still has its own narrower domain and binds "
        "the actual final artifact. A Core equivalence result alone never establishes "
        "backend refinement, deployment or execution authority."]
    direct = data["optimized_direct_build"]
    lines += ["", "## Optimized direct build selections", "",
        "The explicit Python/SDK builder selects `machine_validation` from the same "
        "closed declaration used by live discovery. Structural CFG/resource support "
        "does not imply support in an independent final-image model. Every required "
        "machine check binds the actual emitted object and final shared ELF before "
        "publication; no build selection loads code or grants execution authority.", "",
        "| Selection | Outputs | Independent final-image check required | Scope |",
        "| --- | --- | --- | --- |"]
    for row in direct["selections"]:
        lines.append("| " + row["machine_validation"] + " | " + ", ".join(row["kinds"])
                     + " | " + str(row["independent_final_image_check_required"]).lower()
                     + " | " + row["scope"] + " |")
    lines += ["", "Default: `" + direct["default"] + "`. API: `" + direct["python_api"]
              + "`; SDK: `" + direct["sdk_api"] + "`. The scalar-call selection reuses "
              "the existing call checker's exact v8/v9 scope, limits, five obligations "
              "and source-bound description in HIA_LANGUAGE_REGISTRY.json. "
              "See HIA_SCALAR_CFG_OPTIMIZATION_V8_V9.md and HIA_SAFE_CORE_SCALAR_CALLS_V1.md."]
    modules = data["module_interfaces"]
    module_import = modules["MCP_import"]
    packages = data["module_packages"]
    lines += ["", "## Module interfaces", "",
        "Explicit interface schema: " + modules["interface_schema"] + ". Workspace: "
        + modules["workspace_schema"] + ".", "",
        "The same native graph resolves imports. Declared parameter/result types, "
        "effects and returned-loan parameter positions are compared with the admitted "
        "linked Core. The wrapper deterministically expands to the existing workspace wire.", "",
        "Targets: " + ", ".join(modules["targets"]) + ". The explicit Core API is "
        "available. The explicitly selected `" + module_import["producer_profile"]
        + "` MCP producer accepts `" + module_import["format"] + "` for compile-only "
        "builds on `" + module_import["target"] + "`, with at most "
        + str(module_import["max_modules"]) + " modules. This availability does not "
        "select the producer or grant target execution. See HIA_MODULE_INTERFACES.md.",
    ]
    continuation = modules["selfhost_continuation"]
    if packages["selfhost_continuation"] != continuation:
        raise RuntimeError("module and package selfhost declarations differ")
    lines += ["", "### Explicit pinned selfhost module compilation", "",
        "Module and locked-package builds share this declaration. The caller selects "
        "the graph and compiler independently. Existing default direct builds and "
        "Typed MCP selection retain their own scopes.", "",
        "| Property | Explicit continuation |", "| --- | --- |"]
    for key in ("profile", "backend", "compiler_profile", "compiler_scope_reference",
                "target", "core_schemas", "kinds", "required_api_options", "api_entries",
                "package_cli", "required_package_cli_options", "input_scope", "deadline",
                "complete_linked_core_required", "interface_effects_and_returned_loans_checked",
                "source_map_emitted", "machine_map_emitted", "MCP_available", "MCP_operator_route",
                "backend_refinement_proved", "generated_program_executed"):
        encoded = json.dumps(continuation[key], ensure_ascii=False, sort_keys=True).replace("|", "\\|")
        lines.append("| " + key + " | " + encoded + " |")
    lines += ["", "### Original module source positions", "",
        "The mapped SDK uses that same link invocation. Global function, block and value "
        "paths point to original wrapper tokens, with source namespaces and related loan positions.",
        "", "| Property | Implemented contract |", "| --- | --- |"]
    for key, value in modules["source_maps"].items():
        encoded = json.dumps(value, ensure_ascii=False, sort_keys=True).replace("|", "\\|")
        lines.append("| " + key + " | " + encoded + " |")
    lines += [
        "", "Module operation object locations: " + modules["object_source_map"]["api"] + ".",
        "Original module locations are structural paths. Assembly spans name generated "
        "canonical text; observed offsets name actual ELF64 ET_REL instruction bytes. "
        "See HIA_MODULE_OBJECT_MAP.md.",
        "", "### Locked local source packages", "",
        "The explicit `" + packages["cli"] + "` entry reads `" + packages["package_schema"]
        + "` and creates or checks `" + packages["lock_schema"] + "`. It accepts "
        + ", ".join(packages["source_formats"]) + " source files, at most "
        + str(packages["max_modules"]) + " modules and "
        + str(packages["max_total_input_bytes"]) + " total input bytes. Every dependency, "
        "relative path and interface is explicit. Exact source bytes and the linked Core "
        "are pinned; the existing native graph and whole-Core admission run again for "
        "each checked build. Filesystem reads remain hosted. There is no network resolution, "
        "automatic dependency selection or package-controlled executable selection. "
        "This package manifest is not a new MCP import format. See HIA_MODULE_PACKAGES.md.",
        "", "Package refusal origins use `" + packages["source_diagnostics"]["origin_schema"]
        + "` through `" + packages["source_diagnostics"]["api"] + "`. Assembly positions "
        "refer to original UTF-8/CRLF source bytes captured by the same parse. Semantic "
        "locations require the actual graph/Core workspace origin; messages are not "
        "interpreted as locations. Core JSON has structural paths without invented text spans.",
        "", "## Composite structural origins", "",
        "The opt-in actual hosted elaborator records complete function, block, operation "
        "and terminator origins, including one-to-many expansions and synthetic helpers. "
        "Original locations are JSON paths. Generated canonical assembly can join these "
        "origins to observed ELF64 ET_REL instruction bytes. Selected native composite "
        "function/outer owners without an origin protocol refuse mapping requests. "
        "See HIA_COMPOSITE_ORIGINS.md.",
        "", "## Agent tools", "",
        "Exact application schemas are generated in HIA_MCP_SCHEMA_PROJECTION.json. "
        "hia_describe exposes the registry as an immutable language resource.", "",
        ", ".join(data["mcp"]["tool_names"]), "",
        "Each explicit ordinary mode has a separate complete catalog and digest; "
        "the default tool-name inventory and private ordinals remain unchanged. Candidate "
        "input schemas are projected from the same explicit migration declarations.", "",
        "| Explicit mode | Declared tools |", "| --- | --- |"]
    for mode, projection in data["ordinary_execution_catalogs"].items():
        lines.append("| " + mode + " | " + ", ".join(tool["name"] for tool in projection["tools"]) + " |")
    lines += ["", "## Machine plans", "",
        "Portable Core contains no physical-register or layout selection. Explicit "
        "target-bound machine plans are checked separately. Current x86-64 register "
        "plans are not reinterpreted as ARM plans. Explicit machine-plan.v5 removes "
        "redundant stack slots for already validated scalar register assignments; "
        "it does not infer assignments or add an automatic optimizer. Earlier plan "
        "schemas retain their existing stack layout.", "",
        "Hosted aarch64-direct additionally accepts an explicit AArch64 plan v2 for "
        "integer/boolean values in x19-x23. Its validator checks inclusive live ranges, "
        "all stack regions, staged edges and the encoder/callee-save contract before "
        "encoding. Retained Core/plan/object/text hashes are checked allocation evidence, "
        "not a backend proof. The default and v1 code paths remain unchanged. SDK build "
        "and the hosted CLI expose this selector. MCP hia_describe exposes the same "
        "declaration as a language resource; MCP hia_emit and selected native owners "
        "do not gain this plan path or a fallback. Finite emulation results do not grant "
        "native execution, installation or refinement qualification.", "",
        "The following target-specific layout declarations are projected from the "
        "existing build profiles. Their schema, ownership and register limits remain explicit.", "",
        "| Backend | Target | Existing machine-plan declaration |",
        "| --- | --- | --- |"]
    for backend, row in data["machine_plans"]["backend_profiles"].items():
        encoded = json.dumps(row["declaration"], ensure_ascii=False, sort_keys=True).replace("|", "\\|")
        lines.append("| " + backend + " | " + row["target"] + " | " + encoded + " |")
    lines.append("")
    return "\n".join(lines)
