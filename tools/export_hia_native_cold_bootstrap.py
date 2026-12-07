"""Export the original eight bootstrap products after fresh construction readback.

This development observer reads the actual preseed, preparation and seven-stage
construction. It executes no compiler or native product and grants no cold or
distribution qualification. Existing historical evidence in a source checkout
is neither removed nor rewritten. Only a new bin/ and manifest are published;
the complete observer receipt is adjacent to that new output directory.
"""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import sys
import time
import traceback

ROOT_NAMES = (
    'hia-seed-assembly', 'hia-seed-projector', 'hia-seed-backend',
    'hia-seed-filter-pack', 'hia-cold-qualification-driver',
    'hia-independent-subprocess', 'hia-cold-process-owner',
)
ORIGINAL_ROOT_PINS = {
    'hia-seed-assembly': {'bytes': 2253647, 'sha256': '671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c'},
    'hia-seed-projector': {'bytes': 418284, 'sha256': 'bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369'},
    'hia-seed-backend': {'bytes': 150975, 'sha256': 'd7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb'},
    'hia-seed-filter-pack': {'bytes': 14373, 'sha256': 'bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0'},
    'hia-cold-qualification-driver': {'bytes': 515477, 'sha256': 'a741e4a0bc27f7f5bd4820080913f80a999957e4fa51b49df1655c26977693de'},
    'hia-independent-subprocess': {'bytes': 155730, 'sha256': '85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b'},
    'hia-cold-process-owner': {'bytes': 169691, 'sha256': 'c1afe45376530e8a59b40164b85ee54a129d158fccf33fc45d0f7f91818d49c6'},
}
BOOTSTRAP_NAMES = (*ROOT_NAMES, 'hia-cold-build')
BOOT = 'examples/hia_bootstrap/'
DEVELOPMENT_PLANS = {
    BOOT + 'cold_build_plans/build-plan.json',
    BOOT + 'cold_source_bootstrap_plans/build-plan.json',
}

# This complete ordered catalog preserves the original 479882-node graph.
# Each mutation phase adds four pure framing nodes; the complete 504-node Core
# reference derives its two changed structure assertions from checked source.
# The original consumers and full graph mapping remain frozen in tests.
CURRENT_PHASE_CATALOG_PIN = {
    'bytes': 10674,
    'sha256': '87686e9a518a7eec49575526e030ba8065910a50f183cb28154b55b5a429a36b',
}
CURRENT_QUALIFICATION_NODES = 479890
CURRENT_NATIVE_METADATA_PIN = {
    'bytes': 139986,
    'sha256': 'e0f6769b8d3771dbaa1712e7d6b197b60edff74a95d1f4509d8725f672f4b2b9',
}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def reviewed_phase_catalog(entries):
    """Bind the complete reviewed graph, never an arbitrary same-sized catalog."""
    need(type(entries) is list and len(entries) == 60,
         'reviewed native sixty-phase catalog required')
    fields = {'family', 'id', 'kind', 'label', 'node_count', 'plan_sha256'}
    for row in entries:
        need(type(row) is dict and set(row) == fields
             and all(type(row[key]) is str for key in fields - {'node_count'})
             and type(row['node_count']) is int
             and 1 <= row['node_count'] <= CURRENT_QUALIFICATION_NODES,
             'reviewed native phase catalog field or type differs')
    raw = json.dumps(entries, sort_keys=True, separators=(',', ':'),
                     ensure_ascii=True, allow_nan=False).encode('utf-8')
    need(pin(raw) == CURRENT_PHASE_CATALOG_PIN,
         'complete reviewed native phase catalog bytes differ')
    return CURRENT_QUALIFICATION_NODES


def reviewed_preparation_metadata(raw):
    need(pin(raw) == CURRENT_NATIVE_METADATA_PIN,
         'complete reviewed native preparation metadata bytes differ')
    metadata = unique(raw)
    return reviewed_phase_catalog(metadata['native_cold_qualification']['phase_plan_catalog'])


def content_pin(row):
    need(type(row) is dict and type(row.get('bytes')) is int and row['bytes'] >= 0
         and type(row.get('sha256')) is str
         and re.fullmatch('[0-9a-f]{64}', row['sha256']) is not None,
         'invalid content pin')
    return {key: row[key] for key in ('bytes', 'sha256')}


def unique(raw):
    def pairs(values):
        result = {}
        for name, value in values:
            need(name not in result, 'duplicate JSON key: ' + name)
            result[name] = value
        return result
    def invalid(value):
        raise ValueError('non-JSON numeric token: ' + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)


def relative(name):
    return (type(name) is str and re.fullmatch('[A-Za-z0-9_./-]+', name) is not None
            and not name.startswith('/')
            and all(part not in ('', '.', '..', '.git', '__pycache__')
                    for part in name.split('/')))


def physical(path, directory=False):
    path = Path(path)
    need(path.is_absolute() and path.anchor == '/' and '..' not in path.parts,
         'path must be canonical and absolute: ' + str(path))
    for parent in path.parents:
        need(stat.S_ISDIR(parent.lstat().st_mode),
             'path has a non-directory or symlink ancestor: ' + str(parent))
    if directory:
        need(stat.S_ISDIR(path.lstat().st_mode), 'not a physical directory: ' + str(path))
    return path


def identity(value):
    return [getattr(value, key) for key in (
        'st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid',
        'st_size', 'st_mtime_ns', 'st_ctime_ns')]


class Capture:
    """Read complete bytes through an unchanged regular-file descriptor."""
    def __init__(self):
        self.rows = {}

    def _capture(self, path, expected, retain, maximum):
        path = physical(path)
        before = path.lstat()
        need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
             and before.st_uid == os.getuid(),
             'input is not an owned single regular file: ' + str(path))
        need(maximum is None or before.st_size <= maximum,
             'input exceeds its original extent: ' + str(path))
        descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
        digest, count, chunks = sha256(), 0, []
        with os.fdopen(descriptor, 'rb') as stream:
            opened = os.fstat(stream.fileno())
            while raw := stream.read(1048576):
                digest.update(raw)
                count += len(raw)
                if retain:
                    chunks.append(raw)
            after = os.fstat(stream.fileno())
        stamp = identity(before)
        need(stamp == identity(opened) == identity(after) == identity(path.lstat())
             and count == before.st_size, 'input changed during capture: ' + str(path))
        row = {'bytes': count, 'sha256': digest.hexdigest(), 'identity': stamp}
        if expected is not None:
            need(content_pin(row) == content_pin(expected), 'input pin differs: ' + str(path))
        if str(path) in self.rows:
            need(self.rows[str(path)] == row, 'previously captured input changed: ' + str(path))
        self.rows[str(path)] = row
        return b''.join(chunks) if retain else content_pin(row)

    def read(self, path, expected=None, maximum=67108864):
        return self._capture(path, expected, True, maximum)

    def hash(self, path, expected=None):
        # Journals are streamed in full; no new observer-side extent replaces
        # the original driver's actual evidence domain.
        return self._capture(path, expected, False, None)

    def verify(self):
        for path, row in tuple(self.rows.items()):
            self.hash(Path(path), row)


def git(source, *words):
    environment = {name: value for name, value in os.environ.items()
                   if not name.startswith(('GIT_', 'PYTHON'))}
    environment.update(GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0',
                       GIT_OPTIONAL_LOCKS='0', LC_ALL='C')
    child = subprocess.run(['/usr/bin/git', '--no-replace-objects', '-C', str(source), *words],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           env=environment, timeout=30)
    need(child.returncode == 0, 'Git observation refused: ' + child.stderr.decode(errors='replace'))
    return child.stdout


def git_identity(source):
    return {'head': git(source, 'rev-parse', 'HEAD').decode().strip(),
            'tree': git(source, 'rev-parse', 'HEAD^{tree}').decode().strip(),
            'tracked_status': git(source, 'status', '--porcelain=v1', '--untracked-files=no').decode()}


class Source:
    def __init__(self, root, head, capture):
        self.root, self.head, self.capture = root, head, capture
        self.tree, self.inputs = {}, {}
        for row in git(root, 'ls-tree', '-r', '-z', '--full-tree', head).split(b'\0'):
            if row:
                metadata, name = row.split(b'\t', 1)
                self.tree[name.decode()] = tuple(metadata.decode().split())

    def read(self, name, expected=None):
        need(relative(name), 'unsafe source member')
        raw = self.capture.read(self.root / name, expected)
        row = self.tree.get(name)
        need(row is not None and row[0] in ('100644', '100755') and row[1] == 'blob',
             'source input is not a committed regular file: ' + name)
        blob = sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        need(blob == row[2], 'source input differs from the exact Git object: ' + name)
        self.inputs[name] = {**pin(raw), 'git_blob': blob}
        return raw


def manifest(raw):
    need(len(raw) >= 32 and raw[:8] == b'HIASXM01', 'native manifest header differs')
    count, version, reserved = struct.unpack_from('<3Q', raw, 8)
    need(1 <= count <= 4096 and version == 1 and reserved == 0, 'native manifest domain differs')
    rows, cursor, previous = {}, 32, b''
    for unused in range(count):
        need(cursor + 48 <= len(raw), 'truncated native manifest record')
        length, size = struct.unpack_from('<2Q', raw, cursor)
        digest = raw[cursor + 16:cursor + 48]
        cursor += 48
        need(1 <= length <= 4095 and cursor + length <= len(raw)
             and size <= 67108864 and digest != bytes(32), 'native manifest record bound differs')
        name = raw[cursor:cursor + length]
        need(name > previous and relative(name.decode('ascii')), 'native manifest name/order differs')
        rows[name.decode('ascii')] = {'bytes': size, 'sha256': digest.hex()}
        previous, cursor = name, cursor + length
    need(cursor == len(raw), 'native manifest has trailing bytes')
    return rows


def native_image(raw, name):
    need(len(raw) >= 64 and raw[:7] == b'\x7fELF\x02\x01\x01'
         and struct.unpack_from('<H', raw, 18)[0] == 62,
         'not a complete Linux x86-64 ELF: ' + name)


def owned_receipt(raw):
    need(256 <= len(raw) <= 1048576 and raw[:8] == b'HIACOR01', 'owner receipt header differs')
    words = struct.unpack_from('<32Q', raw)
    need(words[16] <= 16384 and words[18] <= 4096
         and len(raw) == 256 + words[16] * 40 + words[18] * 48, 'owner receipt extent differs')
    need(words[6:8] == (180, 3000000000) and words[8] >= 2,
         'original 180-second work / 3-second cleanup budgets differ')
    need(words[1] == 0 and words[9] == 0 and words[11:14] == (1, 1, 1)
         and words[10] == words[14] == words[15] == words[17] == 0
         and words[21] == 0 and words[22] == 1 and words[24] == 0
         and words[25:32] == (4096, 16384, 65536, 1, 0, 0, 0),
         'original process-owner terminal custody differs')
    need(words[5] == words[4] + 180000000000
         and words[4] <= words[19] <= words[5]
         and words[20] == words[19] + 3000000000
         and words[19] <= words[23] <= words[20], 'original owner monotonic deadlines differ')
    return {'native_nested_ns': words[19] - words[4],
            'native_cleanup_ns': words[23] - words[19], 'receipt': pin(raw)}


def linked_report(capture, directory, filename, digest):
    raw = capture.read(directory / filename, maximum=16777216)
    need(pin(raw)['sha256'] == digest, 'explicit report pin differs: ' + str(directory / filename))
    value = unique(raw)
    need(type(value) is dict and value.get('passed') is True, 'original producer did not pass')
    return value, {'path': str(directory / filename), **pin(raw)}


def check_preseed(source, directory, seeds, capture):
    need(seeds.get('schema') == 'hepta.hia.current-independent-entry-tools.v1'
         and seeds.get('source') == str(source.root)
         and seeds.get('current_source_pins_preserved') is True
         and seeds.get('target_or_successor_compiler_used') is False
         and seeds.get('historical_qualification_reused') is False
         and seeds.get('whole_cold_qualified') is False
         and seeds.get('whole_native_delivery_qualified') is False,
         'preseed scope/source differs')
    driver = source.read('tools/hia_native_cold_preseed.py', seeds['driver'])
    need(seeds['driver']['path'] == str(source.root / 'tools/hia_native_cold_preseed.py'),
         'preseed observer path differs')
    for name, expected in seeds['sources'].items():
        source.read(name, expected)
    original = unique(capture.read(Path(seeds['initial_root_receipt']['path']),
                                   seeds['initial_root_receipt'], maximum=1048576))
    need(original.get('schema') == 'hepta.hia.native-cold-bootstrap-inputs.v1'
         and original.get('historical_qualification_reused') is False,
         'original seven-root receipt differs')
    for rows in (original['bootstrap'], seeds['historical_bootstrap_inputs']):
        need([row['name'] for row in rows] == list(ROOT_NAMES), 'original root order/domain differs')
        for row in rows:
            need(content_pin(row) == ORIGINAL_ROOT_PINS[row['name']], 'original trusted root changed')
            raw = capture.read(Path(row['path']), row)
            native_image(raw, row['name'])
    roots = {}
    need([row['name'] for row in seeds['initial_roots']] == list(ROOT_NAMES), 'current root domain differs')
    for row in seeds['initial_roots']:
        name = row['name']
        need(Path(row['path']) == directory / 'current-bootstrap' / name, 'current root path differs')
        raw = capture.read(Path(row['path']), row)
        native_image(raw, name)
        need(stat.S_IMODE(Path(row['path']).lstat().st_mode) == 0o500, 'current root mode differs')
        if name not in ('hia-cold-qualification-driver', 'hia-cold-process-owner'):
            need(pin(raw) == ORIGINAL_ROOT_PINS[name], 'an unchanged original root differs')
        roots[name] = raw
    products = {}
    for name, row in seeds['products'].items():
        need(relative(name) and Path(row['path']) == directory / 'products' / name,
             'preseed product path differs')
        products[name] = capture.read(Path(row['path']), row)
    calls = []
    need(type(seeds.get('invocations')) is list and 1 <= len(seeds['invocations']) <= 4096,
         'preseed invocation inventory differs')
    for index, row in enumerate(seeds['invocations']):
        label = row['label']
        need(type(label) is str and re.fullmatch('[A-Za-z0-9_-]+', label) is not None,
             'preseed invocation label differs')
        executable = physical(Path(row['executable']))
        need(executable.is_relative_to(directory), 'preseed invocation selected an external executable')
        capture.read(executable, row['executable_pin'])
        prefix = directory / 'calls' / ('%03d-' % index + label)
        stdin = capture.read(prefix.with_suffix('.stdin.bin'), row['input'])
        stdout = capture.read(prefix.with_suffix('.stdout.bin'), row['stdout'])
        stderr = capture.read(prefix.with_suffix('.stderr.bin'), row['stderr'])
        need(row['returncode'] == 0 and not stderr and stdout, 'preseed invocation was not successful')
        calls.append((row, stdin, stdout))
    derivations = seeds['current_root_derivations']
    need(set(derivations) == {'hia-cold-qualification-driver', 'hia-cold-process-owner'},
         'current root derivation domain differs')
    derivation = derivations['hia-cold-qualification-driver']
    need(derivation.get('source_path') == BOOT + 'cold_qualification_driver.hepta'
         and derivation.get('independent_complete_byte_comparison') is True
         and derivation.get('whole_cold_qualification_claimed') is False,
         'current driver was not independently source-derived')
    source.read(derivation['source_path'], derivation['source'])
    author = derivation['independent_reference_author']
    need(author['path'] == str(source.root / 'tools/generate_hia_cold_qualification_driver.py'),
         'independent driver author path differs')
    source.read('tools/generate_hia_cold_qualification_driver.py', author)
    policy = capture.read(directory / 'products/cold_qualification_driver-cold-bulk-word.flat', derivation['policy'])
    sha = products['tmp-cold-sha256-flat']
    need(pin(sha) == content_pin(derivation['sha256_flat']), 'driver SHA image differs')
    selected = [(row, stdin, stdout) for row, stdin, stdout in calls
                if row['label'] == 'current-qualification-driver']
    need(len(selected) == 1, 'current driver production invocation is missing or duplicated')
    row, stdin, stdout = selected[0]
    need(row['executable'] == derivation['native_packer']['path']
         and content_pin(row['executable_pin']) == content_pin(derivation['native_packer'])
         and row['arguments'] == []
         and stdin == b'HIAQDP01' + struct.pack('<2Q', len(policy), len(sha)) + policy + sha
         and stdout == roots['hia-cold-qualification-driver']
         and pin(stdout) == content_pin(derivation['product'])
         and stdout.endswith(policy + sha), 'actual derived driver call/bytes differ')
    check_owner_derivation(source, directory, seeds, roots, calls, capture)
    return roots, products, derivation, len(calls)


def check_owner_derivation(source, directory, seeds, roots, calls, capture):
    """Read every native owner input/result without executing any author/product."""
    name = 'hia-cold-process-owner'
    role, packer_role = 'cold_replay_owner', 'cold_replay_owner_packer'
    derivation = seeds['current_root_derivations'][name]
    need(set(derivation) == {
        'schema', 'authoring_inputs', 'preseed_predecessor', 'sources', 'policy',
        'native_profile', 'product', 'native_packer', 'reference_capsule',
        'invocation_labels', 'policy_source_generation_equal', 'unchanged_packer_source',
        'independent_complete_byte_comparison',
        'historical_complete_byte_comparison', 'native_stdout_selected',
        'helper_git_blob', 'helper_source_head',
        'whole_cold_qualification_claimed'}, 'owner derivation field domain differs')
    need(derivation['schema'] == 'hepta.hia.current-owner-root-derivation.v1'
         and derivation['native_profile'] == 'v1'
         and all(derivation[key] is True for key in (
             'policy_source_generation_equal', 'unchanged_packer_source',
             'independent_complete_byte_comparison',
             'historical_complete_byte_comparison', 'native_stdout_selected'))
         and derivation['whole_cold_qualification_claimed'] is False,
         'current owner lacks complete native/source/reference comparisons')
    need(derivation['preseed_predecessor'] == {
        'bytes': 13455, 'sha256': '542021d6abccaf5cdaaec7bbadaf765ec016dc8f1b0ebadd53dc24f8af84015c'},
        'original complete preseed predecessor differs')
    author_names = {'tools/hia_cold_owner_source_root.py',
                    'tools/generate_hia_cold_replay_owner.py',
                    'tools/hia_cold_replay_owner_syscalls.S'}
    need(set(derivation['authoring_inputs']) == author_names, 'owner author input domain differs')
    for member in sorted(author_names):
        row = derivation['authoring_inputs'][member]
        need(row['path'] == str(source.root / member), 'owner author input path differs')
        raw = source.read(member, row)
        if member == 'tools/hia_cold_owner_source_root.py':
            need(derivation['helper_source_head'] == source.head
                 and derivation['helper_git_blob'] == sha1(
                     b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest(),
                 'executed helper is not bound to the selected Git source')
        if member.endswith('.S'):
            need(pin(raw) == {'bytes': 2997,
                'sha256': 'fb9ee2f05627c6e5c59f51cc9c2f0c3bac8cbbad0764d0a46be8b07ff378a55e'},
                'unchanged original owner syscall source differs')
    source_names = {BOOT + item + '.hepta' for item in (role, packer_role)}
    need(set(derivation['sources']) == source_names, 'owner native source domain differs')
    source_bytes = {}
    for member in sorted(source_names):
        expected = derivation['sources'][member]
        need(seeds['sources'][member] == expected, 'owner source differs from preseed capture')
        source_bytes[member] = source.read(member, expected)
    need(pin(source_bytes[BOOT + packer_role + '.hepta']) == {
        'bytes': 18767, 'sha256': '38042b0e5789148bd36155d59e986d6a09c5a0821b80755639b968fcb84ab4fc'},
        'unchanged original native owner packer source differs')
    need([row['name'] for row in seeds['historical_bootstrap_inputs']] == list(ROOT_NAMES),
         'original owner construction root order or uniqueness differs')
    historical = {row['name']: row for row in seeds['historical_bootstrap_inputs']}
    need(set(historical) == set(ROOT_NAMES), 'original owner construction root domain differs')
    root_bytes = {}
    for root_name in ROOT_NAMES:
        row = historical[root_name]
        need(row['path'] == str(directory / 'bootstrap' / root_name)
             and content_pin(row) == ORIGINAL_ROOT_PINS[root_name],
             'owner derivation changed an original root/path')
        root_bytes[root_name] = capture.read(Path(row['path']), ORIGINAL_ROOT_PINS[root_name])
    expected_labels = [role + suffix for suffix in ('-core', '-project', '-flat-v1')]
    expected_labels += [packer_role + suffix for suffix in ('-core', '-project', '-flat-v1', '-v1-filter')]
    expected_labels += ['current-process-owner']
    owner_calls = [item for item in calls if item[0]['label'].startswith((role, 'current-process-owner'))]
    need(derivation['invocation_labels'] == expected_labels
         and [row['label'] for row, _, _ in owner_calls] == expected_labels,
         'complete ordered native owner call inventory differs')

    def observed(label, executable, executable_bytes, arguments, raw):
        matches = [item for item in owner_calls if item[0]['label'] == label]
        need(len(matches) == 1, 'native owner invocation is missing or duplicated: ' + label)
        row, stdin, stdout = matches[0]
        need(row['executable'] == str(executable)
             and content_pin(row['executable_pin']) == pin(executable_bytes)
             and row['arguments'] == arguments and stdin == raw
             and row['returncode'] == 0 and content_pin(row['input']) == pin(stdin)
             and content_pin(row['stdout']) == pin(stdout)
             and content_pin(row['stderr']) == pin(b''),
             'native owner invocation input/argv/executable differs: ' + label)
        need(capture.read(executable, pin(executable_bytes)) == executable_bytes,
             'native owner executable bytes differ: ' + label)
        return stdout

    def native_flat(member):
        original = source_bytes[BOOT + member + '.hepta']
        core = observed(member + '-core', directory / 'bootstrap/hia-seed-assembly',
                        root_bytes['hia-seed-assembly'], ['--agent-compact'], original)
        projected = observed(member + '-project', directory / 'bootstrap/hia-seed-projector',
                             root_bytes['hia-seed-projector'], [], b'[' + core + b',"f0",1]')
        flat = observed(member + '-flat-v1', directory / 'bootstrap/hia-seed-backend',
                        root_bytes['hia-seed-backend'], [], projected)
        need(capture.read(directory / 'products' / (member + '-v1.flat'), pin(flat)) == flat,
             'native owner policy publication differs')
        return flat

    policy = native_flat(role)
    packer_policy = native_flat(packer_role)
    packer = observed(packer_role + '-v1-filter', directory / 'bootstrap/hia-seed-filter-pack',
                      root_bytes['hia-seed-filter-pack'], [],
                      b'HIAFLT01' + struct.pack('<Q', len(packer_policy)) + packer_policy)
    packer_path = directory / 'products' / (packer_role + '-v1.tool')
    need(derivation['native_packer'] == {'path': str(packer_path), **pin(packer)}
         and pin(policy) == content_pin(derivation['policy']),
         'owner policy/packer derivation pins differ')
    product = observed('current-process-owner', packer_path, packer, [],
                       b'HIACOP01' + struct.pack('<Q', len(policy)) + policy)
    need(product == roots[name] and pin(product) == content_pin(derivation['product']),
         'current owner is not the complete native packer stdout')
    capsule = derivation['reference_capsule']
    capsule_path = directory / 'products/current-process-owner-capsule.bin'
    need(capsule == {'path': str(capsule_path), 'bytes': 734,
        'sha256': 'f989385ac1f8653d6e2039e1de7d2c45e015ca880a8559210f1b0507b6a3f070',
        'policy_hole': 426}, 'unchanged original capsule identity differs')
    prefix = capture.read(capsule_path, capsule)

    def reference(flat):
        need(0 < len(flat) and len(prefix) + len(flat) <= 1048576, 'owner image extent differs')
        raw = bytearray(prefix + flat)
        struct.pack_into('<Q', raw, 96, len(raw))
        struct.pack_into('<Q', raw, 104, len(raw))
        struct.pack_into('<I', raw, 426, len(prefix) - 426 - 4)
        return bytes(raw)

    need(reference(root_bytes[name][len(prefix):]) == root_bytes[name],
         'capsule does not reconstruct the complete historical owner')
    need(reference(policy) == product, 'independent complete native owner image comparison differs')


def check_preparation(source, directory, prep, products, capture):
    need(prep.get('schema') == 'hepta.hia.current-native-source-preparation.v1'
         and prep.get('source') == str(source.root)
         and prep.get('target_or_successor_compiler_used') is False
         and prep.get('whole_cold_qualified') is False
         and prep.get('whole_native_delivery_qualified') is False
         and prep.get('plan_regeneration_twice_exact') is True
         and prep.get('phase_count') == 60
         and type(prep.get('qualification_nodes')) is int
         and prep['qualification_nodes'] == CURRENT_QUALIFICATION_NODES,
         'original preparation scope or phase/node domain differs')
    base = prep['base_commit']
    need(type(base) is str and re.fullmatch('[0-9a-f]{40}', base) is not None,
         'preparation base identity differs')
    git(source.root, 'merge-base', '--is-ancestor', base, source.head)
    driver = source.read('tools/hia_native_cold_prepare.py')
    need(driver == git(source.root, 'show', base + ':tools/hia_native_cold_prepare.py'),
         'preparation observer changed since its actual run')
    after = unique(capture.read(directory / 'after-source-pins.json', maximum=1048576))
    raw = capture.read(directory / 'source-manifest.hiasxm', prep['source_manifest'], maximum=1048576)
    sources = manifest(raw)
    files = unique(capture.read(directory / 'source-manifest.json', maximum=1048576))
    need({name: row['sha256'] for name, row in sources.items()} == files
         and len(sources) == prep['source_count']
         and sum(row['bytes'] for row in sources.values()) == prep['source_bytes'],
         'prepared complete source inventory differs')
    need(set(after) == set(sources) | DEVELOPMENT_PLANS
         and not set(sources).intersection(DEVELOPMENT_PLANS),
         'development plan metadata changed the native source authority')
    for name, row in sources.items():
        need(content_pin(after[name]) == row, 'preparation after-source identity differs')
        source.read(name, row)
    for name in DEVELOPMENT_PLANS:
        capture.read(source.root / name, after[name])
    source.read('docs/HIA_NATIVE_SOURCE_AUTHORITY.json', prep['source_authority'])
    metadata_raw = source.read('docs/HIA_NATIVE_SELFHOST_METADATA.json', prep['metadata'])
    need(prep['qualification_nodes'] == reviewed_preparation_metadata(metadata_raw),
         'preparation node count differs from its complete reviewed catalog')
    contract = source.read('docs/HIA_SELFHOST_CORE_SUPPORT.json', prep['native_contract'])
    authority = source.read(BOOT + 'cold_build_sources.hiadat')
    need(authority[:8] == b'HIATBS01' and struct.unpack_from('<Q', authority, 16)[0] == len(sources),
         'current native authority count differs')
    for key, name in (('pre_recipe', 'cold_build_recipe.hiadat'),
                      ('post_recipe', 'cold_source_bootstrap_recipe.hiadat')):
        recipe = source.read(BOOT + name)
        row = prep[key]
        need(pin(authority) == {'bytes': row['authority_bytes'], 'sha256': row['authority_sha256']}
             and pin(recipe) == {'bytes': row['recipe_bytes'], 'sha256': row['recipe_sha256']}
             and row['sources'] == len(sources), 'preparation recipe/authority bytes differ')
    need(content_pin(prep['native_producer']) == pin(products['hia-source-contract']),
         'preparation did not use the fresh native contract producer')
    producer_calls = []
    for row in prep['calls']:
        label = row['label']
        need(type(label) is str and re.fullmatch('[A-Za-z0-9_-]+', label) is not None,
             'preparation call label differs')
        stdout = capture.read(directory / (label + '.stdout'), row['stdout'])
        capture.read(directory / (label + '.stderr'), row['stderr'])
        need(row['returncode'] == 0, 'preparation call failed')
        if label == 'native-contract-producer':
            producer_calls.append(row)
            need(stdout == contract and row['argv'] == [prep['native_producer']['path']],
                 'native contract producer output/argv differs')
            capture.read(directory / 'contract-producer-input.hiascg', row['input'])
    need(len(producer_calls) == 1, 'native contract producer receipt is missing or duplicated')
    return sources, raw, after, base


def check_construction(source, build, document, roots, products, sources,
                       source_raw, prep_row, seeds_row, capture):
    need(document.get('schema') == 'hepta.hia.public-native-production-construction.v1'
         and document.get('source') == str(source.root)
         and document.get('source_head') == source.head
         and document.get('whole_cold_qualified') is False
         and document.get('whole_native_delivery_qualified') is False
         and document.get('target_or_successor_compiler_used') is False
         and document.get('current_source_hashes_preserved') is True
         and document.get('no_python_or_host_compiler_descendant') is True
         and document.get('native_qualification_limit_seconds') == 180
         and document.get('native_cleanup_limit_seconds') == 3
         and not document.get('outer_observer_timeout', False),
         'fresh construction identity/scope/original budgets differ')
    need(document['preparation'] == prep_row and document['preseed'] == seeds_row,
         'construction selected different preparation/preseed receipts')
    need(document['driver']['path'] == str(source.root / 'tools/hia_native_cold_construct.py'),
         'construction observer path differs')
    source.read('tools/hia_native_cold_construct.py', document['driver'])
    need([row['name'] for row in document['bootstrap']] == list(ROOT_NAMES),
         'construction input root domain differs')
    for row in document['bootstrap']:
        name = row['name']
        need(Path(row['path']) == build / 'bootstrap' / name
             and capture.read(Path(row['path']), row) == roots[name],
             'construction did not consume the exact current roots')
    authority = source.read(BOOT + 'cold_build_sources.hiadat')
    entries = {}
    expected_entries = (
        ('hia-cold-build', 'tmp-build-entry-policy', 'tmp-build-entry-packer', 'cold_build_recipe.hiadat', b'HIAQBE01'),
        ('hia-source-bootstrap', 'tmp-source-bootstrap-entry-policy', 'tmp-source-bootstrap-entry-packer',
         'cold_source_bootstrap_recipe.hiadat', b'HIASBP01'),
    )
    need(set(document['packers']) == {row[0] for row in expected_entries}, 'entry packer domain differs')
    for name, policy_name, packer_name, recipe_name, magic in expected_entries:
        row = document['packers'][name]
        policy, sha, packer = products[policy_name], products['tmp-cold-sha256-flat'], products[packer_name]
        recipe = source.read(BOOT + recipe_name)
        bindings = [sha256(authority).digest(), sha256(recipe).digest(),
                    *(sha256(roots[root]).digest() for root in ROOT_NAMES)]
        packet = magic + struct.pack('<2Q', len(policy), len(sha)) + b''.join(bindings) + policy + sha
        need(row['bound_pins'] == [value.hex() for value in bindings]
             and content_pin(row['policy']) == pin(policy) and content_pin(row['sha']) == pin(sha)
             and content_pin(row['packer']) == pin(packer), 'entry packer input bindings differ')
        need(capture.read(build / (name + '.packet'), row['packet']) == packet
             and capture.read(build / packer_name, row['packer']) == packer
             and capture.read(build / (name + '.packer.stderr')) == b'',
             'entry packer original bytes/stderr differ')
        need(row['entry']['path'] == str(build / name), 'preseed-built entry path differs')
        entries[name] = capture.read(build / name, row['entry'])
        native_image(entries[name], name)
    toolchain = build / 'toolchain'
    need(document['argv'] == [str(build / 'hia-cold-build'), '--source', str(source.root),
                             '--bootstrap', str(build / 'bootstrap'), '--output', str(toolchain)],
         'actual native construction argv differs')
    stdout = capture.read(build / 'stdout.bin', document['stdout'])
    need(document['returncode'] == 0 and document['stdout_hex'] == stdout.hex()
         and capture.read(build / 'stderr.bin', document['stderr']) == b''
         and len(stdout) == 128 and stdout[:8] == b'HIATBOK1'
         and capture.read(toolchain / 'build.receipt') == stdout,
         'original native build completion receipt differs')
    plan = unique(capture.read(source.root / (BOOT + 'cold_build_plans/build-plan.json')))
    need(plan.get('schema') == 'hepta.hia.native-cold-toolchain-build.v1'
         and plan.get('target_compiler_required') is False
         and plan.get('bootstrap') == list(ROOT_NAMES)
         and len(plan['stages']) == 7 and plan['maximum_stage_imports'] <= 64,
         'original seven-stage development plan differs')
    installed = {row['path']: row for row in plan['publications'] if row['flags'] == 1}
    need(len(installed) == sum(row['flags'] == 1 for row in plan['publications']),
         'duplicate publication path in original build plan')
    header = struct.unpack_from('<7Q', stdout, 8)
    sm = capture.read(toolchain / 'source.manifest.hiasxm', document['source_manifest'], maximum=1048576)
    tm = capture.read(toolchain / 'toolchain.manifest.hiasxm', document['tool_manifest'], maximum=1048576)
    need(header == (1, 7, len(sources), len(installed), len(sm), len(tm), 0)
         and stdout[64:96] == sha256(sm).digest() and stdout[96:128] == sha256(tm).digest()
         and sm == source_raw and manifest(sm) == sources,
         'construction completion does not bind the complete prepared source/tool manifests')
    tools = manifest(tm)
    need(set(tools) == set(installed) and document['installed'] == tools
         and document['source_count'] == len(sources) and document['installed_count'] == len(tools),
         'construction installed tool domain differs')
    for name, expected in tools.items():
        need(relative(name), 'unsafe tool publication')
        capture.hash(toolchain / name, expected)
        need(stat.S_IMODE((toolchain / name).lstat().st_mode) == installed[name]['mode'],
             'native tool publication mode differs: ' + name)
    # Compare complete original and source-reconstructed bytes, including all
    # seven current roots and the two independently source-built entries.
    for name, expected in {**roots, **entries}.items():
        need(name in tools and capture.read(toolchain / name, tools[name]) == expected,
             'source reconstruction differs from the original complete product: ' + name)
    owner = owned_receipt(capture.read(toolchain / 'process-owner.receipt', document['owner_receipt'], maximum=1048576))
    need(owner['native_nested_ns'] == document['native_nested_ns']
         and owner['native_cleanup_ns'] == document['native_cleanup_ns'],
         'owner receipt timing differs from original construction report')
    stage_rows = []
    for index, stage in enumerate(plan['stages']):
        need(stage['id'] == index and len(stage['bindings']) <= 64, 'stage identity/import domain differs')
        raw_plan = source.read(stage['plan'], {'bytes': stage['plan_bytes'], 'sha256': stage['plan_sha256']})
        need(raw_plan[:8] == b'HIAQPL01' and struct.unpack_from('<Q', raw_plan, 8)[0] == stage['nodes'],
             'actual native stage plan node count differs')
        folder = toolchain / 'build-evidence' / ('s' + str(stage['id']))
        receipt = capture.read(folder / 'driver.receipt', maximum=64)
        journal = capture.hash(folder / 'evidence.hiaqj')
        need(len(receipt) == 64 and struct.unpack('<4Q', receipt[:32]) == (
             int.from_bytes(b'HIAQOK01', 'little'), stage['nodes'], stage['plan_bytes'], journal['bytes'])
             and receipt[32:] == bytes.fromhex(journal['sha256']),
             'actual stage driver receipt does not bind its complete journal')
        stage_rows.append({'id': stage['id'], 'name': stage['name'], 'nodes': stage['nodes'],
                           'plan_sha256': stage['plan_sha256'], 'receipt': pin(receipt), 'journal': journal})
    need(stage_rows == document['stages'] and sum(row['nodes'] for row in stage_rows) == document['total_nodes'],
         'construction report differs from the complete seven raw stage receipts')
    trace = capture.read(build / 'execution.trace', document['execution_trace'], maximum=67108864)
    lines = trace.decode().splitlines()
    execs = [line for line in lines if ' execve(' in line]
    need(len(execs) == document['execve'] == 1 and str(build / 'hia-cold-build') in execs[0]
         and trace.count(b'execveat(') == document['execveat']
         and all('execveat(' not in line or 'AT_EMPTY_PATH' in line or '<unfinished ...>' in line
                 for line in lines), 'actual traced construction executable domain differs')
    return {**roots, 'hia-cold-build': entries['hia-cold-build']}, owner, stage_rows, tools


def create(path, raw, mode):
    path = physical(path)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, mode)
    with os.fdopen(descriptor, 'wb') as stream:
        os.fchmod(stream.fileno(), mode)
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    need(path.read_bytes() == raw and path.lstat().st_nlink == 1
         and stat.S_IMODE(path.lstat().st_mode) == mode, 'published bytes/mode differ')


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'preseed', 'preparation', 'build', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('expected-head', 'expected-tree', 'preseed-sha256', 'preparation-sha256', 'build-sha256'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    need(sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.flags.optimize == 0,
         'run this observer with Python -I -B and assertions enabled')
    need(sys.platform == 'linux' and os.uname().machine == 'x86_64',
         'bootstrap export requires the original Linux x86-64 domain')
    for name in ('expected_head', 'expected_tree'):
        need(re.fullmatch('[0-9a-f]{40}', getattr(args, name)) is not None, 'exact source commit/tree required')
    for name in ('preseed_sha256', 'preparation_sha256', 'build_sha256'):
        need(re.fullmatch('[0-9a-f]{64}', getattr(args, name)) is not None, 'explicit original report pin required')
    source, preseed, preparation, build = (physical(getattr(args, name), True)
                                         for name in ('source', 'preseed', 'preparation', 'build'))
    output = physical(args.output)
    receipt_path = physical(output.with_name(output.name + '.export.json'))
    cache = physical(output.with_name(output.name + '.python-cache'))
    for path in (output, receipt_path, cache):
        need(not path.exists() and not path.is_symlink(), 'observer output already exists: ' + str(path))
        for root in (source, preseed, preparation, build):
            need(not path.is_relative_to(root) and not root.is_relative_to(path), 'output overlaps an input')
    need(Path(__file__).absolute().parent.parent == source, 'run this observer from the exact current source checkout')
    cache.mkdir(mode=0o700)
    need(not any(cache.iterdir()), 'new Python cache namespace is not empty')
    sys.pycache_prefix = str(cache)
    # No repository module is imported. Every source and original observer is
    # read as data and checked against its selected Git blob.
    capture = Capture()
    before = git_identity(source)
    need(before == {'head': args.expected_head, 'tree': args.expected_tree, 'tracked_status': ''},
         'source commit/tree/clean state differs')
    selected = Source(source, args.expected_head, capture)
    selected.read('tools/export_hia_native_cold_bootstrap.py')
    report = {'schema': 'hepta.hia.current-native-bootstrap-export-readback.v1',
              'passed': False, 'scope': 'complete original construction readback and eight-product export only',
              'source_before': before, 'source_after': None, 'started_monotonic_ns': time.monotonic_ns(),
              'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
              'historical_qualification_reused': False, 'native_executed_by_observer': False,
              'target_or_successor_compiler_used': False, 'bootstrap_root_count': 7,
              'bootstrap_publication_count_unchanged': 8, 'additional_trust_roots': 0,
              'historical_source_evidence_modified': False, 'source_inputs': selected.inputs,
              'capture': capture.rows}
    try:
        seeds, seeds_row = linked_report(capture, preseed, 'report.json', args.preseed_sha256)
        prep, prep_row = linked_report(capture, preparation, 'report.json', args.preparation_sha256)
        construction, build_row = linked_report(capture, build, 'qualification.json', args.build_sha256)
        roots, products, derivation, calls = check_preseed(selected, preseed, seeds, capture)
        sources, source_raw, after, preparation_base = check_preparation(selected, preparation, prep, products, capture)
        exported, owner, stages, tools = check_construction(
            selected, build, construction, roots, products, sources, source_raw, prep_row, seeds_row, capture)
        need(tuple(exported) == BOOTSTRAP_NAMES, 'exported bootstrap domain differs')
        capture.verify()
        need(git_identity(source) == before and not any(cache.iterdir()), 'source or isolated cache changed')
        output.mkdir(mode=0o700)
        (output / 'bin').mkdir(mode=0o700)
        for name in BOOTSTRAP_NAMES:
            create(output / 'bin' / name, exported[name], 0o500)
        publication = {
            'schema': 'hepta.hia.native-bootstrap-distribution.v1', 'target': 'linux-x86_64',
            'source': {'repository': 'TrillionniumFoundation/Hepta', 'commit': before['head'], 'tree': before['tree']},
            'source_manifest': pin(source_raw),
            'executables': {name: {'path': 'bin/' + name, **pin(exported[name])} for name in BOOTSTRAP_NAMES},
            'current_root_derivation': {'name': 'hia-cold-qualification-driver', **derivation},
            'current_owner_root_derivation': seeds['current_root_derivations']['hia-cold-process-owner'],
            'historical_initial_root_source': {'repository': 'TrillionniumFoundation/Hepta',
                'commit': '5622dafbcfa10ad0c6f99214994ee7dcf71523e0', 'tree': '3987d656b5baf0138abe2ad8500f798a72bd45f5'},
            'historical_initial_root_inputs': ORIGINAL_ROOT_PINS,
            'construction': {'scope': 'original_seven_stage_native_construction_only',
                'original_root_count': 7, 'bootstrap_executable_count': 8, 'additional_trust_roots': 0,
                'eighth_entry_source_rebuilt_equal': True, 'all_seven_current_roots_source_rebuilt_equal': True,
                'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
                'reports': {'construction': build_row, 'preparation': prep_row, 'preseed': seeds_row}},
        }
        manifest_raw = json_bytes(publication)
        create(output / 'manifest.json', manifest_raw, 0o400)
        for name in BOOTSTRAP_NAMES:
            need(capture.read(output / 'bin' / name, publication['executables'][name]) == exported[name],
                 'published bootstrap product byte readback differs')
        capture.read(output / 'manifest.json', pin(manifest_raw), maximum=1048576)
        need({path.name for path in output.iterdir()} == {'bin', 'manifest.json'}
             and {path.name for path in (output / 'bin').iterdir()} == set(BOOTSTRAP_NAMES),
             'bootstrap publication contains unexpected members')
        capture.verify()
        report['source_after'] = git_identity(source)
        need(report['source_after'] == before and not any(cache.iterdir()), 'terminal source/cache changed')
        report.update(passed=True, source_and_inputs_unchanged=True, preparation_base_commit=preparation_base,
                      original_preseed_invocations=calls, original_stage_count=len(stages),
                      original_stages=stages, source_count=len(sources), installed_tool_count=len(tools),
                      owner=owner, all_seven_current_roots_source_rebuilt_equal=True,
                      eighth_entry_source_rebuilt_equal=True, source_bootstrap_entry_source_rebuilt_equal=True,
                      original_reports={'preseed': seeds_row, 'preparation': prep_row, 'construction': build_row},
                      output=str(output), manifest={'path': str(output / 'manifest.json'), **pin(manifest_raw)},
                      executables=publication['executables'])
    except BaseException:
        report['error'] = traceback.format_exc()
        raise
    finally:
        report['elapsed_ns'] = time.monotonic_ns() - report['started_monotonic_ns']
        create(receipt_path, json_bytes(report), 0o400)
    print(json.dumps({'passed': True, 'output': str(output), 'manifest': report['manifest'],
                      'readback_report': {'path': str(receipt_path), **pin(receipt_path.read_bytes())},
                      'whole_cold_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
