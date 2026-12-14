"""Construct a finite multi-object witness from actual compiler helper bodies.

This is fixture construction, not a compiler fallback. Both selected functions
are copied from the verified repository selfhost.hepta with their original
names, bodies, parameter/result types and read/write/trap declarations. The
only new body is an explicit zero-argument caller used to observe full results.
"""
from __future__ import annotations
import copy
from hashlib import sha256
import re

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_module_graph_native import WORKSPACE_SCHEMA
from hepta.hia_program_tools import bounded_json_wire
from pathlib import Path

# Immutable historical compiler fixture from Git 1f42d962952a9ab76ac9d09be453d074e587b7fb,
# examples/hia_bootstrap/selfhost.hepta (blob 87bcf08aeec70fb62379ad18ec1e7d7169167685).
# This witness keeps its original full-source and function pins while the
# current compiler continues to evolve. It does not qualify the current compiler.
COMPILER_SOURCE = Path(__file__).resolve().parents[1] / 'tests/fixtures/hia_selfhost_afe63724.hepta'
# The full source identity below is the actual 466,227-byte compiler, not a
# fabricated isolated implementation. The smaller hashes bind its two spans.
COMPILER_SOURCE_SHA256 = 'afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76'
FUNCTIONS = {
    'integer_type': ('f96', '9b77a9bd0e30e0943b53a500420d474dbb05d8dec4d60594a1c68fbca5030953'),
    'scalar_type': ('f98', '5e2ebb36d0c333fed8c9bb89b68c642b55dd1dd74dcedf9dbba0c119588d10c0'),
}
VALUES = tuple(range(18)) + (1 << 63, (1 << 64) - 1)
WEIGHTS = tuple(0x8100000000000001 + index * 0x001020304050607 for index in range(len(VALUES)))


def _constant(name, value):
    return {'op': 'const', 'args': [], 'out': [{'name': name, 'type': 'u64'}],
            'attrs': {'value': value}}


def _instruction(op, args, name, **attrs):
    return {'op': op, 'args': args, 'out': [{'name': name, 'type': 'u64'}], 'attrs': attrs}


def compiler_helper_workspace():
    raw = COMPILER_SOURCE.read_bytes()
    if len(raw) != 466227 or sha256(raw).hexdigest() != COMPILER_SOURCE_SHA256:
        raise ValueError('the exact real compiler helper source changed')
    original = assemble_program(raw)
    document = original.as_dict()
    by_name = {fn['name']: fn for fn in document['functions']}
    selected, spans = {}, {}
    for role, (name, expected) in FUNCTIONS.items():
        # Flat canonical HIA has no nested function terminators.
        pattern = rb'(?ms)^fn ' + name.encode() + rb'\([^\n]*\n.*?^end\n'
        matches = list(re.finditer(pattern, raw))
        if len(matches) != 1 or sha256(matches[0].group()).hexdigest() != expected:
            raise ValueError('an actual compiler helper body span changed')
        fn = by_name.get(name)
        if (fn is None or fn['params'] != [{'name': 'v0', 'type': 'u64'}]
                or fn['returns'] != ['u64'] or fn['effects'] != ['read', 'write', 'trap']):
            raise ValueError('an actual compiler helper declaration changed')
        selected[role] = copy.deepcopy(fn)
        spans[role] = {'original_name': name, 'source_bytes': len(matches[0].group()),
                       'source_sha256': expected,
                       'source_text': matches[0].group().decode('utf-8')}
    operations = [_constant('acc0', 0)]
    for index, (value, weight) in enumerate(zip(VALUES, WEIGHTS, strict=True)):
        operations.extend([
            _constant('input' + str(index), value),
            _instruction('call', ['input' + str(index)], 'class' + str(index), function='f98'),
            _constant('weight' + str(index), weight),
            _instruction('int.mul.wrap', ['class' + str(index), 'weight' + str(index)], 'term' + str(index)),
            _instruction('int.add.wrap', ['acc' + str(index), 'term' + str(index)], 'acc' + str(index + 1)),
        ])
    entry = {'name': 'entry', 'params': [], 'returns': ['u64'],
             'effects': ['read', 'write', 'trap'], 'entry': 'b0',
             'blocks': [{'id': 'b0', 'params': [], 'ops': operations,
                         'term': {'op': 'ret', 'values': ['acc' + str(len(VALUES))]}}]}
    caller = {'schema': document['schema'], 'module': 'compiler_scalar',
              'functions': [entry, selected['scalar_type']]}
    callee = {'schema': document['schema'], 'module': 'compiler_integer',
              'functions': [selected['integer_type']]}
    workspace = {'schema': WORKSPACE_SCHEMA, 'entry': 'compiler_scalar', 'modules': [
        {'core': caller, 'exports': ['entry'],
         'imports': [{'alias': 'f96', 'module': 'compiler_integer', 'symbol': 'f96'}]},
        {'core': callee, 'exports': ['f96'], 'imports': []},
    ]}
    classes = [int(value in {1, 2, 3, 4, 5, 10, 11, 12, 13, 14, 15, 16}) for value in VALUES]
    expected = sum(value * weight for value, weight in zip(classes, WEIGHTS, strict=True)) & ((1 << 64) - 1)
    provenance = {
        'schema': 'hepta.hia.real-compiler-helper-witness.v1',
        'compiler_source_path': 'tests/fixtures/hia_selfhost_afe63724.hepta',
        'compiler_origin_revision': '1f42d962952a9ab76ac9d09be453d074e587b7fb',
        'compiler_origin_path': 'examples/hia_bootstrap/selfhost.hepta',
        'compiler_source_bytes': len(raw), 'compiler_source_sha256': COMPILER_SOURCE_SHA256,
        'whole_original_core_sha256': original.sha256, 'original_functions': spans,
        'original_bodies_and_declarations_preserved': True,
        'new_body': 'entry', 'actual_cross_module_call': 'f98 -> f96',
        'values': list(VALUES), 'weights': list(WEIGHTS), 'expected_classes': classes,
        'expected_full_u64': expected, 'host_call_substitute': False,
        'workspace_sha256': sha256(bounded_json_wire(workspace, 8 << 20)).hexdigest(),
        'executed': False, 'general_selfhost_module_closure': False,
    }
    return workspace, provenance
