"""Small independent checks of flat instruction effects and fail-closed paths."""
import unittest

import z3 as z

from tools import qualify_hia_selfhost_flat as flat


class FlatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = (flat.ROOT / flat.fragments.SOURCE).read_text(encoding="ascii")
        cls.functions = flat.caller.assemble_program(source).as_dict()["functions"]

    def test_entry_layout(self):
        slots, frame = flat.layout(self.functions[0])
        self.assertEqual(frame, 7024)
        self.assertEqual([slots["v" + str(i)] for i in range(3)], [(-32, -24), (-48, -40), (-64, -56)])

    def test_wrapper_and_arg_count(self):
        entry = bytes.fromhex(
            "55 4889e5 4883ec40 4889bdc0ffffff 4889b5c8ffffff 488995d0ffffff 48898dd8ffffff "
            "4c8985e0ffffff 4c898de8ffffff 488dbdc0ffffff 488db5f8ffffff e809000000 488b85f8ffffff c9 c3")
        self.assertEqual(len(entry), 78)
        flat.wrapper(flat.decode(entry + b"\x55"), len(entry))
        with self.assertRaises(ValueError):
            flat.wrapper(flat.decode(entry.replace(b"\x4c\x89\x8d", b"\x4c\x89\x85") + b"\x55"), len(entry))

    def test_reject_mid_instruction_branch(self):
        with self.assertRaisesRegex(ValueError, "boundary"):
            flat.decode(bytes.fromhex("e801000000 4889e5"))

    def test_reject_unknown_instruction(self):
        with self.assertRaisesRegex(ValueError, "unexpected flat opcode"):
            flat.decode(b"\x90")

    def test_reject_invalid_short_guard(self):
        with self.assertRaisesRegex(ValueError, "short guard"):
            flat.decode(bytes.fromhex("7303 0f0b 55"))

    def test_reject_other_image(self):
        with self.assertRaisesRegex(ValueError, "wrong flat image"):
            flat.proof(self.functions, bytes(flat.fill.FLAT_BYTES), None)

    def result(self, raw):
        code = flat.decode(bytes.fromhex(raw))
        length = sum(i.size for i in code.values())
        fn = self.functions[0]
        blocks = {b["id"]: b for b in fn["blocks"]}
        ranges = {"f0": {k: (length + i, length + i + 1) for i, k in enumerate(blocks)}}
        ranges["f0"]["b1"] = 0, length
        descriptors, _ = flat.scan.scanner_inputs()
        inv, problem, trace, targets = flat.caller_case(fn, blocks, "b1", code, ranges, {}, {}, descriptors)
        self.assertEqual((trace, targets), ([], ["return"]))
        solver = z.Solver()
        solver.add(*flat.passes.domain(descriptors)[1:], inv, problem)
        return str(solver.check())

    def test_short_workspace_return(self):
        self.assertEqual(self.result("48b8feffffff00000000 488b95f8ffffff 48898200000000 c9 c3"), "unsat")

    def test_changed_error_code(self):
        self.assertEqual(self.result("48b8ffffffff00000000 488b95f8ffffff 48898200000000 c9 c3"), "sat")

    def test_nonzero_upper_half(self):
        self.assertEqual(self.result("48b8feffffff01000000 488b95f8ffffff 48898200000000 c9 c3"), "sat")

    def test_corrupt_result_pointer(self):
        self.assertEqual(self.result("48b8feffffff00000000 48ba0000000000000000 48898200000000 c9 c3"), "sat")

    def test_reject_other_return_slot(self):
        with self.assertRaisesRegex(ValueError, "unexpected result slot"):
            self.result("48b8feffffff00000000 488b95f8ffffff 48898208000000 c9 c3")

    def test_reject_missing_result(self):
        with self.assertRaisesRegex(ValueError, "unexpected return"):
            self.result("48b8feffffff00000000 c9 c3")
