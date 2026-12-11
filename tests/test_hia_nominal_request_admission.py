"""Complete source and ABI relations for nominal header admission."""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from tools.generate_hia_core_register_bindings import function
from tools import generate_hia_nominal_request_admission as admission

ROOT = Path(__file__).resolve().parents[1]


def identity(path):
    s = path.lstat()
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid,
            s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


class NominalRequestAdmissionSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = admission.fixture(ROOT)
        cls.current = {p: (ROOT / p).read_bytes() for p in admission.NATIVE_PATHS}

    def test_complete_endpoints_and_exact_inverses(self):
        self.assertEqual({p: (len(raw), sha256(raw).hexdigest()) for p, raw in self.old.items()}, admission.BASE)
        self.assertEqual(admission.generated(ROOT), self.current)
        for path in admission.NATIVE_PATHS:
            self.assertEqual(admission.predecessor(path, self.current[path], ROOT), self.old[path])
            self.assertEqual(admission.predecessor(path, self.old[path], ROOT), self.old[path])

    def test_all_original_owner_function_bodies_are_retained(self):
        old, new = self.old[admission.OWNER].decode(), self.current[admission.OWNER].decode()
        names = re.findall(r"^fn (\w+)\(", old, re.M)
        self.assertEqual(names, ["f" + str(i) for i in range(75)])
        self.assertEqual(old.splitlines()[0], new.splitlines()[0])
        for name in names:
            renamed = "f0_before_nominal_request_admission" if name == "f0" else name
            expected = function(old, name).group().replace("fn f0(", "fn " + renamed + "(", 1)
            self.assertEqual(function(new, renamed).group(), expected)
        new_names = set(re.findall(r"^fn (\w+)\(", new, re.M))
        self.assertEqual(new_names - set(names), {"f0_before_nominal_request_admission", "nominal_request_admission"})

    def test_complete_source_outside_the_admission_and_syscalls_are_retained(self):
        old, new = self.old[admission.ADAPTER], self.current[admission.ADAPTER]
        header, bridge = admission.HEADER.encode(), admission.BRIDGE.encode()
        self.assertEqual(old.count(header), 1)
        self.assertEqual(new.count(bridge), 1)
        self.assertEqual(old.split(header), new.split(bridge))
        self.assertNotIn(b"syscall", bridge)
        self.assertEqual(old.count(b"\n syscall\n"), new.count(b"\n syscall\n"))
        self.assertEqual(admission.object_bytes(old, embedded=True), admission.object_bytes(new, embedded=True))
        self.assertNotEqual(admission.object_bytes(old, embedded=False), admission.object_bytes(new, embedded=False))

    def test_all_complete_templates_replay_from_their_real_sources(self):
        for generation in (self.old, self.current):
            regenerated = admission.templates(generation[admission.ADAPTER])
            self.assertEqual({p: generation[p] for p in (admission.HEAD, admission.TAIL, admission.CORE)}, regenerated)

    def test_only_the_eight_existing_complete_digest_words_can_change(self):
        old, new = self.old[admission.LINK].decode(), self.current[admission.LINK].decode()
        old_match, new_match = function(old, "pin_3"), function(new, "pin_3")
        self.assertEqual(old[:old_match.start()], new[:new_match.start()])
        self.assertEqual(old[old_match.end():], new[new_match.end():])
        def normalized(text):
            for name in admission.PIN_VALUES:
                expression = r"(" + name + r':u64 = const\(\) \{"value":)\d+(\})'
                text, count = re.subn(expression, lambda item: item[1] + "DIGEST" + item[2], text)
                self.assertEqual(count, 1)
            return text
        self.assertEqual(normalized(old_match.group()), normalized(new_match.group()))
        self.assertEqual(admission.pin_transform(self.old[admission.LINK], self.old[admission.ADAPTER],
                                                self.current[admission.ADAPTER]), self.current[admission.LINK])

    def test_original_native_limits_and_owner_guard(self):
        for path, raw in self.current.items():
            if path.endswith(".hepta"):
                stats = admission.check_program(raw)
                self.assertLessEqual(stats["functions"], 128)
                self.assertLessEqual(stats["blocks"], 1536)
                self.assertLessEqual(stats["operations"], 8192)
                self.assertLessEqual(stats["maximum_function_blocks"], 256)
        # The only new entry is guarded by exact metadata length, magic, and
        # version; the normal owner's complete original entry is still called.
        text = self.current[admission.OWNER].decode()
        entry = function(text, "f0").group()
        self.assertIn('"function":"f0_before_nominal_request_admission"', entry)
        self.assertIn('"function":"nominal_request_admission"', entry)
        self.assertIn('{"value":16}', entry)
        self.assertIn('{"value":' + str(int.from_bytes(admission.MAGIC, "little")) + '}', entry)

    def test_complete_reader_uses_fixture_only_and_preserves_file_identity(self):
        paths = (*admission.NATIVE_PATHS, admission.FIXTURE)
        snapshot = {p: ((ROOT / p).read_bytes(), identity(ROOT / p)) for p in paths}
        with TemporaryDirectory(prefix="hia-nominal-request-reader-") as directory:
            root = Path(directory)
            fixture = root / admission.FIXTURE
            fixture.parent.mkdir(parents=True)
            fixture.write_bytes((ROOT / admission.FIXTURE).read_bytes())
            selected = dict(self.current)
            selected["ordinary-unrelated-source"] = b"unchanged ordinary source"
            read = admission.retained_reader(selected.__getitem__, root)
            for path in admission.NATIVE_PATHS:
                self.assertFalse((root / path).exists())
                self.assertEqual(read(path), self.old[path])
            self.assertEqual(read("ordinary-unrelated-source"), selected["ordinary-unrelated-source"])
        self.assertEqual(snapshot, {p: ((ROOT / p).read_bytes(), identity(ROOT / p)) for p in paths})

    def test_full_current_reader_and_inverse_refuse_unrecorded_sources(self):
        for path in admission.NATIVE_PATHS:
            selected = dict(self.current)
            selected[path] += b"\n"
            with self.subTest(path=path), self.assertRaises(ValueError):
                admission.retained_reader(selected.__getitem__, ROOT)
        with self.assertRaises(ValueError):
            admission.predecessor(admission.OWNER, self.current[admission.OWNER] + b"\n", ROOT)
        with self.assertRaises(ValueError):
            admission.predecessor("unrelated-source", b"ordinary bytes", ROOT)


if __name__ == "__main__":
    unittest.main()
