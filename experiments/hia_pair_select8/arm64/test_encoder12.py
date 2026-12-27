"""Check every two-byte descriptor, bounded writes, and the independent Clang table."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2])]
from hepta.hia_program_runtime import _Machine, _Owner, _View
from encoder12 import RELATIONS, _program, encode

REFERENCE_SHA256 = "237cc4c2539bfe7b6fef859e0ca2bffbaa466dce91856190cfed2ea1ba0bec79"
CLANG_SHA256 = "7e4d6422313004d3652ce436fc7fcf3a0fa0e5a3f5da4ecc350af6b51448824b"


def clang_table(clang):
    """Obtain text encodings only from the reviewed Debian Clang 20.1.8 binary."""
    clang = Path(clang).resolve(strict=True)
    if sha256(clang.read_bytes()).hexdigest() != CLANG_SHA256:
        raise ValueError("expected the reviewed Debian Clang 20.1.8")
    table = {}
    for relation, cc in zip(("eq", "ne", "lt", "le", "gt", "ge"),
                            ("eq", "ne", "lo", "ls", "hi", "hs"), strict=True):
        for direction in (0, 1):
            asm = f"cmp w0, w1\ncsel w0, w{direction}, w{1 - direction}, {cc}\nret\n"
            result = subprocess.run(
                [str(clang), "-cc1as", "-triple", "aarch64-linux-gnu", "-filetype",
                 "asm", "-show-encoding", "-o", "-", "-"],
                input=asm, capture_output=True, text=True, check=True, timeout=15)
            rows = re.findall(r"// encoding: (\[0x[0-9a-f]{2}(?:,0x[0-9a-f]{2}){3}\])",
                              result.stdout)
            if len(rows) != 3 or result.stderr:
                raise ValueError("expected three AArch64 encodings")
            table[f"{relation}:{direction}"] = "".join(re.findall(r"0x([a-f0-9]{2})", "".join(rows)))
    return table


class EncoderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (HERE / "reference.json").read_bytes()
        if sha256(raw).hexdigest() != REFERENCE_SHA256:
            raise ValueError("unexpected Clang byte table")
        cls.table = json.loads(raw)

    def test_twelve_forms(self):
        emitted = {f"{rel}:{d}": encode(i, d).hex()
                   for i, rel in enumerate(RELATIONS) for d in (0, 1)}
        self.assertEqual(emitted, self.table)
        self.assertEqual(len(set(emitted.values())), 12)

    def test_closed_python_request(self):
        for request in ((-1, 0), (6, 0), (0, 2), (0, -1), (0, True), (False, 0), (1.0, 0)):
            with self.assertRaises(ValueError):
                encode(*request)

    def test_vm_input_domain_and_transactional_writes(self):
        vm = _Machine(_program(), 2_000_000, 0, None, 1)

        def check(request, capacity, code, output=b""):
            src = _Owner(-1, bytearray(request))
            dst = _Owner(-2, bytearray([0xa5]) * capacity)
            scratch = _Owner(-3, bytearray(b"untouched"))
            before = vm.steps
            result = vm.invoke(vm.functions["f0"], [
                _View(src, False), _View(dst, True), _View(scratch, True)])
            self.assertLessEqual(vm.steps - before, 128)
            self.assertEqual(result, [code])
            self.assertEqual(dst.data, output.ljust(capacity, b"\xa5"))
            self.assertEqual(src.data, request)
            self.assertEqual(scratch.data, b"untouched")

        forms = {bytes((i, d)): bytes.fromhex(self.table[f"{rel}:{d}"])
                 for i, rel in enumerate(RELATIONS) for d in (0, 1)}
        for value in range(65536):
            request = value.to_bytes(2, "big")
            if request in forms:
                check(request, 12, 12, forms[request])
                check(request, 17, 12, forms[request])
                for size in range(12):
                    check(request, size, 0xfffffffe)
            else:
                check(request, 12, 0xffffffff)
        for request in (b"", b"\0", b"\0\0\0", b"x" * 1024):
            check(request, 12, 0xffffffff)
        self.assertFalse(vm.owners or vm.chains or vm.allocations)


if __name__ == "__main__":
    if "--clang" in sys.argv:
        idx = sys.argv.index("--clang")
        observed = clang_table(sys.argv[idx + 1])
        del sys.argv[idx:idx+2]
        if observed != json.loads((HERE / "reference.json").read_bytes()):
            raise ValueError("Clang output differs from the frozen reference")
    unittest.main()
