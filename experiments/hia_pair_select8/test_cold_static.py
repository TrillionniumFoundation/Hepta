"""VM comparisons, changed-byte refusals and an optional audited native run."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cold_static as s
from hepta.hia_program_runtime import _Machine, _Owner, _View


def _vm(program, data, capacity, workspace=0, steps=1024):
    machine = _Machine(program, steps, 0, None, 16)
    src = _Owner(-1, bytearray(data))
    dst = _Owner(-2, bytearray(b"\xa5" * capacity))
    tmp = _Owner(-3, bytearray(workspace))
    result, = machine.invoke(machine.functions["f0"], [_View(src, False), _View(dst, True), _View(tmp, True)])
    s.require(src.data == data and not machine.allocation_attempts, "VM input or heap changed")
    return result, bytes(dst.data), machine.steps


class FrontendInventoryTest(unittest.TestCase):
    def test_native_v2_witness_and_historical_mismatch(self):
        front = json.loads((HERE / "native-front.json").read_bytes())
        old = json.loads((HERE / "cold-static.json").read_bytes())
        rows = {key: {"assembly_sha256": row["v2"]["assembly_sha256"],
                      "native_wire_sha256": row["v2"]["wire_sha256"],
                      "core_sha256": row["v2"]["core_sha256"], "text": row["v2"]["x64"]}
                for key, row in front["rows"].items()}
        self.assertEqual(len(rows), 12)
        s.check_frontend_inventory(rows)
        for key in rows:
            for field in rows[key]:
                with self.subTest(key=key, field=field):
                    changed = {**rows, key: {**rows[key], field: rows[key][field] + "0"}}
                    with self.assertRaisesRegex(ValueError, "frontend inventory"):
                        s.check_frontend_inventory(changed)
        with self.assertRaisesRegex(ValueError, "frontend inventory"):
            s.check_frontend_inventory(dict(list(rows.items())[1:]))
        # Preserve the original evidence and report its one known error explicitly.
        self.assertEqual(set(rows), set(old["valid"]))
        self.assertEqual([(k, f) for k in sorted(rows) for f in rows[k]
                          if rows[k][f] != old["valid"][k][f]], [("0000", "native_wire_sha256")])
        with self.assertRaisesRegex(ValueError, "frontend inventory"):
            s.check_frontend_inventory(old["valid"])


class StaticTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.history = json.loads((HERE / "cold-static.json").read_text())
        cls.caller = s.n.assemble_program(s.ENTRY_SOURCE.read_bytes())
        cls.leaf = s.n.assemble_program(s.e.WRITER_SOURCE.read_bytes())
        name, pin, _ = s.APPLICATIONS["elf-linker"]
        source = (s.n.ROOT / name).read_bytes()
        s.require(s.digest(source) == pin, "linker source changed")
        linker = s.n.assemble_program(source)
        cls.flags = b"\0\1\1"  # compare.eq is false, choosing y
        cls.text = bytes.fromhex("89 f0 39 f7 0f 44 c7 c3")
        _, entry, _ = _vm(cls.caller, cls.flags, 752)
        _, obj, _ = _vm(cls.leaf, cls.text, 664)
        cls.images = []
        for pair in ((entry, obj), (obj, entry)):
            count, output, _ = _vm(linker, s._frame(pair), 4104, workspace=16 << 20, steps=5_000_000)
            s.require(count == 4096 and output[count:] == b"\xa5" * 8, "unexpected VM linker extent")
            cls.images.append(output[:count])

    def test_caller_and_all_allowed_arguments(self):
        self.assertEqual(self.caller.sha256, s.ENTRY_CORE_SHA)
        for flags in s.FLAGS:
            count, out, steps = _vm(self.caller, flags, 800)
            self.assertEqual((count, steps), (752, 561))
            self.assertEqual(s.digest(out[:count]), s.ENTRY_PINS[flags])
            self.assertEqual(out[count:], b"\xa5" * 48)
            s._caller_text(out[64:102], flags)
            code, tail, _ = _vm(self.caller, flags, 751)
            self.assertEqual((code, tail), (0xfffffffe, b"\xa5" * 751))

    def test_invalid_input_before_write(self):
        for flags in s.INVALID:
            for cap in (0, 752):
                code, output, _ = _vm(self.caller, flags, cap)
                self.assertEqual((code, output), (0xffffffff, b"\xa5" * cap))

    def test_vm_and_native_layouts(self):
        hashes = self.history["valid"]["0000"]["executables"]
        self.assertEqual([s.digest(x) for x in self.images], hashes[:2])
        for raw, reverse, name in zip(self.images, (False, True), ("entry_first", "leaf_first")):
            layout = s.bind(raw, self.flags, self.text, reverse)
            self.assertEqual(layout, self.history["layouts"][name])
            self.assertEqual(layout["calculate_offset"] - layout["call_offset"] - 5,
                             layout["displacement"])

    def test_one_mutation_at_every_file_position(self):
        for raw, reverse in zip(self.images, (False, True)):
            for i in range(len(raw)):
                changed = raw[:i] + bytes([raw[i] ^ 1]) + raw[i + 1:]
                with self.assertRaises(ValueError):
                    s.bind(changed, self.flags, self.text, reverse)

    def test_refuse_wrong_binding_before_execution(self):
        first = self.images[0]
        with patch.object(s.n, "execute") as execute:
            for changed, flags, text, rev in (
                    (first, self.flags, self.text, True), (first, bytes(3), self.text, False),
                    (first, self.flags, self.text[:5] + b"\x45" + self.text[6:], False),
                    (first, self.flags, bytes(8), False), (first[:-1], self.flags, self.text, False),
                    (first + b"\0", self.flags, self.text, False), (bytearray(first), self.flags, self.text, False)):
                with self.assertRaises(ValueError):
                    s._execute(None, changed, flags, text, rev, 65)
            execute.assert_not_called()

    def test_unpinned_linker_or_writer_refused(self):
        with patch.object(s.n, "execute") as execute:
            with self.assertRaisesRegex(ValueError, "HIA linker"):
                s._link(None, bytes(149965), b"")
            with self.assertRaisesRegex(ValueError, "entry writer"):
                s._entry(None, bytes(11037), self.flags)
            execute.assert_not_called()


def native_audit():
    """Observe this driver only. Use a separate Python process for the audit hook."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-audit", action="store_true")
    parser.add_argument("--cold", type=Path, required=True)
    parser.add_argument("--cold-sha256", required=True)
    args = parser.parse_args()
    calls = Counter()

    def audit(event, data):
        if event == "subprocess.Popen":
            app, argv = data[:2]
            if app.startswith("/proc/self/fd/") and argv == [app]:
                calls["sealed"] += 1
            elif (app == sys.executable and len(argv) == 6 and argv[1:4] == ["-I", "-S", "-B"]
                  and argv[4] == str(s.n.ROOT / "tools/hia_selfhost_child.py")):
                calls["runner"] += 1
            else:
                raise ValueError("unlisted driver child")
        elif event in ("os.exec", "os.system", "os.spawn", "os.posix_spawn"):
            raise ValueError("unexpected driver launch")

    os.environ["PATH"] = "/nonexistent"
    sys.addaudithook(audit)
    with patch.object(s.e, "_link_object", side_effect=AssertionError("hosted link")), \
            patch.object(s.n, "_link", side_effect=AssertionError("hosted control")):
        record = s.run(args.cold, args.cold_sha256)
    s.require(calls == {"sealed": 472, "runner": 3}, "driver subprocess inventory differs")
    print(json.dumps(dict(calls), sort_keys=True), file=sys.stderr)
    print(json.dumps(record, sort_keys=True, indent=2))


if __name__ == "__main__":
    if "--native-audit" in sys.argv:
        native_audit()
    else:
        unittest.main()
