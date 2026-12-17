"""Partition complete, fixed compiler-owner Core without changing function bodies.

This is an explicit experiment for the four repository sources. It is not an
automatic partitioner in the ordinary compiler, a native graph observation or a
new owner-image selection. SCCs remain intact and all functions are retained.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from hepta.hia_agent_assembly import assemble_program
from experiments.hia_compiler_modules_v5_workspace import owner_selection
from experiments.hia_compiler_modules_v5_workspace.workspace_protocol import capture_workspace, wire

ROOT = Path(__file__).resolve().parents[2]
V5_CASTS = frozenset({('u64', 'usize'), ('u8', 'u64'), ('u64', 'u8'),
                      ('usize', 'u64'), ('u64', 'u32')})


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def counts(functions):
    blocks = [block for function in functions for block in function['blocks']]
    return {'functions': len(functions), 'blocks': len(blocks),
            'ops': sum(len(block['ops']) for block in blocks),
            'calls': sum(op['op'] == 'call' for block in blocks for op in block['ops'])}


def source_document(role):
    require(role in owner_selection.ROLES, 'fixed repository owner role required')
    relative, expected, _image, _size = owner_selection.ROLES[role]
    captured = owner_selection.capture_file(ROOT / relative, 1 << 20)
    require(digest(captured.raw) == expected, 'fixed owner source changed')
    document = assemble_program(captured.raw).as_dict()
    require(document['schema'] == 'hepta.hia.program.v8', 'original owner must provide complete Core v8')
    captured.recheck()
    return captured.raw, document


def strongly_connected_components(graph, rank):
    serial, indexes, low, active, stack, result = 0, {}, {}, set(), [], []

    def visit(node):
        nonlocal serial
        indexes[node] = low[node] = serial
        serial += 1
        active.add(node)
        stack.append(node)
        for target in sorted(graph[node], key=rank.__getitem__):
            require(target in graph, 'owner has an external unresolved function')
            if target not in indexes:
                visit(target)
                low[node] = min(low[node], low[target])
            elif target in active:
                low[node] = min(low[node], indexes[target])
        if indexes[node] == low[node]:
            group = []
            while True:
                target = stack.pop()
                active.remove(target)
                group.append(target)
                if target == node:
                    break
            result.append(sorted(group, key=rank.__getitem__))

    for name in sorted(graph, key=rank.__getitem__):
        if name not in indexes:
            visit(name)
    return result


def cast_inventory(document):
    inventory = {}
    for function in document['functions']:
        types = {row['name']: row['type'] for row in function['params']}
        for block in function['blocks']:
            types.update({row['name']: row['type'] for row in block['params']})
            for operation in block['ops']:
                types.update({row['name']: row['type'] for row in operation['out']})
        for block in function['blocks']:
            for index, operation in enumerate(block['ops']):
                if operation['op'] == 'int.cast':
                    key = (types[operation['args'][0]], operation['out'][0]['type'], operation['attrs']['mode'])
                    inventory.setdefault(key, []).append({'function': function['name'], 'block': block['id'], 'operation': index})
    return [{'from': a, 'to': b, 'mode': mode, 'sites': sites, 'count': len(sites),
             'admitted_by_original_v5_cast_pairs': (a, b) in V5_CASTS and mode == 'wrap'}
            for (a, b, mode), sites in sorted(inventory.items())]


def partition_document(document, *, role, parts=4):
    require(type(parts) is int and 2 <= parts <= 64, 'explicit module count required')
    require(type(role) is str and role in owner_selection.ROLES, 'fixed owner identity required')
    original = document['functions']
    rank = {function['name']: index for index, function in enumerate(original)}
    require(len(rank) == len(original) and 'f0' in rank, 'unique original function names and f0 required')
    by_name = {function['name']: function for function in original}
    graph = {function['name']: {operation['attrs']['function']
             for block in function['blocks'] for operation in block['ops'] if operation['op'] == 'call'}
             for function in original}
    require(all(target in rank for targets in graph.values() for target in targets), 'owner is not a complete closed program')
    components = strongly_connected_components(graph, rank)
    require(len(components) >= parts, 'too few SCCs for the explicit module count')
    require(not any('f0' in targets for targets in graph.values()), 'public owner root must not be an internal callee')
    root_group = next(group for group in components if 'f0' in group)
    require(root_group == ['f0'], 'public root must be its own SCC')
    components.remove(root_group)
    components.append(root_group)
    weights = {name: sum(len(block['ops']) for block in function['blocks'])
               for name, function in by_name.items()}
    groups, at = [], 0
    remaining = sum(weights.values())
    for ordinal in range(parts):
        if ordinal + 1 == parts:
            group = [name for component in components[at:] for name in component]
        else:
            target = (remaining + parts - ordinal - 1) // (parts - ordinal)
            group, used = [], 0
            last = len(components) - (parts - ordinal - 1)
            while at < last and (not group or used < target):
                component = components[at]
                group.extend(component)
                used += sum(weights[name] for name in component)
                at += 1
        require(group, 'empty owner module')
        groups.append(group)
        remaining -= sum(weights[name] for name in group)
    owner = {name: index for index, group in enumerate(groups) for name in group}
    module_names = [role + '_part_' + str(index) for index in range(parts)]
    imports = [{target for name in group for target in graph[name] if owner[target] != index}
               for index, group in enumerate(groups)]
    modules = []
    for index, group in enumerate(groups):
        functions = [deepcopy(by_name[name]) for name in sorted(group, key=rank.__getitem__)]
        visible = {name for targets in imports for name in targets if owner[name] == index}
        if 'f0' in group:
            visible.add('f0')
            require(visible == {'f0'}, 'public module would expose an additional executable entry')
        require(all(owner[target] < index for target in imports[index]), 'SCC packing introduced a module cycle')
        modules.append({'core': {'schema': document['schema'], 'module': module_names[index], 'functions': functions},
                        'imports': [{'alias': name, 'module': module_names[owner[name]], 'symbol': name}
                                    for name in sorted(imports[index], key=rank.__getitem__)],
                        'exports': sorted(visible, key=rank.__getitem__)})
    workspace = {'schema': 'hepta.hia.core-workspace.v1', 'entry': module_names[owner['f0']], 'modules': modules}
    require({function['name']: wire(function) for module in modules for function in module['core']['functions']}
            == {function['name']: wire(function) for function in original},
            'owner partition changed or omitted an original function body')
    capture = capture_workspace(wire(workspace), entry='f0')
    return workspace, {'role': role, 'parts': parts, 'complete_core_sha256': digest(wire(document)),
                       'counts': counts(original), 'SCCs': components, 'budgets': json.loads(capture.budgets_json),
                       'body_sha256': {name: digest(wire(function)) for name, function in by_name.items()},
                       'cast_inventory': cast_inventory(document),
                       'original_function_bodies_changed': False, 'native_graph_executed': False,
                       'automatic_default_partitioning_added': False}


def audit(output):
    output = output.resolve()
    require(output != ROOT and ROOT not in output.parents, 'audit output must be outside repository')
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    report = {'schema': 'hepta.audit.complete-owner-partition.v1', 'owners': [],
              'native_calls': 0, 'target_executions': 0}
    for role in owner_selection.ROLES:
        source, document = source_document(role)
        workspace, facts = partition_document(document, role=role)
        facts['source_sha256'] = digest(source)
        facts['workspace_sha256'] = digest(wire(workspace))
        report['owners'].append(facts)
        for suffix, raw in (('.source.hepta', source), ('.core.json', wire(document)), ('.workspace.json', wire(workspace))):
            path = output / (role + suffix)
            path.write_bytes(raw)
            path.chmod(0o600)
    path = output / 'partition.json'
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    path.chmod(0o600)
    return report
