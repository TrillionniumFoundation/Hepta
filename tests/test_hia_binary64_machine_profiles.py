"""Exercise explicit fixed-graph SSE2 builds against the ordinary software Core."""
import ctypes as ct
from hashlib import sha256
from itertools import product
from pathlib import Path
import platform
import random
import shutil
import struct
import subprocess
import tempfile
import unittest

from hepta import hia_binary64_gemm as gemm, hia_binary64_sse2 as scalar
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import HIAProgramNativeRejected, build_program_machine, emit_program_machine


class SelectionTests(unittest.TestCase):
    def test_changed_software_graphs_are_outside_both_profiles(self):
        for profile, source in ((scalar, 'hia_binary64_r50_reference.hepta'),
                                (gemm, 'hia_binary64_gemm2x128_reference.hepta')):
            text = Path(profile.__file__).with_name(source).read_text(encoding='ascii')
            changed = text.replace('9223372036854775807}', '9223372036854775806}', 1)
            self.assertNotEqual(text, changed)
            admitted = assemble_program(changed, source_name=source)
            with self.assertRaisesRegex(HIAProgramNativeRejected, 'graph differs'):
                profile.classify(admitted)

    def test_no_implicit_combination_or_fallback(self):
        p = scalar.reference_program()
        for option in (dict(binary64_sse2='automatic'),
                       dict(binary64_sse2=scalar.SELECTION, scan_simd='sse2'),
                       dict(binary64_sse2=scalar.SELECTION, machine_plan={}),
                       dict(binary64_sse2=scalar.SELECTION, foreign_buffer_exports=gemm.BUFFER_EXPORTS),
                       dict(binary64_sse2=gemm.SELECTION)):
            with self.assertRaises(HIAProgramNativeRejected):
                emit_program_machine(p, **option)


@unittest.skipUnless(platform.system() == 'Linux' and platform.machine() == 'x86_64'
                     and shutil.which('ld'), 'Linux x86-64 and GNU ld')
class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.libs = {}
        for profile, exports, verify in ((scalar, (), scalar.verify_binary64_library),
                                         (gemm, gemm.BUFFER_EXPORTS, gemm.verify_gemm_library)):
            program = profile.reference_program()
            cls.libs[profile] = []
            for selection in (None, profile.SELECTION):
                target = cls.root / (profile.PROFILE + str(selection) + '.so')
                record = build_program_machine(program, target, linker='ld',
                                               binary64_sse2=selection, foreign_buffer_exports=exports)
                if selection:
                    checked = verify(program, library=target, receipt=record, binary64_sse2=selection)
                    if checked != record or record['binary64_sse2']['universal_refinement_proved'] is not False:
                        raise AssertionError('specialization receipt or scope mismatch')
                elif 'binary64_sse2' in record or record['profile'] == profile.PROFILE:
                    raise AssertionError('implicit specialization')
                cls.libs[profile].append(ct.CDLL(str(target)))

    def test_ordinary_and_explicit_object_bytes_match_pre_dispatch_refactor(self):
        # Independent byte pins from c575c6c, before isolating the GEMM adapters.
        for module, exports, ordinary, selected in (
            (gemm, gemm.BUFFER_EXPORTS,
             'e595e35db8585390ab4d91d5fe50df556864c37424e3ddd4ce2f5bf40ab8507d',
             'efc8fad1d4792d192be03ac95748c7f41da1a83e8eddc37b6139b9f5ab118cc4'),
            (scalar, (),
             '9cd0e10494ff2a5969a5c90da7ec1b003c75e8fc848b6c3eb5c42eb2a5dba3c5',
             'bc35433be291ba8120807b6f71c2a7425cd90388898541da57ad2888c8e36cdb'),
        ):
            program = module.reference_program()
            for profile, expected in ((None, ordinary), (module.SELECTION, selected)):
                with self.subTest(module=module.__name__, profile=profile):
                    image = emit_program_machine(program, binary64_sse2=profile,
                                                 foreign_buffer_exports=exports)
                    self.assertEqual(sha256(image.object_bytes).hexdigest(), expected)

    def test_scalar_bits_match_software_including_exceptional_values(self):
        magnitudes = [0, 1, (1 << 52)-1, 1 << 52, 0x3ca0000000000000, 0x3ff0000000000000,
                      0x7fefffffffffffff, 0x7ff0000000000000, 0x7ff0000000000001, 0x7ff8000000000001]
        values = [m | (s << 63) for m in magnitudes for s in (0, 1)]
        rng = random.Random(741)
        cases = list(product(values, repeat=2)) + [(rng.getrandbits(64), rng.getrandbits(64)) for _ in range(512)]
        for name in scalar.EXPORTS:
            reference, optimized = [getattr(lib, name) for lib in self.libs[scalar]]
            for fn in (reference, optimized):
                fn.argtypes, fn.restype = [ct.c_uint64, ct.c_uint64], ct.c_uint64
            for x, y in cases:
                self.assertEqual(optimized(x, y), reference(x, y), (name, hex(x), hex(y)))

    @unittest.skipUnless(shutil.which('cc'), 'C observer uses SSE2 MXCSR intrinsics')
    def test_caller_rounding_flush_and_flags_restored(self):
        path = self.root / 'observe.so'
        subprocess.run(['cc', '-x', 'c', '-', '-fPIC', '-shared', '-o', path], check=True, input=b"""
#include <stdint.h>
#include <xmmintrin.h>
uint64_t observe(uint64_t (*op)(uint64_t, uint64_t), uint64_t x, uint64_t y, unsigned *after) {
    unsigned saved = _mm_getcsr();
    _mm_setcsr(0xdf81);  /* round upward, flush to zero, masked exceptions, sticky invalid */
    uint64_t out = op(x, y);
    *after = _mm_getcsr();
    _mm_setcsr(saved);
    return out;
}
""", timeout=30)
        observe = ct.CDLL(str(path)).observe
        observe.argtypes = [ct.c_void_p, ct.c_uint64, ct.c_uint64, ct.POINTER(ct.c_uint)]
        observe.restype = ct.c_uint64
        lib = self.libs[scalar][1]
        for fn, x, y, expected in [(lib.add64, 0x3ff0000000000000, 0x3ca0000000000000, 0x3ff0000000000000),
                                   (lib.mul64, 1 << 52, 0x3fe0000000000000, 1 << 51)]:
            after = ct.c_uint()
            self.assertEqual(observe(fn, x, y, ct.byref(after)), expected)
            self.assertEqual(after.value, 0xdf81)

    def test_gemm_full_outputs_and_no_write_on_rejection(self):
        def run(lib, h, w, n, status, expected):
            fn = lib.r17_gemm2x128
            fn.argtypes = [ct.c_void_p, ct.c_size_t] * 3 + [ct.c_size_t]
            fn.restype = ct.c_uint64
            out = ct.create_string_buffer(b'X' * (len(expected)+2), len(expected)+2)
            code = fn(h, len(h), w, len(w), ct.addressof(out)+1, len(expected), n)
            self.assertEqual(code, status)
            self.assertEqual(out.raw, b'X' + expected + b'X')

        h = struct.pack('<256d', *([2**-149, 1.0, -2.0, 0.5]*32 + [2.0, -1.0]*64))
        for n in (1, 3, 512):
            w = b''.join(struct.pack('<128d', *([float(i+1)]*128)) for i in range(n))
            expected = struct.pack('<'+'d'*(2*n), *(k*(i+1) for k in (-16, 64) for i in range(n)))
            for lib in self.libs[gemm]:
                run(lib, h, w, n, 0, expected)
        for lib in self.libs[gemm]:
            for n in (0, 513):
                run(lib, h, bytes(1024*n), n, 1, b'X'*(16*n))
            run(lib, h[:-1], bytes(1024), 1, 1, b'X'*16)
            for bad in (float('inf'), float('nan'), 0.1, 2**-150):
                run(lib, h, bytes(1016)+struct.pack('<d', bad), 1, 2, b'X'*16)
