"""Retain actual compiler f36/f37 bodies for a separately versioned write ABI.

The compiler bodies already exist in HIA. Only the roundtrip fixture below is a
new two-call body. This file does not close f121, general CFG or whole selfhost.
"""
from __future__ import annotations
import copy
from hashlib import sha256
import re

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_module_graph_native import WORKSPACE_SCHEMA
from hepta.hia_program import verify_program
from hepta.hia_program_tools import bounded_json_wire
from pathlib import Path

# Immutable historical compiler fixture from Git 1f42d962952a9ab76ac9d09be453d074e587b7fb,
# examples/hia_bootstrap/selfhost.hepta (blob 87bcf08aeec70fb62379ad18ec1e7d7169167685).
# This witness keeps its original full-source and function pins while the
# current compiler continues to evolve. It does not qualify the current compiler.
COMPILER_SOURCE = Path(__file__).resolve().parents[1] / 'tests/fixtures/hia_selfhost_afe63724.hepta'
COMPILER_SOURCE_SHA256 = 'afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76'
FUNCTIONS = {
    'f36': '89966ad4a14411c6deffc2fe32fba4941f3bb02ef4c8230d16ce79b1b656f606',
    'f37': '3898922bbb7b9025a33deaae6b28c367151a04a79f3ee395c94b695fb2c14b99',
}


def _original():
    raw = COMPILER_SOURCE.read_bytes()
    if len(raw) != 466227 or sha256(raw).hexdigest() != COMPILER_SOURCE_SHA256:
        raise ValueError('the exact original compiler source changed')
    checked = assemble_program(raw)
    by_name = {fn['name']: fn for fn in checked.as_dict()['functions']}
    selected, spans = {}, {}
    for name, expected in FUNCTIONS.items():
        matches = list(re.finditer(rb'(?ms)^fn ' + name.encode() + rb'\([^\n]*\n.*?^end\n', raw))
        if len(matches) != 1 or sha256(matches[0].group()).hexdigest() != expected:
            raise ValueError('original compiler word function span changed')
        fn = by_name[name]
        wanted = [{'name': 'v0', 'type': 'mutbuf'}, {'name': 'v1', 'type': 'u64'}]
        if name == 'f36':
            wanted.append({'name': 'v2', 'type': 'u64'})
        if (fn['params'] != wanted or fn['returns'] != ['u64']
                or fn['effects'] != ['read', 'write', 'trap'] or len(fn['blocks']) != 1):
            raise ValueError('original resource declarations changed')
        selected[name] = copy.deepcopy(fn)
        spans[name] = {'original_name': name, 'source_text': matches[0].group().decode(),
                       'source_bytes': len(matches[0].group()), 'source_sha256': expected}
    return raw, checked, selected, spans


def compiler_borrowed_write_workspace(*, entry='roundtrip'):
    if entry not in ('roundtrip', 'f36', 'f37'):
        raise ValueError('only roundtrip or exact original f36/f37 is a fixture entry')
    raw, checked, selected, spans = _original()
    params = [{'name': 'v0', 'type': 'mutbuf'}, {'name': 'v1', 'type': 'u64'},
              {'name': 'v2', 'type': 'u64'}]
    caller = {
        'name': 'roundtrip', 'params': copy.deepcopy(params), 'returns': ['u64'],
        'effects': ['read', 'write', 'trap'], 'entry': 'b0',
        'blocks': [{'id': 'b0', 'params': copy.deepcopy(params), 'ops': [
            {'op': 'call', 'args': ['v0', 'v1', 'v2'],
             'out': [{'name': 'v3', 'type': 'u64'}], 'attrs': {'function': 'f36'}},
            {'op': 'call', 'args': ['v0', 'v1'],
             'out': [{'name': 'v4', 'type': 'u64'}], 'attrs': {'function': 'f37'}},
        ], 'term': {'op': 'ret', 'values': ['v4']}}],
    }
    # Admit the complete caller plus both real bodies, never unresolved stubs.
    combined = verify_program({
        'schema': 'hepta.hia.program.v8', 'module': 'write_word_fixture',
        'functions': [caller, selected['f36'], selected['f37']],
    })
    targets = {'roundtrip': 'compiler_write_roundtrip',
               'f36': 'compiler_write64', 'f37': 'compiler_read64'}
    workspace = {
        'schema': WORKSPACE_SCHEMA, 'entry': targets[entry],
        'modules': [
            {'core': {'schema': 'hepta.hia.program.v8', 'module': targets['roundtrip'],
                      'functions': [caller]}, 'exports': ['roundtrip'],
             'imports': [{'alias': 'f36', 'module': targets['f36'], 'symbol': 'f36'},
                         {'alias': 'f37', 'module': targets['f37'], 'symbol': 'f37'}]},
            {'core': {'schema': 'hepta.hia.program.v8', 'module': targets['f36'],
                      'functions': [selected['f36']]}, 'exports': ['f36'], 'imports': []},
            {'core': {'schema': 'hepta.hia.program.v8', 'module': targets['f37'],
                      'functions': [selected['f37']]}, 'exports': ['f37'], 'imports': []},
        ],
    }
    provenance = {
        'schema': 'hepta.audit.real-compiler-borrowed-write-slice.v2',
        'compiler_source_path': 'tests/fixtures/hia_selfhost_afe63724.hepta',
        'compiler_origin_revision': '1f42d962952a9ab76ac9d09be453d074e587b7fb',
        'compiler_origin_path': 'examples/hia_bootstrap/selfhost.hepta',
        'compiler_source_bytes': len(raw), 'compiler_source_sha256': COMPILER_SOURCE_SHA256,
        'whole_original_core_sha256': checked.sha256, 'original_functions': spans,
        'original_bodies_and_declarations_preserved': True,
        'new_HIA_function_bodies': ['roundtrip'],
        'new_caller_complete_core_sha256': combined.sha256,
        'actual_cross_module_calls': ['roundtrip -> f36', 'roundtrip -> f37'],
        'original_HIA_bodies_already_existed': True, 'resource_ABI_new_not_HIA_language': True,
        'workspace_sha256': sha256(bounded_json_wire(workspace, 8 << 20)).hexdigest(),
        'entry': entry, 'executed': False, 'f121_or_general_CFG_closed': False,
        'store_semantics': 'eight-independent-low-to-high-byte-stores-with-prefix-on-trap',
    }
    return workspace, provenance
