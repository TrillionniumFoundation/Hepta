"""Read every actual construction/export original, including all logical journal records.

This data-only reader invokes no target, project module, subprocess or network.
Seven construction journals are decoded as bytes, never replayed as programs.
The complete prior same-HEAD original ZIP is bound to its separate full reader.
Cold, installed rebuilding and Worker remain distinct unperformed stages.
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
SOURCE_COUNT = 11495
SOURCE_BYTES = 728308734
RUNNER_HEAD = 'ece19e9b8f262cdaa073c4467d34fa764361b44e'
RUNNER_TREE = '92642eda97b75472021563b56410bb95caccbcb4'
RUN_ID = 49933541345
BRANCH = 'audit/hia-current-emit64-construct-export-38b4-v1'
LIMITS = {'original_construction_native_seconds': 180, 'original_construction_observer_seconds': 360,
    'original_construction_packers_seconds': 30, 'original_export_each_mode_seconds': 60,
    'original_native_cleanup_seconds': 3, 'outer_construct_call_seconds': 480,
    'outer_export_call_seconds': 180}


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


def read_source_snapshots(reader, outer, public_rows):
    files = reader.files
    maps, physical = [], []
    for label in ('BEFORE', 'AFTER'):
        field = outer['source_' + label.lower()]
        raw = unpack_gzip(files['observation/SOURCE_' + label + '.json.gz'])
        check(raw, field, 'complete original construction source snapshot')
        rows = document(raw)
        require(field['files'] == len(rows) == SOURCE_COUNT and field['source_bytes'] == SOURCE_BYTES
                and field['errors'] == field['unknown'] == [], 'complete construction source domain differs')
        require([row['path'] for row in rows] == sorted({row['path'] for row in rows}), 'construction source ordering differs')
        plain = []
        for row in rows:
            require(set(row) == {'path', 'mode', 'git_blob', 'bytes', 'sha256', 'expected_git_blob', 'actual_mode', 'matches_git'}
                    and row['matches_git'] is True and row['git_blob'] == row['expected_git_blob']
                    and row['actual_mode'] == int(row['mode'], 8) & 0o777,
                    'construction source Git bytes or mode differs')
            plain.append({key: row[key] for key in ('path', 'mode', 'git_blob', 'bytes', 'sha256')})
        require(sum(row['bytes'] for row in rows) == SOURCE_BYTES and merkle(plain)[''] == SOURCE_TREE,
                'complete construction source Merkle differs')
        require(public_rows == {row['path']: {key: row[key] for key in ('path', 'mode', 'git_blob', 'bytes')}
                for row in rows}, 'every construction source leaf differs from public source')
        fields = field['physical_source']
        packed = files['observation/SOURCE_' + label + '_PHYSICAL.json.gz']
        check(packed, fields['compressed'], 'complete compressed construction physical map')
        raw_physical = unpack_gzip(packed)
        check(raw_physical, fields, 'complete construction physical map')
        current = document(raw_physical)
        require(fields['fields'] == ['dev', 'ino', 'bytes', 'mtime_ns', 'ctime_ns', 'mode', 'uid', 'nlink']
                and fields['files'] == len(current) == SOURCE_COUNT and set(current) == set(public_rows),
                'complete construction physical inventory differs')
        for row in rows:
            item = current[row['path']]
            require(len(item) == 8 and all(type(value) is int for value in item)
                    and item[2] == row['bytes'] and item[5] == int(row['mode'], 8) and item[7] == 1,
                    'construction original physical fields differ')
        maps.append(rows)
        physical.append(current)
    require(maps[0] == maps[1] and physical[0] == physical[1], 'construction changed complete source bytes or physical identity')
    require(outer['changed_sources'] == [] and outer['source_modified'] is False
            and outer['state_before'] == outer['state_after'] and outer['state_before']['head'] == SOURCE_HEAD
            and outer['state_before']['tree'] == SOURCE_TREE and outer['state_before']['status'] == '',
            'construction complete original Git state differs')
    index = b''.join(row['mode'].encode() + b' ' + row['git_blob'].encode() + b' 0\t'
                     + row['path'].encode() + b'\0' for row in maps[0])
    check(index, outer['state_before']['index'], 'complete reconstructed original construction index')
    reader.write('SOURCE_MAP.json', maps[0])
    return {row['path']: row for row in maps[0]}, physical[0]


def read_prior_transport(reader, outer, observer, runner_bodies, prior_result, prior_zip):
    files = reader.files
    manifest_raw = files['inputs/public/normal/ARTIFACT_MANIFEST.json']
    manifest = document(manifest_raw)
    require(manifest_raw == runner_bodies['INPUT_ARTIFACT.json'] and canonical(manifest) == manifest_raw,
            'fixed prior manifest bytes differ')
    require(prior_result['status'] == 'PASS' and prior_result['current_input_postflight_equal'] is True
            and prior_result['final_same_head_zero_delta_qualified'] is True
            and prior_result['complete_source_and_git_state_unchanged'] is True
            and prior_result['source_head'] == SOURCE_HEAD and prior_result['source_before_tree'] == SOURCE_TREE
            and prior_result['source_changes'] == [], 'prior actual same-HEAD complete readback differs')
    require(manifest['run_id'] == prior_result['unique_run'] and manifest['job_id'] == prior_result['original_job']
            and manifest['run_attempt'] == 1 and manifest['artifact_id'] == prior_result['original_artifact']
            and manifest['source_head'] == SOURCE_HEAD and manifest['source_tree'] == SOURCE_TREE,
            'fixed prior actual identity differs')
    require(prior_zip == files['inputs/public/normal/actions-original.zip'], 'complete original prior ZIP changed in transport')
    check(prior_zip, manifest['artifact'], 'complete nested prior artifact')
    require(pin(prior_zip) == prior_result['archive'], 'nested prior ZIP differs from complete reader input')
    nested = {}
    with zipfile.ZipFile(io.BytesIO(prior_zip)) as opened:
        infos = opened.infolist()
        require(len(infos) == len({row.filename for row in infos}) == len(manifest['members'])
                == manifest['transport']['complete_members'] == prior_result['archive_members'],
                'complete nested prior inventory differs')
        expected = {row['path']: row for row in manifest['members']}
        for info in infos:
            raw = opened.read(info)
            row = expected[info.filename]
            check(raw, row, 'complete original nested prior member')
            require(info.CRC == row['crc32'] and info.compress_size == row['compressed_bytes']
                    and info.external_attr >> 16 == row['mode'], 'complete prior ZIP member metadata differs')
            nested[info.filename] = raw
    require(sum(len(raw) for raw in nested.values()) == manifest['transport']['expanded_member_bytes']
            == prior_result['archive_expanded_bytes'], 'complete nested prior expanded bytes differ')
    require(document(nested['RESULT.json'])['final_same_head_zero_delta_qualified'] is True,
            'original final gate was not qualified')
    for name, expected in assignment(observer, 'PUBLIC_INPUTS').items():
        check(files['inputs/public/' + name], expected, 'fixed observer original input')
    receipt_raw = files['inputs/public/normal/TRANSPORT_RESULT.json']
    receipt = document(receipt_raw)
    require(receipt['schema'] == 'hepta.fixed-prior-artifact.transport-result.v1'
            and receipt['status'] == 'PASS' and receipt['classification'] == 'ORIGINAL_DATA_TRANSPORT_ONLY',
            'actual data transport receipt differs')
    require(receipt['transport_runner']['run_id'] == RUN_ID and receipt['transport_runner']['attempt'] == 1
            and receipt['transport_runner']['head'] == RUNNER_HEAD
            and receipt['input_run_id'] == manifest['run_id'] and receipt['input_artifact_id'] == manifest['artifact_id']
            and receipt['input_source_head'] == SOURCE_HEAD and receipt['input_source_tree'] == SOURCE_TREE,
            'actual data transport run/source binding differs')
    require(receipt['transport_sources_unchanged'] is True and receipt['authorization_forwarded_to_provider'] is False
            and receipt['signed_download_location_retained'] is False
            and receipt['limits'] == {'data_step_seconds': 120, 'request_seconds': 60, 'native_owner_limits_changed': False},
            'actual data transport limits or scope differs')
    require(receipt['scope']['data_transport_only'] is True
            and receipt['scope']['original_zip_bytes_unchanged'] is True
            and receipt['scope']['fixed_manifest_bytes_unchanged'] is True
            and all(receipt['scope'][name] is False for name in ('project_or_target_or_native_or_tests_executed',
                'git_objects_or_refs_written', 'prior_native_admission_replaced', 'normal_preparation_admitted',
                'construction_qualified', 'whole_cold_qualified', 'installed_rebuild_qualified', 'whole_native_delivery_qualified')),
            'actual transport invented native qualification')
    require(receipt['archive_readback'] == {'members': len(nested),
        'expanded_bytes': sum(len(raw) for raw in nested.values()), 'all_member_bytes_read': True, 'members_extracted': False},
        'complete data transport archive readback differs')
    require(set(receipt['transport_sources']) == set(runner_bodies), 'complete transport source inventory differs')
    for name, expected in receipt['transport_sources'].items():
        check(runner_bodies[name], expected, 'complete public transport source body')
    for name, expected in receipt['delivered_files'].items():
        local = 'inputs/public/' + name if name.startswith('normal/') else 'inputs/public/normal/' + name
        check(files[local], expected, 'complete delivered original input body')
        require(len(expected['physical_stamp']) == 9 and expected['physical_stamp'][6] == expected['bytes']
                and expected['physical_stamp'][5] == 1 and stat.S_ISREG(expected['physical_stamp'][2]),
                'original delivered physical fields differ')
    preparation_raw = files['inputs/preparation/report.json']
    require(preparation_raw == nested['preparation/report.json'], 'original preparation receipt changed')
    check(preparation_raw, assignment(observer, 'PREPARATION_PIN'), 'fixed original normal receipt')
    prior_seed_raw = files['inputs/public/preseed-original-report.json']
    require(prior_seed_raw == nested['fresh-preseed/report.json'], 'original preseed receipt changed')
    check(prior_seed_raw, assignment(observer, 'PRESEED_PIN'), 'fixed original preseed receipt')
    projected_raw = files['inputs/preseed-locator/report.json']
    projected, original = document(projected_raw), document(prior_seed_raw)
    projection = outer['preseed_locator_projection']
    require(projection['classification'] == 'INPUT_LOCATIONS_ONLY_NOT_A_NEW_PRESEED_RESULT'
            and len(projection['changes']) == 12 and projection['full_raw_inverse_exact'] is True
            and projection['all_non_path_values_unchanged'] is True, 'original twelve locator projection differs')
    inverse = copy.deepcopy(projected)
    for row in projection['changes']:
        target = inverse
        for key in row['field'][:-1]:
            target = target[key]
        require(target[row['field'][-1]] == row['after'], 'projected locator after-value differs')
        target[row['field'][-1]] = row['before']
    require(inverse == original and canonical(inverse) == prior_seed_raw
            and projected['products']['hia-source-contract'] == original['products']['hia-source-contract'],
            'complete original preseed locator projection inverse differs')
    for old, current in zip(original['initial_roots'], projected['initial_roots']):
        require(old['name'] == current['name'], 'projected root ordering differs')
        check(files['inputs/bootstrap/' + current['name']], current, 'complete original consumed bootstrap bytes')
    return manifest, receipt, nested, document(preparation_raw), projected


def read_construct_products(reader, outer, before, plan, preparation, seed, evidence_root):
    files = reader.files
    raw = files['build/qualification.json']
    value = document(raw)
    require(value['schema'] == 'hepta.hia.public-native-production-construction.v1'
            and value['passed'] is True and value['source_head'] == SOURCE_HEAD and value['source'] == outer['source']
            and value['source_count'] == 1920 and value['returncode'] == 0,
            'actual construction result/source differs')
    require(all(value[name] is True for name in ('terminal', 'leader_terminal', 'process_group_terminal',
            'current_source_hashes_preserved', 'no_python_or_host_compiler_descendant'))
            and all(value[name] is False for name in ('whole_cold_qualified', 'whole_native_delivery_qualified',
                'target_or_successor_compiler_used')), 'actual construction bounded scope differs')
    require(value['native_qualification_limit_seconds'] == 180 and value['native_cleanup_limit_seconds'] == 3
            and value['outer_observer_limit_seconds'] == 360 and 0 <= value['wall_elapsed_ns'] < 360000000000,
            'original construction limits differ')
    source_manifest = files['build/toolchain/source.manifest.hiasxm']
    tool_manifest = files['build/toolchain/toolchain.manifest.hiasxm']
    source_rows, tool_rows = parse_manifest(source_manifest), parse_manifest(tool_manifest)
    require(source_manifest == files['inputs/preparation/source-manifest.hiasxm']
            and len(source_rows) == 1920 and source_rows == {name: {key: before[name][key] for key in ('bytes', 'sha256')}
                for name in document(files['inputs/preparation/source-manifest.json'])},
            'complete native construction source manifest differs')
    check(source_manifest, value['source_manifest'], 'construction source manifest report')
    check(tool_manifest, value['tool_manifest'], 'construction tool manifest report')
    require(tool_rows == value['installed'] and len(tool_rows) == value['installed_count'] == 53,
            'complete constructed tool inventory differs')
    publications = {row['path']: row for row in plan['publications'] if row['flags'] == 1}
    require(set(publications) == set(tool_rows), 'complete build-plan publication domain differs')
    zip_rows = {row['path']: row for row in reader.archive_manifest}
    for name, expected in tool_rows.items():
        member = 'build/toolchain/' + name
        check(files[member], expected, 'whole constructed publication body')
        require(stat.S_IMODE(zip_rows[member]['mode']) == publications[name]['mode'], 'constructed publication mode differs')
    for name in ('hia-cold-build', 'hia-source-bootstrap'):
        require(files['build/' + name] == files['build/toolchain/' + name], 'constructed entry copy differs')
    for row in value['bootstrap']:
        require(row['path'] == evidence_root + '/build/bootstrap/' + row['name'], 'construction bootstrap path differs')
        check(files['build/bootstrap/' + row['name']], row, 'complete construction bootstrap')
        require(files['build/bootstrap/' + row['name']] == files['inputs/bootstrap/' + row['name']],
                'construction bootstrap differs from original fresh input')
    require(len(value['bootstrap']) == len(seed['initial_roots']) == 7, 'construction root count differs')
    for target, role, packer, recipe, magic in (
            ('hia-cold-build', 'tmp-build-entry-policy', 'tmp-build-entry-packer', 'cold_build_recipe.hiadat', b'HIAQBE01'),
            ('hia-source-bootstrap', 'tmp-source-bootstrap-entry-policy', 'tmp-source-bootstrap-entry-packer',
             'cold_source_bootstrap_recipe.hiadat', b'HIASBP01')):
        declaration = value['packers'][target]
        policy = files['inputs/public/products/' + role]
        packer_raw = files['inputs/public/products/' + packer]
        sha = files['inputs/public/products/tmp-cold-sha256-flat']
        pins = [bytes.fromhex(before['examples/hia_bootstrap/cold_build_sources.hiadat']['sha256']),
                bytes.fromhex(before['examples/hia_bootstrap/' + recipe]['sha256']),
                *(bytes.fromhex(row['sha256']) for row in value['bootstrap'])]
        packet = magic + struct.pack('<2Q', len(policy), len(sha)) + b''.join(pins) + policy + sha
        require(packet == files['build/' + target + '.packet'] and files['build/' + target + '.packer.stderr'] == b''
                and files['build/' + packer] == packer_raw and files['build/' + target].startswith(b'\x7fELF'),
                'original native packer input/output framing differs')
        require(declaration['bound_pins'] == [item.hex() for item in pins], 'native packer input source pin list differs')
        for field, body in [('policy', policy), ('sha', sha), ('packer', packer_raw), ('packet', packet),
                            ('entry', files['build/' + target])]:
            check(body, declaration[field], 'complete original native packer body')
    stdout = files['build/stdout.bin']
    require(stdout == files['build/toolchain/build.receipt'] and len(stdout) == 128 and stdout[:8] == b'HIATBOK1'
            and stdout.hex() == value['stdout_hex'] and files['build/stderr.bin'] == b'',
            'actual complete native build receipt differs')
    require(struct.unpack_from('<7Q', stdout, 8) == (1, 7, 1920, 53, len(source_manifest), len(tool_manifest), 0)
            and stdout[64:96] == hashlib.sha256(source_manifest).digest()
            and stdout[96:128] == hashlib.sha256(tool_manifest).digest(), 'native build receipt manifest bindings differ')
    check(stdout, value['stdout'], 'native build complete stdout')
    check(b'', value['stderr'], 'native build complete stderr')
    owner = files['build/toolchain/process-owner.receipt']
    check(owner, value['owner_receipt'], 'complete native construction owner receipt')
    require(len(owner) >= 256 and owner[:8] == b'HIACOR01', 'native owner receipt header differs')
    words = struct.unpack_from('<32Q', owner)
    require(len(owner) == 256 + words[16] * 40 + words[18] * 48 and words[16] <= 16384 and words[18] <= 4096,
            'complete native owner record extent differs')
    require(words[6:8] == (180, 3000000000) and words[8] >= 2 and words[1] == words[9] == 0
            and words[11:14] == (1, 1, 1) and words[10] == words[14] == words[15] == words[17] == 0
            and words[21] == 0 and words[22] == 1 and words[24] == 0
            and words[25:32] == (4096, 16384, 65536, 1, 0, 0, 0), 'original native owner status or bounds differ')
    require(words[5] == words[4] + 180000000000 and words[4] <= words[19] <= words[5]
            and words[20] == words[19] + 3000000000 and words[19] <= words[23] <= words[20]
            and value['native_nested_ns'] == words[19] - words[4]
            and value['native_cleanup_ns'] == words[23] - words[19], 'original native qualification/cleanup deadlines differ')
    journals = []
    require(len(plan['stages']) == len(value['stages']) == 7 and plan['maximum_stage_imports'] <= 64,
            'original seven construction stages differ')
    for stage, recorded in zip(plan['stages'], value['stages']):
        require(all(stage[key] == recorded[key] for key in ('id', 'name', 'nodes', 'plan_sha256')),
                'complete original stage identity differs')
        plan_raw = files['export/run/source/' + stage['plan']]
        check(plan_raw, before[stage['plan']], 'complete actual stage source body')
        require(len(plan_raw) == stage['plan_bytes'] and hashlib.sha256(plan_raw).hexdigest() == stage['plan_sha256'],
                'full stage plan differs from fixed build plan')
        nodes = parse_plan(plan_raw)
        stem = 'build/toolchain/build-evidence/s' + str(stage['id'])
        journal, receipt = files[stem + '/evidence.hiaqj'], files[stem + '/driver.receipt']
        check(journal, recorded['journal'], 'complete stage original journal')
        check(receipt, recorded['receipt'], 'complete stage original receipt')
        require(len(receipt) == 64 and struct.unpack_from('<4Q', receipt) ==
                (int.from_bytes(b'HIAQOK01', 'little'), stage['nodes'], stage['plan_bytes'], len(journal))
                and receipt[32:] == hashlib.sha256(journal).digest(), 'stage receipt full-journal binding differs')
        decoded = read_complete_journal(journal, nodes)
        records = decoded.pop('records')
        require(len(records) == stage['nodes'], 'complete original stage node count differs')
        reader.write('STAGE_' + str(stage['id']) + '_RECORDS.json', records)
        decoded.update(id=stage['id'], native_call_records=sum(row['operation'] == 5 for row in records))
        journals.append(decoded)
    require(sum(row['complete_records'] for row in journals) == value['total_nodes'] == plan['total_nodes'] == 5049,
            'complete construction logical node coverage differs')
    trace_raw = files['build/execution.trace']
    check(trace_raw, value['execution_trace'], 'complete original construction execution trace')
    trace = trace_raw.decode()
    executions = [line for line in trace.splitlines() if ' execve(' in line]
    require(len(executions) == value['execve'] == 1 and value['argv'][0] in executions[0]
            and trace.count('execveat(') == value['execveat']
            and all('execveat(' not in line or 'AT_EMPTY_PATH' in line or '<unfinished ...>' in line
                    for line in trace.splitlines()), 'original native construction execution trace differs')
    reader.write('CONSTRUCTION_JOURNALS.json', journals)
    return value, source_rows, journals


def read_export_products(reader, outer, before, build, source_rows):
    files = reader.files
    value = document(files['export/qualification.json'])
    require(value['schema'] == 'hepta.hia.native-production-source-export.v1' and value['passed'] is True
            and value['source_head'] == SOURCE_HEAD and value['source'] == outer['source']
            and value['current_source_count'] == len(source_rows) == 1920,
            'actual native source export identity differs')
    require(all(value[name] is True for name in ('all_exported_files_exact', 'no_compiled_images',
            'no_legacy_language_files', 'construction_input_sources_unchanged'))
            and value['whole_cold_qualified'] is value['whole_native_delivery_qualified'] is False,
            'actual export scope differs')
    check(files['build/qualification.json'], value['build'], 'export original construction binding')
    check(files['build/toolchain/hia-cold-source-export'], value['exporter'], 'whole actual native exporter')
    check(files['build/toolchain/source.manifest.hiasxm'], value['manifest'], 'whole export source manifest')
    prefix = 'export/run/source/'
    require({name[len(prefix):] for name in files if name.startswith(prefix)} == set(source_rows),
            'complete actual native export source domain differs')
    for name, expected in source_rows.items():
        check(files[prefix + name], expected, 'complete actual exported source body')
        check(files[prefix + name], before[name], 'actual exported source and whole Git snapshot')
    require(value['source_bytes'] == sum(row['bytes'] for row in source_rows.values()), 'native export byte total differs')
    require(len(value['cases']) == 2 and [row['mode'] for row in value['cases']] == [0, 1], 'original export two-mode order differs')
    for row in value['cases']:
        mode = row['mode']
        receipt = files['export/receipt-' + str(mode) + '.bin']
        error = files['export/stderr-' + str(mode) + '.bin']
        require(row['passed'] is True and row['returncode'] == 0 and 0 <= row['elapsed_ns'] < 60000000000,
                'original export mode result or 60s limit differs')
        check(receipt, row['stdout'], 'complete export native mode stdout')
        check(error, row['stderr'], 'complete export native mode stderr')
        require(receipt.hex() == row['stdout_hex'] and error == b'' and len(receipt) == 128
                and receipt[:8] == b'HIASXR01' and struct.unpack_from('<2Q', receipt, 8) == (mode, 1920)
                and receipt[32:64] == hashlib.sha256(files['build/toolchain/source.manifest.hiasxm']).digest(),
                'whole native export receipt source binding differs')
    return value


def main():
    require(all(value is not None for value in (SOURCE_HEAD, SOURCE_TREE, SOURCE_COUNT, SOURCE_BYTES,
            RUNNER_HEAD, RUNNER_TREE, RUN_ID)), 'actual construction inputs are unbound')
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('artifact', 'official', 'source-public', 'runner-public', 'prior-reader-result', 'prior-artifact', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    reader = Reader(args.output)
    started = time.monotonic_ns()
    result = {'schema': 'hepta.audit.emit64-construct-export-complete-actual-readback.v1', 'status': 'FAIL',
        'native_calls_executed_by_reader': 0, 'project_imports': 0, 'subprocess_calls': 0, 'network_calls': 0,
        'construction_export_qualified': False, 'whole_cold_qualified': False, 'installed_release_qualified': False,
        'whole_native_delivery_qualified': False, 'worker_qualified': False,
        'historical_complete_descendant_inventory_claimed': False, 'historical_qualification_transferred': False}
    try:
        reader.read(Path(__file__))
        official = document(reader.read(args.official))
        archive = reader.read(args.artifact)
        reader.archive(archive)
        files = reader.files
        reader.write('ARCHIVE_MANIFEST.json', reader.archive_manifest)
        run, jobs, artifacts = official['run'], official['jobs']['jobs'], official['artifacts']['artifacts']
        require(official['branch_runs']['total_count'] == len(official['branch_runs']['workflow_runs']) == 1
                and official['branch_runs']['workflow_runs'][0]['id'] == RUN_ID,
                'unique original construction branch run differs')
        require(run['id'] == RUN_ID and run['run_attempt'] == 1 and run['head_sha'] == RUNNER_HEAD
                and run['head_branch'] == BRANCH and run['event'] == 'push'
                and run['status'] == 'completed' and run['conclusion'] == 'success', 'actual construction run differs')
        require(len(jobs) == len(artifacts) == 1 and jobs[0]['run_id'] == RUN_ID and jobs[0]['conclusion'] == 'success'
                and all(row['conclusion'] == 'success' and row['status'] == 'completed' for row in jobs[0]['steps']),
                'actual original construction job steps differ')
        require(artifacts[0]['workflow_run']['id'] == RUN_ID and artifacts[0]['workflow_run']['head_sha'] == RUNNER_HEAD
                and artifacts[0]['size_in_bytes'] == len(archive)
                and artifacts[0]['digest'] == 'sha256:' + pin(archive)['sha256'], 'official construction artifact differs')
        public_rows, public_trees = read_public(document(reader.read(args.source_public)), SOURCE_HEAD, SOURCE_TREE)
        require(len(public_rows) == SOURCE_COUNT and sum(row['bytes'] for row in public_rows.values()) == SOURCE_BYTES,
                'whole current construction public source inventory differs')
        public_runner = document(reader.read(args.runner_public))
        runner_rows, unused_trees = read_public(public_runner, RUNNER_HEAD, RUNNER_TREE)
        require(len(runner_rows) == 4, 'fixed four-file actual construction runner differs')
        runner_bodies = {row['path']: base64.b64decode(''.join(row['result']['structuredContent']['content'].split()), validate=True)
                         for row in public_runner['files']}
        require(set(runner_bodies) == set(runner_rows), 'complete public construction runner bodies differ')
        for name, raw in runner_bodies.items():
            require(pin(raw)['git_blob'] == runner_rows[name]['git_blob'], 'whole public construction runner leaf differs')
        observer = files['observation/DRIVER.py']
        require(observer == runner_bodies['observe_native_construct_export.py'], 'actual whole construction observer copy differs')
        require(assignment(observer, 'HEAD') == SOURCE_HEAD and assignment(observer, 'TREE') == SOURCE_TREE
                and assignment(observer, 'COUNT') == SOURCE_COUNT and assignment(observer, 'SOURCE_BYTES') == SOURCE_BYTES,
                'actual observer complete source binding differs')
        outer = document(files['observation/RESULT.json'])
        require(outer['status'] == 'PASS' and outer['source_head'] == SOURCE_HEAD and outer['source_tree'] == SOURCE_TREE
                and outer['postflight_errors'] == [] and outer['limits'] == LIMITS, 'actual construction observer result differs')
        require(all(outer[name] is True for name in ('all_captured_inputs_attempted', 'fresh_checkout_all_blobs_modes_and_bytes_match',
                'runner_unchanged', 'source_state_unchanged', 'source_unchanged'))
                and all(outer[name] is False for name in ('preparation_reexecuted', 'preseed_reexecuted',
                    'prior_qualification_transferred', 'whole_cold_qualified', 'whole_native_delivery_qualified')),
                'actual construction qualification scope differs')
        before, physical = read_source_snapshots(reader, outer, public_rows)
        prior_result = document(reader.read(args.prior_reader_result))
        prior_zip = reader.read(args.prior_artifact)
        manifest, transport, nested, preparation, seed = read_prior_transport(
            reader, outer, observer, runner_bodies, prior_result, prior_zip)
        evidence_root = str(PurePosixPath(outer['original_preparation']['path']).parent.parent.parent)
        require(outer['runner_before'] == outer['runner_after'] and outer['runner_before']['head'] == RUNNER_HEAD
                and outer['runner_before']['tree'] == RUNNER_TREE, 'complete original construction runner snapshots differ')
        runner_snapshot = {row['path']: row for row in outer['runner_before']['files']}
        require(set(runner_snapshot) == set(runner_bodies), 'complete original construction runner snapshot inventory differs')
        for name, expected in runner_snapshot.items():
            check(runner_bodies[name], expected, 'complete actual original runner body')
        captures = outer['captured_inputs_before']
        require(captures == outer['captured_inputs_after'], 'complete original captured input bytes/physical identities changed')
        bodies_by_pin = {pin(raw)['git_blob']: raw for raw in files.values()}
        bodies_by_pin.update({pin(raw)['git_blob']: raw for raw in runner_bodies.values()})
        source_capture_count = body_capture_count = 0
        for name, expected in captures.items():
            fields = expected['physical_stamp']
            require(len(fields) == 8 and fields[2] == expected['bytes'] and fields[7] == 1
                    and stat.S_ISREG(fields[5]) and stat.S_IMODE(fields[5]) == expected['mode'],
                    'original captured physical field extent differs')
            if name.startswith(outer['source'] + '/'):
                relative = name[len(outer['source']) + 1:]
                require(all(before[relative][key] == expected[key] for key in ('bytes', 'sha256', 'git_blob'))
                        and physical[relative] == fields, 'captured original source and full snapshot differ')
                source_capture_count += 1
            else:
                require(expected['git_blob'] in bodies_by_pin, 'complete original captured body missing from archive/public runner')
                check(bodies_by_pin[expected['git_blob']], expected, 'complete captured original nonsource body')
                body_capture_count += 1
        require([row['label'] for row in outer['calls']] == ['construct', 'export'], 'original construction/export call order differs')
        for row, limit in zip(outer['calls'], (480, 180)):
            label = row['label']
            require(row['returncode'] == 0 and row['terminal'] is True and row['leader_terminal'] is True
                    and row['process_group_terminal'] is True and row['observed_entry_process_terminal'] is True
                    and row['observer_timeout_seconds'] == limit and row.get('observer_timeout', False) is False
                    and row['observer_deadline_ns'] - row['observer_started_ns'] == limit * 1000000000
                    and 0 <= row['elapsed_ns'] < limit * 1000000000,
                    'original complete stage ownership and deadline differs')
            for field in ('stdout', 'stderr'):
                check(files['observation/' + label + '.' + field], row[field], 'complete original stage stream')
            require(files['observation/' + label + '.stderr'] == b'', 'original stage error stream differs')
            qualification_member = ('build' if label == 'construct' else 'export') + '/qualification.json'
            check(files[qualification_member], row['original_qualification'], 'complete original stage receipt')
            resource = row['read_only_resource_observation']
            check(files['observation/' + label + '.resources.jsonl'], resource, 'complete original stage resource stream')
            require(resource['complete'] is True and resource['error'] is None, 'original resource observation incomplete')
            for line in files['observation/' + label + '.resources.jsonl'].splitlines():
                document(line)
        plan_path = Path('/tmp/hia-joint-native-source-domain-001/cold-source-domain/source/examples/hia_bootstrap/cold_build_plans/build-plan.json')
        plan_raw = reader.read(plan_path)
        check(plan_raw, before['examples/hia_bootstrap/cold_build_plans/build-plan.json'], 'complete actual build-plan source')
        build, source_rows, journals = read_construct_products(reader, outer, before, document(plan_raw), preparation, seed, evidence_root)
        exported = read_export_products(reader, outer, before, build, source_rows)
        result.update(status='PASS', unique_run=RUN_ID, unique_attempt=1, original_job=jobs[0]['id'], original_artifact=artifacts[0]['id'],
            archive=pin(archive), archive_members=len(files), archive_expanded_bytes=sum(len(raw) for raw in files.values()),
            source_head=SOURCE_HEAD, source_tree=SOURCE_TREE, source_files=SOURCE_COUNT, source_bytes=SOURCE_BYTES,
            source_public_nested_trees=len(public_trees), complete_public_runner_bodies=4,
            original_evidence_root=evidence_root, original_supplier_path=evidence_root,
            complete_captured_inputs=len(captures), captured_source_inputs=source_capture_count, captured_body_inputs=body_capture_count,
            complete_native_authority_exported_source_files=1920, complete_native_exported_source_bytes=exported['source_bytes'],
            construction_stages=7, complete_logical_nodes=sum(row['complete_records'] for row in journals),
            complete_native_call_records=sum(row['native_call_records'] for row in journals), constructed_publications=53,
            exact_export_modes=2, complete_source_bytes_modes_git_and_original_physical_unchanged=True,
            construction_export_qualified=True, prior_normal_run=manifest['run_id'], prior_preseed_normal_reexecuted=False,
            original_limits=LIMITS, observed_calls=outer['calls'], native_nested_ns=build['native_nested_ns'],
            native_cleanup_ns=build['native_cleanup_ns'], all_original_source_body_bytes_in_archive=False,
            full_cold_phases_executed=0, installed_entry_executed=False)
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
            'complete_logical_nodes', 'reader_elapsed_ns', 'error') if key in result}, sort_keys=True))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
