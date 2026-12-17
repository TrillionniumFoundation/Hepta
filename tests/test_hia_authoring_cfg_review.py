"""Independent, pure-Core review controls for empty decision contraction.

The finite-state oracle below detects scalar divergence without equating a
shared interpreter step limit with semantics.  Resource observations use the
existing Python interpreter; no native code or native memory fixture is used.
These controls supplement, and do not claim to prove, the whole transform.
"""
from __future__ import annotations

from copy import deepcopy
from itertools import product
import unittest

from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_runtime import HIAProgramTrap, execute_program
from tests.test_hia_program import b, branch, c, f, i, jump, ret
from tools.hia_authoring_cfg import thread_authoring_branches


def document(*functions):
    return {"schema": "hepta.hia.program.v8", "module": "decision_review",
            "functions": list(functions)}


def finite_control_outcome(program, arguments):
    """Interpret the operation-free, finite-state fixture language directly.

    All values come from the finite input tuple.  Consequently a repeated
    (block, parameter-values) state proves divergence for these fixtures;
    there is no cutoff, randomized sample or production threading helper.
    """
    function = program["functions"][0]
    blocks = {block["id"]: block for block in function["blocks"]}
    name, values, seen = function["entry"], tuple(arguments), set()
    while True:
        state = (name, values)
        if state in seen:
            return ("diverges",)
        seen.add(state)
        block = blocks[name]
        assert not block["ops"], "oracle only admits operation-free fixtures"
        environment = dict(zip((param["name"] for param in block["params"]),
                               values, strict=True))
        term = block["term"]
        if term["op"] == "ret":
            return ("returned", tuple(environment[value] for value in term["values"]))
        if term["op"] == "jump":
            edge = term
        else:
            assert term["op"] == "branch"
            condition = environment[term["cond"]]
            assert type(condition) is bool
            edge = term["then"] if condition else term["else"]
        values = tuple(environment[value] for value in edge["args"])
        name = edge["target"]


def cyclic_fixture(entry_swaps, decision_swaps, relay_swaps, return_swap):
    def permuted(prefix, swaps):
        flags = [prefix + "c", prefix + "d"]
        numbers = [prefix + "x", prefix + "y"]
        return ((flags[::-1] if swaps[0] else flags)
                + (numbers[::-1] if swaps[1] else numbers))

    def parameters(prefix):
        return [(prefix + suffix, typ) for suffix, typ in
                (("c", "bool"), ("d", "bool"), ("x", "u8"), ("y", "u8"))]

    final_values = ["dx", "dy"] if not return_swap else ["dy", "dx"]
    return document(f("cycle", parameters("e"), ["u8", "u8"], [], [
        b("entry", parameters("e"), [], jump("decision", *permuted("e", entry_swaps))),
        b("decision", parameters("d"), [], branch("dc",
          ("relay", *permuted("d", decision_swaps)), ("finish", *final_values))),
        b("relay", parameters("r"), [], jump("decision", *permuted("r", relay_swaps))),
        b("finish", [("answer_x", "u8"), ("answer_y", "u8")], [], ret("answer_x", "answer_y")),
    ]))


def returned_loan_fixture(mode, child, trap):
    typ = mode + "buf"
    return_operations = [i("borrow." + mode, ["input"], [("nested", typ)])] if child else []
    forward = f("forward", [("input", typ)], [typ], [], [
        b("entry", [("input", typ)], return_operations, ret("nested" if child else "input"))])
    forward["return_loans"] = ["input"]
    params = [("condition", "bool"), ("length", "usize"), ("byte", "u8")]
    live = [("owner", "buffer"), ("parent", typ), ("returned", typ),
            ("index", "usize"), ("original_byte", "u8")]
    blocks = [b("entry", params, [
        i("buffer.new", ["length"], [("entry_owner", "buffer")]),
        i("borrow.mut", ["entry_owner"], [("initial", "mutbuf")]), c("zero", "usize", 0),
        i("buffer.store", ["initial", "zero", "byte"]), i("loan.end", ["initial"]),
        i("borrow." + mode, ["entry_owner"], [("entry_parent", typ)]),
        i("call", ["entry_parent"], [("entry_returned", typ)], function="forward"),
    ], jump("decision", "condition", "entry_owner", "entry_parent", "entry_returned", "zero", "byte")),
        b("decision", [("flag", "bool"), *live], [], branch("flag",
          ("left", *(name for name, _ in live)), ("right", *(name for name, _ in live))))]
    for arm, delta in (("left", 5), ("right", 11)):
        names = {name: arm + "_" + name for name, _ in live}
        operations = []
        if mode == "mut":
            operations += [c(arm + "_delta", "u8", delta),
                           i("int.add.wrap", [names["original_byte"], arm + "_delta"],
                             [(arm + "_changed", "u8")]),
                           i("buffer.store", [names["returned"], names["index"], arm + "_changed"])]
        index = names["index"]
        if trap:
            index = arm + "_bad_index"
            operations += [c(index, "usize", 100)]
        operations += [i("buffer.load", [names["returned"], index], [(arm + "_observed", "u8")]),
                       i("loan.end", [names["returned"]]),
                       i("buffer.load", [names["parent"], names["index"]], [(arm + "_parent_read", "u8")]),
                       i("loan.end", [names["parent"]]), i("owner.drop", [names["owner"]])]
        blocks.append(b(arm, [(names[name], typ_) for name, typ_ in live], operations,
                        ret(arm + "_observed", arm + "_parent_read")))
    return document(forward, f("run", params, ["u8", "u8"], ["alloc", "read", "write", "trap"], blocks))


def resource_outcome(program, arguments, **limits):
    try:
        report = execute_program(program, "run", arguments, **limits)
    except HIAProgramTrap as error:
        report = error.report
    return {"status": report["status"], "values": report.get("values"),
            "error": report.get("error", {}).get("code"), "resources": report["resources"]}


class AuthoringBranchIndependentReviewTests(unittest.TestCase):
    def test_exhaustive_finite_control_family_preserves_termination_and_divergence(self):
        permutations = list(product((False, True), repeat=2))
        outcomes = set()
        comparisons = 0
        for entry, decision, relay, reversed_return in product(
                permutations, permutations, permutations, (False, True)):
            original = cyclic_fixture(entry, decision, relay, reversed_return)
            candidate = thread_authoring_branches(original)
            self.assertEqual(len(candidate["functions"][0]["blocks"]), 3)
            for flags, numbers in product(product((False, True), repeat=2),
                                          ((0, 255), (17, 73), (11, 11))):
                arguments = (*flags, *numbers)
                before = finite_control_outcome(original, arguments)
                self.assertEqual(finite_control_outcome(candidate, arguments), before,
                                 (entry, decision, relay, reversed_return, arguments))
                outcomes.add(before[0])
                comparisons += 1
        self.assertEqual(comparisons, 1536)
        self.assertEqual(outcomes, {"returned", "diverges"})

    def test_same_successor_distinct_argument_lists_and_repeated_incoming_target(self):
        source = document(f("same_target", [("condition", "bool"), ("x", "u8"), ("y", "u8")],
                            ["u8", "u8"], [], [
            b("entry", [("condition", "bool"), ("x", "u8"), ("y", "u8")], [],
              branch("condition", ("decision", "condition", "y", "x"),
                     ("decision", "condition", "y", "x"))),
            b("decision", [("flag", "bool"), ("a", "u8"), ("z", "u8")], [],
              branch("flag", ("finish", "a", "z"), ("finish", "z", "a"))),
            b("finish", [("first", "u8"), ("second", "u8")], [], ret("first", "second")),
        ]))
        candidate = thread_authoring_branches(source)
        self.assertEqual(len(candidate["functions"][0]["blocks"]), 2)
        for condition, (x, y) in product((False, True), ((17, 73), (0, 255), (11, 11))):
            expected = [y, x] if condition else [x, y]
            for program in (source, candidate):
                self.assertEqual(execute_program(program, "same_target", [condition, x, y])["values"],
                                 expected)

    def test_returned_loan_origins_cleanup_and_trapped_resource_prefix_are_preserved(self):
        for mode, child, trap in product(("read", "mut"), (False, True), (False, True)):
            source = returned_loan_fixture(mode, child, trap)
            original = deepcopy(source)
            candidate = thread_authoring_branches(source)
            self.assertEqual(source, original)
            self.assertEqual(len(candidate["functions"][1]["blocks"]), 3)
            self.assertEqual(candidate["functions"][0]["return_loans"], ["input"])
            for condition, length, byte, fail_at in product(
                    (False, True), (1, 3), (0, 251, 255), (None, 1)):
                with self.subTest(mode=mode, child=child, trap=trap,
                                  condition=condition, length=length, byte=byte, fail_at=fail_at):
                    before = resource_outcome(source, [condition, length, byte], allocation_fail_at=fail_at)
                    after = resource_outcome(candidate, [condition, length, byte], allocation_fail_at=fail_at)
                    self.assertEqual(before, after)
                    if fail_at is not None:
                        self.assertEqual(after["error"], "allocation")
                    elif trap:
                        self.assertEqual(after["error"], "bounds")
                        self.assertEqual(after["resources"]["live_local_loans"], 2)
                        self.assertEqual(after["resources"]["live_owners"], 1)
                    else:
                        delta = (5 if condition else 11) if mode == "mut" else 0
                        expected = (byte + delta) % 256
                        self.assertEqual(after["values"], [expected, expected])
                        self.assertEqual(after["resources"]["allocations"], after["resources"]["frees"])
                        self.assertEqual(after["resources"]["loans_started"], 3)
                        self.assertEqual(after["resources"]["loans_ended"], 3)
                        self.assertEqual(after["resources"]["live_owners"], 0)
                        self.assertEqual(after["resources"]["live_local_loans"], 0)

    def test_verified_snapshot_is_supported_and_invalid_ssa_is_never_repaired(self):
        source = cyclic_fixture((False, False), (False, False), (False, False), False)
        checked = verify_program(source)
        self.assertEqual(thread_authoring_branches(checked), thread_authoring_branches(source))
        malformed = deepcopy(source)
        malformed["functions"][0]["blocks"][1]["params"][0]["name"] = "ec"
        malformed["functions"][0]["blocks"][1]["term"]["cond"] = "ec"
        with self.assertRaisesRegex(HIAProgramRejected, "E_HIA_SSA"):
            thread_authoring_branches(malformed)


if __name__ == "__main__":
    unittest.main()
