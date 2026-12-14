"""Explicit current v9 borrowed source fixtures; no native qualification.

The complete current compiler and its actual f35--f39 bodies are immutable
inputs.  In particular f37 retains buffer.load.u64.le.  The old v8 fixtures,
native profiles and their source authorities are not selected or rewritten.
"""
from __future__ import annotations

import ast
import copy
from hashlib import sha256
from pathlib import Path
import re
import sys

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_module_graph_native import WORKSPACE_SCHEMA
from hepta.hia_program import VerifiedProgram, verify_program
from hepta.hia_program_tools import bounded_json_wire
from hepta.hia_scalar_modules import _declared_effect_mask
from tools import hia_cli_custody_source_gate as custody

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_current_borrowed_source.py'
PROFILE = 'current-main-borrowed-source14.v1'
CORE_SCHEMA = 'hepta.hia.program.v9'
MEMORY_AUTHORITY = 'owned-exclusive-mutbuf.v1'
SOURCE = 'examples/hia_bootstrap/selfhost.hepta'
CURRENT_SOURCE = {'bytes': 475486, 'sha256': '0970f0d5fecf96f0e8fd206ff269202705760fcd8a484cde2776527b19435df2'}
RETAINED_COMPILER = {
    'head': 'dafd797f12c3175241d5977166a243db51b2cea7',
    'git_blob': '87bcf08aeec70fb62379ad18ec1e7d7169167685',
    'bytes': 466227, 'sha256': 'afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76',
}
FUNCTIONS = {
    'f35': {'bytes': 608, 'sha256': 'd5babe4d820731b017f5479c0c0a7fb52fcac03c8de83d1d02f5cec8bc13ee6e'},
    'f36': {'bytes': 2006, 'sha256': '30bbe3fdce59adcce98f8d59513e8e2891a64c145a1c3d75a472385f9a8bcf05'},
    'f37': {'bytes': 189, 'sha256': 'a4b7295d304abb79250f926001adc189a2013474aea21317e9bd1ce37a3796c2'},
    'f38': {'bytes': 1006, 'sha256': '6121a7c3cddcd5d68cb255a7acd9b6130d7ce050818a907eab1e620dcd5aa91a'},
    'f39': {'bytes': 1050, 'sha256': '1efb217133ad6e76722809d839ffbf3983265de11d4c0261410ab48876f59237'},
}
GROUPS = {'write': ('f36', 'f37'), 'cfg': ('f35', 'f38', 'f39')}
RETAINED_FILES = {
    'tests/test_hia_mutable_borrowed_semantics.py':
        {'bytes': 48734, 'sha256': '0fce83242f03927e182645e319d3182729c37aabac49eace2bd0fc12e3515a49'},
    'tests/test_hia_borrowed_cfg_semantics.py':
        {'bytes': 64460, 'sha256': 'b1e4ce41954884ca99b2dbee19c5a57b93457202d695a9275e220c5ff1b39a9b'},
    'tools/hia_compiler_borrowed_write_workspace.py':
        {'bytes': 5389, 'sha256': 'e2b1e1e60972cbf2289a63d8abef24987aa161c51f0333eca758687b878c7d00'},
    'tools/hia_compiler_borrowed_cfg_workspace.py':
        {'bytes': 4912, 'sha256': 'c00a86e78fd35e3676d8dff0a421542bcd2207cd30705876e3ec4d842a4d2499'},
}
QUALIFICATION = {
    'historical_qualification_transferred': False,
    'physical_current_capture_rewritten': False,
    'legacy_native_profile_changed': False,
    'native_borrowed_controls_executed': False,
    'native_execution_qualified': False,
    'whole_cold_qualified': False,
    'installed_product_qualified': False,
    'whole_native_delivery_qualified': False,
    'whole_program_retirement': False,
}
SCALAR_TYPES = frozenset(('u64', 'usize', 'u8', 'bool'))
OPERATIONS = frozenset((
    'const', 'call', 'int.cast', 'buffer.load', 'buffer.store', 'buffer.load.u64.le',
    'int.shl.checked', 'int.shr.checked', 'int.add.wrap', 'int.sub.wrap',
    'int.mul.wrap', 'bit.and', 'bit.or', 'bit.xor', 'compare.eq',
))
EXECUTED_SOURCE = Path(__file__).read_bytes()


def require(value, message):
    if not value:
        raise ValueError('current borrowed source: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def checked_declarations():
    names = {'PROFILE', 'CORE_SCHEMA', 'MEMORY_AUTHORITY', 'SOURCE', 'CURRENT_SOURCE',
             'RETAINED_COMPILER', 'FUNCTIONS', 'GROUPS', 'RETAINED_FILES', 'QUALIFICATION'}
    found = set()
    for node in ast.parse(EXECUTED_SOURCE).body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in names:
                    expected = ast.literal_eval(node.value)
                    require(type(globals().get(target.id)) is type(expected)
                            and globals()[target.id] == expected,
                            'loaded literal source declaration differs: ' + target.id)
                    found.add(target.id)
    require(found == names, 'complete current source declarations required')
    for name in ('SCALAR_TYPES', 'OPERATIONS'):
        declarations = [node.value for node in ast.parse(EXECUTED_SOURCE).body
                        if isinstance(node, ast.Assign)
                        and any(isinstance(target, ast.Name) and target.id == name for target in node.targets)]
        require(len(declarations) == 1 and isinstance(declarations[0], ast.Call)
                and isinstance(declarations[0].func, ast.Name) and declarations[0].func.id == 'frozenset'
                and len(declarations[0].args) == 1 and not declarations[0].keywords
                and type(globals()[name]) is frozenset
                and globals()[name] == frozenset(ast.literal_eval(declarations[0].args[0])),
                'loaded current source admission set differs: ' + name)


def selection(source_profile, kind, memory_authority):
    checked_declarations()
    require(type(source_profile) is str and source_profile == PROFILE,
            'explicit current v9 source profile required')
    require(type(kind) is str and kind in GROUPS, 'explicit write or cfg source kind required')
    require(type(memory_authority) is str and memory_authority == MEMORY_AUTHORITY,
            'explicit owned-exclusive-mutbuf.v1 authority required')


def checked_spans(raw):
    checked_declarations()
    require(pin(raw) == CURRENT_SOURCE, 'complete current 0970 compiler source differs')
    require(raw.splitlines()[0] == b'hia-asm.v1 hepta.hia.program.v9 selfhost',
            'current compiler schema differs')
    spans = {}
    for name, expected in FUNCTIONS.items():
        found = list(re.finditer(rb'(?ms)^fn ' + name.encode() + rb'\([^\n]*\n.*?^end\n', raw))
        require(len(found) == 1 and pin(found[0].group()) == expected,
                'complete current function body differs: ' + name)
        spans[name] = found[0].group()
    return spans


def retained_sources(capture):
    for name, expected in RETAINED_FILES.items():
        require(pin(capture.read(name)) == expected, 'complete retained file differs: ' + name)


def admit_source(checked, *, source_profile, kind, memory_authority):
    """Admit bounded v9 source only; this cannot select an old native image."""
    selection(source_profile, kind, memory_authority)
    require(type(checked) is VerifiedProgram, 'verified complete Core required')
    document = verify_program(checked.as_dict()).as_dict()
    require(document['schema'] == CORE_SCHEMA and 'exports' not in document,
            'private current Core v9 without public resource exports required')
    for fn in document['functions']:
        params, blocks = fn['params'], fn['blocks']
        require(1 <= len(params) <= 16 and params[0]['type'] == 'mutbuf'
                and all(param['type'] == 'u64' for param in params[1:])
                and fn['returns'] == ['u64'] and 'return_loans' not in fn
                and _declared_effect_mask(fn['effects']) == 14
                and 1 <= len(blocks) <= (1 if kind == 'write' else 3),
                'one first mutbuf, later u64, mask14 and bounded blocks required')
        require(fn['entry'] == blocks[0]['id'] and blocks[0]['params'] == params,
                'first block must preserve all entry slots')
        indexes = {block['id']: index for index, block in enumerate(blocks)}
        reached = {blocks[0]['id']}
        for index, block in enumerate(blocks):
            bp = block['params']
            require(block['id'] in reached and 1 <= len(bp) <= 16 and bp[0]['type'] == 'mutbuf'
                    and all(param['type'] == 'u64' for param in bp[1:]),
                    'each reachable block must retain one first mutbuf and scalar slots')
            origin = bp[0]['name']
            types = {param['name']: param['type'] for param in bp}
            for operation in block['ops']:
                opcode, args, outs = operation['op'], operation['args'], operation['out']
                if opcode == 'buffer.store':
                    require(outs == [] and len(args) == 3 and args[0] == origin
                            and types.get(args[1]) == 'usize' and types.get(args[2]) == 'u8'
                            and operation['attrs'] == {},
                            'byte store must use the sole transferred mutbuf and have no output')
                    continue
                scalar_types = SCALAR_TYPES if kind == 'cfg' else SCALAR_TYPES - {'bool'}
                require(opcode in OPERATIONS and len(outs) == 1 and outs[0]['type'] in scalar_types,
                        'resource outputs or unsupported instructions')
                out_type = outs[0]['type']
                if opcode in ('buffer.load', 'buffer.load.u64.le'):
                    require(len(args) == 2 and args[0] == origin and types.get(args[1]) == 'usize'
                            and out_type == ('u8' if opcode == 'buffer.load' else 'u64')
                            and operation['attrs'] == {},
                            'load must retain the sole resource, usize index and exact width')
                elif opcode == 'int.cast':
                    pair = (types.get(args[0]), out_type) if len(args) == 1 else ()
                    require(pair in (('u64', 'usize'), ('u8', 'u64'), ('u64', 'u8'))
                            and operation['attrs'] == {'mode': 'wrap'},
                            'outside explicit wrap and zero-extension casts')
                elif opcode == 'call':
                    require(args and args[0] == origin and all(types.get(arg) == 'u64' for arg in args[1:])
                            and out_type == 'u64' and operation['attrs']['function'] != fn['name'],
                            'call must pass the sole descriptor and scalar arguments')
                elif opcode in ('int.shl.checked', 'int.shr.checked'):
                    require(len(args) == 2 and all(types.get(arg) == 'u64' for arg in args)
                            and out_type == 'u64', 'checked shift requires two u64 values')
                elif opcode == 'compare.eq':
                    require(kind == 'cfg' and len(args) == 2
                            and all(types.get(arg) == 'u64' for arg in args) and out_type == 'bool',
                            'CFG comparison requires two u64 inputs and a bool output')
                elif opcode != 'const':
                    require(out_type != 'bool' and len(args) == 2
                            and all(types.get(arg) == out_type for arg in args),
                            'scalar operation type mismatch')
                types[outs[0]['name']] = out_type
            term = block['term']
            if term['op'] == 'ret':
                require(len(term['values']) == 1 and types.get(term['values'][0]) == 'u64',
                        'one scalar u64 result required')
                continue
            require(kind == 'cfg' and term['op'] in ('jump', 'branch'),
                    'write source cannot transfer a resource across CFG edges')
            if term['op'] == 'branch':
                require(types.get(term['cond']) == 'bool', 'branch requires an actual bool')
                edges = (term['then'], term['else'])
            else:
                edges = (term,)
            for edge in edges:
                target, args = indexes.get(edge['target']), edge['args']
                require(target is not None and target > index, 'CFG edges must follow topological order')
                wanted = blocks[target]['params']
                require(len(args) == len(wanted) and args and args[0] == origin
                        and all(types.get(arg) == param['type']
                                for arg, param in zip(args, wanted, strict=True)),
                        'CFG edge must retain resource origin and exact scalar slots')
                reached.add(edge['target'])
    return document


def source_program(*, source_profile, kind, memory_authority):
    selection(source_profile, kind, memory_authority)
    held = custody.Capture(ROOT)
    try:
        require(held.read(SELF) == EXECUTED_SOURCE, 'executing current source profile changed')
        custody.code_identity.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
        retained_sources(held)
        raw = held.read(SOURCE)
        spans = checked_spans(raw)
        selected = {name: spans[name] for name in GROUPS[kind]}
        program = assemble_program(('hia-asm.v1 ' + CORE_SCHEMA + ' current_borrowed_' + kind + '\n').encode()
                                   + b''.join(selected.values()))
        admit_source(program, source_profile=source_profile, kind=kind, memory_authority=memory_authority)
        return program, selected
    finally:
        held.verify()


def workspace(*, source_profile, kind, memory_authority, entry):
    selection(source_profile, kind, memory_authority)
    names = GROUPS[kind]
    require(type(entry) is str and entry in (*names, *(('roundtrip',) if kind == 'write' else ())),
            'entry must name a current function or the explicit write roundtrip')
    checked, spans = source_program(source_profile=source_profile, kind=kind, memory_authority=memory_authority)
    functions = {fn['name']: fn for fn in checked.as_dict()['functions']}
    new_bodies = []
    if kind == 'write':
        params = [{'name': 'v0', 'type': 'mutbuf'}, {'name': 'v1', 'type': 'u64'},
                  {'name': 'v2', 'type': 'u64'}]
        functions['roundtrip'] = {
            'name': 'roundtrip', 'params': copy.deepcopy(params), 'returns': ['u64'],
            'effects': ['read', 'write', 'trap'], 'entry': 'b0',
            'blocks': [{'id': 'b0', 'params': copy.deepcopy(params), 'ops': [
                {'op': 'call', 'args': ['v0', 'v1', 'v2'], 'out': [{'name': 'v3', 'type': 'u64'}],
                 'attrs': {'function': 'f36'}},
                {'op': 'call', 'args': ['v0', 'v1'], 'out': [{'name': 'v4', 'type': 'u64'}],
                 'attrs': {'function': 'f37'}},
            ], 'term': {'op': 'ret', 'values': ['v4']}}],
        }
        new_bodies = ['roundtrip']
    combined = verify_program({'schema': CORE_SCHEMA, 'module': 'current_borrowed_' + kind,
                               'functions': list(functions.values())})
    admit_source(combined, source_profile=source_profile, kind=kind, memory_authority=memory_authority)
    modules = []
    targets = {name: 'current_borrowed_' + kind + '_' + name for name in functions}
    for name, fn in functions.items():
        calls = []
        for block in fn['blocks']:
            for operation in block['ops']:
                if operation['op'] == 'call' and operation['attrs']['function'] not in calls:
                    calls.append(operation['attrs']['function'])
        modules.append({'core': {'schema': CORE_SCHEMA, 'module': targets[name], 'functions': [copy.deepcopy(fn)]},
                        'exports': [name], 'imports': [
                            {'alias': called, 'module': targets[called], 'symbol': called} for called in calls]})
    result = {'schema': WORKSPACE_SCHEMA, 'entry': targets[entry], 'modules': modules}
    provenance = {
        'schema': 'hepta.hia.current-borrowed-source-fixture.v1', 'source_profile': PROFILE,
        'source_kind': kind, 'source_domain': 'current-0970-v9', 'core_schema': CORE_SCHEMA,
        'compiler_source_path': SOURCE, 'compiler_source_bytes': CURRENT_SOURCE['bytes'],
        'compiler_source_sha256': CURRENT_SOURCE['sha256'], 'memory_authority_intent': MEMORY_AUTHORITY,
        'storage_authority_granted_by_fixture': False, 'native_abi_selected': False,
        'original_functions': {name: {'original_name': name, 'source_text': raw.decode('ascii'),
                                     'source_bytes': len(raw), 'source_sha256': sha256(raw).hexdigest()}
                               for name, raw in spans.items()},
        'original_bodies_and_declarations_preserved': True, 'new_HIA_function_bodies': new_bodies,
        'complete_closure_core_sha256': combined.sha256,
        'workspace_sha256': sha256(bounded_json_wire(result, 8 << 20)).hexdigest(),
        'entry': entry, 'executed': False, 'f121_or_general_CFG_closed': False,
        'cfg_profile': 'one-to-three-topologically-ordered-blocks.v1' if kind == 'cfg' else None,
        'f35_order': 'read40-branch;zero-arm-write40-read24-write104;return0' if kind == 'cfg' else None,
        'qualification': {name: False for name in QUALIFICATION},
    }
    return result, provenance
