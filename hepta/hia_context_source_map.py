"""Complete metadata from explicit, already owned source-map contexts.

Native v4 consumes only its live decoder arena. Module mapping consumes the
same graph receipt and original wrapper positions. Mac mapping is explicitly
reference metadata inside a separately validated execution selection; it never
compiles or executes the mapped program. None of these records grants authority.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json

from .hia_complete_source_map import (
    SCHEMA, MAX_MAP_BYTES, MAX_MAP_RECORDS, CompleteSourceMapUnavailable,
    _Graph, _SemanticIndex, _positioned_json_tokens, _join_direct,
    _wire, _need, _lookup, _token_id, _semantic_id, _span,
    _require_reference_source_map,
)
from .hia_program import VerifiedProgram
from .hia_schema import PRIMITIVE_SCHEMAS
from .hia_source_map import _source_name


def context_source_map_profile():
    """The same declaration is projected through the language registry."""
    from .hia_module_interface import MAX_BYTES, MCP_FORMAT, TARGETS, _MAX_INTERFACE_DIAGNOSTIC_PATHS
    return {
        "schema": "hepta.hia.context-complete-source-map-profile.v1",
        "map_schema": SCHEMA,
        "default_hosted_selection_guard_changed": False,
        "native_intake": {
            "owner_profile": "hepta.hia.program.arm64-scalar-hia-lowering-object.v4",
            "sdk_entry": "hepta.hia_core_api.complete_map_for_live_core_intake",
            "input_format": "core-json",
            "primitive_schemas": sorted(PRIMITIVE_SCHEMAS),
            "same_verified_object_and_live_arena_required": True,
            "raw_replay": False, "additional_native_owner": False,
            "closed_or_v3_intake_supported": False,
            "composite_or_assembly_supported": False,
        },
        "macos_execution_context": {
            "sdk_entry": "hepta.hia_core_api.verify_macos_core_with_complete_map",
            "cli_entry": "hia source-map --context macos-execution",
            "cli_context": "macos-execution",
            "cli_required_options": ["--macos-clang", "--macos-sdk"],
            "cli_creates_explicit_scope_from_unselected_entry": True,
            "cli_scope": "primitive JSON metadata only; no target compilation or execution",
            "mcp_entry": None,
            "default_verify_source_with_map_accepts_selection": False,
            "input_format": "core-json",
            "primitive_schemas": sorted(PRIMITIVE_SCHEMAS),
            "metadata_owner": "explicit reference JSON positions and original Core verification",
            "actual_current_mac_selection_required": True,
            "compiler_identity_checked_before_and_after": True,
            "compilation_or_execution_performed": False,
            "composite_or_assembly_supported": False,
        },
        "module_workspace": {
            "sdk_entry": "hepta.hia_core_api.link_module_workspace_with_complete_map",
            "validation_entry": "hepta.hia_core_api.validate_module_complete_source_map",
            "input_format": MCP_FORMAT,
            "max_source_bytes": MAX_BYTES,
            "targets": sorted(TARGETS),
            "cli": {
                "action": "module-source-map",
                "description": (
                    "Map original module JSON and its explicit interfaces through one "
                    "selected native module graph and the existing whole-Core checks. "
                    "The mapped program is neither compiled nor executed."
                ),
                "required_options": ["--graph-manifest", "--target"],
                "optional_options": ["--output"],
                "position_owner": "unselected hosted JSON positions",
                "graph_selection": "explicit existing native module graph manifest",
                "selected_native_cli_precedence": True,
                "selected_producer_fallback": False,
                "output": "complete non-executable map; new output path only",
            },
            "native_graph_invocations": 1,
            "same_link_receipt_and_original_positions_required": True,
            "name_resolution": "actual graph function inventory; no generated-name decoding",
            "contract_locations": ["params", "results", "effects", "return_loans", "targets"],
            "interface_refusals": {
                "schema": "hepta.hia.module-interface-diagnostic.v1",
                "source_paths": "original wrapper JSON pointers from the refusing check",
                "coordinates": "same captured original position arena; no parser or graph replay",
                "sdk_cli_mcp_preserve_module_error_code": True,
                "unmapped_api_exception_shape_changed": False,
                "refusal_paths_per_role_limit": _MAX_INTERFACE_DIAGNOSTIC_PATHS,
                "truncated_path_inventory_explicit": True,
                "unavailable_positions": "original refusal retained with explicit unavailable metadata",
                "object_shape_refusals": "the original containing object; missing fields are not invented",
                "identifier_refusals": {
                    "code": "E_HIA_NAME", "schema": "hepta.hia.core-diagnostic.v1",
                    "fields": ["module namespace", "import alias", "import namespace",
                               "import symbol", "export symbol"],
                    "exception_type_changed": False,
                },
                "core_admission_claimed": False,
            },
            "additional_native_owner": False,
            "typed_mcp_uses_existing_hosted_positions": True,
        },
        "max_map_bytes": MAX_MAP_BYTES, "max_map_records": MAX_MAP_RECORDS,
        "fallback_after_selection": False, "scope_reset": False,
        "canonical_core_changed": False, "mapping_grants_admission": False,
        "mapping_grants_execution": False, "machine_locations": False,
    }


def _finish(graph, checked, raw, document, source_name, source_format, owner):
    graph.close()
    inventory = {}
    for row in graph.nodes:
        key = row["domain"] + ":" + row["kind"]
        inventory[key] = inventory.get(key, 0) + 1
    result = {
        "schema": SCHEMA, "source_format": source_format,
        "source_name": _source_name(source_name),
        "source_sha256": sha256(raw).hexdigest(), "source_bytes": len(raw),
        "input_schema": document["schema"],
        "core_schema": _lookup(document, "/schema"),
        "canonical_input_sha256": sha256(_wire(document)).hexdigest(),
        "core_sha256": sha256(checked.canonical_bytes).hexdigest(),
        "columns": "one-based Unicode code points; exclusive end; CRLF is one newline",
        "byte_offsets": "zero-based original UTF-8; exclusive end",
        "identity_scope": "source_sha256 and core_sha256; paths never identify another input",
        "token_inventory": "all JSON value and object-key tokens",
        "inventory": inventory, "complete": True,
        "whole_core_admission_checked": True, "canonical_core_changed": False,
        "source_bytes_preserved": True, "mapping_grants_admission": False,
        "mapping_grants_execution": False, "machine_locations": False,
        "nodes": graph.nodes, "metadata_owner": deepcopy(owner),
    }
    _need(len(_wire(result)) <= MAX_MAP_BYTES,
          "complete source map exceeds its finite metadata budget")
    return result


def _primitive_map_from_positions(checked, raw, source_name, positioned, owner):
    """Private metadata projection, called only after the original admission."""
    if type(checked) is not VerifiedProgram or type(raw) is not bytes:
        raise TypeError("actual admitted Core and immutable original bytes are required")
    if (checked.structured_bytes is not None or positioned.wire != raw
            or positioned.source_sha256 != sha256(raw).hexdigest()
            or type(positioned.value) is not dict
            or positioned.value.get("schema") not in PRIMITIVE_SCHEMAS
            or _wire(positioned.value) != checked.canonical_bytes):
        raise ValueError("positions do not describe the same admitted primitive Core")
    document = positioned.value
    graph = _Graph()
    _positioned_json_tokens(graph, raw, document, positioned)
    _SemanticIndex(graph, document, "source")
    _SemanticIndex(graph, document, "core")
    _join_direct(graph)
    return _finish(graph, checked, raw, document, source_name, "core-json", owner)


def verify_macos_core_with_complete_map(raw, *, source_name="<memory>"):
    """Map primitive JSON using the explicit Mac scope, without invoking it."""
    if type(raw) is not bytes:
        raise TypeError("original immutable Core JSON bytes are required")
    from .hia_macos_scalar_scope import _SELECTED, MacOSScalarSelection
    selection = _SELECTED.get()
    if type(selection) is not MacOSScalarSelection:
        raise CompleteSourceMapUnavailable("an actual current Mac execution selection is required")
    _require_reference_source_map(macos_selection=selection)
    selection.check_selection()
    from .hia_core_api import verify_core
    checked = verify_core(raw, source_name=source_name)
    if checked.structured_bytes is not None:
        raise CompleteSourceMapUnavailable("explicit Mac metadata supports primitive Core JSON only")
    _require_reference_source_map(macos_selection=selection)
    from .hia_json_source_positions import source_positions
    positioned = source_positions(raw)
    mapping = _primitive_map_from_positions(checked, raw, source_name, positioned, {
        "kind": "macos-explicit-reference-metadata",
        "execution_selection": selection.mode,
        "compiler_or_target_invoked": False,
    })
    _require_reference_source_map(macos_selection=selection)
    selection.check_selection()
    return checked, mapping


def _complete_mapping_bytes_for_live_intake(intake, checked, raw, source_name):
    """Project metadata after admission while the original owner remains live."""
    positioned, source_positions = intake._complete_mapping_inputs(checked, raw)
    mapping = _primitive_map_from_positions(checked, raw, source_name, positioned, {
        "kind": "same-call-v4-native-position-arena",
        "native_intake_positions": source_positions,
        "additional_native_owner": False, "raw_replay": False,
    })
    payload = _wire(mapping)
    intake.check()
    return payload


def complete_map_for_live_core_intake(checked, raw, *, source_name="<memory>"):
    """Use only the actual same-call v4 owner; never reopen a completed intake."""
    from .hia_native_helpers import current_core_json_intake
    from .hia_core_json_source_map_intake import PositionedRawCoreArtifactIntake
    intake = current_core_json_intake()
    if type(intake) is not PositionedRawCoreArtifactIntake:
        raise CompleteSourceMapUnavailable("a live same-call v4 position intake is required")
    # These are immutable owned metadata bytes, not a replay of submitted JSON.
    return json.loads(_complete_mapping_bytes_for_live_intake(intake, checked, raw, source_name))


def _source_node(graph, path, kind, *, token=None, **fields):
    token = path if token is None else token
    identifier = _semantic_id("source", path)
    token_id = _token_id(token)
    if token_id not in graph.by_id:
        raise ValueError("module semantic node has no original source token")
    return graph.add({
        "id": identifier, "domain": "source", "kind": kind, "path": path,
        "token_id": token_id, "span": deepcopy(graph.by_id[token_id]["span"]),
        "coordinate_kind": "source", **fields,
    })


def _complete_mapping_for_module_link(checked, receipt, positioned, *, source_name, target):
    """Consume one actual link. This helper is not an alternative linker."""
    from .hia_module_source_map import _mapping_for_module_link
    from .hia_module_interface import (
        MCP_FORMAT, WORKSPACE_SCHEMA, _require, _interface, _signature, _target,
    )
    raw = positioned.wire
    legacy = _mapping_for_module_link(
        checked, receipt, positioned, source_name=source_name, target=target)
    document = positioned.value
    core = checked.as_dict()
    _require(checked.structured_bytes is None and document["schema"] == WORKSPACE_SCHEMA,
             "complete module mapping needs its same primitive link")
    declared = [_interface(module["interface"]) for module in document["modules"]]
    _require(_wire(declared) == _wire(receipt["interfaces"]),
             "module map interface inventory differs from its actual receipt")
    _require(receipt["target"] == document["target"] == _target(target),
             "module map target differs from its original declaration")
    names = receipt["graph"]["function_names"]
    source_functions = [
        (mi, fi, fn) for mi, module in enumerate(document["modules"])
        for fi, fn in enumerate(module["core"]["functions"])
    ]
    _require(len(names) == len(core["functions"]) == len(source_functions),
             "module map function inventory differs")
    prefixes, identities = {}, {}
    for index, ((mi, fi, original), name, linked) in enumerate(
            zip(source_functions, names, core["functions"])):
        _require(type(name["module_index"]) is int and name["module_index"] == mi
                 and name["source_name"] == original["name"]
                 and name["linked_name"] == linked["name"],
                 "module map has a foreign function origin")
        # Canonical bytes distinguish bool from int and include every body field.
        candidate = deepcopy(original)
        candidate["name"] = linked["name"]
        _require(len(candidate["blocks"]) == len(linked["blocks"]),
                 "module map block inventory differs")
        for block, emitted in zip(candidate["blocks"], linked["blocks"]):
            _require(len(block["ops"]) == len(emitted["ops"]),
                     "module map instruction inventory differs")
            for operation, actual in zip(block["ops"], emitted["ops"]):
                if operation["op"] == "call":
                    operation["attrs"]["function"] = actual["attrs"]["function"]
        _require(_wire(candidate) == _wire(linked),
                 "module map changed a field outside graph-selected names")
        prefixes[index] = "/modules/" + str(mi) + "/core/functions/" + str(fi)
        key = (document["modules"][mi]["core"]["module"], original["name"])
        _require(key not in identities, "module map repeated qualified function")
        identities[key] = index

    graph = _Graph()
    _positioned_json_tokens(graph, raw, document, positioned)
    before = len(graph.nodes)
    _SemanticIndex(graph, core, "core")
    core_rows = tuple(graph.nodes[before:])
    id_map = {"core:": "source:"}
    _source_node(graph, "", "program")
    graph.relation("module_link", "core:", "source:", transformation="typed_workspace_projection")
    entry_modules = [i for i, m in enumerate(document["modules"])
                     if m["core"]["module"] == document["entry"]]
    _require(len(entry_modules) == 1, "module entry namespace is not unique")
    entry_module = entry_modules[0]
    exports = declared[entry_module]["exports"]
    _require(len(exports) == len(core.get("exports", [])),
             "linked entry exports differ from the original interface")

    def original_path(path):
        if path.startswith("/functions/"):
            parts = path.split("/")
            return prefixes[int(parts[2])] + ("/" + "/".join(parts[3:]) if len(parts) > 3 else "")
        if path.startswith("/exports/"):
            index = int(path.split("/")[2])
            return "/modules/" + str(entry_module) + "/interface/exports/" + str(index) + "/symbol"
        raise ValueError("linked semantic path has no declared original origin")

    labels = {
        "function": "name", "block": "id", "instruction": "op", "terminator": "op",
        "parameter_declaration": "name", "value_definition": "name",
    }
    id_fields = ("function_id", "block_id", "at", "edge", "call", "contract_id",
                 "argument_id", "loan_contract_id", "use_id", "instruction_id")
    for row in core_rows:
        if row["domain"] == "core" and row["kind"] not in {"program", "module", "resource_transition"}:
            path = original_path(row["path"])
            id_map[row["id"]] = _semantic_id("source", path)
    for row in core_rows:
        if row["id"] not in id_map or row["id"] == "core:":
            continue
        path = original_path(row["path"])
        token = path + "/" + labels[row["kind"]] if row["kind"] in labels else path
        details = {k: deepcopy(v) for k, v in row.items()
                   if k not in {"id", "domain", "kind", "path"}}
        for field in id_fields:
            if field in details:
                _require(details[field] in id_map, "module relation has a foreign structural identity")
                details[field] = id_map[details[field]]
        if "name" in details:
            details["name"] = _lookup(document, token)
        identifier = _source_node(graph, path, row["kind"], token=token, **details)
        _require(identifier == id_map[row["id"]], "module source identity changed")
        graph.relation("module_link", row["id"], identifier,
                       transformation="actual_native_graph_inventory")
    for row in core_rows:
        if row["kind"] == "resource_transition":
            instruction = row["instruction_id"]
            _require(instruction in id_map, "module resource transition has no original instruction")
            graph.relation("module_link", row["id"], id_map[instruction],
                           transformation="resource_transition_at_original_instruction")
    for row in core_rows:
        if row["kind"] != "relation":
            continue
        _require(row["from"] in id_map and row["to"] in id_map,
                 "module semantic relation is missing a source endpoint")
        details = {k: deepcopy(v) for k, v in row.items()
                   if k not in {"id", "kind", "domain", "relation", "from", "to"}}
        for field in id_fields:
            if field in details:
                _require(details[field] in id_map, "module relation annotation has no source")
                details[field] = id_map[details[field]]
        graph.relation(row["relation"], id_map[row["from"]], id_map[row["to"]], **details)

    bindings = iter(receipt["imports"])
    for mi, module in enumerate(document["modules"]):
        prefix = "/modules/" + str(mi)
        namespace = module["core"]["module"]
        module_id = _source_node(graph, prefix + "/core/module", "module", name=namespace)
        graph.relation("module_link", "core:/module", module_id,
                       transformation="synthesized_module_namespace")
        _source_node(graph, prefix + "/core", "module_program", module_index=mi)
        interface_path = prefix + "/interface"
        interface_id = _source_node(graph, interface_path, "module_interface", namespace=namespace)
        target_id = "source:/target"
        if target_id not in graph.by_id:
            _source_node(graph, "/target", "target_contract", target=target)
        _require(target in module["interface"]["targets"],
                 "selected module target is not declared by its interface")
        for ti, observed_target in enumerate(module["interface"]["targets"]):
            node = _source_node(graph, interface_path + "/targets/" + str(ti),
                                "target_contract", target=observed_target)
            graph.relation("module_declared_target", node, interface_id,
                           declared_target=observed_target)
            if observed_target == target:
                graph.relation("module_target", node, target_id, interface_id=interface_id)
        for section in ("imports", "exports"):
            for ri, declaration in enumerate(module["interface"][section]):
                path = interface_path + "/" + section + "/" + str(ri)
                if section == "imports":
                    binding = next(bindings, None)
                    _require(type(binding) is dict and binding["namespace"] == namespace
                             and binding["alias"] == declaration["alias"]
                             and binding["provider_namespace"] == declaration["namespace"]
                             and binding["symbol"] == declaration["symbol"],
                             "module import binding differs from its original declaration")
                    function_index = binding["native_function_index"]
                    _require(type(function_index) is int and 0 <= function_index < len(names)
                             and identities.get((declaration["namespace"], declaration["symbol"])) == function_index
                             and binding["linked_name"] == names[function_index]["linked_name"],
                             "module import binding selected a foreign function")
                    token = path + "/alias"
                else:
                    function_index = identities[(namespace, declaration["symbol"])]
                    token = path + "/symbol"
                fn = core["functions"][function_index]
                signature = _signature(fn)
                observed_signature = {key: deepcopy(declaration[key]) for key in signature}
                observed_signature["effects"] = sorted(observed_signature["effects"])
                _require(_wire(signature) == _wire(observed_signature),
                         "module contract changed its admitted signature")
                if section == "imports":
                    _require(binding["signature_sha256"] == sha256(_wire(signature)).hexdigest(),
                             "module import signature digest differs")
                fp = "/functions/" + str(function_index)
                contract = _source_node(graph, path, "interface_" + section[:-1],
                                        token=token, namespace=namespace)
                graph.relation("module_interface_binding", contract, "core:" + fp,
                               interface_id=interface_id)
                for field, values in ((k, declaration[k]) for k in
                                      ("params", "results", "effects", "return_loans")):
                    for vi, value in enumerate(values):
                        vp = path + "/" + field + "/" + str(vi)
                        node = _source_node(graph, vp, "interface_" + field,
                                            declared_value=deepcopy(value))
                        if field == "params":
                            destination = fp + "/params/" + str(vi)
                        elif field == "results":
                            destination = fp + "/returns/" + str(vi)
                        elif field == "effects":
                            destination = fp + "/effects/" + str(fn["effects"].index(value))
                        elif "return_loans" in fn:
                            destination = fp + "/return_loans/" + str(vi)
                        else:
                            _require(value is None, "an undeclared returned loan acquired an origin")
                            destination = fp + "/returns/" + str(vi)
                        graph.relation("module_interface_" + field, node, "core:" + destination,
                                       contract_id=contract)
                        if field == "return_loans" and value is not None:
                            _require(type(value) is int and 0 <= value < len(fn["params"]),
                                     "returned-loan interface position is not exact")
                            graph.relation("module_returned_loan_origin", node,
                                           "core:" + fp + "/params/" + str(value),
                                           contract_id=contract)
    _require(next(bindings, None) is None, "module map has unused import bindings")
    _source_node(graph, "/entry", "module_entry", namespace=document["entry"])
    graph.relation("module_entry", "source:/entry",
                   "source:/modules/" + str(entry_module) + "/core/module")
    for index, declaration in enumerate(exports):
        function_index = identities[(document["entry"], declaration["symbol"])]
        _require(core["exports"][index] == names[function_index]["linked_name"],
                 "entry export differs from its actual linked function")
    mapping = _finish(graph, checked, raw, document, source_name, MCP_FORMAT, {
        "kind": "same-invocation-native-module-graph",
        "target": target, "additional_graph_or_object_owner": False,
        "native_graph_image_sha256": legacy["native_graph_image_sha256"],
        "native_graph_input_sha256": legacy["native_graph_input_sha256"],
        "native_graph_result_sha256": legacy["native_graph_result_sha256"],
    })
    mapping["core_schema"] = core["schema"]
    _need(len(_wire(mapping)) <= MAX_MAP_BYTES,
          "complete source map exceeds its finite metadata budget")
    return mapping
