"""Read complete actual cold artifacts as data, including every phase record.

This reader never imports or executes product code and makes no network or
subprocess call. All future run and artifact bindings remain None until reviewed.
Evidence custody and actual product qualification are separate result fields.
"""
from __future__ import annotations
import argparse
import ast
import base64
import binascii
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import time
import traceback
import zipfile
import zlib

SOURCE_HEAD = '0e39dbabec4b511d4a8a13148b266f203929b949'
SOURCE_TREE = '7cd49d61b219eb1deb62cf366d4f8b1026594dfb'
SOURCE_COUNT = 11495
SOURCE_BYTES = 728308734
RUNNER_HEAD = '331d23a55971ff71eab4a8bda6fe7d643d417f98'
RUNNER_TREE = '698af9c4625d246201cdcce81df6c69dff7fad61'
RUN_ID = 49937396625
JOB_ID = 153916325188
ARTIFACT_ID = 17064127861
ARTIFACT_PIN = {'bytes': 235264199, 'sha256': 'aa9e01d52c431451d3a5c8093011a4dffb4ce85efb4d1ea2c1ee95b605c7a2b0', 'git_blob': '7eba53568c0e06375dbeec6f99a7a1dd802563bd'}
ARTIFACT_MEMBERS = 2044
ARTIFACT_EXPANDED_BYTES = 982749311
PRIOR_RUN_ID = 49933541345
PRIOR_JOB_ID = 153903067012
PRIOR_RUNNER_HEAD = 'ece19e9b8f262cdaa073c4467d34fa764361b44e'
PRIOR_ARTIFACT_ID = 17063185181
PRIOR_ARTIFACT_PIN = {'bytes': 102202599, 'git_blob': '218e266064b2b1056352d2c76a0b0160583e7b03', 'sha256': '9f6c344535b16640c978d0251fd48258deaaa31e925c2e2f453689ec9a816ddf'}
PRIOR_READER_PIN = {'bytes': 6471, 'sha256': '93934ca7830db41bd5043b8804bfe4b00579d46914d461a1cb560d457d088b4b', 'git_blob': '4c59f7cab1fe800fddfb4823fb9ec7676b9bc305'}
PRIOR_MEMBERS = 2051
PRIOR_EXPANDED_BYTES = 457661426
PRIOR_SUPPLIER = '/home/runner/work/_temp/hia-current-emit64-construct-export-49933541345-1/evidence'
NATIVE_SOURCE_BYTES = 352558163
EXPECTED_NODES = 479890

BRANCH = 'audit/hia-current-emit64-full-cold-only-38b4-v1'
RUNNER_FILES = ('.github/workflows/hia-current-emit64-full-cold.yml',
                'INPUT_ARTIFACT.json', 'observe_native_cold_post.py')
CONTROL_LIMIT = 67108864
COLLECTION_VOLUME_LIMIT = 268435456
EXPECTED_PHASES = 60
EXPECTED_SOURCE_COUNT = 1920
FAMILIES = {'capacity', 'cfg', 'elf', 'chain', 'owned', 'bulk', 'loan', 'resource',
            'tail', 'select', 'effects', 'multi', 'keyword', 'signed',
            'scalar-casts', 'explicit-traps', 'cli', 'names', 'exports'}
SCHEDULER = {'phase_workers': 2, 'archive_workers': 1,
             'max_pending_archives': 2, 'max_unsealed_phases': 4}
LIMITS = {'original_native_qualification_seconds': 180,
    'original_native_cleanup_seconds': 3,
    'original_stage_observers': [{'label': 'full-cold', 'seconds': 360}],
    'original_release_timeout_seconds': 1800,
    'aggregate_external_observer_seconds': 660,
    'aggregate_basis': 'Unchanged full-cold stage observer 360 seconds plus the retained 300 seconds for ordinary Python readbacks; original native 180+3 unchanged.'}
FORMAT_SOURCE_PINS = {
    'tools/generate_hia_cold_qualification_driver.py': {
        'bytes': 52046, 'git_blob': 'cf18a3273724179b9a598d1077a92e1f466fcabf',
        'sha256': '9911b68616cf474077bafac7320b308bdea92eb4ac9895cb63e1a38c4c405b54'},
    'tools/generate_hia_cold_master_archive.py': {
        'bytes': 22757, 'git_blob': 'f1ec3c73087ec1d47b37794f3fdb785d6a8098a6',
        'sha256': 'ff08e868779d3506dbc126cc95318b9167c901f99d22cf7a2bcbfc392d99d69b'},
    'tools/generate_hia_cold_replay_owner.py': {
        'bytes': 28345, 'git_blob': '66381098f066c542fa45d2f014547269ca998a63',
        'sha256': 'cc5a678d05c20cbf4e835ca3209dc4774f8bbccfd2bce2157a822ddec89428b1'},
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


def parse_manifest(raw):
    require(raw[:8] == b'HIASXM01' and len(raw) >= 32, 'HIASXM header differs')
    count, version, reserved = struct.unpack_from('<3Q', raw, 8)
    require(version == 1 and reserved == 0 and count <= 20000, 'HIASXM extent differs')
    rows, offset = {}, 32
    for unused in range(count):
        require(len(raw) - offset >= 48, 'HIASXM entry header truncated')
        size, extent = struct.unpack_from('<2Q', raw, offset)
        require(0 < size <= 4096 and size <= len(raw) - offset - 48, 'HIASXM path extent differs')
        name = raw[offset + 48:offset + 48 + size].decode('ascii')
        require(name not in rows and not name.startswith('/')
                and all(part not in ('', '.', '..') for part in name.split('/')), 'unsafe HIASXM path')
        rows[name] = {'bytes': extent, 'sha256': raw[offset + 16:offset + 48].hex()}
        offset += 48 + size
    require(offset == len(raw) and list(rows) == sorted(rows), 'HIASXM complete ordering differs')
    return rows


def parse_plan(raw):
    require(raw[:8] == b'HIAQPL01' and len(raw) >= 32, 'HIAQPL header differs')
    count, first, second = struct.unpack_from('<3Q', raw, 8)
    require(first == second == 0 and count <= 1000000, 'HIAQPL reserved fields differ')
    rows, offset = [], 32
    for index in range(count):
        require(len(raw) - offset >= 32, 'HIAQPL node header truncated')
        operation, target, argc, size = struct.unpack_from('<4Q', raw, offset)
        require(1 <= operation <= 17 and target <= 4096 and argc <= 128 and size <= 1048576,
                'HIAQPL node bounds differ')
        end = offset + 32 + argc * 8 + size
        require(end <= len(raw), 'HIAQPL node input truncated')
        rows.append({'index': index, 'operation': operation, 'target': target, 'argc': argc,
            'payload_bytes': size, 'input': raw[offset + 32:end]})
        offset = end
    require(offset == len(raw), 'HIAQPL trailing bytes')
    return rows


def decode_journal_chunk(raw):
    require(33 <= len(raw) <= 65536 and raw[:8] in (b'HIAQAZ01', b'HIAQAZ02'), 'journal chunk header differs')
    size, extent, mode = struct.unpack_from('<3Q', raw, 8)
    require(1 <= size <= 65504 and extent == len(raw) - 32 and mode in (0, 1, 2),
            'journal chunk complete extent differs')
    if mode == 0:
        require(extent == size, 'literal journal chunk extent differs')
        return raw[32:]
    output, offset = bytearray(), 32
    if mode == 1:
        while offset < len(raw):
            require(len(raw) - offset >= 8, 'RLE token truncated')
            token = struct.unpack_from('<Q', raw, offset)[0]
            amount = token >> 1
            offset += 8
            require(amount > 0, 'zero RLE token')
            if token & 1:
                require(len(raw) - offset >= 8 and amount <= (size - len(output)) // 8,
                        'RLE word repetition extent differs')
                output.extend(raw[offset:offset + 8] * amount)
                offset += 8
            else:
                require(amount <= len(raw) - offset and amount <= size - len(output), 'RLE literal extent differs')
                output.extend(raw[offset:offset + amount])
                offset += amount
    else:
        require(raw[:8] == b'HIAQAZ02', 'LZ mode requires second journal format')
        while offset < len(raw):
            require(len(raw) - offset >= 3, 'LZ token truncated')
            token, amount = raw[offset], int.from_bytes(raw[offset + 1:offset + 3], 'little')
            offset += 3
            require(amount > 0 and amount <= size - len(output), 'LZ output extent differs')
            if token == 0:
                require(amount <= len(raw) - offset, 'LZ literal truncated')
                output.extend(raw[offset:offset + amount])
                offset += amount
            else:
                require(token == 1 and amount >= 8 and len(raw) - offset >= 2, 'LZ copy token differs')
                distance = int.from_bytes(raw[offset:offset + 2], 'little')
                offset += 2
                require(0 < distance <= len(output), 'LZ backward distance differs')
                period = bytes(output[-distance:])
                output.extend((period * ((amount + distance - 1) // distance))[:amount])
    require(offset == len(raw) and len(output) == size, 'complete journal chunk decoding differs')
    return bytes(output)


def chunk_fingerprint(raw):
    value, offset = 14695981039346656037, 0
    while len(raw) - offset >= 8:
        value = ((value ^ struct.unpack_from('<Q', raw, offset)[0]) * 1099511628211) & ((1 << 64) - 1)
        offset += 8
    for item in raw[offset:]:
        value = ((value ^ item) * 1099511628211) & ((1 << 64) - 1)
    return value


class CompleteJournal:
    def __init__(self, nodes):
        self.nodes = nodes
        self.header = bytearray()
        self.current = None
        self.records = []
        self.logical_bytes = 0

    def finish(self):
        current = self.current
        require(current['seen'] == current['input_bytes'] + current['result_bytes'], 'journal result truncated')
        row = {key: current[key] for key in ('index', 'operation', 'target', 'input_bytes', 'result_bytes', 'status')}
        row['result'] = {'bytes': current['result_bytes'], 'sha256': current['sha'].hexdigest(),
                         'git_blob': current['git'].hexdigest()}
        row['result_prefix'] = bytes(current['prefix']).hex()
        if current['operation'] == 5:
            prefix, suffix = bytes(current['prefix']), bytes(current['suffix'])
            require(len(prefix) >= 320 and prefix[:8] == b'HIAQRR01', 'native call result header differs')
            stdout, stderr, receipt, shared, mode, request, reserved = struct.unpack_from('<7Q', prefix, 8)
            require(reserved == 0 and mode in (0, 1) and request <= 65536
                    and 128 <= request <= len(suffix) and receipt >= 128
                    and 64 + stdout + stderr + receipt + shared + request == current['result_bytes'],
                    'native call result complete extent differs')
            request_raw = suffix[-request:]
            receipt_raw = prefix[64:64 + min(receipt, 256)]
            require((request_raw[:8], receipt_raw[:8]) == ((b'HIASUB01', b'HIASBR01') if mode == 0
                    else (b'HIACOW01', b'HIACOR01')), 'native call request/receipt mode differs')
            row['native_call'] = {'mode': mode, 'stdout_bytes': stdout, 'stderr_bytes': stderr,
                'receipt_bytes': receipt, 'shared_bytes': shared, 'request': pin(request_raw),
                'request_header': list(struct.unpack_from('<16Q', request_raw)),
                'receipt_header': list(struct.unpack_from('<16Q' if mode == 0 else '<32Q', receipt_raw)),
                'historical_complete_descendant_inventory_claimed': False}
        self.records.append(row)
        self.current = None

    def feed(self, raw):
        offset = 0
        self.logical_bytes += len(raw)
        while offset < len(raw):
            if self.current is None:
                size = min(64 - len(self.header), len(raw) - offset)
                self.header.extend(raw[offset:offset + size])
                offset += size
                if len(self.header) < 64:
                    continue
                require(self.header[:8] == b'HIAQJL01', 'logical journal record signature differs')
                index, operation, target, argc, payload, result, status = struct.unpack_from('<7Q', self.header, 8)
                require(index == len(self.records) and index < len(self.nodes) and status == 0,
                        'logical record index or native status differs')
                node = self.nodes[index]
                require((operation, target, argc, payload) == (node['operation'], node['target'], node['argc'], node['payload_bytes']),
                        'logical record does not match original complete plan node')
                require(result <= 1 << 30, 'logical result exceeds reader data envelope')
                self.current = {'index': index, 'operation': operation, 'target': target,
                    'input_bytes': argc * 8 + payload, 'result_bytes': result, 'status': status, 'seen': 0,
                    'sha': hashlib.sha256(), 'git': hashlib.sha1(b'blob ' + str(result).encode() + b'\0'),
                    'prefix': bytearray(), 'suffix': bytearray()}
                self.header.clear()
                if not self.current['input_bytes'] + result:
                    self.finish()
            else:
                current = self.current
                amount = min(current['input_bytes'] + current['result_bytes'] - current['seen'], len(raw) - offset)
                piece = raw[offset:offset + amount]
                first, last = current['seen'], current['seen'] + amount
                if first < current['input_bytes']:
                    extent = min(amount, current['input_bytes'] - first)
                    require(piece[:extent] == self.nodes[current['index']]['input'][first:first + extent],
                            'complete logical record input differs from fixed plan')
                if last > current['input_bytes']:
                    body = piece[max(0, current['input_bytes'] - first):]
                    current['sha'].update(body)
                    current['git'].update(body)
                    current['prefix'].extend(body[:max(0, 512 - len(current['prefix']))])
                    if current['operation'] == 5:
                        current['suffix'] = (current['suffix'] + body)[-65536:]
                current['seen'] = last
                offset += amount
                if last == current['input_bytes'] + current['result_bytes']:
                    self.finish()


def read_complete_journal(raw, nodes):
    replay = CompleteJournal(nodes)
    offset, chunks, backrefs = 0, 0, 0
    cache = [None] * 8192
    logical = hashlib.sha256()
    modes = {0: 0, 1: 0, 2: 0, 3: 0}
    while offset < len(raw):
        require(len(raw) - offset >= 32, 'physical journal chunk header truncated')
        size, payload, mode = struct.unpack_from('<3Q', raw, offset + 8)
        require(1 <= size <= 65504, 'physical chunk raw size differs')
        signature = raw[offset:offset + 8]
        if signature == b'HIAQAZ03':
            require(payload == 8 and mode == 3 and len(raw) - offset >= 40, 'journal backref extent differs')
            prior = struct.unpack_from('<Q', raw, offset + 32)[0]
            require(prior < offset and offset - prior >= 64 and raw[prior:prior + 8] in (b'HIAQAZ01', b'HIAQAZ02'),
                    'journal backref target differs')
            old_size, old_payload = struct.unpack_from('<2Q', raw, prior + 8)
            require(old_size == size and 32 <= old_payload <= 65504 and old_payload + 32 <= offset - prior,
                    'journal backref target complete extent differs')
            encoded = raw[prior:prior + old_payload + 32]
            fingerprint = chunk_fingerprint(encoded)
            require(cache[fingerprint & 8191] == (fingerprint, prior + 1, len(encoded)), 'journal backref cache identity differs')
            advance = 40
            backrefs += 1
        else:
            require(signature in (b'HIAQAZ01', b'HIAQAZ02') and 1 <= payload <= 65504
                    and payload + 32 <= len(raw) - offset, 'physical journal chunk extent differs')
            encoded = raw[offset:offset + payload + 32]
            if len(encoded) >= 64:
                fingerprint = chunk_fingerprint(encoded)
                cache[fingerprint & 8191] = (fingerprint, offset + 1, len(encoded))
            advance = len(encoded)
        decoded = decode_journal_chunk(encoded)
        require(len(decoded) == size, 'physical-to-logical journal chunk size differs')
        replay.feed(decoded)
        logical.update(decoded)
        modes[mode] += 1
        chunks += 1
        offset += advance
    require(offset == len(raw) and replay.current is None and not replay.header
            and len(replay.records) == len(nodes), 'complete journal records do not cover the full fixed plan')
    return {'journal': pin(raw), 'physical_bytes_consumed': offset, 'logical_bytes': replay.logical_bytes,
        'logical_sha256': logical.hexdigest(), 'chunks': chunks, 'backrefs': backrefs,
        'chunk_modes': modes, 'complete_records': len(replay.records), 'records': replay.records,
        'all_record_headers_and_full_inputs_match_complete_plan': True,
        'all_record_result_bytes_fully_hashed': True, 'all_record_native_statuses_zero': True,
        'historical_complete_descendant_inventory_claimed': False}


def safe_relative(name):
    require(type(name) is str and name and '\\' not in name and '\0' not in name
            and not name.startswith('/') and str(PurePosixPath(name)) == name
            and all(part not in ('', '.', '..') for part in name.split('/')),
            'unsafe relative data path')
    return name


def same_pin(actual, expected, label):
    require(all(actual[key] == expected[key] for key in ('bytes', 'sha256')), label + ' byte pin differs')
    if 'git_blob' in expected:
        require(actual['git_blob'] == expected['git_blob'], label + ' Git blob differs')


def physical_fields(values, expected):
    require(type(values) is list and len(values) == 8
            and all(type(value) is int and value >= 0 for value in values)
            and values[2] == expected['bytes'] and values[7] == 1
            and stat.S_ISREG(values[5])
            and stat.S_IMODE(values[5]) == expected['mode'], 'original physical fields differ')


class Reader:
    def __init__(self, output):
        require(output.is_absolute() and str(output) == os.path.abspath(output)
                and output.parent.is_dir() and not output.exists()
                and not any(p.is_symlink() for p in (output, *output.parents)), 'unsafe new data output')
        output.mkdir(mode=0o700)
        self.output, self.current, self.archives = output, {}, []

    def read(self, path, *, keep=True, limit=CONTROL_LIMIT, postflight=False):
        path = Path(path).absolute()
        require(str(path) == os.path.abspath(path)
                and not any(p.is_symlink() for p in (path, *path.parents)), 'unsafe current input path')
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
        try:
            before = os.fstat(fd)
            require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                    and (limit is None or before.st_size <= limit), 'current input type or bound differs')
            sha, blob = hashlib.sha256(), hashlib.sha1(b'blob ' + str(before.st_size).encode() + b'\0')
            chunks, size = [], 0
            while True:
                part = os.read(fd, 1048576)
                if not part:
                    break
                size += len(part)
                require(size <= before.st_size, 'current input grew while reading')
                sha.update(part)
                blob.update(part)
                if keep:
                    chunks.append(part)
            require(size == before.st_size and stamp(before) == stamp(os.fstat(fd)) == stamp(path.lstat()),
                    'current input changed during complete read')
        finally:
            os.close(fd)
        value = {'pin': {'bytes': size, 'sha256': sha.hexdigest(), 'git_blob': blob.hexdigest()},
                 'physical': stamp(before)}
        if str(path) in self.current:
            require(self.current[str(path)] == value, 'current input differs from initial complete read')
        else:
            require(not postflight, 'postflight introduced a new input')
            self.current[str(path)] = value
        return b''.join(chunks) if keep else value['pin']

    def write(self, name, value):
        safe_relative(name)
        raw = canonical(value)
        path = self.output / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        require(not any(p.is_symlink() for p in (path, *path.parents)), 'unsafe data output path')
        with path.open('xb') as stream:
            stream.write(raw)
        require(path.read_bytes() == raw, 'complete data output readback differs')
        return pin(raw)


class Archive:
    """Stream every member once; retain pins, never the expanded whole archive."""
    def __init__(self, reader, path, expected, members, expanded, label):
        self.reader, self.path, self.label = reader, path.absolute(), label
        self.pin = reader.read(path, keep=False, limit=expected['bytes'])
        same_pin(self.pin, expected, label + ' whole ZIP')
        fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
        self.stream = os.fdopen(fd, 'rb')
        self.identity = stamp(os.fstat(self.stream.fileno()))
        self.zip = None
        reader.archives.append(self)
        require(self.identity == reader.current[str(self.path)]['physical'], 'ZIP reopening changed identity')
        self.zip = zipfile.ZipFile(self.stream)
        infos = self.zip.infolist()
        names = {item.filename for item in infos}
        require(len(infos) == len(names) == members and 0 < members <= 20000,
                label + ' complete ZIP member domain differs')
        require(sum(item.file_size for item in infos) == expanded,
                label + ' complete ZIP expanded extent differs')
        self.rows, self.infos = {}, {item.filename: item for item in infos}
        for item in infos:
            name = safe_relative(item.filename)
            mode = item.external_attr >> 16
            require(item.orig_filename == name and not item.is_dir() and not item.flag_bits & 1
                    and item.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                    and stat.S_ISREG(mode) and stat.S_IMODE(mode) in (0o400, 0o500, 0o600, 0o644, 0o755),
                    label + ' nonregular, encrypted or unsupported ZIP member')
            require(not any('/'.join(name.split('/')[:i]) in names for i in range(1, len(name.split('/')))),
                    label + ' ZIP file/directory collision')
            bound = CONTROL_LIMIT if name.startswith(('export/run/source/', 'chain/cold/source/')) else COLLECTION_VOLUME_LIMIT
            require(0 <= item.file_size <= bound, label + ' original member exceeds its data envelope')
            value = self._read_member(item, keep=False)
            self.rows[name] = {'path': name, **value, 'mode': stat.S_IMODE(mode),
                'archive_mode': mode, 'compressed_bytes': item.compress_size, 'crc32': item.CRC}
        self.check_identity()

    def check_identity(self):
        require(self.identity == stamp(os.fstat(self.stream.fileno())) == stamp(self.path.lstat()),
                self.label + ' ZIP changed during member reads')

    def _read_member(self, item, *, keep):
        sha, blob = hashlib.sha256(), hashlib.sha1(b'blob ' + str(item.file_size).encode() + b'\0')
        size, crc, chunks = 0, 0, []
        with self.zip.open(item) as source:
            while True:
                part = source.read(1048576)
                if not part:
                    break
                size += len(part)
                require(size <= item.file_size, 'ZIP member grew beyond complete declared extent')
                sha.update(part)
                blob.update(part)
                crc = binascii.crc32(part, crc)
                if keep:
                    chunks.append(part)
        require(size == item.file_size and crc & 0xffffffff == item.CRC, 'complete ZIP member length/CRC differs')
        value = {'bytes': size, 'sha256': sha.hexdigest(), 'git_blob': blob.hexdigest()}
        return (b''.join(chunks), value) if keep else value

    def body(self, name, limit=CONTROL_LIMIT):
        safe_relative(name)
        require(name in self.rows and self.rows[name]['bytes'] <= limit, 'required original member missing or too large: ' + name)
        raw, value = self._read_member(self.infos[name], keep=True)
        same_pin(value, self.rows[name], 'complete repeated ZIP body')
        self.check_identity()
        return raw

    def json(self, name):
        return document(self.body(name))

    def close(self):
        try:
            if self.zip is not None:
                self.zip.close()
        finally:
            self.stream.close()


def source_snapshots(reader, archive, outer, public_rows, prefix):
    maps, physical = [], []
    for label in ('BEFORE', 'AFTER'):
        field = outer['source_' + label.lower()]
        raw = unpack_gzip(archive.body('observation/SOURCE_' + label + '.json.gz'))
        check(raw, field, 'complete original source snapshot')
        rows = document(raw)
        require(field['files'] == len(rows) == SOURCE_COUNT and field['source_bytes'] == SOURCE_BYTES
                and field['errors'] == field['unknown'] == [], 'complete original source domain differs')
        require([row['path'] for row in rows] == sorted({row['path'] for row in rows}), 'source snapshot ordering differs')
        plain = []
        for row in rows:
            require(set(row) == {'path', 'mode', 'git_blob', 'bytes', 'sha256', 'expected_git_blob', 'actual_mode', 'matches_git'}
                    and row['matches_git'] is True and row['git_blob'] == row['expected_git_blob']
                    and row['mode'] in ('100644', '100755')
                    and row['actual_mode'] == int(row['mode'], 8) & 0o777,
                    'original source bytes or executable mode differs')
            plain.append({key: row[key] for key in ('path', 'mode', 'git_blob', 'bytes', 'sha256')})
        require(sum(row['bytes'] for row in rows) == SOURCE_BYTES and merkle(plain)[''] == SOURCE_TREE
                and public_rows == {row['path']: {key: row[key] for key in ('path', 'mode', 'git_blob', 'bytes')}
                                    for row in rows}, 'whole source Merkle or public leaves differ')
        fields = field['physical_source']
        packed = archive.body('observation/SOURCE_' + label + '_PHYSICAL.json.gz')
        check(packed, fields['compressed'], 'complete compressed original physical map')
        raw_physical = unpack_gzip(packed)
        check(raw_physical, fields, 'complete original physical map')
        current = document(raw_physical)
        require(fields['fields'] == ['dev', 'ino', 'bytes', 'mtime_ns', 'ctime_ns', 'mode', 'uid', 'nlink']
                and fields['files'] == len(current) == SOURCE_COUNT and set(current) == set(public_rows),
                'whole original physical inventory differs')
        for row in rows:
            physical_fields(current[row['path']], {'bytes': row['bytes'], 'mode': row['actual_mode']})
        maps.append(rows)
        physical.append(current)
    require(maps[0] == maps[1] and physical[0] == physical[1], 'original source bytes or physical identity changed')
    require(outer['changed_sources'] == [] and outer['source_modified'] is False
            and outer['state_before'] == outer['state_after'] and outer['state_before']['head'] == SOURCE_HEAD
            and outer['state_before']['tree'] == SOURCE_TREE and outer['state_before']['status'] == '',
            'original complete Git state differs')
    index = b''.join(row['mode'].encode() + b' ' + row['git_blob'].encode() + b' 0\t'
                     + row['path'].encode() + b'\0' for row in maps[0])
    check(index, outer['state_before']['index'], 'reconstructed original full index')
    reader.write(prefix + '_SOURCE_MAP.json', maps[0])
    return {row['path']: row for row in maps[0]}, physical[0]


def decode_owner(raw):
    require(len(raw) >= 256 and raw[:8] == b'HIACOR01', 'native process owner header differs')
    words = struct.unpack_from('<32Q', raw)
    require(words[16] <= 16384 and words[18] <= 16384
            and len(raw) == 256 + words[18] * 48 + words[16] * 40
            and words[25:] == (4096, 16384, 65536, 1, 0, 0, 0), 'complete owner record extent or format differs')
    names = ('magic', 'status', 'owner_pid', 'request_parent_pid', 'started_ns', 'deadline_ns',
        'timeout_seconds', 'cleanup_budget_ns', 'leader_pid', 'leader_returncode_raw', 'deadline_expired',
        'leader_terminal_notice', 'final_empty_scan', 'kernel_echild', 'internal_error_phase', 'external_signal',
        'event_count', 'event_overflow', 'identity_count', 'cleanup_started_ns', 'cleanup_deadline_ns',
        'cleanup_expired', 'leader_reaped', 'report_time_ns', 'final_owned_count', 'max_owned_scan',
        'max_identities_and_events', 'max_proc_stat_bytes', 'format_version', 'reserved29', 'reserved30', 'reserved31')
    header = dict(zip(names, words))
    header['magic'] = 'HIACOR01'
    header['leader_returncode'] = words[9] - (1 << 64) if words[9] >= 1 << 63 else words[9]
    identities, events = [], []
    for index in range(words[18]):
        row = struct.unpack_from('<6Q', raw, 256 + 48 * index)
        identities.append(dict(zip(('pid', 'starttime_ticks', 'pgrp', 'session', 'parent_pid_at_capture', 'flags'), row)))
    require(len({(row['pid'], row['starttime_ticks']) for row in identities}) == len(identities)
            and all(row['parent_pid_at_capture'] == words[2] for row in identities), 'owner identity record binding differs')
    for index in range(words[16]):
        row = struct.unpack_from('<5Q', raw, 256 + 48 * words[18] + 40 * index)
        require(words[4] <= row[1] <= words[23], 'owner event time outside original observation')
        value = dict(zip(('kind', 'monotonic_ns', 'pid', 'a', 'b_raw'), row))
        if row[0] == 5:
            value['wait_returncode'] = row[4] - (1 << 64) if row[4] >= 1 << 63 else row[4]
        events.append(value)
    require(words[6:8] == (180, 3000000000) and words[5] == words[4] + 180000000000
            and words[20] == words[19] + 3000000000 and words[4] <= words[19] <= words[23],
            'original native 180+3 owner boundary differs')
    success = (words[1] == words[9] == 0 and words[8] >= 2 and words[11:14] == (1, 1, 1)
        and words[10] == words[14] == words[15] == words[17] == words[21] == words[24] == 0
        and words[22] == 1 and words[19] <= words[5] and words[23] <= words[20])
    return {'receipt': pin(raw), 'header': header, 'header_words_raw': list(words),
        'identities': identities, 'events': events, 'native_workload_ns': words[19] - words[4],
        'native_cleanup_ns': words[23] - words[19], 'owner_success': success,
        'historical_complete_descendant_inventory_claimed': False}


def read_exact(stream, amount):
    raw = stream.read(amount)
    require(len(raw) == amount, 'phase archive body truncated')
    return raw


def phase_archive(archive, phase, plan_raw, nodes):
    name = 'chain/cold/qualification/' + phase + '.hiaqar'
    prefix = 'chain/cold/qualification/' + phase + '/'
    require(name in archive.rows, 'complete stopped phase archive missing')
    rows, names = [], []
    with archive.zip.open(archive.infos[name]) as stream:
        header = read_exact(stream, 64)
        require(header[:8] == b'HIAQAR01', 'native phase archive signature differs')
        count, node_count, plan_bytes = struct.unpack_from('<3Q', header, 8)
        require(0 < count <= 4096 and node_count == len(nodes) and plan_bytes == len(plan_raw)
                and header[32:] == hashlib.sha256(plan_raw).digest(), 'whole phase archive plan binding differs')
        for unused in range(count):
            raw = read_exact(stream, 176)
            length, size = struct.unpack_from('<2Q', raw)
            require(0 < length <= 127 and size <= COLLECTION_VOLUME_LIMIT, 'phase member extent differs')
            item = raw[48:48 + length].decode('ascii')
            require(re.fullmatch(r'[A-Za-z0-9_-][A-Za-z0-9_.-]{0,126}', item)
                    and raw[48 + length:] == bytes(128 - length), 'phase member name or padding differs')
            names.append(item)
            sha, blob = hashlib.sha256(), hashlib.sha1(b'blob ' + str(size).encode() + b'\0')
            remaining = size
            while remaining:
                part = read_exact(stream, min(1048576, remaining))
                sha.update(part)
                blob.update(part)
                remaining -= len(part)
            value = {'bytes': size, 'sha256': sha.hexdigest(), 'git_blob': blob.hexdigest()}
            require(value['sha256'] == raw[16:48].hex() and prefix + item in archive.rows,
                    'whole phase member SHA or retained original differs')
            same_pin(value, archive.rows[prefix + item], 'complete stopped phase member')
            rows.append({'path': item, **value})
        require(stream.read(1) == b'', 'phase archive trailing bytes')
    require(names == sorted(set(names)) and 'evidence.hiaqj' in names
            and {name[len(prefix):] for name in archive.rows if name.startswith(prefix)} == set(names),
            'complete sealed phase directory domain differs')
    archive.check_identity()
    return {'archive': {key: archive.rows[name][key] for key in ('bytes', 'sha256', 'git_blob')},
        'members': rows, 'complete_member_bytes': sum(row['bytes'] for row in rows),
        'all_members_match_retained_complete_originals': True, 'plan': pin(plan_raw)}

def public_runner(reader, data, current):
    rows, trees = read_public(data, RUNNER_HEAD, RUNNER_TREE)
    require(tuple(sorted(rows)) == RUNNER_FILES, 'complete three-file cold runner domain differs')
    bodies = {}
    for item in data['files']:
        name = item['path']
        require(name in rows and name not in bodies and item['result']['isError'] is False,
                'public runner body identity differs')
        raw = base64.b64decode(''.join(item['result']['structuredContent']['content'].split()), validate=True)
        require(pin(raw)['git_blob'] == rows[name]['git_blob'] and len(raw) == rows[name]['bytes'],
                'complete public runner body pin differs')
        bodies[name] = raw
    require(set(bodies) == set(rows), 'incomplete public runner body domain')
    observer = current.body('observation/DRIVER.py')
    require(observer == bodies['observe_native_cold_post.py'], 'actual whole observer differs from public frozen runner')
    expected = {'HEAD': SOURCE_HEAD, 'TREE': SOURCE_TREE, 'COUNT': SOURCE_COUNT, 'SOURCE_BYTES': SOURCE_BYTES,
        'ORIGINAL_RUN': PRIOR_RUN_ID, 'ORIGINAL_JOB': PRIOR_JOB_ID, 'ORIGINAL_RUNNER': PRIOR_RUNNER_HEAD,
        'ARTIFACT_ID': PRIOR_ARTIFACT_ID, 'ARTIFACT_PIN': PRIOR_ARTIFACT_PIN,
        'ARCHIVE_MEMBERS': PRIOR_MEMBERS, 'ARCHIVE_BYTES': PRIOR_EXPANDED_BYTES,
        'EXPECTED_PHASES': EXPECTED_PHASES, 'EXPECTED_NODES': EXPECTED_NODES,
        'NATIVE_SOURCE_BYTES': NATIVE_SOURCE_BYTES, 'AGGREGATE_OBSERVER_SECONDS': 660,
        'STAGES': (('full-cold', 360),)}
    for name, value in expected.items():
        require(assignment(observer, name) == value, 'actual cold observer fixed binding differs: ' + name)
    workflow = bodies[RUNNER_FILES[0]].decode('utf-8')
    require('ref: ' + SOURCE_HEAD in workflow and BRANCH in workflow
            and 'timeout-minutes: 100' in workflow and 'timeout-minutes: 120' in workflow,
            'original cold workflow source or qualification envelope differs')
    reader.write('PUBLIC_RUNNER_PINS.json', {name: pin(raw) for name, raw in bodies.items()})
    return bodies, observer, trees


def official_metadata(value, archive):
    run, jobs, artifacts = value['run'], value['jobs']['jobs'], value['artifacts']['artifacts']
    branch = value['branch_runs']
    require(branch['total_count'] == len(branch['workflow_runs']) == 1
            and branch['workflow_runs'][0]['id'] == RUN_ID, 'unique actual cold run differs')
    require(run['id'] == RUN_ID and run['head_sha'] == RUNNER_HEAD and run['run_attempt'] == 1
            and run['event'] == 'push' and run['head_branch'] == BRANCH
            and run['status'] == 'completed' and run['conclusion'] in ('success', 'failure', 'cancelled', 'timed_out'),
            'actual original cold run identity or terminal state differs')
    require(len(jobs) == len(artifacts) == 1 and jobs[0]['id'] == JOB_ID and jobs[0]['run_id'] == RUN_ID
            and jobs[0]['status'] == 'completed', 'actual original cold job differs')
    item = artifacts[0]
    require(item['id'] == ARTIFACT_ID and item['workflow_run']['id'] == RUN_ID
            and item['workflow_run']['head_sha'] == RUNNER_HEAD and item['expired'] is False
            and item['size_in_bytes'] == archive.pin['bytes']
            and item['digest'] == 'sha256:' + archive.pin['sha256'], 'actual original cold artifact differs')
    return run, jobs[0], item


def prior_custody(reader, current, prior, before, physical, outer, public, runner_bodies, observer, receipt):
    require(receipt['status'] == 'PASS' and receipt['current_input_postflight_equal'] is True
            and receipt['source_head'] == SOURCE_HEAD and receipt['source_tree'] == SOURCE_TREE
            and receipt['unique_run'] == PRIOR_RUN_ID and receipt['original_job'] == PRIOR_JOB_ID
            and receipt['original_artifact'] == PRIOR_ARTIFACT_ID
            and receipt['construction_export_qualified'] is True
            and receipt['whole_cold_qualified'] is receipt['whole_native_delivery_qualified'] is False
            and receipt['complete_logical_nodes'] == 5049 and receipt['construction_stages'] == 7,
            'externally pinned complete original construction reader differs')
    same_pin(receipt['archive'], prior.pin, 'prior actual complete reader archive')
    require(receipt['archive_members'] == PRIOR_MEMBERS and receipt['archive_expanded_bytes'] == PRIOR_EXPANDED_BYTES,
            'prior full reader member domain differs')
    manifest_raw = current.body('inputs/ORIGINAL_MEMBER_MANIFEST.json')
    require(manifest_raw == runner_bodies['INPUT_ARTIFACT.json'], 'fixed original manifest copied bytes differ')
    check(manifest_raw, assignment(observer, 'MANIFEST_PIN'), 'observer original member manifest binding')
    manifest = document(manifest_raw)
    require(canonical(manifest) == manifest_raw and set(manifest) == {'schema', 'run_id', 'job_id', 'run_attempt',
        'runner_head', 'source_head', 'source_tree', 'original_supplier_path', 'archive', 'members'},
        'complete original member manifest schema differs')
    require(manifest['schema'] == 'hepta.audit.construct-export-original-member-inventory.v1'
            and manifest['run_id'] == PRIOR_RUN_ID and manifest['job_id'] == PRIOR_JOB_ID
            and manifest['run_attempt'] == 1 and manifest['runner_head'] == PRIOR_RUNNER_HEAD
            and manifest['source_head'] == SOURCE_HEAD and manifest['source_tree'] == SOURCE_TREE
            and manifest['original_supplier_path'] == PRIOR_SUPPLIER and manifest['archive'] == PRIOR_ARTIFACT_PIN,
            'original same-source construction manifest identity differs')
    require(len(manifest['members']) == len(prior.rows)
            and {row['path']: row for row in manifest['members']} == prior.rows,
            'every complete prior ZIP member differs from fixed original inventory')
    original_run = current.json('inputs/ORIGINAL_ACTIONS_RUN.json')
    original_artifact = current.json('inputs/ORIGINAL_ACTIONS_ARTIFACT.json')
    require(original_run['id'] == PRIOR_RUN_ID and original_run['run_attempt'] == 1
            and original_run['head_sha'] == PRIOR_RUNNER_HEAD and original_run['status'] == 'completed'
            and original_run['conclusion'] == 'success'
            and original_artifact['id'] == PRIOR_ARTIFACT_ID and original_artifact['workflow_run']['id'] == PRIOR_RUN_ID
            and original_artifact['size_in_bytes'] == prior.pin['bytes']
            and original_artifact['digest'] == 'sha256:' + prior.pin['sha256']
            and original_artifact['expired'] is False, 'captured original construction official metadata differs')
    original = prior.json('observation/RESULT.json')
    require(original['status'] == 'PASS' and original['source_head'] == SOURCE_HEAD and original['source_tree'] == SOURCE_TREE
            and original['source'] == outer['source'] and original['postflight_errors'] == []
            and original['captured_inputs_before'] == original['captured_inputs_after']
            and original['all_captured_inputs_attempted'] is True, 'complete original construction result differs')
    original_maps, unused_original_physical = source_snapshots(reader, prior, original, public, 'PRIOR_CONSTRUCTION')
    require(original_maps == before, 'new checkout differs from complete original construction source')
    pins = assignment(observer, 'ORIGINAL_PINS')
    require(type(pins) is dict and set(pins) == {'observation/RESULT.json', 'build/qualification.json',
            'export/qualification.json', 'inputs/preparation/report.json'}, 'fixed original report domain differs')
    for name, expected in pins.items():
        raw = prior.body(name)
        check(raw, expected, 'complete original report pin')
        require(current.body('inputs/ORIGINAL_' + name.replace('/', '_')) == raw,
                'copied original report was changed')
    restoration_raw = current.body('observation/RESTORATION.json')
    check(restoration_raw, outer['restoration'], 'complete restoration receipt')
    restoration = document(restoration_raw)
    require(restoration['schema'] == 'hepta.audit.original-artifact-physical-restoration.v1'
            and restoration['artifact'] == PRIOR_ARTIFACT_PIN and restoration['original_run_id'] == PRIOR_RUN_ID
            and restoration['root'] == PRIOR_SUPPLIER and restoration['bytes'] == PRIOR_EXPANDED_BYTES
            and restoration['original_report_bytes_changed'] is False
            and restoration['original_locations_preserved'] is True
            and restoration['old_physical_identity_reused'] is False
            and restoration['explicit_new_physical_identity'] is True
            and restoration['source_reexecuted'] is restoration['native_executed'] is False,
            'new explicit restoration physical custody differs')
    restored = {row['path']: row for row in restoration['files']}
    require(len(restoration['files']) == len(restored) == PRIOR_MEMBERS and set(restored) == set(prior.rows),
            'complete restored file domain differs')
    captures = outer['captured_inputs_before']
    require(captures == outer['captured_inputs_after'] and outer['all_captured_inputs_attempted'] is True,
            'complete captured original input custody changed')
    for name, row in restored.items():
        same_pin(row, prior.rows[name], 'whole restored original body')
        physical_fields(row['physical_stamp'], row)
        require(row['mode'] == prior.rows[name]['mode']
                and captures[PRIOR_SUPPLIER + '/' + name] == {key: value for key, value in row.items() if key != 'path'},
                'restored original mode or capture identity differs')
    directories = restoration['directories']
    require(directories == outer['restored_directories_after']
            and outer['restoration_complete'] is True
            and outer['restored_all_members_and_directories_unchanged'] is True,
            'complete restored directory inventory changed')
    wanted_dirs = {PRIOR_SUPPLIER}
    for name in restored:
        parts = name.split('/')
        wanted_dirs.update(PRIOR_SUPPLIER + '/' + '/'.join(parts[:index]) for index in range(1, len(parts)))
    require(len(directories) == len(wanted_dirs) and {row['path'] for row in directories} == wanted_dirs,
            'complete restored directory domain differs')
    for row in directories:
        values = row['physical_stamp']
        require(type(values) is list and len(values) == 8 and all(type(x) is int and x >= 0 for x in values)
                and stat.S_ISDIR(values[5]) and stat.S_IMODE(values[5]) == 0o700,
                'restored directory original physical fields differ')
    evidence_path = outer['restoration']['path']
    suffix = '/observation/RESTORATION.json'
    require(evidence_path.endswith(suffix), 'original cold evidence root missing')
    evidence_root = evidence_path[:-len(suffix)]
    require(PurePosixPath(evidence_root).is_absolute()
            and str(PurePosixPath(evidence_root)) == evidence_root and '..' not in PurePosixPath(evidence_root).parts,
            'unsafe original cold evidence root')
    audit_root = str(PurePosixPath(outer['source']).parent / 'audit')
    for path, row in captures.items():
        physical_fields(row['physical_stamp'], row)
        if path.startswith(outer['source'] + '/'):
            name = path[len(outer['source']) + 1:]
            same_pin(row, before[name], 'complete original captured source body')
            require(row['physical_stamp'] == physical[name] and row['mode'] == before[name]['actual_mode'],
                    'captured source physical identity differs from full snapshot')
        elif path.startswith(PRIOR_SUPPLIER + '/'):
            name = path[len(PRIOR_SUPPLIER) + 1:]
            require(name in restored, 'captured restored original escaped fixed member set')
            same_pin(row, prior.rows[name], 'complete captured prior body')
        elif path.startswith(evidence_root + '/'):
            name = path[len(evidence_root) + 1:]
            require(name in current.rows, 'captured current original body absent')
            same_pin(row, current.rows[name], 'complete captured current body')
        elif path.startswith(audit_root + '/'):
            name = path[len(audit_root) + 1:]
            require(name in runner_bodies, 'captured runner body outside frozen domain')
            check(runner_bodies[name], row, 'complete captured public runner body')
        else:
            raise ValueError('captured original input has no complete bound body')
    require(outer['runner_before'] == outer['runner_after'] and outer['runner_unchanged'] is True
            and outer['runner_before']['head'] == RUNNER_HEAD and outer['runner_before']['tree'] == RUNNER_TREE,
            'original full runner snapshots differ')
    runner_snapshot = {row['path']: row for row in outer['runner_before']['files']}
    require(len(runner_snapshot) == len(outer['runner_before']['files']) == len(runner_bodies)
            and set(runner_snapshot) == set(runner_bodies), 'original runner full physical domain differs')
    for name, row in runner_snapshot.items():
        check(runner_bodies[name], row, 'whole original runner snapshot body')
        physical_fields(row['physical_stamp'], row)
        require(row['mode'] == 0o644, 'original minimal runner executable mode differs')
    source_rows = parse_manifest(prior.body('build/toolchain/source.manifest.hiasxm'))
    source_manifest = prior.json('inputs/preparation/source-manifest.json')
    require(len(source_rows) == len(source_manifest) == EXPECTED_SOURCE_COUNT
            and set(source_rows) == set(source_manifest), 'whole native source manifest domain differs')
    prefix = 'export/run/source/'
    require({name[len(prefix):] for name in prior.rows if name.startswith(prefix)} == set(source_rows),
            'all actual exported native source bodies differ')
    for name, row in source_rows.items():
        expected = prior.rows[prefix + name]
        same_pin(expected, row, 'whole native exported source manifest')
        same_pin(expected, before[name], 'whole native source matches current Git tree')
        require(source_manifest[name] == expected['sha256'] and expected['mode'] == 0o400,
                'native source manifest SHA or original export mode differs')
    require(sum(row['bytes'] for row in source_rows.values()) == NATIVE_SOURCE_BYTES,
            'native source complete byte extent differs')
    contract = prior.json(prefix + 'docs/HIA_SELFHOST_CORE_SUPPORT.json')
    require(contract['source_identity']['files'] == {name: sha for name, sha in source_manifest.items()
            if name != 'docs/HIA_SELFHOST_CORE_SUPPORT.json'}, 'whole cold contract source identity differs')
    native = contract['native_cold_qualification']
    require(native['schema'] == 'hepta.hia.selfhost-cold-replay.v2'
            and native['qualification_wall_limit_seconds'] == 180 and native['cleanup_wall_limit_seconds'] == 3
            and native['scheduler'] == SCHEDULER and len(native['checks']) == len(set(native['checks'])) == 14
            and native['all_input_correctness_proved'] is False
            and len(native['phase_plan_catalog']) == EXPECTED_PHASES
            and sum(row['node_count'] for row in native['phase_plan_catalog']) == EXPECTED_NODES,
            'complete original cold contract or original qualification limits differ')
    return {'contract': contract, 'source_manifest': source_manifest, 'source_rows': source_rows,
            'evidence_root': evidence_root, 'captured_inputs': len(captures),
            'restored_members': len(restored), 'restored_directories': len(directories)}


def observe_call(reader, archive, row, prefix, limit, label):
    require(row['label'] == label and row['observer_timeout_seconds'] == limit
            and row['observer_deadline_ns'] - row['observer_started_ns'] == limit * 1000000000,
            'original observer call identity or time envelope differs')
    for field in ('stdout', 'stderr'):
        name = prefix + label + '.' + field
        require(name in archive.rows, 'complete original process stream missing')
        if field in row:
            same_pin(archive.rows[name], row[field], 'complete original process stream')
    resource = row.get('read_only_resource_observation')
    if resource is not None and resource.get('complete') is True:
        raw = archive.body(prefix + label + '.resources.jsonl')
        check(raw, resource, 'complete original resource observations')
        require(resource.get('error') is None, 'original resource observer reported an error')
        for line in raw.splitlines():
            document(line)
    return (row.get('returncode') == 0 and row.get('terminal') is True
        and row.get('leader_terminal') is True and row.get('process_group_terminal') is True
        and row.get('observed_entry_process_terminal') is True and not row.get('observer_timeout', False)
        and 0 <= row['elapsed_ns'] < limit * 1000000000)


def phase_readbacks(reader, current, prior, custody):
    catalog = custody['contract']['native_cold_qualification']['phase_plan_catalog']
    require(len({row['id'] for row in catalog}) == EXPECTED_PHASES, 'duplicate contract phase identity')
    by_hash = {}
    for name, row in prior.rows.items():
        if name.startswith('export/run/source/'):
            by_hash.setdefault(row['sha256'], []).append(name)
    results = []
    for declared in catalog:
        identity = declared['id']
        require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,126}', identity) is not None,
                'unsafe contract phase identity')
        item = {'id': identity, 'declared': declared, 'complete': False,
                'journal_present': False, 'archive_present': False}
        journal_name = 'chain/cold/qualification/' + identity + '/evidence.hiaqj'
        archive_name = 'chain/cold/qualification/' + identity + '.hiaqar'
        item['journal_present'] = journal_name in current.rows
        item['archive_present'] = archive_name in current.rows
        if item['journal_present']:
            item['journal'] = {key: current.rows[journal_name][key] for key in ('bytes', 'sha256', 'git_blob')}
        if item['archive_present']:
            item['archive'] = {key: current.rows[archive_name][key] for key in ('bytes', 'sha256', 'git_blob')}
        try:
            choices = sorted(by_hash.get(declared['plan_sha256'], []))
            require(choices, 'complete original phase plan absent from native source export')
            plan_raw = prior.body(choices[0])
            require(hashlib.sha256(plan_raw).hexdigest() == declared['plan_sha256'], 'whole original phase plan differs')
            nodes = parse_plan(plan_raw)
            require(len(nodes) == declared['node_count'], 'original complete plan node domain differs')
            item.update(plan_sources=choices, plan=pin(plan_raw))
            journal = current.body(journal_name, COLLECTION_VOLUME_LIMIT)
            decoded = read_complete_journal(journal, nodes)
            records = decoded.pop('records')
            item['records'] = reader.write('phase-records/' + identity + '.json', records)
            item['native_call_records'] = sum(row['operation'] == 5 for row in records)
            item['decoded_journal'] = decoded
            sealed = phase_archive(current, identity, plan_raw, nodes)
            item['complete_archive'] = reader.write('phase-archives/' + identity + '.json', sealed)
            item['complete'] = True
            del records, journal, plan_raw, nodes, sealed
        except BaseException as failure:
            item['error'] = type(failure).__name__ + ': ' + str(failure)
        results.append(item)
    reader.write('PHASE_READBACKS.json', results)
    return results


def qualify_cold(reader, current, outer, chain, custody, phases, owner, call_success, run, job):
    require(run['conclusion'] == job['conclusion'] == 'success'
            and all(row['status'] == 'completed' and row['conclusion'] == 'success' for row in job['steps']),
            'actual original Actions conclusion was not success')
    require(outer['status'] == 'PASS' and outer['whole_cold_qualified'] is True
            and outer['postflight_errors'] == [] and all(call_success), 'original cold observer did not pass')
    require(chain['schema'] == 'hepta.hia.current-native-production-chain.v1'
            and chain['passed'] is True and chain['source_head'] == SOURCE_HEAD and chain['source'] == outer['source']
            and chain['native_source'] == PRIOR_SUPPLIER + '/export/run/source'
            and chain['qualification_wall_limit_seconds'] == 180 and chain['cleanup_wall_limit_seconds'] == 3
            and chain['ordinary_release_timeout_seconds'] == 1800 and chain['release_format'] == 'collection'
            and chain['whole_cold_qualified'] is True and chain['whole_native_delivery_qualified'] is False
            and chain['qualification_scope'] == 'NATIVE_COLD_COMPILER_ONLY', 'original native cold chain did not qualify')
    for name in ('installed_whole_source_rebuild_passed', 'native_product_construction_installation_and_rebuild',
                 'production_activated', 'whole_stack_rewritten_in_hia'):
        require(chain[name] is False, 'unexpected later-stage qualification claimed by cold-only report')
    require(not any(name in chain for name in ('ordinary_release', 'installation', 'installed_rebuild', 'post_bootstrap')),
            'cold-only report unexpectedly contains later executed stages')
    same_pin(chain['driver'], outer['unchanged_original_chain'], 'unchanged original product chain driver')
    require(owner is not None and owner['owner_success'] is True, 'complete native owner did not qualify')
    cold_raw = current.body('chain/cold/final-cold.json')
    require(cold_raw == current.body('chain/full-cold.stdout'), 'native final result differs from actual stdout')
    check(cold_raw, chain['cold'], 'whole actual native final result')
    result = document(cold_raw)
    contract, native = custody['contract'], custody['contract']['native_cold_qualification']
    require(result['schema'] == 'hepta.hia.selfhost-cold-replay.v2' and result['status'] == 'NATIVE_COLD_SELFHOST_REPLAY_PASS'
            and type(result['returncode']) is int and result['returncode'] == 0
            and result['profile'] == contract['profile'] and result['source_manifest'] == custody['source_manifest']
            and result['qualification_wall_limit_seconds'] == 180 and result['cleanup_wall_limit_seconds'] == 3
            and 0 < result['nested_wall_elapsed_ns'] <= 180000000000
            and 0 <= result['cleanup_wall_elapsed_ns'] <= 3000000000, 'actual native cold final identity or deadline differs')
    require(len(result['checks']) == 14 and set(result['checks']) == set(native['checks'])
            and all(value is True for value in result['checks'].values()) and chain['cold_checks'] == result['checks'],
            'all fourteen native cold checks not retained')
    require(set(result['qualification_families']) == FAMILIES
            and all(row == {'original': True, 'modified': True} for row in result['qualification_families'].values()),
            'all nineteen families and both compiler variants not retained')
    scheduler = result['scheduler']
    require({key: scheduler[key] for key in SCHEDULER} == SCHEDULER
            and 1 <= scheduler['peak_phase_workers'] <= 2 and scheduler['peak_archive_workers'] == 1
            and 0 <= scheduler['peak_pending_archives'] <= 2 and 1 <= scheduler['peak_unsealed_phases'] <= 4
            and chain['scheduler'] == scheduler, 'original phase/archive owner concurrency differs')
    generations = {}
    for name in ('B0', 'B1', 'B2', 'B3', 'M1', 'M2', 'M3'):
        raw = current.body('chain/cold/qualification/base/' + name + '.flat', 1048576)
        generations[name] = pin(raw)
        same_pin(generations[name], chain['generations'][name], 'complete native compiler generation')
    require(result['seed_sha256'] == generations['B0']['sha256']
            and result['generation_sha256'] == [generations[name]['sha256'] for name in ('B1', 'B2', 'B3')]
            and result['modified_generation_sha256'] == [generations[name]['sha256'] for name in ('M1', 'M2', 'M3')]
            and generations['B1'] == generations['B2'] == generations['B3']
            and generations['M1'] != generations['M2'] == generations['M3'] != generations['B3'],
            'whole native compiler fixed-point or changed-source distinction differs')
    observer = current.body('chain/cold/qualification/base/native-observer.elf', 1107)
    require(len(observer) == 1107 and observer.hex() == result['native_flat_observer_hex'],
            'complete native flat observer differs')
    check(observer, chain['observer'], 'complete chain flat observer receipt')
    require(len(result['phases']) == len(chain['phases']) == len(phases) == EXPECTED_PHASES
            and all(row['complete'] is True for row in phases)
            and sum(row['decoded_journal']['complete_records'] for row in phases) == EXPECTED_NODES
            and chain['qualification_nodes'] == EXPECTED_NODES and chain['source_count'] == EXPECTED_SOURCE_COUNT,
            'all complete cold phase records are not present')
    catalog = {row['id']: row for row in native['phase_plan_catalog']}
    readbacks = {row['id']: row for row in phases}
    chain_phases = {row['id']: row for row in chain['phases']}
    require(len(chain_phases) == EXPECTED_PHASES and set(chain_phases) == set(catalog), 'chain phase domain differs')
    seen, base_seen = set(), False
    for phase in result['phases']:
        identity = phase['id']
        require(identity in catalog and identity not in seen, 'actual native phase ordering or identity differs')
        seen.add(identity)
        require(all(phase[key] == catalog[identity][key] for key in ('kind', 'family', 'label', 'plan_sha256', 'node_count'))
                and phase['returncode'] == 0 and phase['nodes_retained'] == phase['node_count']
                and phase['cleanup_complete'] is phase['sealed'] is True, 'native phase result or full plan binding differs')
        if phase['kind'] == 'reference':
            require(not base_seen, 'independent reference appears after base compiler')
        elif phase['kind'] == 'base':
            require(not base_seen, 'duplicate native base phase')
            base_seen = True
        else:
            require(phase['kind'] == 'qualification' and base_seen, 'qualification appears before native base compiler')
        readback = readbacks[identity]
        for field in ('archive', 'journal'):
            require(readback[field]['sha256'] == phase[field + '_sha256'], 'full phase body differs from native final result')
            same_pin(readback[field], chain_phases[identity][field], 'full phase body differs from original chain')
    require(base_seen and seen == set(catalog), 'original phase coverage incomplete')
    row = chain['commands'][0]
    trace_raw = current.body('chain/full-cold.exec.trace', COLLECTION_VOLUME_LIMIT)
    check(trace_raw, row['trace'], 'complete actual native execution trace')
    trace = trace_raw.decode('utf-8')
    execs = [line for line in trace.splitlines() if re.search(r'(?:^|\s)execve\(', line)]
    require(row['native_descendants_only'] is True and len(execs) == row['execve'] == 1
            and row['argv'][0] == PRIOR_SUPPLIER + '/build/toolchain/hia-cold' and row['argv'][0] in execs[0]
            and trace.count('execveat(') == row['execveat']
            and all('execveat(' not in line or 'AT_EMPTY_PATH' in line or '<unfinished ...>' in line for line in trace.splitlines()),
            'complete original trace does not establish only the declared native entry and fd images')
    require(current.rows['chain/full-cold.stderr']['bytes'] == 0, 'original native cold stderr was not empty')
    reader.write('GENERATION_PINS.json', generations)
    return {'native_nested_ns': result['nested_wall_elapsed_ns'], 'native_cleanup_ns': result['cleanup_wall_elapsed_ns'],
            'owner_workload_ns': owner['native_workload_ns'], 'owner_cleanup_ns': owner['native_cleanup_ns'],
            'checks': result['checks'], 'scheduler': scheduler, 'generations': generations,
            'phases': len(phases), 'complete_records': EXPECTED_NODES}


def main():
    bindings = (SOURCE_HEAD, SOURCE_TREE, SOURCE_COUNT, SOURCE_BYTES, RUNNER_HEAD, RUNNER_TREE,
        RUN_ID, JOB_ID, ARTIFACT_ID, ARTIFACT_PIN, ARTIFACT_MEMBERS, ARTIFACT_EXPANDED_BYTES,
        PRIOR_RUN_ID, PRIOR_JOB_ID, PRIOR_RUNNER_HEAD, PRIOR_ARTIFACT_ID, PRIOR_ARTIFACT_PIN,
        PRIOR_READER_PIN, PRIOR_MEMBERS, PRIOR_EXPANDED_BYTES, PRIOR_SUPPLIER, NATIVE_SOURCE_BYTES, EXPECTED_NODES)
    require(all(value is not None for value in bindings), 'actual cold reader inputs are UNBOUND')
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('artifact', 'official', 'source-public', 'runner-public', 'prior-reader-result', 'prior-artifact', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    reader = Reader(args.output)
    started = time.monotonic_ns()
    result = {'schema': 'hepta.audit.current-emit64-full-cold-complete-data-readback.v1',
        'status': 'FAIL', 'custody_status': 'FAIL', 'original_product_status': None,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
        'installed_whole_source_rebuild_passed': False, 'production_activated': False,
        'worker_qualified': False, 'absolute_safety_proved': False, 'historical_qualification_transferred': False,
        'historical_complete_descendant_inventory_claimed': False,
        'native_calls_executed_by_reader': 0, 'network_calls': 0, 'subprocess_calls': 0, 'product_imports': 0,
        'data_reader_does_not_replay_native_instructions': True}
    try:
        reader.read(Path(__file__))
        official = document(reader.read(args.official))
        current = Archive(reader, args.artifact, ARTIFACT_PIN, ARTIFACT_MEMBERS, ARTIFACT_EXPANDED_BYTES, 'current cold')
        run, job, artifact = official_metadata(official, current)
        reader.write('ARCHIVE_MANIFEST.json', sorted(current.rows.values(), key=lambda row: row['path']))
        public, trees = read_public(document(reader.read(args.source_public)), SOURCE_HEAD, SOURCE_TREE)
        require(len(public) == SOURCE_COUNT and sum(row['bytes'] for row in public.values()) == SOURCE_BYTES,
                'whole public source inventory differs')
        for name, expected in FORMAT_SOURCE_PINS.items():
            require(public[name]['bytes'] == expected['bytes'] and public[name]['git_blob'] == expected['git_blob'],
                    'frozen reader wire-format source provenance differs')
        runner_bodies, observer, runner_trees = public_runner(reader, document(reader.read(args.runner_public)), current)
        outer = current.json('observation/RESULT.json')
        result['original_product_status'] = outer.get('status')
        require(outer['schema'] == 'hepta.audit.exact-native-cold-first-stage-actions.v1'
                and outer['source_head'] == SOURCE_HEAD and outer['source_tree'] == SOURCE_TREE
                and outer['status'] in ('PASS', 'FAIL') and outer['limits'] == LIMITS,
                'actual original cold observer identity or preserved limits differ')
        for field in ('preparation_reexecuted', 'preseed_reexecuted', 'construction_reexecuted', 'export_reexecuted',
                      'prior_qualification_transferred', 'whole_native_delivery_qualified',
                      'ordinary_native_release_install_verify_rebuild_passed'):
            require(outer[field] is False, 'unexpected earlier execution or later qualification claimed')
        before, physical = source_snapshots(reader, current, outer, public, 'CURRENT_COLD')
        for name, expected in FORMAT_SOURCE_PINS.items():
            same_pin(before[name], expected, 'current whole snapshot wire-format source provenance')
        prior_receipt_raw = reader.read(args.prior_reader_result)
        check(prior_receipt_raw, PRIOR_READER_PIN, 'externally fixed original construction reader')
        prior = Archive(reader, args.prior_artifact, PRIOR_ARTIFACT_PIN, PRIOR_MEMBERS, PRIOR_EXPANDED_BYTES, 'prior construction')
        reader.write('PRIOR_ARCHIVE_MANIFEST.json', sorted(prior.rows.values(), key=lambda row: row['path']))
        custody = prior_custody(reader, current, prior, before, physical, outer, public, runner_bodies,
                               observer, document(prior_receipt_raw))
        chain_raw = current.body('chain/qualification.json')
        check(chain_raw, outer['original_chain_report'], 'original product chain report')
        chain = document(chain_raw)
        require(len(outer['calls']) == len(chain['commands']) == 1, 'cold-only original call count differs')
        call_success = [observe_call(reader, current, outer['calls'][0], 'observation/', 660, 'original-full-cold-only-chain'),
                        observe_call(reader, current, chain['commands'][0], 'chain/', 360, 'full-cold')]
        require('--stop-after-cold' in outer['calls'][0]['argv'], 'original stop-after-cold flag absent')
        owner = None
        owner_error = None
        if 'chain/cold/process-owner.receipt' in current.rows:
            try:
                owner = decode_owner(current.body('chain/cold/process-owner.receipt'))
                reader.write('OWNER_RECORDS.json', owner)
            except BaseException as failure:
                owner_error = type(failure).__name__ + ': ' + str(failure)
        phases = phase_readbacks(reader, current, prior, custody)
        errors = []
        if owner_error:
            errors.append(owner_error)
        try:
            qualification = qualify_cold(reader, current, outer, chain, custody, phases, owner, call_success, run, job)
            require(not errors, 'native owner full data decode failed')
            result.update(whole_cold_qualified=True, qualification=qualification)
        except BaseException as failure:
            errors.append(type(failure).__name__ + ': ' + str(failure))
        result.update(custody_status='PASS', run_id=RUN_ID, job_id=JOB_ID, artifact_id=ARTIFACT_ID, run_attempt=1,
            official_conclusion=run['conclusion'], original_product_status=outer['status'], original_chain_passed=chain['passed'],
            original_error=outer.get('error'), original_chain_error=chain.get('error'), product_verification_errors=errors,
            artifact=current.pin, archive_members=len(current.rows), archive_expanded_bytes=ARTIFACT_EXPANDED_BYTES,
            prior_artifact=prior.pin, prior_reader=PRIOR_READER_PIN, prior_run_id=PRIOR_RUN_ID,
            source_head=SOURCE_HEAD, source_tree=SOURCE_TREE, source_files=SOURCE_COUNT, source_bytes=SOURCE_BYTES,
            source_merkle_nodes=len(trees), runner_merkle_nodes=len(runner_trees), complete_public_runner_bodies=len(runner_bodies),
            complete_captured_inputs=custody['captured_inputs'], restored_members=custody['restored_members'],
            restored_directories=custody['restored_directories'], native_source_files=EXPECTED_SOURCE_COUNT,
            native_source_bytes=NATIVE_SOURCE_BYTES, expected_phases=EXPECTED_PHASES, expected_plan_records=EXPECTED_NODES,
            complete_phase_count=sum(row['complete'] for row in phases),
            complete_decoded_record_count=sum(row.get('decoded_journal', {}).get('complete_records', 0) for row in phases),
            complete_native_call_record_count=sum(row.get('native_call_records', 0) for row in phases),
            missing_or_incomplete_phases=[row['id'] for row in phases if not row['complete']],
            owner_success=None if owner is None else owner['owner_success'], original_limits=LIMITS,
            source_all_bytes_not_contained_in_artifact=True, current_whole_source_maps_and_physical_fields_equal=True)
        if result['whole_cold_qualified']:
            result['status'] = 'PASS'
        elif outer['status'] == 'FAIL':
            result['status'] = 'READBACK_PASS_ORIGINAL_PRODUCT_FAILED'
        else:
            result['status'] = 'FAIL'
    except BaseException:
        result['error'] = traceback.format_exc()
    finally:
        postflight_errors = []
        for archive in reader.archives:
            try:
                archive.check_identity()
            except BaseException as failure:
                postflight_errors.append({'archive': archive.label, 'error': repr(failure)})
            finally:
                try:
                    archive.close()
                except BaseException as failure:
                    postflight_errors.append({'archive': archive.label, 'close_error': repr(failure)})
        for path in sorted(reader.current):
            try:
                reader.read(path, keep=False, limit=None, postflight=True)
            except BaseException as failure:
                postflight_errors.append({'path': path, 'error': repr(failure)})
        result['current_input_postflight_errors'] = postflight_errors
        result['current_input_postflight_equal'] = not postflight_errors
        result['current_input_files'] = len(reader.current)
        result['current_input_bytes'] = sum(row['pin']['bytes'] for row in reader.current.values())
        result['reader_elapsed_ns'] = time.monotonic_ns() - started
        if postflight_errors:
            result.update(status='FAIL', custody_status='FAIL', whole_cold_qualified=False)
        reader.write('CURRENT_INPUTS.private.json', reader.current)
        reader.write('RESULT.json', result)
        print(json.dumps({key: result[key] for key in ('status', 'custody_status', 'original_product_status',
            'whole_cold_qualified', 'complete_phase_count', 'complete_decoded_record_count', 'reader_elapsed_ns') if key in result}, sort_keys=True))
    return 0 if result['status'] in ('PASS', 'READBACK_PASS_ORIGINAL_PRODUCT_FAILED') else 1


if __name__ == '__main__':
    raise SystemExit(main())
