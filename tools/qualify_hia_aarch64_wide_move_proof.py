"""Prove a pinned constant-selector author against an explicit A64 wide-move model.

The 81 halfword classes cover every u64 value. Symbolic execution uses the exact
audited author AST; emitted words are interpreted by a separate MOVZ/N/K model.
This proves neither the HIA lowering implementation nor an entire ISA/checker.
The Python bridge, architectural model and Z3 remain explicit trusted inputs.
"""
from __future__ import annotations

import argparse
import ast
import copy
from hashlib import sha256
import itertools
import inspect
import json
import os
from pathlib import Path
import re
import stat
import time
import traceback

import z3

EXPECTED_AST = "2e2a48aef07cf4993c386405044236b444a38f4885e1493708a5d0bb949ff815"
MASK = (1 << 64) - 1
INPUT_LIMIT = 1 << 20
IDENTITY_FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
                   "st_size", "st_mtime_ns", "st_ctime_ns")


def read_snapshot(path, limit=INPUT_LIMIT):
    """Bound actual reads and reject nonregular, linked or changing inputs."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                or before.st_size > limit or limit < 1):
            raise ValueError("bounded single-link ordinary input required")
        chunks, count = [], 0
        while count <= limit:
            part = os.read(fd, min(65536, limit + 1 - count))
            if not part:
                break
            chunks.append(part)
            count += len(part)
        identity = tuple(getattr(before, key) for key in IDENTITY_FIELDS)
        after = tuple(getattr(os.fstat(fd), key) for key in IDENTITY_FIELDS)
        named = tuple(getattr(os.stat(path, follow_symlinks=False), key) for key in IDENTITY_FIELDS)
        if count != before.st_size or count > limit or identity != after or identity != named:
            raise ValueError("complete input changed during read")
        return b"".join(chunks), identity
    finally:
        os.close(fd)


def concrete_author(node, value, rd):
    words = []
    def emit(output, workspace, word):
        if type(word) is not int or not 0 <= word <= MASK:
            raise ValueError("concrete author did not emit a u64")
        words.append(word)
        return 0
    scope = {"__builtins__": {}, "mutbuf": object, "u64": int,
             "choose": lambda condition, left, right: left if condition else right,
             "emit4": emit}
    module = ast.Module(body=[copy.deepcopy(node)], type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), "<concrete-pinned-ast>", "exec"), scope)
    if scope["a64_constant"](None, None, rd, value) != 0:
        raise ValueError("concrete author returned an error")
    return words


def concrete_decode(words, rd, initial):
    """A separate integer bitfield interpreter for saved SAT witnesses."""
    state = initial
    for word in words:
        if not 0 <= word < 1 << 32 or word & 31 != rd:
            raise ValueError("concrete word or destination invalid")
        tag = word & 0xFF800000
        shift = ((word >> 21) & 3) * 16
        field = ((word >> 5) & 65535) << shift
        if tag == 0xD2800000:
            state = field
        elif tag == 0x92800000:
            state = (~field) & MASK
        elif tag == 0xF2800000:
            state = (state & ~(65535 << shift)) | field
        else:
            raise ValueError("not a modeled wide-move instruction")
        if rd == 31:
            state = 0
    return state


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def bv(value):
    return value.term if isinstance(value, Word) else z3.BitVecVal(value & MASK, 64)


class Condition:
    def __init__(self, engine, term):
        self.engine, self.term = engine, term

    def __bool__(self):
        negative = self.engine.solver.check(z3.Not(self.term))
        if negative == z3.unsat:
            result = True
        else:
            positive = self.engine.solver.check(self.term)
            if positive != z3.unsat or negative != z3.sat:
                raise ValueError("branch is not determined by this complete class, or solver is unknown")
            result = False
        self.engine.conditions.append(self.term if result else z3.Not(self.term))
        return result


class Word:
    def __init__(self, engine, term):
        self.engine, self.term = engine, z3.simplify(term)

    def __and__(self, other): return Word(self.engine, self.term & bv(other))
    def __rand__(self, other): return self & other
    def __or__(self, other): return Word(self.engine, self.term | bv(other))
    def __ror__(self, other): return self | other
    def __xor__(self, other): return Word(self.engine, self.term ^ bv(other))
    def __rxor__(self, other): return self ^ other
    def __lshift__(self, other): return Word(self.engine, self.term << bv(other))
    def __rshift__(self, other): return Word(self.engine, z3.LShR(self.term, bv(other)))
    def __eq__(self, other): return Condition(self.engine, self.term == bv(other))
    def __ne__(self, other): return Condition(self.engine, self.term != bv(other))


def class_constraint(value, classes):
    terms = []
    for half, kind in enumerate(classes):
        part = z3.Extract(half * 16 + 15, half * 16, value)
        terms.append(part == kind if kind in (0, 65535) else z3.And(part != 0, part != 65535))
    return z3.And(*terms)


def canonical_ast_dump(node):
    # Newer Python versions may omit empty AST fields by default. Keep the
    # complete 3.12 structural representation and its existing exact pin.
    options = {"show_empty": True} if "show_empty" in inspect.signature(ast.dump).parameters else {}
    return ast.dump(node, include_attributes=False, **options)


def selector_ast(raw):
    module = ast.parse(raw.decode("utf-8"))
    sources = [node.value for node in module.body if isinstance(node, ast.Assign)
               and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
               and node.targets[0].id == "SOURCE"]
    if len(sources) != 1:
        raise ValueError("one literal selector source required")
    author = ast.literal_eval(sources[0])
    functions = [n for n in ast.parse(author).body if isinstance(n, ast.FunctionDef) and n.name == "a64_constant"]
    if len(functions) != 1:
        raise ValueError("one audited constant selector required")
    node = functions[0]
    digest = sha256(canonical_ast_dump(node).encode()).hexdigest()
    if digest != EXPECTED_AST:
        raise ValueError("selector differs from the exact audited bounded AST")
    return node, digest


class Execution:
    def __init__(self, classes):
        self.value = z3.BitVec("value", 64)
        self.rd = z3.BitVec("rd", 64)
        self.initial = z3.BitVec("initial_destination", 64)
        self.constraint = z3.And(class_constraint(self.value, classes), z3.ULE(self.rd, 31))
        self.solver = z3.Solver()
        self.solver.set(timeout=5000)
        self.solver.add(self.constraint)
        if self.solver.check() != z3.sat:
            raise ValueError("each complete class must be satisfiable")
        self.conditions, self.words = [], []

    def emit(self, output, workspace, word):
        self.words.append(bv(word))
        return 0

    def run_author(self, node):
        scope = {"__builtins__": {}, "mutbuf": object, "u64": int,
                 "choose": lambda condition, left, right: left if condition else right,
                 "emit4": self.emit}
        module = ast.Module(body=[copy.deepcopy(node)], type_ignores=[])
        exec(compile(ast.fix_missing_locations(module), "<pinned-selector-ast>", "exec"), scope)
        returned = scope["a64_constant"](None, None, Word(self, self.rd), Word(self, self.value))
        if returned != 0 or not 1 <= len(self.words) <= 4:
            raise ValueError("bounded selector return/count differs")

    def property(self, classes):
        # Architectural bit fields, independent of the source's encoder helpers.
        state = self.initial
        facts = list(self.conditions)
        halves = []
        for index, encoded in enumerate(self.words):
            word = z3.Extract(31, 0, encoded)
            tag = word & 0xFF800000
            rd = z3.ZeroExt(59, z3.Extract(4, 0, word))
            half = z3.Extract(22, 21, word)
            shift = z3.ZeroExt(62, half) << 4
            immediate = z3.ZeroExt(48, z3.Extract(20, 5, word))
            field = immediate << shift
            lane = z3.BitVecVal(65535, 64) << shift
            is_z, is_n, is_k = tag == 0xD2800000, tag == 0x92800000, tag == 0xF2800000
            facts += [z3.Extract(63, 32, encoded) == 0, rd == self.rd,
                      z3.Or(is_z, is_n, is_k), z3.Not(is_k) if index == 0 else is_k]
            facts += [half != prior for prior in halves]
            halves.append(half)
            written = z3.If(is_z, field, z3.If(is_n, ~field, (state & ~lane) | field))
            # Wide-move Rd=31 denotes XZR and cannot access SP.
            state = z3.If(rd == 31, z3.BitVecVal(0, 64), written)
        self.final_state = state
        facts.append(state == z3.If(self.rd == 31, z3.BitVecVal(0, 64), self.value))
        zeros, ones = classes.count(0), classes.count(65535)
        expected_count = min(max(1, 4 - zeros), max(1, 4 - ones))
        facts.append(z3.BoolVal(len(self.words) == expected_count))
        expected_tag = 0x92800000 if ones > zeros else 0xD2800000
        facts.append(z3.Extract(31, 0, self.words[0]) & 0xFF800000 == expected_tag)
        return z3.And(*facts), expected_count


def save_query(output, name, solver):
    raw = solver.to_smt2().encode("ascii")
    (output / (name + ".smt2")).write_bytes(raw)
    return pin(raw)


def check_case(node, classes, output, name, *, expected):
    execution = Execution(classes)
    execution.run_author(node)
    property_, count = execution.property(classes)
    execution.solver.add(z3.Not(property_))
    if expected == z3.sat:
        execution.solver.add(z3.ULE(execution.rd, 30), execution.final_state != execution.value)
    query = save_query(output, name, execution.solver)
    result = execution.solver.check()
    (output / (name + ".result")).write_text(str(result) + "\n")
    row = {"classes": list(classes), "query": query, "result": str(result),
           "instruction_count": len(execution.words), "class_count_formula": count,
           "proved_path_conditions": len(execution.conditions)}
    if result == z3.sat:
        model = execution.solver.model()
        row["counterexample"] = {name: model.eval(term, model_completion=True).as_long()
                                 for name, term in (("value", execution.value), ("rd", execution.rd),
                                                    ("initial_destination", execution.initial))}
        row["counterexample"]["words"] = [model.eval(word, model_completion=True).as_long() for word in execution.words]
        witness = row["counterexample"]
        concrete_words = concrete_author(node, witness["value"], witness["rd"])
        if concrete_words != witness["words"]:
            raise ValueError("symbolic and concrete author witnesses differ")
        actual = concrete_decode(concrete_words, witness["rd"], witness["initial_destination"])
        if actual == witness["value"] or witness["rd"] == 31:
            raise ValueError("negative witness does not change a real destination value")
        witness.update(concrete_actual_destination=actual,
                       concrete_expected_destination=witness["value"],
                       symbolic_words_equal_concrete_author=True,
                       wrong_value_confirmed_by_integer_decoder=True)
    if result != expected:
        raise ValueError("unexpected SMT result: " + json.dumps(row, sort_keys=True))
    return row


def replace_literal(node, original, changed):
    result = copy.deepcopy(node)
    matched = [n for n in ast.walk(result) if isinstance(n, ast.Constant) and type(n.value) is int and n.value == original]
    if len(matched) != 1:
        raise ValueError("negative model mutation is not a unique literal")
    matched[0].value = changed
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selector", type=Path, required=True)
    parser.add_argument("--selector-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not re.fullmatch("[0-9a-f]{64}", args.selector_sha256):
        parser.error("one complete lowercase selector SHA256 required")
    args.selector = args.selector.absolute()
    controller = Path(__file__).absolute()
    args.output = args.output.absolute()
    args.output.mkdir(mode=0o700)
    report = {"schema": "hepta.audit.a64-wide-move-symbolic.v1", "passed": False,
              "scope": "PINNED_AUTHOR_AST_AND_EXPLICIT_WIDE_MOVE_MODEL_ONLY",
              "target_executed": False, "HIA_lowering_formally_proved": False,
              "whole_ISA_formally_proved": False, "full_cold_qualified": False,
              "independently_checked_solver_certificate": False,
              "trusted_components": ["Python AST bridge and observer", "explicit MOVZ/N/K semantics",
                                     "Z3 solver and its execution environment"], "classes": [], "negative_controls": []}
    started = time.monotonic()
    try:
        raw, selector_identity = read_snapshot(args.selector)
        controller_raw, controller_identity = read_snapshot(controller)
        if sha256(raw).hexdigest() != args.selector_sha256:
            raise ValueError("exact bounded selector bytes required")
        node, digest = selector_ast(raw)
        report.update(selector=pin(raw), function_ast_sha256=digest, solver_version=z3.get_version_string(),
                      observer=pin(controller_raw), input_read_limit_bytes=INPUT_LIMIT)
        classes = list(itertools.product((0, 65535, "other"), repeat=4))
        value = z3.BitVec("all_values", 64)
        coverage = z3.Solver(); coverage.set(timeout=5000)
        coverage.add(z3.Not(z3.Or(*(class_constraint(value, row) for row in classes))))
        report["complete_domain_query"] = save_query(args.output, "all-classes-cover-u64", coverage)
        coverage_result = coverage.check()
        (args.output / "all-classes-cover-u64.result").write_text(str(coverage_result) + "\n")
        if coverage_result != z3.unsat:
            raise ValueError("the complete u64 domain is not covered")
        for index, row in enumerate(classes):
            result = check_case(node, row, args.output, "class-%02d" % index, expected=z3.unsat)
            report["classes"].append(result)
        controls = [("wrong-movn-opcode", 2457862144, 3531603968, (0, 65535, 65535, 65535)),
                    ("movk-clears-other-lanes", 4068474880, 3531603968, ("other", "other", 0, 0)),
                    ("wrong-halfword-position", 21, 20, (0, 0, "other", 0))]
        for name, original, changed, row in controls:
            bad = replace_literal(node, original, changed)
            result = check_case(bad, row, args.output, name, expected=z3.sat)
            result.update(name=name, changed_author_ast_sha256=sha256(canonical_ast_dump(bad).encode()).hexdigest())
            report["negative_controls"].append(result)
        if read_snapshot(args.selector) != (raw, selector_identity):
            raise ValueError("complete selector identity or bytes changed")
        if read_snapshot(controller) != (controller_raw, controller_identity):
            raise ValueError("complete observer identity or bytes changed")
        report.update(passed=True,all_u64_values_covered=True,all_32_rd_encodings_covered=True,
                      arbitrary_initial_destination=True,complete_class_count=81,
                      emitter_store_capacity_modelled=False,global_instruction_optimality_claimed=False,
                      complete_input_and_observer_identity_unchanged=True,
                      concrete_wrong_value_negative_controls=3)
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc())
    report["seconds"] = time.monotonic() - started
    (args.output / "REPORT.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print(json.dumps({k:report[k] for k in ("passed", "scope", "seconds", "complete_class_count", "error") if k in report}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
