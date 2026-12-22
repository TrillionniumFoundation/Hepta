"""Original module JSON locations from the same native graph materialization.

The graph's existing function inventory supplies every source-to-linked name.
This adapter maps structural IDs and never resolves a call or admits Core.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import os

from .hia_core_json_source_map import core_json_locations, bounded_location
from .hia_json_source_positions import source_positions, SourcePositionsUnavailable
from .hia_json_source_positions_native import MAX_BYTES, MAX_NODES, MAX_DEPTH
from .hia_module_interface import (
    MCP_FORMAT, WORKSPACE_SCHEMA, _adapt_typed, _link_adapted_workspace,
    _require, _target, _wire,
)
from .hia_program import HIAProgramRejected
from .hia_source_map import _source_name, locate_diagnostic


def module_source_map_profile():
    return {
        'schema': 'hepta.hia.module-source-map.v1',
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


def link_module_workspace_with_map(raw, *, native, target, source_name='<memory>'):
    """Return checked Core, its unchanged link receipt, and original positions.

    Position-owner selection is explicit. The mapped SDK does not add an owner
    to the installed three-owner Typed producer or reopen a closed Core intake.
    """
    _target(target)
    source_name = _source_name(source_name)
    if type(raw) is not bytes:
        raise TypeError('original immutable module JSON bytes are required for a source map')
    from .hia_native_helpers import current_core_json_intake, core_json_arm64_composition_selected
    if core_json_arm64_composition_selected() or current_core_json_intake() is not None:
        raise SourcePositionsUnavailable('module mapping cannot enter the closed six-owner Core intake')
    # Refuse an unavailable selected position owner before any graph call.
    positioned = source_positions(raw)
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
    mapping = _mapping_for_module_link(checked, receipt, positioned, source_name=source_name, target=target)
    return checked, receipt, mapping
