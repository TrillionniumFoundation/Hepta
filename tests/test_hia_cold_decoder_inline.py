"""Exact private LZ call inlining: source refusals and full-state VM controls."""
import ast
from copy import deepcopy
from hashlib import sha256
import random
import struct
import unittest
from unittest.mock import patch

from hepta.hia_program import verify_program
from hepta.hia_program_runtime import _Machine, _Owner, _View, HIAProgramTrap
from tools import hia_cold_codec_loops as loops
from tools import generate_hia_cold_master_archive as archive
from tools import generate_hia_cold_qualification_driver as driver
from tools.generate_hia_cold_document import bulk_word_document
from tools.qualify_hia_cold_qualification_codec_lz import decode as independent_decode

WORK = 4194304
NAMES = ('unpack_chunk_rle', 'unpack_chunk', 'copy_forward', 'copyw', 'get', 'put')
ENTRY = '''def probe(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 8 or length(w) != 4194304:
        return 4294967295
    return unpack_chunk(w, word_load(s, 0))
'''


def baseline_source(author=archive, function=None):
    function = author.source if function is None else function
    with patch.object(loops, 'decoder_forward_copy', lambda node: node):
        return function()


def selected(source):
    nodes = {n.name: n for n in ast.parse(source).body}
    return ENTRY + '\n\n'.join(ast.unparse(nodes[name]) for name in NAMES) + '\n'


def chunk(payload, size, *, mode=2, magic=b'HIAQAZ02'):
    return struct.pack('<8s3Q', magic, size, len(payload), mode) + payload


def cases():
    """Independent wire grammar, including prefixes written before refusal."""
    out = []
    for distance in (1, 2, 3, 7, 8, 9, 15, 16, 31, 32, 63, 64, 127, 255,
                     1023, 4096, 32768, 65496):
        prefix = bytes((i * 131 + 37) & 255 for i in range(distance))
        for amount in sorted({8, max(8, distance - 1), distance,
                              distance + 1, 2 * distance + 7}):
            if amount < 8 or distance + amount > 65504:
                continue
            raw = chunk(struct.pack('<BH', 0, distance) + prefix +
                        struct.pack('<BHH', 1, amount, distance),
                        distance + amount)
            out.append((f'distance-{distance}-amount-{amount}', raw))
    out.extend([
        ('maximum-overlap', chunk(b'\0\1\0x' + struct.pack('<BHH', 1, 65503, 1), 65504)),
        ('literal', chunk(b'abcdefgh', 8, mode=0)),
        ('old-literal', chunk(b'abcdefgh', 8, mode=0, magic=b'HIAQAZ01')),
        ('rle-fill', chunk(struct.pack('<Q', 8191) + bytes(8), 32760, mode=1)),
        ('rle-nonuniform', chunk(struct.pack('<Q', 31) + b'abcdefgh', 120, mode=1)),
    ])
    good = chunk(b'\0\x08\0abcdefgh' + struct.pack('<BHH', 1, 8, 8), 16)
    invalid = [
        b'', good[:-1], good + b'x',
        chunk(b'\0\0\0', 1),
        chunk(b'\1\x08\0\1\0', 8),
        chunk(b'\0\1\0x' + struct.pack('<BHH', 1, 7, 1), 8),
        chunk(b'\0\1\0x' + struct.pack('<BHH', 1, 8, 0), 9),
        chunk(b'\0\1\0x' + struct.pack('<BHH', 1, 8, 2), 9),
        chunk(b'\0\1\0x' + struct.pack('<BHH', 1, 65535, 1), 65504),
        chunk(b'\2\1\0x', 1), chunk(b'\0\2\0x', 2),
        chunk(b'\0\1\0x', 2), chunk(b'\0\1\0xy', 1),
        chunk(good[32:], 16, magic=b'HIAQAZ01'),
        chunk(good[32:], 16, mode=3), chunk(good[32:], 0),
        chunk(good[32:], 65505),
    ]
    for at in (0, 8, 16, 24):
        bad = bytearray(good)
        bad[at:at + 8] = b'\xff' * 8
        invalid.append(bytes(bad))
    out.extend((f'refused-{i}', raw) for i, raw in enumerate(invalid))
    rng = random.Random(0xC01D3C0D)
    samples = [raw for _, raw in out]
    for i in range(128):
        raw = bytearray(rng.choice(samples))
        if not raw:
            raw = bytearray(b'x')
        at = rng.randrange(len(raw))
        raw[at] ^= rng.randrange(1, 256)
        out.append((f'mutated-{i}', bytes(raw)))
    return out


def vm_call(program, initial, encoded, *, workspace=WORK, source_size=8):
    checked = verify_program(program)
    machine = _Machine(checked, 2000000, 16 << 20, None, 256)
    source = struct.pack('<Q', len(encoded))[:source_size]
    state = bytearray(initial[:workspace])
    if workspace > len(state):
        state.extend(b'\x6d' * (workspace - len(state)))
    state[800000:800000 + len(encoded)] = encoded
    owners = [_Owner(-1, bytearray(source)), _Owner(-2, bytearray(b'preserve')),
              _Owner(-3, state)]
    arguments = [_View(owners[0], False), _View(owners[1], True),
                 _View(owners[2], True)]
    function = next(n for n in checked.as_dict()['functions'] if n['name'] == 'f0')
    try:
        result = ('returned', tuple(machine.execute(function, arguments)))
    except HIAProgramTrap as exc:
        result = ('trapped', exc.code)
    assert bytes(owners[0].data) == source
    assert bytes(owners[1].data) == b'preserve'
    return result, bytes(owners[2].data)


class ColdDecoderInlineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = baseline_source()
        cls.after = archive.source()

    def test_only_private_decoder_changes_and_original_guards_stay_exact(self):
        for before, after in [
                (self.before, self.after),
                (baseline_source(driver, driver.policy_source), driver.policy_source())]:
            old = {n.name: n for n in ast.parse(before).body}
            new = {n.name: n for n in ast.parse(after).body}
            self.assertEqual(old.keys(), new.keys())
            for name in old.keys() - {'unpack_chunk'}:
                self.assertEqual(ast.dump(old[name]), ast.dump(new[name]), name)
            old_tests = [ast.dump(n.test) for n in ast.walk(old['unpack_chunk'])
                         if isinstance(n, ast.If)]
            new_tests = [ast.dump(n.test) for n in ast.walk(new['unpack_chunk'])
                         if isinstance(n, ast.If)]
            self.assertEqual(old_tests, new_tests)
            self.assertEqual(sum(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                                 and n.func.id == 'copy_forward'
                                 for n in ast.walk(old['unpack_chunk'])), 1)
            self.assertFalse(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                                 and n.func.id == 'copy_forward'
                                 for n in ast.walk(new['unpack_chunk'])))

    def test_changed_call_duplicate_reapplication_and_local_collision_refuse(self):
        node = next(n for n in ast.parse(self.before).body if n.name == 'unpack_chunk')
        text = ast.unparse(node)
        call = 'copy_forward(w, 940000 + out, 940000 + out - distance, amount, distance)'
        self.assertEqual(text.count(call), 1)
        for changed in (text.replace('940000 + out - distance', '940001 + out - distance'),
                        text.replace(call, '0'),
                        text.replace(call, call + '\n            ' + call),
                        text.replace(call, 'cold_forward_written = 0\n            ' + call)):
            with self.assertRaises(ValueError):
                loops.decoder_forward_copy(ast.parse(changed).body[0])
        with self.assertRaises(ValueError):
            loops.decoder_forward_copy(loops.decoder_forward_copy(deepcopy(node)))

    def test_changed_private_extent_or_decode_check_refuses_before_inline(self):
        with patch.object(archive, 'specialize', lambda source, **kw: source):
            raw = archive.source()
        raw = ast.unparse(ast.parse(raw))
        functions = {n.name: ast.get_source_segment(raw, n) for n in ast.parse(raw).body}
        for name, old, new in [
                ('advance', 'length(w) != 4194304', 'length(w) != 4194303'),
                ('unpack_chunk', 'size > 65504', 'size > 65505'),
                ('unpack_chunk', 'distance > out', 'distance >= out'),
                ('unpack_chunk', 'amount > size - out', 'amount >= size - out'),
                ('copy_forward', 'to - source == distance', 'to - source != distance')]:
            segment = functions[name]
            self.assertIn(old, segment)
            changed = raw.replace(segment, segment.replace(old, new, 1), 1)
            with self.assertRaises(ValueError):
                loops.specialize(changed)

    def test_complete_vm_state_matches_and_original_grammar_is_preserved(self):
        old = bulk_word_document(selected(self.before), 'codec_inline_old')
        new = bulk_word_document(selected(self.after), 'codec_inline_new')
        initial = bytes((i * 17 + 109) & 255 for i in range(WORK))
        # All large overlap/distance boundaries; native controls add all mutations.
        selected_cases = [(name, raw) for name, raw in cases()
                          if not name.startswith('mutated-')]
        for name, raw in selected_cases:
            with self.subTest(case=name):
                a = vm_call(old, initial, raw)
                b = vm_call(new, initial, raw)
                self.assertEqual(a, b)
                try:
                    wanted = independent_decode(raw)
                except ValueError:
                    self.assertEqual(a[0], ('returned', (0,)))
                else:
                    self.assertEqual(a[0], ('returned', (len(wanted),)))
                    self.assertEqual(a[1][940000:940000 + len(wanted)], wanted)

    def test_wrong_outer_views_return_before_mutation(self):
        old = bulk_word_document(selected(self.before), 'codec_inline_old')
        new = bulk_word_document(selected(self.after), 'codec_inline_new')
        initial = b'\x6d' * (WORK + 1)
        raw = chunk(b'abcdefgh', 8, mode=0)
        for workspace, source_size in ((WORK - 1, 8), (WORK + 1, 8), (WORK, 0), (WORK, 7)):
            with self.subTest(workspace=workspace, source_size=source_size):
                a = vm_call(old, initial, raw, workspace=workspace, source_size=source_size)
                b = vm_call(new, initial, raw, workspace=workspace, source_size=source_size)
                self.assertEqual(a, b)
                self.assertEqual(a[0], ('returned', (4294967295,)))


if __name__ == '__main__':
    unittest.main()
