"""Current-source native contracts for the three primary release metadata programs.

The HIA files are primary source, not outputs reconstructed from historical
Python authors. Native tests opt in with a fully pinned component context;
ordinary source tests always parse and verify each current program.
"""
from hashlib import sha256
import fcntl
import json
import os
from pathlib import Path
import struct
import subprocess
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import verify_program
from tools.hia_native_adapter_binding import (
    _binding_declaration, elf_header, read_adapter_binding, verify_adapter,
)
from tools.build_hia_agent_batch_commit import verify_placement

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / 'examples/hia_bootstrap'
KINDS = {'stage': 1, 'need': 2, 'compile': 3, 'kit': 4,
         'resource': 5, 'output': 6, 'framing': 7}
CONTEXT = None
OBSERVATIONS = []
NATIVE = 'HEPTA_RELEASE_METADATA_CONTEXT' in os.environ

def pinned(ref):
    path = Path(ref['path'])
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError('canonical component input required')
    raw = path.read_bytes()
    if len(raw) != ref['bytes'] or sha256(raw).hexdigest() != ref['sha256']:
        raise ValueError('complete component input differs')
    return raw

def context():
    global CONTEXT
    if CONTEXT is None:
        raw = Path(os.environ['HEPTA_RELEASE_METADATA_CONTEXT']).read_bytes()
        if sha256(raw).hexdigest() != os.environ['HEPTA_RELEASE_METADATA_CONTEXT_SHA256']:
            raise ValueError('component context differs')
        CONTEXT = json.loads(raw)
        if CONTEXT['schema'] != 'hepta.hia.release-metadata-primary-controls.v1':
            raise ValueError('component context schema differs')
    return CONTEXT

def capture_call(label, raw, *, operation='build', seconds=30):
    cfg = context()
    image = pinned(cfg['executables'][label])
    fd = os.memfd_create('hia-release-metadata-control', os.MFD_ALLOW_SEALING)
    try:
        at = 0
        while at < len(image):
            size = os.write(fd, image[at:])
            if size <= 0:
                raise OSError('short component image write')
            at += size
        fcntl.fcntl(fd, getattr(fcntl, 'F_ADD_SEALS', 1033), 15)
        if fcntl.fcntl(fd, getattr(fcntl, 'F_GET_SEALS', 1034)) & 15 != 15:
            raise ValueError('complete native control image must be sealed')
        argv = ['/proc/self/fd/' + str(fd)] + ([] if operation is None else [operation])
        result = subprocess.run(argv, input=raw, capture_output=True,
                                env={'PATH': ''}, timeout=seconds, pass_fds=(fd,))
    finally:
        os.close(fd)
    folder = Path(cfg['observations']) / ('call-%04d' % len(OBSERVATIONS))
    folder.mkdir(mode=0o700)
    item = {'label': label, 'operation': operation, 'seconds': seconds,
            'returncode': result.returncode, 'executable': cfg['executables'][label]}
    for name, data in (('stdin', raw), ('stdout', result.stdout), ('stderr', result.stderr)):
        path = folder / (name + '.bin')
        with path.open('xb') as stream:
            stream.write(data)
        item[name] = {'path': str(path), 'bytes': len(data), 'sha256': sha256(data).hexdigest()}
    OBSERVATIONS.append(item)
    return result

def invoke_case(case, label, raw, *, refused=False, seconds=30):
    result = capture_call(label, raw, seconds=seconds)
    case.assertEqual(result.stderr, b'')
    if refused:
        case.assertNotEqual(result.returncode, 0)
        case.assertEqual(result.stdout, b'')
    else:
        case.assertEqual(result.returncode, 0)
    return result.stdout

def member_records(table):
    lines = table.decode('ascii').splitlines()
    header = lines[0].split('\t')
    if header != ['members', str(len(lines) - 1)] or not table.endswith(b'\n'):
        raise ValueError('complete member table required')
    result = []
    for line in lines[1:]:
        name, packer, *sources = line.split('\t')
        values = [name, packer]
        for value in sources:
            alias, logical = value.split('=', 1)
            values.extend((alias, logical))
        result.append(values)
    return result

def member_wire(records):
    out = bytearray(struct.pack('<8sQ', b'HIARLST1', len(records)))
    for values in records:
        out.append(len(values))
        for value in values:
            raw = value.encode('ascii')
            out.append(len(raw))
            out.extend(raw)
    return bytes(out)

STAGE_TABLE = b'\n'.join((
    b'HIASTG01\t2\t2',
    b'stage\t1\tfirst',
    b'compile\t1\tprimary\tinput.hepta\tinput.hepta',
    b'kit\t1\tpolicy.hepta\tpacker.hepta',
    b'output\t1\thia-first',
    b'framing\t1\t0\tHIAFIX01\tfixture',
    b'stage\t2\tsecond',
    b'need\t2\t1\thia-first',
    b'compile\t2\tprimary\tinput.hepta\tinput.hepta',
    b'kit\t2\tpolicy.hepta\tpacker.hepta',
    b'output\t2\thia-second',
    b'framing\t2\t0\tHIAFIX02\tfixture',
    b'',
))

def manifest_frame(parts):
    return struct.pack('<8s9Q', b'HIACMF01', *map(len, parts)) + b''.join(parts)

class ReleaseMetadataPrimarySourceTests(unittest.TestCase):
    def verify_source(self, name, schema):
        document = assemble_program((SOURCES / name).read_bytes()).as_dict()
        self.assertEqual(document['schema'], schema)
        verify_program(document)

    def test_member_planner_current_source(self):
        self.verify_source('source_release_member_plan.hepta', 'hepta.hia.program.v9')

    def test_stage_planner_current_source(self):
        self.verify_source('source_release_stage_plan.hepta', 'hepta.hia.program.v8')

    def test_compiler_manifest_current_source(self):
        self.verify_source('source_compiler_manifest.hepta', 'hepta.hia.program.v9')

@unittest.skipUnless(NATIVE, 'requires complete pinned native component context')
class ReleaseMemberPlanCurrentNativeTests(unittest.TestCase):
    def invoke(self, raw, *, refused=False):
        return invoke_case(self, 'member', raw, refused=refused, seconds=120)

    def test_current_selected_members_and_first_use_schedule(self):
        table = pinned(context()['member_table'])
        records = member_records(table)
        self.assertEqual(len(records), context()['selected_members'])
        expected = member_wire(records)
        self.assertEqual(self.invoke(table), expected)
        first = {}
        owners = [first.setdefault(row[1], i) for i, row in enumerate(records)]
        self.assertGreater(len(first), 1)
        self.assertLess(len(first), len(records))
        reply = struct.pack('<8sQ', b'HIARUSE1', len(owners)) + struct.pack('<' + 'Q' * len(owners), *owners)
        self.assertEqual(self.invoke(expected), reply)

    def test_member_records_and_schedule_reject_incomplete_or_ambiguous_inputs(self):
        table = pinned(context()['member_table'])
        lines = table.splitlines(keepends=True)
        records = member_records(table)
        wire = member_wire(records)
        duplicate_alias = lines[1].rstrip(b'\n') + b'\t' + lines[1].split(b'\t')[2].rstrip(b'\n') + b'\n'
        path = records[0][3].encode()
        malformed = (
            table[:-1], table + b'\0', b''.join(lines[:-1]),
            table.replace(lines[3], lines[2], 1),
            table.replace(lines[1], duplicate_alias, 1),
            table.replace(b'=' + path, b'=../outside.hepta', 1),
            wire[:-1], wire + b'x', wire[:16] + b'\x01' + wire[17:],
        )
        self.assertEqual(len(set(malformed)), len(malformed))
        for raw in malformed:
            with self.subTest(sha256=sha256(raw).hexdigest()):
                self.invoke(raw, refused=True)

@unittest.skipUnless(NATIVE, 'requires complete pinned native component context')
class ReleaseStageCurrentNativeTests(unittest.TestCase):
    def invoke(self, raw, *, refused=False):
        return invoke_case(self, 'stage', raw, refused=refused)

    def test_explicit_text_plan_preserves_all_ordered_records(self):
        stages, outputs, records = decode_plan(self.invoke(STAGE_TABLE))
        rows = [line.split('\t') for line in STAGE_TABLE.decode('ascii').splitlines()[1:]]
        self.assertEqual((stages, outputs), (2, 2))
        self.assertEqual(records, [(KINDS[r[0]], int(r[1]), r[2:]) for r in rows])

    def test_text_plan_rejects_bad_counts_dependencies_aliases_and_paths(self):
        malformed = (
            STAGE_TABLE[:-1], STAGE_TABLE + b'\0', STAGE_TABLE.replace(b'\t2\t2\n', b'\t2\t3\n', 1),
            STAGE_TABLE.replace(b'stage\t2\t', b'stage\t3\t', 1),
            STAGE_TABLE.replace(b'need\t2\t1\t', b'need\t2\t2\t', 1),
            STAGE_TABLE.replace(b'need\t2\t1\thia-first', b'need\t2\t1\thia-missing', 1),
            STAGE_TABLE.replace(b'output\t2\thia-second', b'output\t2\thia-first', 1),
            STAGE_TABLE.replace(b'input.hepta\n', b'../input.hepta\n', 1),
            STAGE_TABLE.replace(b'kit\t1\t', b'unknown\t1\t', 1),
            STAGE_TABLE.replace(b'framing\t1\t0\tHIAFIX01\tfixture\n', b'', 1),
            STAGE_TABLE.replace(b'framing\t2\t0\tHIAFIX02\tfixture\n', b'', 1),
        )
        self.assertEqual(len(set(malformed)), len(malformed))
        for raw in malformed:
            with self.subTest(sha256=sha256(raw).hexdigest()):
                self.invoke(raw, refused=True)

@unittest.skipUnless(NATIVE, 'requires complete pinned native component context')
class ReleaseCompilerManifestCurrentNativeTests(unittest.TestCase):
    def invoke(self, raw, *, refused=False):
        return invoke_case(self, 'manifest', raw, refused=refused, seconds=120)

    def parts(self):
        return [pinned(ref) for ref in context()['manifest_parts']]

    def test_exact_current_native_compiler_manifest(self):
        expected = pinned(context()['compiler_manifest'])
        actual = self.invoke(manifest_frame(self.parts()))
        self.assertEqual(actual, expected)
        self.assertEqual(json.loads(actual), json.loads(expected))

    def test_manifest_refuses_bad_shape_and_each_changed_compiler_input(self):
        parts = self.parts()
        packet = manifest_frame(parts)
        for raw in (packet[:-1], packet + b'x', b'bad-head' + packet[8:]):
            self.invoke(raw, refused=True)
        for slot in (1, 2, 3, 4, 6, 7, 8):
            changed = list(parts)
            changed[slot] = bytes([changed[slot][0] ^ 1]) + changed[slot][1:]
            with self.subTest(slot=slot):
                self.invoke(manifest_frame(changed), refused=True)


def decode_plan(raw):
    magic, stages, count, outputs = struct.unpack_from('<8s3Q', raw)
    if magic != b'HIASTP01':
        raise ValueError('wrong stage plan magic')
    at, records = 32, []
    for _ in range(count):
        kind, stage, fields = struct.unpack_from('<3Q', raw, at)
        at += 24
        values = []
        for _ in range(fields):
            size, = struct.unpack_from('<Q', raw, at)
            at += 8
            value = raw[at:at + size]
            if len(value) != size:
                raise ValueError('truncated plan')
            values.append(value.decode('ascii'))
            at += size
        records.append((kind, stage, values))
    if at != len(raw):
        raise ValueError('trailing plan bytes')
    return stages, outputs, records

def frame_request(stage, operation, ordinal, parts, *, auxiliary=0):
    return (struct.pack('<8s5Q', b'HIASTF01', stage, operation, ordinal, auxiliary, len(parts))
            + b''.join(struct.pack('<Q', len(part)) + part for part in parts))

FRAME_CASES = (
    (2, 1, 1, 1, b'HIACTPT1', 'ordinal'),
    (2, 2, 0, 3, b'HIACTAD1', 'lengths'),
    (2, 3, 2, 1, b'HIASQAD1', 'ordinal'),
    (2, 4, 58, 1, b'HIACTIM1', 'ordinal'),
    (2, 5, 0, 23, b'HIACTLK1', 'lengths'),
    (4, 1, 8, 4, b'HIAHLM01', 'helper'),
    (5, 1, 24, 2, b'HIAAWFL1', 'store'),
    (5, 2, 0, 7, b'HIAAWBN1', 'store'),
    (5, 2, 1, 6, b'HIAAWBN1', 'store'),
    (5, 2, 2, 6, b'HIAAWBN1', 'store'),
    (5, 2, 3, 7, b'HIAAWBN1', 'store'),
    (5, 3, 0, 5, b'HIAAWMF1', 'store'),
    (5, 4, 0, 5, b'HIAAWR01', 'store'),
    (6, 1, 0, 15, b'HIAAGS01', 'lengths'),
    (7, 1, 4, 1, b'HIARDIN1', 'ordinal'),
    (7, 2, 0, 8, b'HIARDLK1', 'lengths'),
    (8, 1, 0, 10, b'HIAOCM01', 'lengths'),
    (8, 2, 0, 1, b'HIAORUN1', 'lengths'),
    (9, 1, 4, 1, b'HIASQAD1', 'ordinal'),
    (9, 2, 9, 1, b'HIASQUN1', 'ordinal'),
    (9, 3, 32, 1, b'HIASQCP1', 'ordinal'),
    (9, 4, 33, 1, b'HIANMPK1', 'ordinal'),
    (9, 5, 11, 1, b'HIASQPR1', 'ordinal'),
    (9, 6, 35, 1, b'HIAPGIM1', 'ordinal'),
    (9, 7, 0, 3, b'HIASQLK1', 'lengths'),
    (9, 8, 0, 2, b'HIANMLK1', 'lengths'),
    (9, 9, 0, 12, b'HIASQPL1', 'lengths'),
    (9, 10, 0, 4, b'HIAPGLK3', 'lengths'),
    (10, 1, 1, 1, b'HIASQAD1', 'ordinal'),
    (10, 2, 38, 1, b'HIAMGIS1', 'ordinal'),
    (10, 3, 17, 2, b'HIAMGEL1', 'pinned'),
    (10, 3, 23, 2, b'HIAMGEL1', 'pinned'),
    (10, 4, 0, 5, b'HIAMGPL1', 'lengths'),
    (10, 5, 0, 6, b'HIAMGCL1', 'lengths'),
)

def binding_source(source, stub, holes):
    raw = sha256(source).digest() + sha256(stub).digest()
    raw += struct.pack('<' + 'Q' * (1 + len(holes)), len(stub), *holes)
    words = struct.unpack('<' + 'Q' * (9 + len(holes)), raw)
    return render_assembly({'schema': 'hepta.hia.program.v8', 'module': 'binding_fixture',
                            'functions': [_binding_declaration(words)]}).encode('ascii')

def adapter_fixture(code=b'first-image-body-and-second-entry', entries=(0, 5),
                    instructions=(b'\xe8', b'\xe8'), source=b'fixed adapter source\n', size=64):
    holes = (10, 30)
    stub = bytearray(b'\x90' * size)
    for hole, instruction in zip(holes, instructions, strict=True):
        stub[hole - len(instruction):hole] = instruction
        stub[hole:hole + 4] = bytes(4)
    packer = binding_source(source, stub, holes)
    linked = bytearray(stub)
    for hole, entry in zip(holes, entries, strict=True):
        struct.pack_into('<i', linked, hole, size + entry - hole - 4)
    header = bytearray(elf_header())
    struct.pack_into('<2Q', header, 96, len(header) + size + len(code), len(header) + size + len(code))
    return bytes(header + linked + code), code, packer, source

def instruction_packet(instructions):
    return b''.join(struct.pack('<Q', len(raw)) + raw for raw in instructions)

def check_packet(mode, calls, pieces):
    return (struct.pack('<8s4Q', b'HIASTC01', mode, calls, len(pieces), 0)
            + b''.join(struct.pack('<Q', len(part)) + part for part in pieces))

def adapter_pieces(fixture, entries=(0, 5), instructions=(b'\xe8', b'\xe8')):
    binary, code, packer, source = fixture
    return [binary, code, packer, source, struct.pack('<' + 'Q' * len(entries), *entries),
            instruction_packet(instructions)]

def test_all_thirty_native_frame_operations_match_existing_wire_abis(self):
        seen = set()
        for stage, op, ordinal, count, magic, layout in FRAME_CASES:
            seen.add((stage, op))
            parts = [bytes([65 + i % 26]) * (i + 3) for i in range(count)]
            if layout == 'pinned':
                parts[1] = sha256(parts[0]).digest()
            if layout == 'ordinal':
                expected = struct.pack('<8sQQ', magic, ordinal, len(parts[0])) + parts[0]
            elif layout == 'helper':
                expected = struct.pack('<8s5Q', magic, ordinal, *map(len, parts)) + b''.join(parts)
            elif layout == 'store':
                expected = (struct.pack('<8s3Q', magic, ordinal, len(parts[0]), count - 1)
                            + struct.pack('<' + 'Q' * (count - 1), *map(len, parts[1:]))
                            + b''.join(parts))
            elif layout == 'pinned':
                expected = struct.pack('<8sQQ', magic, ordinal, len(parts[0])) + parts[1] + parts[0]
            else:
                expected = struct.pack('<8s' + 'Q' * count, magic, *map(len, parts)) + b''.join(parts)
            with self.subTest(stage=stage, operation=op, ordinal=ordinal):
                self.assertEqual(self.invoke(frame_request(stage, op, ordinal, parts)), expected)
                self.invoke(frame_request(stage, op, ordinal, parts, auxiliary=1), refused=True)
        self.assertEqual(len(seen), 30)

ReleaseStageCurrentNativeTests.test_all_thirty_native_frame_operations_match_existing_wire_abis = test_all_thirty_native_frame_operations_match_existing_wire_abis
del test_all_thirty_native_frame_operations_match_existing_wire_abis

def test_unknown_roles_and_incomplete_frames_publish_nothing(self):
        valid = frame_request(4, 1, 1, [b'source', b'image', b'selfhost', b'compiler'])
        for wire in (valid[:-1], valid + b'x', valid[:48] + struct.pack('<Q', (1 << 64) - 1),
                     frame_request(4, 1, 0, [b'x'] * 4), frame_request(4, 1, 9, [b'x'] * 4),
                     frame_request(3, 1, 0, [b'x']), frame_request(1, 1, 0, [b'x']),
                     frame_request(10, 3, 19, [b'x', b'y' * 32]),
                     frame_request(10, 3, 20, [b'x', b'y' * 31]),
                     frame_request(5, 2, 0, [b'x'] * 6), frame_request(9, 9, 0, [b'x'] * 11)):
            with self.subTest(sha256=sha256(wire).hexdigest()):
                self.invoke(wire, refused=True)

ReleaseStageCurrentNativeTests.test_unknown_roles_and_incomplete_frames_publish_nothing = test_unknown_roles_and_incomplete_frames_publish_nothing
del test_unknown_roles_and_incomplete_frames_publish_nothing

@unittest.skipUnless(NATIVE, 'requires complete pinned native component context')
class ReleaseAdapterBindingCurrentNativeTests(unittest.TestCase):
    def invoke(self, mode, calls, pieces, *, accepted=True):
        raw = check_packet(mode, calls, pieces)
        result = invoke_case(self, 'stage', raw, refused=not accepted)
        if accepted:
            self.assertEqual(result, struct.pack('<8s3Q', b'HIASTOK1', mode, calls, len(pieces[0])))

    def assert_adapter_result(self, pieces, *, accepted):
        binary, code, packer, source, raw_entries, raw_instructions = pieces
        entries = struct.unpack('<' + 'Q' * (len(raw_entries) // 8), raw_entries)
        at, instructions = 0, []
        while at < len(raw_instructions):
            n, = struct.unpack_from('<Q', raw_instructions, at)
            at += 8
            instructions.append(raw_instructions[at:at + n])
            at += n
        def original():
            binding = read_adapter_binding(packer, source, calls=len(entries))
            verify_adapter(binary, code, binding, entries=entries, instructions=instructions)
        if accepted:
            original()
        else:
            with self.assertRaises((ValueError, KeyError, struct.error)):
                original()
        self.invoke(2, len(entries), pieces, accepted=accepted)

    def test_source_hash_padding_and_zeroed_relocation_digest_match_original(self):
        for n in (0, 1, 55, 56, 63, 64, 65, 128, 257):
            with self.subTest(source_bytes=n):
                fixture = adapter_fixture(source=bytes((i * 37) & 255 for i in range(n)))
                self.assert_adapter_result(adapter_pieces(fixture), accepted=True)

    def test_changed_envelope_image_opcode_displacement_and_adapter_are_rejected(self):
        original = adapter_pieces(adapter_fixture())
        for offset in (0, 24, 68, 96, 104, 176 + 9, 176 + 10, 176 + 40, len(original[0]) - 1):
            pieces = list(original)
            binary = bytearray(pieces[0])
            binary[offset] ^= 1
            pieces[0] = bytes(binary)
            with self.subTest(binary_offset=offset):
                self.assert_adapter_result(pieces, accepted=False)
        pieces = list(original)
        pieces[3] += b'mutated'
        self.assert_adapter_result(pieces, accepted=False)
        pieces = list(original)
        pieces[2] = pieces[2].replace(b'word0:u64', b'wrong0:u64', 1)
        self.assert_adapter_result(pieces, accepted=False)

    def test_overlapping_relocations_preserve_the_original_clear_order(self):
        holes, size = (10, 13), 64
        stub = bytearray(b'\x90' * size)
        stub[9] = 0xe8
        stub[10:17] = bytes(7)
        source = b'overlapping relocation fixture'
        packer = binding_source(source, stub, holes)
        body = bytearray(stub)
        struct.pack_into('<I', body, 10, 0x00e80000)
        struct.pack_into('<I', body, 13, 256)
        code = b'x'
        header = bytearray(elf_header())
        struct.pack_into('<2Q', header, 96, 176 + size + 1, 176 + size + 1)
        entries = (0x00e80000 - (size - 10 - 4), 256 - (size - 13 - 4))
        fixture = bytes(header + body + code), code, packer, source
        self.assert_adapter_result(adapter_pieces(fixture, entries=entries), accepted=False)

    def test_alignment_placement_and_instruction_bytes_match_original(self):
        parts = {'a': b'abc', 'b': b'next-image'}
        code = parts['a'] + bytes(5) + parts['b']
        binary, _, packer, source = adapter_fixture(code, entries=(0, 8),
                                                   instructions=(b'\xe9', b'\xe8'))
        binding = read_adapter_binding(packer, source, calls=2)
        verify_placement(binary, binding, parts, instructions=(b'\xe9', b'\xe8'))
        pieces = [binary, packer, source, instruction_packet((b'\xe9', b'\xe8')), *parts.values()]
        self.invoke(3, 2, pieces)
        damaged = bytearray(binary)
        damaged[176 + 64 + 3] = 1
        with self.assertRaises(ValueError):
            verify_placement(bytes(damaged), binding, parts, instructions=(b'\xe9', b'\xe8'))
        self.invoke(3, 2, [bytes(damaged), *pieces[1:]], accepted=False)

    def test_private_entry_is_derived_from_the_second_real_displacement(self):
        code = b'first-entry--' + bytes.fromhex('f7c2ff0100007409') + b'private-entry-body'
        fixture = adapter_fixture(code, entries=(0, 13))
        self.assert_adapter_result(adapter_pieces(fixture, entries=(0, 13)), accepted=True)
        self.invoke(4, 2, list(fixture))
        bad_code = code[:13] + b'FAILURE!' + code[21:]
        bad = adapter_fixture(bad_code, entries=(0, 13))
        self.assert_adapter_result(adapter_pieces(bad, entries=(0, 13)), accepted=True)
        self.invoke(4, 2, list(bad), accepted=False)

    def test_private_entry_requires_every_current_bounded_recursion_guard_byte(self):
        guard = bytes.fromhex('f7c2ff0100007409')
        for offset in range(len(guard)):
            changed = bytearray(guard)
            changed[offset] ^= 1
            fixture = adapter_fixture(b'first-entry--' + changed + b'private-entry-body', entries=(0, 13))
            self.assert_adapter_result(adapter_pieces(fixture, entries=(0, 13)), accepted=True)
            with self.subTest(guard_offset=offset):
                self.invoke(4, 2, list(fixture), accepted=False)
        for prefix in (bytes.fromhex('554889e5'), *[guard[:n] for n in range(8)]):
            fixture = adapter_fixture(b'first-entry--' + prefix, entries=(0, 13))
            self.assert_adapter_result(adapter_pieces(fixture, entries=(0, 13)), accepted=True)
            with self.subTest(stale_or_truncated_guard=prefix.hex()):
                self.invoke(4, 2, list(fixture), accepted=False)

    def test_bad_checker_shape_fails_before_any_receipt(self):
        pieces = adapter_pieces(adapter_fixture())
        self.invoke(2, 1, pieces, accepted=False)
        self.invoke(3, 2, pieces[:5], accepted=False)
        self.invoke(4, 1, list(adapter_fixture()), accepted=False)
        self.invoke(1, 1, [b'not-an-ELF', b'image'], accepted=False)


if __name__ == '__main__':
    unittest.main()
