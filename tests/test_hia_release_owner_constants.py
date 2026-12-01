"""Exact constant writes and unchanged native compiler bounds for Worker owners."""
from hashlib import sha256
from pathlib import Path
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools import generate_hia_release_owner as release
from tools import generate_hia_worker_install_owner as worker
from tools.hia_selfhost_limits import MAX_INSTRUCTIONS
from tools.hia_worker_protocols import PROTOCOLS, canonical_module, protocol

ROOT = Path(__file__).resolve().parents[1]


class ReleaseOwnerConstantWritesTests(unittest.TestCase):
    def emitted_writes(self, raw, start=37):
        observed = []
        memory = bytearray(b'\xa5' * (start + len(raw) + 32))
        def put(w, at, value):
            observed.append((at, value))
            w[at:at + 8] = value.to_bytes(8, 'little')
            return 0
        namespace = {'put': put, 'mutbuf': object, 'u64': int}
        exec(release._CONSTANT_ZERO_WORDS, namespace)
        body = '\n'.join(release._constant_data_writes(start, raw))
        exec('def initialize(w):\n' + body + '\n', namespace)
        namespace['initialize'](memory)
        expected = [
            (start + offset, int.from_bytes((raw + b'\0')[offset:offset + 8].ljust(8, b'\0'), 'little'))
            for offset in range(0, len(raw) + 1, 8)
        ]
        before = bytearray(b'\xa5' * len(memory))
        for at, value in expected:
            before[at:at + 8] = value.to_bytes(8, 'little')
        self.assertEqual(observed, expected)
        self.assertEqual(memory, before)
        return observed

    def test_zero_tables_keep_every_word_terminator_and_neighbor(self):
        for size in (0, 1, 7, 8, 9, 63, 64, 65, 1023, 1024, 1025):
            with self.subTest(size=size):
                observed = self.emitted_writes(bytes(size))
                self.assertEqual(len(observed), size // 8 + 1)

    def test_nonzero_bytes_are_never_replaced_by_zero_initialization(self):
        for size in (64, 65, 1024):
            for at in (0, size // 2, size - 1):
                with self.subTest(size=size, nonzero_at=at):
                    raw = bytearray(size)
                    raw[at] = 0x80
                    self.assertFalse(any('constant_zero_words' in line
                                         for line in release._constant_data_writes(37, bytes(raw))))
                    self.emitted_writes(bytes(raw))
        self.emitted_writes(bytes(range(256)) * 4)

    def test_all_three_generated_owners_fit_the_original_instruction_boundary(self):
        self.assertEqual(MAX_INSTRUCTIONS, 8192)
        for number in PROTOCOLS:
            selected = protocol(number)
            name = selected.install_stem + '_owner'
            with self.subTest(protocol=number):
                doc = document(worker.policy_source(protocol=number), canonical_module(number, name))
                raw = render_assembly(doc).encode()
                physical = ROOT / 'examples/hia_bootstrap' / (name + '.hepta')
                self.assertEqual(physical.read_bytes(), raw,
                                 f'{name} differs from its actual current author: {sha256(raw).hexdigest()}')
                instructions = sum(' = ' in line for line in raw.decode().splitlines())
                self.assertLessEqual(instructions, 8192)
                self.assertLessEqual(len(doc['functions']), 128)
                self.assertLessEqual(sum(len(f['blocks']) for f in doc['functions']), 1536)


if __name__ == '__main__':
    unittest.main()
