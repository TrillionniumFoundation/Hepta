"""Source-preservation controls for the prepare compiler admission migration."""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import re
import unittest
from hepta.hia_agent_assembly import _parse_assembly_document
from tools.generate_hia_core_register_bindings import function
from tools import generate_hia_prepare_compiler_admission as admission

ROOT = Path(__file__).resolve().parents[1]

class PrepareCompilerAdmissionSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.current = {path: (ROOT / path).read_bytes() for path in admission.NATIVE_PATHS}
        cls.before = {path: admission.predecessor(path, raw)
                      for path, raw in cls.current.items()}

    def test_four_complete_sources_have_exact_inverses_and_forward_replays(self):
        self.assertEqual({p: sha256(b).hexdigest() for p, b in self.before.items()}, admission.BASE_SHA)
        self.assertEqual(admission.generated(ROOT), self.current)
        for path, raw in self.before.items():
            self.assertEqual(admission.TRANSFORMS[path](raw), self.current[path])

    def test_all_retained_adapter_and_packer_functions_keep_their_complete_bodies(self):
        for path, retained in ((admission.ADAPTER, 'f0_before_compiler_admission'),
                               (admission.PACKER, 'f0_before_compiler_admission_pack')):
            old, new = self.before[path].decode(), self.current[path].decode()
            names = re.findall(r'^fn (\w+)\(', old, re.M)
            self.assertEqual(old.splitlines()[0], new.splitlines()[0])
            if path == admission.ADAPTER:
                self.assertEqual(names, ['f' + str(i) for i in range(50)])
            for name in names:
                expected = function(old, name).group()
                target = retained if name == 'f0' else name
                if name == 'f0':
                    expected = expected.replace('fn f0(', 'fn ' + retained + '(', 1)
                self.assertEqual(function(new, target).group(), expected, (path, name))

    def test_wire_admission_is_read_only_and_within_original_compiler_limits(self):
        current = _parse_assembly_document(self.current[admission.ADAPTER])
        selected = {'f0', 'prepare_compiler_admission', 'prepare_compiler_reserved_zero'}
        functions = [f for f in current['functions'] if f['name'] in selected]
        self.assertEqual({f['name'] for f in functions}, selected)
        for f in functions:
            for b in f['blocks']:
                for op in b['ops']:
                    self.assertNotIn(op['op'], ('buffer.store', 'buffer.copy', 'buffer.fill'), (f['name'], op))
        for path in (admission.ADAPTER, admission.PACKER):
            admission.check_program(self.current[path])

    def test_both_assembly_sources_preserve_all_non_admission_bytes(self):
        old = admission.first.plumbing_bytes(self.before[admission.PLUMBING])
        new = admission.first.plumbing_bytes(self.current[admission.PLUMBING])
        self.assertEqual(len(old), 8830)
        self.assertEqual(len(new), len(old))
        self.assertEqual(old[:admission.BEGIN], new[:admission.BEGIN])
        self.assertEqual(old[admission.END:], new[admission.END:])
        self.assertEqual(old[admission.BEGIN:admission.END], admission.ORIGINAL_GUARD)
        self.assertEqual(new[admission.BEGIN:admission.END], admission.transport())
        for raw, combined in ((self.before[admission.BRIDGE], old),
                              (self.current[admission.BRIDGE], new)):
            bridge = admission.text_bytes(raw)
            self.assertEqual(bridge, combined[admission.BRIDGE_BASE:admission.BRIDGE_BASE + len(bridge)])

    def test_read_only_generation_preserves_complete_file_identity(self):
        def identity(path):
            st = path.lstat()
            return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
                    st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
        before = {p: identity(ROOT / p) for p in admission.NATIVE_PATHS}
        self.assertEqual(admission.generated(ROOT), self.current)
        self.assertEqual(before, {p: identity(ROOT / p) for p in admission.NATIVE_PATHS})

    def test_full_inverse_rejects_unrecorded_source_edits(self):
        for path, raw in self.current.items():
            with self.subTest(path=path), self.assertRaises(ValueError):
                admission.predecessor(path, raw + b'\n')
        with self.assertRaises(ValueError):
            admission.predecessor('unrelated-file', b'ordinary data')

if __name__ == '__main__':
    unittest.main()
