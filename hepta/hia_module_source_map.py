"""Original module JSON locations from the same native graph materialization.

The graph's existing function inventory supplies every source-to-linked name.
The JSON adapter maps structural IDs without resolving calls or admitting Core.
The separately selected object mapper retains structural origins from one
admitted link and joins them to actual ELF emission observations. Original
JSON spans, generated assembly spans and object byte offsets remain distinct.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import os
import json
from pathlib import Path
import re

from .hia_source_map import MachineSourceMapRejected, _machine_elf_text
from .hia_module_interface import MODULE_OBJECT_MAP_SCHEMA as SCHEMA, TARGET

_FUNCTION_SOURCE = re.compile(r"/modules/(?:0|[1-9][0-9]*)/core/functions/(?:0|[1-9][0-9]*)")

from .hia_core_json_source_map import core_json_locations, bounded_location
from .hia_json_source_positions import source_positions, SourcePositionsUnavailable
from .hia_json_source_positions_native import MAX_BYTES, MAX_NODES, MAX_DEPTH
from .hia_module_interface import (
    MCP_FORMAT, WORKSPACE_SCHEMA, _adapt_typed, _link_adapted_workspace,
    ModuleInterfaceRejected, _module_interface_source_scope, _require, _target, _wire,
)
from .hia_program import HIAProgramRejected
from .hia_source_map import _source_name, locate_diagnostic


def module_source_map_profile():
    from .hia_context_source_map import context_source_map_profile
    return {
        'schema': 'hepta.hia.module-source-map.v1',
        'complete_map': context_source_map_profile()['module_workspace'],
        'index_schema': 'hepta.hia.module-source-map-index.v1',
        'source_format': MCP_FORMAT,
        'sdk_entry': 'hepta.hia_core_api.link_module_workspace_with_map',
        'name_resolution': 'the same existing native module graph invocation',
        'function_ids': 'linked Core array indexes and actual linked names',
        'source_paths': 'original module wrapper JSON pointers',
        'node_kinds': ['program', 'module', 'function', 'block', 'instruction',
                       'terminator', 'value_definition', 'value_use', 'call_target'],
        'related_loan_positions': True,
        'generated_module_name_has_single_source_token': False,
        'max_wrapper_bytes': MAX_BYTES,
        'max_wrapper_nodes': MAX_NODES, 'max_wrapper_depth': MAX_DEPTH,
        'closed_core_intake_supported': False,
        'mcp_typed_producer_map_enabled': True,
        'mcp_position_owner': 'existing hosted bounded JSON preflight in the exclusive three-owner profile',
        'mcp_additional_native_owner': False,
        'mapping_grants_admission': False, 'canonical_core_changed': False,
    }


class _ModulePositions:
    def __init__(self, positioned, index):
        self._positioned = positioned
        self._prefix = '/modules/' + str(index) + '/core'
        self.value = positioned.value['modules'][index]['core']

    def spans(self, paths):
        return self._positioned.spans([self._prefix + path for path in paths])


def _locations(positioned, names, *, canonical=None):
    """Use only the linker-emitted inventory; there is no name resolver here."""
    value = positioned.value
    _require(type(value) is dict and value.get('schema') == WORKSPACE_SCHEMA
             and type(value.get('modules')) is list,
             'module mapping requires the original typed workspace')
    expected = [(mi, fi, fn) for mi, module in enumerate(value['modules'])
                for fi, fn in enumerate(module['core']['functions'])]
    _require(type(names) is list and len(names) == len(expected),
             'module origin inventory differs from the source')
    functions = None if canonical is None else canonical['functions']
    if functions is not None:
        _require(len(functions) == len(expected), 'linked function inventory differs')
    rows = [{**positioned.spans([''])[0], 'path': '', 'source_path': '', 'kind': 'program'}]
    by_module, calls = {}, []
    for global_index, ((mi, fi, original), name) in enumerate(zip(expected, names)):
        _require(type(name) is dict
                 and set(name) == {'module_index', 'source_name', 'linked_name'}
                 and type(name['module_index']) is int and name['module_index'] == mi
                 and name['source_name'] == original['name']
                 and type(name['linked_name']) is str,
                 'native graph origin differs from the original function inventory')
        if functions is not None:
            linked = functions[global_index]
            candidate = deepcopy(original)
            candidate['name'] = name['linked_name']
            _require(len(linked['blocks']) == len(original['blocks']),
                     'linked block inventory differs from the original function')
            for bi, (block, linked_block) in enumerate(zip(candidate['blocks'], linked['blocks'])):
                _require(len(block['ops']) == len(linked_block['ops']),
                         'linked instruction inventory differs from the original block')
                for oi, (operation, linked_operation) in enumerate(zip(block['ops'], linked_block['ops'])):
                    if operation['op'] == 'call':
                        # The only allowed body substitution is the call target
                        # that the same graph already selected. Compare every
                        # other field with the actual admitted linked function.
                        source = operation['attrs']['function']
                        target = linked_operation['attrs']['function']
                        operation['attrs']['function'] = target
                        path = '/functions/' + str(global_index) + '/blocks/' + str(bi)
                        path += '/ops/' + str(oi) + '/attrs/function'
                        source_path = '/modules/' + str(mi) + '/core/functions/' + str(fi)
                        source_path += '/blocks/' + str(bi) + '/ops/' + str(oi) + '/attrs/function'
                        calls.append({'path': path, 'source_path': source_path, 'kind': 'call_target',
                                      'function': name['linked_name'], 'block': block['id'],
                                      'value': target, 'source_value': source, 'module_index': mi,
                                      'namespace': value['modules'][mi]['core']['module'],
                                      'source_function': original['name']})
            _require(candidate == linked, 'linked body differs beyond native graph name substitution')
        by_module.setdefault(mi, {})[fi] = (global_index, name['linked_name'])
    for mi, module in enumerate(value['modules']):
        prefix = '/modules/' + str(mi) + '/core'
        for row in core_json_locations(_ModulePositions(positioned, mi)):
            if row['kind'] == 'program':
                continue
            row = dict(row)
            row['source_path'] = prefix + row['source_path']
            row.update(module_index=mi, namespace=module['core']['module'])
            if row['kind'] == 'module':
                # The synthesized Core module combines all of these original
                # namespaces; it has no single original spelling.
                row['source_value'], row['value'] = row['value'], 'core_workspace'
            else:
                pieces = row['path'].split('/')
                _require(len(pieces) >= 3 and pieces[1] == 'functions',
                         'unexpected primitive Core structural path')
                global_index, linked_name = by_module[mi][int(pieces[2])]
                pieces[2] = str(global_index)
                row['path'] = '/'.join(pieces)
                row['source_function'], row['function'] = row.get('function'), linked_name
            rows.append(row)
    spans = positioned.spans([row['source_path'] for row in calls])
    rows.extend({**span, **row} for span, row in zip(spans, calls))
    return rows


def _bind_refusal(error, positioned, legacy, source_name):
    """Keep the original checker exception even if location binding fails."""
    raw = positioned.wire
    error.source_name = source_name
    error.source_sha256, error.source_bytes = sha256(raw).hexdigest(), len(raw)
    error.line = error.column = error.source_span = None
    error.related_locations = []
    try:
        origin = getattr(error, 'workspace_source_origins', None)
        _require(type(origin) is dict
                 and origin.get('workspace_sha256') == sha256(_wire(legacy)).hexdigest(),
                 'refusal has no matching original native graph materialization')
        locations = _locations(positioned, origin['function_names'])
        found = locate_diagnostic(error, locations, source_name)
    except (ValueError, KeyError, TypeError, OverflowError, RuntimeError) as failure:
        error.source_mapping = {'status': 'failed', 'source_format': MCP_FORMAT,
                                'reason': str(failure)[:4096]}
    else:
        if found.get('span') is not None:
            error.line, error.column = found['line'], found['column']
            error.source_span = bounded_location(found['span'])
            error.related_locations = [bounded_location(row) for row in found['related']]
            error.source_mapping = {'status': 'located', 'source_format': MCP_FORMAT}
        else:
            error.source_mapping = {'status': 'unlocated', 'source_format': MCP_FORMAT}


def typed_module_positions(raw):
    """Capture hosted positions without adding an owner to the Typed profile.

    This helper grants no admission. Its caller has already checked the fixed
    three-owner producer. An explicit JSON/native selection is never silently
    implemented by these hosted positions, nor loaded as a fourth owner.
    """
    from .hia_json_source_positions import SELECTOR, ReferenceJsonPositions
    from .hia_native_helpers import current_core_json_intake, core_json_arm64_composition_selected
    if (any(name in os.environ for name in (SELECTOR, 'HEPTA_HIA_JSON_DECODE_MANIFEST',
                                            'HEPTA_HIA_JSON_PREFLIGHT_MANIFEST'))
            or core_json_arm64_composition_selected() or current_core_json_intake() is not None):
        raise SourcePositionsUnavailable('Typed module positions require the existing exclusive hosted JSON route')
    return ReferenceJsonPositions(raw)


def module_rejection(error, raw, *, positioned, source_artifact, target, unavailable=None):
    """Bind the original module checker refusal without another graph entry."""
    from .hia_diagnostics import _core_rejection_document
    if not isinstance(error, HIAProgramRejected) or type(raw) is not bytes:
        raise TypeError('an original Core refusal and immutable module bytes are required')
    if type(getattr(error, 'module_interface_origin', None)) is dict:
        _bind_interface_identifier_diagnostic(error, raw, positioned=positioned,
            source_name=source_artifact['uri'], unavailable=unavailable)
        return _core_rejection_document(error, raw, source_artifact=source_artifact, source_format=MCP_FORMAT)
    source_name = _source_name(source_artifact['uri'])
    error.source_name = source_name
    error.source_sha256, error.source_bytes = sha256(raw).hexdigest(), len(raw)
    error.line = error.column = error.source_span = None
    error.related_locations = []
    if positioned is None:
        error.source_mapping = {'status': 'unavailable', 'source_format': MCP_FORMAT,
                                'reason': str(unavailable or 'original positions unavailable')[:4096]}
        return _core_rejection_document(error, raw, source_artifact=source_artifact, source_format=MCP_FORMAT)
    try:
        _require(positioned.wire == raw, 'module diagnostic positions belong to another source')
        legacy, _required, frozen = _adapt_typed(raw, _target(target))
        _require(frozen == raw, 'module diagnostic source differs from its captured wire')
        _bind_refusal(error, positioned, legacy, source_name)
    except (ValueError, KeyError, TypeError, OverflowError, RuntimeError) as failure:
        error.source_mapping = {'status': 'failed', 'source_format': MCP_FORMAT,
                                'reason': str(failure)[:4096]}
    return _core_rejection_document(error, raw, source_artifact=source_artifact, source_format=MCP_FORMAT)


def _interface_refusal_diagnostic(error, raw, *, positioned, source_name, unavailable=None):
    """Bind retained check-site pointers to the one original position arena."""
    source_name = _source_name(source_name)
    digest = sha256(raw).hexdigest()
    diagnostic = {
        'code': error.code, 'message': str(error), 'phase': 'module_interface',
        'source_name': source_name, 'source_sha256': digest, 'source_bytes': len(raw),
        'line': None, 'column': None, 'span': None, 'related': [],
        'interface_location': None,
        'source_mapping': {'status': 'unlocated', 'source_format': MCP_FORMAT,
                           'mapping_grants_admission': False},
    }
    try:
        origin = getattr(error, 'module_interface_origin', None)
        if type(origin) is dict:
            _require(origin.get('source_sha256') == digest and origin.get('source_bytes') == len(raw),
                     'interface refusal paths belong to another original input')
            primary = list(origin['paths'])
            related = list(origin['related_paths'])
            diagnostic['interface_location'] = {
                'paths': primary, 'related_paths': related,
                'paths_complete': origin['paths_complete'],
                'related_paths_complete': origin['related_paths_complete'],
            }
        else:
            primary, related = [], []
        if positioned is None:
            diagnostic['source_mapping'].update(
                status='unavailable', reason=str(unavailable or 'original positions unavailable')[:4096])
        elif primary:
            _require(positioned.wire == raw and positioned.source_sha256 == digest,
                     'interface diagnostic positions belong to another original input')
            paths = list(dict.fromkeys(primary + related))
            spans = positioned.spans(paths)
            _require(len(spans) == len(paths) and all(row['path'] == path
                     for path, row in zip(paths, spans)),
                     'interface diagnostic positions changed their path inventory')
            located = [{**bounded_location(row), 'source_path': row['path'],
                        'kind': 'module_interface_field' if row['path'] in primary
                                else 'related_module_declaration'} for row in spans]
            diagnostic.update(line=located[0]['line'], column=located[0]['column'],
                              span=located[0], related=located[1:])
            diagnostic['source_mapping']['status'] = 'located'
    except (ValueError, KeyError, TypeError, IndexError, OverflowError, OSError, RuntimeError) as failure:
        diagnostic.update(line=None, column=None, span=None, related=[], interface_location=None)
        diagnostic['source_mapping'].update(status='failed', reason=str(failure)[:4096])
    return diagnostic


def bind_module_interface_diagnostic(error, raw, *, positioned, source_name, unavailable=None):
    """Locate the original interface refusal without another parser or graph.

    Only an explicit mapping caller enters the diagnostic scope. Check sites
    retain JSON pointers from that exact input; unavailable or foreign position
    observations cannot invent coordinates or replace the original refusal.
    """
    if not isinstance(error, ModuleInterfaceRejected) or type(raw) is not bytes:
        raise TypeError('an original module-interface refusal and immutable bytes are required')
    diagnostic = _interface_refusal_diagnostic(error, raw, positioned=positioned,
        source_name=source_name, unavailable=unavailable)
    error.module_interface_diagnostic = diagnostic
    return error


def _bind_interface_identifier_diagnostic(error, raw, *, positioned, source_name, unavailable=None):
    """Keep an E_HIA_NAME refusal in its existing Core diagnostic schema."""
    if not isinstance(error, HIAProgramRejected) or type(raw) is not bytes:
        raise TypeError('an original Core refusal and immutable module bytes are required')
    diagnostic = _interface_refusal_diagnostic(error, raw, positioned=positioned,
        source_name=source_name, unavailable=unavailable)
    error.source_name = diagnostic['source_name']
    error.source_sha256, error.source_bytes = diagnostic['source_sha256'], diagnostic['source_bytes']
    error.line, error.column = diagnostic['line'], diagnostic['column']
    error.source_span, error.related_locations = diagnostic['span'], diagnostic['related']
    error.source_mapping = diagnostic['source_mapping']
    return error


def module_interface_rejection(error, raw, *, positioned, source_artifact, unavailable=None):
    """Publish an interface refusal as metadata, without claiming Core admission."""
    bind_module_interface_diagnostic(error, raw, positioned=positioned,
        source_name=source_artifact['uri'], unavailable=unavailable)
    return {
        'schema': 'hepta.hia.module-interface-diagnostic.v1',
        'source_format': MCP_FORMAT, 'accepted': False,
        'source_sha256': sha256(raw).hexdigest(), 'source_bytes': len(raw),
        'source_artifact': deepcopy(source_artifact),
        'diagnostic': deepcopy(error.module_interface_diagnostic),
        'deployment_authority': False, 'safety_certificate': False,
        'native_artifact_created': False,
    }


def _mapping_for_module_link(checked, receipt, positioned, *, source_name, target):
    """Map a caller's same-invocation, already checked module-link observation."""
    raw = positioned.wire
    _require(type(raw) is bytes and receipt['target'] == _target(target)
             and receipt['workspace_schema'] == WORKSPACE_SCHEMA
             and receipt['workspace_input_sha256'] == sha256(raw).hexdigest()
             and receipt['linked_core_sha256'] == checked.sha256,
             'module source map does not bind the same link invocation')
    graph = receipt['graph']
    nodes = _locations(positioned, graph['function_names'], canonical=checked.as_dict())
    return {
        'schema': 'hepta.hia.module-source-map.v1', 'source_format': MCP_FORMAT,
        'source_name': _source_name(source_name), 'source_sha256': sha256(raw).hexdigest(),
        'source_bytes': len(raw), 'core_sha256': checked.sha256, 'target': target,
        'native_graph_image_sha256': graph['native_image_sha256'],
        'native_graph_input_sha256': graph['native_graph_input_sha256'],
        'native_graph_result_sha256': graph['native_graph_result_sha256'],
        'columns': 'one-based Unicode code points; exclusive end; CRLF is one newline',
        'byte_offsets': 'zero-based UTF-8; exclusive end; original bytes preserved',
        'nodes': nodes, 'mapping_grants_admission': False,
    }


def link_module_workspace_with_map(raw, *, native, target, source_name='<memory>', complete=False):
    """Return checked Core, its unchanged link receipt, and original positions.

    Position-owner selection is explicit. The mapped SDK does not add an owner
    to the installed three-owner Typed producer or reopen a closed Core intake.
    """
    _target(target)
    if type(complete) is not bool:
        raise TypeError('complete map selection must be a bool')
    source_name = _source_name(source_name)
    if type(raw) is not bytes:
        raise TypeError('original immutable module JSON bytes are required for a source map')
    from .hia_native_helpers import current_core_json_intake, core_json_arm64_composition_selected
    if core_json_arm64_composition_selected() or current_core_json_intake() is not None:
        raise SourcePositionsUnavailable('module mapping cannot enter the closed six-owner Core intake')
    # Refuse an unavailable selected position owner before any graph call.
    positioned = source_positions(raw)
    try:
        with _module_interface_source_scope(raw):
            legacy, required, frozen = _adapt_typed(raw, target)
            _require(frozen == raw and positioned.wire == raw,
                     'module positions differ from the captured original wire')
            _require(len(positioned.value['modules']) == len(legacy['modules'])
                     and all(source['core'] == adapted['core'] for source, adapted
                             in zip(positioned.value['modules'], legacy['modules'])),
                     'positioned module bodies differ from the admitted projection')
            try:
                checked, receipt = _link_adapted_workspace(
                    legacy, required, frozen, native=native, target=target)
            except HIAProgramRejected as error:
                _bind_refusal(error, positioned, legacy, source_name)
                raise
    except ModuleInterfaceRejected as error:
        bind_module_interface_diagnostic(error, raw, positioned=positioned, source_name=source_name)
        raise
    except HIAProgramRejected as error:
        if type(getattr(error, 'module_interface_origin', None)) is dict:
            _bind_interface_identifier_diagnostic(error, raw, positioned=positioned, source_name=source_name)
        raise
    if complete:
        from .hia_context_source_map import _complete_mapping_for_module_link
        mapping = _complete_mapping_for_module_link(
            checked, receipt, positioned, source_name=source_name, target=target)
    else:
        mapping = _mapping_for_module_link(checked, receipt, positioned, source_name=source_name, target=target)
    return checked, receipt, mapping


# Explicit structural-origin to ELF-object mapping. These helpers keep the
# object-map refusal type separate from the original JSON module interface.
def _object_wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def _object_require(condition, message):
    if not condition:
        raise MachineSourceMapRejected(message)


def _origin_index(checked, origin):
    """Check the captured structural roster without resolving any names."""
    data = checked.as_dict()
    expected, operations = {}, {}
    counts = dict(functions=0, blocks=0, operations=0, terminators=0)
    for fi, function in enumerate(data["functions"]):
        fp = f"/functions/{fi}"
        expected[fp] = ("function", fp)
        counts["functions"] += 1
        for bi, block in enumerate(function["blocks"]):
            bp = f"{fp}/blocks/{bi}"
            expected[bp] = ("block", fp)
            expected[bp + "/term"] = ("terminator", fp)
            counts["blocks"] += 1
            counts["terminators"] += 1
            for oi, operation in enumerate(block["ops"]):
                op = f"{bp}/ops/{oi}"
                expected[op] = ("operation", fp)
                operations[op] = operation
                counts["operations"] += 1
    claims = dict(complete_structural_inventory=True, whole_core_admission_checked=True,
                  source_byte_spans=False, machine_locations=False,
                  second_name_resolution=False)
    _object_require(type(origin) is dict
             and origin.get("schema") == "hepta.hia.core-workspace-origin.v1"
             and origin.get("linked_core_sha256") == checked.sha256
             and type(origin.get("source_schema")) is str
             and origin.get("claims") == claims
             and all(type(origin["claims"].get(k)) is bool for k in claims)
             and type(origin.get("nodes")) is list and type(origin.get("calls")) is list,
             "module object map requires the actual admitted structural origin")
    for field in ("workspace_input_sha256", "materialization_workspace_sha256",
                  "native_graph_input_sha256", "native_graph_result_sha256",
                  "native_image_sha256", "linked_core_sha256"):
        digest = origin.get(field)
        _object_require(type(digest) is str and re.fullmatch(r"[0-9a-f]{64}", digest) is not None,
                 "module object map origin identity is malformed")
    by_linked, source_paths = {}, set()
    for row in origin["nodes"]:
        _object_require(type(row) is dict and set(row) == {"kind", "source_path", "linked_path"},
                 "module object map structural node framing differs")
        path, source = row["linked_path"], row["source_path"]
        _object_require(type(path) is str and type(source) is str
                 and path in expected and path not in by_linked
                 and source not in source_paths and row["kind"] == expected[path][0],
                 "module object map structural node inventory differs")
        by_linked[path] = row
        source_paths.add(source)
    _object_require(by_linked.keys() == expected.keys(),
             "module object map structural inventory is incomplete")
    for path, row in by_linked.items():
        fp = expected[path][1]
        source_function = by_linked[fp]["source_path"]
        _object_require(_FUNCTION_SOURCE.fullmatch(source_function) is not None
                 and row["source_path"] == source_function + path[len(fp):],
                 "module object map source path is not its captured function occurrence")
    call_paths = [path for path, op in operations.items() if op["op"] == "call"]
    inventory = dict(counts, call_sites=len(call_paths), nodes=len(expected))
    _object_require(origin.get("inventory") == inventory
             and all(type(v) is int for v in origin["inventory"].values())
             and len(origin["calls"]) == len(call_paths),
             "module object map structural counts differ")
    for index, (call, path) in enumerate(zip(origin["calls"], call_paths, strict=True)):
        _object_require(type(call) is dict and set(call) == {
            "native_call_index", "native_target_function_index", "source_path",
            "linked_path", "provider_source_path", "provider_linked_path"},
            "module object map call framing differs")
        target = call["native_target_function_index"]
        _object_require(type(call["native_call_index"]) is int and call["native_call_index"] == index
                 and type(target) is int and 0 <= target < len(data["functions"]),
                 "module object map native call index differs")
        provider = f"/functions/{target}"
        _object_require(call["linked_path"] == path
                 and call["source_path"] == by_linked[path]["source_path"]
                 and call["provider_linked_path"] == provider
                 and call["provider_source_path"] == by_linked[provider]["source_path"]
                 and operations[path]["attrs"]["function"] == data["functions"][target]["name"],
                 "module object map captured native provider differs")
    return by_linked, operations


def _checked_location(location, section, image):
    fields = {"domain", "section_index", "section_name", "section_offset_start",
              "section_offset_end", "object_file_offset_start", "object_file_offset_end",
              "bytes_sha256"}
    _object_require(type(location) is dict and set(location) == fields,
             "module object map observed location framing differs")
    for name in ("section_index", "section_offset_start", "section_offset_end",
                 "object_file_offset_start", "object_file_offset_end"):
        _object_require(type(location[name]) is int, "module object map requires integer byte offsets")
    a, b = location["section_offset_start"], location["section_offset_end"]
    _object_require(location["domain"] == "elf64-et-rel-text-section-and-object-file"
             and location["section_index"] == section["index"]
             and location["section_name"] == ".text"
             and 0 <= a < b <= len(image.text_bytes)
             and location["object_file_offset_start"] == section["file_offset"] + a
             and location["object_file_offset_end"] == section["file_offset"] + b
             and location["bytes_sha256"] == sha256(image.text_bytes[a:b]).hexdigest(),
             "module object map observed location differs from actual object bytes")
    return a, b


def _join_object_map(checked, origin, assembly, image, observed, implementation):
    origins, operations = _origin_index(checked, origin)
    raw = assembly.encode("utf-8")
    _object_require(type(observed) is dict
             and observed.get("schema") == "hepta.hia.assembly-object-source-map.v1"
             and observed.get("core_sha256") == checked.sha256 == image.core_sha256
             and observed.get("source_sha256") == sha256(raw).hexdigest()
             and observed.get("object_sha256") == image.sha256 == sha256(image.object_bytes).hexdigest()
             and observed.get("object_bytes") == len(image.object_bytes)
             and observed.get("machine_text_sha256") == sha256(image.text_bytes).hexdigest()
             and observed.get("target") == image.target == TARGET
             and observed.get("machine_plan_sha256") == image.machine_plan_sha256
             and observed.get("mapping_grants_admission") is False
             and observed.get("operation_inventory_complete") is True
             and type(observed.get("nodes")) is list,
             "module object map source/Core/actual object binding differs")
    section = _machine_elf_text(image.object_bytes, image.text_bytes)
    _object_require(observed.get("text_section") == section,
             "module object map actual ELF section differs")
    nodes, seen, intervals = [], set(), []
    for row in observed["nodes"]:
        path = row.get("path") if type(row) is dict else None
        _object_require(type(path) is str and path in operations and path not in seen
                 and row.get("kind") == "instruction"
                 and type(row.get("status")) is str and row["status"] in {"mapped", "no_code"}
                 and type(row.get("locations")) is list
                 and len(row["locations"]) == (1 if row["status"] == "mapped" else 0)
                 and type(row.get("source")) is dict and row["source"].get("path") == path,
                 "module object map observed operation inventory differs")
        seen.add(path)
        for location in row["locations"]:
            intervals.append(_checked_location(location, section, image))
        nodes.append(dict(source_path=origins[path]["source_path"], linked_path=path,
                          kind="operation", generated_assembly_span=deepcopy(row["source"]),
                          status=row["status"], locations=deepcopy(row["locations"])))
    _object_require(seen == operations.keys()
             and observed.get("node_count") == len(nodes)
             and type(observed.get("node_count")) is int,
             "module object map observed operation inventory is incomplete")
    intervals.sort()
    _object_require(all(left[1] <= right[0] for left, right in zip(intervals, intervals[1:])),
             "module object map observed instruction ranges overlap")
    emission_order = observed.get("emission_order")
    _object_require(type(emission_order) is list and all(type(p) is str for p in emission_order)
             and len(emission_order) == len(nodes) and set(emission_order) == seen,
             "module object map actual emission order differs")
    return dict(
        schema=SCHEMA, source_schema=origin["source_schema"],
        workspace_input_sha256=origin["workspace_input_sha256"],
        materialization_workspace_sha256=origin["materialization_workspace_sha256"],
        structural_origin_sha256=sha256(_object_wire(origin)).hexdigest(),
        native_graph_input_sha256=origin["native_graph_input_sha256"],
        native_graph_result_sha256=origin["native_graph_result_sha256"],
        native_image_sha256=origin["native_image_sha256"],
        linked_core_sha256=checked.sha256, object_sha256=image.sha256,
        object_bytes=len(image.object_bytes), machine_text_sha256=sha256(image.text_bytes).hexdigest(),
        target=image.target, profile=image.profile, machine_plan_sha256=image.machine_plan_sha256,
        backend_implementation_sha256=image.implementation_sha256,
        mapping_implementation_sha256=implementation,
        generated_assembly=dict(source_name=observed["source_name"],
                                sha256=sha256(raw).hexdigest(), bytes=len(raw),
                                object_map_sha256=sha256(_object_wire(observed)).hexdigest(),
                                origin="actual canonical rendering of the admitted linked Core"),
        text_section=deepcopy(section), rel32_fixups=deepcopy(observed["rel32_fixups"]),
        calls=deepcopy(origin["calls"]), nodes=nodes, node_count=len(nodes),
        emission_order=[origins[p]["source_path"] for p in emission_order],
        structural_inventory=deepcopy(origin["inventory"]),
        operation_inventory_complete=True, source_byte_spans=False,
        offsets="zero-based ELF64 ET_REL section and object file; exclusive end",
        unmapped=deepcopy(observed["unmapped"]),
        unsupported=["composite source origins", "original JSON token spans",
                     "shared-library offsets", "virtual addresses", "loaded addresses"],
        all_machine_bytes_mapped=False, relocations_resolved=False,
        mapping_grants_admission=False, backend_refinement_proved=False)


def emit_module_workspace_machine_with_map(source, *, native, target, machine_plan=None):
    """Link once and join actual emitted bytes to structural module paths.

    Assembly spans name newly generated canonical text, never original JSON.
    """
    _object_require(type(target) is str and target == TARGET,
             "module object map supports only x86-64 ELF64 ET_REL")
    from .hia_native_helpers import current_core_json_intake, core_json_arm64_composition_selected
    _object_require(not core_json_arm64_composition_selected()
                    and current_core_json_intake() is None,
                    "module object mapping cannot enter the closed six-owner Core intake")
    from .hia_core_api import link_module_workspace
    from .hia_agent_assembly import render_assembly
    from .hia_program_native import emit_assembly_machine_with_map
    implementation = sha256(Path(__file__).read_bytes()).hexdigest()
    checked, receipt = link_module_workspace(
        source, native=native, target=target, include_provenance=True)
    assembly = render_assembly(checked)
    image, observed = emit_assembly_machine_with_map(
        assembly, source_name="<linked-module-core>", target=target, machine_plan=machine_plan)
    result = _join_object_map(checked, receipt["structural_origin"], assembly,
                              image, observed, implementation)
    _object_require(sha256(Path(__file__).read_bytes()).hexdigest() == implementation,
             "module object map implementation changed during generation")
    return image, result


def locate_module_object_instruction(source, object_bytes, source_path, *,
                                     native, target, machine_plan=None):
    """Repeat actual link/emission before returning one structural location."""
    _object_require(type(object_bytes) is bytes and type(source_path) is str,
             "immutable object bytes and a structural module path are required")
    image, mapping = emit_module_workspace_machine_with_map(
        source, native=native, target=target, machine_plan=machine_plan)
    _object_require(object_bytes == image.object_bytes,
             "object bytes differ from this workspace and machine plan")
    rows = [row for row in mapping["nodes"] if row["source_path"] == source_path]
    _object_require(len(rows) == 1 and rows[0]["status"] == "mapped",
             "module source path has no observed instruction bytes in this profile")
    return dict(schema="hepta.hia.module-object-source-location.v1",
                workspace_input_sha256=mapping["workspace_input_sha256"],
                linked_core_sha256=image.core_sha256, object_sha256=image.sha256,
                machine_plan_sha256=image.machine_plan_sha256,
                node=deepcopy(rows[0]), source_byte_spans=False,
                mapping_grants_admission=False)
