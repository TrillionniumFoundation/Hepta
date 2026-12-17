"""Reference-only admission and actual f121 four-module fixture transport.

No code bytes emitted by the prototype are mapped or executed here.  The
existing HIA module-graph algorithm runs in the ordinary Core interpreter.
The whole resolved Core is then admitted before partial module source is
spelled.  Imports remain declarations; this file never fabricates their bodies.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import struct
import time

from generate_compiler_module_v4 import HERE, REPO, MAGIC, PROFILE, counts
from hepta.hia_agent_assembly import assemble_program, _render_assembly_document
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import _Machine, _Owner, _View, HIAProgramTrap, HIAProgramBudgetExceeded
from hepta.hia_core_module_graph_native import encode_workspace, WORKSPACE_SCHEMA, SOURCE as GRAPH_SOURCE, RESULT, NONE
from tools.generate_hia_selfhost import function_names

TYPE_CODES = {'u64': 1, 'usize': 2, 'u8': 4, 'bool': 5, 'readbuf': 6, 'mutbuf': 7}
GROUPS = [('compiler_state', ('fail', 'put', 'get', 'state_put32', 'state_get32')),
          ('compiler_types', ('integer_type', 'scalar_type')),
          ('compiler_names', ('same_identifier', 'lookup_identifier')),
          ('compiler_exports', ('validate_exports',))]


def reference_run(checked, arguments, *, function='f0', max_steps=10_000_000):
    machine = _Machine(checked, max_steps, 16 << 20, None, 256)
    roots = []
    values = []
    definition = machine.functions[function]
    for index, (parameter, argument) in enumerate(zip(definition['params'], arguments, strict=True)):
        if parameter['type'] in ('readbuf', 'mutbuf'):
            root = _Owner(-1 - index, bytearray(argument))
            roots.append(root)
            values.append(_View(root, parameter['type'] == 'mutbuf'))
        else:
            values.append(argument)
    started = time.monotonic()
    try:
        returned = machine.invoke(definition, values)
        status = {'status': 'returned', 'values': returned}
    except (HIAProgramTrap, HIAProgramBudgetExceeded) as exc:
        status = {'status': type(exc).__name__, 'error': str(exc), 'code': exc.code}
    return status | {'steps': machine.steps, 'seconds': time.monotonic() - started}, [bytes(root.data) for root in roots]


def closure():
    raw = (REPO / 'examples/hia_bootstrap/selfhost.hepta').read_bytes()
    all_checked = assemble_program(raw)
    document = all_checked.as_dict()
    functions = {fn['name']: fn for fn in document['functions']}
    names = function_names()
    entry = names['validate_exports']
    seen, pending = set(), [entry]
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        seen.add(name)
        pending.extend(op['attrs']['function'] for block in functions[name]['blocks']
                       for op in block['ops'] if op['op'] == 'call')
    grouped = {names[name] for _module, group in GROUPS for name in group}
    assert grouped == seen, (grouped - seen, seen - grouped)
    selected = [deepcopy(fn) for fn in document['functions'] if fn['name'] in seen]
    checked = verify_program({'schema': document['schema'], 'module': 'actual_export_validator', 'functions': selected})
    owner = {names[name]: module for module, group in GROUPS for name in group}
    modules = []
    for module, group in GROUPS:
        actual = [deepcopy(functions[names[name]]) for name in group]
        foreign = {op['attrs']['function'] for fn in actual for block in fn['blocks']
                   for op in block['ops'] if op['op'] == 'call'
                   and owner[op['attrs']['function']] != module}
        modules.append({'core': {'schema': document['schema'], 'module': module, 'functions': actual},
                        'exports': [fn['name'] for fn in actual],
                        'imports': [{'alias': target, 'module': owner[target], 'symbol': target}
                                    for target in sorted(foreign, key=lambda x: int(x[1:]))]})
    workspace = {'schema': WORKSPACE_SCHEMA, 'entry': 'compiler_exports', 'modules': modules}
    provenance = {'source_sha256': sha256(raw).hexdigest(), 'whole_source_core_sha256': all_checked.sha256,
                  'closure_core_sha256': checked.sha256, 'counts': counts(checked.as_dict()),
                  'entry': entry, 'original_functions': sorted(seen, key=lambda x: int(x[1:])),
                  'original_bodies_preserved': True}
    return checked, workspace, provenance


def graph_admit(workspace):
    wire, frozen, definitions, callsites, source = encode_workspace(workspace)
    _magic, nm, nf, ni, nc, nx, *_ = struct.unpack_from('<10Q', wire)
    expected_size = 64 + 8 * (nm + ni + nc + nx)
    graph = assemble_program(GRAPH_SOURCE.read_bytes())
    status, regions = reference_run(graph, [wire, bytes(expected_size), bytes(8192)])
    assert status['status'] == 'returned' and status['values'] == [expected_size], status
    assert regions[0] == wire
    result = regions[1]
    assert struct.unpack_from('<8Q', result) == (RESULT, nm, nf, ni, nc, nx, 3, 0)
    order = struct.unpack_from('<' + str(nm) + 'Q', result, 64)
    targets = struct.unpack_from('<' + str(ni + nc) + 'Q', result, 64 + 8 * nm)
    public = struct.unpack_from('<' + str(nx) + 'Q', result, 64 + 8 * (nm + ni + nc))
    assert sorted(order) == list(range(nm)) and all(target < nf for target in targets)
    assert [definitions[target]['name'] for target in public if target != NONE] == ['f121']
    resolved = deepcopy(definitions)
    for (fi, bi, oi), target in zip(callsites, targets[ni:], strict=True):
        operation = resolved[fi]['blocks'][bi]['ops'][oi]
        # This exact fixture already has globally unique, original function
        # names.  Retain every body; check the HIA resolver chose that body.
        assert operation['attrs']['function'] == definitions[target]['name']
        operation['attrs']['function'] = definitions[target]['name']
    whole = verify_program({'schema': frozen['modules'][0]['core']['schema'],
                            'module': 'actual_export_validator_modules', 'functions': resolved})
    return {'engine': 'ordinary-HIA-Core-interpreter', 'graph_source_sha256': sha256(GRAPH_SOURCE.read_bytes()).hexdigest(),
            'graph_core_sha256': graph.sha256, 'fact_packet_sha256': sha256(wire).hexdigest(),
            'result_sha256': sha256(result).hexdigest(), 'module_order': list(order),
            'whole_resolved_core_sha256': whole.sha256, 'run': status,
            'imports': ni, 'calls': nc, 'exports': nx}


def packet(module, by_name, *, public=False):
    core = deepcopy(module['core'])
    if public:
        core['exports'] = list(module['exports'])
    source = _render_assembly_document(core).encode()
    name = core['module'].encode()
    imports = module['imports']
    result = bytearray(struct.pack('<8Q', MAGIC, 4, len(name), len(imports),
                                   len(module['exports']), len(source), 0, 0) + name)
    declarations = []
    for item in imports:
        function = by_name[item['symbol']]
        types = [TYPE_CODES[param['type']] for param in function['params']]
        assert function['returns'] == ['u64'] and set(function['effects']) == {'read', 'write', 'trap'}
        alias, target_module, symbol = (item[field].encode() for field in ('alias', 'module', 'symbol'))
        result.extend(struct.pack('<22Q', len(alias), len(target_module), len(symbol), len(types), 1,
                                  *types, *([0] * (16 - len(types))), 14))
        result.extend(alias + target_module + symbol)
        declarations.append(item | {'params': [p['type'] for p in function['params']],
                                    'returns': ['u64'], 'effects': function['effects']})
    for symbol in module['exports']:
        raw = symbol.encode()
        result.extend(struct.pack('<2Q', len(raw), len(raw)) + raw + raw)
    result.extend(source)
    assert len(result) <= 1 << 20
    return bytes(result), source, declarations


def build_fixture():
    checked, workspace, provenance = closure()
    graph = graph_admit(workspace)
    by_name = {fn['name']: fn for fn in checked.as_dict()['functions']}
    frames = []
    for module in workspace['modules']:
        name = module['core']['module']
        frame, source, declarations = packet(module, by_name, public=name == workspace['entry'])
        (HERE / (name + '.packet')).write_bytes(frame)
        (HERE / (name + '.hepta')).write_bytes(source)
        frames.append({'module': name, 'packet_bytes': len(frame), 'packet_sha256': sha256(frame).hexdigest(),
                       'source_sha256': sha256(source).hexdigest(), 'imports': declarations,
                       'functions': [fn['name'] for fn in module['core']['functions']]})
    report = {'profile': PROFILE, 'provenance': provenance, 'graph': graph, 'modules': frames,
              'framing': 'Python reference transport; native frontend remains unqualified',
              'native_object_execution': False}
    (HERE / 'closure_fixture.json').write_text(json.dumps(report, indent=2) + '\n')
    (HERE / 'closure_workspace.json').write_text(json.dumps(workspace, indent=2) + '\n')
    (HERE / 'closure.core.json').write_text(json.dumps(checked.as_dict(), indent=2) + '\n')
    return report


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--compile-reference', choices=[module for module, _ in GROUPS])
    args = parser.parse_args()
    if args.compile_reference:
        checked = verify_program(json.loads((HERE / 'compiler_module_v4.core.json').read_text()))
        name = args.compile_reference
        packet_bytes = (HERE / (name + '.packet')).read_bytes()
        status, regions = reference_run(checked, [packet_bytes, bytes(1 << 20), bytes(1 << 20)])
        status['workspace_error'] = struct.unpack_from('<Q', regions[2], 40)[0]
        status['source_unchanged'] = regions[0] == packet_bytes
        status['cursor'] = struct.unpack_from('<Q', regions[2], 0)[0]
        if status['status'] == 'returned' and 64 <= status['values'][0] <= 1 << 20:
            output = regions[1][:status['values'][0]]
            status['object_sha256'] = sha256(output).hexdigest()
            (HERE / (name + '.reference.o')).write_bytes(output)
        (HERE / (name + '.reference.json')).write_text(json.dumps(status, indent=2) + '\n')
        print(json.dumps(status, indent=2))
    else:
        result = build_fixture()
        print(json.dumps({'provenance': result['provenance'], 'graph': result['graph'],
                          'modules': [{key: value for key, value in row.items() if key != 'imports'}
                                      for row in result['modules']]}, indent=2))


if __name__ == '__main__':
    main()
