"""Differential controls for the Android static-link evidence."""
from copy import deepcopy
import argparse
from pathlib import Path
import shutil
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit
import repeat
import trace


class Evidence(unittest.TestCase):
    def setUp(self):
        self.doc = audit.retained()

    def mutation(self, keys, value):
        changed = deepcopy(self.doc)
        target = changed
        for k in keys[:-1]:
            target = target[k]
        self.assertNotEqual(target[keys[-1]], value)
        target[keys[-1]] = value
        with self.assertRaises(ValueError):
            audit.verify(changed)

    def test_image_chain(self):
        for path, value in (
            (("images", "compiler1", "object_sha256"), self.doc["images"]["edit1"]["object_sha256"]),
            (("images", "reader2", "text_sha256"), "1"*64),
            (("images", "writer3", "executable_sha256"), "1"*64),
            (("images", "linker1", "from_linker"), "bootstrap"),
            (("images", "roundtrip", "entry_offset"), 0),
            (("images", "reader0", "rw_bytes"), 0),
            (("images", "linker3", "relocations", "283"), 0),
            (("images", "edit3", "request_sha256"), "1"*64),
            (("phases", 4, "edited"), False),
            (("phases", 3, "previous", 1), "compiler3"),
            (("subjects", "linker", "core_sha256"), "1"*64),
            (("scalar", "hia_portable_u8_added", "observed_sha256"), "1"*64),
            (("cross_check", "machine"), "EM_AARCH64"),
        ):
            with self.subTest(path=path):
                self.mutation(path, value)

    def test_device_runs(self):
        for path, value in (
            (("cleanup_confirmed",), False),
            (("pin_rechecked",), False),
            (("runs", 0, "rows", -1, "rc"), 0),
            (("runs", 13, "rows", -3, "output_bytes"), 8),
            (("runs", 15, "rows", 0, "elapsed_ns"), 0),
            (("runs", 21, "rows", 0, "input_sha256"), "1"*64),
            (("runs", 31, "key"), "compiler3"),
            (("runs", 32, "rows", 0, "output_sha256"), "1"*64),
            (("runs", 38, "status"), 1),
            (("runs", 44, "rows", 30, "output_sha256"), "1"*64),
            (("runs", 48, "rows", -1, "rc"), 0),
            (("runs", 51, "loaded_after"), None),
            (("runs", 52, "first_index"), 0),
            (("runs", 56, "results_sha256"), "1"*64),
            (("runs", 64, "scalar_cases"), 2),
        ):
            with self.subTest(path=path):
                self.mutation(("device", *path), value)

    def test_clock_delta(self):
        good = audit.held("second.json", audit.SECOND)
        recovered = repeat.recover(self.doc, good)
        self.assertEqual(audit.pin(audit.canonical(recovered)), audit.FULL_SECOND)
        for which, value in ((0, []), (38, [5]), (51, [-1])):
            changed = deepcopy(good)
            changed[which][1] = value
            with self.assertRaises(ValueError):
                repeat.recover(self.doc, changed)
        with self.assertRaises(ValueError):
            repeat.recover(self.doc, repeat.measurements(self.doc))

    def test_host(self):
        self.mutation(("host_process_requests", "adb"), 1)
        observed = audit.held("trace.json", audit.TRACE)
        observed["counts"]["ld.lld"] = 1
        with self.assertRaises(ValueError):
            audit.host(self.doc, observed)
        observed = audit.held("trace.json", audit.TRACE)
        observed["binaries"]["git"] = "1"*64
        with self.assertRaises(ValueError):
            audit.host(self.doc, observed)

    def test_trace_parser(self):
        def line(path):
            return f'100 execve("{path}", [], []) = 0\n'
        paths = [Path(p).resolve(strict=True) for p in (sys.executable, HERE/"base.py", HERE/"trace.py")]
        labels = ["python", "git", "adb"]
        roles = dict(zip(paths, labels))
        rows = "".join(line(p) for p in paths)
        self.assertEqual(trace.launches(rows, roles), labels)
        for bad in ("", line(paths[0]), rows+line(paths[0]), rows+line(HERE/"audit.py"),
                    rows+line("relative"), rows+"101 execveat(", rows+'101 execve("\\123", [], [])'):
            with self.assertRaises(ValueError):
                trace.launches(bad, roles)


def gate_tests(root):
    """Inject test events in this dedicated process without launching any child."""
    sys.path.insert(0, str(root))
    from qualify_static import process_audit
    git = Path(shutil.which("git")).resolve(strict=True)
    fake_adb = Path(sys.executable).resolve(strict=True)
    counts, _ = process_audit(root, fake_adb)
    sys.audit("subprocess.Popen", str(git), [str(git), "-C", root, "show"], None, None)
    sys.audit("os.posix_spawn", str(fake_adb), [str(fake_adb)], None)
    for event, args in (("subprocess.Popen", (str(HERE/"audit.py"), ["clang"])),
                        ("subprocess.Popen", (str(git), [str(git), "-C", root, "status"])),
                        ("subprocess.Popen", (str(git), [str(git), "-C", HERE, "archive"])),
                        ("os.posix_spawn", (str(HERE/"base.py"), ["ld"])),
                        ("os.system", ("test",)), ("os.exec", ()), ("os.spawn", ()), ("os.fork", ())):
        try:
            sys.audit(event, *args)
        except ValueError:
            continue
        raise AssertionError("accepted "+event)
    audit.need(counts == {"git-show":1, "spawn-adb":1}, "gate event count")
    print("PASS two allowed events and eight denied host execution events")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    args = parser.parse_args()
    unittest.main(argv=sys.argv[:1], exit=False).result.wasSuccessful() or sys.exit(1)
    if args.root:
        gate_tests(args.root.resolve(strict=True))
