"""Explicit typed module contracts over the existing HIA native graph.

The v1 wrapper deterministically adapts to the unchanged core-workspace.v1
wire. Name resolution, visibility and dependency order remain native graph
policy; types, effects and loan ownership remain whole-Core admission. This
module compares declared contracts with that same run's resolved functions.
It does not introduce an evaluator, package resolver or machine proof.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from hashlib import sha256
import math
import struct
import time

from .hia_core_module_graph_native import (
    MAX_BYTES, WORKSPACE_SCHEMA as LEGACY_WORKSPACE_SCHEMA,
    NativeCoreModuleGraph, _bind_workspace_input, link_workspace as _link_legacy_workspace,
)
from .hia_program import EFFECTS, TYPES, HIAProgramRejected, _ident, verify_program
from .hia_program_tools import bounded_json_wire, decode_json
from .hia_schema import PRIMITIVE_SCHEMAS

INTERFACE_SCHEMA = "hepta.hia.module-interface.v1"
WORKSPACE_SCHEMA = "hepta.hia.module-workspace.v1"
MCP_FORMAT = "module-workspace-json.v1"
LEGACY_MCP_FORMAT = "core-workspace-json.v1"
MODULE_OBJECT_MAP_SCHEMA = "hepta.hia.module-object-source-map.v1"
TARGET = "x86_64-unknown-linux-gnu"
AARCH64_TARGET = "aarch64-unknown-linux-gnu"
TARGETS = frozenset({TARGET, AARCH64_TARGET})
# Distinguish an omitted legacy linker from an explicit external-linker request.
_DEFAULT_MODULE_LINKER = object()
_SIGNATURE_FIELDS = ("params", "results", "effects", "return_loans")
_SIGNATURE = set(_SIGNATURE_FIELDS)
_INTERFACE_DIAGNOSTIC_SOURCE = ContextVar("hia_module_interface_diagnostic_source", default=None)
_MAX_INTERFACE_DIAGNOSTIC_PATHS = 32


class ModuleInterfaceRejected(ValueError):
    def __init__(self, code, message):
        self.code = code
        super().__init__(code + ": " + message)


def _require(condition, message, code="E_HIA_MODULE_INTERFACE"):
    if not condition:
        raise ModuleInterfaceRejected(code, message)


@contextmanager
def _module_interface_source_scope(raw):
    """Record refusal paths only for an explicit original-source map caller.

    This metadata scope selects no parser, linker or admission authority. The
    ordinary interface APIs retain their original exception fields and perform
    no source-position work. A nested caller cannot reuse another input's hash.
    """
    if type(raw) is not bytes:
        raise TypeError("original immutable module bytes are required for diagnostics")
    token = _INTERFACE_DIAGNOSTIC_SOURCE.set((sha256(raw).hexdigest(), len(raw)))
    try:
        yield
    finally:
        _INTERFACE_DIAGNOSTIC_SOURCE.reset(token)


def _source_path(parent, *parts):
    if parent is None:
        return None
    return parent + "".join("/" + str(part).replace("~", "~0").replace("/", "~1")
                           for part in parts)


def _source_diagnostics_active(raw):
    source = _INTERFACE_DIAGNOSTIC_SOURCE.get()
    return source is not None and source == (sha256(raw).hexdigest(), len(raw))


def _bounded_refusal_paths(paths):
    """Bound optional metadata, never the original accepted/rejected input."""
    result, seen = [], set()
    for path in paths:
        if path is None or path in seen:
            continue
        if type(path) is not str or path != "" and not path.startswith("/"):
            raise ValueError("an original module JSON pointer is required")
        if len(result) == _MAX_INTERFACE_DIAGNOSTIC_PATHS:
            return tuple(result), False
        seen.add(path)
        result.append(path)
    return tuple(result), True


def _require_source(condition, message, code="E_HIA_MODULE_INTERFACE", *,
                    paths=(), related_paths=()):
    """Preserve the exact original refusal and optionally retain its check site."""
    try:
        _require(condition, message, code)
    except ModuleInterfaceRejected as error:
        source = _INTERFACE_DIAGNOSTIC_SOURCE.get()
        if source is not None:
            try:
                primary = paths() if callable(paths) else paths
                related = related_paths() if callable(related_paths) else related_paths
                primary, primary_complete = _bounded_refusal_paths(primary)
                related, related_complete = _bounded_refusal_paths(related)
                if primary:
                    error.module_interface_origin = {
                        "source_sha256": source[0], "source_bytes": source[1],
                        "paths": primary, "related_paths": related,
                        "paths_complete": primary_complete,
                        "related_paths_complete": related_complete,
                    }
            except (ValueError, KeyError, TypeError, IndexError, AttributeError,
                    StopIteration, OverflowError, RuntimeError):
                # Optional provenance must never replace the first refusal.
                pass
        raise


def _different_contract_paths(prefix, expected, found, fields):
    """Use the already compared fields; do not infer a different contract."""
    for field in fields:
        path = _source_path(prefix, field)
        left, right = expected[field], found[field]
        # Effects are normalized as a set before comparison. Their sorted
        # indexes are not positions in the original declaration.
        if field != "effects" and type(left) is list and type(right) is list and len(left) == len(right):
            for index, (a, b) in enumerate(zip(left, right)):
                if a != b:
                    yield _source_path(path, index)
        else:
            yield path


def _resolved_contract_paths(document, graph, targets, module_index, section, index, fields,
                             expected, found):
    """Point to the provider selected by the same native graph observation."""
    rows = graph["function_names"]
    if section == "imports":
        offset = sum(len(module["imports"]) for module in document["modules"][:module_index])
        resolved = rows[targets[offset + index]]
    else:
        resolved, = [row for row in rows if row["module_index"] == module_index
                     and row["source_name"] == found["symbol"]]
    provider = document["modules"][resolved["module_index"]]["core"]
    function_index, function = next((fi, fn) for fi, fn in enumerate(provider["functions"])
                                    if fn["name"] == resolved["source_name"])
    prefix = f"/modules/{resolved['module_index']}/core/functions/{function_index}"
    result = []
    for field in fields:
        if field == "params":
            result.append(prefix + "/params")
        elif field == "results":
            result.append(prefix + "/returns")
        elif field == "effects":
            result.append(prefix + "/effects")
        elif field == "return_loans":
            for ri, (wanted, actual) in enumerate(zip(expected[field], found[field])):
                if wanted == actual:
                    continue
                if "return_loans" in function:
                    result.append(prefix + "/return_loans/" + str(ri))
                for origin in (wanted, actual):
                    if type(origin) is int and 0 <= origin < len(function["params"]):
                        result.append(prefix + "/params/" + str(origin) + "/name")
        else:
            result.append(prefix + "/name")
    return result


def _wire(value):
    return bounded_json_wire(value, MAX_BYTES, ensure_ascii=False)


def _freeze(value):
    if type(value) in (str, bytes):
        _require(0 < len(value) <= MAX_BYTES, "input exceeds the existing workspace byte limit")
    if type(value) is str:
        raw = value.encode("utf-8")
    elif type(value) is bytes:
        raw = value
    else:
        raw = _wire(value)
    _require(0 < len(raw) <= MAX_BYTES, "input exceeds the existing workspace byte limit")
    return decode_json(raw), raw


def _keys(value, keys, where, *, source_path=None):
    _require_source(type(value) is dict and set(value) == set(keys),
             where + " requires exactly " + ", ".join(sorted(keys)),
             paths=(source_path,))


def _ident_source(value, where, *, source_path=None):
    """Retain the original name checker and its exact declared field."""
    try:
        return _ident(value, where)
    except HIAProgramRejected as error:
        source = _INTERFACE_DIAGNOSTIC_SOURCE.get()
        if source is not None and source_path is not None:
            try:
                paths, complete = _bounded_refusal_paths((source_path,))
                error.module_interface_origin = {
                    "source_sha256": source[0], "source_bytes": source[1],
                    "paths": paths, "related_paths": (),
                    "paths_complete": complete, "related_paths_complete": True,
                }
            except (ValueError, KeyError, TypeError, IndexError, AttributeError,
                    StopIteration, OverflowError, RuntimeError):
                pass
        raise


def _target(target):
    _require(type(target) is str and target in TARGETS,
             "explicit supported target required: " + ", ".join(sorted(TARGETS)), "E_HIA_MODULE_TARGET")
    return target


def _targets(targets, *, source_path=None):
    _require_source(type(targets) is list and 0 < len(targets) <= len(TARGETS)
             and all(type(t) is str and t in TARGETS for t in targets)
             and len(targets) == len(set(targets)),
             "interface targets must explicitly name supported targets", "E_HIA_MODULE_TARGET",
             paths=(source_path,))
    return sorted(targets)


def module_selfhost_continuation_profile():
    """Describe the explicit module route without selecting either native owner."""
    from .hia_program_selfhost import PROFILE, TARGET as SELFHOST_TARGET, CORE_SCHEMAS
    from .hia_module_selfhost_producer import module_selfhost_mcp_profile
    return {
        "profile": "hia.module-interface.pinned-selfhost.v1",
        "backend": "selfhost", "default_selected": False,
        "compiler_profile": PROFILE, "compiler_scope_reference": "#/build_profiles/selfhost",
        "target": SELFHOST_TARGET, "core_schemas": sorted(CORE_SCHEMAS), "kinds": ["object"],
        "required_api_options": ["native", "target", "backend", "manifest", "manifest_sha256"],
        "graph_selection": "the independent native argument and its checked module interfaces",
        "compiler_selection": "an explicit absolute manifest path and independent SHA256",
        "api_entries": [
            "hepta.hia_core_api.build_module_workspace",
            "hepta.hia_core_api.build_locked_module_package",
        ],
        "package_cli": "python -m hepta.hia_module_package build",
        "required_package_cli_options": [
            "--directory", "--output", "--backend", "--graph-manifest", "--graph-manifest-sha256",
            "--selfhost-manifest", "--selfhost-manifest-sha256",
        ],
        "complete_linked_core_required": True,
        "interface_effects_and_returned_loans_checked": True,
        "input_scope": "the original primitive selfhost profile with scalar exports",
        "deadline": "one original module deadline for graph, admission, compilation and publication",
        "module_adapter_inlining_used": False, "external_linker_used": False,
        "fallback_used": False, "source_map_emitted": False, "machine_map_emitted": False,
        "MCP_available": False, "MCP_operator_route": module_selfhost_mcp_profile(),
        "ordinary_module_hia_cli_available": False,
        "backend_refinement_proved": False, "generated_program_executed": False,
        "whole_native_delivery_qualified": False,
    }


def module_build_profiles():
    """Describe target dispatch without loading a graph or selecting a machine."""
    return {
        TARGET: {"backend": "native", "kinds": ["object", "shared"],
                 "external_linker_for_shared": True, "generated_program_executed": False},
        AARCH64_TARGET: {"backend": "aarch64-direct", "kinds": ["object"],
                         "external_linker_used": False, "generated_program_executed": False,
                         "native_execution_qualified": False},
    }


def module_interface_profile():
    """Describe this explicit API; discovery never admits an interface or image."""
    from .hia_module_source_map import module_source_map_profile
    from .hia_composite_origin import json_source_span_profile
    return {
        "profile": "hia.module-interface.native-graph.v1",
        "interface_schema": INTERFACE_SCHEMA, "workspace_schema": WORKSPACE_SCHEMA,
        "legacy_workspace_schema": LEGACY_WORKSPACE_SCHEMA,
        "core_schemas": sorted(PRIMITIVE_SCHEMAS), "targets": sorted(TARGETS),
        "namespace": "existing ASCII Core module identifiers; native graph resolves names",
        "signature_fields": sorted(_SIGNATURE), "return_loans": "zero-based parameter index or null per result",
        "interface_effects": sorted(EFFECTS), "primitive_types": sorted(TYPES),
        "compatibility": "exact types, effect set and returned-loan positions",
        "adapter": "explicit deterministic wrapper-to-core-workspace.v1; old wire unchanged",
        "link_api": "hepta.hia_core_api.link_module_workspace",
        "source_maps": module_source_map_profile(),
        "build_api": "hepta.hia_core_api.build_module_workspace",
        "selfhost_continuation": module_selfhost_continuation_profile(),
        "structural_origin": {
            "api": "hepta.hia_core_api.link_module_workspace",
            "legacy_api": "hepta.hia_core_module_graph_native.link_workspace",
            "selection": "include_provenance=True", "default_enabled": False,
            "schema": "hepta.hia.core-workspace-origin.v1",
            "structural_only": True, "source_byte_spans": False, "machine_locations": False,
            "native_graph_input_and_result_bound": True,
        },
        "original_json_source_spans": json_source_span_profile(),
        "object_source_map": {
            "api": "hepta.hia_module_source_map.emit_module_workspace_machine_with_map",
            "query_api": "hepta.hia_module_source_map.locate_module_object_instruction",
            "schema": MODULE_OBJECT_MAP_SCHEMA, "targets": [TARGET],
            "selection": "explicit API call", "default_enabled": False,
            "source_locations": "module structural paths", "source_byte_spans": False,
            "generated_assembly_spans": True, "machine_locations": True,
            "location_domain": "ELF64 ET_REL section and object file offsets",
            "loaded_addresses": False, "mapping_grants_admission": False,
            "MCP_available": False,
            "closed_core_intake_supported": False,
        },
        "build_backend": "native", "build_backend_target": TARGET,
        "kinds": ["object", "shared"], "target_build_profiles": module_build_profiles(),
        "native_graph_required": True, "whole_linked_core_admission_required": True,
        "hosted_contract_comparison": True, "nominal_type_linking": False,
        "package_filesystem_resolution": False, "MCP_available": True,
        "MCP_producer": {
            "profile": "hepta.hia.agent.typed-scalar-workspace-elf.v1",
            "input_format": MCP_FORMAT, "core_schemas": ["hepta.hia.program.v8"],
            "targets": [TARGET], "kinds": ["executable"],
            "operator_selection_required": True, "resource_modules_supported": False,
            "generated_program_executed": False,
            "interface_check_owner": "hosted exact contracts over the selected HIA graph observation",
        },
        "MCP_import": {
            "format": "module-workspace-json.v1",
            "producer_profile": "hepta.hia.agent.typed-scalar-workspace-elf.v1",
            "operator_selection_required": True, "compile_only": True,
            "target": TARGET, "max_modules": 64,
            "native_entries_per_build": "one graph, one object per module, one linker",
            "outer_wrapper_and_legacy_projection_retained": True,
            "whole_native_delivery_qualified": False,
        },
        "existing_typed_producer_format_changed": False,
        "interface_record_grants_execution_authority": False,
        "backend_refinement_proved": False, "whole_language_self_hosted": False,
    }


def _signature(function):
    """Erase formal spelling only after actual Core admission established it."""
    positions = {p["name"]: index for index, p in enumerate(function["params"])}
    return {"params": [p["type"] for p in function["params"]],
            "results": list(function["returns"]), "effects": sorted(function["effects"]),
            "return_loans": [None if origin is None else positions[origin]
                             for origin in function.get("return_loans", [None] * len(function["returns"]))]}


def _checked_signature(row, schema, *, source_path=None):
    # List-shape refusal priority is part of the interface's diagnostic contract.
    for field in _SIGNATURE_FIELDS:
        _require_source(type(row[field]) is list, "signature " + field + " must be a list",
                        paths=(_source_path(source_path, field),))
    _require_source(all(type(t) is str and t in TYPES for t in row["params"] + row["results"]),
             "signature type is outside primitive Core",
             paths=lambda: (_source_path(source_path, field, index)
                            for field in ("params", "results")
                            for index, typ in enumerate(row[field])
                            if type(typ) is not str or typ not in TYPES))
    effects = row["effects"]
    _require_source(all(type(e) is str and e in EFFECTS for e in effects)
             and len(effects) == len(set(effects)), "unknown or repeated signature effect",
             paths=(_source_path(source_path, "effects"),))
    _require_source(len(row["return_loans"]) == len(row["results"]),
             "return_loans must contain one entry per result",
             paths=(_source_path(source_path, "return_loans"),),
             related_paths=(_source_path(source_path, "results"),))
    for index, (typ, origin) in enumerate(zip(row["results"], row["return_loans"])):
        if typ in {"readbuf", "mutbuf"}:
            _require_source(schema in {"hepta.hia.program.v8", "hepta.hia.program.v9"}
                     and type(origin) is int and 0 <= origin < len(row["params"])
                     and row["params"][origin] in {"readbuf", "mutbuf"}
                     and (typ != "mutbuf" or row["params"][origin] == "mutbuf"),
                     "borrowed result requires a compatible zero-based loan parameter position",
                     paths=(_source_path(source_path, "return_loans", index),),
                     related_paths=(_source_path(source_path, "results", index),
                                    _source_path(source_path, "params")))
        else:
            _require_source(origin is None, "nonloan result requires a null return_loans entry",
                            paths=(_source_path(source_path, "return_loans", index),),
                            related_paths=(_source_path(source_path, "results", index),))
    return {"params": list(row["params"]), "results": list(row["results"]),
            "effects": sorted(effects), "return_loans": list(row["return_loans"])}


def _interface(value, *, source_path=None):
    _keys(value, {"schema", "namespace", "core_schema", "targets", "imports", "exports"}, "module interface",
          source_path=source_path)
    _require_source(value["schema"] == INTERFACE_SCHEMA, "explicit module-interface.v1 required",
                    paths=(_source_path(source_path, "schema"),))
    _ident_source(value["namespace"], "module namespace",
                  source_path=_source_path(source_path, "namespace"))
    schema = value["core_schema"]
    _require_source(type(schema) is str and schema in PRIMITIVE_SCHEMAS, "primitive Core schema required",
                    paths=(_source_path(source_path, "core_schema"),))
    targets = _targets(value["targets"], source_path=_source_path(source_path, "targets"))
    _require_source(type(value["imports"]) is list and type(value["exports"]) is list,
             "module imports and exports must be lists",
             paths=lambda: [_source_path(source_path, field) for field in ("imports", "exports")
                            if type(value[field]) is not list])
    imports, exports = [], []
    for index, row in enumerate(value["imports"]):
        _keys(row, _SIGNATURE | {"alias", "namespace", "symbol"}, "import contract",
              source_path=_source_path(source_path, "imports", index))
        for field in ("alias", "namespace", "symbol"):
            _ident_source(row[field], "import " + field,
                          source_path=_source_path(source_path, "imports", index, field))
        imports.append({key: row[key] for key in ("alias", "namespace", "symbol")}
                       | _checked_signature(row, schema,
                                            source_path=_source_path(source_path, "imports", index)))
    for index, row in enumerate(value["exports"]):
        _keys(row, _SIGNATURE | {"symbol"}, "export contract",
              source_path=_source_path(source_path, "exports", index))
        _ident_source(row["symbol"], "export symbol",
                      source_path=_source_path(source_path, "exports", index, "symbol"))
        exports.append({"symbol": row["symbol"], **_checked_signature(
            row, schema, source_path=_source_path(source_path, "exports", index))})
    return {"schema": INTERFACE_SCHEMA, "namespace": value["namespace"], "core_schema": schema,
            "targets": targets, "imports": imports, "exports": exports}


def describe_module_interface(program, *, exports, targets):
    """Describe selected module-visible functions of a closed admitted Core.

    Module visibility is separate from foreign ABI exports. Open imported
    modules must use adapt_workspace_interfaces so the native graph resolves
    their actual definitions before any signatures are described.
    """
    selected_targets = _targets(targets)
    checked = verify_program(program)
    _require(checked.structured_bytes is None, "module interfaces require explicit primitive Core")
    document = checked.as_dict()
    _require(type(exports) is list and all(type(name) is str for name in exports)
             and len(exports) == len(set(exports)), "explicit distinct export names required")
    functions = {fn["name"]: fn for fn in document["functions"]}
    _require(all(name in functions for name in exports), "export is absent from admitted Core")
    return {"schema": INTERFACE_SCHEMA, "namespace": document["module"],
            "core_schema": document["schema"], "targets": selected_targets, "imports": [],
            "exports": [{"symbol": name, **_signature(functions[name])} for name in exports]}


def validate_module_interface(program, interface):
    """Check a closed module declaration against real admitted Core bodies."""
    frozen, raw = _freeze(interface)
    contract = _interface(frozen)
    _require(not contract["imports"], "open imports require native workspace linking")
    checked = verify_program(program)
    actual = describe_module_interface(checked, exports=[row["symbol"] for row in contract["exports"]],
                                       targets=contract["targets"])
    _require(contract == actual, "declared closed-module interface differs from admitted Core",
             "E_HIA_MODULE_CONTRACT")
    return {"schema": "hepta.hia.module-interface-validation.v1", "status": "VERIFIED_INTERFACE",
            "core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
            "interface_sha256": sha256(_wire(contract)).hexdigest(),
            "interface_input_sha256": sha256(raw).hexdigest(), "interface": contract,
            "whole_core_admission_checked": True, "backend_refinement_proved": False,
            "execution_authority_granted": False}


class _GraphObservation:
    """Retain the same native invocation used by the existing materializer."""
    def __init__(self, native):
        _require(isinstance(native, NativeCoreModuleGraph),
                 "an explicit existing NativeCoreModuleGraph is required")
        self.native = native
        self.image_sha256 = native.image_sha256
        self.packet = self.result = None

    def run(self, packet):
        _require(self.packet is None, "native graph must run exactly once for this link")
        self.packet = packet
        self.result = self.native.run(packet)
        _require(self.native.image_sha256 == self.image_sha256, "native graph selection changed")
        return self.result


def _resolve(workspace, native, *, include_provenance=False):
    document, raw = _freeze(workspace)
    observation = _GraphObservation(native)
    options = {"include_provenance": True} if include_provenance else {}
    try:
        checked, receipt = _link_legacy_workspace(document, native=observation, **options)
    except HIAProgramRejected as error:
        _bind_workspace_input(error, raw, document['schema'])
        raise
    # The original linker has already checked every count, target index,
    # public export and result-header field and admitted the complete Core.
    _, nm, _, ni, *_ = struct.unpack_from("<10Q", observation.packet)
    targets = struct.unpack_from("<" + str(ni) + "Q", observation.result, 64 + 8 * nm)
    receipt = {**receipt, "native_graph_input_sha256": sha256(observation.packet).hexdigest(),
               "native_graph_result_sha256": sha256(observation.result).hexdigest()}
    return document, checked, receipt, targets


def _resolved_interfaces(document, checked, graph, targets, target):
    functions = checked.as_dict()["functions"]
    rows = graph["function_names"]
    _require(len(rows) == len(functions)
             and all(row["linked_name"] == fn["name"] for row, fn in zip(rows, functions)),
             "native function indexes differ from the admitted Core inventory")
    by_module = [{} for _ in document["modules"]]
    for index, row in enumerate(rows):
        by_module[row["module_index"]][row["source_name"]] = functions[index]
    interfaces, bindings, cursor = [], [], 0
    for module_index, module in enumerate(document["modules"]):
        core = module["core"]
        imports = []
        for imported in module["imports"]:
            function_index = targets[cursor]
            cursor += 1
            resolved = rows[function_index]
            namespace = document["modules"][resolved["module_index"]]["core"]["module"]
            _require(namespace == imported["module"] and resolved["source_name"] == imported["symbol"],
                     "native graph target differs from the supplied import declaration")
            signature = _signature(functions[function_index])
            imports.append({"alias": imported["alias"], "namespace": namespace,
                            "symbol": resolved["source_name"], **signature})
            bindings.append({"namespace": core["module"], "alias": imported["alias"],
                             "provider_namespace": namespace, "symbol": resolved["source_name"],
                             "native_function_index": function_index,
                             "linked_name": resolved["linked_name"],
                             "signature_sha256": sha256(_wire(signature)).hexdigest()})
        interfaces.append({"schema": INTERFACE_SCHEMA, "namespace": core["module"],
            "core_schema": core["schema"], "targets": [target], "imports": imports,
            "exports": [{"symbol": name, **_signature(by_module[module_index][name])}
                        for name in module["exports"]]})
    return interfaces, bindings


def adapt_workspace_interfaces(workspace, *, native, target):
    """Explicitly describe an old workspace after native graph and Core checks.

    These inferred contracts describe the current providers. They are not an
    independently supplied consumer requirement. Callers may retain/review the
    wrapper and subsequently submit it to link_module_workspace.
    """
    _target(target)
    document, checked, graph, targets = _resolve(workspace, native)
    interfaces, bindings = _resolved_interfaces(document, checked, graph, targets, target)
    wrapper = {"schema": WORKSPACE_SCHEMA, "target": target, "entry": document["entry"],
               "modules": [{"core": module["core"], "interface": interface}
                           for module, interface in zip(document["modules"], interfaces)]}
    return wrapper, {"schema": "hepta.hia.module-interface-adapter.v1",
                     "legacy_workspace_sha256": graph["workspace_sha256"],
                     "typed_workspace_sha256": sha256(_wire(wrapper)).hexdigest(),
                     "linked_core_sha256": checked.sha256, "graph": graph,
                     "imports": bindings, "contracts_inferred_from_actual_providers": True,
                     "independent_consumer_requirements_proved": False,
                     "execution_authority_granted": False}


def _adapt_typed(workspace, target):
    value, raw = _freeze(workspace)
    mapped = _source_diagnostics_active(raw)
    _keys(value, {"schema", "target", "entry", "modules"}, "typed module workspace",
          source_path="" if mapped else None)
    _require_source(value["schema"] == WORKSPACE_SCHEMA, "explicit module-workspace.v1 required",
                    paths=("/schema",) if mapped else ())
    _require_source(type(value["target"]) is str and value["target"] == target,
             "workspace target differs from explicit selected target", "E_HIA_MODULE_TARGET",
             paths=("/target",) if mapped else ())
    _require_source(type(value["modules"]) is list and 1 <= len(value["modules"]) <= 1024,
             "module count exceeds existing native graph profile", paths=("/modules",) if mapped else ())
    interfaces, modules = [], []
    for index, item in enumerate(value["modules"]):
        path = f"/modules/{index}" if mapped else None
        _keys(item, {"core", "interface"}, "typed module", source_path=path)
        contract = _interface(item["interface"], source_path=_source_path(path, "interface"))
        _require_source(target in contract["targets"], "selected target is outside module interface",
                 "E_HIA_MODULE_TARGET", paths=(_source_path(path, "interface", "targets"),),
                 related_paths=("/target",))
        core = item["core"]
        _require_source(type(core) is dict and core.get("module") == contract["namespace"]
                 and core.get("schema") == contract["core_schema"],
                 "module namespace/Core schema differs from its interface", "E_HIA_MODULE_CONTRACT",
                 paths=lambda: [
                     _source_path(path, "interface", field)
                     for field, core_field in (("namespace", "module"), ("core_schema", "schema"))
                     if type(core) is not dict or core.get(core_field) != contract[field]],
                 related_paths=(_source_path(path, "core"),))
        interfaces.append(contract)
        modules.append({"core": core,
                        "imports": [{"alias": row["alias"], "module": row["namespace"],
                                     "symbol": row["symbol"]} for row in contract["imports"]],
                        "exports": [row["symbol"] for row in contract["exports"]]})
    return {"schema": LEGACY_WORKSPACE_SCHEMA, "entry": value["entry"], "modules": modules}, interfaces, raw


def _link_module_workspace_with_projection(workspace, *, native, target,
                                           include_provenance=False):
    """Link exact typed contracts through the existing native graph and Core.

    All target declarations are checked before executing the graph. Supplied
    interfaces are compared with the resolved admitted functions of that one
    invocation, including unused imports and module-visible private ABI loans.
    """
    _require(type(include_provenance) is bool, "include_provenance must be a bool")
    _target(target)
    legacy, required, raw = _adapt_typed(workspace, target)
    checked, report = _link_adapted_workspace(
        legacy, required, raw, native=native, target=target,
        include_provenance=include_provenance)
    # Retain exactly the deterministic bytes consumed by the original graph
    # materializer. The outer module document has a different source identity.
    # Both installed production and the public API use this same invocation;
    # the adapter must not resolve imports a second time.
    projection = bounded_json_wire(legacy, MAX_BYTES)
    _require(sha256(projection).hexdigest() == report["legacy_workspace_sha256"],
             "deterministic workspace projection differs from the native graph input")
    return checked, report, projection


def _link_adapted_workspace(legacy, required, raw, *, native, target,
                            include_provenance=False):
    """One shared linking/admission path, also used by source-map callers."""
    mapped = _source_diagnostics_active(raw)
    _require(type(include_provenance) is bool, "include_provenance must be a bool")
    try:
        document, checked, graph, targets = _resolve(
            legacy, native, include_provenance=include_provenance)
    except HIAProgramRejected as error:
        _bind_workspace_input(error, raw, WORKSPACE_SCHEMA)
        raise
    actual, bindings = _resolved_interfaces(document, checked, graph, targets, target)
    for module_index, (declared, observed) in enumerate(zip(required, actual)):
        for section in ("imports", "exports"):
            path = f"/modules/{module_index}/interface/{section}"
            _require_source(len(declared[section]) == len(observed[section]),
                     "declared and resolved interface inventories differ", "E_HIA_MODULE_CONTRACT",
                     paths=(path,) if mapped else ())
            for index, (expected, found) in enumerate(zip(declared[section], observed[section])):
                differences = sorted(key for key in expected if expected[key] != found[key])
                _require_source(not differences,
                         declared["namespace"] + " " + section + "[" + str(index) + "] differs in "
                         + ", ".join(differences), "E_HIA_MODULE_CONTRACT",
                         paths=lambda: _different_contract_paths(path + "/" + str(index),
                                                                 expected, found, differences) if mapped else (),
                         related_paths=lambda: _resolved_contract_paths(
                             document, graph, targets, module_index, section, index, differences,
                             expected, found) if mapped else ())
    report = {"schema": "hepta.hia.module-interface-link.v1", "status": "VERIFIED_UNPUBLISHED",
              "target": target, "workspace_schema": WORKSPACE_SCHEMA,
              "workspace_input_sha256": sha256(raw).hexdigest(),
              "interface_sha256": sha256(_wire(required)).hexdigest(),
              "legacy_workspace_sha256": graph["workspace_sha256"],
              "linked_core_sha256": checked.sha256, "interfaces": required,
              "imports": bindings, "graph": graph,
              "claims": {"native_graph_resolution_used": True, "whole_core_admission_checked": True,
                         "declared_module_contracts_checked": True, "target_contracts_checked": True,
                         "returned_loan_parameter_positions_checked": True,
                         "old_workspace_wire_changed": False, "fallback_used": False,
                         "backend_refinement_proved": False, "execution_authority_granted": False,
                         "MCP_available": False, "whole_language_self_hosted": False}}
    if include_provenance:
        origin = graph.pop("structural_origin")
        # Projection preserves the Core arrays, but its JSON input is different.
        report["structural_origin"] = {
            **origin, "source_schema": WORKSPACE_SCHEMA,
            "workspace_input_sha256": sha256(raw).hexdigest(),
        }
    return checked, report


def link_module_workspace(workspace, *, native, target, include_provenance=False):
    """Check declared contracts with one native graph and whole-Core admission."""
    checked, report, _projection = _link_module_workspace_with_projection(
        workspace, native=native, target=target, include_provenance=include_provenance)
    return checked, report


def module_workspace_projection(workspace, *, target):
    """Project explicit wrapper data; this does not admit its contracts."""
    legacy, interfaces, raw = _adapt_typed(workspace, _target(target))
    return _wire(legacy), interfaces, raw


def _same_retained_value_types(left, right):
    """Add corresponding value-type identity after the existing equality.

    This is not JSON serialization: no aggregate byte limit is introduced.
    Same-type scalar equality remains the original comparison, including
    -0.0 == 0.0. Iterator frames and visited container pairs avoid recursion
    and repeated traversal of shared retained metadata.
    """
    frames = [iter(((left, right),))]
    seen = set()
    while frames:
        try:
            first, second = next(frames[-1])
        except StopIteration:
            frames.pop()
            continue
        kind = type(first)
        if kind is not type(second):
            return False
        if kind is dict:
            children = zip(first.values(), map(second.__getitem__, first))
        elif kind is list or kind is tuple:
            children = zip(first, second)
        else:
            continue
        pair = (id(first), id(second))
        if pair in seen:
            continue
        seen.add(pair)
        frames.append(iter(children))
    return True


def check_module_workspace_receipt(workspace, canonical, graph, report, *, target):
    """Check retained original evidence without invoking a native owner.

    The Agent retains the report as its own immutable artifact. These checks
    do not authenticate arbitrary reports or create a fresh native observation.
    """
    legacy, required, raw = _adapt_typed(workspace, _target(target))
    legacy_raw = _wire(legacy)
    checked = verify_program(canonical)
    _require(checked.canonical_bytes == canonical, "retained module Core is not canonical")
    _keys(report, {"schema", "status", "target", "workspace_schema", "workspace_input_sha256",
                   "interface_sha256", "legacy_workspace_sha256", "linked_core_sha256",
                   "interfaces", "imports", "graph", "claims"}, "module link receipt")
    observed_graph = report["graph"]
    _require(type(observed_graph) is dict and type(graph) is dict,
             "module graph receipt must be an object")
    graph_hashes = {"native_graph_input_sha256", "native_graph_result_sha256"}
    retained_graph = {k: v for k, v in observed_graph.items() if k not in graph_hashes}
    _require(set(observed_graph) == set(graph) | graph_hashes
             and retained_graph == graph
             and _same_retained_value_types(retained_graph, graph),
             "module receipt differs from the retained original graph")
    from .hia_core_module_graph_native import encode_workspace
    packet, _, _, _, _ = encode_workspace(legacy_raw)
    _require(observed_graph["native_graph_input_sha256"] == sha256(packet).hexdigest(),
             "module graph input differs from the deterministic wrapper projection")
    result_hash = observed_graph["native_graph_result_sha256"]
    _require(type(result_hash) is str and len(result_hash) == 64
             and all(c in "0123456789abcdef" for c in result_hash), "invalid original graph result hash")
    imports = report["imports"]
    expected_imports = sum(len(module["imports"]) for module in legacy["modules"])
    _require(type(imports) is list and len(imports) == expected_imports,
             "module receipt import inventory differs")
    targets = []
    function_count = len(checked.as_dict()["functions"])
    for row in imports:
        _require(type(row) is dict and type(row.get("native_function_index")) is int
                 and 0 <= row["native_function_index"] < function_count,
                 "invalid retained native import index")
        targets.append(row["native_function_index"])
    actual, bindings = _resolved_interfaces(legacy, checked, observed_graph, targets, target)
    # The receipt retains every declared target. Observed function contracts
    # describe this explicitly selected target; no other field is projected.
    selected_contracts = [{**row, "targets": [target]} for row in required]
    _require(actual == selected_contracts and bindings == imports,
             "retained module contracts differ from the original admitted functions", "E_HIA_MODULE_CONTRACT")
    expected = {"schema": "hepta.hia.module-interface-link.v1", "status": "VERIFIED_UNPUBLISHED",
                "target": target, "workspace_schema": WORKSPACE_SCHEMA,
                "workspace_input_sha256": sha256(raw).hexdigest(),
                "interface_sha256": sha256(_wire(required)).hexdigest(),
                "legacy_workspace_sha256": sha256(legacy_raw).hexdigest(),
                "linked_core_sha256": checked.sha256, "interfaces": required,
                "imports": bindings, "graph": observed_graph,
                "claims": {"native_graph_resolution_used": True, "whole_core_admission_checked": True,
                           "declared_module_contracts_checked": True, "target_contracts_checked": True,
                           "returned_loan_parameter_positions_checked": True,
                           "old_workspace_wire_changed": False, "fallback_used": False,
                           "backend_refinement_proved": False, "execution_authority_granted": False,
                           "MCP_available": False, "whole_language_self_hosted": False}}
    _require(report == expected and _same_retained_value_types(report, expected),
             "retained module link receipt does not bind its exact inputs")
    return legacy_raw


def _module_build_selection(target, kind, linker):
    _target(target)
    _require(type(kind) is str and kind in {"object", "shared"}, "object or shared output required")
    if target == AARCH64_TARGET:
        _require(kind == "object", "Linux AArch64 module builds support only object output",
                 "E_HIA_MODULE_TARGET")
        _require(type(linker) is str and linker == "ld",
                 "Linux AArch64 object emission does not accept a linker selection",
                 "E_HIA_MODULE_TARGET")


def _module_build_deadline(target, kind, timeout_seconds, *, linker="ld"):
    _module_build_selection(target, kind, linker)
    _require(type(timeout_seconds) in (int, float) and math.isfinite(timeout_seconds)
             and 0 < timeout_seconds <= 300, "build timeout must be in (0,300] seconds")
    return time.monotonic() + timeout_seconds


def _build_linked_module(checked, interfaces, output, *, target, kind, linker, deadline):
    """Emit an already admitted snapshot without resolving its imports again."""
    remaining = deadline - time.monotonic()
    _require(remaining > 0, "build deadline exhausted after interface validation")
    if target == AARCH64_TARGET:
        from .hia_program_aarch64_direct import emit_program_aarch64_direct, compile_program_aarch64_direct
        image = emit_program_aarch64_direct(checked, target=target)
    else:
        from .hia_program_native import emit_program_machine, compile_program_machine
        image = emit_program_machine(checked, target=target)
    _require(image.core_sha256 == checked.sha256, "direct emitter received another Core")
    remaining = deadline - time.monotonic()
    _require(remaining > 0, "build deadline exhausted after direct emission")
    if target == AARCH64_TARGET:
        built = compile_program_aarch64_direct(image, program=checked, output=output,
                                               kind=kind, target=target, deadline=deadline)
    else:
        built = compile_program_machine(image, program=checked, output=output, kind=kind,
                                        linker=linker, timeout_seconds=remaining)
    _require(built["core_sha256"] == checked.sha256, "direct backend built another Core")
    return {"schema": "hepta.hia.module-interface-build.v1", "status": "VERIFIED_CORE_DIRECT_BUILD",
            "target": target, "kind": kind, "interfaces": interfaces, "native": built,
            "binding": {"linked_core_sha256": checked.sha256,
                        "interface_sha256": interfaces["interface_sha256"],
                        "workspace_input_sha256": interfaces["workspace_input_sha256"],
                        "native_graph_image_sha256": interfaces["graph"]["native_image_sha256"],
                        "object_sha256": built["object_sha256"], "artifact_sha256": built["artifact_sha256"]},
            "claims": {"module_contracts_checked": True, "exact_linked_core_built": True,
                       "direct_machine_code": True, "llvm_codegen_used": False,
                       "fallback_used": False, "backend_refinement_proved": False,
                       "generated_program_executed": False, "MCP_available": False}}


def _module_continuation_selection(target, kind, linker, *, backend,
                                   manifest, manifest_sha256):
    """Validate explicit compilation authority before the native graph runs."""
    _require(type(backend) is str and backend in {"native", "selfhost"},
             "explicit native or selfhost module backend required", "E_HIA_MODULE_BACKEND")
    if backend == "native":
        _require(manifest is None and manifest_sha256 is None,
                 "compiler manifest selection requires the selfhost module backend",
                 "E_HIA_MODULE_BACKEND")
        selected_linker = "ld" if linker is _DEFAULT_MODULE_LINKER else linker
        _module_build_selection(target, kind, selected_linker)
        return selected_linker
    _target(target)
    _require(target == TARGET and type(kind) is str and kind == "object",
             "selfhost module continuation supports only Linux x86-64 object output",
             "E_HIA_MODULE_TARGET")
    _require(linker is _DEFAULT_MODULE_LINKER or linker is None,
             "selfhost module object emission does not accept an external linker",
             "E_HIA_MODULE_BACKEND")
    from pathlib import Path
    from .hia_program_selfhost import _digest, _path, _require_host
    _require(isinstance(manifest, (str, Path)) and Path(manifest).is_absolute()
             and _digest(manifest_sha256),
             "an explicit absolute compiler manifest and lowercase SHA256 are required",
             "E_HIA_MODULE_SELFHOST_PIN")
    _path(manifest)
    _require_host()
    return None


def _module_continuation_deadline(target, kind, timeout_seconds, *, linker,
                                  backend, manifest, manifest_sha256):
    if backend == "native":
        selected_linker = _module_continuation_selection(
            target, kind, linker, backend=backend, manifest=manifest,
            manifest_sha256=manifest_sha256)
        return (_module_build_deadline(target, kind, timeout_seconds,
                                       linker=selected_linker), selected_linker)
    # Selection, one graph call, complete Core checks, compilation and native
    # publication share this clock. The compiler must not start a fresh budget.
    started = time.monotonic()
    _require(type(timeout_seconds) in (int, float) and math.isfinite(timeout_seconds)
             and 0 < timeout_seconds <= 300, "build timeout must be in (0,300] seconds")
    selected_linker = _module_continuation_selection(
        target, kind, linker, backend=backend, manifest=manifest,
        manifest_sha256=manifest_sha256)
    deadline = started + timeout_seconds
    _require(time.monotonic() < deadline, "build deadline exhausted during selection")
    return deadline, selected_linker


def _build_linked_module_selfhost(checked, interfaces, output, *, target,
                                 manifest, manifest_sha256, deadline):
    """Pass the entire admitted object to the original pinned HIA compiler."""
    from .hia_program_selfhost import _build_program_selfhost_until
    core_sha256 = checked.sha256
    _require(sha256(checked.canonical_bytes).hexdigest() == core_sha256,
             "complete linked Core identity differs before selfhost continuation")
    _require(time.monotonic() < deadline, "build deadline exhausted after interface validation")
    built = _build_program_selfhost_until(
        checked, output, manifest=manifest, manifest_sha256=manifest_sha256,
        deadline=deadline, target=target, kind="object",
        expected_core_sha256=core_sha256)
    _require(built["core_sha256"] == core_sha256,
             "selfhost compiler built another complete linked Core")
    return {
        "schema": "hepta.hia.module-interface-selfhost-build.v1",
        "status": "VERIFIED_CORE_SELFHOST_BUILD", "backend": "selfhost",
        "target": target, "kind": "object", "interfaces": interfaces, "native": built,
        "binding": {
            "linked_core_sha256": core_sha256,
            "interface_sha256": interfaces["interface_sha256"],
            "workspace_input_sha256": interfaces["workspace_input_sha256"],
            "native_graph_image_sha256": interfaces["graph"]["native_image_sha256"],
            "object_sha256": built["object_sha256"], "artifact_sha256": built["artifact_sha256"],
            "compiler_manifest_sha256": built["compiler_manifest_sha256"],
            "compiler_executable_sha256": built["compiler_executable_sha256"],
        },
        "claims": {
            "module_contracts_checked": True, "exact_linked_core_built": True,
            "original_selfhost_core_admission_called": True,
            "native_graph_receipt_retained": True,
            "direct_machine_code": True, "python_emitter_used": False,
            "llvm_codegen_used": False, "external_linker_used": False,
            "module_adapter_inlining_used": False, "fallback_used": False,
            "source_map_emitted": False, "machine_map_emitted": False,
            "backend_refinement_proved": False, "generated_program_executed": False,
            "MCP_available": False, "whole_language_self_hosted": False,
        },
    }


def build_module_workspace(workspace, output, *, native, target, kind="object",
                           linker=_DEFAULT_MODULE_LINKER, timeout_seconds=60,
                           backend="native", manifest=None, manifest_sha256=None):
    """Build one interface-checked Core with an explicitly selected backend.

    The default direct route is unchanged. The optional selfhost route requires
    an independent compiler manifest and emits only its bounded x86-64 object
    profile. Original imports, effects and returned loans remain checked by the
    same graph and whole-Core path. Neither route authorizes target execution.
    """
    deadline, selected_linker = _module_continuation_deadline(
        target, kind, timeout_seconds, linker=linker, backend=backend,
        manifest=manifest, manifest_sha256=manifest_sha256)
    checked, interfaces = link_module_workspace(workspace, native=native, target=target)
    if backend == "selfhost":
        return _build_linked_module_selfhost(
            checked, interfaces, output, target=target, manifest=manifest,
            manifest_sha256=manifest_sha256, deadline=deadline)
    return _build_linked_module(checked, interfaces, output, target=target, kind=kind,
                                linker=selected_linker, deadline=deadline)
