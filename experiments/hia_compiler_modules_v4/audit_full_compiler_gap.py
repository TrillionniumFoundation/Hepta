"""Inventory the actual complete compiler against the unchanged v4 producer.

This analysis neither extends v4 nor implements v5. Optional isolated probes
ask the existing compiler image to accept/reject each original function with
its real typed imports; emitted object bytes are never executed or linked.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workspace import REPO, SOURCE_ROOT
sys.path.insert(0, str(REPO))
from generate_compiler_module_v4 import counts, source_program, document as v4_document, MAGIC
from hepta.hia_agent_assembly import assemble_program, render_assembly, _render_assembly_document
from hepta.hia_core_module_graph_native import encode_workspace, WORKSPACE_SCHEMA, MAX_BYTES, RESULT, NONE
from tools import generate_hia_selfhost as base
from tools.hia_selfhost_limits import MODULE_MAX_RELOCATIONS

EXPECTED_COUNTS = {'functions': 126, 'blocks': 1515, 'ops': 8141,
                   'max_function_blocks': 64, 'max_block_params': 14, 'max_function_ssa': 894}
LIMITS = {'functions': 128, 'blocks': 1536, 'ops': 8192,
          'max_function_blocks': 256, 'max_block_params': 16, 'max_function_ssa': 2048}
RESOURCES = {'readbuf', 'mutbuf'}


def digest(raw):
    return sha256(raw).hexdigest()


def numeric(name):
    return int(name[1:])


def exact_policy():
    source = source_program()
    nodes = {node.name: node for node in ast.parse(source).body}
    checks = [node.test for node in nodes['module_instruction'].body if isinstance(node, ast.If)
              and isinstance(node.test, ast.BoolOp) and isinstance(node.test.op, ast.And)
              and all(isinstance(x, ast.Compare) and isinstance(x.left, ast.Name)
                      and x.left.id == 'op' and len(x.ops) == 1 and isinstance(x.ops[0], ast.NotEq)
                      and isinstance(x.comparators[0], ast.Constant) for x in node.test.values)]
    if len(checks) != 1:
        raise ValueError('v4 opcode-admission authoring shape changed; re-audit the classifier')
    tokens = {item.comparators[0].value for item in checks[0].values}
    names = {value: key for key, value in base.W.items()}
    operations = {names[value] for value in tokens} | {'buffer.store'}
    # Execute only these three closed, pure source-authoring predicates against
    # dictionary-backed function records. Native probes independently check the
    # resulting whole-function verdict, using the retained real HIA image.
    helpers = ('borrowed_signature', 'signature_resources', 'module_scalar_type')
    fragments = {name: ast.get_source_segment(source, nodes[name]) for name in helpers}
    namespace = {'get': lambda region, offset: region.get(offset, 0)}
    exec(compile('from __future__ import annotations\n' + '\n\n'.join(fragments.values()),
                 '<exact-v4-pure-admission-predicates>', 'exec'), namespace)
    return source, operations, namespace, fragments


def signature_record(function):
    values = {24: len(function['params'])}
    values.update({48 + i * 8: base.TYPES[param['type']]
                   for i, param in enumerate(function['params'])})
    return values


def signature_ok(function, predicates):
    return (len(function['returns']) == 1 and
            predicates['borrowed_signature'](signature_record(function), 0, len(function['params']),
                                              base.TYPES[function['returns'][0]]) == 1
            and set(function['effects']) == {'read', 'write', 'trap'})


def edges(term):
    if term['op'] == 'jump':
        return [{'target': term['target'], 'args': term['args']}]
    if term['op'] == 'branch':
        return [term['then'], term['else']]
    return []


def analyze_function(function, by_name, names, operations, predicates):
    params = [param['type'] for param in function['params']]
    types = {value['name']: value['type'] for block in function['blocks']
             for value in [*block['params'], *(out for op in block['ops'] for out in op['out'])]}
    reasons = defaultdict(list)
    def reject(reason, site):
        reasons[reason].append(site)
    if len(params) > 16:
        reject('signature_parameter_count', {'count': len(params)})
    if function['returns'] != ['u64']:
        reject('signature_result_not_u64', {'returns': function['returns']})
    if params.count('mutbuf') > 1:
        reject('signature_multiple_mutbuf_origins', {'positions': [i for i, t in enumerate(params) if t == 'mutbuf']})
    if 'readbuf' in params and 'mutbuf' not in params:
        reject('signature_readbuf_without_mutbuf', {'positions': [i for i, t in enumerate(params) if t == 'readbuf']})
    for i, typ in enumerate(params):
        if typ not in RESOURCES and typ != 'u64':
            reject('signature_scalar_parameter_not_u64', {'position': i, 'type': typ})
        if typ in RESOURCES and any(t not in RESOURCES for t in params[:i]):
            reject('signature_resource_after_scalar', {'position': i, 'type': typ})
    eligible_signature = signature_ok(function, predicates)
    if not eligible_signature and not reasons:
        reject('signature_other_v4_family_or_effect', {'params': params, 'effects': function['effects']})
    resource_count = predicates['signature_resources'](signature_record(function), 0)
    cast_pairs, opcodes = Counter(), Counter()
    resource_layouts = Counter()
    calls = []
    for block in function['blocks']:
        block_params = block['params']
        resource_layouts[tuple((i, p['type']) for i, p in enumerate(block_params) if p['type'] in RESOURCES)] += 1
        origin = {}
        if eligible_signature:
            valid_prefix = len(block_params) >= resource_count
            for i, param in enumerate(block_params):
                if i < resource_count:
                    valid_prefix &= param['type'] == params[i]
                    origin[param['type']] = param['name']
                else:
                    valid_prefix &= predicates['module_scalar_type'](base.TYPES[param['type']]) == 1
            if not valid_prefix:
                reject('block_resource_prefix', {'block': block['id'], 'params': block_params})
        for oi, operation in enumerate(block['ops']):
            op, args, outs = operation['op'], operation['args'], operation['out']
            opcodes[op] += 1
            site = {'block': block['id'], 'operation_index': oi, 'op': op}
            if op not in operations:
                reject('opcode_not_admitted', site)
            if op == 'buffer.store':
                if outs or len(args) != 3 or [types.get(x) for x in args] != ['mutbuf', 'usize', 'u8']:
                    reject('store_shape_or_types', site)
            elif len(outs) != 1:
                reject('instruction_result_arity', site | {'count': len(outs)})
            for out in outs:
                if predicates['module_scalar_type'](base.TYPES[out['type']]) != 1:
                    reject('instruction_result_type', site | {'type': out['type']})
            if op == 'int.cast':
                pair = (types[args[0]], outs[0]['type'], operation['attrs'].get('mode'))
                cast_pairs[pair] += 1
                if pair not in {('u64', 'usize', 'wrap'), ('u8', 'u64', 'wrap'), ('u64', 'u8', 'wrap')}:
                    reject('cast_pair_not_admitted', site | {'from': pair[0], 'to': pair[1], 'mode': pair[2]})
            if op.startswith('compare.') and [types[arg] for arg in args] != ['u64', 'u64']:
                reject('compare_operands_not_u64', site | {'types': [types[arg] for arg in args]})
            if op == 'call':
                callee = operation['attrs']['function']
                calls.append(callee)
                if callee == function['name']:
                    reject('recursive_self_call', site)
                if not signature_ok(by_name[callee], predicates):
                    reject('callee_signature_not_admitted', site | {'callee': callee, 'callee_name': names[callee]})
            if eligible_signature and op in {'call', 'buffer.load', 'buffer.store'}:
                for arg in args:
                    typ = types[arg]
                    if typ in RESOURCES and arg != origin.get(typ):
                        reject('resource_not_current_original_formal', site | {'argument': arg, 'type': typ})
        term = block['term']
        if term['op'] not in {'ret', 'jump', 'branch'}:
            reject('terminator_not_admitted', {'block': block['id'], 'term': term['op']})
        if term['op'] == 'ret' and (len(term['values']) != 1 or types[term['values'][0]] != 'u64'):
            reject('return_value_not_u64', {'block': block['id'], 'values': term['values']})
        for edge in edges(term):
            if edge['target'] == function['blocks'][0]['id']:
                reject('edge_to_first_block', {'block': block['id'], 'target': edge['target']})
            if eligible_signature:
                for i, arg in enumerate(edge['args']):
                    typ = types[arg]
                    if ((i < resource_count and (typ != params[i] or arg != origin.get(typ)))
                            or (i >= resource_count and predicates['module_scalar_type'](base.TYPES[typ]) != 1)):
                        reject('edge_resource_prefix_or_origin', {'block': block['id'], 'target': edge['target'], 'argument': arg})
    local_reasons = {key: values for key, values in reasons.items() if key != 'callee_signature_not_admitted'}
    unique_calls = sorted(set(calls), key=numeric)
    cfg = {block['id']: [edge['target'] for edge in edges(block['term'])] for block in function['blocks']}
    cycles = [group for group in components(cfg, root=None)
              if len(group) > 1 or group[0] in cfg[group[0]]]
    return {
        'function': function['name'], 'source_name': names[function['name']],
        'params': params, 'returns': function['returns'], 'effects': function['effects'],
        'blocks': len(function['blocks']), 'ops': sum(opcodes.values()), 'opcodes': dict(sorted(opcodes.items())),
        'signature_admitted': eligible_signature, 'local_rules_admitted': not local_reasons,
        'one_function_object_with_real_imports_admitted_prediction': not reasons,
        'direct_call_sites': len(calls), 'direct_callees': unique_calls,
        'CFG_cyclic_components': cycles,
        'cast_pairs': [{'from': a, 'to': b, 'mode': mode, 'count': count} for (a, b, mode), count in sorted(cast_pairs.items())],
        'resource_block_layouts': [{'positions': [{'slot': i, 'type': typ} for i, typ in layout], 'blocks': count}
                                   for layout, count in sorted(resource_layouts.items())],
        'rejections': {key: {'count': len(values), 'sites': values} for key, values in sorted(reasons.items())},
    }


def components(graph, root='f0'):
    serial, indexes, low, stack, active, result = 0, {}, {}, [], set(), []
    def visit(node):
        nonlocal serial
        indexes[node] = low[node] = serial; serial += 1
        stack.append(node); active.add(node)
        for target in graph[node]:
            if target not in indexes:
                visit(target); low[node] = min(low[node], low[target])
            elif target in active:
                low[node] = min(low[node], indexes[target])
        if low[node] == indexes[node]:
            group = []
            while True:
                item = stack.pop(); active.remove(item); group.append(item)
                if item == node: break
            result.append(sorted(group, key=numeric))
    for node in sorted(graph, key=numeric):
        if node not in indexes: visit(node)
    # Tarjan emits callee components first. Keep the sole external root last
    # if unreachable components followed its initial DFS traversal.
    if root is not None:
        root_group = next(group for group in result if root in group)
        if len(root_group) == 1 and not any(root in targets for targets in graph.values()):
            result.remove(root_group); result.append(root_group)
    return result


def dependency_closure(root, graph):
    seen, pending = set(), [root]
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name); pending.extend(graph[name])
    return seen


def partition(document, graph, sccs, parts):
    by_name = {fn['name']: fn for fn in document['functions']}
    weights = {name: sum(len(block['ops']) for block in fn['blocks']) for name, fn in by_name.items()}
    groups, current, used = [], [], 0
    target = (sum(weights.values()) + parts - 1) // parts
    for scc in sccs:
        weight = sum(weights[name] for name in scc)
        if current and used + weight > target and len(groups) < parts - 1:
            groups.append(current); current, used = [], 0
        current += scc; used += weight
    groups.append(current)
    if len(groups) != parts:
        raise ValueError('SCC packing no longer produces the requested candidate module count')
    owner = {name: index for index, group in enumerate(groups) for name in group}
    module_names = ['compiler_part_' + str(index) for index in range(parts)]
    imported = [{target for name in group for target in graph[name] if owner[target] != index}
                for index, group in enumerate(groups)]
    modules, budgets = [], []
    for index, group in enumerate(groups):
        functions = [deepcopy(by_name[name]) for name in sorted(group, key=numeric)]
        external = sorted(imported[index], key=numeric)
        visible = sorted({name for other, need in enumerate(imported) if other != index for name in need if owner[name] == index}
                         | ({'f0'} if 'f0' in group else set()), key=numeric)
        module = {'core': {'schema': document['schema'], 'module': module_names[index], 'functions': functions},
                  'imports': [{'alias': name, 'module': module_names[owner[name]], 'symbol': name} for name in external],
                  'exports': visible}
        modules.append(module)
        budget = counts(module['core'])
        budget['function_records_including_imports'] = budget['functions'] + len(external)
        assembly = _render_assembly_document(module['core']).encode()
        frame_size = 64 + len(module_names[index]) + len(assembly)
        frame_size += sum(176 + len(name) * 2 + len(module_names[owner[name]]) for name in external)
        frame_size += sum(16 + 2 * len(name) for name in visible)
        budget.update({'module': module_names[index], 'functions_original': sorted(group, key=numeric),
                       'imports': external, 'exports': visible, 'source_bytes': len(assembly),
                       'framing_bytes_with_same_v4_record_widths': frame_size,
                       'depends_on_modules': sorted({owner[name] for name in external}),
                       'fits_existing_count_and_frame_capacities': all(budget[key] <= value for key, value in LIMITS.items())
                           and budget['function_records_including_imports'] <= 128 and len(external) <= 127
                           and len(visible) <= 128 and frame_size <= 1 << 20,
                       'v5_output_object_size_not_yet_measured': True})
        budget['count_capacity_headroom'] = {key: value - budget[key] for key, value in LIMITS.items()}
        budget['function_record_capacity_headroom'] = 128 - budget['function_records_including_imports']
        # This is the existing universal relocation bound, independent of the
        # missing v5 semantics. It deliberately overcounts every operation as a
        # call and every block as two branches; it does not measure output bytes.
        budget['conservative_relocation_bound'] = (budget['ops'] + 2 * budget['blocks']
                                                    + 2 * budget['functions'] + 2)
        budget['relocation_bound_within_12000'] = budget['conservative_relocation_bound'] <= 12000
        budget['unqualified_capacities'] = ['native_v5_output_bytes', 'v5_Core_node_accounting',
                                           'native_frontend_JSON_node_and_depth_admission']
        if any(owner[name] >= index for name in external):
            raise ValueError('SCC module partition unexpectedly introduces a dependency cycle')
        budgets.append(budget)
    workspace = {'schema': WORKSPACE_SCHEMA, 'entry': module_names[owner['f0']], 'modules': modules}
    normalized = encode_workspace(workspace)
    return workspace, {'modules': parts, 'budgets': budgets,
                       'workspace_json_bytes': len(normalized[4]), 'facts_bytes': len(normalized[0]),
                       'facts_sha256': digest(normalized[0]), 'workspace_sha256': digest(normalized[4]),
                       'total_imports': sum(len(m['imports']) for m in modules),
                       'total_visibility_exports': sum(len(m['exports']) for m in modules),
                       'all_original_bodies_once': sorted(owner, key=numeric) == sorted(by_name, key=numeric),
                       'module_dependency_graph_acyclic': True,
                       'emitted_or_linked_as_v5': False}


def inventory(source_report_path):
    raw = (REPO / 'examples/hia_bootstrap/selfhost.hepta').read_bytes()
    checked = assemble_program(raw); document = checked.as_dict()
    if counts(document) != EXPECTED_COUNTS:
        raise ValueError('complete compiler counts changed; update the pinned audit deliberately')
    names = {value: key for key, value in base.function_names().items()}
    if set(names) != {fn['name'] for fn in document['functions']}:
        raise ValueError('semantic function-name mapping differs')
    v4_raw = (SOURCE_ROOT / 'sources/compiler_module_v4.hepta').read_bytes()
    v4 = assemble_program(v4_raw)
    retained = json.loads(source_report_path.read_bytes())
    if retained['after'] != counts(v4.as_dict()) or retained['source_sha256'] != digest(v4_raw):
        raise ValueError('v4 source_report does not match the actual retained HIA source')
    if render_assembly(v4_document()[0]).encode() != v4_raw:
        raise ValueError('regenerated v4 authoring is not byte-identical to shipped HIA')
    authoring, operations, predicates, fragments = exact_policy()
    by_name = {fn['name']: fn for fn in document['functions']}
    rows = [analyze_function(fn, by_name, names, operations, predicates) for fn in document['functions']]
    graph = {row['function']: row['direct_callees'] for row in rows}
    sccs = components(graph)
    local_ok = {row['function'] for row in rows if row['local_rules_admitted']}
    for row in rows:
        closure = dependency_closure(row['function'], graph)
        row['blocked_local_functions_in_dependency_closure'] = sorted(closure - local_ok, key=numeric)
        row['entire_dependency_closure_admitted_prediction'] = closure <= local_ok
    opcodes = Counter(op['op'] for fn in document['functions'] for block in fn['blocks'] for op in block['ops'])
    signatures = defaultdict(list)
    casts = Counter()
    for row in rows:
        signatures[(tuple(row['params']), tuple(row['returns']))].append(row['function'])
        for cast in row['cast_pairs']:
            casts[(cast['from'], cast['to'], cast['mode'])] += cast['count']
    reasons = {}
    for reason in sorted({reason for row in rows for reason in row['rejections']}):
        affected = [row for row in rows if reason in row['rejections']]
        reasons[reason] = {'functions': [row['function'] for row in affected],
                           'function_count': len(affected),
                           'site_count': sum(row['rejections'][reason]['count'] for row in affected)}
    partitions, workspaces = [], {}
    for parts in (2, 4):
        workspace, record = partition(document, graph, sccs, parts)
        workspaces[parts] = workspace; partitions.append(record)
    report = {
        'schema': 'hepta.audit.full-compiler-v4-gap.v2',
        'compiler_source': {'path': 'examples/hia_bootstrap/selfhost.hepta', 'sha256': digest(raw),
                            'bytes': len(raw), 'Core_sha256': checked.sha256, 'counts': counts(document)},
        'v4_source': {'path': 'experiments/hia_compiler_modules_v4/sources/compiler_module_v4.hepta',
                     'sha256': digest(v4_raw), 'counts': counts(v4.as_dict()),
                     'source_report_sha256': digest(source_report_path.read_bytes()), 'source_report_matches': True,
                     'regenerated_authoring_matches_shipped_HIA_bytes': True,
                     'authoring_sha256': digest(authoring.encode()), 'exact_pure_signature_predicates': fragments},
        'existing_limits': LIMITS | {'input_bytes': 1 << 20, 'output_bytes': 1 << 20, 'workspace_bytes': 1 << 20,
                                    'imports': 127, 'exports': 128, 'function_records_include_imports': True,
                                    'Core_nodes': base.MAX_CORE_NODES, 'relocations': MODULE_MAX_RELOCATIONS,
                                    'native_frontend_JSON_bytes': 8 << 20, 'native_frontend_JSON_nodes': 1 << 20,
                                    'native_frontend_JSON_depth': 128},
        'graph_encoder_limits': {'modules': 1024, 'functions': 1024, 'imports': 4096, 'call_sites': 16384,
                                 'exports': 1024, 'workspace_and_fact_bytes': MAX_BYTES,
                                 'source_sha256': digest((REPO / 'hepta/hia_core_module_graph_native.py').read_bytes())},
        'actual_opcode_inventory': dict(sorted(opcodes.items())), 'v4_allowed_operations': sorted(operations),
        'actual_signature_inventory': [{'params': list(params), 'returns': list(returns),
                                         'functions': names, 'count': len(names)}
                                        for (params, returns), names in sorted(signatures.items())],
        'actual_cast_inventory': [{'from': a, 'to': b, 'mode': mode, 'count': count}
                                  for (a, b, mode), count in sorted(casts.items())],
        'missing_opcode_families': {op: count for op, count in sorted(opcodes.items()) if op not in operations},
        'summary': {'functions': len(rows), 'signature_admitted': sum(row['signature_admitted'] for row in rows),
                    'functions_with_CFG_cycles': sum(bool(row['CFG_cyclic_components']) for row in rows),
                    'local_rules_admitted': len(local_ok),
                    'one_function_object_with_real_imports_admitted_prediction': sum(row['one_function_object_with_real_imports_admitted_prediction'] for row in rows),
                    'entire_dependency_closure_admitted_prediction': sum(row['entire_dependency_closure_admitted_prediction'] for row in rows)},
        'rejection_summary': reasons,
        'call_graph': {'call_sites': sum(row['direct_call_sites'] for row in rows),
                      'distinct_edges': sum(len(targets) for targets in graph.values()),
                      'SCC_count': len(sccs), 'maximum_SCC_functions': max(map(len, sccs)),
                      'cyclic_SCCs': [group for group in sccs if len(group) > 1 or group[0] in graph[group[0]]],
                      'callee_first_SCCs': sccs, 'reachable_from_f0': sorted(dependency_closure('f0', graph), key=numeric)},
        'candidate_partitions': partitions, 'functions': rows,
        'qualification': {'analysis_only': True, 'v4_or_production_rules_changed': False,
                          'v5_implemented': False, 'full_compiler_selfhosting_qualified': False,
                          'complete_cold_qualification_passed': False,
                          'native_probe_results_stored_separately_if_requested': True},
    }
    return report, document, workspaces


def function_packet(document, function):
    by_name = {fn['name']: fn for fn in document['functions']}
    imports = sorted({op['attrs']['function'] for block in function['blocks'] for op in block['ops']
                      if op['op'] == 'call' and op['attrs']['function'] != function['name']}, key=numeric)
    module = 'audit_' + function['name']
    core = {'schema': document['schema'], 'module': module, 'functions': [deepcopy(function)]}
    source = _render_assembly_document(core).encode()
    packet = bytearray(struct.pack('<8Q', MAGIC, 4, len(module), len(imports), 1, len(source), 0, 0) + module.encode())
    for name in imports:
        fn = by_name[name]; types = [base.TYPES[p['type']] for p in fn['params']]
        owner = b'original_compiler_peers'; symbol = name.encode()
        packet.extend(struct.pack('<22Q', len(symbol), len(owner), len(symbol), len(types),
                                  base.TYPES[fn['returns'][0]], *types, *([0] * (16 - len(types))), 14))
        packet.extend(symbol + owner + symbol)
    symbol = function['name'].encode()
    packet.extend(struct.pack('<2Q', len(symbol), len(symbol)) + symbol + symbol + source)
    return bytes(packet)


def native_probes(report, document, workspaces, manifest_path, graph_manifest_path, output):
    from native_transport import ExperimentalImageSelection
    from tools.qualify_hia_selfhost import invoke
    output.mkdir(parents=True, exist_ok=False)
    selected = ExperimentalImageSelection('object', str(manifest_path.resolve()), digest(manifest_path.read_bytes()))
    image = Path(selected.identity['image_path'])
    result = {'schema': 'hepta.audit.full-compiler-v4-native-admission.v1',
              'compiler_source_sha256': report['compiler_source']['sha256'],
              'selected_v4_owner': selected.identity, 'objects_executed': False,
              'objects_linked': False, 'v5_implemented': False, 'functions': [], 'graphs': [], 'mismatches': []}
    for function, expected in zip(document['functions'], report['functions'], strict=True):
        selected.check()
        packet = function_packet(document, function)
        receipt, emitted = invoke(output, function['name'], image, packet)
        if receipt.get('status') != 'returned' or receipt.get('abi_status') != 0 or receipt.get('source_unchanged') is not True:
            raise AssertionError({'failed_native_admission_probe': function['name'], 'receipt': receipt})
        value = receipt['core_u32']; accepted = 64 <= value <= 1 << 20
        if not accepted and value not in (0xffffffff, 0xfffffffe):
            raise AssertionError('unexpected full-width v4 native compiler result')
        row = {'function': function['name'], 'source_name': expected['source_name'], 'accepted': accepted,
               'predicted_accepted': expected['one_function_object_with_real_imports_admitted_prediction'],
               'core_u32': value, 'workspace_error': receipt['workspace_header']['40'],
               'packet_sha256': digest(packet), 'receipt_sha256': digest((output / (function['name'] + '.receipt.json')).read_bytes())}
        if accepted:
            obj = emitted[:value]; (output / (function['name'] + '.o')).write_bytes(obj)
            row.update({'object_bytes': len(obj), 'object_sha256': digest(obj)})
        if row['accepted'] != row['predicted_accepted']:
            result['mismatches'].append(row)
        result['functions'].append(row)
        (output / 'summary.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    selected.check()
    if graph_manifest_path is not None:
        graph = ExperimentalImageSelection('graph', str(graph_manifest_path.resolve()), digest(graph_manifest_path.read_bytes()))
        for parts, workspace in workspaces.items():
            wire, frozen, definitions, callsites, _raw = encode_workspace(workspace)
            nm, nf, ni, nc, nx = struct.unpack_from('<5Q', wire, 8)
            size = 64 + 8 * (nm + ni + nc + nx)
            receipt, returned = invoke(output, 'graph_' + str(parts), Path(graph.identity['image_path']), wire)
            if receipt.get('status') != 'returned' or receipt.get('abi_status') != 0 or receipt.get('core_u32') != size:
                raise AssertionError({'failed_candidate_graph': parts, 'receipt': receipt})
            data = returned[:size]; header = struct.unpack_from('<8Q', data)
            entry = next(i for i, module in enumerate(frozen['modules']) if module['core']['module'] == frozen['entry'])
            if header != (RESULT, nm, nf, ni, nc, nx, entry, 0):
                raise AssertionError('candidate graph result header differs')
            order = struct.unpack_from('<' + str(nm) + 'Q', data, 64)
            targets = struct.unpack_from('<' + str(ni + nc) + 'Q', data, 64 + 8 * nm)
            public = struct.unpack_from('<' + str(nx) + 'Q', data, 64 + 8 * (nm + ni + nc))
            if list(order) != list(range(parts)) or any(t >= nf for t in targets):
                raise AssertionError('candidate graph order or targets differ')
            aliases = [item for module in frozen['modules'] for item in module['imports']]
            if any(definitions[target]['name'] != item['symbol'] for target, item in zip(targets[:ni], aliases, strict=True)):
                raise AssertionError('candidate graph imported a different original function')
            for (fi, bi, oi), target in zip(callsites, targets[ni:], strict=True):
                if definitions[fi]['blocks'][bi]['ops'][oi]['attrs']['function'] != definitions[target]['name']:
                    raise AssertionError('candidate graph selected a different original call body')
            if any(t != NONE and t >= nf for t in public) or [definitions[t]['name'] for t in public if t != NONE] != ['f0']:
                raise AssertionError('candidate graph logical public compiler entry differs')
            (output / ('graph_' + str(parts) + '.result.bin')).write_bytes(data)
            result['graphs'].append({'modules': parts, 'facts_bytes': len(wire), 'facts_sha256': digest(wire),
                                     'result_bytes': size, 'result_sha256': digest(data),
                                     'module_order': list(order), 'actual_call_targets_checked': nc,
                                     'actual_import_targets_checked': ni, 'logical_public': ['f0'],
                                     'compiler_bodies_emitted_or_executed': False})
        graph.check(); result['selected_graph_owner'] = graph.identity
    result['status'] = 'NATIVE_ADMISSION_CLASSIFICATION_AGREEMENT_PASS' if not result['mismatches'] else 'CLASSIFIER_MISMATCH'
    result['accepted'] = sum(row['accepted'] for row in result['functions'])
    result['rejected'] = len(result['functions']) - result['accepted']
    (output / 'summary.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    if result['mismatches']:
        raise AssertionError({'native_classifier_mismatches': result['mismatches']})
    return result


def reconcile_native_observation(report, document, workspaces, directory):
    """Recheck a revised classifier against retained observations, without calls.

    In particular the first full native run disproved the initial prediction
    for f103's bool comparison. Keep that mismatch receipt and original model;
    a corrected model does not retroactively turn the earlier run into PASS.
    """
    from native_transport import ExperimentalImageSelection
    raw_summary = (directory / 'summary.json').read_bytes()
    observed = json.loads(raw_summary)
    if observed['compiler_source_sha256'] != report['compiler_source']['sha256']:
        raise ValueError('native observations used a different compiler source')
    identity = observed['selected_v4_owner']
    manifest_path = Path(identity['image_path']).parents[1] / 'native-transport-experiment/object.selection.json'
    selected = ExperimentalImageSelection('object', str(manifest_path), identity['manifest_sha256'])
    if selected.identity != identity or len(observed['functions']) != len(document['functions']):
        raise ValueError('native observation owner or inventory differs')
    rows = []
    for function, predicted, old in zip(document['functions'], report['functions'], observed['functions'], strict=True):
        name = function['name']; packet = function_packet(document, function)
        raw_receipt = (directory / (name + '.receipt.json')).read_bytes()
        receipt = json.loads(raw_receipt)
        raw_output = (directory / (name + '.output.bin')).read_bytes()
        if (old['function'] != name or predicted['function'] != name
                or (directory / (name + '.input.bin')).read_bytes() != packet
                or digest(packet) != old['packet_sha256']
                or digest(raw_receipt) != old['receipt_sha256']
                or receipt.get('input_sha256') != digest(packet)
                or receipt.get('artifact_sha256') != identity['image_sha256']
                or receipt.get('status') != 'returned' or receipt.get('abi_status') != 0
                or receipt.get('source_unchanged') is not True
                or receipt.get('forbidden_compiler_modules_loaded') != []
                or receipt.get('core_u32') != old['core_u32']):
            raise ValueError('retained native input/output/receipt binding differs: ' + name)
        accepted = 64 <= receipt['core_u32'] <= 1 << 20
        if accepted:
            obj = (directory / (name + '.o')).read_bytes()
            if len(obj) != receipt['core_u32'] or obj != raw_output[:len(obj)] or digest(obj) != old['object_sha256']:
                raise ValueError('retained actual object bytes differ: ' + name)
        elif receipt['core_u32'] not in (0xffffffff, 0xfffffffe):
            raise ValueError('retained full-width rejection differs: ' + name)
        if accepted != old['accepted'] or accepted != predicted['one_function_object_with_real_imports_admitted_prediction']:
            raise ValueError('revised classifier still differs from native observation: ' + name)
        rows.append({'function': name, 'accepted': accepted, 'workspace_error': old['workspace_error'],
                     'packet_sha256': digest(packet), 'receipt_sha256': digest(raw_receipt)})
    graph_identity = observed['selected_graph_owner']
    graph_manifest = manifest_path.with_name('graph.selection.json')
    graph = ExperimentalImageSelection('graph', str(graph_manifest), graph_identity['manifest_sha256'])
    if graph.identity != graph_identity or len(observed['graphs']) != len(workspaces):
        raise ValueError('retained native graph owner or inventory differs')
    for record in observed['graphs']:
        label = 'graph_' + str(record['modules'])
        wire, *_ = encode_workspace(workspaces[record['modules']])
        output = (directory / (label + '.output.bin')).read_bytes()
        receipt = json.loads((directory / (label + '.receipt.json')).read_bytes())
        result = (directory / (label + '.result.bin')).read_bytes()
        if ((directory / (label + '.input.bin')).read_bytes() != wire
                or digest(wire) != record['facts_sha256'] or digest(result) != record['result_sha256']
                or output[:len(result)] != result or len(result) != record['result_bytes']
                or receipt.get('core_u32') != len(result) or receipt.get('status') != 'returned'
                or receipt.get('abi_status') != 0 or receipt.get('source_unchanged') is not True
                or receipt.get('input_sha256') != digest(wire)
                or receipt.get('artifact_sha256') != graph_identity['image_sha256']):
            raise ValueError('retained graph facts/output/receipt differs')
    selected.check(); graph.check()
    return {'schema': 'hepta.audit.full-compiler-v4-reconciled-admission.v1',
            'status': 'REVISED_CLASSIFIER_MATCHES_RETAINED_126_NATIVE_OBSERVATIONS',
            'compiler_source_sha256': report['compiler_source']['sha256'],
            'revised_static_inventory_sha256': digest((json.dumps(report, indent=2, sort_keys=True) + '\n').encode()),
            'retained_native_summary_sha256': digest(raw_summary),
            'retained_native_status': observed['status'],
            'retained_initial_classifier_sha256': digest((directory / 'classifier-as-executed.py').read_bytes()),
            'initial_model_counterexamples': observed['mismatches'],
            'new_native_calls_during_reconciliation': 0,
            'accepted': sum(row['accepted'] for row in rows), 'rejected': sum(not row['accepted'] for row in rows),
            'functions': rows, 'graphs': observed['graphs'],
            'objects_linked_or_executed': False, 'v5_implemented': False,
            'full_compiler_selfhosting_qualified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-report', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--native-object-selection', type=Path)
    parser.add_argument('--native-graph-selection', type=Path)
    parser.add_argument('--probe-output', type=Path)
    parser.add_argument('--observed-native', type=Path)
    parser.add_argument('--reconciled-output', type=Path)
    args = parser.parse_args()
    report, document, workspaces = inventory(args.source_report)
    raw = (json.dumps(report, indent=2, sort_keys=True) + '\n').encode()
    if args.check:
        if args.output.read_bytes() != raw:
            raise SystemExit('complete compiler inventory differs from exact source')
    else:
        with args.output.open('xb') as stream: stream.write(raw)
    if args.native_object_selection is not None:
        if args.probe_output is None or args.check:
            raise ValueError('native probes require a fresh explicit output directory')
        observed = native_probes(report, document, workspaces, args.native_object_selection,
                                 args.native_graph_selection, args.probe_output)
        print(json.dumps({'native_status': observed['status'], 'accepted': observed['accepted'],
                          'rejected': observed['rejected'], 'graphs': observed['graphs']}))
    if args.observed_native is not None:
        if args.reconciled_output is None or args.native_object_selection is not None:
            raise ValueError('offline reconciliation needs its own explicit fresh result path')
        reconciled = reconcile_native_observation(report, document, workspaces, args.observed_native)
        with args.reconciled_output.open('x') as stream:
            stream.write(json.dumps(reconciled, indent=2, sort_keys=True) + '\n')
        print(json.dumps({key: reconciled[key] for key in ('status', 'accepted', 'rejected', 'new_native_calls_during_reconciliation')}))
    print(json.dumps({'source_sha256': report['compiler_source']['sha256'], 'summary': report['summary'],
                      'missing_opcodes': report['missing_opcode_families'],
                      'call_sites': report['call_graph']['call_sites'], 'SCCs': report['call_graph']['SCC_count'],
                      'maximum_SCC': report['call_graph']['maximum_SCC_functions']}))


if __name__ == '__main__':
    main()
