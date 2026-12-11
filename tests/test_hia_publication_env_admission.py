"""Complete source relations for the two publication env-root admission spans."""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
import unittest
from hepta.hia_agent_assembly import _parse_assembly_document
from hepta.hia_program import verify_program
from tools.generate_hia_core_register_bindings import function
from tools import generate_hia_publication_env_admission as admission

ROOT = Path(__file__).resolve().parents[1]
CURRENT_SHA = {
    admission.SOURCE: 'ac4512bbeb001edf4d13e90e359b626937a4cb51456a4a7287d4eaf0b3662733',
    admission.PACKER: '11ef804e405612b1f058c705f795c558ffa6e337844447f5a5e56c85ac155aa1',
    admission.ADAPTER: 'aa0af09a6a6d0839a259a3ac4110b4aff40bc2ed30f285d712001021f4ce63ae',
}

def identity(path):
    st = path.lstat()
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
            st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)

class PublicationEnvAdmissionSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.current = {p: (ROOT / p).read_bytes() for p in admission.NATIVE_PATHS}
        cls.before = {p: admission.predecessor(p, raw, ROOT) for p, raw in cls.current.items()}

    def test_complete_predecessors_and_current_generation(self):
        self.assertEqual({p: sha256(raw).hexdigest() for p, raw in self.before.items()}, admission.BASE_SHA)
        self.assertEqual({p: sha256(raw).hexdigest() for p, raw in self.current.items()}, CURRENT_SHA)
        self.assertEqual(admission.generated(ROOT), self.current)

    def test_all_retained_function_bodies_are_unchanged(self):
        for path, count in ((admission.SOURCE, 21), (admission.PACKER, 29)):
            before, current = self.before[path].decode(), self.current[path].decode()
            names = re.findall(r'^fn (\w+)\(', before, re.M)
            self.assertEqual(names, ['f' + str(i) for i in range(count)])
            self.assertEqual(before.splitlines()[0], current.splitlines()[0])
            for name in names:
                target = 'f0_before_publication_admission' if name == 'f0' else name
                old = function(before, name).group()
                if name == 'f0':
                    old = old.replace('fn f0(', 'fn ' + target + '(', 1)
                self.assertEqual(function(current, target).group(), old, (path, name))

    def test_every_machine_byte_outside_the_two_spans_is_retained(self):
        old = admission.original_text(self.before[admission.ADAPTER])
        new, _ = admission.assembled_text(self.current[admission.ADAPTER])
        self.assertEqual(len(old), 14684)
        self.assertEqual(len(new), len(old))
        self.assertEqual(admission.SPANS, ((0x184e, 0x19d9, 0x1d43, 1), (0x2e73, 0x3097, 0x3740, 2)))
        cursor = 0
        for start, end, _, _ in admission.SPANS:
            self.assertEqual(new[cursor:start], old[cursor:start])
            self.assertNotEqual(new[start:end], old[start:end])
            cursor = end
        self.assertEqual(new[cursor:], old[cursor:])
        self.assertEqual(sum(end-start for start, end, _, _ in admission.SPANS), 943)
        self.assertEqual(new[admission.OWNER_HOLE:admission.OWNER_HOLE+4], bytes(4))
        self.assertEqual(new[1217:1222], b'\xb9\x80\x20\x00\x00')
        self.assertEqual(admission.original_prefix(self.before[admission.PACKER], old)[64:], old)

    def test_policy_is_read_only_and_native_limits_are_unchanged(self):
        policy = _parse_assembly_document(self.current[admission.SOURCE])
        names = {'f0', 'publication_word', 'publication_admission', 'publication_bind_admission'}
        selected = [f for f in policy['functions'] if f['name'] in names]
        self.assertEqual({f['name'] for f in selected}, names)
        for f in selected:
            for block in f['blocks']:
                for op in block['ops']:
                    self.assertNotIn(op['op'], ('buffer.store', 'buffer.fill', 'buffer.copy'), (f['name'], op))
        for path in (admission.SOURCE, admission.PACKER):
            raw = self.current[path]
            doc = _parse_assembly_document(raw)
            verify_program(doc)
            counts = (len(doc['functions']), sum(len(f['blocks']) for f in doc['functions']),
                      sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),
                      max(len(f['blocks']) for f in doc['functions']))
            self.assertLessEqual(len(raw), 1 << 20)
            self.assertTrue(all(v <= bound for v, bound in zip(counts, (128, 1536, 8192, 256))), counts)

    def test_generation_does_not_modify_file_content_or_identity(self):
        paths = (*admission.NATIVE_PATHS, admission.FIXTURE)
        before = {p: ((ROOT/p).read_bytes(), identity(ROOT/p)) for p in paths}
        self.assertEqual(admission.generated(ROOT), self.current)
        self.assertEqual(before, {p: ((ROOT/p).read_bytes(), identity(ROOT/p)) for p in paths})

    def test_inverse_composes_without_rereading_physical_successor_endpoints(self):
        with TemporaryDirectory(prefix='hia-publication-predecessor-') as directory:
            root = Path(directory)
            target = root / admission.FIXTURE
            target.parent.mkdir(parents=True)
            shutil.copyfile(ROOT/admission.FIXTURE, target)
            values = dict(self.current)
            values['ordinary-retained-source'] = b'unchanged ordinary source'
            reader = admission.retained_reader(values.__getitem__, root)
            for path, before in self.before.items():
                self.assertEqual(reader(path), before)
                self.assertEqual(admission.predecessor(path, before, root), before)
            self.assertEqual(reader('ordinary-retained-source'), values['ordinary-retained-source'])

    def test_inverse_refuses_unrecorded_source_content(self):
        for path, raw in self.current.items():
            with self.subTest(path=path), self.assertRaises(ValueError):
                admission.predecessor(path, raw + b'\n', ROOT)
        with self.assertRaises(ValueError):
            admission.predecessor('unrelated-file', b'ordinary data', ROOT)
        with self.assertRaises(ValueError):
            admission.predecessor(admission.SOURCE, 'not bytes', ROOT)

if __name__ == '__main__':
    unittest.main()
