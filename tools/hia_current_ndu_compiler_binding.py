"""Select observed current NDU identities with complete original source inverses.

The original 99 input checks, eight publications, graph operations, comparisons
and budgets stay exact. No cold, installation or native DAG pass is inherited.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import importlib
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from types import FunctionType

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_compiler_source_successor as compiler
from tools import hia_native_toolchain_binding as graphs
from tools import generate_hia_ndu_package_members as package_author
from tools import generate_hia_ndu_evaluator_recipe as graph_author
from tools import hia_ndu_rank_release as rank_reader
from tools.hia_audit_package_successor import project

SELF = 'tools/hia_current_ndu_compiler_binding.py'
PROFILE = 'docs/HIA_CURRENT_NDU_COMPILER_BINDING_V1.json'
PROFILE_PIN = {'bytes': 59712, 'sha256': '98cd837c1f9b4d8e3d557d10e2a7f21452b33902ccf50b1b8c39fd53b9b08e32'}
PROFILE_NAME = 'current-compiler-v100'
BASE = 'f98c98e9109b7bed4b8896c2972ed51059d10085'
SOURCE_BASE = 'ad80d119f23ee2b2397df896daadff71a930fe84'
RANK = 'docs/HIA_NATIVE_NDU_RANK_BUILD.json'
LEAF = 'docs/HIA_NATIVE_NDU_EVALUATOR_BUILD.json'
GRAPH = 'examples/hia_bootstrap/release_stage_ndu_evaluator.hiastd'
POLICY = 'examples/hia_bootstrap/ndu_package_members.hepta'
OBSERVER = 'tools/qualify_hia_current_ndu_compiler_binding.py'
OBSERVATION = 'docs/HIA_CURRENT_NDU_COMPILER_CONSTRUCTION_V1.json'
CALLS = 'docs/HIA_CURRENT_NDU_COMPILER_NATIVE_CALLS_V1.json'
PACKAGE_AUTHOR = 'tools/generate_hia_ndu_package_members.py'
GRAPH_AUTHOR = 'tools/generate_hia_ndu_evaluator_recipe.py'
OLD_RANK = {'bytes': 18012, 'sha256': 'e97cb10f04a6eaf8e715d19c7f36b57305fce187688957f25af1a6a0bbae3630'}
OLD_POLICY = {'bytes': 274659, 'sha256': '2131e6717fd212059e1d633a975c72ebecde7dc4f0e0b63a453c863323156fd8'}
OLD_GRAPH = {'bytes': 101684, 'sha256': 'e02311ae33e5d2321ef6070273e5e565a75c6799c5541c7a5bcb4067704a8326'}
SOURCES = (compiler.SOURCE, 'examples/hia_bootstrap/core_admission.hepta',
           'examples/hia_bootstrap/json_canonical.hepta')
SOURCE_NODES = ((150, 103, SOURCES[1]), (162, 111, SOURCES[2]), (354, 239, SOURCES[0]))
PRODUCT_NODES = ((688, 9, 0, (553,), 'context'), (689, 9, 0, (401,), 'normalizer'),
                 (690, 9, 0, (516,), 'proof'), (1201, 12, 880, (), 'context'),
                 (1203, 12, 881, (), 'normalizer'), (1205, 12, 882, (), 'proof'))
FALSE_CLAIMS = ('historical_qualification_transferred', 'whole_cold_qualified',
                'whole_release_qualified', 'native_dag_qualified',
                'installed_release_qualified', 'worker_qualified',
                'ordinary_cold_admission_called_or_replaced')
EXECUTED_SOURCE = Path(__file__).read_bytes()


def require(value, message):
    if not value:
        raise ValueError('current NDU compiler: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable source bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def template(raw):
    selected, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$', b'PROFILE_PIN = None', raw)
    require(count == 1, 'one complete profile declaration required')
    return selected


def default_read(name):
    return compiler._read(ROOT / name)[0]


def checked_observation(read, profile):
    raw, calls_raw = read(OBSERVATION), read(CALLS)
    require(pin(raw) == profile['observation'] and pin(calls_raw) == profile['calls'],
            'complete actual NDU construction records differ')
    record, calls = (json.loads(value, object_pairs_hook=compiler._unique) for value in (raw, calls_raw))
    require(canonical(record) == raw and canonical(calls) == calls_raw
            and record['schema'] == 'hepta.hia.current-compiler-ndu-component.v1'
            and record['scope'] == 'CURRENT_COMPILER_COMPONENT_CONSTRUCTION_ONLY'
            and record['passed'] is True and record['source_and_seed_unchanged'] is True
            and record['actual_executed_function_code_verified'] is True
            and record['original_leaf_and_rank_producer_assertions_retained'] is True
            and record['all_eight_complete_publications_equal'] is True
            and record['native_calls_all_returned'] is True
            and record['native_calls'] == len(calls) == 170
            and record['independent_constructor_builds'] == record['independent_ndu_builds'] == 2
            and record['source_domain'] == 89 and record['rank_roles'] == 21
            and record['original_per_call_limit_seconds'] == 120
            and record['original_component_limit_seconds'] == 180
            and record['changed_complete_products'] == ['context', 'normalizer', 'proof']
            and record['changed_source_paths'] == sorted(SOURCES)
            and all(record[name] is False for name in FALSE_CLAIMS),
            'complete actual NDU construction domain or qualification differs')
    phases = ['current-constructor-1', 'current-constructor-2', 'current-ndu-discovery',
              'original-ndu-producers-1', 'original-ndu-producers-2']
    require([row['name'] for row in record['phases']] == phases
            and all(row['passed'] is True and 0 <= row['seconds'] <= 180
                    and row['original_limit_seconds'] == 180 for row in record['phases'])
            and [row['ordinal'] for row in calls] == list(range(170))
            and all(row['status'] == 'returned' and row['returncode'] == 0
                    and row['stderr'] == pin(b'') and row['stdout']['bytes'] > 0
                    and 0 <= row['seconds'] <= 120 and row['phase'] in phases for row in calls)
            and record['publications'][0] == record['publications'][1]
            and len(record['publications'][0]) == 8
            and record['previous_contract'] == OLD_RANK
            and record['compiler'] == compiler.CURRENT_COMPILER
            and record['current_contract'] == profile['relations'][RANK]['after'],
            'actual complete publications, calls or original deadlines differ')
    require(record['observer'] == pin(read(OBSERVER)), 'actual complete observer differs')
    require(set(record['executed_sources']) == set(profile['executed_sources']),
            'actual executed source inventory differs')
    for name, row in record['executed_sources'].items():
        require(row['source'] == profile['executed_sources'][name] == pin(read(name))
                and row['calls'] > 0 and row['definitions']
                and all(item['complete_nested_code_shape_checked'] is True
                        for item in row['definitions'].values()),
                'complete actual executed definition record differs: ' + name)
    return record


def rank_forward(raw, record):
    require(pin(raw) == OLD_RANK, 'complete original NDU rank declaration differs')
    old = rank_reader.checked_contract(raw)
    value = deepcopy(old)
    from tools.qualify_hia_current_ndu_compiler_binding import CURRENT_SOURCE_ENDPOINTS, QUALIFICATION
    require(set(CURRENT_SOURCE_ENDPOINTS) == set(SOURCES)
            and old['current_construction']['compiler'] == compiler.PREVIOUS_COMPILER,
            'original source/compiler domain differs')
    value['predecessor_contract_sha256'] = OLD_RANK['sha256']
    value['qualification_scope'] = QUALIFICATION
    for name, (before, after) in CURRENT_SOURCE_ENDPOINTS.items():
        require(old['source_files'][name] == before, 'original complete NDU source differs')
        value['source_files'][name] = after
    value['current_construction']['compiler'] = dict(compiler.CURRENT_COMPILER)
    value['current_construction']['source_builder'] = dict(record['source_builder'])
    require(set(record['products']) == set(old['products'])
            and old['rank_roles'] == record['unchanged_rank_roles']
            and len(old['source_files']) == 89 and len(old['rank_roles']) == 21,
            'complete NDU product, source or role domain differs')
    for role, identity in record['products'].items():
        if role not in ('context', 'normalizer', 'proof'):
            require(identity == {key: old['products'][role][key] for key in ('bytes', 'sha256')},
                    'independent complete NDU product changed')
        value['products'][role].update(identity)
    value['current_construction']['normalizer'] = record['products']['normalizer']
    value['context_construction']['context'] = record['products']['context']
    value['context_construction']['immutable_records'] = record['context_records']
    selected = canonical(value)
    rank_reader.checked_contract(selected)
    require(pin(selected) == record['current_contract'], 'complete actual current rank declaration differs')
    return selected


def graph_forward(raw, before_rank, after_rank):
    require(pin(raw) == OLD_GRAPH and pin(before_rank) == OLD_RANK,
            'complete original graph or contract differs')
    old, new = map(json.loads, (before_rank, after_rank))
    publications, nodes = graphs.parse_graph(raw)
    require(publications == 8 and len(nodes) == 1211 and len(raw) == 101684,
            'complete original NDU graph topology differs')
    result, edits = list(nodes), []
    def select(index, op, handle, args, before, after, role):
        require(nodes[index] == (op, handle, args, before) and len(before) == len(after) == 32,
                'typed complete original NDU identity differs: ' + role)
        result[index] = (op, handle, args, after)
        edits.append({'node': index, 'role': role, 'operation': op, 'handle': handle,
                      'operands': list(args), 'before': before.hex(), 'after': after.hex()})
    for index, handle, name in SOURCE_NODES:
        capture, pick = nodes[index - 2:index]
        require(capture[0] == 1 and pick == (4, handle, (capture[1], 0, 0), b'')
                and graphs._capture_names(capture[3]) == [(Path(name).name, name)],
                'source identity check is not bound to its exact named physical source')
        select(index, 9, 0, (handle,), bytes.fromhex(old['source_files'][name]),
               bytes.fromhex(new['source_files'][name]), 'source:' + name)
    for index, op, handle, args, role in PRODUCT_NODES:
        select(index, op, handle, args, bytes.fromhex(old['products'][role]['sha256']),
               bytes.fromhex(new['products'][role]['sha256']), 'product:' + role)
    for index, op, handle, args in ((108, 9, 0, (75,)), (1209, 12, 884, ())):
        select(index, op, handle, args, sha256(before_rank).digest(), sha256(after_rank).digest(), 'rank-contract')
    require(len(edits) == 11 and all(one[:3] == two[:3] for one, two in zip(nodes, result, strict=True))
            and len(graphs.encode_graph(publications, result)) == len(raw),
            'original NDU graph operations, operands or extent changed')
    return graphs.encode_graph(publications, result), sorted(edits, key=lambda row: row['node'])


class _Source:
    def __init__(self, name, read):
        self.name, self.read = name, read

    def read_bytes(self):
        return self.read(self.name)


class _Root:
    def __init__(self, read):
        self.read = read

    def __truediv__(self, name):
        return _Source(str(name), self.read)


def _scope(module, raw, updates):
    compiler._verify_module(module, raw)
    namespace = dict(vars(module), **updates)
    for name, value in vars(module).items():
        if type(value) is FunctionType and value.__globals__ is vars(module):
            function = FunctionType(value.__code__, namespace, value.__name__, value.__defaults__, value.__closure__)
            function.__kwdefaults__ = value.__kwdefaults__
            namespace[name] = function
    return namespace


def author_policy(read, *, profile_name, rank_pin):
    raw = read(PACKAGE_AUTHOR)
    require(profile_name in ('constructor-dispatch-v99', PROFILE_NAME)
            and profile_name not in package_author.RANK_PROFILE_PINS,
            'a separate explicit current NDU package profile is required')
    old_pins = dict(package_author.RANK_PROFILE_PINS)
    scope = _scope(package_author, raw, {'RANK_PROFILE_PINS': dict(old_pins, **{profile_name: rank_pin['sha256']})})
    rows = scope['inventory'](_Root(read), profile=profile_name)
    require(len(rows) == 99 and sum(bool(row['destination']) for row in rows) == 8,
            'complete original package input/publication domain differs')
    result = scope['render_assembly'](scope['document'](_Root(read), profile=profile_name)).encode('ascii')
    compiler._verify_module(package_author, raw)
    require(read(PACKAGE_AUTHOR) == raw and package_author.RANK_PROFILE_PINS == old_pins,
            'original complete package author or its profile pins changed')
    return result


def author_graph(read):
    raw = read(GRAPH_AUTHOR)
    with TemporaryDirectory(prefix='hia-current-ndu-author-') as directory:
        root = Path(directory)
        for name in (LEAF, RANK):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(read(name))
        scope = _scope(graph_author, raw, {'ROOT': root})
        result = scope['current_recipe']().binary()
        require(all((root / name).read_bytes() == read(name) for name in (LEAF, RANK)),
                'actual declaration changed during original graph author execution')
    compiler._verify_module(graph_author, raw)
    return result


def load_profile(root=ROOT):
    root = Path(root)
    require(root.absolute() == ROOT == root.resolve(strict=True), 'executing physical NDU checkout required')
    own = default_read(SELF)
    require(own == EXECUTED_SOURCE and PROFILE_PIN is not None, 'current NDU helper differs or is not frozen')
    compiler._verify_module(sys.modules[__name__], own)
    raw = default_read(PROFILE)
    require(pin(raw) == PROFILE_PIN, 'complete current NDU compiler profile differs')
    value = json.loads(raw, object_pairs_hook=compiler._unique)
    require(canonical(value) == raw and value['schema'] == 'hepta.hia.current-ndu-compiler-binding.v1'
            and value['profile'] == PROFILE_NAME and value['base_commit'] == BASE
            and value['source_base_commit'] == SOURCE_BASE
            and value['reader_template'] == pin(template(own))
            and set(value['relations']) == {RANK, GRAPH, POLICY}
            and set(value['source_relations']) == set(SOURCES)
            and value['graph_nodes'] == 1211 and value['publications'] == 8
            and value['source_files'] == 89 and value['package_inputs'] == 99
            and value['native_authority_paths_added'] == []
            and all(value[name] is False for name in FALSE_CLAIMS),
            'complete current NDU profile, topology or qualification differs')
    for name, expected in value['retained_inputs'].items():
        raw = default_read(name)
        require(pin(raw) == expected, 'complete retained NDU source differs: ' + name)
        if name.endswith('.py'):
            module = importlib.import_module(compiler._module_name(name))
            compiler._verify_module(module, raw)
    checked_observation(default_read, value)
    compiler.checked_generations(root)
    return value


def predecessor(name, raw, *, profile=None):
    selected = load_profile() if profile is None else profile
    rows = selected['source_relations'] if name in SOURCES else selected['relations']
    require(name in rows, 'source outside the complete named NDU relation')
    before = project(raw, rows[name], reverse=True)
    require(project(before, rows[name], reverse=False) == raw, 'complete NDU source forward replay differs')
    if name == compiler.SOURCE:
        require(before == compiler.source_predecessor(raw), 'original compiler source inverse disagrees')
    return before


def package_policy(read=default_read, *, profile=None):
    selected = load_profile() if profile is None else profile
    record = checked_observation(read, selected)
    rank_raw = read(RANK)
    relation = selected['relations'][RANK]
    require(pin(rank_raw) in (relation['before'], relation['after']), 'physical rank declaration endpoint differs')
    prior_rank = rank_raw if pin(rank_raw) == relation['before'] else predecessor(RANK, rank_raw, profile=selected)
    current_rank = rank_forward(prior_rank, record)
    prior_sources = {name: predecessor(name, read(name), profile=selected) for name in SOURCES}
    def old_read(name):
        return prior_rank if name == RANK else prior_sources[name] if name in prior_sources else read(name)
    def new_read(name):
        return current_rank if name == RANK else read(name)
    old = author_policy(old_read, profile_name='constructor-dispatch-v99', rank_pin=OLD_RANK)
    new = author_policy(new_read, profile_name=PROFILE_NAME, rank_pin=record['current_contract'])
    require(pin(old) == OLD_POLICY == selected['relations'][POLICY]['before']
            and pin(new) == selected['relations'][POLICY]['after']
            and predecessor(POLICY, new, profile=selected) == old,
            'complete original and current native package author replays differ')
    return new


def select_policy(previous, read=default_read):
    selected = load_profile()
    require(pin(previous) == OLD_POLICY, 'complete retained policy comparison is required first')
    result = package_policy(read, profile=selected)
    require(predecessor(POLICY, result, profile=selected) == previous,
            'selected policy does not preserve the complete retained comparison')
    return result


def prepare(root=ROOT, *, write=False):
    selected = load_profile(root)
    held = {}
    def read(name):
        row = compiler._read(ROOT / name)
        if name in held:
            require(held[name] == row, 'physical NDU source changed during selection: ' + name)
        held[name] = row
        return row[0]
    for name in (SELF, PROFILE, *selected['retained_inputs'], OBSERVATION, CALLS, *SOURCES):
        read(name)
    record = checked_observation(read, selected)
    before = {}
    for name, relation in selected['relations'].items():
        raw = read(name)
        require(pin(raw) in (relation['before'], relation['after']), 'physical complete NDU endpoint differs: ' + name)
        before[name] = raw if pin(raw) == relation['before'] else predecessor(name, raw, profile=selected)
    rank = rank_forward(before[RANK], record)
    graph, edits = graph_forward(before[GRAPH], before[RANK], rank)
    outputs = {RANK: rank, GRAPH: graph, POLICY: package_policy(read, profile=selected)}
    require(edits == selected['graph_edits']
            and author_graph(lambda name: rank if name == RANK else read(name)) == graph
            and all(predecessor(name, raw, profile=selected) == before[name] for name, raw in outputs.items()),
            'complete original graph or source author replay differs')
    require(write or all(read(name) == raw for name, raw in outputs.items()), 'explicit current NDU authoring required')
    require(all(compiler._read(ROOT / name) == row for name, row in held.items()), 'physical NDU capture changed')
    if write:
        for name, raw in outputs.items():
            if held[name][0] != raw:
                (ROOT / name).write_bytes(raw)
    require(all(default_read(name) == raw for name, raw in outputs.items())
            and all(compiler._read(ROOT / name) == row for name, row in held.items() if name not in outputs)
            and load_profile(root) == selected, 'complete current NDU publication readback differs')
    return {'schema': 'hepta.hia.current-ndu-compiler-preparation.v1', 'profile': PROFILE_NAME,
            'current_files': sorted(outputs), 'graph_nodes': 1211, 'graph_identity_changes': len(edits),
            'publications': 8, 'source_files': 89, 'package_inputs': 99,
            'complete_predecessors_and_original_author_replays_verified': True,
            'native_authority_paths_added': [], **{name: False for name in FALSE_CLAIMS}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    print(json.dumps(prepare(args.root, write=args.write), sort_keys=True))


if __name__ == '__main__':
    from tools.hia_current_ndu_compiler_binding import main as selected_main
    selected_main()
