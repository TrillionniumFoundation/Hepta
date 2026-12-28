"""Independent framing oracles and fail-closed selection for native bootstrap."""
from hashlib import sha256
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.build_hia_source_build import _source_bundle, build
from tools.generate_hia_source_build_bootstrap import generate, OUTPUT
from tools.hia_source_build_bootstrap import NATIVE_COMPILER, NativeBootstrap


def record(value):
    return struct.pack('<Q', len(value)) + value


class SourceBootstrapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = assemble_program(OUTPUT.read_bytes())
        cls.sources = [
            b'hia-asm.v1 hepta.hia.program.v8 source_build_policy\npolicy',
            b'hia-asm.v1 hepta.hia.program.v9 selfhost\ncompiler',
            b'hia-asm.v1 hepta.hia.program.v8 source_build_packer\npacker',
        ]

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

    def test_exact_regeneration_and_frame_oracles(self):
        self.assertEqual(OUTPUT.read_bytes(), generate())
        self.invoke(b'C' + self.sources[1], b'hia-asm.v1 hepta.hia.program.v9 selfhost_exec\ncompiler')
        self.invoke(b'P' + self.sources[2], b'hia-asm.v1 hepta.hia.program.v8 selfhost_exec\npacker')
        for member in self.sources:
            self.invoke(b'L' + member, record(member))
        records = b''.join(map(record, self.sources))
        self.invoke(b'S' + records, _source_bundle(self.sources))
        self.invoke(b'F' + records, struct.pack('<8s3Q', b'HIASBL01', *map(len, self.sources))
                    + b''.join(self.sources))

    def test_reject_reordering_truncation_and_capacity_without_partial_write(self):
        records = b''.join(map(record, self.sources))
        for raw in (b'', b'L', b'X!', b'P' + self.sources[1], b'C' + self.sources[0],
                    b'S' + b''.join(map(record, self.sources[::-1])),
                    b'S' + records.replace(b'v9', b'v8'), b'S' + records[:-1],
                    b'F' + records[:-1], b'F' + records + b'!', b'F' + record(b'') + records,
                    b'F' + b'\xff' * 8 + records):
            self.invoke(raw)
        for raw in (b'Lz', b'C' + self.sources[1], b'P' + self.sources[2],
                    b'F' + records, b'S' + records):
            self.invoke(raw, capacity=2, status=0xfffffffe)

    def test_separate_native_compiler_requires_complete_original_admission(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            fake = folder / 'fake'
            fake.write_bytes(b'not executable')
            fake.chmod(0o400)
            cold = folder / 'cold'
            cold.write_bytes(b'{}')
            output = folder / 'output'
            with patch('tools.build_hia_source_build.compile_stage', side_effect=AssertionError('fallback')):
                for options in ({'native_compiler': fake}, {'native_compiler_sha256': NATIVE_COMPILER}):
                    with self.assertRaisesRegex(ValueError, 'selected together'):
                        build(output, fake, cold, **options)
                with self.assertRaisesRegex(ValueError, 'completed matching native cold'):
                    build(output, fake, cold, native_compiler=fake, native_compiler_sha256=NATIVE_COMPILER)
                with self.assertRaisesRegex(ValueError, 'reviewed executable'):
                    NativeBootstrap(fake, sha256(fake.read_bytes()).hexdigest(), {})
                with self.assertRaisesRegex(ValueError, 'pin mismatch'):
                    NativeBootstrap(fake, NATIVE_COMPILER, {})
            self.assertFalse(output.exists())
