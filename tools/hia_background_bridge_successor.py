"""Bind the background bridge's full-u64 return ABI to actual native products.

The previous generation and status-ABI declarations are immutable. This finite
successor selects the complete current error image at two existing projection
nodes, retains every guard and publication, and updates only independently typed
dependency identities. The full source and graph predecessors are recoverable.
Construction evidence is component evidence and grants no whole-release status.
"""
from __future__ import annotations

from copy import deepcopy
import gzip
from hashlib import sha256
import json
from pathlib import Path

from tools import hia_generation_composite_successor as previous
from tools import hia_native_toolchain_binding as graph
from tools.hia_current_package_successor import roundtrip

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_background_bridge_successor.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = 'docs/HIA_BACKGROUND_BRIDGE_SUCCESSOR_V1.json'
PROFILE_PIN = {'bytes': 41147, 'sha256': 'f2ef396db3794a427c38083d8eb679c0b5457dc259caec4d4074b8d45f17cac1'}
EVIDENCE = 'docs/hia_background_bridge_successor_evidence/native-derivation.json.gz'
OBSERVER = 'docs/hia_background_bridge_successor_evidence/observer.py.txt'
BUILDER_EVIDENCE = 'docs/hia_background_bridge_successor_evidence/source-builder.json'
BUILDER_OBSERVER = 'docs/hia_background_bridge_successor_evidence/source-builder.py.txt'
BOOT = 'examples/hia_bootstrap/'
STAGES = ('background_core', 'generation_root')
CATALOG = 'docs/HIA_GENERATION_IDENTITY_COMPONENT_CATALOG.json'
CATALOG_SOURCE = BOOT + 'generation_component_identity_catalog.hepta'
NATIVE_SOURCES = (BOOT + 'background_optimizer_bridge_paths.hepta',
                  BOOT + 'background_optimizer_bridge_paths_packer.hepta')
AUTHORS = ('tools/hia_background_optimizer_bridge_paths_bridge.S',
           'tools/generate_hia_background_optimizer_bridge_paths.py',
           'tools/generate_hia_background_optimizer_bridge_paths_packer.py')
RELATIONS = (*NATIVE_SOURCES, *AUTHORS, CATALOG, CATALOG_SOURCE)
ABI_SELECTION = ((237, 229, (2022, 2023), (211, 5, 1)),
                 (672, 463, (2029, 2030), (445, 5, 1)))
FALSE_CLAIMS = ('whole_cold_qualified', 'whole_release_qualified',
                'native_installation_qualified', 'full_hiastd_owner_execution',
                'historical_qualification_reused', 'native_limits_changed')


def require(condition, message):
    if not condition:
        raise ValueError('background bridge successor: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def checked_profile(profile):
    require(PROFILE_PIN is not None and pin(canonical(profile)) == PROFILE_PIN,
            'complete frozen ABI relation differs')
    require(profile['schema'] == 'hepta.hia.background-bridge-abi-successor.v1'
            and profile['base_commit'] == 'be1a7affa7ac7e68a08a05d4db2a928e792ac026'
            and set(profile['source_relations']) == set(RELATIONS)
            and set(profile['graphs']) == set(STAGES)
            and profile['catalog_component_ids'] == [1]
            and all(profile[name] is False for name in FALSE_CLAIMS),
            'source relation scope differs')
    return profile


def operands(operation, args):
    if operation in (1, 11, 12):
        return ()
    if operation in (2, 3, 4, 13, 15, 17):
        return args[:1]
    if operation == 6:
        require(len(args) == 3, 'native invocation arity differs')
        return args[0], args[2]
    if operation in (7, 8, 16):
        return args
    raise ValueError('background bridge successor: unregistered graph operation')


def roles(raw, stage):
    publications, nodes = graph.parse_graph(raw)
    require(graph.encode_graph(publications, nodes) == raw, 'noncanonical graph')
    definitions, users, names, dependencies = {}, {}, {}, {}
    changed = set(NATIVE_SOURCES) | ({CATALOG, CATALOG_SOURCE} if stage == 'generation_root' else set())
    for index, (operation, handle, args, payload) in enumerate(nodes):
        for parent in operands(operation, args):
            require(parent in definitions and definitions[parent][0] < index,
                    'undefined or forward graph operand')
            users.setdefault(parent, []).append(index)
        if handle:
            require(handle not in definitions, 'duplicate graph value')
            definitions[handle] = index, operation, args, payload
            selected = set().union(*(dependencies[parent] for parent in operands(operation, args)))
            if operation == 1:
                names[handle] = graph._capture_names(payload)
                selected = {path for _, path in names[handle] if path in changed}
            elif operation in (2, 3):
                require(args[0] in names, 'native operation has no complete capture')
                names[handle] = names[args[0]]
            elif operation == 4:
                require(len(args) == 3 and args[0] in names
                        and 0 <= args[1] < len(names[args[0]]) and args[2] in (0, 1),
                        'source/image projection differs')
                path = names[args[0]][args[1]][1]
                selected = {path} if path in changed else set()
            elif operation == 11 and payload == b'hia-background-native-component.so':
                selected = {'bridge-publication'}
            if stage == 'background_core' and handle in (229, 463):
                selected.add('full-u64-error-image')
            dependencies[handle] = selected
    require(sum(row[0] == 7 for row in nodes) == publications,
            'publication inventory differs')
    return publications, nodes, definitions, users, dependencies


def select_abi(nodes, stage, *, reverse=False):
    selected = list(nodes)
    if stage == 'background_core':
        for index, handle, status, full in ABI_SELECTION:
            before, after = (16, handle, status, b''), (4, handle, full, b'')
            require(selected[index] == (after if reverse else before),
                    'one of the two complete error ABI selections differs')
            selected[index] = before if reverse else after
    return selected


def rewrite(raw, stage, *, profile, reverse=False):
    checked_profile(profile)
    require(stage in STAGES, 'unregistered bridge graph')
    record = profile['graphs'][stage]
    require(pin(raw) == record['current' if reverse else 'previous'],
            'complete bridge graph endpoint differs')
    publications, source_nodes = graph.parse_graph(raw)
    nodes = list(source_nodes) if reverse else select_abi(source_nodes, stage)
    _, _, definitions, users, dependencies = roles(graph.encode_graph(publications, nodes), stage)
    require(len(nodes) == record['nodes'] and publications == record['publications']
            and sum(row[0] == 8 for row in nodes) == record['guards'],
            'original node, guard or publication domain changed')
    seen = set()
    for edit in record['edits']:
        index, handle, subject, view = (edit[key] for key in ('node', 'handle', 'subject', 'view'))
        field = edit['field']; operation = 13 if field == 'sha256' else 17
        require(field in ('sha256', 'bytes') and handle not in seen
                and dependencies[subject] and sorted(dependencies[subject]) == edit['dependencies']
                and definitions[view] == (edit['view_node'], operation, (subject,), b'')
                and definitions[handle][:3] == (index, 12, ())
                and users[handle] == edit['consumers'], 'typed identity relation differs')
        before, after = bytes.fromhex(edit['before_hex']), bytes.fromhex(edit['after_hex'])
        require(len(before) == len(after) == (32 if field == 'sha256' else 8)
                and before != after and nodes[index] == (12, handle, (), after if reverse else before),
                'identity literal complete endpoint differs')
        for consumer in users[handle]:
            op, target, args, payload = nodes[consumer]
            require((op == 8 and not target and not payload and args in ((view, handle), (handle, view)))
                    or (op == 7 and not target and field == 'sha256' and args == (subject, handle))
                    or (op == 16 and field == 'bytes' and not payload),
                    'identity has an undeclared consumer')
        nodes[index] = 12, handle, (), before if reverse else after
        seen.add(handle)
    if reverse:
        nodes = select_abi(nodes, stage, reverse=True)
    result = graph.encode_graph(publications, nodes)
    require(pin(result) == record['previous' if reverse else 'current'],
            'complete graph forward/inverse replay differs')
    return result


def retained_graph(raw, stage, *, profile):
    if stage not in STAGES:
        return raw
    record = checked_profile(profile)['graphs'][stage]
    if pin(raw) == record['previous']:
        return raw
    original = rewrite(raw, stage, profile=profile, reverse=True)
    require(rewrite(original, stage, profile=profile) == raw, 'complete graph roundtrip differs')
    return original


def bind_graph(raw, stage, *, profile):
    if stage not in STAGES:
        return raw
    record = checked_profile(profile)['graphs'][stage]
    if pin(raw) == record['current']:
        retained_graph(raw, stage, profile=profile)
        return raw
    result = rewrite(raw, stage, profile=profile)
    require(retained_graph(result, stage, profile=profile) == raw, 'graph predecessor not recovered')
    return result


def predecessors(read, *, profile):
    checked_profile(profile)
    result = {name: roundtrip(read(name), row) for name, row in profile['source_relations'].items()}
    for stage, row in profile['graphs'].items():
        result[row['path']] = retained_graph(read(row['path']), stage, profile=profile)
    return result


def retained_reader(read, *, profile):
    values = predecessors(read, profile=profile)
    return lambda name: values[name] if name in values else read(name)


def load_profile(root=ROOT, *, read=None):
    root = Path(root)
    take = (lambda name: (root / name).read_bytes()) if read is None else read
    captures = {}
    def capture(name):
        raw = take(name)
        require(type(raw) is bytes and (name not in captures or captures[name] == raw),
                'captured source drift: ' + name)
        captures[name] = raw
        return raw
    try:
        require(capture(SELF) == EXECUTED_SOURCE, 'executing bridge reader differs')
        raw = capture(PROFILE); selected = checked_profile(json.loads(raw))
        require(canonical(selected) == raw, 'noncanonical bridge profile')
        for name, expected in selected['immutable_predecessors'].items():
            require(pin(capture(name)) == expected, 'immutable predecessor changed: ' + name)
        old = predecessors(capture, profile=selected)
        retained = lambda name: old[name] if name in old else capture(name)
        previous.load_profile(root, read=retained)
        before_catalog, current_catalog = json.loads(old[CATALOG]), json.loads(capture(CATALOG))
        restored = deepcopy(current_catalog)
        restored['components'][0] = before_catalog['components'][0]
        require(restored == before_catalog and current_catalog['components'][0]['id'] == 1,
                'component catalog changed beyond id 1')
        for name, expected in selected['evidence_files'].items():
            require(pin(capture(name)) == expected, 'complete native evidence differs: ' + name)
        compressed = capture(EVIDENCE)
        require(pin(compressed) == selected['native_evidence']['compressed'], 'native evidence archive differs')
        expanded = gzip.decompress(compressed)
        require(len(expanded) <= 8 << 20 and pin(expanded) == selected['native_evidence']['uncompressed'],
                'complete expanded native evidence differs')
        evidence = json.loads(expanded)
        require(canonical(evidence) == expanded and evidence['passed'] is True
                and evidence['budget_seconds'] == 1830 and evidence['per_native_call_seconds'] == 120
                and evidence['source_modified'] is False
                and all(evidence[name] is False for name in FALSE_CLAIMS if name != 'native_limits_changed')
                and evidence['observer'] == selected['evidence_files'][OBSERVER]
                and set(evidence['replay']) == set(STAGES), 'actual native component evidence scope differs')
        changed_graphs = {row['path'] for row in selected['graphs'].values()}
        historical_captures = changed_graphs | {CATALOG, CATALOG_SOURCE}
        for name, expected in evidence['source_inputs'].items():
            observed = old[name] if name in historical_captures else capture(name)
            require(pin(observed) == expected, 'complete native construction input differs: ' + name)
        builder = json.loads(capture(BUILDER_EVIDENCE))
        require(builder['passed'] is True and builder['actual_native_builder'] == evidence['capabilities']['builder']
                and builder['current_compiler'] == evidence['capabilities']['compiler']
                and builder['current_compiler_reproduced'] is True
                and builder['original_call_limits_preserved'] is True
                and len(builder['native_generations']) == 2
                and all(builder[name] is False for name in ('whole_cold_qualified',
                    'whole_release_qualified', 'native_installation_qualified', 'historical_qualification_reused')),
                'actual native builder source derivation differs')
        for name, expected in builder['source_inputs'].items():
            require(pin(capture(name)) == expected, 'native builder source changed: ' + name)
        for stage, row in selected['graphs'].items():
            observed = evidence['replay'][stage]
            require(observed['graph'] == row['current'] and observed['nodes'] == row['nodes']
                    and len(observed['comparisons']) == row['guards']
                    and all(item['matched'] is True for item in observed['comparisons'])
                    and not observed['literal_edits']
                    and evidence['discovery'][stage]['literal_edits'] == row['edits'],
                    'strict complete native graph replay differs')
        require(len(evidence['baseline']) == 13 and all(
            all(row['matched'] is True for row in stage['comparisons']) for stage in evidence['baseline'].values()),
            'complete current predecessor graph assertions were not retained')
        require(all(call['returncode'] == 0 and call['stderr'] == pin(b'')
                    and call['sealed_memfd'] is True and call['environment'] == {'PATH': ''}
                    for call in evidence['native_calls']), 'native component call failed')
        return selected
    finally:
        require(all(take(name) == raw for name, raw in captures.items()), 'terminal source readback drift')
