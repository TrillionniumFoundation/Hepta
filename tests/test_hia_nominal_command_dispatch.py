"""Complete current-source and predecessor relations for nominal command dispatch."""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from hepta.hia_agent_assembly import _parse_assembly_document
from tools.generate_hia_core_register_bindings import function
from tools import generate_hia_nominal_request_admission as previous
from tools import generate_hia_nominal_command_dispatch as current

ROOT = Path(__file__).resolve().parents[1]


def identity(path):
    s = path.lstat()
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid,
            s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


class NominalCommandDispatchSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = current.fixture(ROOT)
        cls.new = {p: (ROOT / p).read_bytes() for p in current.NATIVE_PATHS}

    def test_every_complete_endpoint_replays_and_inverts(self):
        self.assertEqual({p: (len(raw), sha256(raw).hexdigest()) for p, raw in self.old.items()}, current.BASE)
        self.assertEqual(current.generated(ROOT), self.new)
        for path in current.NATIVE_PATHS:
            self.assertEqual(current.predecessor(path, self.new[path], ROOT), self.old[path])
            self.assertEqual(current.predecessor(path, self.old[path], ROOT), self.old[path])

    def test_all_original_owner_functions_and_header_policy_are_retained(self):
        old, new = self.old[current.OWNER].decode(), self.new[current.OWNER].decode()
        names = re.findall(r"^fn (\w+)\(", old, re.M)
        self.assertEqual(len(names), 77)
        self.assertIn("nominal_request_admission", names)
        for name in names:
            target = "f0_before_nominal_command_dispatch" if name == "f0" else name
            expected = function(old, name).group().replace("fn f0(", "fn " + target + "(", 1)
            self.assertEqual(function(new, target).group(), expected)
        self.assertEqual(old.splitlines()[0], new.splitlines()[0])
        self.assertIn(previous.BRIDGE.encode(), self.new[current.ADAPTER])

    def test_the_complete_adapter_remainder_handlers_and_syscalls_are_unchanged(self):
        old, new = self.old[current.ADAPTER].decode(), self.new[current.ADAPTER].decode()
        remainder = old
        for region in (current.DISPATCH, current.COMPARATOR, current.NAMES):
            self.assertEqual(remainder.count(region), 1)
            remainder = remainder.replace(region, "", 1)
        self.assertEqual(new.count(current.bridge()), 1)
        self.assertEqual(remainder, new.replace(current.bridge(), "", 1))
        self.assertEqual(old.count("\n syscall\n"), new.count("\n syscall\n"))
        self.assertNotIn("syscall", current.bridge())
        for name in ("argument_equal", "check_arg_byte", "different_argument"):
            self.assertNotIn(name, new)
        original_names = set(re.findall(r'\.asciz "([^"]+)"', current.NAMES))
        self.assertEqual(original_names, {name for name, _ in current.COMMANDS})
        self.assertEqual(old.count(" call argument_equal\n"), len(original_names))
        self.assertEqual(current.CAPACITY, max(len(name) + 1 for name in original_names))

    def test_complete_old_and_current_templates_match_their_real_sources(self):
        for generation in (self.old, self.new):
            self.assertEqual(previous.templates(generation[current.ADAPTER]),
                {p: generation[p] for p in (current.HEAD, current.TAIL, current.CORE)})
        # Removing the now-unused comparator/literals also changes the embedded
        # object; its current complete digest must be bound, not inherited.
        self.assertNotEqual(previous.object_bytes(self.old[current.ADAPTER], embedded=True),
                            previous.object_bytes(self.new[current.ADAPTER], embedded=True))

    def test_only_the_existing_complete_role15_digest_words_change(self):
        old, new = self.old[current.LINK].decode(), self.new[current.LINK].decode()
        a, b = function(old, "pin_3"), function(new, "pin_3")
        self.assertEqual(old[:a.start()], new[:b.start()])
        self.assertEqual(old[a.end():], new[b.end():])
        def normalize(text):
            for name in previous.PIN_VALUES:
                expression = r"(" + name + r':u64 = const\(\) \{"value":)\d+(\})'
                text, count = re.subn(expression, lambda match: match[1] + "DIGEST" + match[2], text)
                self.assertEqual(count, 1)
            return text
        self.assertEqual(normalize(a.group()), normalize(b.group()))
        self.assertEqual(current.pin_transform(self.old[current.LINK], self.old[current.ADAPTER],
                                               self.new[current.ADAPTER]), self.new[current.LINK])

    def test_command_decisions_are_read_only_and_original_limits_hold(self):
        doc = _parse_assembly_document(self.new[current.OWNER])
        names = {"nominal_command_dispatch", *("nominal_command_match_" + str(i) for i in range(1, 8))}
        selected = [f for f in doc["functions"] if f["name"] in names]
        self.assertEqual({f["name"] for f in selected}, names)
        for fn in selected:
            for block in fn["blocks"]:
                for op in block["ops"]:
                    self.assertNotIn(op["op"], ("buffer.store", "buffer.store.u64.le", "buffer.fill",
                                               "buffer.fill_range", "buffer.copy", "buffer.copy_range"))
        for path, raw in self.new.items():
            if path.endswith(".hepta"):
                stats = previous.check_program(raw)
                self.assertLessEqual(stats["functions"], 128)
                self.assertLessEqual(stats["blocks"], 1536)
                self.assertLessEqual(stats["operations"], 8192)
                self.assertLessEqual(stats["maximum_function_blocks"], 256)

    def test_two_complete_readers_compose_without_physical_native_sources(self):
        snapshot = {p: ((ROOT / p).read_bytes(), identity(ROOT / p))
                    for p in (*current.NATIVE_PATHS, current.FIXTURE, previous.FIXTURE)}
        with TemporaryDirectory(prefix="hia-nominal-command-reader-") as directory:
            root = Path(directory)
            for name in (current.FIXTURE, previous.FIXTURE):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / name).read_bytes())
            selected = dict(self.new)
            selected["unrelated"] = b"unchanged ordinary source"
            retained = current.retained_reader(selected.__getitem__, root)
            original = previous.retained_reader(retained, root)
            first = previous.fixture(root)
            for path in current.NATIVE_PATHS:
                self.assertFalse((root / path).exists())
                self.assertEqual(retained(path), self.old[path])
                self.assertEqual(original(path), first[path])
            self.assertEqual(original("unrelated"), selected["unrelated"])
        self.assertEqual(snapshot, {p: ((ROOT / p).read_bytes(), identity(ROOT / p)) for p in snapshot})

    def test_strict_current_reader_and_inverse_refuse_unrecorded_content(self):
        for path in current.NATIVE_PATHS:
            values = dict(self.new)
            values[path] += b"\n"
            with self.subTest(path=path), self.assertRaises(ValueError):
                current.retained_reader(values.__getitem__, ROOT)
        with self.assertRaises(ValueError):
            current.predecessor(current.OWNER, self.new[current.OWNER] + b"\n", ROOT)
        with self.assertRaises(ValueError):
            current.predecessor("ordinary-unrelated-source", b"unchanged bytes", ROOT)


if __name__ == "__main__":
    unittest.main()
