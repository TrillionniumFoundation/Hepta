"""Execute all 262,144 input pair and incoming state combinations."""
import ctypes as ct
from pathlib import Path
import random
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure16 import first, store16, disassembly

SOURCE = (first.mp.original.old.PREVIOUS/'tasks.hepta').read_text()
EXPORTS = first.mp.original.old.EXPORTS


def native(test, src):
    tmp = tempfile.TemporaryDirectory()
    test.addCleanup(tmp.cleanup)
    where = Path(tmp.name)
    core = first.mp.original.stream.assemble_program(src, source_name='tasks.hepta')
    report = store16.build(core, where, EXPORTS)
    path = where/'store16.so'
    fn = ct.CDLL(str(path)).json_marks
    fn.argtypes = ct.c_void_p, ct.c_size_t, ct.c_void_p, ct.c_size_t, ct.c_uint32
    fn.restype = ct.c_uint64
    return fn, path, report


def fragment(wide):
    body = bytearray()
    for k in range(0, 8, 2):
        body.extend(bytes.fromhex('4a0fb7043b' if not k else f'4a0fb7443b {k:02x}'))
        body.extend(bytes.fromhex('490fb60c03 48c1e105 4801f9 4e8b04c1'))
        if wide:
            body.extend(bytes.fromhex(f'664789443d {k:02x}'))
        else:
            body.extend(bytes.fromhex(f'4788443d {k:02x} 4c89c0 48c1e808 4388443d {k+1:02x}'))
        body.extend(bytes.fromhex('49c1e810'))
    body.extend(bytes.fromhex('4983c708 4d39d7 0f82'))
    body.extend(struct.pack('<i', -len(body)-4))
    return bytes(body)


class WordTests(unittest.TestCase):
    def test_fixed_image_bytes_and_all_packed_values(self):
        core = first.mp.original.stream.assemble_program(SOURCE, source_name='tasks.hepta')
        for wide, builder, stem in ((False, first.mp.paired, 'paired'), (True, store16, 'store16')):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                builder.build(core, root, EXPORTS)
                code = fragment(wide)
                for suffix in ('.o', '.so'):
                    raw = (root/(stem+suffix)).read_bytes()
                    self.assertEqual(raw.count(code), 1)
                    self.assertNotIn(fragment(not wide), raw)
                    altered = code[:-1]+bytes([code[-1]^1])
                    self.assertNotIn(altered, raw)
        self.assertEqual(len(fragment(False))-len(fragment(True)), 44)
        for word in range(65536):
            self.assertEqual(struct.pack('<H', word), bytes([word & 255, word >> 8]))

    def test_all_pairs_unaligned(self):
        src = SOURCE.replace('max:u32 = const() {"value":2}', 'max:u32 = const() {"value":3}')
        fn, path, _ = native(self, src)
        self.assertEqual(disassembly(path)['words'], 4)
        target = ct.create_string_buffer(b'_'*10, 10)
        dest = ct.addressof(target)+1
        for state in range(4):
            for pair in range(65536):
                raw = pair.to_bytes(2, 'little') + b'"x\\":]'
                expected = bytearray(b'_')
                carry = state
                for byte in raw:
                    mark, carry = first.mp.controls.transition(byte, carry)
                    expected.append(mark)
                expected.append(95)
                result = fn(raw, len(raw), dest, 8, state)
                if result != carry or target.raw != expected:
                    self.fail((pair, state, target.raw, expected))

    def test_actual_image_all_tails_and_rejections(self):
        fn, path, report = native(self, SOURCE)
        self.assertEqual(disassembly(path), dict(instructions=193, words=4, bytes=1))
        self.assertEqual(report['object_sha256'], 'd1bd2de12fef67b576b6558dd627f1939bf96858afc9f367302fc56b07ad600b')
        rng = random.Random(5766)
        for n in (*range(34), *range(4088, 4105)):
            data = rng.randbytes(n)
            for seed in range(4):
                for cap in (n, n+1):
                    output = ct.create_string_buffer(b'_'*(n+3), n+3)
                    value = fn(data, n, ct.addressof(output)+1, cap, seed)
                    if cap != n or seed == 3:
                        self.assertEqual((value, output.raw), (8, b'_'*(n+3)))
                        continue
                    carry, wanted = seed, bytearray(b'_')
                    for byte in data:
                        mark, carry = first.mp.controls.transition(byte, carry)
                        wanted.append(mark)
                    wanted.extend(b'__')
                    self.assertEqual((value, output.raw), (carry, wanted))

    def test_reject_changed_increment(self):
        src = SOURCE.replace('step:usize = const() {"value":1}', 'step:usize = const() {"value":2}')
        _, path, report = native(self, src)
        self.assertEqual(disassembly(path)['words'], 0)
        self.assertFalse(any(t['bytes'] == 65536 for t in report['tables']['json_marks']))


if __name__ == '__main__':
    unittest.main()
