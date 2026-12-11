"""Complete source relations for the bounded publication loader successor."""
from hashlib import sha256
import unittest

from tools import generate_hia_publication_loader_admission as current
from tools.generate_hia_core_register_bindings import function


class PublicationLoaderAdmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = current.fixture()
        cls.new = current.generated()

    def test_every_native_endpoint_roundtrips_as_complete_bytes(self):
        self.assertEqual(set(self.new), set(current.NATIVE_PATHS))
        for path in current.NATIVE_PATHS:
            self.assertEqual(self.new[path], (current.ROOT / path).read_bytes())
            self.assertEqual(current.predecessor(path, self.new[path]), self.old[path])
            self.assertEqual(current.predecessor(path, self.old[path]), self.old[path])

    def test_successor_rejects_unrelated_complete_sources(self):
        for path, raw in self.new.items():
            with self.assertRaises(ValueError):
                current.predecessor(path, raw + b'\n')

    def test_all_carrier_bytes_outside_admission_are_retained(self):
        old, _ = current.previous.assembled_text(self.old[current.ADAPTER])
        new, _ = current.previous.assembled_text(self.new[current.ADAPTER])
        self.assertEqual(len(old), 14684)
        self.assertEqual(len(new), len(old))
        self.assertEqual(new[:current.START], old[:current.START])
        self.assertEqual(new[current.END:], old[current.END:])
        self.assertNotEqual(new[current.START:current.END], old[current.START:current.END])
        self.assertEqual(new[current.previous.OWNER_HOLE:current.previous.OWNER_HOLE+4], bytes(4))

    def test_complete_original_functions_survive_with_only_entry_rename(self):
        import re
        for path in (current.SOURCE, current.PACKER):
            old, new = self.old[path].decode(), self.new[path].decode()
            for name in re.findall(r'^fn (\w+)\(', old, re.M):
                target = 'f0_before_publication_loader_admission' if name == 'f0' else name
                expected = function(old, name).group().replace('fn f0(', 'fn ' + target + '(', 1)
                self.assertEqual(function(new, target).group(), expected)

    def test_original_compiler_limits_are_respected(self):
        for path in (current.SOURCE, current.PACKER):
            stats = current.check_program(self.new[path])
            self.assertLessEqual(stats['operations'], 8192)
            self.assertLessEqual(stats['functions'], 128)
            self.assertLessEqual(stats['blocks'], 1536)
            self.assertLessEqual(stats['maximum_function_blocks'], 256)

    def test_complete_retained_reader_preserves_unrelated_inputs(self):
        inputs = dict(self.new)
        inputs['unrelated'] = b'unmodified caller input'
        read = current.retained_reader(inputs.__getitem__)
        for path, raw in self.old.items():
            self.assertEqual(read(path), raw)
        self.assertEqual(read('unrelated'), inputs['unrelated'])
        inputs[current.ADAPTER] += b'\n'
        with self.assertRaises(ValueError):
            current.retained_reader(inputs.__getitem__)

    def test_predecessors_replay_the_complete_first_publication_author(self):
        first = current.previous
        old_first = first.fixture()
        carrier = first.adapter_transform(old_first[first.ADAPTER])
        self.assertEqual(carrier, self.old[current.ADAPTER])
        before = first.original_text(old_first[first.ADAPTER])
        after, _ = first.assembled_text(carrier)
        self.assertEqual(first.packer_transform(old_first[first.PACKER], before, after), self.old[current.PACKER])
        base = first.source_predecessor(self.old[current.SOURCE])
        self.assertEqual(first.source_transform(base), self.old[current.SOURCE])


if __name__ == '__main__':
    unittest.main()
