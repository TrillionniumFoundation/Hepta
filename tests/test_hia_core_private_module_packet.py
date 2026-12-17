"""Independent source/packet controls; never load or execute native instructions."""
from __future__ import annotations

import argparse
import ast
from collections import Counter
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import stat
import struct
import sys
import time
import unittest


PROJECT = Path(__file__).resolve().parents[1]
DECODER = PROJECT / 'hepta/hia_core_private_module_packet.py'
SOURCE = PROJECT / 'examples/hia_bootstrap/selfhost.hepta'
LEGACY = PROJECT / 'hepta/hia_borrowed_cfg_native.py'
AUTHOR = PROJECT / 'tools/hia_selfhost_module_cut.py'
PACKETS = OLD_PACKETS = REPORT = None
SOURCE_SHA256 = '18382c05e9ec42e0fdad06f03be6c4aacfd164dbd190b0a6b8a35a11df93dd23'
EXPECTED_PACKET_SHA256 = {
    'core_library': 'fbf4f978efb364bfa109fec9da1141c146a3f12a987bf25a04cd5b7911f037ae',
    'core_entry': '524149b9d452090c9ca67da8a9306274be8aca226e0bc878e947b1010475a8df',
}
INPUTS = {}


def _stamp(value):
    return (value.st_dev, value.st_ino, value.st_mode, value.st_uid, value.st_gid,
            value.st_nlink, value.st_size, value.st_mtime_ns, value.st_ctime_ns)


def _read(path):
    path = path.absolute()
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('control input is not a regular independent file')
    raw = path.read_bytes()
    if _stamp(before) != _stamp(path.lstat()) or len(raw) != before.st_size:
        raise ValueError('control input changed during its complete read')
    row = {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(), 'physical': _stamp(before)}
    if str(path) in INPUTS and INPUTS[str(path)] != row:
        raise ValueError('control input changed from its first complete read')
    INPUTS[str(path)] = row
    return raw


def _load(path, name):
    raw = _read(path)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    if _read(path) != raw:
        raise ValueError('module source changed during ordinary Python import')
    return module


packet = _load(DECODER, 'hia_core_private_module_packet_independent_controls')


def _source(module='tiny', *, parameters='v0:u64', result='u64', instructions=(), terminal='ret(v0)'):
    return (f'hia-asm.v1 hepta.hia.program.v9 {module}\n'
            f'fn f0({parameters}) -> ({result}) effects(read,write,trap) entry(b0)\n'
            f'block b0({parameters})\n'
            + ''.join('  ' + line + '\n' for line in instructions)
            + f'  {terminal}\nend\n').encode('ascii')


def _frame(source, *, module='tiny', imports=(), exports=('f0',)):
    """Small independent wire fixture builder, never an author roundtrip check."""
    raw = bytearray(struct.pack('<8s7Q', b'HIACPR01', 1, len(module), len(imports), len(exports), len(source), 0, 0))
    raw.extend(module.encode('ascii'))
    codes = {'u64': 1, 'usize': 2, 'u32': 3, 'u8': 4, 'bool': 5, 'readbuf': 6, 'mutbuf': 7}
    for alias, target, symbol, parameters, result, effects in imports:
        words = [codes[typ] for typ in parameters] + [0] * (16 - len(parameters))
        raw.extend(struct.pack('<22Q', len(alias), len(target), len(symbol), len(parameters), codes[result], effects, *words))
        raw.extend((alias + target + symbol).encode('ascii'))
    for name in exports:
        raw.extend(struct.pack('<2Q', len(name), len(name)))
        raw.extend((name + name).encode('ascii'))
    raw.extend(source)
    return bytes(raw)


def _sections(raw):
    """Locate field bytes for mutations without asking the decoder for offsets."""
    _, _, size, imports, exports, source_size, _, _ = struct.unpack_from('<8s7Q', raw)
    at, imported, exported = 64 + size, [], []
    for _ in range(imports):
        words = struct.unpack_from('<22Q', raw, at)
        imported.append((at, words))
        at += 176 + sum(words[:3])
    for _ in range(exports):
        sizes = struct.unpack_from('<2Q', raw, at)
        exported.append((at, sizes))
        at += 16 + sum(sizes)
    if at + source_size != len(raw):
        raise ValueError('fixture locator extent differs')
    return at, imported, exported


def _source_change(raw, new_source):
    at, _, _ = _sections(raw)
    head = bytearray(raw[:at])
    struct.pack_into('<Q', head, 40, len(new_source))
    return bytes(head) + new_source


def _word_change(raw, offset, value):
    result = bytearray(raw)
    struct.pack_into('<Q', result, offset, value)
    return bytes(result)


class ActualCurrentCore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = _read(SOURCE)
        if sha256(cls.source).hexdigest() != SOURCE_SHA256:
            raise ValueError('actual current Core source SHA differs')
        cls.original = packet.inspect_source(cls.source, 'selfhost')
        if PACKETS is None:
            # In a normal source checkout, use the separately implemented pure
            # author only to supply data. Expected bodies/counts come from the
            # independently parsed actual source, never the author's unpacker.
            author = _load(AUTHOR, 'hia_private_module_fixture_author')
            _, _, _, _, cls.raw_packets = author.closed_cut(cls.source, SOURCE_SHA256)
        else:
            cls.raw_packets = {name: _read(PACKETS / (name + '.packet')) for name in EXPECTED_PACKET_SHA256}
        for name, raw in cls.raw_packets.items():
            if sha256(raw).hexdigest() != EXPECTED_PACKET_SHA256[name]:
                raise ValueError('frozen actual source-cut002 packet differs')
        cls.modules = {name: packet.decode_packet(raw, expected_sha256=EXPECTED_PACKET_SHA256[name])
                       for name, raw in cls.raw_packets.items()}

    def test_actual_127_bodies_types_and_complete_counts(self):
        original = {fn.name: fn.body for fn in self.original}
        actual = {fn.name: fn.body for module in self.modules.values() for fn in module.functions}
        self.assertEqual(actual, original)
        self.assertEqual(len(actual), 127)
        self.assertEqual(Counter(typ for fn in self.original for _, typ in fn.parameters),
                         {'readbuf': 35, 'mutbuf': 173, 'u64': 193, 'bool': 1})
        for name, expected in (('core_library', (90, 956, 4806, 0, 46)), ('core_entry', (37, 572, 3381, 46, 1))):
            with self.subTest(module=name):
                module = self.modules[name]
                self.assertEqual((len(module.functions), sum(len(fn.blocks) for fn in module.functions),
                                  sum(fn.operation_count for fn in module.functions), len(module.imports), len(module.exports)), expected)
                self.assertFalse(module.native_qualified)
                self.assertFalse(module.borrowed_authority_proved)

    def test_actual_complete_workspace_has_46_resolved_imports_and_127_reachable_functions(self):
        view = packet.resolve_packets(tuple(self.raw_packets.values()), entry=('core_entry', 'f0'), require_all_reachable=True)
        self.assertEqual((view.function_count, view.block_count, view.operation_count), (127, 1528, 8187))
        self.assertEqual((len(view.resolved_imports), len(view.reachable_functions)), (46, 127))
        self.assertFalse(view.native_qualified)
        self.assertFalse(view.full_semantic_admission_proved)

    def test_bool_function_and_all_multiple_borrow_interfaces_survive(self):
        fn = next(fn for fn in self.modules['core_library'].functions if fn.name == 'f110')
        signature = fn.signature('core_library')
        self.assertEqual(signature.parameters, ('bool', 'mutbuf', 'u64'))
        self.assertIn('p03050701', signature.private_symbol())
        scalar = packet.Signature(signature.module, signature.symbol, ('u64', 'mutbuf', 'u64'), signature.result)
        self.assertNotEqual(signature.private_symbol(), scalar.private_symbol())
        self.assertEqual(sum(sum(2 if typ in ('readbuf', 'mutbuf') else 1 for _, typ in item.parameters) > 6
                             for item in self.original), 22)
        for item in self.original:
            interface = item.signature('current_source')
            words = tuple((1 if typ == 'bool' else 7, 0) if typ not in ('readbuf', 'mutbuf')
                          else (4096 * (index + 1), 128) for index, typ in enumerate(interface.parameters))
            with self.subTest(function=item.name):
                value = packet.validate_external_slots(interface, words)
                self.assertEqual(len(value.words), len(item.parameters))
                self.assertFalse(value.borrowed_authority_proved)

    def test_actual_import_type_effect_and_unused_fields_are_not_trusted(self):
        raw = self.raw_packets['core_entry']
        _, imports, _ = _sections(raw)
        at, words = imports[0]
        count = words[3]
        changes = [(at + 24, 0), (at + 24, 17), (at + 32, 5), (at + 40, 0),
                   (at + 40, 15), (at + 48, 2), (at + 48, 3), (at + 48, 4),
                   (at + 48, 8), (at + 48, (1 << 64) - 1), (at + 48 + count * 8, 1)]
        for offset, value in changes:
            with self.subTest(offset=offset, value=value), self.assertRaises(packet.PacketError):
                packet.decode_packet(_word_change(raw, offset, value))
        # A type that is legal in isolation still must equal every actual call.
        changed_code = 5 if words[6] != 5 else 1
        with self.assertRaisesRegex(packet.PacketError, 'complete logical signature'):
            packet.decode_packet(_word_change(raw, at + 48, changed_code))

    def test_missing_provider_duplicate_module_and_missing_export_are_rejected(self):
        entry_raw = self.raw_packets['core_entry']
        _, imports, _ = _sections(entry_raw)
        at, words = imports[0]
        target_at = at + 176 + words[0]
        self.assertEqual(words[1], len('core_library'))
        missing = entry_raw[:target_at] + b'fake_library' + entry_raw[target_at + words[1]:]
        packet.decode_packet(missing)  # Source and local types are well formed.
        with self.assertRaisesRegex(packet.PacketError, 'exported provider'):
            packet.resolve_packets((self.raw_packets['core_library'], missing), entry=('core_entry', 'f0'))
        with self.assertRaisesRegex(packet.PacketError, 'duplicate provider'):
            packet.resolve_packets((entry_raw, entry_raw), entry=('core_entry', 'f0'))
        with self.assertRaisesRegex(packet.PacketError, 'explicitly exported'):
            packet.resolve_packets(tuple(self.raw_packets.values()), entry=('core_entry', 'f9999'))

    def test_actual_packet_boundaries_and_external_identity_are_strict(self):
        raw = self.raw_packets['core_entry']
        source_at, imported, exported = _sections(raw)
        ends = {0, 7, 8, 15, 63, 64, 64 + len('core_entry') - 1, source_at, len(raw) - 1}
        ends.update(at + width for at, _ in imported for width in (0, 175, 176))
        ends.update(at + width for at, _ in exported for width in (0, 15, 16))
        for size in sorted(ends):
            with self.subTest(size=size), self.assertRaises(packet.PacketError):
                packet.decode_packet(raw[:size])
        for offset, value in ((8, 0), (8, 3), (16, 0), (16, 129), (24, 128),
                              (32, 129), (40, 0), (40, 1 << 63), (48, 1), (56, 1)):
            with self.subTest(offset=offset, value=value), self.assertRaises(packet.PacketError):
                packet.decode_packet(_word_change(raw, offset, value))
        for modified in (raw + b'\0', raw + b'ignored', b'HIABORC3' + raw[8:], b'HIABOR01' + raw[8:],
                         b'HIASMOD1' + raw[8:], bytes((1 << 20) + 1), bytearray(raw), memoryview(raw)):
            with self.subTest(kind=type(modified).__name__, size=len(modified)), self.assertRaises(packet.PacketError):
                packet.decode_packet(modified)
        with self.assertRaisesRegex(packet.PacketError, 'SHA256 differs'):
            packet.decode_packet(raw, expected_sha256='0' * 64)

    def test_original_noncanonical_blankline_draft_is_rejected(self):
        if OLD_PACKETS is not None:
            originals = [_read(OLD_PACKETS / (name + '.packet')) for name in EXPECTED_PACKET_SHA256]
        else:
            originals = [_source_change(raw, self.modules[name].source.replace(b'end\nfn ', b'end\n\nfn ', 1))
                         for name, raw in self.raw_packets.items()]
        for raw in originals:
            with self.subTest(sha256=sha256(raw).hexdigest()), self.assertRaisesRegex(packet.PacketError, 'blank lines'):
                packet.decode_packet(raw)


class SourceAndWireRefusals(unittest.TestCase):
    def test_parameter_count_is_logical_not_machine_register_words(self):
        parameters = ','.join(f'v{i}:mutbuf' if i % 2 else f'v{i}:readbuf' for i in range(15)) + ',v15:u64'
        raw = _frame(_source(parameters=parameters, terminal='ret(v15)'))
        decoded = packet.decode_packet(raw)
        self.assertEqual(len(decoded.functions[0].parameters), 16)
        self.assertGreater(sum(2 if typ in ('readbuf', 'mutbuf') else 1 for _, typ in decoded.functions[0].parameters), 6)
        invalid = _source(parameters=parameters + ',v16:u64', terminal='ret(v15)')
        with self.assertRaises(packet.PacketError):
            packet.decode_packet(_frame(invalid))

    def test_duplicate_names_reserved_parameter_words_and_same_module_imports_are_rejected(self):
        signature = ('g', 'remote', 'f0', ('u64',), 'u64', 14)
        valid = _frame(_source(), imports=(signature,))
        packet.decode_packet(valid)
        for imports in ((signature, signature), (('f0', *signature[1:]),),
                        (('g', 'tiny', 'f0', ('u64',), 'u64', 14),)):
            with self.subTest(imports=imports), self.assertRaises(packet.PacketError):
                packet.decode_packet(_frame(_source(), imports=imports))
        _, imported, exported = _sections(valid)
        at, words = imported[0]
        for offset in (at + 48 + 8, at + 48 + 15 * 8):
            with self.subTest(offset=offset), self.assertRaisesRegex(packet.PacketError, 'unused parameter'):
                packet.decode_packet(_word_change(valid, offset, 1))
        export_at, sizes = exported[0]
        renamed = bytearray(valid)
        renamed[export_at + 16 + sizes[0]:export_at + 16 + sizes[0] + sizes[1]] = b'f1'
        with self.assertRaisesRegex(packet.PacketError, 'renamed'):
            packet.decode_packet(bytes(renamed))
        with self.assertRaises(packet.PacketError):
            packet.decode_packet(_frame(_source(), exports=('f0', 'f0')))
        with self.assertRaises(packet.PacketError):
            packet.decode_packet(_frame(_source(), exports=('f1',)))

    def test_input_name_extents_ascii_and_complete_source_are_rejected(self):
        raw = _frame(_source())
        for modified in (raw[:64] + b'\xff' + raw[65:], raw[:64] + b'9' + raw[65:]):
            with self.subTest(modified=modified[64:68]), self.assertRaises(packet.PacketError):
                packet.decode_packet(modified)
        for source in (_source(module='other'), _source().replace(b'\n', b'\r\n'), _source()[:-1],
                       _source() + b'\n', _source().replace(b'v0:u64', b'v0:readloan'),
                       _source().replace(b'program.v9', b'program.v8')):
            with self.subTest(source=source[:70]), self.assertRaises(packet.PacketError):
                packet.decode_packet(_frame(source))

    def test_local_ssa_types_unknown_operations_and_duplicate_attributes_are_rejected(self):
        sources = (
            _source(instructions=('v0:u64 = const() {"value":1}',)),
            _source(instructions=('v1:u64 = int.add.wrap(v0,v9)',), terminal='ret(v1)'),
            _source(instructions=('v1:bool = int.add.wrap(v0,v0)',), terminal='ret(v0)'),
            _source(instructions=('v1:u64 = int.div.unchecked(v0,v0)',), terminal='ret(v1)'),
            _source(instructions=('v1:u64 = const() {"value":1,"value":2}',), terminal='ret(v1)'),
            _source(instructions=('v1:u64 = const() {"value":1,"ignored":2}',), terminal='ret(v1)'),
            _source(instructions=('v1:u64 = call(v0) {"function":"missing"}',), terminal='ret(v1)'),
            _source(instructions=('v1:bool = compare.eq(v0,v0)',), terminal='ret(v1)'),
        )
        for source in sources:
            with self.subTest(source=source.decode()), self.assertRaises(packet.PacketError):
                packet.decode_packet(_frame(source))

    def test_unsigned_constants_and_bool_literals_obey_their_exact_types(self):
        for typ, upper in (('u8', 1 << 8), ('u32', 1 << 32), ('usize', 1 << 64), ('u64', 1 << 64)):
            for value in (-1, upper, True, 1.5):
                source = _source(instructions=(f'v1:{typ} = const() ' + json.dumps({'value': value}, separators=(',', ':')),))
                with self.subTest(typ=typ, value=value), self.assertRaises(packet.PacketError):
                    packet.decode_packet(_frame(source))
            packet.decode_packet(_frame(_source(instructions=(f'v1:{typ} = const() {{"value":{upper - 1}}}',))))
        for value in (True, False):
            packet.decode_packet(_frame(_source(instructions=('v1:bool = const() ' + json.dumps({'value': value}),))))
        for value in (0, 1, 2, None, 'true'):
            with self.subTest(value=value), self.assertRaises(packet.PacketError):
                packet.decode_packet(_frame(_source(instructions=('v1:bool = const() ' + json.dumps({'value': value}),))))

    def test_cfg_edge_types_target_scope_and_boolean_conditions_are_checked(self):
        valid = (b'hia-asm.v1 hepta.hia.program.v9 tiny\n'
                 b'fn f0(v0:u64) -> (u64) effects(read,write,trap) entry(b0)\n'
                 b'block b0(v0:u64)\n  v1:bool = compare.eq(v0,v0)\n  branch v1 b1(v0) b2(v0)\n'
                 b'block b1(v2:u64)\n  jump b2(v2)\nblock b2(v3:u64)\n  ret(v3)\nend\n')
        packet.decode_packet(_frame(valid))
        invalid = (valid.replace(b'branch v1 ', b'branch v0 '), valid.replace(b'b1(v0)', b'b1(v1)'),
                   valid.replace(b'jump b2(v2)', b'jump b9(v2)'), valid.replace(b'ret(v3)', b'ret(v0)'),
                   valid.replace(b'block b2(v3:u64)', b'block b2(v2:u64)'),
                   valid.replace(b'entry(b0)', b'entry(b1)'))
        for source in invalid:
            with self.subTest(source=sha256(source).hexdigest()), self.assertRaises(packet.PacketError):
                packet.decode_packet(_frame(source))

    def test_wrap_only_cast_matches_the_frozen_native_author_profile(self):
        source = _source(instructions=('v1:u32 = int.cast(v0) {"mode":"wrap"}',))
        packet.decode_packet(_frame(source))
        for mode in ('checked', 'unchecked', 'saturate'):
            with self.subTest(mode=mode), self.assertRaisesRegex(packet.PacketError, 'only an unsigned wrap cast'):
                packet.decode_packet(_frame(source.replace(b'"wrap"', json.dumps(mode).encode())))

    def test_checked_unsigned_division_and_remainder_accept_runtime_divisors_as_data(self):
        for op in ('int.div.checked', 'int.rem.checked'):
            variable = _source(parameters='v0:u64,v1:u64',
                               instructions=(f'v2:u64 = {op}(v0,v1)',), terminal='ret(v2)')
            packet.decode_packet(_frame(variable))
            for typ in ('u64', 'usize', 'u32', 'u8'):
                for divisor in (0, 1, 7):
                    source = _source(instructions=(f'v1:{typ} = const() {{"value":9}}',
                                                   f'v2:{typ} = const() {{"value":{divisor}}}',
                                                   f'v3:{typ} = {op}(v1,v2)'))
                    with self.subTest(op=op, typ=typ, divisor=divisor):
                        module = packet.decode_packet(_frame(source))
                        self.assertFalse(module.native_qualified)
                        self.assertFalse(module.borrowed_authority_proved)
        # Accepting the zero-literal source is deliberately not evaluating it:
        # the native producer must preserve the runtime UD2 zero-divisor path.

    def test_checked_division_and_remainder_reject_wrong_arity_types_attributes_and_effects(self):
        prefix = ('v1:u32 = const() {"value":9}', 'v2:u8 = const() {"value":3}',
                  'v3:bool = const() {"value":true}')
        for op in ('int.div.checked', 'int.rem.checked'):
            wrong = (f'v4:u64 = {op}()', f'v4:u64 = {op}(v0)', f'v4:u64 = {op}(v0,v0,v0)',
                     f'v4:u32 = {op}(v0,v0)', f'v4:u32 = {op}(v1,v2)',
                     f'v4:bool = {op}(v3,v3)', f'v4:u64 = {op}(v0,v0) {{"mode":"wrap"}}',
                     f'v4:u64 = {op}(v0,v0) {{"zero":0}}')
            for instruction in wrong:
                with self.subTest(instruction=instruction), self.assertRaises(packet.PacketError):
                    packet.decode_packet(_frame(_source(instructions=prefix + (instruction,))))
            source = _source(instructions=(f'v1:u64 = {op}(v0,v0)',))
            with self.assertRaises(packet.PacketError):
                packet.decode_packet(_frame(source.replace(b'effects(read,write,trap)', b'effects(read,write)')))
        for op in ('int.div.wrap', 'int.rem.wrap', 'int.div.unchecked', 'int.rem.unchecked'):
            with self.subTest(op=op), self.assertRaises(packet.PacketError):
                packet.decode_packet(_frame(_source(instructions=(f'v1:u64 = {op}(v0,v0)',))))

    def test_all_blocks_are_reachable_without_explicit_edges_back_to_entry(self):
        header = (b'hia-asm.v1 hepta.hia.program.v9 tiny\n'
                  b'fn f0(v0:u64) -> (u64) effects(read,write,trap) entry(b0)\n')
        unreachable = header + b'block b0(v0:u64)\n  ret(v0)\nblock b1(v1:u64)\n  ret(v1)\nend\n'
        with self.assertRaisesRegex(packet.PacketError, 'unreachable'):
            packet.decode_packet(_frame(unreachable))
        back_to_entry = header + b'block b0(v0:u64)\n  jump b1(v0)\nblock b1(v1:u64)\n  jump b0(v1)\nend\n'
        with self.assertRaisesRegex(packet.PacketError, 'target the private entry block'):
            packet.decode_packet(_frame(back_to_entry))
        # Ordinary CFG cycles away from the entry remain part of this profile.
        cycle = header + b'block b0(v0:u64)\n  jump b1(v0)\nblock b1(v1:u64)\n  jump b1(v1)\nend\n'
        packet.decode_packet(_frame(cycle))
        recursive = _source(instructions=('v1:u64 = call(v0) {"function":"f0"}',), terminal='ret(v1)')
        packet.decode_packet(_frame(recursive))

    def test_readonly_descriptor_cannot_be_written_and_effect_mask_is_exact(self):
        params = 'v0:readbuf,v1:mutbuf,v2:u64'
        instructions = ('v3:usize = const() {"value":0}', 'v4:u8 = const() {"value":7}',
                        '_ = buffer.store(v1,v3,v4)')
        source = _source(parameters=params, instructions=instructions, terminal='ret(v2)')
        packet.decode_packet(_frame(source))
        for invalid in (source.replace(b'buffer.store(v1', b'buffer.store(v0'),
                        source.replace(b'buffer.store(v1,v3,v4)', b'buffer.store(v1,v2,v4)'),
                        source.replace(b'effects(read,write,trap)', b'effects(read,trap)'),
                        source.replace(b'v0:readbuf', b'v0:ownbuf')):
            with self.subTest(source=sha256(invalid).hexdigest()), self.assertRaises(packet.PacketError):
                packet.decode_packet(_frame(invalid))

    def test_old_profile_actual_data_decoder_rejects_new_magic(self):
        raw = _read(LEGACY)
        tree = ast.parse(raw)
        functions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'packet_assembly']
        self.assertEqual(len(functions), 1)
        fn = functions[0]
        self.assertFalse(any(isinstance(node, (ast.Import, ast.ImportFrom, ast.With, ast.AsyncFunctionDef))
                             for node in ast.walk(fn)))
        allowed_names = {'packet', 'bytes', 'type', 'len', 'OUTPUT_LIMIT', 'ValueError', 'magic', 'version',
                         'module_size', 'imports', 'exports', 'source_size', 'zero1', 'zero2', 'struct',
                         'MAGIC', 'offset', '_', 'range', 'sizes', 'any', 'size', 'sum'}
        self.assertTrue(all(node.id in allowed_names for node in ast.walk(fn) if isinstance(node, ast.Name)))
        self.assertTrue(all(isinstance(node.value, ast.Name) and node.value.id == 'struct'
                            and node.attr == 'unpack_from' for node in ast.walk(fn) if isinstance(node, ast.Attribute)))
        environment = {'struct': struct, 'MAGIC': int.from_bytes(b'HIABORC3', 'little'), 'OUTPUT_LIMIT': 1 << 20,
                       '__builtins__': {'type': type, 'bytes': bytes, 'len': len, 'ValueError': ValueError,
                                        'range': range, 'any': any, 'sum': sum}}
        # The entire pinned legacy function is a pure data parser. This does not
        # import its module or its native image/FFI dependencies.
        exec(compile(ast.Module(body=[fn], type_ignores=[]), str(LEGACY) + ':packet_assembly', 'exec'), environment)
        legacy = environment['packet_assembly']
        control = struct.pack('<8s7Q', b'HIABORC3', 3, 1, 0, 0, 1, 0, 0) + b'x\n'
        self.assertEqual(legacy(control), b'\n')
        with self.assertRaisesRegex(ValueError, 'HIABORC3'):
            legacy(_frame(_source()))
        with self.assertRaisesRegex(packet.PacketError, 'HIACPR01'):
            packet.decode_packet(control)

    def test_original_function_block_and_operation_capacities_are_not_raised(self):
        bodies = []
        for index in range(129):
            bodies.append((f'fn f{index}(v0:u64) -> (u64) effects(read,write,trap) entry(b0)\n'
                           'block b0(v0:u64)\n  ret(v0)\nend\n').encode())
        header = b'hia-asm.v1 hepta.hia.program.v9 tiny\n'
        packet.decode_packet(_frame(header + b''.join(bodies[:128]), exports=tuple(f'f{i}' for i in range(128))))
        with self.assertRaisesRegex(packet.PacketError, '128 records'):
            packet.decode_packet(_frame(header + b''.join(bodies)))
        begin = header + b'fn f0(v0:u64) -> (u64) effects(read,write,trap) entry(b0)\n'
        for count, accepted in ((256, True), (257, False)):
            chunks = [begin]
            for index in range(count):
                term = f'jump b{index + 1}(v{index})' if index + 1 < count else f'ret(v{index})'
                chunks.append(f'block b{index}(v{index}:u64)\n  {term}\n'.encode())
            raw = _frame(b''.join(chunks) + b'end\n')
            if accepted:
                packet.decode_packet(raw)
            else:
                with self.assertRaisesRegex(packet.PacketError, '256-block capacity'):
                    packet.decode_packet(raw)
        for count, accepted in ((1536, True), (1537, False)):
            chunks, remaining, function = [header], count, 0
            while remaining:
                blocks = min(256, remaining)
                chunks.append(f'fn f{function}(v0:u64) -> (u64) effects(read,write,trap) entry(b0)\n'.encode())
                for index in range(blocks):
                    term = f'jump b{index + 1}(v{index})' if index + 1 < blocks else f'ret(v{index})'
                    chunks.append(f'block b{index}(v{index}:u64)\n  {term}\n'.encode())
                chunks.append(b'end\n')
                remaining -= blocks
                function += 1
            raw = _frame(b''.join(chunks))
            if accepted:
                packet.decode_packet(raw)
            else:
                with self.assertRaisesRegex(packet.PacketError, 'block capacity'):
                    packet.decode_packet(raw)
        for count, accepted in ((8192, True), (8193, False)):
            chunks, remaining, function = [header], count, 0
            while remaining:
                operations = min(2000, remaining)
                chunks.append((f'fn f{function}(v0:u64) -> (u64) effects(read,write,trap) entry(b0)\n'
                               'block b0(v0:u64)\n').encode())
                chunks.extend(f'  v{i + 1}:u64 = const() {{"value":{i}}}\n'.encode() for i in range(operations))
                chunks.append(b'  ret(v0)\nend\n')
                remaining -= operations
                function += 1
            raw = _frame(b''.join(chunks))
            if accepted:
                packet.decode_packet(raw)
            else:
                with self.assertRaisesRegex(packet.PacketError, 'operation or local-value capacity'):
                    packet.decode_packet(raw)


class PrivateAbiWords(unittest.TestCase):
    def setUp(self):
        self.signature = packet.Signature('core_library', 'f110', ('bool', 'mutbuf', 'u64'), 'u64')

    def test_bool_only_zero_one_and_exact_unsigned_words(self):
        for boolean in (0, 1):
            words = ((boolean, 0), (4096, 128), ((1 << 64) - 1, 0))
            self.assertEqual(packet.validate_external_slots(self.signature, words).words, words)
            raw = b''.join(struct.pack('<2Q', *pair) for pair in words)
            self.assertEqual(packet.decode_external_slots(self.signature, raw).words, words)
        for boolean in (-1, 2, 1 << 64, True, False, 1.0, '1'):
            with self.subTest(boolean=repr(boolean)), self.assertRaises(packet.PacketError):
                packet.validate_external_slots(self.signature, ((boolean, 0), (4096, 128), (7, 0)))

    def test_private_unused_word_is_distinct_from_external_canonical_padding(self):
        words = ((1, 0xDEADBEEF), (4096, 128), (7, (1 << 64) - 1))
        private = packet.validate_private_slots(self.signature, words)
        self.assertFalse(private.external_canonical)
        self.assertFalse(private.borrowed_authority_proved)
        with self.assertRaisesRegex(packet.PacketError, 'external scalar reserved'):
            packet.validate_external_slots(self.signature, words)
        with self.assertRaisesRegex(packet.PacketError, 'bool word'):
            packet.validate_private_slots(self.signature, ((2, 99), (4096, 128), (7, 88)))

    def test_descriptor_bounds_and_multiple_borrows_never_claim_authority(self):
        interface = packet.Signature('a', 'f0', ('readbuf', 'mutbuf', 'readbuf', 'mutbuf', 'u64'), 'u32')
        # Overlap is visible data, not proof of a lifetime/exclusion authority.
        words = ((4096, 128), (4096, 128), (0, 0), ((1 << 64) - 1, 0), (7, 0))
        view = packet.validate_external_slots(interface, words)
        self.assertFalse(view.borrowed_authority_proved)
        self.assertFalse(view.native_qualified)
        for invalid in (((1 << 64) - 1, 1), (1 << 64, 0), (-1, 0), (0, -1), (0, True)):
            with self.subTest(descriptor=repr(invalid)), self.assertRaises(packet.PacketError):
                packet.validate_external_slots(self.signature, ((1, 0), invalid, (7, 0)))
        for invalid in ((), ((1, 0),), ((1, 0), (4096, 128), (7,)), [[1, 0], [4096, 128], [7, 0]]):
            with self.subTest(slots=repr(invalid)), self.assertRaises(packet.PacketError):
                packet.validate_external_slots(self.signature, invalid)
        with self.assertRaises(packet.PacketError):
            packet.decode_external_slots(self.signature, bytes(47))

    def test_scalar_result_width_does_not_use_a_callee_status_register(self):
        u32 = packet.Signature('a', 'f0', ('u64',), 'u32')
        self.assertEqual(packet.validate_result_word(u32, (1 << 32) - 1), (1 << 32) - 1)
        for value in (-1, 1 << 32, 1 << 64, True):
            with self.subTest(value=value), self.assertRaises(packet.PacketError):
                packet.validate_result_word(u32, value)

    def test_packed_rdx_preserves_depth_and_byte_budget_across_private_calls(self):
        self.assertEqual(packet.INITIAL_LIVE_BUDGET, 3221225728)
        self.assertEqual(packet.unpack_live_budget(packet.INITIAL_LIVE_BUDGET), (256, 6291456))
        remaining = packet.enter_private_frame(packet.INITIAL_LIVE_BUDGET, 3104)
        self.assertEqual(packet.unpack_live_budget(remaining), (255, 6291456 - 3120))
        self.assertEqual(packet.validate_call_handoff(remaining, remaining), remaining)
        with self.assertRaisesRegex(packet.PacketError, 'reset or changed'):
            packet.validate_call_handoff(remaining, packet.INITIAL_LIVE_BUDGET)
        other = packet.enter_private_frame(remaining, 672)
        self.assertEqual(packet.unpack_live_budget(other), (254, 6291456 - 3120 - 688))
        # Serial siblings receive the same saved parent budget; it is not a
        # global total-call or total-instruction counter.
        self.assertEqual(packet.enter_private_frame(remaining, 672), other)

    def test_budget_exhaustion_overflow_and_frame_boundaries_are_rejected_before_effects(self):
        exact = packet.pack_live_budget(1, 688)
        self.assertEqual(packet.enter_private_frame(exact, 672), 0)
        for word in (packet.pack_live_budget(0, 6291456), packet.pack_live_budget(1, 687), 0):
            with self.subTest(word=word), self.assertRaisesRegex(packet.PacketError, 'exhausted'):
                packet.enter_private_frame(word, 672)
        for frame in (0, 671, 673, 33425, 33440, True):
            with self.subTest(frame=frame), self.assertRaises(packet.PacketError):
                packet.enter_private_frame(packet.INITIAL_LIVE_BUDGET, frame)
        packet.enter_private_frame(packet.INITIAL_LIVE_BUDGET, 33424)
        for depth, stack in ((257, 0), (511, 0), (-1, 0), (0, 6291457), (0, -1), (True, 0), (0, True)):
            with self.subTest(depth=depth, stack=stack), self.assertRaises(packet.PacketError):
                packet.pack_live_budget(depth, stack)
        for word in (-1, 1 << 64, True, (6291457 << 9), 511, 1 << 48):
            with self.subTest(word=word), self.assertRaises(packet.PacketError):
                packet.unpack_live_budget(word)

    def test_decoder_has_no_author_native_ffi_process_or_filesystem_dependencies(self):
        tree = ast.parse(_read(DECODER))
        imports = {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
        froms = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        self.assertEqual(imports, {'json', 're', 'struct'})
        self.assertEqual(froms, {'__future__', 'dataclasses', 'hashlib'})
        forbidden = {'open', 'exec', 'eval', 'compile', '__import__', 'subprocess', 'ctypes', 'mmap'}
        self.assertFalse(any(isinstance(node, ast.Name) and node.id in forbidden for node in ast.walk(tree)))


def main():
    global SOURCE, LEGACY, PACKETS, OLD_PACKETS, AUTHOR, REPORT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--legacy', type=Path, default=LEGACY)
    parser.add_argument('--author', type=Path, default=AUTHOR)
    parser.add_argument('--packets', type=Path)
    parser.add_argument('--old-packets', type=Path)
    parser.add_argument('--report', type=Path)
    args, remaining = parser.parse_known_args()
    SOURCE, LEGACY, AUTHOR = args.source.absolute(), args.legacy.absolute(), args.author.absolute()
    PACKETS, OLD_PACKETS, REPORT = args.packets, args.old_packets, args.report
    _read(Path(__file__))
    started = time.monotonic_ns()
    program = unittest.main(argv=[sys.argv[0], *remaining], exit=False)
    postflight = []
    for path in sorted(INPUTS):
        try:
            _read(Path(path))
        except BaseException as failure:
            postflight.append({'path': path, 'error': repr(failure)})
    success = program.result.wasSuccessful() and not postflight
    result = {'schema': 'hepta.hia.core-private-packet-independent-data-controls.v1',
        'status': 'PASS_DATA_ONLY' if success else 'FAIL', 'tests': program.result.testsRun,
        'failures': [(str(test), trace) for test, trace in program.result.failures],
        'errors': [(str(test), trace) for test, trace in program.result.errors],
        'skipped': [(str(test), why) for test, why in program.result.skipped],
        'elapsed_ns': time.monotonic_ns() - started, 'source_sha256': SOURCE_SHA256,
        'complete_input_files': len(INPUTS), 'complete_input_bytes': sum(row['bytes'] for row in INPUTS.values()),
        'input_postflight_errors': postflight, 'input_postflight_equal': not postflight,
        'native_entry_invoked': False, 'compiler_entry_invoked': False, 'native_profile_qualified': False,
        'final_machine_code_refinement_proved': False, 'borrowed_region_ownership_proved': False,
        'private_unused_scalar_word_requires_zero': False, 'external_canonical_scalar_word_requires_zero': True,
        'expected_source_body_count': 127, 'expected_source_block_count': 1528, 'expected_source_operation_count': 8187,
        'ordinary_limits_raised': False, 'inputs': INPUTS}
    if REPORT is not None:
        raw = (json.dumps(result, indent=2, sort_keys=True) + '\n').encode()
        with REPORT.open('xb') as stream:
            stream.write(raw)
        if REPORT.read_bytes() != raw:
            raise ValueError('complete report readback differs')
    print(json.dumps({key: result[key] for key in ('status', 'tests', 'elapsed_ns', 'complete_input_files',
        'complete_input_bytes', 'input_postflight_equal', 'native_profile_qualified')}, sort_keys=True))
    return 0 if success else 1


if __name__ == '__main__':
    raise SystemExit(main())
