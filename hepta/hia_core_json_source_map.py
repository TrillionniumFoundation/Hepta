"""Map unchanged primitive Core structural IDs to their original JSON tokens."""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256

from .hia_json_source_positions import source_positions
from .hia_schema import PRIMITIVE_SCHEMAS
from .hia_source_map import _source_name, locate_diagnostic


def core_source_map_profile():
    from .hia_json_source_positions import SELECTOR
    from .hia_json_source_positions_native import SCHEMA, MAX_BYTES, MAX_NODES, MAX_DEPTH
    return {'source_format': 'core-json', 'core_schemas': sorted(PRIMITIVE_SCHEMAS),
            'map_schema': 'hepta.hia.core-source-map.v1',
            'index_schema': 'hepta.hia.core-source-map-index.v1',
            'node_kinds': ['program', 'module', 'function', 'block', 'instruction',
                           'terminator', 'value_definition', 'value_use'],
            'default_position_owner': 'existing bounded reference JSON preflight',
            'native_position_owner': {'schema': SCHEMA, 'selector': SELECTOR,
                'host': 'linux-x86_64-lp64', 'source': 'examples/hia_bootstrap/json_source_positions.hepta',
                'max_source_bytes': MAX_BYTES, 'max_nodes': MAX_NODES, 'max_depth': MAX_DEPTH,
                'legacy_decoder_abi_changed': False, 'reference_fallback_after_selection': False},
            'sdk_entry': 'hepta.hia_core_api.verify_core_with_map',
            'cli_refusal_positions': True, 'mcp_import_map_artifact': True,
            'closed_six_owner_intake_map_replay_supported': False,
            'same_call_six_owner_position_profile': 'hepta.hia.program.arm64-scalar-hia-lowering-object.v4',
            'same_call_position_arena_requires_actual_admitted_program': True,
            'composite_expansion_origins_supported': False,
            'canonical_core_changed': False, 'mapping_grants_admission': False}


class CoreSourceExpansionUnsupported(ValueError):
    """A composite elaboration needs its own explicit origin mapping."""


def core_json_locations(positioned):
    document = positioned.value
    if (type(document) is not dict or type(document.get('schema')) is not str
            or document['schema'] not in PRIMITIVE_SCHEMAS):
        raise CoreSourceExpansionUnsupported('source positions require primitive Core; no composite-origin inference')
    rows = []

    def mark(path, kind, *, source_path=None, **labels):
        rows.append({'path': path, 'source_path': path if source_path is None else source_path,
                     'kind': kind, **{key: value for key, value in labels.items() if value is not None}})

    def definitions(parameters, path, **labels):
        if type(parameters) is list:
            for index, parameter in enumerate(parameters):
                if type(parameter) is dict and type(parameter.get('name')) is str:
                    point = path + '/' + str(index)
                    mark(point, 'value_definition', source_path=point+'/name',
                         value=parameter['name'], **labels)

    def uses(values, path, **labels):
        if type(values) is list:
            for index, value in enumerate(values):
                if type(value) is str:
                    mark(path+'/'+str(index), 'value_use', value=value, **labels)

    mark('', 'program')
    if type(document.get('module')) is str:
        mark('/module', 'module', value=document['module'])
    functions = document.get('functions')
    if type(functions) is not list:
        functions = []
    for function_index, function in enumerate(functions):
        if type(function) is not dict:
            continue
        path = '/functions/'+str(function_index)
        name = function.get('name') if type(function.get('name')) is str else None
        labels = {'function': name}
        mark(path, 'function', source_path=path+'/name' if 'name' in function else path, **labels)
        definitions(function.get('params'), path+'/params', **labels)
        uses(function.get('return_loans'), path+'/return_loans', **labels)
        blocks = function.get('blocks')
        if type(blocks) is not list:
            continue
        for block_index, block in enumerate(blocks):
            if type(block) is not dict:
                continue
            block_path = path+'/blocks/'+str(block_index)
            block_name = block.get('id') if type(block.get('id')) is str else None
            block_labels = {**labels, 'block': block_name}
            mark(block_path, 'block', source_path=block_path+'/id' if 'id' in block else block_path,
                 **block_labels)
            definitions(block.get('params'), block_path+'/params', **block_labels)
            operations = block.get('ops')
            if type(operations) is list:
                for operation, instruction in enumerate(operations):
                    instruction_path = block_path+'/ops/'+str(operation)
                    mark(instruction_path, 'instruction', **block_labels)
                    if type(instruction) is dict:
                        definitions(instruction.get('out'), instruction_path+'/out', **block_labels)
                        uses(instruction.get('args'), instruction_path+'/args', **block_labels)
            if 'term' in block:
                term_path = block_path+'/term'
                mark(term_path, 'terminator', **block_labels)
                term = block['term']
                if type(term) is dict:
                    uses(term.get('values'), term_path+'/values', **block_labels)
                    uses(term.get('args'), term_path+'/args', **block_labels)
                    if type(term.get('cond')) is str:
                        mark(term_path+'/cond', 'value_use', value=term['cond'], **block_labels)
                    for arm in ('then', 'else'):
                        if type(term.get(arm)) is dict:
                            uses(term[arm].get('args'), term_path+'/'+arm+'/args', **block_labels)
    spans = positioned.spans([row['source_path'] for row in rows])
    return [{**span, **row} for span, row in zip(spans, rows)]


def bounded_location(row):
    """Refused names can exceed the language bound; retain an explicit prefix."""
    row = deepcopy(row)
    truncated = {}
    for key in ('function', 'block', 'value'):
        if type(row.get(key)) is str and len(row[key]) > 4096:
            truncated[key] = len(row[key])
            row[key] = row[key][:4096]
    if truncated:
        row['truncated_fields'] = truncated
    return row


def locate_core_diagnostic(error, raw, source_name):
    positioned = source_positions(raw)
    locations = core_json_locations(positioned)
    result = locate_diagnostic(error, locations, source_name)
    if result.get('span') is not None:
        result['span'] = bounded_location(result['span'])
        result['related'] = [bounded_location(row) for row in result['related']]
    return result


def mapping_for_admitted_core(checked, raw, source_name):
    """Bind the supplied Core bytes to a fresh check of the captured wire."""
    from .hia_program import VerifiedProgram, verify_program
    if type(checked) is not VerifiedProgram or type(raw) is not bytes:
        raise TypeError('checked Core and immutable original JSON bytes are required')
    from .hia_native_helpers import core_json_arm64_composition_selected, current_core_json_intake
    from .hia_json_source_positions import SourcePositionsUnavailable
    if core_json_arm64_composition_selected():
        from .hia_core_json_intake_native import POSITION_PROFILE
        intake = current_core_json_intake()
        if intake is not None and intake.binding.profile == POSITION_PROFILE:
            # Only a live v4 same-call binding may supply mapping bytes. The
            # decoder remains one of six owners; no raw replay occurs here.
            import json
            return json.loads(intake.mapping_bytes(checked, raw, source_name))
        # The original six-owner admission has one ordered input lifecycle.
        # A diagnostic must neither reopen it nor replay its submitted wire
        # through a host parser after the caller has completed that lifecycle.
        raise SourcePositionsUnavailable('source mapping cannot replay the closed six-owner Core intake')
    if checked.structured_bytes is not None:
        raise CoreSourceExpansionUnsupported('composite Core requires an explicit expansion-origin map')
    # Refuse missing/invalid selected position owners before any fresh Core
    # decode; an unavailable optional mapping cannot add a hosted raw parse.
    positioned = source_positions(raw)
    replayed = verify_program(raw)
    if (checked.canonical_bytes != replayed.canonical_bytes
            or checked.structured_bytes != replayed.structured_bytes):
        raise ValueError('source map Core differs from the admitted original JSON')
    return _map_from_positions(checked, raw, source_name, positioned)


def _map_from_positions(checked, raw, source_name, positioned):
    if positioned.wire != raw or positioned.source_sha256 != sha256(raw).hexdigest():
        raise ValueError('source-position arena differs from original Core JSON')
    locations = core_json_locations(positioned)
    return {'schema': 'hepta.hia.core-source-map.v1', 'source_format': 'core-json',
            'source_name': _source_name(source_name), 'source_sha256': sha256(raw).hexdigest(),
            'source_bytes': len(raw), 'core_sha256': checked.sha256,
            'columns': 'one-based Unicode code points; exclusive end; CRLF is one newline',
            'byte_offsets': 'zero-based UTF-8; exclusive end; original bytes preserved',
            'nodes': locations, 'mapping_grants_admission': False}
