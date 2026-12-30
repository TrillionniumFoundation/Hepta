"""Exercise generic transform limits, data dependence, exact bytes and trap prefixes."""
import ctypes as ct
import mmap
import os
from pathlib import Path
import random
import signal
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure_pairs import paired, controls, original

SOURCE = (original.old.PREVIOUS/'tasks.hepta').read_text()
JSON = SOURCE.splitlines()[0] + '\nfn scan_alt' + SOURCE.split('fn json_marks')[1]
EXPORTS = (('scan_alt', 1048576),)


def checked(source):
    return original.stream.assemble_program(source, source_name='scan_alt.hepta')


def build(test, source, mode):
    tmp = tempfile.TemporaryDirectory()
    test.addCleanup(tmp.cleanup)
    folder = Path(tmp.name)
    program = checked(source)
    image = folder/(mode+'.so')
    if mode == 'paired':
        record = paired.build(program, folder, EXPORTS)
        test.assertEqual(len(record['tables']['scan_alt']), 3)
    else:
        original.stream.build_stream(program, image, mode='tables', foreign_buffer_exports=EXPORTS)
    fn = ct.CDLL(str(image)).scan_alt
    fn.argtypes = (ct.c_void_p, ct.c_size_t, ct.c_void_p, ct.c_size_t, ct.c_uint32)
    fn.restype = ct.c_uint64
    return fn


class PairTests(unittest.TestCase):
    def test_exhaustive_pairs_and_all_states_in_native_bulk(self):
        source = JSON.replace('max:u32 = const() {"value":2}', 'max:u32 = const() {"value":7}')
        fn = build(self, source, 'paired')
        target = ct.create_string_buffer(b'_'*10, 10)
        dest = ct.addressof(target)+1
        for state in range(4):
            for key in range(65536):
                raw = key.to_bytes(2, 'little') + b'"x\\":]'
                expected = bytearray(b'_')
                carry = state
                for byte in raw:
                    mark, carry = controls.transition(byte, carry)
                    expected.append(mark)
                expected.append(95)
                result = fn(raw, len(raw), dest, 8, state)
                if result != carry or target.raw != expected:
                    self.fail((state, key, raw, carry, result, expected, target.raw))

    def test_changed_constants_out_of_table_states_and_tails(self):
        text = JSON.replace('{"value":34}', '{"value":39}').replace(
            'max:u32 = const() {"value":2}', 'max:u32 = const() {"value":7}')
        reference, candidate = (build(self, text, mode) for mode in ('tables', 'paired'))
        rng = random.Random(6514)
        for n in (*range(40), 255, 256, 257, 8190, 8191, 8192, 8193):
            raw = bytes(rng.choice(b'''{}[]:"'\\,abc''') for _ in range(n))
            for state in range(9):
                def call(fn):
                    out = ct.create_string_buffer(b'X'*(n+2), n+2)
                    result = fn(raw, n, ct.addressof(out)+1, n, state)
                    return result, out.raw
                self.assertEqual(call(reference), call(candidate), (n, state))

    def test_classifier_limits_and_unclosed_transitions(self):
        self.assertIsNone(paired.compose(b''))
        self.assertIsNone(paired.compose(bytes([1, 4])*1024))
        for n in (1, 16, 17, 256):
            rows = b''.join(bytes([b % n, 0])*4 for b in range(256))
            result = paired.compose(rows)
            if n > 16:
                self.assertIsNone(result)
            else:
                self.assertEqual(tuple(map(len, result)), (65536, 32*n*n))

    def test_changed_graphs_preserve_fallback(self):
        for old, new in (('step:usize = const() {"value":1}', 'step:usize = const() {"value":2}'),
                         ('int.add.checked(offset,step)', 'int.add.wrap(offset,step)'),
                         ('compare.lt(index,n)', 'compare.le(index,n)'),
                         ('one:u32 = const() {"value":1}', 'one:u32 = const() {"value":4}'),
                         ('buffer.store(out,offset,label)',
                          'buffer.store(out,offset,label)\n  _ = buffer.store(out,offset,label)')):
            self.assertIn(old, JSON)
            _, receipt = paired.emit(checked(JSON.replace(old, new)), EXPORTS)
            self.assertFalse(any(t['bytes'] == 65536 for t in receipt['tables']['scan_alt']), old)

    def test_short_output_observes_original_first_trap_prefix(self):
        import resource
        text = JSON.replace('bool.and(size_ok,seed_ok)', 'bool.or(size_ok,seed_ok)')
        for mode in ('tables', 'paired'):
            fn = build(self, text, mode)
            for limit in (1, 7, 8, 9, 15):
                with mmap.mmap(-1, 4096) as target:
                    dest = ct.addressof(ct.c_char.from_buffer(target))
                    pid = os.fork()
                    if pid == 0:
                        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
                        os.dup2(os.open(os.devnull, os.O_WRONLY), 2)
                        signal.alarm(5)
                        fn(b'['*16, 16, dest, limit, 0)
                        os._exit(1)
                    _, status = os.waitpid(pid, 0)
                    self.assertEqual(os.waitstatus_to_exitcode(status), -signal.SIGABRT)
                    self.assertEqual(target[:17], b'['*limit + bytes(17-limit))


if __name__ == '__main__':
    unittest.main()
