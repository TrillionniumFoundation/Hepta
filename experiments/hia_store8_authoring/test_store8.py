"""Byte-level comparisons against independently written assembly and three pinned encoders."""

from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from store8 import ExpansionRejected, asm, check
from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View

EXAMPLE = (HERE / "example.txt").read_bytes()
REFERENCE = b"""hia-asm.v1 hepta.hia.program.v9 packet
fn write(out:mutbuf,a:u8,b:u8) -> (usize) effects(write,trap) entry(start)
block start(out:mutbuf,a:u8,b:u8)
  first:usize = const() {"value":1}
  _ = buffer.store(out,first,a)
  second:usize = const() {"value":2}
  _ = buffer.store(out,second,b)
  last:usize = const() {"value":3}
  _ = buffer.store(out,last,a)
  ret(last)
end
"""
ENCODERS = [
    ("examples/hia_bootstrap/pair_select8.hepta",
     "17ac0ee70d478d609fd97901cd5a5d133b543978d5881dc201a112c652dcfc11",
     "mov if_false cmp di_si escape cmovcc if_true return_op"),
    ("experiments/hia_pair_select8/arm64/pair_select12.hepta",
     "1ece6fbf019d845a5df05b7c66996daba396a4e025def177dff57d3673ea51eb",
     "wzr zero one subs rn cond rm csel ret_a three ret_b ret_c"),
    ("examples/hia_bootstrap/pair_select.hepta",
     "cf74c128a5234c91b8d9ff1e7b89fdccfb2f88073d11476dcefb0530a42a9db9",
     "mov_eax mask mask mask mask rex_w and_reg rdi rex_w and_reg rsi rex_w xor_reg "
     "rcx_rcx rex_w cmp_reg rdi_rsi rex escape setcc cl rex_w test_reg rcx_rcx rex_w "
     "mov_reg if_false rex_w escape cmovne if_true return_op"),
]


def encoder_forms(ref, sequence):
    """Compare with an ordinary v2 author who already uses its conveniences."""
    v2 = ref.decode().replace("hia-asm.v1", "hia-asm.v2", 1)
    v2 = re.sub(r"block start\([^\n]*\)", "block start(*)", v2, count=1)
    v2 = re.sub(r'const\(\) \{"value":([0-9]+)\}', r"const \1", v2)
    begin, end = v2.index("  p0:usize"), v2.index("  written:u32")
    names = sequence.split()
    directives = []
    for base in range(0, len(names), 8):
        chunk = names[base:base + 8]
        items = ",".join(f"p{i}={value}" for i, value in enumerate(chunk, base))
        directives.append(f"  @store8 out[{base}:usize,{len(chunk)}] {items}\n")
    source = v2[:begin] + "".join(directives) + v2[end:]
    return v2.encode(), source.replace("hia-asm.v2", "hia-store8.v1", 1).encode()


def measure():
    rows = []
    for path, expected, sequence in ENCODERS:
        ref = (ROOT / path).read_bytes()
        if sha256(ref).hexdigest() != expected:
            raise ValueError(f"unexpected encoder bytes in {path}")
        ordinary, draft = encoder_forms(ref, sequence)
        expanded, canonical, report = check(draft, ref)
        if expanded != ordinary or canonical != ref:
            raise ValueError(f"unexpected expansion in {path}")
        rows.append(dict(encoder=path, reference_sha256=expected, core_sha256=report["core_sha256"],
                         v1_bytes=len(ref), v2_bytes=len(ordinary), author_bytes=len(draft),
                         v2_lines=ordinary.count(b"\n"), author_lines=draft.count(b"\n"),
                         stores=len(report["items"]), author_sha256=report["author_sha256"]))
    return rows


class TestStore8(unittest.TestCase):
    def test_encoders(self):
        rows = measure()
        self.assertEqual([row["stores"] for row in rows], [8, 12, 32])
        self.assertEqual(rows, json.loads((HERE / "sizes.json").read_text()))

    def test_exact_core_and_map(self):
        text = EXAMPLE.replace(b"block", "# 旧版的 @store8\nblock".encode())
        text = text.replace(b"last=a", b"last=a # @store8 not syntax").replace(b"\n", b"\r\n")
        expanded, canonical, report = check(text, REFERENCE)
        self.assertEqual(canonical, REFERENCE)
        self.assertTrue(report["reference_core_equal"])
        self.assertEqual(report["author_sha256"], sha256(text).hexdigest())
        self.assertEqual(report["expanded_sha256"], sha256(expanded).hexdigest())
        self.assertEqual(report["canonical_sha256"], sha256(canonical).hexdigest())
        self.assertEqual(report["core_sha256"], asm.assemble_program(REFERENCE).sha256)
        self.assertEqual(len(report["items"]), 3)
        for index, item in enumerate(report["items"]):
            token = text[item["byte_start"]:item["byte_end"]]
            self.assertEqual(token, (b"first=a", b"second=b", b"last=a")[index])
            self.assertEqual(item["line"], 5)
            for op, delta in (("const", 0), ("store", 1)):
                position = 2 * index + delta
                self.assertEqual(item[op + "_line"], 5 + position)
                self.assertEqual(item[op + "_canonical_line"], 4 + position)
                self.assertEqual(item[op + "_path"], "/functions/0/blocks/0/ops/" + str(position))

    def test_vm_prefixes(self):
        _, canonical, report = check(EXAMPLE)
        self.assertIsNone(report["reference_core_equal"])
        checked = asm.assemble_program(canonical)
        for capacity in range(6):
            machine = _Machine(checked, 16, 0, None, 1)
            out = _Owner(-1, bytearray([255] * capacity))
            args = [_View(out, True), 41, 42]
            if capacity < 4:
                with self.assertRaises(HIAProgramTrap) as error:
                    machine.invoke(machine.functions["write"], args)
                self.assertEqual(error.exception.code, "bounds")
            else:
                self.assertEqual(machine.invoke(machine.functions["write"], args), [3])
            self.assertEqual(out.data, bytes([255, 41, 42, 41, 255])[:capacity])
            self.assertEqual(machine.steps, (3, 3, 5, 7, 8, 8)[capacity])

    def test_plain_parser_stays_separate(self):
        for header in (b"hia-asm.v1", b"hia-asm.v2", b"hia-store8.v1"):
            text = EXAMPLE.replace(b"hia-store8.v1", header)
            with self.assertRaises(asm.HIAAssemblyRejected):
                asm.assemble_program(text)
            if header != b"hia-store8.v1":
                with self.assertRaises(ValueError):
                    check(text)

    def test_downstream_diagnostics(self):
        for old, new, code, token in (
            (b"first=a", b"first=ghost", "E_HIA_SSA", b"first=ghost"),
            (b"second=b", b"first=b", "E_HIA_SSA", b"first=b"),
            (b"mutbuf", b"readbuf", "E_HIA_TYPE", b"first=a"),
            (b"a:u8", b"a:u32", "E_HIA_TYPE", b"first=a"),
            (b"write,trap", b"trap", "E_HIA_EFFECT", None),
        ):
            text = EXAMPLE.replace(old, new)
            with self.subTest(change=new), self.assertRaises(ExpansionRejected) as error:
                check(text)
            self.assertEqual(error.exception.code, code)
            item = error.exception.item
            if token is None:
                self.assertIsNone(item)
            else:
                self.assertEqual(text[item["byte_start"]:item["byte_end"]], token)

    def test_reference_catches_offset_and_order_changes(self):
        for old, new in ((b"1:usize", b"2:usize"), (b"first=a,second=b", b"first=b,second=a")):
            with self.assertRaisesRegex(ValueError, "reference and expanded Core differ"):
                check(EXAMPLE.replace(old, new), REFERENCE)

    def test_malformed_directives(self):
        for old, new in (
            (b"1:usize", b"01:usize"), (b"1:usize", b"-1:usize"), (b"1:usize", b"1:u64"),
            (b"1:usize", b"18446744073709551614:usize"), (b",3]", b",2]"), (b",3]", b",0]"),
            (b"@store8", b"@store64"), (b"@store8", b"# @store8"), (b"first=a", b"first=#a"),
            (b"first=a", b"first=a,"), (b"second=b", b"second=a()"), (b"last=a", b"last=a\x00"),
            (b"first=a", b"x" * 129 + b"=a"), (b"out[1", b"out[\xff"), (b"last=a", b"last=a\rjunk"),
        ):
            with self.subTest(change=new), self.assertRaises(ValueError):
                check(EXAMPLE.replace(old, new))
        check(EXAMPLE.replace(b"1:usize", b"18446744073709551613:usize"))

    def test_expansion_limits(self):
        for text in (b"\n" * asm.MAX_LINES, b"#" * (asm.MAX_SOURCE_BYTES + 1),
                     EXAMPLE + b"#" * (asm.MAX_LINE_BYTES + 1),
                     EXAMPLE.replace(b"  @store8", b"\n" * (asm.MAX_LINES - 8) + b"  @store8"),
                     EXAMPLE.replace(b"3] first=a,second=b,last=a", b"257] " + b"q=a," * 256 + b"last=a")):
            with self.assertRaises(ValueError):
                check(text)

    def test_valid_input_but_expansion_too_large(self):
        block = b"#" * (asm.MAX_LINE_BYTES - 1) + b"\n"
        room = asm.MAX_SOURCE_BYTES - len(EXAMPLE)
        padded = EXAMPLE + block * (room // len(block)) + b"#" * (room % len(block))
        self.assertEqual(len(asm._source(padded)[0]), asm.MAX_SOURCE_BYTES)
        with self.assertRaisesRegex(ValueError, "expanded source exceeds"):
            check(padded)

    def test_multiple_directives_and_count_limit(self):
        entries = b",".join(b"q%d=a" % index for index in range(256))
        draft = EXAMPLE.replace(b"  @store8", b"  @store8 out[0:usize,256] " + entries + b"\n  @store8")
        _, _, report = check(draft)
        self.assertEqual(len(report["items"]), 259)
        self.assertEqual(report["items"][256]["const_path"], "/functions/0/blocks/0/ops/512")
        self.assertEqual(report["items"][256]["line"], 5)

    def test_no_speculative_stdout(self):
        command = [sys.executable, "-I", "-B", str(HERE / "store8.py"), str(HERE / "example.txt"), "--emit", "v1"]
        self.assertEqual(subprocess.check_output(command), REFERENCE)
        result = subprocess.run(command + ["--reference", str(ROOT / ENCODERS[0][0])], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(result.stdout)
        self.assertIn(b"reference and expanded Core differ", result.stderr)


if __name__ == "__main__":
    if sys.argv[1:] == ["--measure"]:
        print(json.dumps(measure(), sort_keys=True, indent=2))
    elif len(sys.argv) == 3 and sys.argv[1] == "--draft":
        path, digest, sequence = next(row for row in ENCODERS if row[0] == sys.argv[2])
        ref = (ROOT / path).read_bytes()
        if sha256(ref).hexdigest() != digest:
            raise ValueError(f"unexpected encoder bytes in {path}")
        ordinary, draft = encoder_forms(ref, sequence)
        check(draft, ref)
        sys.stdout.buffer.write(draft)
    else:
        unittest.main()
