"""Run with the Hepta checkout and Unicorn 2.1.4 on PYTHONPATH."""
import json
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
import sys
import unittest

sys.path[:0] = [str(Path(__file__).resolve().parents[4]), str(Path(__file__).resolve().parent)]
import hepta
from hepta.hia_agent_assembly import assemble_program
from reference import encode, emit

ROOT = Path(hepta.__file__).resolve().parents[1]
BASE = ROOT / "experiments/hia_worker_public_f0"
sys.path[:0] = [str(BASE / "byte_arm64"), str(BASE / "byte_graphs")]
from emulate import observe
import graphs


def records(*rows):
    return b"".join(bytes(row).ljust(12, b"\0") for row in rows)


ENTRY = (1, 1, 1)
RET = (22, 1)
EXAMPLE = b"""hia-asm.v2 hepta.hia.program.v9 byte_map
fn transform(x:u8) -> (u8) effects() entry(start)
block start(*)
  pred:bool = call(x) {"function":"truth"}
  branch pred left(x) right(pred,x)
block left(a:u8)
  ret(a)
block right(c:bool,b:u8)
  k:u8 = const() {"value":7}
  ret(k)
end
fn truth(x:u8) -> (bool) effects() entry(start)
block start(*)
  zero:u8 = const() {"value":0}
  positive:bool = compare.ne(x,zero)
  ret(positive)
end
"""
ROWS = (ENTRY, (21, 8, 1), (24, 2, 3, 1, 0, 0, 5, 2, 1),
        (2, 0, 1), RET, (2, 0, 2, 1), (3, 7, 1), (22, 3),
        (1, 2, 1), (3, 0, 1), (12, 1, 2), (22, 3))


def maximum_source():
    """Use all 144 rows and slot 27, with three calls at each non-leaf."""
    lines = ["hia-asm.v2 hepta.hia.program.v9 byte_map"]
    names = ["transform", "a", "b", "c"]
    for i, name in enumerate(names):
        lines += [f"fn {name}(x:u8) -> (u8) effects() entry(start)", "block start(*)"]
        value = "x"
        for j in range(5):
            lines += [f"  jump b{j}({value},{value},{value})", f"block b{j}(p{j}:u8,q{j}:u8,r{j}:u8)"]
            value = f"r{j}"
        for j in range(24):
            op = f"bit.not({value})"
            if i < 3 and j >= 21:
                op = f'call({value}) {{"function":"{names[i+1]}"}}'
            value = f"v{j}"
            lines.append(f"  {value}:u8 = {op}")
        lines += [f"  ret({value})", "end"]
    return ("\n".join(lines) + "\n").encode()


def invalid_cases():
    valid = records(*ROWS)
    cases = [
        b"", bytearray(valid), valid[:-1], valid + b"\x00", valid + bytes(144*12),
        records(ENTRY), records(ENTRY, RET, RET), records(ENTRY, RET, (2, 0, 1), RET),
        records(ENTRY, (3, 2, 2), RET), records(ENTRY, (7, 2), RET),
        records(ENTRY, (23, 2, 1), ENTRY, RET), records(ENTRY, (23, 0, 1)),
        records(ENTRY, (23, 2, 1), (2, 0, 1), (23, 2, 1)),
        records(ENTRY, *([(7, 1)] * 25), RET),
        records(ENTRY, *([(21, 6, 1)] * 4), RET, ENTRY, RET),
        records(*([ENTRY, RET] * 5)),
        records(ENTRY, (3, 1, 2), (13, 2, 2), RET),
        records(ENTRY, (3, 1, 2), (11, 1, 2), RET),
        records(ENTRY, (3, 1, 2), (20, 2, 2, 1), RET),
    ]
    for index, field, value in [
        (0, 2, 2), (1, 1, 3), (1, 1, 0), (1, 2, 0), (1, 3, 1),
        (2, 1, 1), (2, 2, 5), (2, 6, 255), (2, 7, 1), (2, 8, 0),
        (3, 1, 1), (5, 2, 0), (6, 2, 0), (7, 1, 1), (8, 1, 1),
        (9, 0, 25), (10, 2, 3), (11, 1, 0),
    ] + [(i, 11, 1) for i in range(len(ROWS))]:
        changed = bytearray(valid)
        changed[12*index + field] = value
        cases.append(bytes(changed))
    return cases


class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        q, model, _, _ = graphs.setup(ROOT)
        cls.cases = {**graphs.examples(q), **q.corpus()}
        cls.model = model

    def sweep(self, program):
        limits = self.model.bounds(program)
        expected, ticks = self.model.domain(program, limits)
        wire = encode(program)
        image = emit(wire)
        # Count every BL in the unpadded function bodies and check its target prologue.
        calls = {192: 256}
        for site in range(256, len(image), 4):
            word, = unpack_from("<I", image, site)
            if word >> 26 == 37:
                target = site + 4 * (word & 0x3ffffff)
                self.assertTrue(site < target < len(image))
                self.assertEqual(unpack_from("<II", image, target), (0xd10203ff, 0xf9003ffe))
                calls[site] = target
        self.assertEqual(len(calls), 1 + limits["call_sites"])
        for short in (False, True):
            observe(image, expected, calls, short)
        return wire, image, expected, ticks

    def test_original_graphs(self):
        roster = json.loads((BASE / "byte_machine/proof.json").read_bytes())["cases"]
        self.assertEqual(set(self.cases), set(roster))
        self.assertEqual(len(roster), 28)
        wires, images, codes = set(), set(), set()
        for name, source in sorted(self.cases.items()):
            with self.subTest(name=name):
                program = assemble_program(source)
                self.assertEqual(program.sha256, roster[name]["core"])
                wire, image, outputs, ticks = self.sweep(program)
                self.assertEqual(sha256(outputs).hexdigest(), roster[name]["outputs"])
                self.assertEqual(ticks, roster[name]["vm_ticks"])
                wires.add(wire)
                images.add(image)
                codes.update(wire[::12])
        self.assertEqual((len(wires), len(images)), (28, 28))
        self.assertEqual(codes, set(range(1, 25)))

    def test_asymmetric_branch_and_call_offsets(self):
        wire, image, outputs, _ = self.sweep(assemble_program(EXAMPLE))
        self.assertEqual(wire, records(*ROWS))
        self.assertEqual(outputs, b"\x07" + bytes(range(1, 256)))
        self.assertEqual(len(image), 256 + 40*4)
        self.assertEqual(unpack_from("<I", image, 192), (0x94000010,))
        self.assertEqual(unpack_from("<10I", image, 256 + 3*4), (
            0xb94003e0, 0x94000016, 0xb90007e0, 0xb94007e0, 0x34000060,
            0xb94003e0, 0x14000004, 0xb94007e0, 0xb94003e1, 0x14000006))

    def test_bool_equality_and_selection(self):
        source = EXAMPLE.replace(b"  branch pred", b"""  flag:bool = const() {"value":true}
  on:bool = compare.eq(pred,flag)
  choice:bool = select(on,pred,on)
  branch choice""")
        wire, _, outputs, _ = self.sweep(assemble_program(source))
        self.assertEqual(wire[24:60], records((3, 1, 2), (11, 2, 3), (20, 4, 2, 4)))
        self.assertEqual(outputs, b"\x07" + bytes(range(1, 256)))

    def test_simultaneous_bounds(self):
        program = assemble_program(maximum_source())
        wire, _, outputs, ticks = self.sweep(program)
        self.assertEqual(len(wire), 144*12)
        self.assertEqual(wire[-12:], records((22, 27)))
        self.assertEqual(self.model.bounds(program)["max_invocations"], 40)
        self.assertEqual(ticks, [1240, 1240])
        self.assertEqual(outputs, bytes(reversed(range(256))))

    def test_original_core_only(self):
        raw = assemble_program(EXAMPLE).as_dict()
        with self.assertRaises(ValueError):
            encode(dict(raw, schema="hepta.hia.program.v8", exports=["transform"]))
        with self.assertRaises(ValueError):
            encode(dict(raw, module="other"))
        raw["functions"][0]["blocks"][0]["term"]["cond"] = "x"
        with self.assertRaises(ValueError):
            encode(raw)
        lexical, typed = self.model.controls(self.cases)
        names = ["self_call", "helper_f0", "too_many_functions", "too_many_calls",
                 "too_many_blocks", "extra_operation_helper", "backward_jump"]
        for name, source in {**typed, **{k: lexical[k] for k in names}}.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                encode(assemble_program(source))

    def test_wire_rejections(self):
        cases = invalid_cases()
        for i, data in enumerate(cases):
            with self.subTest(case=i), self.assertRaises(ValueError):
                emit(data)


if __name__ == "__main__":
    unittest.main()
