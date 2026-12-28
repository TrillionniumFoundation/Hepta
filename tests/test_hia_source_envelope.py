"""Independent oracles for the source-envelope command and its hosted readback."""
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.build_hia_cli_native import _cli_source_bundle
from tools.build_hia_machine_encoding import _bundle
from tools.build_hia_release_install import _release_source_bundle
from tools.build_hia_source_build import build
from tools.generate_hia_source_envelope import OUTPUT, generate
from tools.hia_release_native_pack import _batch
from tools.hia_source_envelope import _verify, admit, form


def record(raw):
    return struct.pack('<Q', len(raw)) + raw


CASES = (
    (b'C', ('control', 'format'), _cli_source_bundle),
    (b'E', ('machine_encoding',), lambda rows: _bundle(rows['machine_encoding'])),
    (b'I', ('policy', 'packer', 'sha256'), _release_source_bundle),
    (b'H', ('frame', 'release'), _batch),
    (b'P', ('cli',), _batch),
    (b'S', ('policy', 'sha256', 'selection', 'packer'), _batch),
)


class SourceEnvelopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = assemble_program(OUTPUT.read_bytes())

    def invoke(self, data, expected=None, capacity=512, status=0xffffffff):
        before = b'\xa5' * capacity
        owners = [_Owner(-1, bytearray(data)), _Owner(-2, bytearray(before)), _Owner(-3, bytearray(8))]
        machine = _Machine(self.program, 2_000_000, 64 << 20, None, 128)
        count, = machine.invoke(self.program.as_dict()['functions'][0],
                                [_View(item, i != 0) for i, item in enumerate(owners)])
        self.assertEqual(owners[0].data, data)
        self.assertEqual(count, status if expected is None else len(expected))
        value = expected or b''
        self.assertEqual(owners[1].data, value + before[len(value):])

    def test_exact_six_original_profiles_and_readback(self):
        self.assertEqual(OUTPUT.read_bytes(), generate())
        for tag, names, oracle in CASES:
            rows = {name: name.encode() + b'\x00\xff' for name in names}
            for raw in rows.values():
                self.invoke(b'L' + raw, record(raw))
            request = tag + b''.join(map(record, rows.values()))
            original = oracle(rows)
            self.invoke(request, original, capacity=len(original))
            self.invoke(request, capacity=len(original) - 1, status=0xfffffffe)
            _verify(original, tag.decode(), rows)
            for at in (0, 8, 16, 24, 32, 40, 48, len(original) - 1):
                changed = bytearray(original)
                changed[at] ^= 1
                with self.assertRaises(ValueError):
                    _verify(bytes(changed), tag.decode(), rows)
            for bad in (original + b'!', original[:-1], original[:40]):
                with self.assertRaises(ValueError):
                    _verify(bad, tag.decode(), rows)

    def test_malformed_inputs_never_write_a_prefix(self):
        for bad in (b'', b'L', b'X?', b'L' + bytes(1 << 20)):
            self.invoke(bad)
        self.invoke(b'Lz', capacity=8, status=0xfffffffe)
        for tag, names, _ in CASES:
            prefix = tag + record(b'assembly') * (len(names) - 1)
            for last in (b'', bytes(7), bytes(8), b'\xff' * 8, record(b'xx')[:-1], record(b'y') + b'!'):
                self.invoke(prefix + last)

    def test_paired_pinned_native_bootstrap_and_explicit_admission(self):
        for option in (True, 1, None):
            with self.assertRaisesRegex(ValueError, 'pinned executable compiler'):
                build(None, None, None, native_source_envelope=option)
        for bad in ({}, {'source_envelope': {}}, {'native_bootstrap': {'commands': []}}):
            with self.assertRaises(ValueError):
                admit(bad, {})
        with self.assertRaisesRegex(ValueError, 'unexpected source-envelope'):
            form({'source_envelope': b'wrong'}, None, 'E', {'machine_encoding': b'!'})
