"""Pure data checks of private final-image relationships, using synthetic ELF.

These trapping fixture bodies are never run and are not native-producer data.
The real current packets bind types, counts, frame prefixes and import calls.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha1, sha256
import importlib.util
import json
from pathlib import Path
import struct
import sys
import time
import types
import unittest


ROOT = Path(__file__).resolve().parents[1]
PACKETS = ROOT.parents[1] / 'source-cut002'
PACKET_READER = ROOT / 'hepta/hia_core_private_module_packet.py'
OBJECT_READER = ROOT / 'hepta/hia_core_private_elf.py'
IMAGE_READER = ROOT / 'hepta/hia_core_private_image.py'
OBJECT_FIXTURES = ROOT / 'tests/test_hia_core_private_elf.py'
INPUTS = {}
packet = elf = image = fixture = None


def _stamp(path):
    stat = path.stat()
    return tuple(getattr(stat, 'st_' + key) for key in
                 ('dev', 'ino', 'mode', 'nlink', 'uid', 'gid', 'size', 'mtime_ns', 'ctime_ns'))


def _read(path):
    path = path.resolve()
    before = _stamp(path)
    raw = path.read_bytes()
    if before != _stamp(path) or len(raw) != before[6]:
        raise ValueError('input changed during complete read: ' + str(path))
    row = {'path': str(path), 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
           'git_blob_sha1': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest(),
           'identity': before}
    previous = INPUTS.get(str(path))
    if previous is not None and previous != row:
        raise ValueError('input changed across complete reads: ' + str(path))
    INPUTS[str(path)] = row
    return raw


def _load_data_modules():
    global packet, elf, image, fixture
    namespace = types.ModuleType('_private_image_data_controls')
    namespace.__path__ = []
    sys.modules[namespace.__name__] = namespace
    selected = (('hia_core_private_module_packet', PACKET_READER), ('hia_core_private_elf', OBJECT_READER),
                ('hia_core_private_image', IMAGE_READER), ('object_data_fixture_helpers', OBJECT_FIXTURES))
    loaded = []
    for name, path in selected:
        spec = importlib.util.spec_from_loader(namespace.__name__ + '.' + name, loader=None)
        module = importlib.util.module_from_spec(spec)
        module.__file__ = str(path.resolve())
        sys.modules[spec.name] = module
        exec(compile(_read(path), str(path), 'exec'), module.__dict__)
        loaded.append(module)
    packet, elf, image, fixture = loaded
    fixture.packet, fixture.elf = packet, elf


def _link_wire(objects, entry):
    name = entry.encode('ascii')
    return (struct.pack('<8s3Q', b'HIACPL01', len(objects), len(name), 1) + name
            + b''.join(struct.pack('<Q', len(raw)) + raw for raw in objects))


def _synthetic_image(module_packets, entry=('tiny', 'f0')):
    modules = tuple(packet.decode_packet(raw) for raw in module_packets)
    objects_with_meta = tuple(fixture._object(raw) for raw in module_packets)
    objects = tuple(value[0] for value in objects_with_meta)
    offset, placements, defined = 256, [], {}
    for module, (raw, info) in zip(modules, objects_with_meta):
        offset += (-offset) % 16
        placements.append((offset, module, info))
        functions = {function.name: function for function in module.functions}
        for name in module.exports:
            start, size, _ = info['locations'][name]
            signature = functions[name].signature(module.module)
            defined[signature.private_symbol()] = (offset + start, size, signature)
        offset += info['text_size']
    code_end = offset
    size = (code_end + 4095) // 4096 * 4096
    data = bytearray(size + 256)
    fields = []
    for raw, (at, module, info) in zip(objects, placements):
        data[at:at + info['text_size']] = raw[64:64 + info['text_size']]
        for relative, index in info['relocations']:
            imported = module.imports[index - 2 - len(module.exports)]
            target = defined[imported.signature.private_symbol()][0]
            # Independently spell the E8 next-instruction address relation.
            displacement = target - ((at + relative - 1) + 5)
            struct.pack_into('<i', data, at + relative, displacement)
            fields.append((at + relative, target, displacement))
    signature = next(function.signature(module.module) for module in modules
                     for function in module.functions if (module.module, function.name) == entry)
    name = signature.private_symbol()
    start, extent, _ = defined[name]
    struct.pack_into('<16sHHIQQQIHHHHHH', data, 0, b'\x7fELF\x02\x01\x01' + bytes(9),
                     2, 62, 1, 0x400000 + 232, 64, 0, int.from_bytes(b'HCP1', 'little'), 64, 56, 3, 0, 0, 0)
    headers = ((1, 5, 0, 0x400000, 0x400000, code_end, code_end, 4096),
               (1, 6, size, 0x400000 + size, 0x400000 + size, 0, 0, 4096),
               (0x6474e551, 6, 0, 0, 0, 0, 0, 16))
    for index, header in enumerate(headers):
        struct.pack_into('<IIQQQQQQ', data, 64 + index * 56, *header)
    data[232:234] = b'\x0f\x0b'
    codes = {'u64': 1, 'usize': 2, 'u32': 3, 'u8': 4, 'bool': 5, 'readbuf': 6, 'mutbuf': 7}
    types = tuple(codes[value] for value in signature.parameters)
    words = (1, size, 232, start, extent, 256, code_end, len(types), 16, codes[signature.result], 14,
             *types, *([0] * (16 - len(types))), int.from_bytes(b'HCP1', 'little'), 3221225728, 256, 1)
    struct.pack_into('<8s31Q', data, size, b'HIACPAB1', *words)
    return bytes(data), _link_wire(objects, name), {'placements': placements, 'image_size': size,
                                                   'code_end': code_end, 'entry': name, 'entry_offset': start,
                                                   'entry_size': extent, 'fields': fields, 'objects': objects}


def _patch(raw, at, value, fmt='<Q'):
    changed = bytearray(raw)
    struct.pack_into(fmt, changed, at, value)
    return bytes(changed)


class CompleteCurrentInterfaces(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.modules = tuple(_read(PACKETS / (name + '.packet')) for name in ('core_library', 'core_entry'))

    def test_real_current_workspace_relocates_all_889_declared_calls_in_both_object_orders(self):
        for modules, sign in ((self.modules, -1), (self.modules[::-1], 1)):
            raw, wire, meta = _synthetic_image(modules, ('core_entry', 'f0'))
            result = image.decode_private_image(raw, wire, modules,
                                                expected_sha256=sha256(raw).hexdigest(),
                                                expected_link_sha256=sha256(wire).hexdigest())
            self.assertEqual(len(result.placements), 2)
            self.assertEqual(len(result.relocations), 889)
            self.assertTrue(all(record.signed_displacement * sign > 0 for record in result.relocations))
            self.assertEqual(result.entry_signature.parameters, ('readbuf', 'mutbuf', 'mutbuf'))
            self.assertEqual(result.entry_signature.result, 'u32')
            self.assertEqual(result.entry_offset, meta['entry_offset'])
            self.assertEqual(result.entry_size, meta['entry_size'])
            self.assertEqual(result.image_size + 256, len(raw))
            self.assertEqual(result.initial_live_budget, 3221225728)
            self.assertFalse(result.source_body_equivalence_proved)
            self.assertFalse(result.native_qualified)


class ImageBoundaryControls(unittest.TestCase):
    def setUp(self):
        provider = fixture._frame(b'hia-asm.v1 hepta.hia.program.v9 other\n' + fixture._body(name='f90'),
                                  module='other', exports=('f90',))
        consumer = fixture._tiny((('f7', 'other', 'f90', ('u64',), 'u64'),), ('f7',))
        self.modules = (provider, consumer)
        self.raw, self.wire, self.meta = _synthetic_image(self.modules)
        image.decode_private_image(self.raw, self.wire, self.modules)

    def refused(self, raw=None, wire=None, modules=None, reason=None):
        context = self.assertRaisesRegex(image.PrivateImageError, reason) if reason else self.assertRaises(image.PrivateImageError)
        with context:
            image.decode_private_image(self.raw if raw is None else raw, self.wire if wire is None else wire,
                                       self.modules if modules is None else modules)

    def test_complete_image_and_link_packet_identities_are_independent(self):
        for keywords in ({'expected_sha256': '0' * 64}, {'expected_link_sha256': '0' * 64},
                         {'expected_sha256': sha256(self.raw).hexdigest().upper()}):
            with self.assertRaises(image.PrivateImageError):
                image.decode_private_image(self.raw, self.wire, self.modules, **keywords)
        for data in (bytearray(self.raw), memoryview(self.raw), b'', self.raw + bytes(8 << 20)):
            self.refused(raw=data)
        for wire in (bytearray(self.wire), memoryview(self.wire), b'', self.wire + bytes(8 << 20)):
            self.refused(wire=wire)

    def test_link_magic_version_count_names_and_complete_object_frames_are_strict(self):
        for at, value in ((8, 0), (8, 65), (8, 1), (16, 0), (16, 513), (24, 0), (24, 2)):
            self.refused(wire=_patch(self.wire, at, value))
        self.refused(wire=b'HIALINK1' + self.wire[8:])
        for raw in (self.wire[:31], self.wire[:32], self.wire[:-1], self.wire + b'\0'):
            self.refused(wire=raw)
        length = 32 + len(self.meta['entry'])
        for size in (0, 63, (1 << 64) - 1):
            self.refused(wire=_patch(self.wire, length, size))
        hostile_name = bytearray(self.wire)
        hostile_name[32] = 255
        self.refused(wire=bytes(hostile_name), reason='not ASCII')
        hostile_name[32] = ord('x')
        self.refused(wire=bytes(hostile_name), reason='entry is not a defined')

    def test_input_module_pairs_are_exact_and_every_import_including_unused_resolves(self):
        for modules in ((), self.modules[:1], list(self.modules), self.modules[::-1],
                        (bytearray(self.modules[0]), self.modules[1])):
            self.refused(modules=modules)
        unused = fixture._tiny((('f7', 'missing', 'f90', ('u64',), 'u64'),))
        raw, wire, _ = _synthetic_image((unused,))
        self.refused(raw, wire, (unused,), 'no provider')
        duplicated = (self.modules[1], self.modules[0], self.modules[1])
        raw, wire, _ = _synthetic_image(duplicated)
        self.refused(raw, wire, duplicated, 'duplicate module')

    def test_interface_mismatch_cannot_resolve_by_module_and_symbol_without_full_type(self):
        consumer = self.modules[1]
        provider = fixture._frame(b'hia-asm.v1 hepta.hia.program.v9 other\n'
                                  + fixture._body(name='f90', params='v0:bool,v1:u64', terminal='ret(v1)'),
                                  module='other', exports=('f90',))
        # Preserve the valid image and replace just the complete declared object
        # and corresponding source packet with a different typed provider.
        replacement, _ = fixture._object(provider)
        wire = _link_wire((replacement, self.meta['objects'][1]), self.meta['entry'])
        self.refused(wire=wire, modules=(provider, consumer), reason='no provider')

    def test_every_final_elf_header_and_program_header_byte_is_checked(self):
        for at in range(232):
            raw = bytearray(self.raw)
            raw[at] ^= 1
            with self.subTest(at=at):
                self.refused(bytes(raw), reason='ELF or program headers')

    def test_os_entry_has_only_ud2_and_zero_padding_with_no_budget_reset_wrapper(self):
        for at in range(232, 256):
            raw = bytearray(self.raw)
            raw[at] ^= 1
            self.refused(bytes(raw), reason='process entry must be UD2')
        raw = bytearray(self.raw)
        raw[232:237] = b'\xba\x00\x01\x00\xc0'
        self.refused(bytes(raw), reason='without a public wrapper')

    def test_all_descriptor_words_including_unused_types_and_budget_are_exact(self):
        start = self.meta['image_size']
        for index in range(32):
            at = start + index * 8
            old = struct.unpack_from('<Q', self.raw, at)[0]
            self.refused(_patch(self.raw, at, old ^ 1), reason='complete private ABI descriptor')
        for budget in (0, 256, 511, 3221225727, 3221225729, (1 << 64) - 1):
            self.refused(_patch(self.raw, start + 232, budget), reason='fixed budget')
        self.refused(_patch(self.raw, start + 64, 17), reason='descriptor')

    def test_complete_descriptor_supports_bool_and_multiple_logical_borrows(self):
        params = 'v0:bool,v1:readbuf,v2:mutbuf,v3:mutbuf,v4:u64'
        module = fixture._tiny(bodies=fixture._body(params=params, terminal='ret(v4)'))
        raw, wire, _ = _synthetic_image((module,))
        result = image.decode_private_image(raw, wire, (module,))
        self.assertEqual(result.entry_signature.parameters, ('bool', 'readbuf', 'mutbuf', 'mutbuf', 'u64'))
        self.assertEqual(struct.unpack_from('<5Q', raw, result.descriptor_offset + 96), (5, 6, 7, 7, 1))
        self.assertFalse(result.borrowed_authority_proved)

    def test_only_the_four_declared_relocation_bytes_may_change_inside_each_object_text(self):
        fields = {offset + index for offset, _, _ in self.meta['fields'] for index in range(4)}
        for start, _, info in self.meta['placements']:
            for at in (start, start + 11, start + 22, start + 30, start + info['text_size'] - 1):
                self.assertNotIn(at, fields)
                raw = bytearray(self.raw)
                raw[at] ^= 1
                self.refused(bytes(raw), reason='placed text differs')

    def test_pc_relative_field_uses_target_minus_field_minus_four_exactly_once(self):
        self.assertEqual(len(self.meta['fields']), 1)
        field, target, displacement = self.meta['fields'][0]
        self.assertEqual(displacement, target - field - 4)
        self.assertLess(displacement, 0)
        self.assertEqual(struct.unpack_from('<i', self.raw, field)[0], displacement)
        for value in (0, displacement - 4, displacement + 4, target - field, displacement + 1):
            self.refused(_patch(self.raw, field, value, '<i'), reason='exact declared S-P-4')

    def test_object_alignment_and_final_page_padding_are_zero_and_fully_consumed(self):
        intervals, cursor = [], 256
        for start, _, info in self.meta['placements']:
            intervals.append((cursor, start))
            cursor = start + info['text_size']
        intervals.append((cursor, self.meta['image_size']))
        self.assertTrue(any(end > start for start, end in intervals[:-1]))
        for start, end in intervals:
            if end > start:
                for at in {start, end - 1}:
                    data = bytearray(self.raw)
                    data[at] = 1
                    self.refused(bytes(data), reason='padding is not zero')
        for raw in (self.raw[:-1], self.raw + b'\0', self.raw[:-256], self.raw + bytes(4096)):
            self.refused(raw)

    def test_mutated_link_object_cannot_be_hidden_by_an_unchanged_final_image(self):
        objects = list(self.meta['objects'])
        changed = bytearray(objects[0])
        first = self.meta['placements'][0][2]
        changed[64 + first['text_size'] - 1] ^= 1
        objects[0] = bytes(changed)
        wire = _link_wire(objects, self.meta['entry'])
        self.refused(wire=wire, reason='placed text differs')

    def test_input_object_is_independently_revalidated_before_final_comparison(self):
        objects = list(self.meta['objects'])
        objects[1] = _patch(objects[1], 48, 0, '<I')
        self.refused(wire=_link_wire(objects, self.meta['entry']), reason='link input refused')

    def test_structural_byte_agreement_has_no_execution_or_ownership_claim(self):
        result = image.decode_private_image(self.raw, self.wire, self.modules)
        self.assertTrue(result.declared_text_byte_relationships_checked)
        self.assertFalse(result.all_text_instructions_decoded)
        self.assertFalse(result.source_body_equivalence_proved)
        self.assertFalse(result.borrowed_authority_proved)
        self.assertFalse(result.native_qualified)

    def test_image_reader_has_only_stdlib_and_independent_data_reader_dependencies(self):
        tree = ast.parse(_read(IMAGE_READER))
        imported = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        self.assertEqual(imported, {'__future__', 'dataclasses', 'hashlib',
                                    'hia_core_private_module_packet', 'hia_core_private_elf'})
        modules = {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
        self.assertEqual(modules, {'re', 'struct'})
        forbidden = {'eval', 'exec', 'compile', 'open', '__import__', 'ctypes', 'subprocess', 'mmap',
                     'read_bytes', 'write_bytes', 'system', 'popen', 'socket', 'execve'}
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                self.assertNotIn(node.id, forbidden)
            if isinstance(node, ast.Attribute):
                self.assertNotIn(node.attr, forbidden)


def main():
    global PACKETS, PACKET_READER, OBJECT_READER, IMAGE_READER, OBJECT_FIXTURES
    parser = argparse.ArgumentParser(description=__doc__)
    for name, default in (('packets', PACKETS), ('packet-reader', PACKET_READER), ('object-reader', OBJECT_READER),
                          ('image-reader', IMAGE_READER), ('object-fixtures', OBJECT_FIXTURES)):
        parser.add_argument('--' + name, type=Path, default=default)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('-v', action='store_true')
    args = parser.parse_args()
    PACKETS, PACKET_READER, OBJECT_READER = args.packets, args.packet_reader, args.object_reader
    IMAGE_READER, OBJECT_FIXTURES = args.image_reader, args.object_fixtures
    _read(Path(__file__))
    _load_data_modules()
    start = time.monotonic_ns()
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=2 if args.v else 1).run(suite)
    elapsed = time.monotonic_ns() - start
    stable = True
    try:
        for path in tuple(INPUTS):
            _read(Path(path))
    except Exception:
        stable = False
    report = {'status': 'PASS_DATA_ONLY_SYNTHETIC_IMAGE' if result.wasSuccessful() and stable else 'FAIL',
              'tests': result.testsRun, 'failures': [(str(case), detail) for case, detail in result.failures],
              'errors': [(str(case), detail) for case, detail in result.errors],
              'skipped': [(str(case), detail) for case, detail in result.skipped], 'elapsed_ns': elapsed,
              'fixture_kind': 'hand-formed linked image from trapping synthetic objects; never native output',
              'native_execution_performed': False, 'native_producer_output_verified': False,
              'native_profile_qualified': False, 'source_body_equivalence_proved': False,
              'complete_input_files': len(INPUTS), 'complete_input_bytes': sum(row['bytes'] for row in INPUTS.values()),
              'input_postflight_equal': stable, 'inputs': list(INPUTS.values())}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open('x') as handle:
        json.dump(report, handle, indent=2)
        handle.write('\n')
    print(json.dumps({key: report[key] for key in ('status', 'tests', 'elapsed_ns', 'complete_input_files',
                                                 'complete_input_bytes', 'input_postflight_equal',
                                                 'native_profile_qualified')}))
    return 0 if result.wasSuccessful() and stable else 1


if __name__ == '__main__':
    raise SystemExit(main())
