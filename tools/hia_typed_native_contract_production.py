"""Validate the actual 1924-source producer record without granting release status.

The record contains exact observed public bytes and immutable source snapshots.
Ordinary author environments remain in the private evidence archive. Their full
requests are checked by the author before their content pins are retained here.
The native producer's PATH-empty request is retained and checked in full.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import stat
import struct

from tools import hia_typed_borrowed_package_successor as pending

SELF = 'tools/hia_typed_native_contract_production.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
SOURCE_HEAD = '3f61e0887168f2a64993f7cc7da34999ea98868d'
SOURCE_TREE = 'dd6d1a1717fb70a332b342f068fe1c0f739ba569'
SCHEMA = 'hepta.hia.typed-current-native-contract-production.v1'
CONTRACT = pending.CONTRACT
PLANS = frozenset((
    'examples/hia_bootstrap/cold_build_plans/build-plan.json',
    'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json',
))
STAGES = ('source-input', 'preseed', 'preparation', 'preparation-products')
CALLS = ('release-source-dependencies', 'release-stage-recipes', 'u64-release-bindings',
    'worker-native-authority', 'source-qualification-phases', 'native-contract-producer',
    'worker-native-authority-check', 'source_release_cold_admit-check', 'cold_report_admit-check',
    'release-stage-recipes-check', 'source-qualification-phases-check', 'release-contract-check',
    'u64-release-bindings-check', 'u64-c2-construction-check', 'u64-data-binding-controls')
PUBLIC_FILES = frozenset((
    'observation/observation.json', 'observation/source-input/report.json',
    'observation/source-input/source-manifest.hiasxm',
    'observation/source-before-native-contract.json',
    'observation/original-roots/original-roots.json', 'observation/preseed/report.json',
    'observation/preparation/report.json', 'observation/preparation/before-source-pins.json',
    'observation/preparation/after-source-pins.json',
    'observation/preparation/contract-producer-input.hiascg',
    'observation/preparation/native-contract-producer.input',
    'observation/preparation/native-contract-producer.owner.json.request.json',
    'observation/preparation-products/report.json', 'observation/actual-source-diff.patch',
    'observation/private-evidence-index.json', 'producer/hia-source-contract',
    'native-source-manifest-after.hiasxm',
)) | frozenset('observation/preparation/' + label + suffix for label in CALLS for suffix in
    ('.owner.json', '.stdout', '.stderr', '.owner.json.stdout.log', '.owner.json.stderr.log'))
EMPTY = {'bytes': 0, 'sha256': sha256(b'').hexdigest()}
require, pin, canonical = pending.require, pending.pin, pending.canonical


def unique(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'production evidence repeats a JSON field')
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs,
        parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite production evidence')))


def content(row):
    require(type(row) is dict and type(row.get('bytes')) is int and row['bytes'] >= 0
        and type(row.get('sha256')) is str and re.fullmatch('[0-9a-f]{64}', row['sha256']),
        'production content identity differs')
    return {key: row[key] for key in ('bytes', 'sha256')}


def relative(name):
    return type(name) is str and re.fullmatch('[A-Za-z0-9_./-]+', name) is not None \
        and not name.startswith('/') and all(part not in ('', '.', '..', '.git') for part in name.split('/'))


def blob(raw):
    return sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def git_source(objects, name):
    """Verify the actual A commit and every directory object on this source path."""
    require(relative(name), 'producer Git source path differs')
    def take(identity, kind):
        row = objects[identity]
        body = bytes.fromhex(row['hex'])
        require(set(row) == {'kind', 'hex'} and row['kind'] == kind
            and sha1(kind.encode() + b' ' + str(len(body)).encode() + b'\0' + body).hexdigest() == identity,
            'producer complete Git object differs')
        return body
    commit = take(SOURCE_HEAD, 'commit')
    require(commit.split(b'\n', 1)[0] == ('tree ' + SOURCE_TREE).encode(),
        'producer commit does not bind the exact reviewed A tree')
    identity = SOURCE_TREE
    parts = name.split('/')
    for index, part in enumerate(parts):
        raw, cursor, entries = take(identity, 'tree'), 0, {}
        while cursor < len(raw):
            space, end = raw.find(b' ', cursor), raw.find(b'\0', cursor)
            require(space > cursor and end > space and end + 21 <= len(raw), 'producer Git tree is truncated')
            mode, entry = raw[cursor:space].decode(), raw[space + 1:end].decode()
            require(entry not in entries and '/' not in entry and entry not in ('', '.', '..'),
                'producer Git tree entry differs')
            entries[entry] = mode, raw[end + 1:end + 21].hex()
            cursor = end + 21
        mode, identity = entries[part]
        if index < len(parts) - 1:
            require(mode == '40000', 'producer Git source has a nondirectory parent')
        else:
            require(mode in ('100644', '100755'), 'producer Git source is not a regular file')
            return mode, identity


def manifest(raw):
    require(type(raw) is bytes and len(raw) >= 32 and raw[:8] == b'HIASXM01',
        'complete native manifest header differs')
    require(struct.unpack_from('<3Q', raw, 8) == (1924, 1, 0), 'complete 1924 manifest domain differs')
    cursor, prior, rows = 32, b'', {}
    for _ in range(1924):
        require(cursor + 48 <= len(raw), 'native manifest is truncated')
        length, size = struct.unpack_from('<2Q', raw, cursor)
        digest = raw[cursor + 16:cursor + 48]
        cursor += 48
        require(1 <= length <= 4095 and size <= 64 << 20 and cursor + length <= len(raw),
                'native manifest record extent differs')
        name = raw[cursor:cursor + length]
        require(name > prior and relative(name.decode('ascii')), 'native manifest order/path differs')
        rows[name.decode('ascii')] = {'bytes': size, 'sha256': digest.hex()}
        prior, cursor = name, cursor + length
    require(cursor == len(raw), 'native manifest has trailing bytes')
    return rows


def producer_packet(raw, metadata, before, after):
    require(type(raw) is bytes and len(raw) >= 48, 'native producer input is truncated')
    magic, metadata_size, inventory_size, reserved = struct.unpack_from('<8s3Q', raw)
    require(magic == b'HIASCG01' and reserved == 0 and metadata_size == len(metadata)
        and len(raw) == 32 + metadata_size + inventory_size
        and raw[32:32 + metadata_size] == metadata, 'native producer metadata/frame differs')
    inventory = raw[32 + metadata_size:]
    require(inventory[:8] == b'HIASPI01' and struct.unpack_from('<Q', inventory, 8)[0] == 1924,
        'native producer inventory header differs')
    cursor, previous, records = 16, b'', {}
    for _ in range(1924):
        require(cursor + 40 <= len(inventory), 'native producer source entry is truncated')
        length = struct.unpack_from('<Q', inventory, cursor)[0]
        digest = inventory[cursor + 8:cursor + 40].hex()
        cursor += 40
        require(1 <= length <= 4095 and cursor + length <= len(inventory), 'native source-name extent differs')
        name = inventory[cursor:cursor + length]
        require(name > previous and relative(name.decode('ascii')), 'native producer source ordering differs')
        records[name.decode('ascii')] = digest
        previous, cursor = name, cursor + length
    require(cursor == len(inventory) and set(records) == set(after) - PLANS,
        'native producer complete source inventory differs')
    for name, digest in records.items():
        require(digest == (before if name == CONTRACT else after)[name]['sha256'],
            'native producer input differs from its actual source bytes: ' + name)
    return {**pin(raw), 'source_count': 1924, 'metadata_bytes': metadata_size,
        'inventory_bytes': inventory_size, 'contract_input_is_actual_preparation_predecessor': True}


def owner_request(request_raw, owner_raw, row, *, source, directory, parent_pid, implementation):
    """Validate complete actual requests before withholding ordinary author envs."""
    request, owner = unique(request_raw), unique(owner_raw)
    from tools import hia_selfhost_process_owner as process
    seconds = 30 if row['label'] == 'native-contract-producer' else 120
    require(request_raw == process.wire(request) and request['schema'] == process.SCHEMA
        and request['qualification_seconds'] == seconds and request['cleanup_seconds'] == 3
        and request['deadline_ns'] - request['started_ns'] == seconds * 1_000_000_000
        and request['parent_pid'] == parent_pid and request['cwd'] == source
        and request['started_ns'] == row['process_ownership']['work_started_ns']
        and request['deadline_ns'] == row['process_ownership']['work_deadline_ns']
        and request['implementation_sha256'] == sha256(implementation).hexdigest(),
        'actual producer request source, parent or unchanged deadline differs')
    for field, suffix in (('stdout_path', '.stdout'), ('stderr_path', '.stderr'), ('receipt_path', '.owner.json')):
        require(request[field] == directory + '/' + row['label'] + suffix, 'actual process request path differs')
    require(owner['request_sha256'] == pin(request_raw)['sha256'], 'owner does not bind its complete request')
    if 'input' not in row:
        require(request['command'] == row['argv'], 'author request selected another actual command')
    else:
        require(request['env'] == {'PATH': ''}, 'native producer environment is not empty-PATH')
    return request


def validate_owner(owner_raw, row, request_pin, *, parent_pid, implementation):
    owner = unique(owner_raw)
    seconds = 30 if row['label'] == 'native-contract-producer' else 120
    custody = row['process_ownership']
    require(owner['schema'] == 'hepta.hia.selfhost-process-owner.v1'
        and owner['request_sha256'] == request_pin['sha256']
        and owner['implementation_sha256'] == sha256(implementation).hexdigest()
        and owner['parent_pid'] == parent_pid and owner['qualification_seconds'] == seconds
        and owner['cleanup_seconds'] == 3 and owner['status'] == 'OWNED_PROCESS_COMPLETED'
        and owner['returncode'] == row['returncode'] == 0
        and owner['qualification_started'] is True and owner['subreaper_enabled'] is True
        and owner['exit_observed_before_deadline'] is True and owner['timed_out'] is False
        and owner['event_overflow'] is False and owner['interrupted_signals'] == []
        and owner['cleanup']['complete'] is True and owner['cleanup']['observed_echild'] is True
        and owner['cleanup']['leader_reaped'] is True and owner['cleanup']['deadline_exceeded'] is False
        and owner['cleanup']['remaining_direct_children'] == [] and owner['cleanup']['errors'] == []
        and type(owner['cleanup']['elapsed_ns']) is int and 0 <= owner['cleanup']['elapsed_ns'] <= 3_000_000_000
        and not any(event.get('kind') == 'owned_child_sigkill' for event in owner['events']),
        'actual preparation owner did not prove complete terminal custody')
    require(all(custody.get(key) == value for key, value in owner.items())
        and custody['receipt_sha256'] == pin(owner_raw)['sha256']
        and custody['preparation_completed'] is True and custody['supervisor_returncode'] == 0
        and custody['work_deadline_ns'] - custody['work_started_ns'] == seconds * 1_000_000_000,
        'actual preparation call differs from its complete process receipt')


def validate(value, read, before_read, pending_profile):
    require(type(value) is dict and set(value) == {'schema', 'status', 'producer_source_commit',
        'producer_source_tree', 'raw_files', 'source_snapshots', 'source_snapshot_pins', 'source_git_objects',
        'private_request_pins', 'native_contract_provenance_only', 'historical_qualification_reused',
        'whole_cold_qualified', 'whole_native_delivery_qualified'}
        and value['schema'] == SCHEMA and value['status'] == 'native_produced'
        and value['producer_source_commit'] == SOURCE_HEAD and value['producer_source_tree'] == SOURCE_TREE
        and value['native_contract_provenance_only'] is True
        and all(value[key] is False for key in ('historical_qualification_reused',
            'whole_cold_qualified', 'whole_native_delivery_qualified')),
        'typed producer record has no actual source-bound production')
    files = value['raw_files']
    require(type(files) is dict and set(files) == PUBLIC_FILES, 'production evidence path/domain differs')
    raw = lambda name: bytes.fromhex(files[name])
    doc = lambda name: unique(raw(name))
    snapshots = value['source_snapshots']
    require(set(snapshots) == set(value['source_snapshot_pins']), 'production source snapshot domain differs')
    def source(name):
        body = bytes.fromhex(snapshots[name])
        require(content(value['source_snapshot_pins'][name]) == pin(body)
            and value['source_snapshot_pins'][name]['git_blob'] == blob(body)
            and git_source(value['source_git_objects'], name)[1] == blob(body),
            'actual producer source snapshot changed: ' + name)
        return body
    for name in snapshots:
        source(name)
    obs = doc('observation/observation.json')
    prep = doc('observation/preparation/report.json')
    seed = doc('observation/preseed/report.json')
    product_report = doc('observation/preparation-products/report.json')
    input_report = doc('observation/source-input/report.json')
    before, after = (doc('observation/preparation/' + stage + '-source-pins.json') for stage in ('before', 'after'))
    snapshot_names = set(obs['source_inputs']) | set(seed['sources']) | {
        'tools/export_hia_native_cold_bootstrap.py', 'tools/hia_native_prepare_process.py',
        'tools/hia_selfhost_process_owner.py',
    }
    for label in ('typed_current_source_successor', 'borrowed_u64_successor',
                  'generation_composite_successor', 'background_bridge_successor'):
        snapshot_names.update(prep[label]['selection_sources'])
    require(set(snapshots) == snapshot_names, 'actual producer source snapshot closure differs')
    identity = {'head': SOURCE_HEAD, 'tree': SOURCE_TREE, 'tracked_status': ''}
    require(obs['schema'] == 'hepta.hia.typed-current-publication-observation.v1'
        and obs['phase'] == 'A-preparation-pending-commit' and obs['passed'] is True
        and obs['status'] == 'native-source-products-pending-reviewed-commit'
        and obs['source_before'] == identity and obs['source_after']['head'] == SOURCE_HEAD
        and obs['source_after']['tree'] == SOURCE_TREE and obs['source_requires_reviewed_commit'] is True
        and obs['native_source_count'] == 1924 and obs['native_root_count'] == 7
        and obs['original_native_budget_seconds'] == 180 and obs['original_native_cleanup_seconds'] == 3
        and obs['original_construction_outer_seconds'] == 360
        and obs['preseed_complete_original_reader_passed'] is True
        and all(obs[key] is False for key in ('historical_qualification_reused', 'native_budget_override',
            'native_products_published', 'thirteen_products_derived', 'whole_cold_qualified',
            'whole_native_delivery_qualified', 'installed_worker_qualified', 'retirement_qualified',
            'remote_references_changed', 'source_publication_performed',
            'target_or_successor_compiler_used_for_compilation')),
        'actual phase-A observation changed its source-only pending scope')
    require([row['label'] for row in obs['commands']] == list(STAGES), 'actual four-stage production order differs')
    for row in obs['commands']:
        require(row['terminal'] is True and row['process_group_terminal'] is True and row['returncode'] == 0
            and row['native_budget_override'] is False and row['outer_development_observer_seconds'] == 1800
            and type(row['pid']) is int and row['pid'] > 0
            and content(row['program']) == pin(source(row['program']['path'])),
            'actual phase-A source or complete terminal process differs')
    for name, expected in obs['source_inputs'].items():
        require(value['source_snapshot_pins'][name] == expected and content(expected) == pin(source(name)),
            'complete original observation source binding differs: ' + name)
    current_authority = unique(read(pending.AUTHORITY))['paths']
    current_cold = unique(read(pending.COLD_FILES))['files']
    require(len(current_authority) == len(set(current_authority)) == 1924
        and len(current_cold) == len(set(current_cold)) == 1923
        and set(current_authority) == set(current_cold) | {CONTRACT}
        and set(before) == set(after) == set(current_authority) | PLANS,
        'actual typed production changed its exact native source domain')
    require(input_report['source_before'] == input_report['source_after'] == identity
        and input_report['all_git_blob_and_descriptor_bytes_verified'] is True
        and input_report['production_authority_granted'] is False and input_report['whole_cold_qualified'] is False
        and input_report['authority_profile'] == {'name': 'typed-current-worker-source-1924-v1', 'paths': 1924,
            'complete_authority': pin(read(pending.AUTHORITY))}, 'actual input capture differs')
    initial = manifest(raw('observation/source-input/source-manifest.hiasxm'))
    terminal = manifest(raw('native-source-manifest-after.hiasxm'))
    require(set(initial) == set(terminal) == set(current_authority)
        and [row['path'] for row in input_report['files']] == sorted(initial)
        and {row['path']: content(row) for row in input_report['files']} == initial
        and input_report['manifest'] == pin(raw('observation/source-input/source-manifest.hiasxm')),
        'actual complete source-input manifest differs')
    for name in current_authority:
        require(before[name] == initial[name] == pin(before_read(name))
            and after[name] == terminal[name] == pin(read(name)),
            'actual before/after source binding differs: ' + name)
    for row in input_report['files']:
        require(git_source(value['source_git_objects'], row['path']) == (row['git_mode'], row['git_blob'])
            and blob(before_read(row['path'])) == row['git_blob'],
            'actual 1924-source input does not match the complete A Git tree: ' + row['path'])
    require(pending_profile['native_state']['source_pins'] == {name: before[name] for name in current_cold},
        'actual native producer did not start from the reviewed pending package source')
    old_contract, current = before_read(CONTRACT), read(CONTRACT)
    require(raw('observation/source-before-native-contract.json') == old_contract
        and raw('observation/preparation/native-contract-producer.stdout') == current,
        'actual native stdout or complete predecessor contract differs')
    old, new = unique(old_contract), unique(current)
    restored = deepcopy(new)
    restored['source_identity']['files'] = old['source_identity']['files']
    require(restored == old and set(new['source_identity']['files']) == set(current_cold)
        and new['source_identity']['files'] == {name: after[name]['sha256'] for name in current_cold},
        'native contract changed a nonidentity declaration or actual 1923-source closure')
    changed = sorted(name for name in current_authority if before[name] != after[name])
    require(len(changed) == 24 and changed == sorted(prep['changed_sources'])
        and prep['changed_development_artifacts'] == [] and all(before[name] == after[name] for name in PLANS),
        'actual 24-source production change domain differs')
    require(prep['schema'] == 'hepta.hia.current-native-source-preparation.v1' and prep['passed'] is True
        and prep['base_commit'] == SOURCE_HEAD and prep['source'] == obs['source']
        and prep['source_count'] == 1924 and prep['phase_count'] == 60 and prep['qualification_nodes'] == 479890
        and prep['plan_regeneration_twice_exact'] is True and prep['source_authority'] == pin(read(pending.AUTHORITY))
        and prep['native_contract'] == pin(current) and prep['source_manifest'] == pin(raw('native-source-manifest-after.hiasxm'))
        and all(prep[key] is False for key in ('target_or_successor_compiler_used', 'whole_cold_qualified',
            'whole_native_delivery_qualified')), 'actual complete native preparation scope differs')
    selection_names = {'typed_current_source_successor', 'borrowed_u64_successor',
                       'generation_composite_successor', 'background_bridge_successor'}
    require({key for key in prep if key.endswith('_successor')} == selection_names,
        'actual native preparation selection domain differs')
    for label in selection_names:
        selection = prep[label]
        extra = {'source_authority', 'parent_source_authority', 'native_additions'} if label.startswith('typed_') else set()
        require(set(selection) == {'schema', 'profile', 'selection_sources', 'native_execution_claimed',
            'whole_cold_qualified', 'whole_native_delivery_qualified'} | extra
            and all(selection[key] is False for key in ('native_execution_claimed', 'whole_cold_qualified',
                'whole_native_delivery_qualified')), 'actual preparation selected-source scope differs')
        for name, row in selection['selection_sources'].items():
            stamp = row['identity']
            require(set(row) == {'bytes', 'sha256', 'identity'} and content(row) == pin(source(name))
                and type(stamp) is list and len(stamp) == 9 and all(type(v) is int and v >= 0 for v in stamp)
                and stat.S_ISREG(stamp[2]) and stamp[3] == 1 and stamp[6] == row['bytes'],
                'actual preparation selected physical source differs: ' + name)
    typed = prep['typed_current_source_successor']
    from tools import hia_typed_current_native_prepare as typed_preparation
    from tools import hia_borrowed_u64_preparation_receipt as borrowed_preparation
    from tools import hia_generation_native_prepare as generation_preparation
    from tools import hia_background_bridge_native_prepare as bridge_preparation
    borrowed_preparation.validate_record(prep['borrowed_u64_successor'])
    generation_preparation.validate_record(prep['generation_composite_successor'], source)
    bridge_preparation.validate_record(prep['background_bridge_successor'], source)
    require(typed['schema'] == 'hepta.hia.typed-current-native-source-selection.v1'
        and typed['profile'] == 'typed-current-worker-source-1924-v1'
        and typed['source_authority'] == pin(read(pending.AUTHORITY))
        and typed['parent_source_authority'] == dict(zip(('bytes', 'sha256'), typed_preparation.typed.PARENT_AUTHORITY_PIN))
        and set(typed['selection_sources']) == set(typed_preparation.SOURCES)
        and set(typed['native_additions']) == set(pending.NATIVE_ADDITIONS)
        and typed['native_additions'] == {name: after[name] for name in pending.NATIVE_ADDITIONS},
        'actual typed preparation selected another native addition domain')
    require(seed['schema'] == 'hepta.hia.current-independent-entry-tools.v1' and seed['passed'] is True
        and seed['source'] == obs['source'] and seed['current_source_pins_preserved'] is True
        and len(seed['sources']) == 16 and len(seed['invocations']) == 61
        and len(seed['initial_roots']) == len(seed['historical_bootstrap_inputs']) == 7
        and all(seed[key] is False for key in ('target_or_successor_compiler_used', 'historical_qualification_reused',
            'whole_cold_qualified', 'whole_native_delivery_qualified')),
        'actual preseed did not retain its original seven roots and 61 invocations')
    require(len({row['label'] for row in seed['invocations']}) == 61
        and all(row['returncode'] == 0 and row['stderr'] == EMPTY and row['stdout']['bytes'] > 0
                for row in seed['invocations']), 'actual preseed invocation domain is incomplete')
    for name, expected in seed['sources'].items():
        require(expected == pin(source(name)), 'actual preseed source differs: ' + name)
    # Parse the complete A reader as inert source. It is checkout-only and is
    # never imported or required as a current installed package file.
    constants = {node.targets[0].id: node.value for node in
        ast.parse(source('tools/export_hia_native_cold_bootstrap.py')).body
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)}
    root_names = ast.literal_eval(constants['ROOT_NAMES'])
    root_pins = ast.literal_eval(constants['ORIGINAL_ROOT_PINS'])
    roots = doc('observation/original-roots/original-roots.json')
    require(roots['schema'] == 'hepta.hia.native-cold-bootstrap-inputs.v1'
        and roots['historical_qualification_reused'] is False
        and content(seed['initial_root_receipt']) == pin(raw('observation/original-roots/original-roots.json')),
        'actual original root receipt differs')
    for rows in (roots['bootstrap'], seed['historical_bootstrap_inputs']):
        require([row['name'] for row in rows] == list(root_names)
            and all(content(row) == root_pins[row['name']] for row in rows),
            'actual original trusted root bytes/order differs')
    require([row['name'] for row in seed['initial_roots']] == list(root_names)
        and set(seed['current_root_derivations']) == {'hia-cold-process-owner', 'hia-cold-qualification-driver'},
        'actual current root derivation domain differs')
    for root in seed['initial_roots']:
        if root['name'] in seed['current_root_derivations']:
            derivation = seed['current_root_derivations'][root['name']]
            require(content(root) == content(derivation['product'])
                and derivation['independent_complete_byte_comparison'] is True
                and derivation['whole_cold_qualification_claimed'] is False,
                'actual independently derived current root differs')
        else:
            require(content(root) == root_pins[root['name']], 'actual unchanged current root differs')
    product = prep['native_producer']
    image = raw('producer/hia-source-contract')
    require(image.startswith(b'\x7fELF\x02\x01\x01') and struct.unpack_from('<H', image, 18)[0] == 62
        and product == seed['products']['hia-source-contract'] and content(product) == pin(image),
        'actual native producer differs from this run\'s preseed product')
    index = doc('observation/private-evidence-index.json')
    require(set(index) == {'original-roots', 'source-input', 'preseed', 'preparation', 'preparation-products'},
        'actual private evidence inventory domain differs')

    def observed(path, body, mode=None):
        row = obs['capture'][path]
        stamp = row['identity']
        require(set(row) == {'bytes', 'sha256', 'identity'} and content(row) == pin(body)
            and type(stamp) is list and len(stamp) == 9 and all(type(v) is int and v >= 0 for v in stamp)
            and stat.S_ISREG(stamp[2]) and stamp[3] == 1 and stamp[6] == len(body)
            and (mode is None or stat.S_IMODE(stamp[2]) == mode),
            'actual observed physical evidence differs: ' + path)

    for name in PUBLIC_FILES:
        if not name.startswith('observation/'):
            continue
        local = name.removeprefix('observation/')
        if '/' not in local:
            continue
        group, entry = local.split('/', 1)
        indexed = index[group][entry]
        require(content(indexed) == pin(raw(name)), 'actual evidence differs from terminal inventory: ' + name)
        observed(obs['output'] + '/' + local, raw(name), indexed['mode'])
    observed(product['path'], image, index['preseed']['products/hia-source-contract']['mode'])
    require(obs['native_contract_predecessor_capture'] == {
        **pin(old_contract), 'git_blob': blob(old_contract),
        'path': obs['output'] + '/source-before-native-contract.json',
        'source_head': SOURCE_HEAD, 'source_path': CONTRACT},
        'actual contract predecessor capture changed its source identity')
    require([row['label'] for row in prep['calls']] == list(CALLS)
        and set(value['private_request_pins']) == set(CALLS), 'actual complete preparation call inventory differs')
    parent = next(row['pid'] for row in obs['commands'] if row['label'] == 'preparation')
    implementation = source('tools/hia_selfhost_process_owner.py')
    for row in prep['calls']:
        prefix = 'observation/preparation/' + row['label']
        request_pin = value['private_request_pins'][row['label']]
        require(content(request_pin) == content(index['preparation'][row['label'] + '.owner.json.request.json']),
            'private complete author request pin differs from actual terminal evidence')
        validate_owner(raw(prefix + '.owner.json'), row, request_pin,
                       parent_pid=parent, implementation=implementation)
        require(pin(raw(prefix + '.stdout')) == row['stdout'] and pin(raw(prefix + '.stderr')) == row['stderr'],
            'actual preparation stdout/stderr differs: ' + row['label'])
        observed = obs['pending_preparation']['owner_calls'][list(CALLS).index(row['label'])]
        require(observed == {'label': row['label'], 'request': request_pin,
            'owner': pin(raw(prefix + '.owner.json')), 'stdout': row['stdout'], 'stderr': row['stderr'], 'complete': True},
            'actual outer observation did not bind this complete owner call')
    row = next(row for row in prep['calls'] if row['label'] == 'native-contract-producer')
    prefix = 'observation/preparation/native-contract-producer'
    request = owner_request(raw(prefix + '.owner.json.request.json'), raw(prefix + '.owner.json'), row,
        source=obs['source'], directory=obs['output'] + '/preparation', parent_pid=parent,
        implementation=implementation)
    packet = raw(prefix + '.input')
    require(packet == raw('observation/preparation/contract-producer-input.hiascg')
        and row['input'] == pin(packet) and row['stdout'] == pin(current) and row['argv'] == [product['path']],
        'actual native producer command/stdin/output differs')
    from tools import hia_native_prepare_process as adapter
    expected_command = adapter._stdin_command(row['argv'],
        Path(obs['output']) / 'preparation/native-contract-producer.input', packet, request['env'])
    preparation_command = next(row['argv'] for row in obs['commands'] if row['label'] == 'preparation')
    require(read('tools/hia_native_prepare_process.py') == Path(adapter.__file__).read_bytes()
        == source('tools/hia_native_prepare_process.py')
        and read('tools/hia_selfhost_process_owner.py') == implementation
        and request['command'][0] == preparation_command[0]
        and Path(request['command'][0]).is_absolute()
        and request['command'][1:] == expected_command[1:],
        'actual native sealed-stdin command differs from its admitted adapter')
    packet_pin = producer_packet(packet, read('docs/HIA_NATIVE_SELFHOST_METADATA.json'), before, after)
    declared = obs['pending_preparation']
    require(declared['passed'] is True and declared['source_count'] == 1924
        and declared['source_manifest'] == prep['source_manifest'] and declared['native_contract'] == pin(current)
        and declared['native_producer_input'] == packet_pin
        and declared['changed_sources'] == prep['changed_sources'] and declared['changed_development_artifacts'] == []
        and declared['complete_original_preparation_reader_passed'] is True
        and declared['source_requires_reviewed_commit'] is True
        and all(declared[key] is False for key in ('host_contract_fields_synthesized',
            'physical_capture_rows_rewritten', 'whole_cold_qualified', 'whole_native_delivery_qualified')),
        'actual pending native source observation differs')
    require(product_report['complete_preparation_snapshot'] is True
        and product_report['base_commit'] == SOURCE_HEAD
        and product_report['source_identity_after'] == obs['source_after']
        and product_report['actual_changed_sources'] == changed
        and product_report['actual_changed_development_artifacts'] == []
        and product_report['mode_changed_sources'] == []
        and product_report['production_authority_granted'] is False
        and product_report['whole_cold_qualified'] is False and product_report['whole_native_delivery_qualified'] is False,
        'actual prepared source product capture differs')
    require(product_report['observed_source_pins'] == pin(raw('observation/preparation/after-source-pins.json'))
        and product_report['source_identity_before'] == obs['source_after']
        and [line[3:] for line in obs['source_after']['tracked_status'].splitlines()]
            == product_report['tracked_changed_paths']
        and all(line.startswith(' M ') for line in obs['source_after']['tracked_status'].splitlines()),
        'actual tracked source-after status or complete prepared source snapshot differs')
    require(obs['preparation_products_report'] == pin(raw('observation/preparation-products/report.json'))
        and obs['actual_source_diff'] == pin(raw('observation/actual-source-diff.patch'))
        and obs['private_evidence_index'] == pin(raw('observation/private-evidence-index.json')),
        'actual terminal observation evidence binding differs')
    return {'source_head': SOURCE_HEAD, 'source_tree': SOURCE_TREE, 'native_contract': pin(current),
        'source_manifest': prep['source_manifest'], 'producer_input': pin(packet),
        'native_source_count': 1924, 'cold_source_count': 1923, 'changed_sources': changed,
        'original_preseed_invocations': 61, 'original_preparation_calls': 15,
        'native_contract_provenance_bound': True, 'whole_cold_qualified': False,
        'whole_native_delivery_qualified': False}
