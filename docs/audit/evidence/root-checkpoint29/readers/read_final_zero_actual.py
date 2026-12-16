"""Read the unique final same-HEAD fresh61/normal11 artifact as immutable data.

No project imports, subprocesses, network calls or native execution occur.
Every source byte, mode, Git index and complete declared input must satisfy
the original gate. Exact source and run identities remain unbound until
their actual public observations exist. Cold and installation are separate.
"""
from __future__ import annotations

import argparse
import ast
import base64
import binascii
import copy
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import stat
import struct
import time
import traceback
import zipfile
import zlib


SOURCE_HEAD = '0e39dbabec4b511d4a8a13148b266f203929b949'
SOURCE_TREE = '7cd49d61b219eb1deb62cf366d4f8b1026594dfb'
RUNNER_HEAD = '166fe2f81907482bfd0a729f4dcdc47cc366503b'
RUNNER_TREE = '19b3d44483e23efbf4977944df89d55091bfb891'
RUN_ID = 49930161119
BRANCH = 'audit/hia-current-emit64-final-same-head-38b4-v1'
SOURCE_COUNT, SOURCE_BYTES = 11495, 728308734
BASE = Path('/tmp/hia-joint-native-source-domain-001')
NORMAL = Path('/tmp/hia-native-budgeted-normal1920-001')
LIMITS = {'original_native_preseed_invocation_seconds': 30, 'original_module_seconds': 120,
    'original_contract_producer_seconds': 30, 'outer_preseed_seconds': 600,
    'outer_preparation_seconds': 600, 'term_wait_seconds': 3, 'kill_wait_seconds': 3}
PROFILES = {'ndu_construction_profile': 'current-emit64-ndu-v1',
    'source_phase_recipe_profile': 'current-source-length-frame-v1',
    'qualification_factory_profile': 'current-word-factory-v1',
    'reference_vm_profile': 'current-guarded-word-v1',
    'core_component_profile': 'current-budgeted-core-components-v1',
    'core_pipeline_profile': 'current-core-native-pipeline-v1',
    'private_header_profile': 'private-header-core-native-pipeline-v1',
    'native_budgeted_profile': 'native-budgeted-core-native-pipeline-v1',
    'optimized_source_profile': 'native-budgeted-core-emit64-raw32-v1'}
EXTRAS = {'examples/hia_bootstrap/cold_build_plans/build-plan.json',
          'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json'}
EXTRA_OUTPUTS = EXTRAS | {'examples/hia_bootstrap/cold_plans/reference-core.json',
    'examples/hia_bootstrap/cold_plans/reference-exports.json',
    'examples/hia_bootstrap/cold_plans/original-exports.json',
    'examples/hia_bootstrap/cold_plans/modified-exports.json',
    'examples/hia_bootstrap/cold_report_admit.hepta'}
SAME_BYTES = {'docs/HIA_ARTIFACT_PAGE_MANIFEST_RECORDS.json',
    'examples/hia_bootstrap/cold_plans/base.json',
    'examples/hia_bootstrap/cold_plans/reference-names.json'}
HOST_SOURCES = {
    'tools/hia_native_cold_preseed.py': BASE / 'ndu-reader-inputs/source/tools/hia_native_cold_preseed.py',
    'tools/generate_hia_cold_qualification_driver.py': BASE / 'source/tools/generate_hia_cold_qualification_driver.py',
    'tools/hia_cold_raw_index_samples.py': BASE / 'source/tools/hia_cold_raw_index_samples.py',
    **{name: NORMAL / 'originals/preseed-source' / name for name in (
        'tools/generate_hia_cold_replay_owner.py', 'tools/hia_cold_owner_source_root.py',
        'tools/hia_cold_replay_owner_syscalls.S')},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, 'complete byte body required')
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def check(raw, expected, label):
    actual = pin(raw)
    require(all(actual[key] == expected[key] for key in ('bytes', 'sha256')), label + ' bytes/SHA differ')
    if 'git_blob' in expected:
        require(actual['git_blob'] == expected['git_blob'], label + ' Git blob differs')
    return actual


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def object_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate JSON field')
        result[key] = value
    return result


def document(raw):
    return json.loads(raw, object_pairs_hook=object_pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError('nonfinite JSON number')))


def unpack_gzip(raw, limit=16 << 20):
    decoder = zlib.decompressobj(31)
    output = decoder.decompress(raw, limit + 1)
    require(len(output) <= limit and decoder.eof and not decoder.unused_data
            and not decoder.unconsumed_tail, 'complete bounded gzip extent differs')
    return output


def assignment(raw, name):
    nodes = [node for node in ast.parse(raw).body if isinstance(node, ast.Assign)
             and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
             and node.targets[0].id == name]
    require(len(nodes) == 1, 'one literal declaration required: ' + name)
    return ast.literal_eval(nodes[0].value)


def merkle(rows):
    nodes = {'': {}}
    for row in rows:
        path = row['path']
        require(type(path) is str and not path.startswith('/')
                and all(part not in ('', '.', '..') for part in path.split('/')), 'unsafe source tree path')
        parts = path.split('/')
        for index in range(len(parts) - 1):
            parent, child = '/'.join(parts[:index]), '/'.join(parts[:index + 1])
            old = nodes.setdefault(parent, {}).setdefault(parts[index], ('tree', child))
            require(old == ('tree', child), 'Git leaf/tree collision')
            nodes.setdefault(child, {})
        parent = '/'.join(parts[:-1])
        require(parts[-1] not in nodes[parent], 'duplicate Git leaf')
        nodes[parent][parts[-1]] = ('blob', row)
    hashes = {}
    for path in sorted(nodes, key=lambda value: (value.count('/') + bool(value), value), reverse=True):
        body = bytearray()
        for name, (kind, item) in sorted(nodes[path].items(),
                key=lambda item: (item[0] + ('/' if item[1][0] == 'tree' else '')).encode()):
            mode, digest = ('40000', hashes[item]) if kind == 'tree' else (item['mode'], item['git_blob'])
            body += mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(digest)
        hashes[path] = hashlib.sha1(b'tree ' + str(len(body)).encode() + b'\0' + body).hexdigest()
    return hashes


def stamp(value):
    return [value.st_dev, value.st_ino, value.st_mode, value.st_uid, value.st_gid,
            value.st_nlink, value.st_size, value.st_mtime_ns, value.st_ctime_ns]


class Reader:
    def __init__(self, output):
        self.output = output
        output.mkdir(mode=0o700)
        self.current = {}
        self.files = {}
        self.archive_manifest = []

    def read(self, path, *, postflight=False):
        path = Path(path).absolute()
        require(not any(item.is_symlink() for item in (path, *path.parents)), 'current input contains symlink')
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            before = os.fstat(fd)
            require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, 'current input is not an ordinary file')
            chunks, size = [], 0
            while size <= before.st_size:
                part = os.read(fd, min(1 << 20, before.st_size + 1 - size))
                if not part:
                    break
                chunks.append(part)
                size += len(part)
            raw = b''.join(chunks)
            require(len(raw) == before.st_size and stamp(before) == stamp(os.fstat(fd)) == stamp(path.lstat()),
                    'current input changed during complete read')
        finally:
            os.close(fd)
        value = {'pin': pin(raw), 'physical': stamp(before)}
        if str(path) in self.current:
            require(self.current[str(path)] == value, 'current input differs from initial read')
        else:
            require(not postflight, 'postflight introduced a new input')
            self.current[str(path)] = value
        return raw

    def write(self, name, value, *, raw=False):
        body = value if raw else canonical(value)
        path = self.output / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(body)
        require(path.read_bytes() == body, 'complete data output write/readback differs')

    def archive(self, raw):
        with zipfile.ZipFile(io.BytesIO(raw)) as opened:
            members = opened.infolist()
            require(0 < len(members) < 4096 and len({row.filename for row in members}) == len(members),
                    'complete archive inventory differs')
            require(sum(row.file_size for row in members) <= 2 << 30, 'archive expanded bound exceeded')
            for item in members:
                mode = item.external_attr >> 16
                require(not item.is_dir() and not item.filename.startswith('/')
                        and all(part not in ('', '.', '..') for part in item.filename.split('/'))
                        and not item.flag_bits & 1 and stat.S_ISREG(mode)
                        and stat.S_IMODE(mode) in (0o400, 0o500, 0o600, 0o644, 0o755),
                        'unsafe or nonregular original archive member')
                require(item.file_size <= 128 << 20, 'original member exceeds fixed data bound')
                body = opened.read(item)
                require(len(body) == item.file_size and binascii.crc32(body) & 0xffffffff == item.CRC,
                        'original member complete length/CRC differs')
                self.files[item.filename] = body
                self.archive_manifest.append({'path': item.filename, **pin(body), 'mode': mode,
                                              'compressed_bytes': item.compress_size, 'crc32': item.CRC})

    def member(self, path, root):
        require(type(path) is str and path.startswith(root + '/'), 'original path escaped evidence root')
        relative = path[len(root) + 1:]
        require(relative in self.files, 'original complete member missing: ' + relative)
        return self.files[relative]


def read_public(data, head, tree):
    require(data['commit']['sha'] == head and data['commit']['tree']['sha'] == tree
            and data['tree']['sha'] == tree and data['tree']['truncated'] is False,
            'complete public source identity differs')
    rows = [{'path': row['path'], 'mode': row['mode'], 'git_blob': row['sha'], 'bytes': row['size']}
            for row in data['tree']['tree'] if row['type'] == 'blob']
    trees = merkle(rows)
    require(trees[''] == tree and all(trees[row['path']] == row['sha']
            for row in data['tree']['tree'] if row['type'] == 'tree'), 'complete public Git Merkle roots differ')
    return {row['path']: row for row in rows}, trees


def read_seed(reader, outer, observer, before, after, output_root):
    files = reader.files
    raw = files['fresh-preseed/report.json']
    value = document(raw)
    check(raw, outer['fresh_preseed'], 'actual complete fresh preseed report')
    require(value['schema'] == 'hepta.hia.current-independent-entry-tools.v1'
            and value['passed'] is True and value['current_source_pins_preserved'] is True
            and value['source'] == outer['source'], 'actual fresh preseed source/result differs')
    require(all(value[name] is False for name in ('historical_qualification_reused', 'whole_cold_qualified',
            'whole_native_delivery_qualified', 'target_or_successor_compiler_used')), 'fresh preseed scope differs')
    sources = assignment(observer, 'EXPECTED_SEED_SOURCES')
    require(value['sources'] == sources and len(sources) == 16, 'actual sixteen seed source declarations differ')
    require(tuple(row['label'] for row in value['invocations']) == assignment(observer, 'EXPECTED_SEED_CALLS')
            and len(value['invocations']) == 61, 'original complete sixty-one invocation order differs')
    require(tuple(sorted(value['products'])) == assignment(observer, 'EXPECTED_PRODUCTS'),
            'original six preseed inventory products differ')
    original_rows = assignment(observer, 'ROOT_ROWS')
    require([{key: row[key] for key in ('name', 'bytes', 'sha256')}
             for row in value['historical_bootstrap_inputs']] == original_rows, 'original seven roots differ')
    require([row['name'] for row in value['initial_roots']] == [row['name'] for row in original_rows],
            'fresh initial root order differs')
    selected_receipt = document(reader.member(value['initial_root_receipt']['path'], output_root))
    check(reader.member(value['initial_root_receipt']['path'], output_root), value['initial_root_receipt'],
          'actual root receipt')
    require([{key: row[key] for key in ('name', 'bytes', 'sha256')}
            for row in selected_receipt['bootstrap']] == original_rows, 'actual consumed root declaration differs')
    transport = assignment(observer, 'BOUND_INPUTS')['root_transport']
    root_zip = files['inputs/original-roots.zip']
    check(root_zip, transport, 'complete fixed original root transport')
    require(outer['transport_inputs']['original-roots']['archive'] == transport
            and outer['transport_inputs']['original-roots']['old_execution_reused'] is False
            and outer['transport_inputs']['original-roots']['new_physical_custody'] is True,
            'actual original root transport scope differs')
    nested_members = {}
    with zipfile.ZipFile(io.BytesIO(root_zip)) as nested:
        inventory = nested.infolist()
        require(len(inventory) == 8 and {item.filename for item in inventory}
                == {row['name'] for row in original_rows} | {'original-roots.json'},
                'whole original eight-member root transport inventory differs')
        for item in inventory:
            require(not item.is_dir() and not item.flag_bits & 1
                    and stat.S_IFMT(item.external_attr >> 16) in (0, stat.S_IFREG),
                    'nonregular original root transport member')
            body = nested.read(item)
            require(len(body) == item.file_size and binascii.crc32(body) & 0xffffffff == item.CRC
                    and body == files['inputs/original-roots/' + item.filename],
                    'whole nested root transport/custody body differs')
            nested_members[item.filename] = pin(body)
    require(nested_members == outer['transport_inputs']['original-roots']['members'],
            'whole actual original root transport member identities differ')
    original_receipt_raw = files['inputs/original-roots/original-roots.json']
    check(original_receipt_raw, assignment(observer, 'ROOT_RECEIPT_PIN'), 'whole fixed original root receipt')
    original_receipt = document(original_receipt_raw)
    require(canonical(original_receipt) == original_receipt_raw
            and canonical(selected_receipt) == reader.member(value['initial_root_receipt']['path'], output_root),
            'original and selected root receipt encoding differs')
    inverse = copy.deepcopy(selected_receipt)
    for actual, original in zip(inverse['bootstrap'], original_receipt['bootstrap']):
        actual['path'] = original['path']
    require(canonical(inverse) == original_receipt_raw,
            'exact seven path-field inverse does not restore complete original receipt')
    require(outer['initial_root_transport']['path_fields_changed'] == 7
            and outer['initial_root_transport']['all_non_path_fields_unchanged'] is True
            and outer['initial_root_transport']['complete_inverse_matches_original'] is True
            and outer['initial_root_transport']['old_qualification_reused'] is False,
            'actual root projection scope differs')
    reader.write('ORIGINAL_ROOT_TRANSPORT_MEMBERS.json', nested_members)
    initial_buffers, prior_outputs, checked_calls, stdout_by_label = {}, {}, [], {}

    def remember(body, mapping, label):
        identity = (len(body), hashlib.sha256(body).hexdigest())
        if identity in mapping:
            require(mapping[identity]['body'] == body, 'complete byte collision in native ancestry')
        mapping[identity] = {'body': body, 'label': label}

    def earlier(body, *, include_roots=False):
        identity = (len(body), hashlib.sha256(body).hexdigest())
        match = prior_outputs.get(identity) or (initial_buffers.get(identity) if include_roots else None)
        require(match is not None and match['body'] == body, 'native call uses unbound later or external bytes')
        return match['label']

    for row in value['historical_bootstrap_inputs']:
        body = reader.member(row['path'], output_root)
        check(body, row, 'complete original root')
        require(body == reader.member(next(item['path'] for item in selected_receipt['bootstrap']
                if item['name'] == row['name']), output_root), 'new root custody changed original bytes')
        remember(body, initial_buffers, 'original-root:' + row['name'])
    full_hia_sources = {}
    for ordinal, call in enumerate(value['invocations']):
        label = call['label']
        prefix = 'fresh-preseed/calls/%03d-%s' % (ordinal, label)
        program = reader.member(call['executable'], output_root)
        check(program, call['executable_pin'], 'complete native preseed program')
        parent = earlier(program, include_roots=True)
        input_raw, stdout, stderr = (files[prefix + suffix] for suffix in ('.stdin.bin', '.stdout.bin', '.stderr.bin'))
        for body, field in ((input_raw, 'input'), (stdout, 'stdout'), (stderr, 'stderr')):
            check(body, call[field], 'complete native preseed ' + field)
        require(call['returncode'] == 0 and not stderr and stdout
                and 0 <= call['wall_elapsed_ns'] < 30_000_000_000, 'original preseed result/30s budget differs')
        dependencies = []
        if label.endswith('-core'):
            name = 'examples/hia_bootstrap/' + label[:-5] + '.hepta'
            check(input_raw, sources[name], 'actual whole HIA source input')
            check(input_raw, before[name], 'actual HIA input and complete source map')
            require(before[name] == after[name] and call['arguments'] == ['--agent-compact'],
                    'whole HIA input or assembly invocation differs')
            full_hia_sources[name] = pin(input_raw)
        elif label.endswith('-project'):
            core = stdout_by_label[label[:-8] + '-core']
            require(input_raw == b'[' + core + b',"f0",1]', 'complete projector input relation differs')
            dependencies.append(label[:-8] + '-core')
        elif '-flat-' in label:
            role = label.split('-flat-', 1)[0]
            require(input_raw == stdout_by_label[role + '-project'], 'complete native backend input differs')
            dependencies.append(role + '-project')
        else:
            magic = input_raw[:8]
            widths = {b'HIAFLT01': 1, b'HIASHA01': 2, b'HIAQDP01': 2, b'HIACOP01': 1}
            require(magic in widths, 'unknown original seed framing protocol')
            count = widths[magic]
            sizes = struct.unpack_from('<' + 'Q' * count, input_raw, 8)
            cursor = 8 + count * 8
            require(cursor + sum(sizes) == len(input_raw), 'complete preseed frame extent differs')
            for size in sizes:
                dependencies.append(earlier(input_raw[cursor:cursor + size]))
                cursor += size
        if not label.endswith('-core'):
            require(call['arguments'] == [], 'unexpected seed invocation arguments')
        checked_calls.append({'ordinal': ordinal, 'label': label, 'program': pin(program),
            'program_predecessor': parent, 'input': pin(input_raw), 'input_predecessors': dependencies,
            'stdout': pin(stdout), 'stderr': pin(stderr), 'wall_elapsed_ns': call['wall_elapsed_ns'],
            'qualification_seconds': 30})
        stdout_by_label[label] = stdout
        remember(stdout, prior_outputs, label)
    require(set(full_hia_sources) == set(sources), 'complete sixteen actual HIA source bodies missing')
    current_roots = {row['name']: row for row in value['initial_roots']}
    for row in value['initial_roots'] + list(value['products'].values()):
        body = reader.member(row['path'], output_root)
        check(body, row, 'complete current root or preseed product')
        earlier(body, include_roots=True)
    for row in original_rows:
        name = row['name']
        if name not in ('hia-cold-qualification-driver', 'hia-cold-process-owner'):
            require({key: current_roots[name][key] for key in ('name', 'bytes', 'sha256')} == row,
                    'one of five fixed bootstrap roots changed')
    driver = value['current_root_derivations']['hia-cold-qualification-driver']
    require(driver['source_path'] == 'examples/hia_bootstrap/cold_qualification_driver.hepta'
            and driver['source'] == sources[driver['source_path']]
            and driver['independent_complete_byte_comparison'] is True
            and driver['whole_cold_qualification_claimed'] is False, 'actual current driver derivation differs')
    check(stdout_by_label['cold_qualification_driver-flat-cold-bulk-word'], driver['policy'], 'current driver policy')
    check(stdout_by_label['cold-sha-dispatch'], driver['sha256_flat'], 'current SHA dispatch')
    check(stdout_by_label['current-qualification-driver'], driver['product'], 'current driver complete output')
    require(reader.member(current_roots['hia-cold-qualification-driver']['path'], output_root)
            == stdout_by_label['current-qualification-driver'], 'current driver root is not actual pack stdout')
    owner = value['current_root_derivations']['hia-cold-process-owner']
    require(owner['helper_source_head'] == SOURCE_HEAD and owner['native_profile'] == 'v1'
            and owner['whole_cold_qualification_claimed'] is False and all(owner[name] is True for name in (
                'historical_complete_byte_comparison', 'independent_complete_byte_comparison',
                'native_stdout_selected', 'policy_source_generation_equal', 'unchanged_packer_source')),
            'actual original owner derivation differs')
    check(stdout_by_label['current-process-owner'], owner['product'], 'current complete owner output')
    require(reader.member(current_roots['hia-cold-process-owner']['path'], output_root)
            == stdout_by_label['current-process-owner'], 'current owner root is not actual pack stdout')
    host_expected = {'tools/hia_native_cold_preseed.py': value['driver'],
        'tools/generate_hia_cold_qualification_driver.py': driver['independent_reference_author'],
        **owner['authoring_inputs']}
    require(len(host_expected) == 5, 'original explicit host input domain differs')
    declared = assignment(observer, 'CURRENT_PRESEED_INPUTS')
    require(len(declared) == 22 and set(declared) == set(sources) | set(HOST_SOURCES),
            'current protected seed/source-helper domain differs')
    for name, path in HOST_SOURCES.items():
        body = reader.read(path)
        check(body, before[name], 'complete current public host input')
        check(body, declared[name], 'current protected host input')
        require(before[name] == after[name], 'preseed host input changed during normal authoring')
        if name in host_expected:
            check(body, host_expected[name], 'actual recorded host input')
            require(host_expected[name]['path'] == outer['source'] + '/' + name,
                    'actual host source locator differs')
    require(owner['helper_git_blob'] == before['tools/hia_cold_owner_source_root.py']['git_blob'],
            'actual owner helper public source binding differs')
    reader.write('PRESEED_CALLS_VERIFIED.json', checked_calls)
    reader.write('PRESEED_HIA_SOURCE_BODIES.json', full_hia_sources)
    return value


def read_normal_calls(reader, outer, prep, output_root):
    files = reader.files
    records = []
    for call in prep['calls']:
        label = call['label']
        prefix = 'preparation/' + label
        seconds = 30 if label == 'native-contract-producer' else 120
        own = call['process_ownership']
        require(call['returncode'] == 0 and 0 <= call['wall_elapsed_ns'] < seconds * 1_000_000_000
                and own['preparation_completed'] is True and own['timed_out'] is False,
                'actual original normal call result/deadline differs')
        for name in ('stdout', 'stderr'):
            check(files[prefix + '.' + name], call[name], 'complete ordinary call stream')
        require(files[prefix + '.stderr'] == files[prefix + '.owner.json.stdout.log']
                == files[prefix + '.owner.json.stderr.log'] == b'', 'original call or owner error stream differs')
        owner_raw = files[prefix + '.owner.json']
        owner = document(owner_raw)
        added = {'preparation_completed', 'terminated_descendants', 'receipt_sha256',
                 'work_started_ns', 'supervisor_returncode', 'work_deadline_ns'}
        require(set(own) - set(owner) == added and not set(owner) - set(own)
                and {key: own[key] for key in owner} == owner, 'complete original owner summary differs')
        require(own['receipt_sha256'] == hashlib.sha256(owner_raw).hexdigest()
                and own['supervisor_returncode'] == 0 and own['terminated_descendants'] == 0
                and own['work_deadline_ns'] - own['work_started_ns'] == seconds * 1_000_000_000,
                'actual owner receipt or whole deadline differs')
        require(owner['qualification_seconds'] == seconds and owner['cleanup_seconds'] == 3
                and owner['status'] == 'OWNED_PROCESS_COMPLETED' and owner['returncode'] == 0
                and owner['event_overflow'] is False and owner['historical_descendant_inventory_complete'] is False
                and owner['exit_observed_before_deadline'] is True and owner['subreaper_enabled'] is True,
                'actual original process-owner scope differs')
        cleanup = owner['cleanup']
        require(cleanup['attempted'] is True and cleanup['complete'] is True
                and cleanup['deadline_exceeded'] is False and cleanup['observed_echild'] is True
                and cleanup['leader_reaped'] is True and cleanup['remaining_direct_children'] == cleanup['errors'] == [],
                'actual bounded process cleanup differs')
        request_raw = files[prefix + '.owner.json.request.json']
        request = document(request_raw)
        require(hashlib.sha256(request_raw).hexdigest() == owner['request_sha256']
                and request['implementation_sha256'] == owner['implementation_sha256']
                and request['qualification_seconds'] == seconds and request['cleanup_seconds'] == 3
                and request['deadline_ns'] - request['started_ns'] == seconds * 1_000_000_000,
                'complete owner request/implementation/deadline binding differs')
        require(request['cwd'] == outer['source'] and request['receipt_path'] == output_root + '/' + prefix + '.owner.json'
                and request['stdout_path'] == output_root + '/' + prefix + '.stdout'
                and request['stderr_path'] == output_root + '/' + prefix + '.stderr', 'actual owned stream paths differ')
        if label != 'native-contract-producer':
            require(request['command'] == call['argv'], 'actual normal module invocation differs')
        else:
            require(call['argv'] == [prep['native_producer']['path']], 'actual native contract producer differs')
            bindings = []
            for node in ast.parse(request['command'][-1]).body:
                if (isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Tuple)
                        and [part.id for part in node.targets[0].elts]
                        == ['path', 'expected_size', 'expected_sha', 'command', 'environment']):
                    bindings.append(ast.literal_eval(node.value))
            wire = files['preparation/native-contract-producer.input']
            require(bindings == [(output_root + '/preparation/native-contract-producer.input', len(wire),
                hashlib.sha256(wire).hexdigest(), call['argv'], {'PATH': ''})],
                'complete original sealed producer input differs')
        records.append({'label': label, 'qualification_seconds': seconds, 'cleanup_seconds': 3,
            'returncode': call['returncode'], 'wall_elapsed_ns': call['wall_elapsed_ns'],
            'owner_receipt': pin(owner_raw), 'owner_request': pin(request_raw),
            'stdout': pin(files[prefix + '.stdout']), 'stderr': pin(files[prefix + '.stderr']),
            'observed_echild': True, 'historical_descendant_inventory_complete': False})
    reader.write('NORMAL_CALLS_VERIFIED.json', records)
    return records


def main():
    require(all(value is not None for value in (SOURCE_HEAD, SOURCE_TREE, RUNNER_HEAD,
            RUNNER_TREE, RUN_ID, SOURCE_COUNT, SOURCE_BYTES)), "actual final identities are unbound")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifact', type=Path, required=True)
    parser.add_argument('--official', type=Path, required=True)
    parser.add_argument('--source-public', type=Path, required=True)
    parser.add_argument('--runner-public', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    reader = Reader(args.output)
    started = time.monotonic_ns()
    result = {'schema': 'hepta.audit.emit64-final-same-head-complete-actual-readback.v1',
        'status': 'FAIL', 'native_calls_executed_by_reader': 0, 'project_imports': 0,
        'subprocess_calls': 0, 'network_calls': 0, 'historical_qualification_reused': False,
        'final_same_head_zero_delta_qualified': False, 'whole_cold_qualified': False,
        'whole_native_release_qualified': False, 'installed_release_qualified': False,
        'worker_qualified': False, 'historical_complete_descendant_inventory_claimed': False}
    try:
        reader.read(Path(__file__))
        official = document(reader.read(args.official))
        archive = reader.read(args.artifact)
        reader.archive(archive)
        files = reader.files
        reader.write('ARCHIVE_MANIFEST.json', reader.archive_manifest)
        run, jobs = official['run'], official['jobs']['jobs']
        artifacts = official['artifacts']['artifacts']
        branch_runs = official['branch_runs']
        require(branch_runs['total_count'] == len(branch_runs['workflow_runs']) == 1
                and branch_runs['workflow_runs'][0]['id'] == run['id'], 'unique original branch run differs')
        require(run['id'] == RUN_ID and run['run_attempt'] == 1 and run['event'] == 'push' and run['head_sha'] == RUNNER_HEAD
                and run['head_branch'] == BRANCH and run['status'] == 'completed'
                and run['conclusion'] == 'success', 'actual run identity or terminal differs')
        require(len(jobs) == 1 and jobs[0]['run_id'] == run['id'] and jobs[0]['status'] == 'completed'
                and jobs[0]['conclusion'] == 'success' and all(row['status'] == 'completed'
                and row['conclusion'] == 'success' for row in jobs[0]['steps']), 'all original workflow steps differ')
        require(len(artifacts) == 1 and artifacts[0]['workflow_run']['id'] == run['id']
                and artifacts[0]['workflow_run']['head_sha'] == RUNNER_HEAD
                and artifacts[0]['size_in_bytes'] == len(archive)
                and artifacts[0]['digest'] == 'sha256:' + pin(archive)['sha256'], 'official complete artifact identity differs')
        public = document(reader.read(args.source_public))
        public_rows, public_trees = read_public(public, SOURCE_HEAD, SOURCE_TREE)
        require(len(public_rows) == SOURCE_COUNT and sum(row['bytes'] for row in public_rows.values()) == SOURCE_BYTES,
                'complete frozen source inventory differs')
        public_runner = document(reader.read(args.runner_public))
        runner_rows, runner_trees = read_public(public_runner, RUNNER_HEAD, RUNNER_TREE)
        require(len(runner_rows) == 2 and len(runner_trees) == 3, 'two-file original runner differs')
        observer = files['DRIVER.py']
        require(observer == files['runner/observe_native_prepare.py'], 'actual complete observer copy differs')
        for row in public_runner['files']:
            data = row['result']['structuredContent']
            require(base64.b64decode(''.join(data['content'].split()), validate=True) == files['runner/' + row['path']],
                    'complete original runner body differs from public source')
        require(assignment(observer, 'HEAD') == SOURCE_HEAD and assignment(observer, 'TREE') == SOURCE_TREE
                and assignment(observer, 'SOURCE_COUNT') == SOURCE_COUNT
                and assignment(observer, 'SOURCE_BYTES') == SOURCE_BYTES, 'actual observer source binding differs')
        outer = document(files['RESULT.json'])
        prep = document(files['preparation/report.json'])
        require(outer['schema'] == 'hepta.audit.emit64-raw32-final-same-head-normal.v1'
                and outer['status'] == 'PASS' and outer['source_head'] == SOURCE_HEAD
                and outer['before_source_tree'] == SOURCE_TREE and outer['postflight_errors'] == []
                and outer['limits'] == LIMITS, 'actual complete normal authoring result differs')
        required_true = ('all_captured_inputs_attempted', 'all_changes_within_original_native_prepare_outputs',
            'authority_unchanged', 'head_index_unchanged', 'inner_preparation_passed', 'native_contract_generated',
            'native_preparation_attempted', 'fresh_preseed_attempted', 'fresh_preseed_passed',
            'preseed_source_unchanged', 'preseed_unchanged', 'runner_unchanged',
            'same_head_preseed_and_preparation', 'final_same_head_zero_delta_qualified',
            'development_source_authoring')
        required_false = ('prior_preseed_execution_reused', 'prior_qualification_transferred',
            'old_physical_identity_reused', 'source_control_tests_reexecuted', 'whole_cold_qualified',
            'whole_native_delivery_qualified',
            'outer_historical_descendant_inventory_complete')
        require(all(outer[name] is True for name in required_true)
                and all(outer[name] is False for name in required_false), 'actual bounded fresh/normal scope differs')
        require(all(outer[name] == prep[name] == value for name, value in PROFILES.items()),
                'complete explicit profile selection differs')
        require(len(outer['calls']) == 2 and outer['normal_preparation_calls'] == 11
                and outer['native_source_count'] == 1920, 'original outer and normal call counts differ')
        output_root = str(PurePosixPath(outer['preparation_report']['path']).parent.parent)
        for call, prefix, module in zip(outer['calls'], ('preseed-owner/', ''),
                ('tools.hia_native_cold_preseed', 'tools.hia_native_budgeted_core_optimized_prepare')):
            require(call['returncode'] == 0 and call['timed_out'] is False
                    and all(call[name] is True for name in ('leader_reaped', 'process_group_absent', 'echild'))
                    and call['waitpid'] is None and 0 <= call['wall_seconds'] < 600
                    and call['argv'][1:4] == ['-B', '-m', module], 'original 600+3+3 owner result differs')
            for name in ('stdout', 'stderr'):
                check(files[prefix + name], call[name], 'complete original outer stream')
            require(files[prefix + 'stderr'] == b'', 'original outer error stream differs')
        marker = b'    begin, timed = time.monotonic(), False\n'
        starts = [index for index in range(len(observer)) if observer.startswith(marker, index)]
        require(len(starts) == 2 and all(pin(observer[index:index + 1347])['sha256']
                == '70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259' for index in starts),
                'both original complete owner bodies differ')
        require(outer['original_preseed_and_preparation_owner'] == assignment(observer, 'PREPARATION_OWNER_PIN'),
                'original owner source pin differs')

        maps, physical = [], []
        for label, field in (('SOURCE_BEFORE', 'source_before'), ('PRESEED_SOURCE_AFTER', 'preseed_source_after'),
                             ('SOURCE_AFTER', 'source_after')):
            raw = unpack_gzip(files[label + '.json.gz'])
            check(raw, outer[field], 'complete original source snapshot')
            rows = document(raw)
            require(len(rows) == SOURCE_COUNT and [row['path'] for row in rows] == sorted({row['path'] for row in rows})
                    and all(set(row) == {'path', 'mode', 'git_blob', 'bytes', 'sha256'} for row in rows),
                    'complete source snapshot inventory differs')
            require(outer[field]['files'] == SOURCE_COUNT and outer[field]['errors'] == outer[field]['unknown'] == []
                    and outer[field]['source_bytes'] == sum(row['bytes'] for row in rows), 'complete source record differs')
            ph = outer[field]['physical_source']
            check(files[label + '_PHYSICAL.json.gz'], ph['compressed'], 'physical source compressed body')
            physical_raw = unpack_gzip(files[label + '_PHYSICAL.json.gz'])
            check(physical_raw, ph, 'complete source physical snapshot')
            pm = document(physical_raw)
            require(ph['fields'] == ['dev', 'ino', 'bytes', 'mtime_ns', 'ctime_ns', 'mode', 'nlink']
                    and len(pm) == ph['files'] == SOURCE_COUNT and set(pm) == {row['path'] for row in rows},
                    'complete physical source inventory differs')
            for row in rows:
                item = pm[row['path']]
                require(len(item) == 7 and all(type(value) is int for value in item) and item[2] == row['bytes']
                        and item[5] == int(row['mode'], 8) and item[6] == 1, 'complete physical source fields differ')
            maps.append(rows)
            physical.append(pm)
        require(maps[0] == maps[1] and physical[0] == physical[1]
                and merkle(maps[0])[''] == SOURCE_TREE and sum(row['bytes'] for row in maps[0]) == SOURCE_BYTES,
                'fresh preseed changed complete source bytes or physical identities')
        require(files['PRESEED_PHYSICAL_BEFORE.json.gz'] == files['PRESEED_PHYSICAL_AFTER.json.gz']
                == files['PRESEED_SOURCE_AFTER_PHYSICAL.json.gz'], 'independent whole preseed physical observations differ')
        for field, label in (('preseed_source_physical_before', 'PRESEED_PHYSICAL_BEFORE'),
                             ('preseed_source_physical_after', 'PRESEED_PHYSICAL_AFTER')):
            check(files[label + '.json.gz'], outer[field]['compressed'], 'preseed compressed physical snapshot')
            check(unpack_gzip(files[label + '.json.gz']), outer[field], 'preseed whole physical snapshot')
        before, after = ({row['path']: row for row in rows} for rows in (maps[0], maps[2]))
        require(public_rows == {name: {key: row[key] for key in ('path', 'mode', 'git_blob', 'bytes')}
                for name, row in before.items()}, 'every actual original public source leaf differs')
        after_tree = merkle(maps[2])['']
        require(after_tree == outer['prepared_tree'], 'independent complete prepared source Merkle differs')
        changes = [{'path': row['path'], 'before': prior, 'after': row}
                   for prior, row in zip(maps[0], maps[2]) if row != prior]
        require(changes == outer['changed_sources'] and len(changes) == outer['changed_source_bytes_preserved']
                and outer['source_modified'] is bool(changes), 'complete actual generated source delta differs')
        changed_names = [row['path'] for row in changes]
        require(changes == [] and outer['source_modified'] is False and maps[0] == maps[2]
                and after_tree == SOURCE_TREE, 'final complete source bytes or modes changed')
        require({name for name in files if name.startswith('generated/')}
                == {'generated/' + name for name in changed_names}, 'complete generated output archive domain differs')
        for row in changes:
            check(files['generated/' + row['path']], row['after'], 'complete generated source body')
            require(row['before']['mode'] == row['after']['mode'], 'normal generated source mode changed')
        authority_raw = reader.read(BASE / 'source/docs/HIA_NATIVE_SOURCE_AUTHORITY.json')
        check(authority_raw, before['docs/HIA_NATIVE_SOURCE_AUTHORITY.json'], 'actual complete source authority')
        check(authority_raw, outer['authority_before'], 'normal source authority observation')
        authority = document(authority_raw)
        names = authority['paths']
        require(set(authority) == {'schema', 'paths'} and len(names) == 1920 and names == sorted(set(names)),
                'complete native authority domain differs')
        allowed = set(names) | EXTRA_OUTPUTS
        require(set(changed_names) <= allowed and not SAME_BYTES & allowed, 'actual source change escaped normal output domain')
        require(outer['same_bytes_writer_domain']['paths'] == sorted(SAME_BYTES)
                and outer['same_bytes_writer_domain']['allowed_changed_stat_fields'] == ['mtime_ns', 'ctime_ns']
                and outer['same_bytes_writer_domain']['whole_current_bytes_required_unchanged'] is True
                and outer['same_bytes_writer_domain']['previous_1918_outer_failure_reclassified'] is False,
                'original metadata-only author domain differs')
        for name, expected in outer['same_bytes_writer_domain']['authors'].items():
            require({key: before[name][key] for key in ('bytes', 'sha256')} == expected
                    and before[name] == after[name], 'complete actual normal author source differs')
        physical_changes = []
        for name in sorted(before):
            old, new = physical[0][name], physical[2][name]
            if old != new:
                same = name in SAME_BYTES and all(old[index] == new[index] for index in (0, 1, 2, 5, 6))
                require(name in allowed or same, 'physical source change escaped normal output domain')
                physical_changes.append({'path': name, 'before': old, 'after': new,
                    'declared_output_domain': name in allowed, 'declared_same_bytes_write_domain': name in SAME_BYTES,
                    'same_bytes_metadata_change_admitted': same})
        require(outer['source_before']['physical_source']['changes'] == outer['preseed_source_after']['physical_source']['changes'] == []
                and physical_changes == outer['source_after']['physical_source']['changes']
                and all(before[name] == after[name] for name in SAME_BYTES), 'all actual physical source changes differ')
        state_before, state_after = outer['state_before'], outer['state_after']
        index_raw = b''.join(row['mode'].encode() + b' ' + row['git_blob'].encode() + b' 0\t'
                             + row['path'].encode() + b'\0' for row in maps[0])
        require(state_before['head'] == SOURCE_HEAD and state_before['head_tree'] == SOURCE_TREE
                and state_before['status'] == '' and all(state_before[key] == state_after[key]
                for key in ('head', 'head_tree', 'index')), 'actual complete Git state differs')
        check(index_raw, state_before['index'], 'independent whole original Git index')
        require(state_after == state_before, 'final complete Git state changed')
        require(state_after['status'] == ''.join(' M ' + name + '\n' for name in changed_names),
                'actual whole Git status does not match complete generated delta')
        runner = document(files['RUNNER_BEFORE.json'])
        require(runner == document(files['RUNNER_AFTER.json']) == outer['runner_before'] == outer['runner_after']
                and runner['head'] == RUNNER_HEAD and runner['tree'] == RUNNER_TREE
                and set(runner['files']) == set(runner_rows), 'complete original runner snapshots differ')
        for name, expected in runner['files'].items():
            check(files['runner/' + name], expected, 'complete actual runner file')
            require(expected['git_blob'] == runner_rows[name]['git_blob'], 'actual runner public leaf differs')
        domains = outer['current_declared_source_domains']
        require(domains['ndu'] == assignment(observer, 'CURRENT_NDU_INPUTS') and len(domains['ndu']) == 89
                and domains['preseed_retained_plus_raw32_helper'] == assignment(observer, 'CURRENT_PRESEED_INPUTS')
                and len(domains['preseed_retained_plus_raw32_helper']) == 22
                and domains['entire_transitive_python_dependency_claimed'] is False
                and domains['complete_source_snapshot_required'] is True, 'current protected source domain declarations differ')
        for name, expected in {**domains['ndu'], **domains['preseed_retained_plus_raw32_helper']}.items():
            require(before[name] == after[name] and {key: before[name][key] for key in ('bytes', 'sha256')} == expected,
                    'an actual protected NDU/preseed source changed')

        seed = read_seed(reader, outer, observer, before, after, output_root)
        captures_before, captures_after = outer['captured_inputs_before'], outer['captured_inputs_after']
        require(set(captures_before) == set(captures_after), 'complete final captured input domain differs')
        categories = {'source_snapshot': 0, 'complete_archive_body': 0}
        for name, old in captures_before.items():
            new = captures_after[name]
            require(old['pin'] == new['pin'] and old['physical_identity_required'] == new['physical_identity_required'],
                    'actual captured input content differs')
            if old['physical_identity_required']:
                require(old['stamp'] == new['stamp'], 'actual required captured physical identity differs')
            for record in (old, new):
                item = record['stamp']
                require(len(item) == 7 and item[2] == record['pin']['bytes']
                        and stat.S_ISREG(item[5]) and item[6] == 1, 'actual captured ordinary physical fields differ')
            if name.startswith(outer['source'] + '/'):
                relative = name[len(outer['source']) + 1:]
                require(old['pin'] == {key: before[relative][key] for key in ('bytes', 'sha256')}
                        == {key: after[relative][key] for key in ('bytes', 'sha256')}
                        and old['stamp'] == physical[0][relative] and new['stamp'] == physical[2][relative],
                        'actual captured source/snapshot relation differs')
                categories['source_snapshot'] += 1
            else:
                check(reader.member(name, output_root), old['pin'], 'complete final captured input body')
                categories['complete_archive_body'] += 1
        require(prep['passed'] is True and prep['source'] == outer['source'] and prep['base_commit'] == SOURCE_HEAD
                and prep['source_count'] == 1920 and prep['phase_count'] == 60
                and prep['plan_regeneration_twice_exact'] is True and prep['development_authoring'] is True,
                'complete actual ordinary preparation result differs')
        require(all(prep[name] is False for name in ('whole_cold_qualified', 'whole_native_delivery_qualified',
                'target_or_successor_compiler_used')), 'ordinary authoring broader qualification differs')
        check(files['preparation/report.json'], outer['preparation_report'], 'complete original normal report')
        require(tuple(row['label'] for row in prep['calls']) == assignment(observer, 'EXPECTED_CALL_LABELS')
                and len(prep['calls']) == 11, 'complete eleven original normal call order differs')
        calls = read_normal_calls(reader, outer, prep, output_root)
        require(prep['native_producer'] == seed['products']['hia-source-contract'], 'actual fresh native producer differs')
        check(reader.member(prep['native_producer']['path'], output_root), prep['native_producer'],
              'complete fresh producer image')
        source_manifest = document(files['preparation/source-manifest.json'])
        require(source_manifest == {name: after[name]['sha256'] for name in names}
                and prep['source_bytes'] == sum(after[name]['bytes'] for name in names),
                'all actual normal source digests/lengths differ')
        wire = b'HIASXM01' + struct.pack('<3Q', len(names), 1, 0) + b''.join(
            struct.pack('<2Q', len(name.encode('ascii')), after[name]['bytes'])
            + bytes.fromhex(after[name]['sha256']) + name.encode('ascii') for name in names)
        require(wire == files['preparation/source-manifest.hiasxm'], 'complete actual HIASXM wire differs')
        check(wire, prep['source_manifest'], 'actual source manifest observation')
        prior_pins, final_pins = (document(files['preparation/' + name])
                                 for name in ('before-source-pins.json', 'after-source-pins.json'))
        require(set(prior_pins) == set(final_pins) == set(names) | EXTRAS
                and prior_pins == {name: {key: before[name][key] for key in ('bytes', 'sha256')} for name in prior_pins}
                and final_pins == {name: {key: after[name][key] for key in ('bytes', 'sha256')} for name in final_pins},
                'complete 1922 normal source/development before-after pins differ')
        require(prep['changed_sources'] == [name for name in names if prior_pins[name] != final_pins[name]]
                and sorted(prep['changed_development_artifacts']) == sorted(name for name in EXTRAS
                    if prior_pins[name] != final_pins[name]), 'complete inner source/development delta differs')
        require(prep['changed_sources'] == [] and prep['changed_development_artifacts'] == []
                and prior_pins == final_pins, 'final normal inner native or development inputs changed')
        contract_raw = files['preparation/native-contract-producer.stdout']
        contract_name = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
        check(contract_raw, after[contract_name], 'actual generated contract and complete final source')
        check(contract_raw, prep['native_contract'], 'actual inner native contract')
        check(contract_raw, outer['native_contract'], 'actual outer native contract')
        if contract_name in changed_names:
            require(contract_raw == files['generated/' + contract_name], 'whole contract output copy differs')
        contract = document(contract_raw)
        require(contract['source_identity']['files'] == {name: after[name]['sha256'] for name in names
                if name != contract_name}, 'complete actual 1919 nonself contract source identity differs')
        producer_input = files['preparation/contract-producer-input.hiascg']
        require(producer_input == files['preparation/native-contract-producer.input']
                and producer_input[:8] == b'HIASCG01', 'whole original producer packet differs')
        metadata_bytes, inventory_bytes, reserved = struct.unpack_from('<3Q', producer_input, 8)
        require(reserved == 0 and len(producer_input) == 32 + metadata_bytes + inventory_bytes,
                'complete native producer packet extent differs')
        metadata_raw = producer_input[32:32 + metadata_bytes]
        check(metadata_raw, prep['metadata'], 'complete original native metadata')
        check(metadata_raw, after['docs/HIA_NATIVE_SELFHOST_METADATA.json'], 'metadata and actual source snapshot')
        metadata = document(metadata_raw)
        expected_contract = copy.deepcopy(metadata)
        require(expected_contract['source_identity']['files'] == {}, 'original metadata self slot differs')
        expected_contract['source_identity']['files'] = {name: after[name]['sha256'] for name in names if name != contract_name}
        require(expected_contract == contract, 'complete native contract JSON differs from metadata/current source')
        producer_sources = {name: after[name]['sha256'] for name in names}
        producer_sources[contract_name] = before[contract_name]['sha256']
        inventory = b'HIASPI01' + struct.pack('<Q', len(names)) + b''.join(
            struct.pack('<Q', len(name.encode('ascii'))) + bytes.fromhex(producer_sources[name]) + name.encode('ascii')
            for name in names)
        require(producer_input[32 + metadata_bytes:] == inventory, 'complete producer inventory with previous-self slot differs')
        cold = metadata['native_cold_qualification']
        require(cold['qualification_wall_limit_seconds'] == 180 and cold['cleanup_wall_limit_seconds'] == 3
                and len(cold['phase_plan_catalog']) == 60 and sum(row['node_count'] for row in cold['phase_plan_catalog'])
                    == prep['qualification_nodes']
                and cold['scheduler'] == {'phase_workers': 2, 'archive_workers': 1,
                    'max_pending_archives': 2, 'max_unsealed_phases': 4},
                'unchanged original cold catalog/deadlines differ; cold has not run')
        for name in changed_names:
            reader.write('generated/' + name, files['generated/' + name], raw=True)
        reader.write('GENERATED_SOURCE_ROWS.json', changes)
        reader.write('PREPARED_SOURCE_MAP.json', maps[2])
        reader.write('SOURCE_BEFORE_MAP.json', maps[0])
        result.update(status='PASS', unique_run=run['id'], unique_attempt=1, original_job=jobs[0]['id'],
            original_artifact=artifacts[0]['id'], archive=pin(archive), archive_members=len(files),
            archive_expanded_bytes=sum(len(raw) for raw in files.values()), source_head=SOURCE_HEAD,
            source_before_tree=SOURCE_TREE, source_files=SOURCE_COUNT, source_before_bytes=SOURCE_BYTES,
            source_after_bytes=sum(row['bytes'] for row in maps[2]), actual_prepared_tree=after_tree,
            source_public_nested_trees=len(public_trees), complete_public_runner_bodies=2,
            native_preseed_invocations=61, preseed_complete_HIA_source_bodies=16,
            preseed_explicit_host_source_bodies=5, extra_protected_helper_source_bodies=1,
            normal_preparation_calls=11, normal_calls=calls, native_authority_paths=1920,
            nonself_contract_inputs=1919, protected_NDU_source_inputs=89,
            fresh_preseed_source_bytes_and_physical_unchanged=True,
            source_changes=changes, normal_output_physical_changes=len(physical_changes),
            complete_terminal_captured_inputs=len(captures_before), captured_categories=categories,
            observed_outer_calls=outer['calls'], observed_outer_seconds=outer['wall_seconds'],
            original_limits=LIMITS, full_source_snapshot_byte_mode_index_physical_verified=True,
            all_original_source_body_bytes_in_archive=False, source_may_be_frozen_from_actual_generated_outputs=False,
            final_same_head_zero_delta_qualified=True, complete_source_and_git_state_unchanged=True,
            whole_cold_phases_executed=0, normal_package_generated=False)
    except BaseException:
        result['error'] = traceback.format_exc()
    finally:
        errors = []
        for path in sorted(reader.current):
            try:
                reader.read(path, postflight=True)
            except BaseException as failure:
                errors.append({'path': path, 'error': repr(failure)})
        result['current_input_postflight_errors'] = errors
        result['current_input_postflight_equal'] = not errors
        result['current_input_files'] = len(reader.current)
        result['reader_elapsed_ns'] = time.monotonic_ns() - started
        if errors:
            result['status'] = 'FAIL'
        reader.write('CURRENT_INPUTS.private.json', reader.current)
        reader.write('RESULT.json', result)
        print(json.dumps({key: result[key] for key in ('status', 'unique_run', 'archive_members',
            'native_preseed_invocations', 'normal_preparation_calls', 'reader_elapsed_ns', 'error') if key in result},
            sort_keys=True))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
