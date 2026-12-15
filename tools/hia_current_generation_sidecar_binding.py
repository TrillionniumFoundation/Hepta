"""Bind the current native sidecar without altering its original graph contract."""
from __future__ import annotations
import argparse
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import qualify_hia_current_generation_sidecar as observer
from tools import hia_current_release_toolchain_binding as previous
from tools.hia_audit_package_successor import project
compiler = observer.current
original = observer.original
SELF = 'tools/hia_current_generation_sidecar_binding.py'
PROFILE = 'docs/HIA_CURRENT_GENERATION_SIDECAR_BINDING_V1.json'
PROFILE_PIN = {'bytes': 17384, 'sha256': 'b3cffc422bcbf97c333eec5b09629b2a21a971b79faced8b7ee3d6475f9ebcec'}
PROFILE_NAME = 'current-compiler-generation-sidecar-v104'
OBSERVATION = 'docs/HIA_CURRENT_GENERATION_SIDECAR_CONSTRUCTION_V1.json'
OBSERVER = observer.SELF
GRAPH, STAGE, ARTIFACT = observer.GRAPH, observer.STAGE, observer.ARTIFACT
BASE = observer.proof.BASE
FALSE_CLAIMS = observer.proof.FALSE_CLAIMS
EXECUTED_SOURCE = Path(__file__).read_bytes()


def require(value, message):
    if not value:
        raise ValueError('current generation sidecar: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable source required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def read(name):
    return compiler._read(ROOT / name)[0]


def template(raw):
    result, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$', b'PROFILE_PIN = None', raw)
    require(count == 1, 'one explicit sidecar profile declaration required')
    return result


def transform(raw, profile, *, reverse=False):
    count, nodes = original.parse_graph(raw)
    require(count == 1 and len(nodes) == 1250 and sum(row[0] == 8 for row in nodes) == 392
            and original.encode_graph(count, nodes) == raw, 'complete original sidecar graph domain differs')
    edits = profile['literal_edits']
    require(len(edits) == 5 and len({row['node'] for row in edits}) == 5
            and {row['role'] for row in edits} == set(observer.TARGETS)
            and all(row['field'] == 'sha256' for row in edits),
            'five exact downstream complete-product digest updates required')
    changed = list(nodes)
    for row in edits:
        index = row['node']
        op, handle, args, payload = changed[index]
        before, after = row['before_hex'], row['after_hex']
        require(op == 12 and handle == row['handle'] and args == () and len(payload) == 32
                and payload.hex() == (after if reverse else before) and before != after,
                'exact sidecar digest literal preimage differs')
        changed[index] = op, handle, args, bytes.fromhex(before if reverse else after)
    result = original.encode_graph(count, changed)
    predecessor_raw = result if reverse else raw
    namespace, _ = observer.private_scope(read(observer.ORIGINAL), {
        'PINS': {STAGE: (len(predecessor_raw), pin(predecessor_raw)['sha256'], 1250, 1)},
        'TARGETS': {STAGE: observer.TARGETS}})
    graph = namespace['Graph'](STAGE, predecessor_raw, {}, None, 'source-binding')
    for row in edits:
        handle = row['handle']
        require(handle in graph.allowed
                and {key: row[key] for key in graph.allowed[handle]} == graph.allowed[handle],
                'sidecar update escapes its complete original typed comparison role')
        actual = profile['subjects'][row['role']]
        require(row['after_hex'] == actual['sha256'], 'sidecar update differs from its observed complete product')
    require(previous.bind_graph(predecessor_raw, STAGE, profile=previous.load_profile(ROOT)) == predecessor_raw,
            'complete sidecar predecessor is outside retained compiler binding')
    return result


def forward(raw, *, profile):
    require(pin(raw) == profile['relation']['before'], 'complete sidecar predecessor differs')
    result = transform(raw, profile)
    require(pin(result) == profile['relation']['after'] and transform(result, profile, reverse=True) == raw
            and project(raw, profile['relation'], reverse=False) == result,
            'complete sidecar forward transformation or inverse differs')
    return result


def predecessor(raw, *, profile=None):
    selected = load_profile() if profile is None else profile
    require(pin(raw) == selected['relation']['after'], 'complete current sidecar endpoint differs')
    result = transform(raw, selected, reverse=True)
    require(forward(result, profile=selected) == raw
            and project(raw, selected['relation'], reverse=True) == result,
            'complete sidecar inverse or forward replay differs')
    return result


def selected_graph(raw, *, profile=None, compiler_profile=None):
    selected = load_profile() if profile is None else profile
    toolchain = previous.load_profile(ROOT) if compiler_profile is None else compiler_profile
    if pin(raw) == selected['relation']['after']:
        raw = predecessor(raw, profile=selected)
    before = previous.bind_graph(raw, STAGE, profile=toolchain)
    return forward(before, profile=selected)


def git_predecessor(raw, *, profile=None, compiler_profile=None):
    selected = load_profile() if profile is None else profile
    toolchain = previous.load_profile(ROOT) if compiler_profile is None else compiler_profile
    current = selected_graph(raw, profile=selected, compiler_profile=toolchain)
    before = predecessor(current, profile=selected)
    return previous.retained_graph(before, STAGE, profile=toolchain)


def observed_input(take, name, profile):
    """Recover the exact proof reader recorded by the original sidecar run."""
    raw = take(name)
    if name == observer.proof.SELF:
        require(pin(raw) == profile['retained_inputs'][name], 'current proof reader differs')
        old_pin = {'bytes': 57761, 'sha256': 'ba45cc9351fda3b16c6002a12f69286371d6617b3f04329182ad439bf8d33a84'}
        line = b'PROFILE_PIN = ' + repr(observer.proof.PROFILE_PIN).encode()
        require(raw.count(line) == 1, 'one exact proof profile declaration required')
        raw = raw.replace(line, b'PROFILE_PIN = ' + repr(old_pin).encode(), 1)
    return raw


def checked_observation(take, profile):
    raw = take(OBSERVATION)
    require(pin(raw) == profile['observation'], 'complete native sidecar observation differs')
    report = json.loads(raw, object_pairs_hook=compiler._unique)
    require(canonical(report) == raw and report['schema'] == 'hepta.hia.current-generation-sidecar-component.v1'
            and report['scope'] == 'CURRENT_GENERATION_SIDECAR_COMPONENT_ONLY'
            and all(report[key] is True for key in ('passed', 'source_inputs_unchanged',
                'actual_executed_function_code_verified', 'original_complete_producer_code_unchanged',
                'complete_graph_inverse_verified', 'complete_comparison_order_retained',
                'two_current_constructions_identical'))
            and all(report[key] is False for key in (*FALSE_CLAIMS,
                'historical_clean_commit_qualification_transferred', 'native_recipe_qualification_claimed',
                'source_modified', 'physical_source_substitutions'))
            and report['budget_seconds'] == 1830 and report['per_native_call_seconds'] == 120
            and 0 <= report['elapsed_seconds'] <= 1830
            and report['original_comparison_count'] == 392 and report['original_node_count'] == 1250
            and report['original_publication_count'] == 1
            and report['original_producer'] == observer.ORIGINAL_PIN
            and report['observer'] == pin(take(OBSERVER))
            and report['compiler'] == compiler.CURRENT_COMPILER
            and report['source_builder'] == previous.load_profile(ROOT)['current_builder']
            and report['compiler_profile'] == {'path': previous.PROFILE, **previous.CONSTRUCTION_PROFILE}
            and report['explicit_identity_targets'] == profile['explicit_identity_targets'] == observer.TARGETS,
            'complete native sidecar scope, source, limits or typed identity roles differ')
    namespace, clones = observer.private_scope(take(observer.ORIGINAL), {})
    require(report['original_definition_inventory'] == sorted(clones),
            'complete original producer definition inventory differs')
    calls = report['native_calls']
    require(len(calls) == profile['native_call_count'] == 117
            and [row['ordinal'] for row in calls] == list(range(117))
            and all(row['returncode'] == 0 and row['stderr'] == pin(b'')
                    and row['sealed_memfd'] is True and row['environment'] == {'PATH': ''}
                    and row['per_call_limit_seconds'] == 120
                    and 0 <= row['elapsed_seconds'] <= 120 for row in calls),
            'complete actual sidecar native-call inventory or limits differ')
    require(report['previous_graph'] == profile['relation']['before']
            and report['candidate_graph'] == profile['relation']['after']
            and report['git_previous_graph'] == {key: profile['git_previous_blob'][key] for key in ('bytes', 'sha256')}
            and report['git_previous_blob'] == profile['git_previous_blob']['oid']
            and report['discovery']['literal_edits'] == profile['literal_edits']
            and report['discovery']['subjects'] == profile['subjects']
            and set(report['products']) == {ARTIFACT} and report['products'] == profile['products']
            and len(report['strict_replays']) == 2,
            'complete observed sidecar products or graph bindings differ')
    physical = previous.before_inventory(take(GRAPH), STAGE, profile=previous.load_profile(ROOT))
    before = predecessor(physical, profile=profile) if pin(physical) == profile['relation']['after'] else physical
    after = forward(before, profile=profile)
    count, nodes = original.parse_graph(before)
    checks = [(index, tuple(node[2])) for index, node in enumerate(nodes) if node[0] == 8]
    require(report['compiler_equality'] == {'import_handle': 203, 'compiled_handle': 96,
                'shared_sha256_literal': 205, 'shared_size_literal': 207,
                'unchanged_comparison_nodes': [297, 300, 416, 418]}
            and nodes[296] == (12, 205, (), bytes.fromhex(compiler.CURRENT_COMPILER['sha256']))
            and nodes[299] == (12, 207, (), struct.pack('<Q', compiler.CURRENT_COMPILER['bytes']))
            and [nodes[i] for i in (297, 300, 416, 418)] == [
                (8, 0, (204, 205), b''), (8, 0, (206, 207), b''),
                (8, 0, (284, 205), b''), (8, 0, (285, 207), b'')]
            and nodes[1020][0:2] == (16, 687) and nodes[1020][2][-1] == 96
            and nodes[1216][0:2] == (16, 831) and 692 in nodes[1216][2]
            and nodes[1027] == (6, 692, (665, 0, 687), b'')
            and nodes[1223] == (6, 836, (636, 0, 831), b'')
            and nodes[1232] == (6, 841, (658, 0, 836), b''),
            'original shared compiler comparisons or complete downstream data lineage differs')
    for observed, strict in [(report['discovery'], False), *[(row, True) for row in report['strict_replays']]]:
        require(observed['nodes'] == 1250 and observed['original_publications'] == 1
                and len(observed['comparisons']) == 392
                and [(row['node'], tuple(row['args'])) for row in observed['comparisons']] == checks
                and all(row['matched'] is (row['left'] == row['right']) for row in observed['comparisons'])
                and observed['publications'] == report['products']
                and observed['subjects'] == profile['subjects']
                and observed['native_recipe_qualification_claimed'] is False,
                'complete original sidecar comparison order, subjects or publications differ')
        require(observed['graph'] == pin(after if strict else before), 'sidecar comparison graph differs')
        if strict:
            require(observed['literal_edits'] == [] and all(row['matched'] for row in observed['comparisons']),
                    'complete current sidecar strict replay differs')
    for phase in ('discovery', 'strict-1', 'strict-2'):
        ordinals = []
        for index, input_role, output_role in (
                (1027, 'callable_packet', 'callable_object'),
                (1223, 'sidecar_packet', 'sidecar_object'),
                (1232, 'sidecar_object', 'library_product')):
            selected = [row for row in calls if row['label'] == 'sidecar:' + phase + ':node-' + str(index) + ':run']
            require(len(selected) == 1 and selected[0]['stdin'] == profile['subjects'][input_role]
                    and selected[0]['stdout'] == profile['subjects'][output_role],
                    'actual complete sidecar native input/output lineage differs')
            ordinals.append(selected[0]['ordinal'])
        require(ordinals == sorted(ordinals) and len(set(ordinals)) == 3,
                'actual complete sidecar native call order differs')
    require(profile['subjects']['library_product'] == report['products'][ARTIFACT],
            'actual sidecar publication does not select the native library')
    require(set(report['executed_sources']) == set(profile['executed_sources']),
            'complete actual sidecar executed source domain differs')
    for name, row in report['executed_sources'].items():
        require(row['source'] == profile['executed_sources'][name] == pin(observed_input(take, name, profile))
                and row['calls'] > 0 and row['definitions']
                and all(value['complete_nested_code_shape_checked'] is True for value in row['definitions'].values()),
                'actual sidecar executable source identity differs: ' + name)
    prefix = report['executing_source_root'] + '/'
    captures = {name[len(prefix):]: {key: value[key] for key in ('bytes', 'sha256')}
                for name, value in report['input_captures'].items() if name.startswith(prefix)}
    require(captures == profile['physical_source_captures'], 'complete physical sidecar input domain differs')
    for name, identity in captures.items():
        value = before if name == GRAPH else observed_input(take, name, profile)
        require(pin(value) == identity, 'complete captured sidecar input changed: ' + name)
    return report


def load_profile(root=ROOT):
    require(Path(root).resolve() == ROOT, 'reader must execute from the selected physical checkout')
    own = read(SELF)
    compiler._verify_module(sys.modules[__name__], own)
    require(own == EXECUTED_SOURCE and PROFILE_PIN is not None, 'sidecar reader source changed after loading')
    raw = read(PROFILE)
    require(pin(raw) == PROFILE_PIN, 'complete sidecar profile differs')
    profile = json.loads(raw, object_pairs_hook=compiler._unique)
    require(canonical(profile) == raw and profile['schema'] == 'hepta.hia.current-generation-sidecar-binding.v1'
            and profile['profile'] == PROFILE_NAME and profile['base_commit'] == BASE
            and profile['reader_template'] == pin(template(own))
            and profile['graph_nodes'] == 1250 and profile['graph_comparisons'] == 392
            and profile['publications'] == 1 and profile['native_authority_paths_added'] == []
            and profile['compiler_profile'] == previous.PROFILE_PIN
            and all(profile[name] is False for name in FALSE_CLAIMS),
            'complete sidecar profile scope or source template differs')
    for name, identity in profile['retained_inputs'].items():
        require(pin(read(name)) == identity, 'retained sidecar reader input differs: ' + name)
    checked_observation(read, profile)
    return profile


def prepare(root=ROOT, *, write=False):
    require(Path(root).resolve() == ROOT, 'one physical checkout required')
    profile = load_profile()
    raw, identity = compiler._read(ROOT / GRAPH)
    after = selected_graph(raw, profile=profile)
    before = git_predecessor(after, profile=profile)
    require(pin(before) == {key: profile['git_previous_blob'][key] for key in ('bytes', 'sha256')}
            and sha1(b'blob ' + str(len(before)).encode() + b'\0' + before).hexdigest()
                == profile['git_previous_blob']['oid'], 'whole retained Git predecessor differs')
    changed = raw != after
    if write and changed:
        temporary = ROOT / (GRAPH + '.current-sidecar.tmp')
        require(not temporary.exists(), 'sidecar publication temporary already exists')
        temporary.write_bytes(after)
        temporary.chmod((ROOT / GRAPH).stat().st_mode & 0o777)
        require(compiler._read(ROOT / GRAPH) == (raw, identity), 'sidecar source drifted before publication')
        temporary.replace(ROOT / GRAPH)
    require(read(GRAPH) == (after if write else raw), 'sidecar source readback differs')
    return {'profile': {'path': PROFILE, **PROFILE_PIN}, 'changed': changed,
            'previous_graph': pin(before), 'current_graph': pin(after),
            'whole_inverse_verified': True, **{name: False for name in FALSE_CLAIMS}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    print(json.dumps(prepare(write=args.write), sort_keys=True))


if __name__ == '__main__':
    from tools import hia_current_generation_sidecar_binding as executing
    executing.main()
