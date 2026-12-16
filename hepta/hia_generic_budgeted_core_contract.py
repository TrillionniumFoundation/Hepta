"""Explicit whole-program requests for the retained budgeted Core object ABI.

Every call admits the complete supplied HIA or linked Core before projection.
The source is not restricted to one compiler digest or 127/128 functions.
All existing whole-Core type, effect, SSA, call, CFG and resource checks remain;
the retained scalar/borrowed object rules further restrict this native subset.
No producer, native image, selected authority, limit or legacy profile changes.
This module emits data only and never accepts a projection as an authority.
"""
from __future__ import annotations
import copy
import json
from . import hia_admitted_core_projection as projection
from . import hia_current_budgeted_core_contract as retained

PROFILE = 'hepta.hia.generic-budgeted-complete-modules.v1'
REQUEST_SCHEMA = 'hepta.hia.generic-budgeted-core-requests.v1'
INPUT_KINDS = ('hia-source', 'linked-core')
MAX_BYTES = projection.MAX_BYTES
PUBLIC_PARAMETERS = ['readbuf', 'mutbuf', 'mutbuf']
PUBLIC_RESULT = ['u32']


class GenericBudgetedCoreRejected(ValueError):
    pass


def _require(condition, message):
    if not condition:
        raise GenericBudgetedCoreRejected(message)


def _root(public_entry):
    projection._name(public_entry, 'public entry')
    _require(len(public_entry) <= 63, 'public name exceeds the retained wrapper entry bound')
    return public_entry


def project_generic_budgeted_core(input_bytes, partition_bytes, public_entry, *, input_kind):
    """Admit all original input bytes; project one explicit complete partition."""
    raw = projection._bytes(input_bytes, 'complete input')
    partition_raw = projection._bytes(partition_bytes, 'whole-program partition')
    partition = projection._partition(partition_raw)
    _require(partition['scope'] == 'whole-program' and partition['root'] is None,
             'generic budgeted modules require explicit whole-program coverage')
    entry = _root(public_entry)
    _require(type(input_kind) is str and input_kind in INPUT_KINDS,
             'an explicit input representation is required')
    if input_kind == 'hia-source':
        checked = projection.assemble_program(raw)
    else:
        checked = projection.verify_program(raw)
    document = checked.as_dict()
    _require(checked.structured_bytes is None and document['schema'] == 'hepta.hia.program.v9',
             'the retained object producer requires complete primitive v9 Core')
    _require(not document.get('exports', []),
             'the single borrowed-root interface cannot replace declared scalar public exports')
    _require(entry in {f['name'] for f in document['functions']}, 'public entry is absent')
    return projection._project_checked(checked, partition_raw,
        {'kind': PROFILE, 'input_kind': input_kind, 'input': projection._pin(raw), 'public_entry': entry})


def check_generic_budgeted_projection(input_bytes, partition_bytes, public_entry, projection_bytes, *, input_kind):
    raw = projection._bytes(projection_bytes, 'generic projection')
    expected = project_generic_budgeted_core(input_bytes, partition_bytes, public_entry, input_kind=input_kind)
    _require(raw == expected.projection_bytes, 'projection differs from complete original input and partition')
    return expected


def _acyclic(graph, *, permit_self):
    """Preserve the existing absence of mutually recursive source domains."""
    active, done = set(), set()
    for root in graph:
        if root in done:
            continue
        active.add(root)
        pending = [(root, iter(graph[root]))]
        while pending:
            name, targets = pending[-1]
            target = next(targets, None)
            if target is None:
                active.remove(name)
                done.add(name)
                pending.pop()
                continue
            _require(target in graph, 'graph target is absent')
            if permit_self and target == name:
                continue
            _require(target not in active, 'mutually recursive domain is outside this explicit profile')
            if target not in done:
                active.add(target)
                pending.append((target, iter(graph[target])))


def prepare_generic_budgeted_core_requests(input_bytes, partition_bytes, public_entry, projection_bytes, *, input_kind):
    checked = check_generic_budgeted_projection(input_bytes, partition_bytes, public_entry,
                                                projection_bytes, input_kind=input_kind)
    plan, core = json.loads(checked.projection_bytes), json.loads(checked.canonical_core)
    functions = {f['name']: f for f in core['functions']}
    selected = [f for m in plan['modules'] for f in m['projected_core']['functions']]
    _require(len(selected) == len(functions) and {f['name'] for f in selected} == set(functions)
             and not plan['omitted_function_indices'] and plan['whole_program_coverage'] is True,
             'every original function must appear exactly once')
    signatures = {name: retained._signature(fn) for name, fn in functions.items()}
    # These are the original complete body rules, including ordered resource
    # origins, full call signatures, edge copies, casts, and the narrow f45 self site.
    relations = {name: retained._core_function(fn, signatures) for name, fn in functions.items()}
    for function in functions.values():
        values = {p['name'] for b in function['blocks']
                  for p in [*b['params'], *(o for op in b['ops'] for o in op['out'])]}
        _require(len(values) <= 2048, 'function exceeds the retained 2048 allocated-value bound')
    _require(signatures[public_entry]['params'] == PUBLIC_PARAMETERS
             and signatures[public_entry]['returns'] == PUBLIC_RESULT,
             'public entry must use the retained readbuf/mutbuf/mutbuf to u32 ABI')
    _acyclic({name: set(retained._calls(fn)) for name, fn in functions.items()}, permit_self=True)
    module_graph = {m['name']: {i['module'] for i in m['imports']} for m in plan['modules']}
    _acyclic(module_graph, permit_self=False)
    requests = []
    for module in plan['modules']:
        module_core = copy.deepcopy(module['projected_core'])
        imports, interfaces = [], []
        for declaration in module['imports']:
            actual = retained._signature(functions[declaration['symbol']])
            _require(actual == declaration['signature'] == signatures[declaration['symbol']],
                     'import differs from complete actual target interface')
            interfaces.append({'target': declaration['symbol'], 'signature': copy.deepcopy(actual)})
            imports.append({'alias': declaration['alias'], 'module': declaration['module'],
                'symbol': declaration['symbol'], 'params': actual['params'],
                'returns': actual['returns'], 'effects': actual['effects']})
        public = [public_entry] if any(f['name'] == public_entry for f in module_core['functions']) else []
        exports = list(module['logical_exports'])
        if public:
            module_core['exports'] = public
            if public_entry not in exports:
                exports.append(public_entry)
        _require(len(module_core['functions']) + len(imports) <= projection.MAX_FUNCTION_RECORDS,
                 'definitions plus imports exceed the original 128 records')
        request = {'schema': retained.INPUT_SCHEMA, 'imports': imports,
            'exports': [{'local': n, 'symbol': n} for n in exports], 'core': module_core}
        requests.append({'module_index': module['index'], 'module': module['name'],
            'output_profile': 'elf' if public else 'flat', 'public_roots': public,
            'actual_import_interfaces': interfaces, 'json_input': request,
            'json_input_pin': projection._pin(projection._wire(request)),
            'source_function_indices': module['function_indices']})
    return projection._wire({'schema': REQUEST_SCHEMA,
        'status': 'WHOLE_PROGRAM_CORE_REQUESTS_UNEXECUTED', 'source_profile': PROFILE,
        'input_kind': input_kind, 'input': projection._pin(input_bytes),
        'partition': projection._pin(partition_bytes), 'public_entry': public_entry,
        'projection': projection._pin(checked.projection_bytes), 'core': projection._pin(checked.canonical_core),
        'actual_signatures': signatures, 'core_relations': relations, 'module_requests': requests,
        'object_profile': retained.PROFILE, 'input_schema': retained.INPUT_SCHEMA,
        'call_contract': {'root_initial_budget': retained.CALL_BUDGET,
            'max_call_depth': retained.MAX_CALL_DEPTH, 'max_call_stack_bytes': retained.MAX_CALL_STACK_BYTES,
            'internal_argument_registers': ['rdi','rsi','rdx'], 'logical_slot_bytes': 16,
            'callee_debit': '((frame_bytes + 16) << 9) | 1',
            'internal_call_budget_source': 'caller saved already-debited remainder; never refill',
            'public_wrapper_bytes': 18, 'public_root_parameters': PUBLIC_PARAMETERS,
            'public_root_result': 'u32', 'os_entry': 'trap',
            'retained_self_sites': {n:r['self_calls'] for n,r in relations.items() if r['self_calls']},
            'mutually_recursive_functions_or_modules_supported': False,
            'loop_iteration_fuel_provided': False, 'symbolic_origins_establish_physical_disjointness': False},
        'limits': {'modules': projection.MAX_MODULES,
            'module_functions_and_imports': projection.MAX_FUNCTION_RECORDS,
            'module_blocks': projection.MAX_BLOCKS, 'module_ordinary_operations': projection.MAX_OPERATIONS,
            'function_blocks': retained.MAX_PROFILE_BLOCKS},
        'whole_core_admitted': True, 'all_source_functions_projected_once': True,
        'object_emitted': False, 'linked': False, 'target_executed': False,
        'native_abi_qualified': False, 'old_profile_qualification_inherited': False})


def check_generic_budgeted_core_requests(input_bytes, partition_bytes, public_entry, projection_bytes,
                                         request_bytes, *, input_kind):
    raw = projection._bytes(request_bytes, 'generic complete requests')
    expected = prepare_generic_budgeted_core_requests(input_bytes, partition_bytes, public_entry,
                                                       projection_bytes, input_kind=input_kind)
    _require(raw == expected, 'requests differ from the actual complete source and all imports')
    return json.loads(expected)
