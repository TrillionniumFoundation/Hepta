"""Exact original compiler f121 resource closure for the new module kernel.

All ten function bodies already exist in HIA. This fixture preserves their
original bytes, parameter order, declared effects and loop/call structure. It
exercises module reachability of that closure; it is not the full compiler f0
or a claim about allocation, returned loans, u32 entries or recursive calls.
"""
from __future__ import annotations
import copy
from hashlib import sha256
from pathlib import Path
import re

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_module_graph_native import WORKSPACE_SCHEMA
from hepta.hia_program import verify_program
from hepta.hia_program_tools import bounded_json_wire

# This immutable source-only fixture is distinct from the active compiler.
# Missing source fixtures fail closed; no installed or active-source fallback.
COMPILER_SOURCE = Path(__file__).resolve().parents[1] / 'tests/fixtures/hia_selfhost_original_afe63724.hepta'
COMPILER_SOURCE_SHA256 = 'afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76'
FUNCTIONS = {
    "f35": {
        "sha256": "d5babe4d820731b017f5479c0c0a7fb52fcac03c8de83d1d02f5cec8bc13ee6e",
        "bytes": 608,
        "parameters": [
            "mutbuf",
            "u64"
        ],
        "blocks": 3,
        "operations": 11
    },
    "f36": {
        "sha256": "89966ad4a14411c6deffc2fe32fba4941f3bb02ef4c8230d16ce79b1b656f606",
        "bytes": 2265,
        "parameters": [
            "mutbuf",
            "u64",
            "u64"
        ],
        "blocks": 1,
        "operations": 62
    },
    "f37": {
        "sha256": "3898922bbb7b9025a33deaae6b28c367151a04a79f3ee395c94b695fb2c14b99",
        "bytes": 2170,
        "parameters": [
            "mutbuf",
            "u64"
        ],
        "blocks": 1,
        "operations": 59
    },
    "f38": {
        "sha256": "9f486c8c25dbc0ca42a0c319aead36e5d257949b792adfcf6d59cc512a63cb6f",
        "bytes": 1153,
        "parameters": [
            "mutbuf",
            "u64",
            "u64"
        ],
        "blocks": 1,
        "operations": 30
    },
    "f39": {
        "sha256": "1efb217133ad6e76722809d839ffbf3983265de11d4c0261410ab48876f59237",
        "bytes": 1050,
        "parameters": [
            "mutbuf",
            "u64"
        ],
        "blocks": 1,
        "operations": 27
    },
    "f96": {
        "sha256": "9b77a9bd0e30e0943b53a500420d474dbb05d8dec4d60594a1c68fbca5030953",
        "bytes": 486,
        "parameters": [
            "u64"
        ],
        "blocks": 1,
        "operations": 13
    },
    "f98": {
        "sha256": "5e2ebb36d0c333fed8c9bb89b68c642b55dd1dd74dcedf9dbba0c119588d10c0",
        "bytes": 430,
        "parameters": [
            "u64"
        ],
        "blocks": 1,
        "operations": 11
    },
    "f112": {
        "sha256": "7c7fdd92a5e913a5d3b92486f21085d74bd8f202f08e08210a40dc5cacfabb7d",
        "bytes": 1754,
        "parameters": [
            "readbuf",
            "mutbuf",
            "u64"
        ],
        "blocks": 8,
        "operations": 29
    },
    "f113": {
        "sha256": "ba48d822a4bb1bdfde20ffbaa03df4733764e01476d9632fcc25c6e4096693d0",
        "bytes": 1589,
        "parameters": [
            "readbuf",
            "mutbuf",
            "u64",
            "u64",
            "u64"
        ],
        "blocks": 9,
        "operations": 17
    },
    "f121": {
        "sha256": "36161d46dc67382be4d54b9f01dab04cc5ad30f7fdd5c3ee8bb3a26605f86cf4",
        "bytes": 5668,
        "parameters": [
            "readbuf",
            "mutbuf"
        ],
        "blocks": 21,
        "operations": 101
    }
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
        if (len(matches) != 1 or len(matches[0].group()) != expected['bytes']
                or sha256(matches[0].group()).hexdigest() != expected['sha256']):
            raise ValueError('original compiler resource function span changed')
        fn = by_name[name]
        if ([param['type'] for param in fn['params']] != expected['parameters']
                or fn['returns'] != ['u64'] or fn['effects'] != ['read', 'write', 'trap']
                or len(fn['blocks']) != expected['blocks']
                or sum(len(block['ops']) for block in fn['blocks']) != expected['operations']):
            raise ValueError('original signature, declared effects or CFG changed')
        selected[name] = copy.deepcopy(fn)
        spans[name] = {'original_name': name, 'source_text': matches[0].group().decode(),
                       'source_bytes': expected['bytes'], 'source_sha256': expected['sha256']}
    return raw, checked, selected, spans


def _calls(fn):
    return tuple(dict.fromkeys(op['attrs']['function']
                              for block in fn['blocks'] for op in block['ops']
                              if op['op'] == 'call'))


def compiler_resource_workspace(*, entry='f121'):
    if type(entry) is not str or entry not in FUNCTIONS:
        raise ValueError('entry must be one of the exact ten original resource functions')
    raw, checked, selected, spans = _original()
    order, active, done = [], set(), set()

    def visit(name):
        if name not in selected or name in active:
            raise ValueError('fixture closure escapes its exact bodies or contains a call cycle')
        if name in done:
            return
        active.add(name)
        for target in _calls(selected[name]):
            visit(target)
        active.remove(name)
        done.add(name)
        order.append(name)

    visit(entry)
    if entry == 'f121' and set(order) != set(FUNCTIONS):
        raise ValueError('original f121 does not retain its exact ten-function closure')
    combined = verify_program({
        'schema': 'hepta.hia.program.v8', 'module': 'compiler_resource_fixture',
        'functions': [copy.deepcopy(selected[name]) for name in order],
    })
    targets = {name: 'compiler_resource_' + name for name in order}
    modules = []
    for name in order:
        modules.append({
            'core': {'schema': 'hepta.hia.program.v8', 'module': targets[name],
                     'functions': [copy.deepcopy(selected[name])]},
            'exports': [name],
            'imports': [{'alias': target, 'module': targets[target], 'symbol': target}
                        for target in _calls(selected[name])],
        })
    workspace = {'schema': WORKSPACE_SCHEMA, 'entry': targets[entry], 'modules': modules}
    calls = [{'caller': name, 'block': block['id'], 'target': op['attrs']['function']}
             for name in order for block in selected[name]['blocks'] for op in block['ops']
             if op['op'] == 'call']
    provenance = {
        'schema': 'hepta.audit.real-compiler-resource-slice.v1',
        'compiler_source_path': 'tests/fixtures/hia_selfhost_original_afe63724.hepta',
        'compiler_origin_revision': '1f42d962952a9ab76ac9d09be453d074e587b7fb',
        'compiler_origin_path': 'examples/hia_bootstrap/selfhost.hepta',
        'compiler_source_bytes': len(raw), 'compiler_source_sha256': COMPILER_SOURCE_SHA256,
        'whole_original_core_sha256': checked.sha256,
        'original_functions': {name: spans[name] for name in order},
        'original_bodies_and_declarations_preserved': True, 'new_HIA_function_bodies': [],
        'complete_closure_core_sha256': combined.sha256,
        'function_dependency_order': order, 'cross_module_call_sites': calls,
        'functions': len(order),
        'blocks': sum(len(selected[name]['blocks']) for name in order),
        'operations': sum(len(block['ops']) for name in order for block in selected[name]['blocks']),
        'original_HIA_bodies_already_existed': True,
        'resource_module_ABI_new_not_HIA_language': True,
        'workspace_sha256': sha256(bounded_json_wire(workspace, 8 << 20)).hexdigest(),
        'logical_entry_source_name': entry, 'executed': False,
        'whole_f0_or_general_Core_closed': False,
        'returned_loans_allocation_and_call_recursion_admitted': False,
        'declared_effects_preserved': ['read', 'write', 'trap'],
        'mutation_semantics': 'ordered-byte-stores-with-exact-prefix-on-later-trap',
    }
    return workspace, provenance
