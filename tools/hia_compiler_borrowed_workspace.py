"""Retain the actual compiler f15 -> f37 resource slice without new bodies."""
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
    'f15': '0cd70d4d20d3e9fc0b2ac0dc1d60e53c6094b6d0db464d46a57f0ff1b1fabba9',
    'f37': '3898922bbb7b9025a33deaae6b28c367151a04a79f3ee395c94b695fb2c14b99',
}


def _original():
    raw = COMPILER_SOURCE.read_bytes()
    if len(raw) != 466227 or sha256(raw).hexdigest() != COMPILER_SOURCE_SHA256:
        raise ValueError('the exact original compiler source changed')
    checked = assemble_program(raw)
    document = checked.as_dict()
    by_name = {fn['name']: fn for fn in document['functions']}
    selected, spans = {}, {}
    for name, expected in FUNCTIONS.items():
        matches = list(re.finditer(rb'(?ms)^fn ' + name.encode() + rb'\([^\n]*\n.*?^end\n', raw))
        if len(matches) != 1 or sha256(matches[0].group()).hexdigest() != expected:
            raise ValueError('original borrowed compiler function span changed')
        fn = by_name[name]
        wanted = [{'name': 'v0', 'type': 'mutbuf'}]
        if name == 'f37':
            wanted.append({'name': 'v1', 'type': 'u64'})
        if (fn['params'] != wanted or fn['returns'] != ['u64']
                or fn['effects'] != ['read', 'write', 'trap'] or len(fn['blocks']) != 1):
            raise ValueError('original resource declarations changed')
        selected[name] = copy.deepcopy(fn)
        spans[name] = {'original_name': name, 'source_text': matches[0].group().decode(),
                       'source_bytes': len(matches[0].group()), 'source_sha256': expected}
    return raw, checked, selected, spans


def compiler_borrowed_workspace(*, entry='f15'):
    if entry not in ('f15', 'f37'):
        raise ValueError('only actual f15 or f37 is a fixture entry')
    raw, checked, selected, spans = _original()
    workspace = {
        'schema': WORKSPACE_SCHEMA,
        'entry': 'compiler_frame' if entry == 'f15' else 'compiler_read64',
        'modules': [
            {'core': {'schema': 'hepta.hia.program.v8', 'module': 'compiler_frame',
                      'functions': [selected['f15']]},
             'exports': ['f15'],
             'imports': [{'alias': 'f37', 'module': 'compiler_read64', 'symbol': 'f37'}]},
            {'core': {'schema': 'hepta.hia.program.v8', 'module': 'compiler_read64',
                      'functions': [selected['f37']]},
             'exports': ['f37'], 'imports': []},
        ],
    }
    provenance = {
        'schema': 'hepta.audit.real-compiler-borrowed-slice.v1',
        'compiler_source_path': 'tests/fixtures/hia_selfhost_afe63724.hepta',
        'compiler_origin_revision': '1f42d962952a9ab76ac9d09be453d074e587b7fb',
        'compiler_origin_path': 'examples/hia_bootstrap/selfhost.hepta',
        'compiler_source_bytes': len(raw), 'compiler_source_sha256': COMPILER_SOURCE_SHA256,
        'whole_original_core_sha256': checked.sha256, 'original_functions': spans,
        'original_bodies_and_declarations_preserved': True,
        'new_HIA_function_bodies': [], 'actual_cross_module_call': 'f15 -> f37',
        'original_HIA_bodies_already_existed': True, 'resource_ABI_new_not_HIA_language': True,
        'workspace_sha256': sha256(bounded_json_wire(workspace, 8 << 20)).hexdigest(),
        'entry': entry, 'executed': False, 'general_selfhost_module_closure': False,
    }
    return workspace, provenance


def original_dependency_slice(entry):
    """Admit a complete original closure; a negative finite-profile witness."""
    raw, checked, _selected, _spans = _original()
    document = checked.as_dict()
    by_name = {fn['name']: fn for fn in document['functions']}
    if type(entry) is not str or entry not in by_name:
        raise ValueError('an actual original compiler function is required')
    visited, pending = set(), [entry]
    while pending:
        name = pending.pop()
        if name in visited:
            continue
        visited.add(name)
        for block in by_name[name]['blocks']:
            for op in block['ops']:
                if op['op'] == 'call':
                    pending.append(op['attrs']['function'])
    names = [entry] + sorted(visited - {entry}, key=lambda name: int(name[1:]))
    result = verify_program({
        'schema': document['schema'], 'module': 'original_resource_closure',
        'functions': [copy.deepcopy(by_name[name]) for name in names],
    })
    return result, {'entry': entry, 'functions': names, 'source_sha256': sha256(raw).hexdigest(),
                    'whole_original_core_sha256': checked.sha256}
