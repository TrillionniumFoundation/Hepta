"""Execute the real distribution policy at HIASET01 capacity boundaries.

The writer below constructs ordinary complete two-level collections. The
existing independent reader and the checked-in HIA policy consume the same
bytes. Full output-buffer hashes cover all 400 rows and adjacent live tables.
"""
from __future__ import annotations

import ast
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_agent_buffers import reference_observation
from tools import generate_hia_native_distribution_entry as entry
from tools.hia_native_cold_chain import collection_members
from tools.hia_selfhost_bulk import Body

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / 'examples/hia_bootstrap/native_distribution_entry.hepta'
WORKSPACE = 8 * 1024 * 1024
MEMBERS = 696320
ROW_BYTES = 384
CAPACITY = 400
PROOF = 530000
OUTPUT_END = 884576
OUTPUT_BYTES = OUTPUT_END - PROOF
REQUIRED = ('hia-release-build', 'hia-release-set', 'hia-wheel-build')
ACTUAL_RELEASE_STDOUT = (
    b'{"schema":"hepta.hia.release-set-finalize.v1","sha256":'
    b'"3f2a94f59b832ca9d7e91b67cda668629e30d5b93213106b82bcd513dfbc0531",'
    b'"bytes":354441207,"files":389,"volumes":2,"published":true,"source_attested":true}\n')


def make_collection(partitions):
    """Independent complete HIASET01 writer, including legacy volume payloads."""
    count = sum(partitions)
    assert count >= len(REQUIRED) and all(size > 0 for size in partitions)
    names = sorted([*REQUIRED, *(f'm{index:04d}' for index in range(count - 3))])
    files = [(name.encode(), 0o500 if name in REQUIRED else 0o400,
              sha256(name.encode()).digest()[:1 + index % 5])
             for index, name in enumerate(names)]
    manifest_bytes = 64 + len(partitions) * 64 + sum(72 + len(name) for name, _, _ in files)
    volumes, rows, first, cursor = [], [], 0, manifest_bytes
    for number, size in enumerate(partitions):
        data = bytearray(struct.pack('<8s2Q', b'HIAREL01' if size <= 256 else b'HIAREL02', size, 0))
        for name, mode, payload in files[first:first + size]:
            relative = len(data) + 24 + len(name)
            data += struct.pack('<3Q', len(name), mode, len(payload)) + name + payload
            rows.append((name, mode, payload, number, relative, cursor + relative))
        volumes.append((cursor, bytes(data), first, size))
        cursor += len(data)
        first += size
    raw = bytearray(struct.pack('<8s7Q', b'HIASET01', 1, len(volumes), count,
                                manifest_bytes, cursor, sum(len(p) for _, _, p in files), 0))
    for offset, data, first, size in volumes:
        raw += struct.pack('<4Q', offset, len(data), first, size) + sha256(data).digest()
    for name, mode, payload, number, relative, _ in rows:
        raw += struct.pack('<5Q', len(name), mode, len(payload), number, relative)
        raw += sha256(payload).digest() + name
    assert len(raw) == manifest_bytes
    raw += b''.join(data for _, data, _, _ in volumes)
    assert len(raw) == cursor
    return bytes(raw), rows


def _function_names():
    source = re.sub(r'@[A-Z_]+@', '0', entry.POLICY)
    return {node.name: f'f{index}' for index, node in enumerate(ast.parse(source).body)}


@lru_cache(maxsize=4)
def _program(policy_text):
    names = _function_names()
    total = len(re.findall(r'^fn ', policy_text, re.M))
    constants_count = len(ast.parse(entry._constants()).body)
    names['constants'] = f'f{total - constants_count}'

    def prefix():
        body = Body(2)
        owner = body.value('buffer', 'buffer.new', [body.const('usize', WORKSPACE)])
        work = body.value('mutbuf', 'borrow.mut', [owner])
        body.value('u64', 'call', [work], {'function': names['constants']})
        return body, owner, work

    def store(body, work, at, value):
        body.effect('buffer.store.u64.le', [work, body.const('usize', at), value])

    body, owner, work = prefix()
    length = body.value('usize', 'buffer.len', ['v0'])
    body.effect('buffer.copy_range', [work, 'v0', body.const('usize', 4194304),
                                     body.const('usize', 0), length])
    length64 = body.value('u64', 'int.cast', [length], {'mode': 'checked'})
    valid = body.value('u64', 'call', [work, body.const('u64', 4194304), length64],
                       {'function': names['json_document']})
    accepted = body.value('u64', 'call', [work], {'function': names['ordinary_receipt']})
    accepted = body.value('u64', 'int.mul.checked', [valid, accepted])
    result = body.value('u32', 'int.cast', [accepted], {'mode': 'checked'})
    body.effect('loan.end', [work])
    body.effect('owner.drop', [owner])
    receipt = ('fn capacity_receipt(v0:readbuf,v1:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(b0)\n'
               'block b0(v0:readbuf,v1:mutbuf)\n' + body.text() + '  ret(' + result + ')\nend\n')

    body, owner, work = prefix()
    body.effect('buffer.fill_range', [work, body.const('usize', 608000),
                                     body.const('usize', OUTPUT_END - 608000), body.const('u8', 165)])
    body.effect('buffer.fill_range', [work, body.const('usize', MEMBERS),
                                     body.const('usize', CAPACITY * ROW_BYTES), body.const('u8', 0)])
    for target, offset in ((30000 + 44 * 8, 24), (30000 + 45 * 8, 16),
                           (PROOF + 12 * 192 + 8, 40)):
        value = body.value('u64', 'buffer.load.u64.le', ['v0', body.const('usize', offset)])
        store(body, work, target, value)
    length = body.value('usize', 'buffer.len', ['v0'])
    body.effect('buffer.copy_range', [work, 'v0', body.const('usize', 6291456),
                                     body.const('usize', 0), length])
    accepted = body.value('u64', 'call', [work], {'function': names['collection_manifest']})
    result = body.value('u32', 'int.cast', [accepted], {'mode': 'checked'})
    body.effect('loan.end', [work])
    work = body.value('readbuf', 'borrow.read', [owner])
    body.effect('buffer.copy_range', ['v1', work, body.const('usize', 0),
                                     body.const('usize', PROOF), body.const('usize', OUTPUT_BYTES)])
    body.effect('loan.end', [work])
    body.effect('owner.drop', [owner])
    manifest = ('fn capacity_manifest(v0:readbuf,v1:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(b0)\n'
                'block b0(v0:readbuf,v1:mutbuf)\n' + body.text() + '  ret(' + result + ')\nend\n')
    assert manifest.count('{"value":530000}') == manifest.count('{"value":354576}') == 1
    canary = manifest.replace('fn capacity_manifest(', 'fn capacity_canary(')
    canary = canary.replace('{"value":530000}', '{"value":850000}')
    canary = canary.replace('{"value":354576}', '{"value":12288}')
    return assemble_program(policy_text + '\n' + receipt + manifest + canary)


def vm(function, raw, *, policy_text=None):
    if policy_text is None:
        policy_text = POLICY.read_text()
    output_bytes = (OUTPUT_BYTES if function == 'capacity_manifest' else
                    12288 if function == 'capacity_canary' else 1)
    result = reference_observation(_program(policy_text),
        {'function': function, 'arguments': [
            {'bytes_hex': raw.hex()}, {'byte_length': output_bytes, 'fill_byte': 0}]},
        ((function, 1048576),), steps=6000000, heap=16 * 1024 * 1024)
    assert result['status'] == 'returned', result
    assert result['ledger']['resources']['live_owners'] == 0, result
    assert result['ledger']['resources']['live_local_loans'] == 0, result
    return result


def expected_table(raw, rows):
    out = bytearray(OUTPUT_BYTES)
    out[608000 - PROOF:] = bytes([165]) * (OUTPUT_END - 608000)
    out[MEMBERS - PROOF:MEMBERS - PROOF + CAPACITY * ROW_BYTES] = bytes(CAPACITY * ROW_BYTES)
    struct.pack_into('<Q', out, 12 * 192 + 8, len(raw))
    for index, (name, mode, payload, _, _, absolute) in enumerate(rows):
        at = MEMBERS - PROOF + index * ROW_BYTES
        struct.pack_into('<4Q', out, at, len(name), mode, len(payload), absolute)
        out[at + 32:at + 64] = sha256(payload).digest()
        out[at + 64:at + 64 + len(name)] = name
        if name.decode() in REQUIRED:
            role = {'hia-release-set': 5, 'hia-release-build': 6, 'hia-wheel-build': 7}[name.decode()]
            struct.pack_into('<Q', out, role * 192 + 8, len(payload))
            out[role * 192 + 16:role * 192 + 48] = sha256(payload).digest()
    return bytes(out)


class NativeCollectionCapacityTests(unittest.TestCase):
    def test_declared_workspace_and_adjacent_live_tables_do_not_overlap(self):
        rows = sorted((start, start + length, name) for name, (start, length) in entry.MEMORY.items())
        for start, end, name in rows:
            self.assertGreaterEqual(start, 0, name)
            self.assertGreater(end, start, name)
            self.assertLessEqual(end, WORKSPACE, name)
        for (_, end, name), (start, _, next_name) in zip(rows, rows[1:]):
            self.assertLessEqual(end, start, (name, next_name))
        self.assertEqual(entry.MEMORY['member_records'], (MEMBERS, CAPACITY * ROW_BYTES))
        self.assertEqual(MEMBERS + CAPACITY * ROW_BYTES, 849920)
        self.assertEqual(entry.MEMORY['source_bootstrap_records'], (850000, 32 * ROW_BYTES))
        self.assertEqual(entry.MEMORY['stage_stream_records'], (880000, 8 * 432))

    def test_actual_389_member_release_receipt_is_admitted(self):
        self.assertEqual(sha256(ACTUAL_RELEASE_STDOUT).hexdigest(),
                         '65c84b21885c873d26da20a61542c54994719cf4093514c45885702cc3c9ca49')
        self.assertEqual(vm('capacity_receipt', ACTUAL_RELEASE_STDOUT)['values'], [1])

    def test_receipt_count_and_volume_boundaries(self):
        original = json.loads(ACTUAL_RELEASE_STDOUT)
        for count, accepted in ((0, 0), (1, 1), (384, 1), (389, 1), (400, 1), (401, 0), ((1 << 64) - 1, 0)):
            raw = json.dumps(dict(original, files=count), separators=(',', ':')).encode()
            with self.subTest(files=count):
                self.assertEqual(vm('capacity_receipt', raw)['values'], [accepted])
        for volumes in (0, 5, (1 << 64) - 1):
            raw = json.dumps(dict(original, volumes=volumes), separators=(',', ':')).encode()
            with self.subTest(volumes=volumes):
                self.assertEqual(vm('capacity_receipt', raw)['values'], [0])

    def test_receipt_byte_and_field_guards_are_retained(self):
        original = json.loads(ACTUAL_RELEASE_STDOUT)
        changes = ({'bytes': 63}, {'bytes': entry.PACKAGE_LIMIT + 1},
                   {'published': False}, {'source_attested': False}, {'extra': 0},
                   {'schema': 'hepta.hia.release-finalize.v1'})
        for change in changes:
            with self.subTest(change=change):
                raw = json.dumps(dict(original, **change), separators=(',', ':')).encode()
                self.assertEqual(vm('capacity_receipt', raw)['values'], [0])

    def test_complete_389_400_collections_and_every_output_byte(self):
        for partitions in ((3,), (384,), (256, 133), (384, 5), (384, 16), (100, 100, 100, 100)):
            with self.subTest(partitions=partitions):
                raw, rows = make_collection(partitions)
                members, metadata = collection_members(raw, sha256(raw).hexdigest())
                self.assertEqual(len(members), sum(partitions))
                self.assertEqual(metadata['members'], sum(partitions))
                manifest_bytes = struct.unpack_from('<Q', raw, 32)[0]
                result = vm('capacity_manifest', raw[:manifest_bytes])
                self.assertEqual(result['values'], [1])
                output = next(row for row in result['buffers'] if row['argument'] == 1)
                self.assertEqual(output['byte_length'], OUTPUT_BYTES)
                self.assertEqual(output['sha256'], sha256(expected_table(raw, rows)).hexdigest())

    def test_401_total_and_385_in_one_volume_are_rejected(self):
        for partitions in ((384, 17), (385,)):
            raw, _ = make_collection(partitions)
            with self.subTest(partitions=partitions):
                with self.assertRaises(ValueError):
                    collection_members(raw, sha256(raw).hexdigest())
                manifest_bytes = struct.unpack_from('<Q', raw, 32)[0]
                self.assertEqual(vm('capacity_manifest', raw[:manifest_bytes])['values'], [0])

    def test_old_member_base_would_corrupt_the_live_source_bootstrap_table(self):
        raw, _ = make_collection((384, 16))
        manifest_bytes = struct.unpack_from('<Q', raw, 32)[0]
        expected = sha256(bytes([165]) * 12288).hexdigest()
        original = POLICY.read_text()
        declaration = 'fn ' + _function_names()['member'] + '('
        prefix, rest = original.split(declaration, 1)
        function, suffix = rest.split('\nend\n', 1)
        self.assertEqual(function.count('{"value":696320}'), 1)
        changed = prefix + declaration + function.replace('{"value":696320}', '{"value":700000}') + '\nend\n' + suffix
        current = vm('capacity_canary', raw[:manifest_bytes], policy_text=original)
        unsafe = vm('capacity_canary', raw[:manifest_bytes], policy_text=changed)
        self.assertEqual(current['values'], [1])
        self.assertEqual(unsafe['values'], [1])
        self.assertEqual(current['buffers'][1]['sha256'], expected)
        self.assertNotEqual(unsafe['buffers'][1]['sha256'], expected)

    def test_volume_partitions_cannot_underflow_or_exceed_declared_total(self):
        raw, _ = make_collection((384, 16))
        manifest_bytes = struct.unpack_from('<Q', raw, 32)[0]
        for at, value in ((64 + 16, 1), (64 + 24, 385), (128 + 16, 0),
                          (128 + 16, 401), (128 + 24, 17), (128 + 24, 0),
                          (128 + 24, (1 << 64) - 1)):
            changed = bytearray(raw[:manifest_bytes])
            struct.pack_into('<Q', changed, at, value)
            with self.subTest(offset=at, value=value):
                self.assertEqual(vm('capacity_manifest', bytes(changed))['values'], [0])

    def test_header_domain_is_checked_before_table_population(self):
        raw, _ = make_collection((384, 16))
        manifest_bytes = struct.unpack_from('<Q', raw, 32)[0]
        for at, value in ((16, 0), (16, 5), (24, 0), (24, 401), (24, (1 << 64) - 1)):
            changed = bytearray(raw[:manifest_bytes])
            struct.pack_into('<Q', changed, at, value)
            with self.subTest(offset=at, value=value):
                self.assertEqual(vm('capacity_manifest', bytes(changed))['values'], [0])

    def test_member_must_belong_to_its_declared_volume_partition(self):
        raw, _ = make_collection((256, 133))
        manifest_bytes = struct.unpack_from('<Q', raw, 32)[0]
        changed = bytearray(raw[:manifest_bytes])
        # Row zero's short payload offset fits either volume. Its volume number
        # must still match the descriptor partition, independent of byte extent.
        struct.pack_into('<Q', changed, 64 + 2 * 64 + 24, 1)
        self.assertEqual(vm('capacity_manifest', bytes(changed))['values'], [0])

    def test_original_stage_and_package_budgets_remain_exact(self):
        self.assertEqual(entry.STAGES, (
            ('bootstrap', 360, 180, 3), ('cold', 360, 180, 3),
            ('post-bootstrap', 360, 180, 3), ('ordinary-release', 1830, 1800, 3),
            ('install', 360, None, 3), ('verify', 360, None, 3),
            ('installed-rebuild', 1830, 1800, 3), ('wheel', 3600, 3600, 3)))
        self.assertEqual(entry.PACKAGE_LIMIT, 1073872896)


if __name__ == '__main__':
    unittest.main()
