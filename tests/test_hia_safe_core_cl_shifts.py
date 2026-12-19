"""Source-prepared controls for opt-in 64-bit D3 SHL/SHR by CL.

These tests use literal instruction bytes, an independent bit-slice oracle and
pure symbolic execution. They neither build nor load native code. They have
not been executed when this source-only bundle is published.
"""
from __future__ import annotations

import unittest

import z3

from hepta.hia_program import verify_program
from hepta.hia_safe_core import SafeCoreRejected, _profile, _Theory
from hepta.hia_safe_core_x64 import Executor, SafeCoreMachineRejected, decode
from tests.test_hia_program import b, f, i, ret


MASK64 = (1 << 64) - 1
RAW_COUNTS = (0, 1, 2, 31, 32, 63, 64, 65, 127, 128, 255, 256,
              (1 << 63) | 1, MASK64)
WORDS = (0, 1, 1 << 63, (1 << 63) | 1, MASK64)


def bit_slice_oracle(theory, direction, value, raw_count):
    """A 64-way concatenation oracle; it uses no symbolic shift operator."""
    z, ctx = theory.z, theory.ctx
    low = z.Extract(5, 0, raw_count)
    output = value
    zero = z.Bool("initial_zf", ctx=ctx)
    carry = z.Bool("initial_cf", ctx=ctx)
    for count in range(1, 64):
        if direction == "shl":
            shifted = z.Concat(z.Extract(63 - count, 0, value),
                               z.BitVecVal(0, count, ctx=ctx))
            lost = z.Extract(64 - count, 64 - count, value) == 1
        else:
            shifted = z.Concat(z.BitVecVal(0, count, ctx=ctx),
                               z.Extract(63, count, value))
            lost = z.Extract(count - 1, count - 1, value) == 1
        selected = low == z.BitVecVal(count, 6, ctx=ctx)
        output = z.If(selected, shifted, output)
        zero = z.If(selected, shifted == 0, zero)
        carry = z.If(selected, lost, carry)
    return {"value": output, "zf": zero, "cf": carry}


def iterative_oracle(direction, value, raw_count, old_zf, old_cf):
    """Concrete single-bit recurrence, independent of the implementation."""
    carry = old_cf
    count = raw_count % 64
    for _ in range(count):
        if direction == "shl":
            carry = bool(value & (1 << 63))
            value = (value * 2) & MASK64
        else:
            carry = bool(value & 1)
            value //= 2
    return {"value": value, "zf": old_zf if count == 0 else value == 0,
            "cf": carry}


def model(direction, observation="value", *, destination="rax",
          immediate=None, guarded=False, enabled=True):
    """Raw-byte model fixture; no emitter, linker, ctypes or native execution."""
    theory = _Theory(z3, 15000)
    value = z3.BitVec("argument_value", 64, ctx=theory.ctx)
    raw_count = z3.BitVec("argument_raw_count", 64, ctx=theory.ctx)
    theory.words = [value, raw_count]
    if immediate is not None:
        if destination != "rax" or guarded:
            raise ValueError("C1 fixture is deliberately confined to RAX")
        prefix = bytes.fromhex("4889f8")
        shift = bytes((0x48, 0xc1, 0xe0 if direction == "shl" else 0xe8,
                       immediate))
        count = theory.bv(immediate)
        restore_result = b""
    elif destination == "rax":
        prefix = bytes.fromhex("4889f84889f1")
        shift = bytes.fromhex("48d3e0" if direction == "shl" else "48d3e8")
        count, restore_result = raw_count, b""
    elif destination == "rcx":
        # RCX is both the destination and the source of the count. MOV is
        # flag-preserving; reading CL after the write would be incorrect.
        if guarded:
            raise ValueError("guard fixture is confined to the actual RAX form")
        prefix = bytes.fromhex("4889f9")
        shift = bytes.fromhex("48d3e1" if direction == "shl" else "48d3e9")
        count, restore_result = value, bytes.fromhex("4889c8")
    elif destination == "r8":
        if guarded:
            raise ValueError("guard fixture is confined to the actual RAX form")
        prefix = bytes.fromhex("4989f84889f1")
        shift = bytes.fromhex("49d3e0" if direction == "shl" else "49d3e8")
        count, restore_result = raw_count, bytes.fromhex("4c89c0")
    else:
        raise ValueError("unknown prepared destination")
    tail = restore_result
    if observation != "value":
        # SETcc preserves flags, then AND returns just the captured bit.
        tail += bytes.fromhex("400f94c0" if observation == "zf" else "400f92c0")
        tail += bytes.fromhex("4881e0ff000000")
    tail += b"\xc3"
    calls = {}
    if guarded:
        # CMP RCX,64; JAE abort. The guard uses the entire RCX value before
        # D3 applies its architectural low-six-bit mask.
        prefix += bytes.fromhex("4883f940")
        displacement = len(shift) + len(tail)
        jump = bytes.fromhex("0f83") + displacement.to_bytes(4, "little", signed=True)
        text = prefix + jump + shift + tail
        # SysV entry RSP is 8 modulo 16. One push aligns the abort call.
        text += bytes.fromhex("50")
        calls[len(text)] = "abort"
        text += bytes.fromhex("e8000000000f0b")
    else:
        text = prefix + shift + tail
    machine = Executor(theory, {"text": text, "entry": 0, "calls": calls},
                       theory.words, None, cl_shift_forms=enabled)
    coverage, aborted, observed, memory = theory.merge(machine.run())
    caller_contract = z3.And(z3.UGE(machine.sp, theory.bv(16384)),
                             z3.ULE(machine.sp, theory.bv(MASK64 - 16)),
                             (machine.sp & theory.bv(15)) == theory.bv(8))
    return {"theory": theory, "machine": machine, "caller_contract": caller_contract,
            "coverage": coverage,
            "aborted": aborted, "observed": observed, "memory": memory,
            "value": value, "raw_count": raw_count, "count": count}


def violations(run, expected, *, expected_abort=None):
    theory, machine = run["theory"], run["machine"]
    if expected_abort is None:
        expected_abort = z3.BoolVal(False, ctx=theory.ctx)
    return z3.And(run["caller_contract"], z3.Or(
        z3.Not(run["coverage"]), run["aborted"] != expected_abort,
        z3.And(z3.Not(expected_abort), run["observed"] != expected),
        run["memory"] != theory.memory, *machine.faults, *machine.abi_faults))


class ClShiftDecoderTests(unittest.TestCase):
    def test_explicit_opt_in_and_all_register_fields(self):
        for group, operation in ((4, "shl_cl"), (5, "shr_cl")):
            for register in range(16):
                encoded = bytes((0x48 | (register >> 3), 0xd3,
                                 0xc0 | (group << 3) | (register & 7)))
                with self.subTest(group=group, register=register):
                    with self.assertRaises(SafeCoreMachineRejected):
                        decode(encoded)
                    item = decode(encoded, cl_shift_forms=True)[0]
                    self.assertEqual((item.op, item.args, item.size),
                                     (operation, (register,), 3))
        for invalid in (None, 0, 1, "true", [], {}):
            with self.subTest(selection=invalid), self.assertRaises(SafeCoreMachineRejected):
                decode(b"\xc3", cl_shift_forms=invalid)

    def test_existing_c1_inventory_and_immediate_limits_do_not_change(self):
        for register in range(16):
            for group, operation in ((4, "shl"), (5, "shr")):
                for count in (0, 1, 63):
                    encoded = bytes((0x48 | (register >> 3), 0xc1,
                                     0xc0 | (group << 3) | (register & 7), count))
                    for enabled in (False, True):
                        item = decode(encoded, cl_shift_forms=enabled)[0]
                        self.assertEqual((item.op, item.args, item.size),
                                         (operation, (register, count), 4))
        for encoded in ("48c1e040", "48c1e8ff"):
            for enabled in (False, True):
                with self.subTest(encoded=encoded, enabled=enabled), self.assertRaises(SafeCoreMachineRejected):
                    decode(bytes.fromhex(encoded), cl_shift_forms=enabled)

    def test_narrow_memory_sar_rotate_prefix_and_truncated_forms_stay_closed(self):
        bad = (
            "d3e0", "40d3e0", "41d3e0", "6648d3e0", "6748d3e0",
            "4ad3e0", "4cd3e0", "4dd3e0", "f048d3e0", "f348d3e0",
            "4848d3e0", "48d3", "48d3a000000000", "48d320", "48d36000",
            "48d3c0", "48d3c8", "48d3d0", "48d3d8", "48d3f0", "48d3f8",
        )
        for encoded in bad:
            for prefix in ("", "c3"):
                with self.subTest(encoded=prefix + encoded), self.assertRaises(SafeCoreMachineRejected):
                    decode(bytes.fromhex(prefix + encoded), cl_shift_forms=True)
        with self.assertRaisesRegex(SafeCoreMachineRejected, "instruction boundary"):
            decode(bytes.fromhex("e90100000048d3e0c3"), cl_shift_forms=True)

    def test_unmodeled_flag_readers_stay_rejected_even_after_a_valid_shift(self):
        for code in (0, 1, 8, 9, 10, 11, 12, 13, 14, 15):
            branch = bytes((0x0f, 0x80 | code)) + bytes(4) + b"\xc3"
            setcc = bytes((0x40, 0x0f, 0x90 | code, 0xc0, 0xc3))
            for suffix in (branch, setcc):
                for before in (bytes.fromhex("48d3e0"), bytes.fromhex("48d3e0c3")):
                    with self.subTest(code=code, suffix=suffix.hex()), self.assertRaises(SafeCoreMachineRejected):
                        decode(before + suffix, cl_shift_forms=True)
        for suffix in ("9f", "9e", "9c", "9d"):
            with self.subTest(suffix=suffix), self.assertRaises(SafeCoreMachineRejected):
                decode(bytes.fromhex("48d3e0" + suffix), cl_shift_forms=True)


class ClShiftSemanticTests(unittest.TestCase):
    def assert_unsat(self, theory, expression):
        solver = z3.Solver(ctx=theory.ctx)
        solver.set(timeout=10000)
        solver.add(expression)
        self.assertEqual(str(solver.check()), "unsat")

    def test_all_input_value_zf_cf_against_independent_bit_slices(self):
        for direction in ("shl", "shr"):
            for destination in ("rax", "rcx", "r8"):
                for observation in ("value", "zf", "cf"):
                    with self.subTest(direction=direction, destination=destination,
                                      observation=observation):
                        run = model(direction, observation, destination=destination)
                        expected = bit_slice_oracle(run["theory"], direction,
                                                    run["value"], run["count"])[observation]
                        if observation != "value":
                            expected = z3.If(expected, run["theory"].bv(1), run["theory"].bv(0))
                        self.assert_unsat(run["theory"], violations(run, expected))

    def test_concrete_mask_boundaries_and_both_prior_flags(self):
        for direction in ("shl", "shr"):
            for observation in ("value", "zf", "cf"):
                run = model(direction, observation)
                theory = run["theory"]
                for word in WORDS:
                    for count in RAW_COUNTS:
                        for old_zf in (False, True):
                            for old_cf in (False, True):
                                substitutions = (
                                    (run["value"], theory.bv(word)),
                                    (run["raw_count"], theory.bv(count)),
                                    (z3.Bool("initial_zf", ctx=theory.ctx),
                                     z3.BoolVal(old_zf, ctx=theory.ctx)),
                                    (z3.Bool("initial_cf", ctx=theory.ctx),
                                     z3.BoolVal(old_cf, ctx=theory.ctx)),
                                )
                                actual = z3.simplify(z3.substitute(run["observed"], *substitutions))
                                expected = iterative_oracle(direction, word, count,
                                                            old_zf, old_cf)[observation]
                                with self.subTest(direction=direction, observation=observation,
                                                  word=hex(word), count=hex(count),
                                                  old_zf=old_zf, old_cf=old_cf):
                                    self.assertTrue(z3.is_bv_value(actual))
                                    self.assertEqual(actual.as_long(), int(expected))

    def test_unchanged_c1_zero_one_and_sixty_three_semantics(self):
        for direction in ("shl", "shr"):
            for count in (0, 1, 63):
                for observation in ("value", "zf", "cf"):
                    run = model(direction, observation, immediate=count, enabled=False)
                    expected = bit_slice_oracle(run["theory"], direction,
                                                run["value"], run["count"])[observation]
                    if observation != "value":
                        expected = z3.If(expected, run["theory"].bv(1), run["theory"].bv(0))
                    self.assert_unsat(run["theory"], violations(run, expected))

    def test_full_width_checked_guard_precedes_architectural_count_mask(self):
        for direction in ("shl", "shr"):
            run = model(direction, guarded=True)
            theory = run["theory"]
            expected = bit_slice_oracle(theory, direction, run["value"],
                                       run["count"])["value"]
            aborts = z3.UGE(run["raw_count"], theory.bv(64))
            self.assert_unsat(theory, violations(run, expected, expected_abort=aborts))
            unguarded = model(direction)
            # Raw D3(count=64) returns; the Core checked operation must trap.
            # This explicit SAT control prevents turning the mask into a guard.
            solver = z3.Solver(ctx=unguarded["theory"].ctx)
            solver.set(timeout=10000)
            solver.add(unguarded["caller_contract"],
                       unguarded["raw_count"] == unguarded["theory"].bv(64),
                       unguarded["coverage"], z3.Not(unguarded["aborted"]))
            self.assertEqual(str(solver.check()), "sat")

    def test_original_safe_core_shift_admission_remains_unsupported(self):
        params = [("value", "u64"), ("count", "u64")]
        for version in (1, 2, 3):
            for operation in ("int.shl.checked", "int.shr.checked"):
                document = {
                    "schema": "hepta.hia.program.v9" if version == 3 else "hepta.hia.program.v8",
                    "module": "cl_shift_scope_control",
                    "functions": [f("shift", params, ["u64"], ["trap"], [
                        b("entry", params, [i(operation, ["value", "count"],
                                             [("answer", "u64")])], ret("answer"))])],
                }
                with self.subTest(version=version, operation=operation), self.assertRaisesRegex(
                        SafeCoreRejected, "operation lies outside Safe Core"):
                    _profile(verify_program(document), profile_version=version)

    def test_original_cycle_gate_is_not_relaxed_by_cl_opt_in(self):
        theory = _Theory(z3, 15000)
        text = bytes.fromhex("48d3e0e9f8ffffff")
        machine = Executor(theory, {"text": text, "entry": 0, "calls": {}},
                           [], None, cl_shift_forms=True)
        with self.assertRaisesRegex(SafeCoreMachineRejected, "machine cycle or recursion"):
            machine.run()


if __name__ == "__main__":
    unittest.main()
