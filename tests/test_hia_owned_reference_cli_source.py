"""Reproduce the owned-reference packer and inspect its Core-produced bytes.

Only the original bounded assembler inspects the retained syscall source.
The independent Core interpreter treats application bytes as opaque data;
no produced ELF or native owned-reference entry is executed by these tests.
"""

from hashlib import sha256
from pathlib import Path
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.generate_hia_owned_reference import ADAPTER_PATH, PACKER_PATH, cli_document


ROOT = Path(__file__).resolve().parents[1]
MAGIC = b'HIAOPK01'
INVALID = 0xFFFFFFFF
NO_SPACE = 0xFFFFFFFE
HEADER_BYTES = 176
CANARY = 0xA5


class OwnedReferenceCliSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.generated = render_assembly(cli_document())
        cls.checked = assemble_program(cls.generated)
        cls.adapter_source = (ROOT / ADAPTER_PATH).read_bytes()
        records = [function for function in cls.checked.as_dict()['functions']
                   if function['name'] == 'adapter_binding']
        if len(records) != 1:
            raise AssertionError('expected one retained adapter binding')
        words = [operation['attrs']['value'] for operation in records[0]['blocks'][0]['ops']]
        if len(words) != 11:
            raise AssertionError('expected two application call sites')
        binding = struct.pack('<11Q', *words)
        cls.source_digest, cls.adapter_digest, cls.adapter_size, *cls.holes = struct.unpack('<32s32s3Q', binding)

    def invoke(self, packet, capacity=4096):
        machine = _Machine(self.checked, 1_000_000, 16 << 20, None, 256)
        roots = [_Owner(-1, bytearray(packet)),
                 _Owner(-2, bytearray([CANARY]) * capacity),
                 _Owner(-3, bytearray())]
        value = machine.invoke(self.checked.as_dict()['functions'][0],
                               [_View(roots[0], False), _View(roots[1], True), _View(roots[2], True)])
        self.assertEqual(bytes(roots[0].data), packet)
        self.assertEqual(bytes(roots[2].data), b'')
        return value[0], bytes(roots[1].data)

    def test_current_author_reproduces_retained_packer_and_adapter_source(self):
        self.assertEqual((ROOT / PACKER_PATH).read_text(), self.generated)
        self.assertEqual(self.source_digest, sha256(self.adapter_source).digest())
        self.assertEqual(len(self.holes), len(set(self.holes)))
        self.assertTrue(all(0 < hole <= self.adapter_size - 4 for hole in self.holes))
        self.assertLess(HEADER_BYTES + self.adapter_size, 1 << 20)

    def test_independent_core_preserves_full_image_and_resolves_both_calls(self):
        for size in (2, 17, 257):
            image = bytes((index * 37 + 11) % 256 for index in range(size))
            for entry in sorted({1, size - 1}):
                with self.subTest(size=size, entry=entry):
                    packet = struct.pack('<8sQQ', MAGIC, size, entry) + image
                    expected_size = HEADER_BYTES + self.adapter_size + size
                    value, output = self.invoke(packet, expected_size + 19)
                    self.assertEqual(value, expected_size)
                    self.assertEqual(output[value:], bytes([CANARY]) * 19)
                    elf = output[:value]
                    self.assertEqual(elf[:16], b'\x7fELF\x02\x01\x01' + bytes(9))
                    self.assertEqual(struct.unpack_from('<HHIQQQIHHHHHH', elf, 16),
                                     (2, 62, 1, 0x4000B0, 64, 0, 0, 64, 56, 2, 0, 0, 0))
                    self.assertEqual(struct.unpack_from('<IIQQQQQQ', elf, 64),
                                     (1, 5, 0, 0x400000, 0x400000, expected_size, expected_size, 4096))
                    self.assertEqual(struct.unpack_from('<IIQQQQQQ', elf, 120),
                                     (0x6474E551, 6, 0, 0, 0, 0, 0, 16))
                    end = HEADER_BYTES + self.adapter_size
                    self.assertEqual(elf[end:], image)
                    adapter = bytearray(elf[HEADER_BYTES:end])
                    for hole, target in zip(self.holes, (0, entry), strict=True):
                        self.assertEqual(adapter[hole - 1], 0xE8)
                        displacement = struct.unpack_from('<i', adapter, hole)[0]
                        self.assertEqual(HEADER_BYTES + hole + 4 + displacement, end + target)
                        adapter[hole:hole + 4] = bytes(4)
                    self.assertEqual(sha256(adapter).digest(), self.adapter_digest)

    def test_invalid_packets_and_short_output_preserve_output_canary(self):
        image = bytes(range(17))
        valid = struct.pack('<8sQQ', MAGIC, len(image), 1) + image
        invalid = (
            b'', valid[:23], b'\0' + valid[1:], valid[:-1], valid + b'\0',
            struct.pack('<8sQQ', MAGIC, len(image), 0) + image,
            struct.pack('<8sQQ', MAGIC, len(image), len(image)) + image,
            struct.pack('<8sQQ', MAGIC, len(image), (1 << 64) - 1) + image,
            bytes((1 << 20) + 1),
        )
        for index, packet in enumerate(invalid):
            with self.subTest(invalid=index):
                value, output = self.invoke(packet)
                self.assertEqual(value, INVALID)
                self.assertEqual(output, bytes([CANARY]) * len(output))
        capacity = HEADER_BYTES + self.adapter_size + len(image) - 1
        value, output = self.invoke(valid, capacity)
        self.assertEqual(value, NO_SPACE)
        self.assertEqual(output, bytes([CANARY]) * capacity)


if __name__ == '__main__':
    unittest.main()
