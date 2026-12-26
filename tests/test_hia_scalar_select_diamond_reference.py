"""Finite hosted scalar select and diamond-CFG agreement.

No resource operands, native execution, or host calls are used.
"""
from itertools import product
import unittest

from hepta.hia_program import verify_program
from hepta.hia_program_runtime import execute_program


def _scalar_cases():
    for width in (8, 16, 32, 64):
        yield "u" + str(width), _boundaries(width, False)
        yield "i" + str(width), _boundaries(width, True)
    yield "usize", _boundaries(64, False)
    yield "isize", _boundaries(64, True)
    yield "bool", (False, True)
    yield "unit", (None,)


def _boundaries(width, signed):
    modulus = 2 ** width
    half = modulus // 2
    patterns = (0, 1, half - 1, half, modulus - 2, modulus - 1)
    return tuple(v - modulus if signed and v >= half else v for v in patterns)


def _param(name, typ):
    return {"name": name, "type": typ}


def _block(name, params, ops, term):
    return {"id": name, "params": params, "ops": ops, "term": term}


def _ret(name):
    return {"op": "ret", "values": [name]}


def _jump(target, *args):
    return {"op": "jump", "target": target, "args": list(args)}


def _program(typ):
    arguments = [_param("condition", "bool"), _param("left", typ),
                 _param("right", typ)]
    select = _block("entry", arguments, [
        {"op": "select", "args": ["condition", "left", "right"],
         "out": [_param("chosen", typ)], "attrs": {}}
    ], _ret("chosen"))
    entry = _block("entry", arguments, [], {
        "op": "branch", "cond": "condition",
        "then": {"target": "take_left", "args": ["left", "right"]},
        "else": {"target": "take_right", "args": ["right", "left"]},
    })
    take_left = _block("take_left", [_param("lp", typ), _param("lq", typ)],
                       [], _jump("join", "lp", "lq"))
    take_right = _block("take_right", [_param("rp", typ), _param("rq", typ)],
                        [], _jump("join", "rp", "rq"))
    join = _block("join", [_param("value", typ), _param("other", typ)],
                  [], _ret("value"))

    def fn(name, blocks):
        return {"name": name, "params": arguments, "returns": [typ],
                "effects": [], "entry": "entry", "blocks": blocks}

    return verify_program({
        "schema": "hepta.hia.program.v1", "module": "select_diamond_reference",
        "functions": [fn("choose_select", [select]),
                      fn("choose_branch", [entry, take_left, take_right, join])],
    })


class ScalarSelectDiamondReferenceTests(unittest.TestCase):
    def test_scalar_select_and_branch_match_independent_choice(self):
        observations = 0
        for typ, values in _scalar_cases():
            self.assertEqual(len(set(values)), len(values))
            program = _program(typ)
            for condition, left, right in product((False, True), values, values):
                with self.subTest(typ=typ, condition=condition, left=left, right=right):
                    expected = left if condition else right
                    arguments = [condition, left, right]
                    for fn in ("choose_select", "choose_branch"):
                        result = execute_program(program, fn, arguments)
                        self.assertEqual(result["status"], "returned")
                        self.assertEqual(result["result"], expected)
                        self.assertEqual(result["values"], [expected])
                        self.assertIs(type(result["result"]), type(expected))
                        self.assertIs(type(result["values"][0]), type(expected))
                        observations += 1
        self.assertEqual(observations, 1460)


if __name__ == "__main__":
    unittest.main()
