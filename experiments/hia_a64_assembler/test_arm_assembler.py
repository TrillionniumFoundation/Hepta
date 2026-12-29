"""Offline checks. No executable is run by this suite."""
from pathlib import Path
from struct import unpack_from
import sys
import unittest
from unittest.mock import patch
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arm_source as source
import qualify_arm as q
import checked


class ArmAssemblerTests(unittest.TestCase):
    def setUp(self):
        self.source = q.checked(HERE / "assembler.hepta", q.AS_V2)
        self.toggle = q.checked(HERE / "toggle.hepta", q.TEST)

    def test_checked_assembly_and_common_limits(self):
        original = source.assembly()
        self.assertEqual(q.pin(original), q.AS_V1)
        self.assertEqual(source.compact(original), self.source)
        module = source.driver.wide.admit(self.source)
        self.assertEqual(len(module.doc["functions"]), 62)
        self.assertEqual(len(module.packet), 357984)
        counts = [len(block["params"]) for f in module.doc["functions"] for block in f["blocks"]]
        self.assertLessEqual(max(counts), 16)
        self.assertEqual(q.pin(source.oracle(self.source)), q.ASM)

    def test_private_elf_layout(self):
        image = checked.admit(self.toggle)
        self.assertEqual(q.pin(image), q.ARM_APP)
        self.assertEqual(unpack_from("<HHIQ", image, 16), (2, 183, 1, 0x4000f0))
        self.assertEqual(unpack_from("<H", image, 56)[0], 3)
        rx, rw, stack = [unpack_from("<II6Q", image, 64 + i*56) for i in range(3)]
        self.assertEqual([r[:2] for r in (rx, rw, stack)], [(1, 5), (1, 6), (0x6474e551, 6)])
        self.assertEqual(rx[7], 65536)
        self.assertEqual(rw[7], 65536)
        self.assertLessEqual(rx[3] + rx[6], rw[3])
        c = source.caller
        self.assertLessEqual(rw[3], c.SOURCE)
        self.assertLessEqual(c.SOURCE + c.CAP + 1, c.OUTPUT)
        self.assertLessEqual(c.OUTPUT + c.CAP, c.CORE_WORK)
        self.assertLessEqual(c.CORE_WORK + c.CAP, rw[3] + rw[6])
        self.assertEqual([r[1] for r in source.statements() if r[0] == "blr"], [9])

    def test_only_checked_numbered_module_before_call(self):
        cases = [b"", bytes(q.CAP + 1), self.toggle.replace(b"const 32", b"const 256"),
                 self.toggle.replace(b"selfhost_exec", b"selfhost"),
                 self.toggle.replace(b"fn f0", b"fn named"),
                 self.toggle.replace(b"v0:readbuf", b"v0:u32"),
                 self.toggle.replace(b"v22", b"v2240"),
                 self.toggle.replace(b"v16,v17", b"v16,v11")]
        with patch.object(checked.subprocess, "run") as run:
            for raw in cases:
                with self.subTest(prefix=raw[:50]):
                    with self.assertRaises(ValueError):
                        checked.emit(raw, HERE / "missing")
            run.assert_not_called()

    def test_unknown_assembler(self):
        with patch.object(checked.subprocess, "run") as run:
            with self.assertRaisesRegex(ValueError, "unknown assembler"):
                checked.emit(self.toggle, HERE / "toggle.hepta")
            run.assert_not_called()

    def test_never_publish_failed_or_different_output(self):
        exe = HERE / "toggle.hepta"
        known = checked.admit(self.toggle)
        for code, out, err in ((2, known, b""), (0, known, b"unexpected"),
                               (0, known[:-1], b""), (0, known + b"x", b"")):
            process = SimpleNamespace(returncode=code, stdout=out, stderr=err)
            with patch.object(checked, "ASM", q.TEST), patch.object(checked.subprocess, "run", return_value=process):
                with self.assertRaisesRegex(ValueError, "refused|disagreement"):
                    checked.emit(self.toggle, exe, exe)


if __name__ == "__main__":
    unittest.main()
