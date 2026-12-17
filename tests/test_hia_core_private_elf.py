"""Data controls for HCP1 ELF, with explicitly hand-formed non-native fixtures.

No generated text is executed. Fixtures contain trapping placeholder bodies;
they are not outputs of the new native producer and cannot qualify that path.
The real frozen source-cut002 packets supply the complete current interfaces.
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
PACKET_DIRECTORY = ROOT.parents[1] / 'source-cut002'
PACKET_READER = ROOT / 'hepta/hia_core_private_module_packet.py'
OBJECT_READER = ROOT / 'hepta/hia_core_private_elf.py'
INPUTS = {}
packet = elf = None


def _stamp(path):
    stat = path.stat()
    return tuple(getattr(stat, 'st_' + name) for name in
                 ('dev', 'ino', 'mode', 'nlink', 'uid', 'gid', 'size', 'mtime_ns', 'ctime_ns'))


def _read(path):
    path = path.resolve()
    before = _stamp(path)
    data = path.read_bytes()
    after = _stamp(path)
    if before != after or len(data) != before[6]:
        raise ValueError('input changed during complete read: ' + str(path))
    row = {'path': str(path), 'bytes': len(data), 'sha256': sha256(data).hexdigest(),
           'git_blob_sha1': sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest(),
           'identity': before}
    old = INPUTS.get(str(path))
    if old is not None and old != row:
        raise ValueError('input changed across reads: ' + str(path))
    INPUTS[str(path)] = row
    return data


def _load_readers():
    global packet, elf
    # A dedicated package namespace avoids importing any product __init__.
    package = types.ModuleType('_private_elf_data_controls')
    package.__path__ = []
    sys.modules[package.__name__] = package
    loaded = []
    for name, path in (('hia_core_private_module_packet', PACKET_READER),
                       ('hia_core_private_elf', OBJECT_READER)):
        raw = _read(path)
        spec = importlib.util.spec_from_loader(package.__name__ + '.' + name, loader=None)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        # Only the two explicitly selected pure-data reader modules are loaded.
        exec(compile(raw, str(path), 'exec'), module.__dict__)
        loaded.append(module)
    packet, elf = loaded


def _frame(source, imports=(), exports=('f0',), module='tiny'):
    names = module.encode('ascii')
    body = bytearray(struct.pack('<8s7Q', b'HIACPR01', 1, len(names), len(imports),
                                 len(exports), len(source), 0, 0) + names)
    numbers = {'u64': 1, 'usize': 2, 'u32': 3, 'u8': 4, 'bool': 5, 'readbuf': 6, 'mutbuf': 7}
    for alias, target_module, symbol, params, result in imports:
        strings = tuple(value.encode('ascii') for value in (alias, target_module, symbol))
        words = tuple(numbers[typ] for typ in params)
        body.extend(struct.pack('<22Q', *(len(value) for value in strings), len(words),
                                numbers[result], 14, *words, *([0] * (16 - len(words)))))
        body.extend(b''.join(strings))
    for name in exports:
        value = name.encode('ascii')
        body.extend(struct.pack('<2Q', len(value), len(value)) + value + value)
    body.extend(source)
    return bytes(body)


def _body(name='f0', params='v0:u64', instructions=(), terminal='ret(v0)', result='u64'):
    return (f'fn {name}({params}) -> ({result}) effects(read,write,trap) entry(b0)\n'
            f'block b0({params})\n' + ''.join('  ' + line + '\n' for line in instructions)
            + '  ' + terminal + '\nend\n').encode('ascii')


def _tiny(imports=(), calls=(), exports=('f0',), bodies=None):
    if bodies is None:
        instructions = tuple(f'v{index + 1}:u64 = call(v0) {{"function":"{alias}"}}'
                             for index, alias in enumerate(calls))
        bodies = _body(instructions=instructions)
    return _frame(b'hia-asm.v1 hepta.hia.program.v9 tiny\n' + bodies, imports, exports)


def _fixture_prefix(function):
    # Manually assembled test data. No producer helper or decoder encoder is
    # called; these bytes are never an executable object qualification sample.
    frame = (function.distinct_value_names + 1) * 16 + 640
    cost = 1 + 512 * (frame + 16)
    result = bytearray(b'\xf7\xc2\xff\x01\x00\x00\x74\x09\x48\x81\xfa')
    result.extend(struct.pack('<I', cost) + b'\x73\x02\x0f\x0b\x48\x81\xea')
    result.extend(struct.pack('<I', cost) + b'\x55\x48\x89\xe5')
    full, tail = divmod(frame, 4096)
    for amount in [4096] * full + ([tail] if tail else []):
        result.extend(b'\x48\x81\xec' + struct.pack('<I', amount) + b'\x48\x8b\x04\x24')
    result.extend(b'\x48\x89\x55\xf0\x48\x89\x75\xf8')
    for index, (_, typ) in enumerate(function.parameters):
        for word in range(2 if typ in ('readbuf', 'mutbuf') else 1):
            displacement = 16 * index + 8 * word
            if displacement < 128:
                result.extend(b'\x48\x8b\x47' + bytes((displacement,)))
            else:
                result.extend(b'\x48\x8b\x87' + struct.pack('<i', displacement))
            displacement = -32 - 16 * index + 8 * word
            if displacement >= -128:
                result.extend(b'\x48\x89\x45' + struct.pack('<b', displacement))
            else:
                result.extend(b'\x48\x89\x85' + struct.pack('<i', displacement))
    return bytes(result)


def _object(raw_packet, call_overrides=None):
    module = packet.decode_packet(raw_packet)
    imports = {value.alias: index for index, value in enumerate(module.imports)}
    call_overrides = {} if call_overrides is None else call_overrides
    text, locations, relocations = bytearray(), {}, []
    for function in module.functions:
        start = len(text)
        prefix = _fixture_prefix(function)
        text.extend(prefix)
        calls = call_overrides.get(function.name,
                                   tuple(call.target for call in function.calls if call.target in imports))
        for target in calls:
            text.append(0xe8)
            relocations.append((len(text), 2 + len(module.exports) + imports[target]))
            text.extend(bytes(4))
        # The placeholder deliberately traps, irrespective of the HIA body.
        # Structural acceptance must never be described as source equivalence.
        text.extend(b'\x0f\x0b')
        locations[function.name] = (start, len(text) - start, len(prefix))
    functions = {function.name: function for function in module.functions}
    strings = bytearray(b'\0')
    symbols = bytearray(24) + bytearray(struct.pack('<IBBHQQ', 0, 3, 0, 1, 0, 0))
    for name in module.exports:
        start, size, _ = locations[name]
        symbols.extend(struct.pack('<IBBHQQ', len(strings), 0x12, 2, 1, start, size))
        strings.extend(functions[name].signature(module.module).private_symbol().encode() + b'\0')
    for item in module.imports:
        symbols.extend(struct.pack('<IBBHQQ', len(strings), 0x12, 2, 0, 0, 0))
        strings.extend(item.signature.private_symbol().encode() + b'\0')
    raw = bytearray(64) + text
    raw.extend(bytes((-len(raw)) % 8))
    sym_at = len(raw)
    raw.extend(symbols)
    str_at = len(raw)
    raw.extend(strings)
    names_at = len(raw)
    names = b'\0.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0.rela.text\0'
    raw.extend(names)
    raw.extend(bytes((-len(raw)) % 8))
    rel_at = len(raw)
    for offset, index in relocations:
        raw.extend(struct.pack('<QQq', offset, (index << 32) | 4, -4))
    table = len(raw)
    sections = (
        (0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
        (1, 1, 6, 0, 64, len(text), 0, 0, 16, 0),
        (7, 2, 0, 0, sym_at, len(symbols), 3, 2, 8, 24),
        (15, 3, 0, 0, str_at, len(strings), 0, 0, 1, 0),
        (23, 3, 0, 0, names_at, len(names), 0, 0, 1, 0),
        (33, 1, 0, 0, names_at + len(names), 0, 0, 0, 1, 0),
        (49, 4, 0, 0, rel_at, len(relocations) * 24, 2, 1, 8, 24),
    )
    for row in sections:
        raw.extend(struct.pack('<IIQQQQIIQQ', *row))
    struct.pack_into('<16sHHIQQQIHHHHHH', raw, 0, b'\x7fELF\x02\x01\x01' + bytes(9),
                     1, 62, 1, 0, 0, table, int.from_bytes(b'HCP1', 'little'), 64, 0, 0, 64, 7, 4)
    return bytes(raw), {'text_size': len(text), 'sym_at': sym_at, 'str_at': str_at,
                        'names_at': names_at, 'rel_at': rel_at, 'table': table,
                        'locations': locations, 'relocations': tuple(relocations), 'sections': sections}


def _replace(raw, offset, value, fmt='<Q'):
    data = bytearray(raw)
    struct.pack_into(fmt, data, offset, value)
    return bytes(data)


class ActualPacketInterfaces(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packets = {name: _read(PACKET_DIRECTORY / (name + '.packet'))
                       for name in ('core_library', 'core_entry')}

    def test_real_current_packet_interfaces_bind_complete_hand_formed_objects(self):
        totals = [0, 0, 0]
        for name, raw_packet in self.packets.items():
            raw, _ = _object(raw_packet)
            view = elf.decode_private_object(raw, raw_packet, expected_sha256=sha256(raw).hexdigest(),
                                             expected_packet_sha256=sha256(raw_packet).hexdigest())
            self.assertEqual(view.module, name)
            self.assertEqual(view.byte_count, len(raw))
            self.assertEqual([section.name for section in view.sections],
                             ['', '.text', '.symtab', '.strtab', '.shstrtab', '.note.GNU-stack', '.rela.text'])
            self.assertFalse(view.native_qualified)
            self.assertFalse(view.source_body_equivalence_proved)
            self.assertFalse(view.all_text_instructions_decoded)
            self.assertFalse(view.borrowed_authority_proved)
            totals = [old + len(items) for old, items in zip(totals, (view.exports, view.imports, view.relocations))]
        self.assertEqual(totals[:2], [47, 46])
        self.assertGreater(totals[2], 100)

    def test_all_127_actual_functions_have_source_count_bound_entry_prefixes(self):
        checked = 0
        for raw_packet in self.packets.values():
            module = packet.decode_packet(raw_packet)
            imports = tuple((item.alias, item.signature.module, item.signature.symbol,
                             item.signature.parameters, item.signature.result) for item in module.imports)
            variant = _frame(module.source, imports, tuple(fn.name for fn in module.functions), module.module)
            raw, _ = _object(variant)
            view = elf.decode_private_object(raw, variant)
            for function, symbol in zip(module.functions, view.exports):
                self.assertEqual(symbol.frame_bytes, (function.distinct_value_names + 1) * 16 + 640)
                self.assertEqual(symbol.packed_frame_cost, (symbol.frame_bytes + 16) * 512 + 1)
                if function.name == 'f45':
                    self.assertEqual(symbol.frame_bytes, 3104)
                if function.name == 'f110':
                    self.assertEqual(function.signature(module.module).parameters, ('bool', 'mutbuf', 'u64'))
                checked += 1
        self.assertEqual(checked, 127)


class ExactObjectRefusals(unittest.TestCase):
    def setUp(self):
        self.imports = (('f7', 'other', 'f90', ('u64',), 'u64'),
                        ('f8', 'other', 'f91', ('u64',), 'u64'))
        self.packet = _tiny(self.imports, ('f7', 'f8', 'f7'))
        self.raw, self.meta = _object(self.packet)
        elf.decode_private_object(self.raw, self.packet)

    def refused(self, raw, reason=None, raw_packet=None):
        context = self.assertRaisesRegex(elf.PrivateElfError, reason) if reason else self.assertRaises(elf.PrivateElfError)
        with context:
            elf.decode_private_object(raw, self.packet if raw_packet is None else raw_packet)

    def test_full_object_and_packet_digests_bind_separate_complete_inputs(self):
        for kwargs in ({'expected_sha256': '0' * 64}, {'expected_sha256': sha256(self.raw).hexdigest().upper()},
                       {'expected_packet_sha256': '0' * 64}):
            with self.subTest(kwargs=kwargs), self.assertRaises(elf.PrivateElfError):
                elf.decode_private_object(self.raw, self.packet, **kwargs)
        for invalid in (bytearray(self.raw), memoryview(self.raw), b'', self.raw + bytes(1 << 20)):
            self.refused(invalid)
        self.refused(self.raw, raw_packet=packet.decode_packet(self.packet))

    def test_every_fixed_elf_header_field_and_old_profile_are_rejected(self):
        fields = ((16, '<H'), (18, '<H'), (20, '<I'), (24, '<Q'), (32, '<Q'), (48, '<I'),
                  (52, '<H'), (54, '<H'), (56, '<H'), (58, '<H'), (60, '<H'), (62, '<H'))
        for at, fmt in fields:
            old = struct.unpack_from(fmt, self.raw, at)[0]
            with self.subTest(at=at):
                self.refused(_replace(self.raw, at, old ^ 1, fmt), 'ELF header')
        for index in range(16):
            data = bytearray(self.raw)
            data[index] ^= 1
            self.refused(bytes(data), 'ELF header')
        for flags in (0, int.from_bytes(b'BOR3', 'little'), int.from_bytes(b'HCP2', 'little')):
            self.refused(_replace(self.raw, 48, flags, '<I'), 'ELF header')
        self.refused(self.raw, 'module packet refused', b'HIABORC3' + self.packet[8:])

    def test_section_table_extent_and_complete_file_tail_are_exact(self):
        for table in (0, 63, self.meta['table'] + 1, self.meta['table'] - 8, (1 << 64) - 1):
            self.refused(_replace(self.raw, 40, table))
        for cut in (0, 1, 63, 64, self.meta['sym_at'], self.meta['str_at'], self.meta['rel_at'], len(self.raw) - 1):
            self.refused(self.raw[:cut])
        self.refused(self.raw + b'\0')

    def test_every_fixed_section_metadata_field_is_checked(self):
        fields = ((0, '<I'), (4, '<I'), (8, '<Q'), (16, '<Q'),
                  (40, '<I'), (44, '<I'), (48, '<Q'), (56, '<Q'))
        for section in range(7):
            for relative, fmt in fields:
                at = self.meta['table'] + section * 64 + relative
                value = struct.unpack_from(fmt, self.raw, at)[0]
                with self.subTest(section=section, field=relative):
                    self.refused(_replace(self.raw, at, value ^ 1, fmt), 'section metadata')

    def test_section_extents_cannot_overlap_alias_metadata_or_overflow(self):
        for section in range(7):
            for field in (24, 32):
                at = self.meta['table'] + section * 64 + field
                old = struct.unpack_from('<Q', self.raw, at)[0]
                for value in (old + 1, (1 << 64) - 1):
                    with self.subTest(section=section, field=field, value=value):
                        self.refused(_replace(self.raw, at, value))
        for section in (2, 3, 4, 6):
            self.refused(_replace(self.raw, self.meta['table'] + section * 64 + 24, 64))

    def test_padding_and_all_section_name_bytes_are_checked(self):
        intervals = ((64 + self.meta['text_size'], self.meta['sym_at']),
                     (self.meta['names_at'] + 60, self.meta['rel_at']))
        padding = 0
        for start, end in intervals:
            for at in range(start, end):
                data = bytearray(self.raw)
                data[at] = 1
                self.refused(bytes(data), 'padding')
                padding += 1
        self.assertGreater(padding, 0)
        for relative in range(60):
            data = bytearray(self.raw)
            data[self.meta['names_at'] + relative] ^= 1
            self.refused(bytes(data), 'section-name')

    def test_null_section_symbol_and_all_packet_symbol_fields_are_checked(self):
        for relative in range(48):
            data = bytearray(self.raw)
            data[self.meta['sym_at'] + relative] ^= 1
            self.refused(bytes(data))
        fields = ((0, '<I'), (4, '<B'), (5, '<B'), (6, '<H'))
        for index in range(2, 5):
            for relative, fmt in fields:
                at = self.meta['sym_at'] + index * 24 + relative
                old = struct.unpack_from(fmt, self.raw, at)[0]
                self.refused(_replace(self.raw, at, old ^ 1, fmt), 'symbol order')
        for index in (3, 4):
            for relative in (8, 16):
                self.refused(_replace(self.raw, self.meta['sym_at'] + index * 24 + relative, 1), 'undefined private')

    def test_whole_string_table_binds_types_effects_and_name_termination(self):
        for at in range(self.meta['str_at'], self.meta['names_at']):
            data = bytearray(self.raw)
            data[at] ^= 1
            self.refused(bytes(data), 'complete string table')
        changed = self.packet.replace(b'v0:u64', b'v0:bool')
        # Calls still need u64: use a no-call module for a valid different type.
        scalar = _tiny()
        raw, _ = _object(scalar)
        boolean = _tiny(bodies=_body(params='v0:bool,v1:u64', terminal='ret(v1)'))
        self.refused(raw, raw_packet=boolean)
        self.refused(self.raw, raw_packet=changed)

    def test_export_prologue_checks_both_guards_probes_saved_budget_and_slots(self):
        start, _, prefix = self.meta['locations']['f0']
        for offset in range(prefix):
            data = bytearray(self.raw)
            data[64 + start + offset] ^= 1
            with self.subTest(offset=offset):
                self.refused(bytes(data), 'private budget, probes and slots')
        wrapper = bytearray(self.raw)
        wrapper[64:69] = b'\xba\x00\x01\x00\xc0'
        self.refused(bytes(wrapper), 'private budget, probes and slots')

    def test_export_extents_and_function_order_cannot_alias_or_hide_extra_wrappers(self):
        raw_packet = _tiny(exports=('f1', 'f0'), bodies=_body() + _body(name='f1'))
        raw, meta = _object(raw_packet)
        elf.decode_private_object(raw, raw_packet)
        for ordinal in (2, 3):
            at = meta['sym_at'] + ordinal * 24
            for relative, value in ((8, (1 << 64) - 1), (16, 0), (16, meta['text_size'] + 1)):
                self.refused(_replace(raw, at + relative, value), raw_packet=raw_packet)
        second = meta['sym_at'] + 3 * 24
        self.refused(_replace(raw, second + 8, meta['locations']['f1'][0]), raw_packet=raw_packet)

    def test_relocations_require_undefined_import_plt32_and_exact_negative_four_addend(self):
        at = self.meta['rel_at']
        for kind in (0, 1, 2, 3, 5, 0xffffffff):
            self.refused(_replace(self.raw, at + 8, (3 << 32) | kind), 'PLT32')
        for index in (0, 1, 2, 5, 0xffffffff):
            self.refused(_replace(self.raw, at + 8, (index << 32) | 4), 'undefined typed import')
        for addend in (-8, -3, 0, 4, -(1 << 63), (1 << 63) - 1):
            self.refused(_replace(self.raw, at + 16, addend, '<q'), 'addend -4')

    def test_relocations_require_e8_zero_displacement_and_bounded_distinct_ordered_fields(self):
        at = self.meta['rel_at']
        first, second, _ = (item[0] for item in self.meta['relocations'])
        for offset in (0, self.meta['text_size'] - 3, (1 << 64) - 1):
            self.refused(_replace(self.raw, at, offset), 'out of bounds')
        for offset in (first, first + 1, first + 3):
            self.refused(_replace(self.raw, at + 24, offset), 'duplicated, overlapping')
        unordered = _replace(_replace(self.raw, at, second), at + 24, first)
        self.refused(unordered, 'unordered')
        for relative in range(-1, 4):
            data = bytearray(self.raw)
            data[64 + first + relative] ^= 1
            self.refused(bytes(data), 'immediately after E8')

    def test_relocation_target_order_counts_and_export_regions_match_source_calls(self):
        for calls in ((), ('f7',), ('f7', 'f8'), ('f8', 'f7', 'f7'), ('f7', 'f8', 'f7', 'f8')):
            raw, _ = _object(self.packet, {'f0': calls})
            self.refused(raw, 'source call order and counts')
        wrong = _replace(self.raw, self.meta['rel_at'] + 8, (4 << 32) | 4)
        self.refused(wrong, 'source call order and counts')

    def test_repeated_external_target_under_distinct_import_aliases_is_not_an_extra_profile_restriction(self):
        imports = (('f7', 'other', 'f90', ('u64',), 'u64'),
                   ('f8', 'other', 'f90', ('u64',), 'u64'))
        raw_packet = _tiny(imports, ('f7', 'f8'))
        raw, _ = _object(raw_packet)
        view = elf.decode_private_object(raw, raw_packet)
        self.assertEqual(view.imports[0].name, view.imports[1].name)
        self.assertNotEqual(view.relocations[0].symbol_index, view.relocations[1].symbol_index)

    def test_no_exports_and_local_only_calls_remain_data_valid(self):
        raw_packet = _tiny(exports=(), bodies=_body(instructions=('v1:u64 = call(v0) {"function":"f1"}',))
                           + _body(name='f1'))
        raw, _ = _object(raw_packet)
        view = elf.decode_private_object(raw, raw_packet)
        self.assertEqual((view.exports, view.imports, view.relocations), ((), (), ()))
        self.assertFalse(view.source_body_equivalence_proved)

    def test_numeric_ssa_spelling_and_maximum_frame_use_interned_count(self):
        source = _body(params='v999999:bool,v900000:mutbuf,v800000:u64', terminal='ret(v800000)')
        raw_packet = _tiny(bodies=source)
        raw, _ = _object(raw_packet)
        view = elf.decode_private_object(raw, raw_packet)
        self.assertEqual(view.exports[0].frame_bytes, 704)
        ops = tuple(f'v{index}:u64 = const() {{"value":{index}}}' for index in range(1, 2048))
        maximum = _tiny(bodies=_body(instructions=ops))
        raw, meta = _object(maximum)
        view = elf.decode_private_object(raw, maximum)
        self.assertEqual(view.exports[0].frame_bytes, 33424)
        self.assertEqual(view.exports[0].packed_frame_cost, 17121281)
        # The last of nine probes is a 656-byte residual allocation.
        data = bytearray(raw)
        data[64 + 30 + 8 * 11 + 3] ^= 1
        self.refused(bytes(data), 'private budget, probes and slots', maximum)

    def test_fixture_body_mismatch_never_becomes_a_semantic_or_native_claim(self):
        view = elf.decode_private_object(self.raw, self.packet)
        self.assertFalse(view.source_body_equivalence_proved)
        self.assertFalse(view.all_text_instructions_decoded)
        self.assertFalse(view.borrowed_authority_proved)
        self.assertFalse(view.native_qualified)
        self.assertTrue(view.complete_metadata_checked)
        self.assertTrue(view.exported_entry_prefixes_checked)

    def test_object_reader_has_no_author_ffi_loader_native_process_or_filesystem_dependency(self):
        tree = ast.parse(_read(OBJECT_READER))
        imports = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        self.assertEqual(imports, {'__future__', 'dataclasses', 'hashlib', 'hia_core_private_module_packet'})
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
    global PACKET_DIRECTORY, PACKET_READER, OBJECT_READER
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packets', type=Path, default=PACKET_DIRECTORY)
    parser.add_argument('--packet-reader', type=Path, default=PACKET_READER)
    parser.add_argument('--object-reader', type=Path, default=OBJECT_READER)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('-v', action='store_true')
    args = parser.parse_args()
    PACKET_DIRECTORY, PACKET_READER, OBJECT_READER = args.packets, args.packet_reader, args.object_reader
    _read(Path(__file__))
    _load_readers()
    started = time.monotonic_ns()
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=2 if args.v else 1).run(suite)
    elapsed = time.monotonic_ns() - started
    postflight = True
    try:
        for path in tuple(INPUTS):
            _read(Path(path))
    except Exception:
        postflight = False
    report = {'status': 'PASS_DATA_ONLY_SYNTHETIC_ELF' if result.wasSuccessful() and postflight else 'FAIL',
              'tests': result.testsRun, 'failures': result.failures, 'errors': result.errors,
              'skipped': result.skipped, 'elapsed_ns': elapsed,
              'fixture_kind': 'hand-formed ELF with trapping placeholder bodies; not native producer output',
              'native_execution_performed': False, 'native_producer_output_verified': False,
              'native_profile_qualified': False, 'source_body_equivalence_proved': False,
              'complete_input_files': len(INPUTS), 'complete_input_bytes': sum(row['bytes'] for row in INPUTS.values()),
              'input_postflight_equal': postflight, 'inputs': list(INPUTS.values())}
    # unittest failure cases contain TestCase objects; only diagnostic strings
    # are serialized, preserving the real failing test and traceback text.
    for key in ('failures', 'errors', 'skipped'):
        report[key] = [(str(case), detail) for case, detail in report[key]]
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open('x') as handle:
        json.dump(report, handle, indent=2)
        handle.write('\n')
    print(json.dumps({key: report[key] for key in ('status', 'tests', 'elapsed_ns', 'complete_input_files',
                                                 'complete_input_bytes', 'input_postflight_equal',
                                                 'native_profile_qualified')}))
    return 0 if result.wasSuccessful() and postflight else 1


if __name__ == '__main__':
    raise SystemExit(main())
