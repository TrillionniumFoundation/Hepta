"""Independent data checks for the native release DAG's full ELF comparison.

Only the fixed mechanical adapter is assembled. Synthetic image bytes are
never executed. These checks decode actual emitted rel32 operands and compare
every retained member at both distinct small sizes and the original maxima.
"""
from pathlib import Path
import struct
import tempfile
import unittest

from tools.generate_hia_typed_native_coordinator import author_adapter, elf_header
from tools.generate_hia_typed_native_coordinator_release import TypedCoordinatorRecipe

ROOT = Path(__file__).resolve().parents[1]


def evaluate_data_graph(nodes, target):
    values = {}
    for operation, identity, args, payload in nodes:
        if operation == 12:
            value = payload
        elif operation == 16:
            value = b''.join(values[key] for key in args)
        elif operation == 17:
            value = struct.pack('<Q', len(values[args[0]]))
        elif operation == 15:
            source, offset, size = args
            value = values[source][offset:offset + size]
            if len(value) != size:
                raise ValueError('graph slice escapes its retained input')
        elif operation == 8:
            if values[args[0]] != values[args[1]]:
                raise ValueError('native graph byte-equality condition failed')
            continue
        else:
            raise ValueError('this observer never compiles, launches, or publishes')
        if identity in values:
            raise ValueError('repeated graph identity')
        values[identity] = value
    return values[target]


class CoordinatorReleaseLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory(prefix='hia-typed-layout-author-') as directory:
            adapter, cls.holes, _ = author_adapter(
                Path(directory) / 'adapter',
                (ROOT / 'tools/hia_typed_native_coordinator.S').read_bytes())
        cls.prefix = elf_header() + adapter

    def check_layout(self, widths, nominal_width):
        images = tuple(bytes([17 + i]) * width for i, width in enumerate(widths))
        nominal = elf_header() + b'Z' * (nominal_width - 176)
        recipe = TypedCoordinatorRecipe()
        image_handles = tuple(recipe.literal(value) for value in images)
        nominal_handle = recipe.literal(nominal)
        output = recipe.expected_coordinator(
            self.prefix, self.holes, image_handles, nominal_handle)
        raw = evaluate_data_graph(recipe.nodes, output)
        self.assertEqual(len(raw), len(self.prefix) + sum(widths) + nominal_width)
        self.assertLessEqual(len(raw), (14 << 20) + (64 << 10))
        self.assertEqual(struct.unpack_from('<2Q', raw, 96), (len(raw), len(raw)))
        # Decode real x86 rel32 fields to absolute offsets, independently of
        # the graph's concatenation/length implementation.
        offset = len(self.prefix)
        for i, image in enumerate(images):
            site = 176 + self.holes[i]
            self.assertEqual(raw[site - 1], 0xe8)
            displacement, = struct.unpack_from('<i', raw, site)
            self.assertEqual(site + 4 + displacement, offset)
            self.assertEqual(raw[offset:offset + len(image)], image)
            offset += len(image)
        site = 176 + self.holes[6]
        self.assertEqual(raw[site - 3:site], b'\x48\x8d\x35')
        displacement, = struct.unpack_from('<i', raw, site)
        self.assertEqual(site + 4 + displacement, offset)
        self.assertEqual(raw[offset:], nominal)
        site = 176 + self.holes[7]
        self.assertEqual(raw[site - 1], 0xba)
        self.assertEqual(struct.unpack_from('<I', raw, site)[0], nominal_width)
        actual_prefix = bytearray(raw[:len(self.prefix)])
        for at, count in ((96, 16), *((176 + hole, 4) for hole in self.holes)):
            actual_prefix[at:at + count] = bytes(count)
        self.assertEqual(bytes(actual_prefix), self.prefix)

    def test_distinct_widths_preserve_all_members_and_instruction_targets(self):
        self.check_layout((1, 7, 29, 257, 4097, 65539), 183)

    def test_original_maximum_roles_preserve_full_bytes_and_instruction_targets(self):
        self.check_layout((1 << 20,) * 6, 8 << 20)


if __name__ == '__main__':
    unittest.main()
