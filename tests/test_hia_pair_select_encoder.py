"""Execute the self-hosted encoder and inspect complete generated text."""
from pathlib import Path
import platform
import shutil
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from hepta.hia_safe_core_x64 import decode
from tools.hia_pair_select import SOURCE, build_encoder, encode
from tools.qualify_hia_selfhost_cli import execute


@unittest.skipUnless(platform.system() == "Linux"
                     and platform.machine().lower() in {"x86_64", "amd64"}
                     and shutil.which("ld"), "Linux x86-64 and GNU ld seed linker required")
class PairSelectEncoderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="hia-pair-select-test-")
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.encoder = build_encoder(cls.root)

    def test_twelve_sysv_leaf_forms(self):
        outputs = {}
        for relation, cc in enumerate((4, 5, 2, 6, 7, 3)):
            for order, (yes, no) in enumerate(((7, 6), (6, 7))):
                with self.subTest(relation=relation, order=order):
                    text = encode(self.encoder, bytes((relation, order)))
                    outputs[bytes((relation, order))] = text
                    self.assertEqual(len(text), 32)
                    self.assertEqual([(ins.op, ins.args) for ins in decode(text).values()], [
                        ("imm", (0, 0xffffffff)), ("and", (7, 0)), ("and", (6, 0)),
                        ("xor", (1, 1)), ("cmp", (7, 6)), ("setcc", (cc, 1)),
                        ("test", (1, 1)), ("mov", (0, no)), ("cmovne", (0, yes)),
                        ("ret", ())])
        self.assertEqual(len(set(outputs.values())), 12)
        self.check_vm_domain(outputs)

    def check_vm_domain(self, native):
        # Check every two-byte request in the independent Core VM. All
        # admitted text must match the real HIA executable byte for byte.
        machine = _Machine(assemble_program(SOURCE.read_bytes()), 2_000_000, 1024, None, 1)

        def run(request, size):
            src = _Owner(-1, bytearray(request))
            dst = _Owner(-2, bytearray([0xa5]) * size)
            scratch = _Owner(-3, bytearray())
            result = machine.invoke(machine.functions["f0"], [
                _View(src, False), _View(dst, True), _View(scratch, True)])
            self.assertEqual(src.data, request)
            return result, bytes(dst.data)

        for code in range(65536):
            request = code.to_bytes(2, "big")
            if request in native:
                self.assertEqual(run(request, 32), ([32], native[request]))
                self.assertEqual(run(request, 31), ([0xfffffffe], b"\xa5" * 31))
            else:
                self.assertEqual(run(request, 32), ([0xffffffff], b"\xa5" * 32))

    def test_encoder_itself_refuses_other_lengths_and_selectors(self):
        for i, request in enumerate((b"", b"\0", b"\0\0\0", b"\x06\0", b"\x05\x02",
                                     b"\xff\0", b"\0\xff", b"\xff\xff")):
            with self.subTest(request=request):
                receipt, text = execute(self.root, "refusal-" + str(i), self.encoder,
                                        request, empty_path=True)
                self.assertEqual((receipt["status"], receipt["returncode"], receipt["stderr_hex"], text),
                                 ("QUALIFICATION_FAILED", 2, "", b""))
                self.assertIs(receipt["cleanup"]["complete"], True)
                with self.assertRaises(ValueError):
                    encode(self.encoder, request)

    def test_foreign_encoder_or_mutable_input_refused(self):
        other = self.root / "different.elf"
        image = bytearray(self.encoder.read_bytes())
        image[-1] ^= 1
        other.write_bytes(image)
        with self.assertRaisesRegex(ValueError, "reviewed HIA image"):
            encode(other, b"\0\0")
        with self.assertRaisesRegex(ValueError, "exactly two bytes"):
            encode(self.encoder, bytearray(2))
