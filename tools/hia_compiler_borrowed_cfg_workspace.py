"""Exact original f35/f38/f39 closure for the finite borrowed CFG profile.

All three bodies already exist in the HIA compiler. This file preserves them,
including the three-block branch and the ordered four-byte reads/writes. It
does not close f121, arbitrary CFG, multiple resources or whole selfhost.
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
    'f35': 'd5babe4d820731b017f5479c0c0a7fb52fcac03c8de83d1d02f5cec8bc13ee6e',
    'f38': '9f486c8c25dbc0ca42a0c319aead36e5d257949b792adfcf6d59cc512a63cb6f',
    'f39': '1efb217133ad6e76722809d839ffbf3983265de11d4c0261410ab48876f59237',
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
            raise ValueError('original compiler CFG/word function span changed')
        fn = by_name[name]
        wanted = [{'name': 'v0', 'type': 'mutbuf'}, {'name': 'v1', 'type': 'u64'}]
        if name == 'f38':
            wanted.append({'name': 'v2', 'type': 'u64'})
        blocks = 3 if name == 'f35' else 1
        if (fn['params'] != wanted or fn['returns'] != ['u64']
                or fn['effects'] != ['read', 'write', 'trap'] or len(fn['blocks']) != blocks):
            raise ValueError('original resource declarations or CFG changed')
        selected[name] = copy.deepcopy(fn)
        spans[name] = {'original_name': name, 'source_text': matches[0].group().decode(),
                       'source_bytes': len(matches[0].group()), 'source_sha256': expected}
    return raw, checked, selected, spans


def compiler_borrowed_cfg_workspace(*, entry='f35'):
    if entry not in FUNCTIONS:
        raise ValueError('only exact original f35/f38/f39 is a fixture entry')
    raw, checked, selected, spans = _original()
    combined = verify_program({
        'schema': 'hepta.hia.program.v8', 'module': 'compiler_cfg_word_fixture',
        'functions': [selected[name] for name in FUNCTIONS],
    })
    targets = {'f35': 'compiler_cfg_update32',
               'f38': 'compiler_cfg_write32', 'f39': 'compiler_cfg_read32'}
    workspace = {
        'schema': WORKSPACE_SCHEMA, 'entry': targets[entry],
        'modules': [
            {'core': {'schema': 'hepta.hia.program.v8', 'module': targets['f35'],
                      'functions': [selected['f35']]}, 'exports': ['f35'],
             'imports': [{'alias': 'f39', 'module': targets['f39'], 'symbol': 'f39'},
                         {'alias': 'f38', 'module': targets['f38'], 'symbol': 'f38'}]},
            {'core': {'schema': 'hepta.hia.program.v8', 'module': targets['f38'],
                      'functions': [selected['f38']]}, 'exports': ['f38'], 'imports': []},
            {'core': {'schema': 'hepta.hia.program.v8', 'module': targets['f39'],
                      'functions': [selected['f39']]}, 'exports': ['f39'], 'imports': []},
        ],
    }
    provenance = {
        'schema': 'hepta.audit.real-compiler-borrowed-cfg-slice.v3',
        'compiler_source_path': 'tests/fixtures/hia_selfhost_afe63724.hepta',
        'compiler_origin_revision': '1f42d962952a9ab76ac9d09be453d074e587b7fb',
        'compiler_origin_path': 'examples/hia_bootstrap/selfhost.hepta',
        'compiler_source_bytes': len(raw), 'compiler_source_sha256': COMPILER_SOURCE_SHA256,
        'whole_original_core_sha256': checked.sha256, 'original_functions': spans,
        'original_bodies_and_declarations_preserved': True,
        'new_HIA_function_bodies': [],
        'complete_closure_core_sha256': combined.sha256,
        'actual_cross_module_calls': ['f35 -> f39', 'f35 -> f38'],
        'original_HIA_bodies_already_existed': True, 'resource_CFG_ABI_new_not_HIA_language': True,
        'workspace_sha256': sha256(bounded_json_wire(workspace, 8 << 20)).hexdigest(),
        'entry': entry, 'executed': False, 'f121_or_general_CFG_closed': False,
        'cfg_profile': 'one-to-three-topologically-ordered-blocks.v1',
        'store_semantics': 'four-independent-low-to-high-byte-stores-with-prefix-on-trap',
        'f35_order': 'read40-branch;zero-arm-write40-read24-write104;return0',
    }
    return workspace, provenance
