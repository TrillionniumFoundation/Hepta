"""Independent differential checks for all six histogram implementations."""
from collections import Counter
import ctypes as ct
from pathlib import Path
import random
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure_lanes import ARMS, lanes, original, program, build

MASK = (1 << 64)-1
EXPORTS = original.old.EXPORTS


class LaneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        work = Path(tmp.name)
        cls.record = build(work)
        cls.arms = {}
        for name in ARMS:
            fn = ct.CDLL(str(work/(name+'.so'))).histogram
            fn.argtypes = (ct.c_void_p, ct.c_size_t, ct.c_void_p, ct.c_size_t, ct.c_uint32)
            fn.restype = ct.c_uint64
            cls.arms[name] = fn

    def check(self, data, bad=False):
        source = ct.create_string_buffer(b'('+data+b')', len(data)+2)
        counts = Counter(data)
        seeds = [MASK-i for i in range(256)]
        initial = b'X'+struct.pack('<256Q', *seeds)+b'Y'
        sums = [(v+counts[i]) & MASK for i, v in enumerate(seeds)]
        wanted = b'X'+struct.pack('<256Q', *sums)+b'Y'
        for name, fn in self.arms.items():
            for size, seed, code in ([(2047, 0, 8), (2048, 1, 8)] if bad else [(2048, 0, 0)]):
                out = ct.create_string_buffer(initial, len(initial))
                result = fn(ct.addressof(source)+1, len(data), ct.addressof(out)+1, size, seed)
                self.assertEqual(result, code, (name, size, seed))
                self.assertEqual(out.raw, initial if bad else wanted, (name, len(data)))
                self.assertEqual(source.raw, b'('+data+b')')

    def test_threshold_unaligned_and_all_tails(self):
        rng = random.Random(31024)
        for n in (*range(18), *range(4087, 4113), *range(65531, 65540)):
            self.check(rng.randbytes(n))

    def test_partial_and_all_lanes_with_wrap(self):
        for raw in (b'\0'*1048576, b'\xff'*1048573, b'\0\1\2\3'*2048,
                    bytes(range(256))*17, b'yyzz'*8192+b'xyz'):
            self.check(raw)

    def test_wrong_capacity_or_seed(self):
        self.check(bytes(range(256))*32, bad=True)

    def test_workload_digest_and_frame(self):
        self.assertEqual(self.record['lanes']['frames']['histogram'], lanes.EXTRA+48)
        source = (original.old.PREVIOUS/'tasks.hepta').read_text()
        different = source.replace('one:u64 = const() {"value":1}', 'one:u64 = const() {"value":2}')
        self.assertNotEqual(source, different)
        other = original.stream.assemble_program(different, source_name='tasks.hepta')
        with self.assertRaisesRegex(ValueError, 'frozen state workload'):
            lanes.emit(other, EXPORTS)
        with self.assertRaisesRegex(ValueError, 'frozen borrowed exports'):
            lanes.emit(program(), (('histogram', 32768), ('json_marks', 1048576)))


if __name__ == '__main__':
    unittest.main()
