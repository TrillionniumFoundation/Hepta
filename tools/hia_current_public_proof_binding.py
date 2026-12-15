"""Compose actual current proof identities with the retained compiler layer.

Complete old sources remain recoverable. The fourteen-graph compiler reader,
historical constructors, original comparisons and budgets remain unchanged.
This source selection grants no complete release or installation qualification.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import importlib
import json
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_compiler_source_successor as compiler
from tools import hia_current_release_toolchain_binding as previous
from tools import hia_current_ndu_compiler_binding as ndu
from tools import hia_current_constructor_consumers as constructors
from tools import hia_current_depot_catalogs as catalogs
from tools import hia_proof_consumer_successor as consumer
from tools.hia_audit_package_successor import project

SELF = 'tools/hia_current_public_proof_binding.py'
PROFILE = 'docs/HIA_CURRENT_PUBLIC_PROOF_BINDING_V1.json'
PROFILE_PIN = {'bytes': 57761, 'sha256': '7b024e90d6334529f63ccda54d6d9cedffa7b8efd1ef8cc6b40357a3b5df7682'}
PROFILE_NAME = 'current-compiler-public-proof-v101'
BASE = previous.BASE
OBSERVER = 'tools/qualify_hia_current_public_proof_binding.py'
OBSERVATION = 'docs/HIA_CURRENT_PUBLIC_PROOF_CONSTRUCTION_V1.json'
CALLS = 'docs/HIA_CURRENT_PUBLIC_PROOF_NATIVE_CALLS_V1.json'
DECLARATION = 'docs/HIA_CURRENT_PUBLIC_PROOF_SOURCE_IDENTITIES_V1.json'
METADATA = constructors.METADATA
PROOF, BACKGROUND = (previous.graph_path(stage) for stage in ('proof', 'background_rank'))
PROOF_CATALOG, RUNTIME_CATALOG = catalogs.PROOF, catalogs.CONSTRUCTOR
FACTORY = 'examples/hia_bootstrap/generation_runtime_public_currentproof_factory.hepta'
PATHS = (METADATA, PROOF, BACKGROUND, PROOF_CATALOG, RUNTIME_CATALOG, FACTORY)
STAGES = ('proof', 'background_rank')
NORMALIZER, SCALAR = 'hia-nominal-constructor', 'hia-native-scalar-proof'
FACADE, CALL = 'hia-rank-public-proof.bin', 'hia-native-call-proof'
PRODUCTS = (CALL, SCALAR, NORMALIZER, FACADE)
OLD_METADATA = {'bytes': 3638, 'sha256': '3e67b022392291e7d81beb11d27eee670b5769c9da744310374f09f2be570134'}
OLD_FACTORY_NORMALIZER = '84619bd15d8408f52c04519af11664cc4fa52cac352e7ad6680b6d50429123c6'
RETAINED_FACTORY_BUILDER = '539ce9aab49b6f3e04517a511b08a6351421f86b978e03510ea3220e90f231e0'
SOURCE_LITERALS = (
    (355, 244, 'core_admission.hepta', 'source', 'bytes'),
    (358, 246, 'core_admission.hepta', 'source', 'sha256'),
    (361, 248, 'core_admission.hepta', 'image', 'bytes'),
    (364, 250, 'core_admission.hepta', 'image', 'sha256'),
    (403, 276, 'json_canonical.hepta', 'source', 'bytes'),
    (406, 278, 'json_canonical.hepta', 'source', 'sha256'),
    (409, 280, 'json_canonical.hepta', 'image', 'bytes'),
    (412, 282, 'json_canonical.hepta', 'image', 'sha256'),
)
PRODUCT_LITERALS = (
    (893, 560, SCALAR, 'bytes'), (896, 562, SCALAR, 'sha256'),
    (902, 567, CALL, 'bytes'), (905, 569, CALL, 'sha256'),
    (909, 572, NORMALIZER, 'bytes'), (912, 574, NORMALIZER, 'sha256'),
    (918, 579, FACADE, 'bytes'), (921, 581, FACADE, 'sha256'),
)
FALSE_CLAIMS = ('historical_qualification_transferred', 'whole_cold_qualified',
                'whole_release_qualified', 'whole_native_delivery_qualified',
                'native_dag_qualified', 'installed_release_qualified',
                'whole_program_retirement', 'worker_qualified')
EXECUTED_SOURCE = Path(__file__).read_bytes()


def require(value, message):
    if not value:
        raise ValueError('current public proof: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def template(raw):
    result, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$', b'PROFILE_PIN = None', raw)
    require(count == 1, 'one current proof profile declaration required')
    return result


def default_read(name):
    return compiler._read(ROOT / name)[0]


def checked_observation(read, profile):
    raw, call_raw, declaration_raw = (read(name) for name in (OBSERVATION, CALLS, DECLARATION))
    require([pin(value) for value in (raw, call_raw, declaration_raw)]
            == [profile[key] for key in ('observation', 'calls', 'declaration')],
            'complete actual proof construction evidence differs')
    report, calls, declaration = (json.loads(value, object_pairs_hook=compiler._unique)
                                  for value in (raw, call_raw, declaration_raw))
    require(all(canonical(value) == encoded for value, encoded in
                ((report, raw), (calls, call_raw), (declaration, declaration_raw)))
            and report['schema'] == 'hepta.hia.current-public-proof-component.v1'
            and report['scope'] == 'CURRENT_PUBLIC_PROOF_COMPONENT_ONLY'
            and report['passed'] is True and report['source_inputs_unchanged'] is True
            and report['actual_executed_function_code_verified'] is True
            and report['original_inner_producer_code_unchanged'] is True
            and report['physical_source_capture_rewritten'] is False
            and report['native_calls_all_returned'] is True
            and report['native_calls'] == len(calls) == 47
            and report['independent_public_proof_builds'] == 2
            and report['original_call_limit_seconds'] == 120
            and report['original_component_limit_seconds'] == 180
            and report['compiler'] == compiler.CURRENT_COMPILER
            and report['source_builder'] == previous.load_profile(ROOT)['current_builder']
            and all(report[name] is False for name in (
                'historical_qualification_transferred', 'historical_clean_commit_qualification_transferred',
                'whole_cold_qualified', 'whole_release_qualified', 'native_dag_qualified',
                'installed_release_qualified', 'worker_qualified',
                'ordinary_cold_admission_called_or_replaced')),
            'actual proof producer, scope or original limits differ')
    phases = ['current-proof-source-identities', 'current-public-proof-1', 'current-public-proof-2']
    require([row['name'] for row in report['phases']] == phases
            and all(row['passed'] is True and 0 <= row['seconds'] <= 180 for row in report['phases'])
            and [row['ordinal'] for row in calls] == list(range(47))
            and all(row['status'] == 'returned' and row['returncode'] == 0
                    and row['stderr'] == pin(b'') and row['stdout']['bytes'] > 0
                    and 0 <= row['seconds'] <= 120 and row['phase'] in phases for row in calls)
            and set(report['products']) == set(PRODUCTS)
            and report['changed_products'] == sorted(PRODUCTS)
            and report['changed_source_paths'] == report['changed_image_paths'] == sorted(ndu.SOURCES)
            and report['products'] == profile['current_products']
            and report['observer'] == pin(read(OBSERVER)),
            'complete observed calls, source changes or products differ')
    require(declaration['schema'] == 'hepta.hia.current-public-proof-source-identities.v1'
            and declaration['scope'] == 'CURRENT_COMPONENT_SOURCE_IDENTITIES_ONLY'
            and report['current_proof_source_declaration'] == pin(declaration_raw)
            and report['physical_predecessor_declaration'] == pin(read(constructors.proof.METADATA))
            and declaration['physical_predecessor'] == {
                'path': constructors.proof.METADATA, **report['physical_predecessor_declaration']},
            'separate current proof source declaration differs')
    old = json.loads(read(constructors.proof.METADATA))['native_construction']['report']
    selected = declaration['native_construction']['report']
    require(set(selected) == {'source_files', 'images', 'products'}
            and len(selected['source_files']) == len(old['source_files']) == 67
            and set(selected['source_files']) == set(old['source_files'])
            and set(selected['images']) == set(old['images']), 'original proof source/image domain changed')
    ndu_profile = ndu.load_profile(ROOT)
    observed_sources = {}
    for name in selected['source_files']:
        rows = [row for path, row in report['captured_inputs'].items() if path.endswith('/' + name)]
        require(len(rows) <= 1, 'actual proof source capture is ambiguous: ' + name)
        if rows:
            observed_sources[name] = rows[0]
    require(sorted(observed_sources) == profile['actual_proof_source_reads']
            and sorted(set(selected['source_files']) - set(observed_sources))
                == profile['retained_nonexecuted_proof_declarations'],
            'actual proof source reads and retained nonexecuted declarations differ')
    for name, expected in selected['source_files'].items():
        if name in observed_sources:
            require(pin(read(name)) == observed_sources[name] == expected,
                    'actual current proof physical source differs: ' + name)
        if name in ndu.SOURCES:
            before = ndu.predecessor(name, read(name), profile=ndu_profile)
            require(pin(before) == old['source_files'][name], 'complete proof source inverse differs: ' + name)
        else:
            require(expected == old['source_files'][name]
                    and selected['images'].get(name) == old['images'].get(name),
                    'an unrelated complete proof source or image changed: ' + name)
    require(report['current_source_images'] == {name: selected['images'][name] for name in ndu.SOURCES},
            'observed current complete flat images differ')
    require(set(report['executed_sources']) == set(profile['executed_sources']),
            'complete actual executed source inventory differs')
    for name, row in report['executed_sources'].items():
        require(row['source'] == profile['executed_sources'][name] == pin(read(name))
                and row['calls'] > 0 and row['definitions']
                and all(item['complete_nested_code_shape_checked'] is True
                        for item in row['definitions'].values()),
                'actual complete executed definition record differs: ' + name)
        compiler._verify_module(importlib.import_module(compiler._module_name(name)), read(name))
    prior = [value for name, value in report['captured_inputs'].items() if name.endswith('/' + METADATA)]
    require(prior == [OLD_METADATA], 'original physical constructor metadata identity differs')
    ndu_record = ndu.checked_observation(read, ndu_profile)
    require(report['ndu_component_binding'] == {'path': ndu.PROFILE, **ndu.PROFILE_PIN}
            and report['normalizer'] == report['products'][NORMALIZER] == ndu_record['products']['normalizer'],
            'independently constructed complete NDU/public normalizers disagree')
    return report, declaration, ndu_record


def metadata_forward(raw, report, declaration, ndu_record):
    require(pin(raw) == OLD_METADATA, 'complete previous constructor metadata differs')
    old = json.loads(raw, object_pairs_hook=compiler._unique)
    require(old['profile'] == constructors.PROFILE and old['rank_contract'] == ndu.OLD_RANK,
            'complete historical constructor selection differs')
    value = deepcopy(old)
    value.update(profile=PROFILE_NAME, predecessor_metadata=pin(raw),
        qualification_scope='Actual current component identities only; every release consumer reconstructs complete products under the original limits. No whole cold, installed release or historical qualification is transferred.',
        current_products=deepcopy(report['products']), ndu_products=deepcopy(ndu_record['products']),
        rank_contract=deepcopy(ndu_record['current_contract']),
        observed_source={'source_identity_declaration': {'path': DECLARATION, **pin(canonical(declaration))},
                         'compiler': report['compiler'], 'source_builder': report['source_builder']},
        observation={'public_proof': {'path': OBSERVATION, **pin(canonical(report))},
                     'ndu': {'path': ndu.OBSERVATION, **pin(canonical(ndu_record))}},
        native_calls={'public_proof': {'path': CALLS, 'count': 47},
                      'ndu': {'path': ndu.CALLS, 'count': 170}},
        observer={'path': OBSERVER, **report['observer']},
        independent_constructor_builds=ndu_record['independent_constructor_builds'],
        independent_ndu_builds=ndu_record['independent_ndu_builds'],
        independent_public_proof_builds=report['independent_public_proof_builds'])
    require(all(value[name] is False for name in constructors.FALSE_CLAIMS)
            and value['semantic_groups_rerun'] is False, 'component metadata expanded qualification')
    return canonical(value)


def _record(raw, number, before, after):
    if number == 1:
        return catalogs._transform(raw, before, after)
    require(number == 2 and raw.count(b'\nfn f2(') == 1, 'one complete record-id-2 emitter required')
    start = raw.index(b'\nfn f2(') + 1
    end = raw.index(b'\nend\n', start) + len(b'\nend\n')
    body, original = raw[start:end], raw[start:end]
    require(b'  v8:u64 = const() {"value":2}\n' in body, 'record-id-2 Q2 role differs')
    for variable, old, new in zip(catalogs.VALUES, catalogs.words(before), catalogs.words(after), strict=True):
        prefix = ('  ' + variable + ':u64 = const() {"value":').encode()
        left, right = prefix + str(old).encode() + b'}\n', prefix + str(new).encode() + b'}\n'
        require(body.count(left) == 1, 'complete typed Q2 identity line differs: ' + variable)
        body = body.replace(left, right, 1)
    require(sum(a != b for a, b in zip(original.splitlines(), body.splitlines(), strict=True)) == 5,
            'Q2 changed more than five complete identity constants')
    return raw[:start] + body + raw[end:]


def factory_hashes(raw, before, after):
    require(raw.count(b'\nfn f40(') == 1, 'one complete factory tool-hash emitter required')
    start = raw.index(b'\nfn f40(') + 1
    end = raw.index(b'\nend\n', start) + len(b'\nend\n')
    original, body = raw[start:end], raw[start:end]
    require(len(before) == len(after) == 3 and before[2] == after[2] == RETAINED_FACTORY_BUILDER,
            'the independent retained object builder identity changed')
    for slot, (left_hash, right_hash) in enumerate(zip(before, after, strict=True)):
        for part, (left, right) in enumerate(zip(struct.unpack('<4Q', bytes.fromhex(left_hash)),
                                               struct.unpack('<4Q', bytes.fromhex(right_hash)), strict=True)):
            prefix = ('  v' + str(4 + 16 * slot + 4 * part) + ':u64 = const() {"value":').encode()
            old, new = prefix + str(left).encode() + b'}\n', prefix + str(right).encode() + b'}\n'
            require(body.count(old) == 1, 'complete factory digest word differs')
            body = body.replace(old, new, 1)
    require(sum(a != b for a, b in zip(original.splitlines(), body.splitlines(), strict=True)) == 8,
            'factory changed more than its two complete tool digests')
    return raw[:start] + body + raw[end:]


def proof_graph(raw, profile, *, reverse=False):
    publications, nodes = previous.toolchain.parse_graph(raw)
    require(publications == 4 and len(nodes) == 943
            and previous.toolchain.encode_graph(publications, nodes) == raw,
            'complete original proof graph topology differs')
    sides = ('current', 'previous') if reverse else ('previous', 'current')
    result, edits, rows = list(nodes), [], []
    for index, handle, basename, role, field in SOURCE_LITERALS:
        name = 'examples/hia_bootstrap/' + basename
        rows.append((index, handle, 'proof-' + role + ':' + name, field,
                     *(profile[side + '_proof_sources'][name][role] for side in sides)))
    for index, handle, product, field in PRODUCT_LITERALS:
        rows.append((index, handle, 'product:' + product, field,
                     *(profile[side + '_products'][product] for side in sides)))
    for index, handle, field in ((937, 591, 'bytes'), (940, 593, 'sha256')):
        rows.append((index, handle, 'current-constructor-metadata', field,
                     *(profile['relations'][METADATA]['after' if side == 'current' else 'before'] for side in sides)))
    capture = nodes[934]
    require(capture[0] == 1 and previous.toolchain._capture_names(capture[3])
            == [(Path(METADATA).name, METADATA)], 'complete current metadata capture differs')
    for index, handle, role, field, before, after in rows:
        left, right = consumer.literal(before, field), consumer.literal(after, field)
        require(nodes[index] == (12, handle, (), left) and len(left) == len(right),
                'complete typed proof identity differs: ' + role + ':' + field)
        pair = nodes[index + 1]
        require(pair[0:2] == (8, 0) and pair[2] == (handle - 1, handle) and pair[3] == b'',
                'proof identity is no longer bound to its original complete comparison')
        result[index] = (12, handle, (), right)
        edits.append({'node': index, 'handle': handle, 'role': role, 'field': field,
                      'before': left.hex(), 'after': right.hex()})
    require(len(rows) == 18
            and [i for i, (a, b) in enumerate(zip(nodes, result, strict=True)) if a != b]
                == sorted(row[0] for row in rows)
            and all(a[:3] == b[:3] for a, b in zip(nodes, result, strict=True)),
            'a proof operation, operand, publication or unrelated assertion changed')
    selected = previous.toolchain.encode_graph(publications, result)
    require(len(selected) == len(raw), 'complete original proof graph extent changed')
    return selected, sorted(edits, key=lambda row: row['node'])


def transform(name, raw, profile, *, reverse=False):
    require(name in PATHS, 'unregistered complete proof consumer')
    old, new = (profile[key] for key in ('previous_products', 'current_products'))
    if reverse:
        old, new = new, old
    if name == METADATA:
        return project(raw, profile['relations'][name], reverse=reverse)
    if name == PROOF:
        return proof_graph(raw, profile, reverse=reverse)[0]
    if name == BACKGROUND:
        return consumer._replace(raw, old[FACADE], new[FACADE])
    if name == PROOF_CATALOG:
        catalogs._proof_author(raw, old[FACADE])
        selected = _record(raw, 1, old[FACADE], new[FACADE])
        catalogs._proof_author(selected, new[FACADE])
        return selected
    if name == RUNTIME_CATALOG:
        return _record(_record(raw, 1, old[NORMALIZER], new[NORMALIZER]), 2, old[SCALAR], new[SCALAR])
    left = (OLD_FACTORY_NORMALIZER, profile['previous_products'][SCALAR]['sha256'], RETAINED_FACTORY_BUILDER)
    right = (profile['current_products'][NORMALIZER]['sha256'], profile['current_products'][SCALAR]['sha256'], RETAINED_FACTORY_BUILDER)
    return factory_hashes(raw, right if reverse else left, left if reverse else right)


def forward(name, raw, *, profile):
    require(name in PATHS and pin(raw) == profile['relations'][name]['before'],
            'complete named proof predecessor differs')
    selected = transform(name, raw, profile)
    require(pin(selected) == profile['relations'][name]['after']
            and transform(name, selected, profile, reverse=True) == raw
            and project(raw, profile['relations'][name], reverse=False) == selected,
            'complete current proof consumer or inverse differs')
    return selected


def predecessor(name, raw, *, profile=None):
    selected = load_profile() if profile is None else profile
    require(name in PATHS and pin(raw) == selected['relations'][name]['after'],
            'complete current proof consumer differs')
    before = transform(name, raw, selected, reverse=True)
    require(pin(before) == selected['relations'][name]['before']
            and forward(name, before, profile=selected) == raw,
            'complete proof consumer predecessor or replay differs')
    return before


def load_profile(root=ROOT):
    root = Path(root)
    require(root.absolute() == ROOT == root.resolve(strict=True), 'executing physical proof checkout required')
    own = default_read(SELF)
    require(own == EXECUTED_SOURCE and PROFILE_PIN is not None, 'current proof reader changed or is not frozen')
    compiler._verify_module(sys.modules[__name__], own)
    raw = default_read(PROFILE)
    require(pin(raw) == PROFILE_PIN, 'complete current proof profile differs')
    value = json.loads(raw, object_pairs_hook=compiler._unique)
    require(canonical(value) == raw and value['schema'] == 'hepta.hia.current-public-proof-binding.v1'
            and value['profile'] == PROFILE_NAME and value['base_commit'] == BASE
            and value['reader_template'] == pin(template(own))
            and set(value['relations']) == set(PATHS)
            and value['native_authority_paths_added'] == []
            and value['source_binding_only'] is True
            and all(value[name] is False for name in FALSE_CLAIMS),
            'complete current proof profile or qualification scope differs')
    compiler_profile = previous.load_profile(root)
    require(value['compiler_profile'] == previous.PROFILE_PIN
            and value['ndu_profile'] == ndu.PROFILE_PIN
            and all(value['relations'][previous.graph_path(stage)]['before']
                    == compiler_profile['graphs'][stage]['current'] for stage in STAGES),
            'proof layer does not compose with the complete original compiler layer')
    for name, expected in value['retained_inputs'].items():
        raw = default_read(name)
        require(pin(raw) == expected, 'complete retained reader or declaration differs: ' + name)
        if name.endswith('.py'):
            compiler._verify_module(importlib.import_module(compiler._module_name(name)), raw)
    report, declaration, ndu_record = checked_observation(default_read, value)
    physical = default_read(METADATA)
    before = physical if pin(physical) == OLD_METADATA else project(physical, value['relations'][METADATA], reverse=True)
    require(pin(before) == OLD_METADATA
            and pin(metadata_forward(before, report, declaration, ndu_record)) == value['relations'][METADATA]['after'],
            'current metadata does not reproduce the complete observed components')
    return value


def bind_graph(raw, stage, *, profile, compiler_profile):
    require(stage in previous.STAGES, 'stage outside the original fourteen graphs')
    name = previous.graph_path(stage)
    if stage in STAGES and pin(raw) == profile['relations'][name]['after']:
        raw = predecessor(name, raw, profile=profile)
    selected = previous.bind_graph(raw, stage, profile=compiler_profile)
    return forward(name, selected, profile=profile) if stage in STAGES else selected


def git_predecessor(raw, stage, *, profile, compiler_profile):
    current = bind_graph(raw, stage, profile=profile, compiler_profile=compiler_profile)
    if stage in STAGES:
        current = predecessor(previous.graph_path(stage), current, profile=profile)
    return previous.retained_graph(current, stage, profile=compiler_profile)


def select_metadata(previous_raw, read=default_read):
    profile = load_profile(ROOT)
    require(pin(previous_raw) == OLD_METADATA, 'retained constructor metadata identity differs')
    selected = forward(METADATA, previous_raw, profile=profile)
    require(read(METADATA) == selected and predecessor(METADATA, selected, profile=profile) == previous_raw,
            'physical metadata or complete retained inverse differs')
    checked_observation(read, profile)
    return selected


def prepare(root=ROOT, *, write=False):
    root = Path(root)
    profile, compiler_profile = load_profile(root), previous.load_profile(root)
    names = {SELF, PROFILE, *profile['retained_inputs'], OBSERVATION, CALLS, DECLARATION,
             compiler.SELF, compiler.FIXTURE, compiler.CONSTRUCTION, previous.SELF, previous.PROFILE,
             ndu.SELF, ndu.PROFILE, ndu.OBSERVATION, ndu.CALLS}
    inputs = {name: compiler._read(root / name) for name in sorted(names)}
    prepared = []
    for stage in previous.STAGES:
        name = previous.graph_path(stage)
        before = compiler._read(root / name)
        after = bind_graph(before[0], stage, profile=profile, compiler_profile=compiler_profile)
        prepared.append((name, before, after))
    for name in (METADATA, PROOF_CATALOG, RUNTIME_CATALOG, FACTORY):
        before = compiler._read(root / name)
        old = before[0] if pin(before[0]) == profile['relations'][name]['before'] else predecessor(name, before[0], profile=profile)
        prepared.append((name, before, forward(name, old, profile=profile)))
    require(write or all(before[0] == after for _, before, after in prepared),
            'explicit current public proof preparation required')
    require(all(compiler._read(root / name) == row for name, row in inputs.items())
            and all(compiler._read(root / name) == before for name, before, _ in prepared)
            and load_profile(root) == profile, 'physical proof input changed before publication')
    if write:
        for name, before, after in prepared:
            if before[0] != after:
                (root / name).write_bytes(after)
    require(all(compiler._read(root / name)[0] == after for name, _, after in prepared)
            and all(compiler._read(root / name) == row for name, row in inputs.items())
            and load_profile(root) == profile, 'complete proof publication or source readback differs')
    return {'schema': 'hepta.hia.current-public-proof-preparation.v1',
            'source_graphs_bound': 14, 'builder_graphs_bound': 12, 'public_proof_relations': 6,
            'all_current': True, 'all_complete_predecessors_recovered': True,
            'original_operations_and_business_assertions_preserved': True,
            'native_release_execution_claimed': False, 'source_binding_only': True,
            'profile': {'path': PROFILE, **PROFILE_PIN}, **{name: False for name in FALSE_CLAIMS}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    print(json.dumps(prepare(args.root, write=args.write), sort_keys=True))


if __name__ == '__main__':
    from tools import hia_current_public_proof_binding as executing
    executing.main()
