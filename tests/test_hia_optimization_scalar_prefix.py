"""Bounded recursive scalar observations and strict separation from adoption."""
from copy import deepcopy
from hashlib import sha256
import ast
import inspect
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_optimization as scalar
from hepta import hia_optimization_scalar_prefix as prefix
from hepta import hia_program_runtime as runtime
from hepta.hia_program import WIDTHS, integer_range, verify_program
from hepta.hia_program_runtime import HIAProgramTrap, execute_program
from tests.test_hia_program import arithmetic, b, branch, c, f, i, jump, m, ret, resource_program
from tests.test_hia_optimization_scalar_cfg import modern, scalar_calls, swapping_loop


def limits(events=16, depth=8):
    return {"schema": prefix.LIMIT_SCHEMA, "event_limit": events, "call_depth_limit": depth}


def recursive(version=9, name="walk", callee=None):
    callee = name if callee is None else callee
    fn = f(name, [("n", "u8")], ["u8"], ["trap"], [
        b("entry", [("n", "u8")], [c("entry_zero", "u8", 0),
          i("compare.eq", ["n", "entry_zero"], [("done", "bool")])],
          branch("done", ("base", "n"), ("more", "n"))),
        b("base", [("ignored", "u8")], [c("answer", "u8", 7)], ret("answer")),
        b("more", [("current", "u8")], [c("zero", "u8", 0), c("one", "u8", 1),
          i("int.add.wrap", ["current", "zero"], [("same", "u8")]),
          i("int.sub.checked", ["same", "one"], [("next", "u8")]),
          i("call", ["next"], [("child", "u8")], function=callee),
          i("int.add.wrap", ["child", "zero"], [("result", "u8")])], ret("result")),
    ])
    document = modern(m(fn), version)
    document["exports"] = [name]
    return document


def wrapped_recursive(version=9):
    document = recursive(version)
    document["functions"].insert(0, f("entry", [("x", "u8")], ["u8"], ["trap"], [
        b("entry", [("x", "u8")], [i("call", ["x"], [("r", "u8")], function="walk")], ret("r"))]))
    document["functions"][0]["return_loans"] = [None]
    document["exports"] = ["entry"]
    return document


def changed_base(document):
    result = deepcopy(document)
    for fn in result["functions"]:
        for block in fn["blocks"]:
            if block["id"] == "base":
                block["ops"][0]["attrs"]["value"] = 8
    return result


def spin(version=9, typ="u8"):
    return modern(m(f("spin", [("x", typ)], [typ], [], [
        b("entry", [("x", typ)], [c("one", typ, 1),
          i("int.add.wrap", ["x", "one"], [("next", typ)]),
          i("call", ["next"], [("result", typ)], function="spin")], ret("result"))])), version)


def plain_result(version=9, value=1, typ="u8"):
    return modern(m(f("entry", [], [typ], [], [
        b("entry", [], [c("answer", typ, value)], ret("answer"))])), version)


def actual_result(document, entry, arguments):
    try:
        result = execute_program(document, entry, arguments, max_steps=100000)
        return "returned", result["values"]
    except HIAProgramTrap as error:
        return "trapped", error.code


def rehash(receipt):
    result = deepcopy(receipt)
    result.pop("verification_sha256", None)
    evidence = {k: v for k, v in result.items() if k != "elapsed_ns"}
    result["verification_sha256"] = sha256(json.dumps(evidence, sort_keys=True,
        separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    return result


class _PrefixCut(Exception):
    def __init__(self, reason):
        self.reason = reason


def concrete_prefix(document, entry, arguments, selected_limits):
    """Observe the unchanged real interpreter; do not copy its arithmetic.

    A Python line trace observes completed scalar segments and actual calls.
    A cutoff exception stops before the next segment. The original interpreter
    still computes every observed scalar value and every arithmetic trap.
    """
    checked = verify_program(document)
    code = runtime._Machine.invoke.__code__
    source = Path(inspect.getsourcefile(runtime._Machine)).read_text()
    tree = ast.parse(source)
    machine = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "_Machine")
    invoke = next(n for n in machine.body if isinstance(n, ast.FunctionDef) and n.name == "invoke")
    term_line = next(n.lineno for n in ast.walk(invoke)
        if isinstance(n, ast.If) and isinstance(n.test, ast.Compare)
        and any(isinstance(v, ast.Constant) and v.value == "ret" for v in n.test.comparators))
    events = []
    if selected_limits["event_limit"] == 0:
        return events, "event_limit"

    def record(event, stop=None):
        events.append(event)
        if stop is not None:
            raise _PrefixCut(stop)
        if len(events) == selected_limits["event_limit"]:
            raise _PrefixCut("event_limit")

    def trace(frame, kind, argument):
        if frame.f_code is not code:
            return trace
        local = frame.f_locals
        if kind == "call" and local["depth"] > 0:
            record({"kind": "call", "callee": local["fn"]["name"],
                    "arguments": list(local["arguments"])},
                   "call_depth_limit" if local["depth"] >= selected_limits["call_depth_limit"] else None)
        elif kind == "line" and frame.f_lineno == term_line:
            term, env = local["term"], local["env"]
            if term["op"] == "ret":
                event = {"kind": "return", "values": [env[n] for n in term["values"]]}
                if local["depth"] == 0:
                    events.append(event)  # let the original root return finish
                else:
                    record(event)
            elif term["op"] == "jump":
                record({"kind": "jump", "target": term["target"],
                        "arguments": [env[n] for n in term["args"]]})
            elif term["op"] == "branch":
                condition = env[term["cond"]]
                edge = term["then"] if condition else term["else"]
                record({"kind": "branch", "condition": condition, "target": edge["target"],
                        "arguments": [env[n] for n in edge["args"]]})
            # Explicit traps are observed only after the real VM raises them.
        return trace

    previous = sys.gettrace()
    try:
        sys.settrace(trace)
        execute_program(checked, entry, arguments, max_steps=100000)
        reason = "returned"
    except _PrefixCut as cutoff:
        reason = cutoff.reason
    except HIAProgramTrap as error:
        events.append({"kind": "trap", "code": error.code})
        reason = "first_trap"
    finally:
        sys.settrace(previous)
    return events, reason


def recorded_prefix(result, document, arguments, z3):
    """Evaluate the complete receipt for concrete inputs, independently of its explorer."""
    functions = {f["name"]: f for f in verify_program(document).as_dict()["functions"]}
    params = functions[result["entry"]]["params"]
    declarations, assignments = {}, []
    for index, (parameter, value) in enumerate(zip(params, arguments)):
        typ = parameter["type"]
        if typ == "unit":
            continue
        name = "prefix.input:" + str(index)
        variable = z3.Bool(name) if typ == "bool" else z3.BitVec(name, WIDTHS[typ])
        declarations[name] = variable
        literal = z3.BoolVal(value) if typ == "bool" else z3.BitVecVal(value, WIDTHS[typ])
        assignments.append((variable, literal))

    def evaluate(expression, typ):
        sort = "Bool" if typ == "bool" else "Int" if typ == "tag" else "(_ BitVec " + str(WIDTHS.get(typ, 8)) + ")"
        wire = "(declare-const prefix_observed " + sort + ") (assert (= prefix_observed " + expression + "))"
        equality = z3.parse_smt2_string(wire, decls=declarations)[0]
        value = z3.simplify(z3.substitute(equality.arg(1), *assignments))
        if typ == "bool":
            assert z3.is_true(value) or z3.is_false(value)
            return z3.is_true(value)
        if typ == "unit":
            assert value.as_long() == 0
            return None
        number = value.as_long()
        if typ.startswith("i") and number >= 1 << (WIDTHS[typ] - 1):
            number -= 1 << WIDTHS[typ]
        return number

    regions = [r for r in result["terminal_regions"] if evaluate(r["guard"], "bool")]
    assert len(regions) == 1, "actual input must have exactly one complete terminal prefix"
    region = regions[0]; events = []
    reverse_tags = {v: k for k, v in prefix.TRAP_TAGS.items()}
    for location in region["trace"]:
        observation = result["obligations"][location["query"]]["observations"]["base"]
        tag = evaluate(observation["first_trap_tag"], "tag")
        if tag:
            events.append({"kind": "trap", "code": reverse_tags[tag]})
            continue
        event = observation["nontrapping_event"]; fn = functions[location["function"]]
        if event["kind"] == "call":
            types = [p["type"] for p in functions[event["callee"]]["params"]]
            events.append({"kind": "call", "callee": event["callee"],
                "arguments": [evaluate(x, t) for x, t in zip(event["arguments"], types)]})
        elif event["kind"] == "return":
            events.append({"kind": "return", "values": [evaluate(x, t) for x, t in zip(event["values"], fn["returns"])]})
        else:
            condition = evaluate(event["condition"], "bool") if event["kind"] == "branch" else None
            edge = event["then"] if condition else event["else"] if condition is not None else event
            target = next(b for b in fn["blocks"] if b["id"] == edge["target"])
            row = {"kind": event["kind"], "target": edge["target"],
                   "arguments": [evaluate(x, p["type"]) for x, p in zip(edge["arguments"], target["params"])]}
            if condition is not None:
                row["condition"] = condition
            events.append(row)
    return events, region["reason"]


class ScalarRecursivePrefixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import z3
        if z3.get_version_string() != scalar.PINNED_Z3_VERSION:
            raise RuntimeError("the existing pinned Z3 profile is required; this gate must not skip")
        cls.z3 = z3

    def proof(self, left, right=None, *, entry="walk", events=16, depth=8, **policy):
        selected = {**prefix.DEFAULT_POLICY, "max_states": 1024,
                    "max_scalar_operations": 65536, **policy}
        return prefix.verify_scalar_recursive_prefix(left, left if right is None else right,
            entry=entry, prefix_limits=limits(events, depth), policy=selected)

    def assertPrefix(self, result):
        self.assertEqual(result["status"], "prefix_verified", result.get("reason"))
        self.assertEqual(result["schema"], prefix.SCHEMA)
        self.assertTrue(result["claims"]["finite_prefix_equivalence_checked"])
        self.assertTrue(result["claims"]["complete_reachable_prefix_domain_checked"])
        self.assertEqual(result["obligations"][result["coverage_query"]]["result"], "unsat")
        self.assertTrue(all(q["result"] == "unsat" for q in result["obligations"]
                            if q["kind"] == "event_equivalence"))
        for claim in ("whole_program_equivalence_proved", "unbounded_equivalence_proved",
                      "termination_proved", "backend_refinement_proved",
                      "recursive_native_refinement_proved", "native_execution_qualified",
                      "artifact_adoption_authority", "deployment_authority"):
            self.assertIs(result["claims"][claim], False)

    def test_direct_recursive_rewrite_v8_and_v9(self):
        for version in (8, 9):
            left = recursive(version); right = deepcopy(left)
            right["functions"][0]["blocks"][2]["ops"][2]["args"].reverse()
            result = self.proof(left, right, events=20, depth=5)
            self.assertPrefix(result)
            self.assertNotEqual(result["base_sha256"], result["candidate_sha256"])
            self.assertEqual(result["core_profile_selection"]["base"]["call_graph"], {"walk": ["walk"]})
            for n in (0, 1, 4, 8):
                self.assertEqual(actual_result(left, "walk", [n]), actual_result(right, "walk", [n]))
                self.assertEqual(recorded_prefix(result, left, [n], self.z3),
                    concrete_prefix(left, "walk", [n], result["prefix_limits"]))

    def test_mutual_recursion_has_actual_frames_not_assumed_callee_results(self):
        left = recursive(9, "even", "odd")
        left["functions"].extend(recursive(9, "odd", "even")["functions"])
        right = deepcopy(left)
        right["functions"][1]["blocks"][2]["ops"][2]["args"].reverse()
        result = self.proof(left, right, entry="even", events=20, depth=5)
        self.assertPrefix(result)
        self.assertEqual(result["core_profile_selection"]["base"]["call_graph"],
                         {"even": ["odd"], "odd": ["even"]})
        self.assertEqual(actual_result(left, "even", [3]), actual_result(right, "even", [3]))

    def test_only_after_event_bound_difference_is_not_whole_equivalence(self):
        left = recursive(); right = changed_base(left)
        short = self.proof(left, right, events=1)
        self.assertPrefix(short)
        self.assertEqual({x["reason"] for x in short["terminal_regions"]}, {"event_limit"})
        long = self.proof(left, right, events=2)
        self.assertEqual(long["status"], "rejected")
        self.assertEqual(long["counterexample_event"]["events_before"], 1)
        self.assertNotEqual(actual_result(left, "walk", [0]), actual_result(right, "walk", [0]))

    def test_only_after_depth_bound_difference_is_distinct_from_deeper_proof(self):
        left = wrapped_recursive(); right = changed_base(left)
        short = self.proof(left, right, entry="entry", events=10, depth=1)
        self.assertPrefix(short)
        self.assertEqual({x["reason"] for x in short["terminal_regions"]}, {"call_depth_limit"})
        self.assertEqual(self.proof(left, right, entry="entry", events=10, depth=2)["status"], "rejected")

    def test_zero_event_prefix_does_not_read_the_changed_result(self):
        result = self.proof(plain_result(value=1), plain_result(value=2), entry="entry", events=0)
        self.assertPrefix(result)
        self.assertEqual(result["statistics"]["scalar_operations_encoded"], 0)
        self.assertEqual(result["terminal_regions"][0]["trace"], [])

    def test_difference_before_first_call_is_rejected(self):
        left = spin(); right = deepcopy(left)
        right["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 2
        result = self.proof(left, right, entry="spin", events=1, depth=1)
        self.assertEqual(result["status"], "rejected")
        self.assertEqual(result["counterexample_event"]["events_before"], 0)

    def test_infinite_recursion_has_a_depth_stop_not_a_termination_claim(self):
        result = self.proof(spin(), entry="spin", events=20, depth=3)
        self.assertPrefix(result)
        self.assertEqual([(x["reason"], x["events"], x["depth"]) for x in result["terminal_regions"]],
                         [("call_depth_limit", 3, 3)])
        for argument in (0, 254, 255):
            self.assertEqual(recorded_prefix(result, spin(), [argument], self.z3),
                concrete_prefix(spin(), "spin", [argument], result["prefix_limits"]))

    def test_return_on_last_event_preserves_return_reason(self):
        result = self.proof(plain_result(), entry="entry", events=1, depth=1)
        self.assertPrefix(result)
        self.assertEqual(result["terminal_regions"][0]["reason"], "returned")

    def test_depth_stop_on_last_event_preserves_depth_reason(self):
        result = self.proof(spin(), entry="spin", events=1, depth=1)
        self.assertPrefix(result)
        self.assertEqual(result["terminal_regions"][0]["reason"], "call_depth_limit")

    def test_call_return_multiple_results_restore_the_caller(self):
        left = scalar_calls(9); right = deepcopy(left)
        right["functions"][-1]["blocks"][0]["ops"][0]["args"].reverse()
        result = self.proof(left, right, entry="calculate", events=16, depth=4)
        self.assertPrefix(result)
        self.assertIn("returned", {x["reason"] for x in result["terminal_regions"]})
        self.assertTrue(any(sum(e["kind"] == "return" for e in x["trace"]) >= 4
                            for x in result["terminal_regions"]))
        for args in ((1, 2), (7, 0), (2**32-1, 1)):
            self.assertEqual(actual_result(left, "calculate", list(args)),
                             actual_result(right, "calculate", list(args)))

    def test_loop_block_arguments_are_assigned_simultaneously(self):
        left = swapping_loop(8); right = deepcopy(left)
        right["functions"][0]["blocks"][2]["ops"][3]["args"].reverse()
        result = self.proof(left, right, entry="swap", events=10, depth=1)
        self.assertPrefix(result)
        self.assertIn("event_limit", {x["reason"] for x in result["terminal_regions"]})
        for n in (0, 1, 2, 5):
            self.assertEqual(actual_result(left, "swap", [n, 11, 19]),
                             actual_result(right, "swap", [n, 11, 19]))
            self.assertEqual(recorded_prefix(result, left, [n, 11, 19], self.z3),
                concrete_prefix(left, "swap", [n, 11, 19], result["prefix_limits"]))

    def test_only_selected_branch_edge_arguments_are_observed(self):
        left = modern(m(f("entry", [("condition", "bool")], ["u8"], [], [
            b("entry", [("condition", "bool")], [c("zero", "u8", 0), c("one", "u8", 1),
              i("select", ["condition", "one", "zero"], [("chosen", "u8")])],
              branch("condition", ("done", "chosen"), ("done", "zero"))),
            b("done", [("value", "u8")], [], ret("value"))])), 9)
        right = deepcopy(left)
        right["functions"][0]["blocks"][0]["ops"][-1] = c("chosen", "u8", 1)
        result = self.proof(left, right, entry="entry", events=2)
        self.assertPrefix(result)
        for value in (False, True):
            self.assertEqual(actual_result(left, "entry", [value]), actual_result(right, "entry", [value]))

    def test_changed_branch_condition_inside_prefix_is_rejected(self):
        left = recursive(); right = deepcopy(left)
        right["functions"][0]["blocks"][0]["ops"][1]["op"] = "compare.ne"
        self.assertEqual(self.proof(left, right, events=1)["status"], "rejected")

    def test_checked_and_wrapping_integer_semantics_at_every_declared_width(self):
        for typ in WIDTHS:
            with self.subTest(type=typ):
                left = modern(arithmetic("int.add.checked", typ), 9)
                right = deepcopy(left)
                right["functions"][0]["blocks"][0]["ops"][0]["args"].reverse()
                self.assertPrefix(self.proof(left, right, entry="calculate", events=1))
                wrapping = modern(arithmetic("int.add.wrap", typ), 9)
                # Keep the declared trap effect identical; only arithmetic differs.
                wrapping["functions"][0]["effects"] = left["functions"][0]["effects"]
                self.assertEqual(self.proof(left, wrapping, entry="calculate", events=1)["status"], "rejected")
                low, high = integer_range(typ)
                self.assertEqual(actual_result(left, "calculate", [high, 1]), ("trapped", "overflow"))
                self.assertNotEqual(actual_result(left, "calculate", [high, 1]),
                                    actual_result(wrapping, "calculate", [high, 1]))

    def test_first_division_trap_masks_later_overflow(self):
        left = modern(m(f("entry", [], ["u8"], ["trap"], [b("entry", [], [
            c("zero", "u8", 0), c("one", "u8", 1), c("max", "u8", 255),
            i("int.div.checked", ["one", "zero"], [("division", "u8")]),
            i("int.add.checked", ["max", "one"], [("overflow", "u8")]),
        ], ret("division"))])), 9)
        right = deepcopy(left)
        right["functions"][0]["blocks"][0]["ops"][-1]["op"] = "int.add.wrap"
        result = self.proof(left, right, entry="entry", events=1)
        self.assertPrefix(result)
        self.assertEqual(result["terminal_regions"][0]["reason"], "first_trap")
        self.assertEqual(actual_result(left, "entry", []), ("trapped", "division_by_zero"))
        self.assertEqual(actual_result(left, "entry", []), actual_result(right, "entry", []))
        self.assertEqual(recorded_prefix(result, left, [], self.z3),
            concrete_prefix(left, "entry", [], result["prefix_limits"]))
        reversed_order = deepcopy(left)
        operations = reversed_order["functions"][0]["blocks"][0]["ops"]
        operations[-2], operations[-1] = operations[-1], operations[-2]
        self.assertEqual(self.proof(left, reversed_order, entry="entry", events=1)["status"], "rejected")

    def test_signed_min_division_overflow_and_zero_are_distinct(self):
        left = modern(arithmetic("int.div.checked", "i8"), 8)
        right = deepcopy(left)
        right["functions"][0]["blocks"][0]["ops"][0]["op"] = "int.rem.checked"
        self.assertEqual(self.proof(left, right, entry="calculate", events=1)["status"], "rejected")
        self.assertEqual(actual_result(left, "calculate", [-128, -1]), ("trapped", "overflow"))
        self.assertEqual(actual_result(left, "calculate", [-128, 0]), ("trapped", "division_by_zero"))
        self.assertPrefix(self.proof(left, entry="calculate", events=1))

    def test_checked_cast_does_not_silently_become_wrapping_cast(self):
        left = modern(m(f("entry", [("x", "u16")], ["u8"], ["trap"], [
            b("entry", [("x", "u16")], [i("int.cast", ["x"], [("r", "u8")], mode="checked")], ret("r"))])), 9)
        right = deepcopy(left); right["functions"][0]["blocks"][0]["ops"][0]["attrs"]["mode"] = "wrap"
        self.assertEqual(self.proof(left, right, entry="entry", events=1)["status"], "rejected")
        self.assertEqual(actual_result(left, "entry", [256]), ("trapped", "overflow"))
        self.assertEqual(actual_result(right, "entry", [256]), ("returned", [0]))

    def test_explicit_trap_occurs_after_earlier_arithmetic_trap(self):
        left = modern(m(f("entry", [], [], ["trap"], [b("entry", [], [
            c("one", "u8", 1), c("zero", "u8", 0),
            i("int.div.checked", ["one", "zero"], [("ignored", "u8")])],
            {"op": "trap", "code": "user"})])), 9)
        result = self.proof(left, entry="entry", events=1)
        self.assertPrefix(result)
        self.assertEqual(actual_result(left, "entry", []), ("trapped", "division_by_zero"))
        query = next(q for q in result["obligations"] if q["kind"] == "event_equivalence")
        self.assertEqual(query["observations"]["base"]["nontrapping_event"]["code"], "user")

    def test_boolean_and_unit_parameters_have_exact_domains(self):
        left = modern(m(f("entry", [("flag", "bool"), ("nothing", "unit")], ["bool", "unit"], [], [
            b("entry", [("flag", "bool"), ("nothing", "unit")], [
                i("bool.not", ["flag"], [("once", "bool")]),
                i("bool.not", ["once"], [("result", "bool")])], ret("result", "nothing"))])), 9)
        right = deepcopy(left)
        right["functions"][0]["blocks"][0]["ops"] = [
            c("yes", "bool", True), i("bool.and", ["flag", "yes"], [("result", "bool")])]
        self.assertPrefix(self.proof(left, right, entry="entry", events=1))
        self.assertEqual(actual_result(left, "entry", [True, None]), actual_result(right, "entry", [True, None]))

    def test_original_dag_verifier_and_require_verified_still_refuse_recursion(self):
        document = recursive()
        self.assertPrefix(self.proof(document, events=4, depth=2))
        original = scalar.verify_optimization(document, document)
        self.assertEqual(original["status"], "unknown")
        self.assertIn("acyclic", original["reason"])
        with self.assertRaises(scalar.OptimizationRejected):
            scalar.require_verified(document, document)

    def test_neither_optimized_builder_adopts_a_recursive_prefix(self):
        document = spin()
        self.assertPrefix(self.proof(document, entry="spin", events=2, depth=2))
        with tempfile.TemporaryDirectory() as directory:
            for builder in (scalar.build_optimized_native, scalar.build_optimized_direct):
                destination = Path(directory) / builder.__name__
                with self.assertRaises(scalar.OptimizationRejected):
                    builder(document, document, destination)
                self.assertFalse(destination.exists())
        forged = self.proof(document, entry="spin", events=1, depth=1)
        self.assertEqual(scalar.verify_optimization(forged, forged)["status"], "rejected")

    def test_only_explicit_public_entry_is_selected(self):
        document = wrapped_recursive()
        self.assertEqual(self.proof(document, entry="walk")["status"], "unknown")
        self.assertEqual(self.proof(document, entry="missing")["status"], "unknown")
        self.assertPrefix(self.proof(document, entry="entry", events=1, depth=1))

    def test_resource_and_historical_or_cross_schema_programs_are_not_relabeled(self):
        resource = modern(resource_program(), 9)
        self.assertEqual(self.proof(resource, entry=resource["functions"][0]["name"])["status"], "unknown")
        historical = deepcopy(recursive()); historical["schema"] = "hepta.hia.program.v7"
        for fn in historical["functions"]:
            fn.pop("return_loans", None)
        self.assertEqual(self.proof(historical)["status"], "unknown")
        self.assertEqual(self.proof(recursive(8), recursive(9))["status"], "unknown")

    def test_changed_call_or_cfg_skeleton_is_not_inferred_equivalent(self):
        left = recursive(); right = deepcopy(left)
        right["functions"].append(deepcopy(right["functions"][0]))
        right["functions"][-1]["name"] = "other"
        right["functions"][-1]["blocks"][2]["ops"][4]["attrs"]["function"] = "other"
        self.assertEqual(self.proof(left, right)["status"], "unknown")
        changed = deepcopy(left)
        term = changed["functions"][0]["blocks"][0]["term"]
        term["then"], term["else"] = term["else"], term["then"]
        self.assertEqual(self.proof(left, changed)["status"], "unknown")

    def test_invalid_core_is_rejected_before_symbolic_execution(self):
        invalid = recursive()
        invalid["functions"][0]["blocks"][1]["term"]["values"] = ["does_not_exist"]
        result = self.proof(invalid)
        self.assertEqual(result["status"], "rejected")
        self.assertEqual(result["obligations"], [])

    def test_limits_are_explicit_detached_exact_integers(self):
        document = plain_result()
        for key, bad_values in {"event_limit": (True, -1, 129, 1.0),
                                 "call_depth_limit": (False, 0, 65, 1.0)}.items():
            for value in bad_values:
                malformed = limits(); malformed[key] = value
                with self.subTest(key=key, value=value), self.assertRaises(prefix.PrefixVerificationRejected):
                    prefix.verify_scalar_recursive_prefix(document, document, entry="entry", prefix_limits=malformed)
        class DictionaryImpostor(dict):
            pass
        with self.assertRaises(prefix.PrefixVerificationRejected):
            prefix.verify_scalar_recursive_prefix(document, document, entry="entry", prefix_limits=DictionaryImpostor(limits()))
        for malformed in (None, {**limits(), "assume_termination": True}, {**limits(), "schema": "old"}):
            with self.assertRaises(prefix.PrefixVerificationRejected):
                prefix.verify_scalar_recursive_prefix(document, document, entry="entry", prefix_limits=malformed)

    def test_policy_assumptions_and_bool_budgets_are_rejected(self):
        document = plain_result()
        for field, value in (("preconditions", ["x != 0"]), ("timeout_ms", True),
                             ("max_states", True), ("max_obligations", 4097),
                             ("max_scalar_operations", 65537), ("timeout_ms", 30001),
                             ("target", "unknown-target")):
            with self.subTest(field=field), self.assertRaises(prefix.PrefixVerificationRejected):
                self.proof(document, entry="entry", **{field: value})

    def test_state_query_and_dynamic_operation_budgets_never_shorten_success(self):
        for policy, reason in (({"max_states": 0}, "state"),
                               ({"max_obligations": 0}, "obligation"),
                               ({"max_scalar_operations": 5}, "operation")):
            result = self.proof(spin(), entry="spin", events=20, depth=8, **policy)
            self.assertEqual(result["status"], "unknown", result)
            self.assertIn(reason, result["reason"])
            self.assertFalse(result["claims"]["finite_prefix_equivalence_checked"])
        # Static pair fits: 4 operations. Repeated actual evaluation exceeds 5.
        self.assertGreater(result["statistics"]["states_visited"], 0)

    def test_zero_deadline_is_timeout_even_for_identical_programs(self):
        result = self.proof(plain_result(), entry="entry", timeout_ms=0)
        self.assertEqual(result["status"], "timeout")
        self.assertFalse(result["claims"]["finite_prefix_equivalence_checked"])

    def test_final_serialization_and_hash_share_the_original_deadline(self):
        real_wire, real_digest = prefix._wire, prefix._digest
        for slow_phase in (None, "serialization", "hash"):
            with self.subTest(slow_phase=slow_phase):
                now = [0]
                phases = []

                def delayed_wire(value):
                    data = real_wire(value)
                    if (type(value) is dict and value.get("schema") == prefix.SCHEMA
                            and value.get("status") == "prefix_verified"
                            and "verification_sha256" in value):
                        phases.append("serialization")
                        now[0] += 10 if slow_phase != "serialization" else 5_000_000_001
                    return data

                def delayed_digest(value):
                    digest = real_digest(value)
                    if type(value) is dict and value.get("schema") == prefix.SCHEMA and value.get("status") == "prefix_verified":
                        phases.append("hash")
                        now[0] += 20 if slow_phase != "hash" else 5_000_000_001
                    return digest

                with patch.object(prefix.time, "monotonic_ns", side_effect=lambda: now[0]), \
                        patch.object(prefix, "_wire", side_effect=delayed_wire), \
                        patch.object(prefix, "_digest", side_effect=delayed_digest):
                    result = self.proof(plain_result(), entry="entry", timeout_ms=5000)
                self.assertEqual(phases, ["hash", "serialization"])
                self.assertEqual(result["elapsed_ns"], now[0])
                self.assertEqual(rehash(result)["verification_sha256"], result["verification_sha256"])
                if slow_phase is None:
                    self.assertPrefix(result)
                    self.assertEqual(result["elapsed_ns"], 30)
                else:
                    self.assertEqual(result["status"], "timeout")
                    self.assertIn("evidence sealing", result["reason"])
                    self.assertGreater(result["elapsed_ns"], 5_000_000_000)
                    self.assertTrue(result["obligations"])
                    self.assertTrue(result["terminal_regions"])
                    self.assertFalse(any(result["claims"].values()))

    def test_elapsed_observation_is_strict_but_not_semantic_evidence(self):
        document = plain_result()
        result = self.proof(document, entry="entry", events=1)
        self.assertPrefix(result)
        end = result["policy"]["timeout_ms"] * 1_000_000
        for elapsed in (True, -1, None, "0", 1.5, end, end + 1):
            altered = deepcopy(result); altered["elapsed_ns"] = elapsed
            with self.subTest(elapsed=elapsed), \
                    patch.object(prefix, "verify_scalar_recursive_prefix") as fresh_call, \
                    self.assertRaises(prefix.PrefixVerificationRejected):
                prefix.recheck_scalar_recursive_prefix(altered, document, document, entry="entry",
                    prefix_limits=result["prefix_limits"], policy=result["policy"])
            fresh_call.assert_not_called()
        altered = deepcopy(result); altered["elapsed_ns"] = 0
        self.assertEqual(rehash(altered)["verification_sha256"], result["verification_sha256"])
        fresh = prefix.recheck_scalar_recursive_prefix(altered, document, document, entry="entry",
            prefix_limits=result["prefix_limits"], policy=result["policy"])
        self.assertPrefix(fresh)

    def test_solver_unknown_and_timeout_cannot_become_prefix_verified(self):
        z3 = self.z3; real_solver = z3.Solver
        for reason, expected in (("incomplete", "unknown"), ("timeout", "timeout")):
            class IncompleteSolver:
                def __init__(self, *args, **kwargs):
                    self.real = real_solver(*args, **kwargs)
                def add(self, *args):
                    return self.real.add(*args)
                def to_smt2(self):
                    return self.real.to_smt2()
                def set(self, **kwargs):
                    return self.real.set(**kwargs)
                def check(self):
                    return z3.unknown
                def reason_unknown(self):
                    return reason
            with patch.object(z3, "Solver", IncompleteSolver):
                result = self.proof(plain_result(), entry="entry")
            self.assertEqual(result["status"], expected)
            self.assertEqual(result["obligations"][0]["result"], "unknown")
            self.assertFalse(result["claims"]["complete_reachable_prefix_domain_checked"])

    def test_query_and_evidence_byte_limits_are_incomplete(self):
        for constant in ("MAX_QUERY_BYTES", "MAX_TOTAL_QUERY_BYTES"):
            with patch.object(prefix, constant, 1):
                result = self.proof(plain_result(), entry="entry")
            self.assertEqual(result["status"], "unknown")
            self.assertIn("byte budget", result["reason"])

    def test_postverification_checker_and_solver_drift_refuse_admission(self):
        actual_checker = prefix.checker_identity()
        changed_checker = {**actual_checker, "prefix_checker_sha256": "0" * 64}
        with patch.object(prefix, "checker_identity", side_effect=[actual_checker, changed_checker]):
            result = self.proof(plain_result(), entry="entry")
        self.assertEqual(result["status"], "unknown")
        actual_solver = scalar._solver_identity(self.z3)
        changed_solver = {**actual_solver, "library_sha256": "0" * 64}
        with patch.object(scalar, "_solver_identity", side_effect=[actual_solver, changed_solver]):
            result = self.proof(plain_result(), entry="entry")
        self.assertEqual(result["status"], "unknown")

    def test_fresh_recheck_binds_actual_inputs_limits_and_all_evidence(self):
        left = plain_result(); result = self.proof(left, entry="entry", events=1)
        self.assertPrefix(result)
        fresh = prefix.recheck_scalar_recursive_prefix(result, left, left, entry="entry",
            prefix_limits=result["prefix_limits"], policy=result["policy"])
        self.assertPrefix(fresh)
        with self.assertRaises(prefix.PrefixVerificationRejected):
            prefix.recheck_scalar_recursive_prefix(result, left, plain_result(value=2), entry="entry",
                prefix_limits=result["prefix_limits"], policy=result["policy"])
        with self.assertRaises(prefix.PrefixVerificationRejected):
            prefix.recheck_scalar_recursive_prefix(result, left, left, entry="entry",
                prefix_limits=limits(0), policy=result["policy"])

    def test_rehashed_claims_queries_and_cutoffs_do_not_grant_authority(self):
        left = plain_result(); result = self.proof(left, entry="entry", events=1)
        mutations = []
        changed = deepcopy(result); changed["claims"]["artifact_adoption_authority"] = True; mutations.append(changed)
        changed = deepcopy(result); changed["terminal_regions"][0]["reason"] = "event_limit"; mutations.append(changed)
        changed = deepcopy(result); changed["obligations"][0]["smt2"] += "\n; changed"; mutations.append(changed)
        changed = deepcopy(result); changed["backend_relation"]["recursive_native_refinement_established"] = True; mutations.append(changed)
        for changed in mutations:
            with self.assertRaises(prefix.PrefixVerificationRejected):
                prefix.recheck_scalar_recursive_prefix(rehash(changed), left, left, entry="entry",
                    prefix_limits=result["prefix_limits"], policy=result["policy"])

    def test_receipt_subclasses_and_nonprefix_status_are_rejected(self):
        document = plain_result(); result = self.proof(document, entry="entry", events=1)
        class ListImpostor(list):
            pass
        altered = deepcopy(result); altered["preconditions"] = ListImpostor()
        with self.assertRaises(prefix.PrefixVerificationRejected):
            prefix.recheck_scalar_recursive_prefix(altered, document, document, entry="entry",
                prefix_limits=result["prefix_limits"], policy=result["policy"])
        altered = deepcopy(result); altered["status"] = "verified"
        with self.assertRaises(prefix.PrefixVerificationRejected):
            prefix.recheck_scalar_recursive_prefix(rehash(altered), document, document, entry="entry",
                prefix_limits=result["prefix_limits"], policy=result["policy"])

    def test_complete_query_hashes_and_coverage_are_recomputable(self):
        result = self.proof(recursive(), events=4, depth=2)
        self.assertPrefix(result)
        for query in result["obligations"]:
            self.assertEqual(query["smt2_sha256"], sha256(query["smt2"].encode()).hexdigest())
        for region in result["terminal_regions"]:
            self.assertEqual(region["guard_sha256"], sha256(region["guard"].encode()).hexdigest())
            self.assertEqual(result["obligations"][region["reachability_query"]]["result"], "sat")
            self.assertLessEqual(region["events"], result["prefix_limits"]["event_limit"])
        self.assertEqual(rehash(result)["verification_sha256"], result["verification_sha256"])


if __name__ == "__main__":
    unittest.main()
