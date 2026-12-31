"""Finite hosted Core reference checks for mixed three-result scalar tuples.

This does not exercise a native compiler or change the bounded selfhost ABI.
"""
import unittest

from hepta.hia_agent_assembly import HIAAssemblyRejected, assemble_program
from hepta.hia_program import execute_program


_SIGNED = (("i8", 8), ("i16", 16), ("i32", 32), ("i64", 64), ("isize", 64))


def _source(signed, rotation, *, wrong_return=False):
    types = (signed, "unit", "bool")
    order = tuple((rotation + index) % 3 for index in range(3))
    returns = ",".join(types[index] for index in order)
    params = ",".join(f"v{index}:{typ}" for index, typ in enumerate(types))
    results = ",".join(f"v{index + 3}:{types[slot]}"
                       for index, slot in enumerate(order))
    names = list(order)
    if wrong_return:
        # The signature and call stay unchanged. Only the callee swaps the
        # signed and boolean operands, which have different declared types.
        left, right = names.index(0), names.index(2)
        names[left], names[right] = names[right], names[left]
    ret = ",".join(f"v{index}" for index in names)
    return (
        "hia-asm.v1 hepta.hia.program.v8 mixed_scalar_tuple\n"
        f"fn f0({params}) -> ({returns}) effects() entry(b0)\n"
        f"block b0({params})\n"
        f'  {results} = call(v0,v1,v2) {{"function":"f1"}}\n'
        "  ret(v3,v4,v5)\nend\n"
        f"fn f1({params}) -> ({returns}) effects() entry(b0)\n"
        f"block b0({params})\n"
        f"  ret({ret})\nend\n"
    )


class ScalarThreeResultReferenceTests(unittest.TestCase):
    def test_signed_unit_bool_tuple_positions_and_endpoint_values(self):
        for signed, bits in _SIGNED:
            endpoints = ((-(1 << (bits - 1)), None, False),
                         ((1 << (bits - 1)) - 1, None, True))
            for rotation in range(3):
                program = assemble_program(_source(signed, rotation))
                for arguments in endpoints:
                    with self.subTest(signed=signed, rotation=rotation,
                                      arguments=arguments):
                        expected = list(arguments[rotation:] + arguments[:rotation])
                        result = execute_program(program, "f0", list(arguments))
                        self.assertEqual(result["status"], "returned")
                        self.assertEqual(result["values"], expected)
                        self.assertEqual(result["result"], expected)
                        self.assertEqual([type(value) for value in result["values"]],
                                         [type(value) for value in expected])

    def test_swapped_signed_and_bool_return_is_rejected(self):
        for signed, _ in _SIGNED:
            for rotation in range(3):
                with self.subTest(signed=signed, rotation=rotation):
                    with self.assertRaises(HIAAssemblyRejected) as caught:
                        assemble_program(_source(signed, rotation, wrong_return=True))
                    self.assertEqual(caught.exception.code, "E_HIA_TYPE")
                    self.assertEqual(caught.exception.phase, "core_verification")
                    self.assertIn("return type/arity mismatch", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
