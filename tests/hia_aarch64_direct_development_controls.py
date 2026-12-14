"""Direct A64 controls against the retained Core VM and independent ISA tools.

Unicorn and Capstone are development-only dependencies. Missing dependencies
are an error, not a passing skip. These tests never claim native Linux or
physical-device execution; the same Core corpus must later pass those gates.
"""
from __future__ import annotations

from dataclasses import replace
import builtins
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import random
import struct
import subprocess
import sys
import unittest
from unittest.mock import patch

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from hepta.hia_program import verify_program, execute_program
from hepta.hia_program_runtime import HIAProgramTrap
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct_with_native_inputs, TARGET, NATIVE_INPUT_PROFILE
from hepta.hia_machine_aarch64_direct import A64Code, A64EncodingRejected
from hepta.hia_machine_aarch64_elf import write_elf_object, MachineObjectError
from tests.hia_aarch64_direct_emulator import A64Emulator, EmulatedAbort
from tests.test_hia_program_native import scalar_document, minimal_document, TYPES
from tools.qualify_hia_program import qualification_cases
from tools.hia_word_memory_cases import owned_program, ORDERS, expected

ROOT = Path(__file__).resolve().parents[1]


class A64EncodingControls(unittest.TestCase):
    def test_independent_instruction_decoder_covers_flag_frame_and_word_paths(self):
        code = A64Code()
        code.push("x29"); code.mov_rr("x29", "sp")
        code.alu_imm("sub", "sp", 4096); code.load("x12", "sp")
        code.lea("x0", "x29", -65536); code.store("x29", -8, "x1")
        code.imul_rr("x9", "x10"); code.jcc("o", "done")
        code.mul("x10"); code.idiv("x10"); code.reverse64("x9")
        code.neg("x9"); code.setcc("o", "x9")
        code.label("done"); code.leave(); code.ret()
        raw, relocations = code.finalize()
        decoded = list(Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN).disasm(raw, 0))
        self.assertEqual(sum(i.size for i in decoded), len(raw))
        mnemonics = [i.mnemonic for i in decoded]
        for mnemonic in ("stp", "ldp", "smulh", "umulh", "sdiv", "msub", "rev", "cset", "ret"):
            self.assertIn(mnemonic, mnemonics)
        self.assertEqual(relocations, [])
        self.assertFalse(any("x18" in i.op_str for i in decoded))

    def test_conditional_branch_retains_range_beyond_one_megabyte(self):
        code = A64Code(); code.test("x9", "x9"); code.jcc("e", "far")
        code.data.extend(struct.pack("<I", 0xd503201f) * (1 << 18))
        code.label("far"); code.ret()
        raw, _ = code.finalize()
        branch = struct.unpack_from("<I", raw, 8)[0]
        self.assertEqual(branch >> 26, 5)
        self.assertEqual((branch & 0x3ffffff) * 4 + 8, len(raw) - 4)

    def test_reserved_registers_stack_and_operand_types_refuse(self):
        for register in ("x14", "x16", "x18", "x19", "x28", "w0", "rax", None):
            with self.subTest(register=register), self.assertRaises(A64EncodingRejected):
                A64Code().mov_imm(register, 0)
        for value in (-1, 8, 4097, True):
            with self.subTest(value=value), self.assertRaises(A64EncodingRejected):
                A64Code().alu_imm("sub", "sp", value)
        with self.assertRaises(A64EncodingRejected):
            A64Code().jcc("e", "missing")
        code = A64Code(); code.jmp("missing")
        with self.assertRaises(A64EncodingRejected): code.finalize()

    def test_elf_call_sites_alignment_and_relocation_types_are_checked(self):
        code = struct.pack("<II", 0x94000000, 0xd65f03c0)
        symbols = [{"name": "entry", "offset": 0, "size": 8, "global": True}]
        relocation = {"offset": 0, "symbol": "abort", "type": 283, "addend": 0}
        valid = write_elf_object(code, symbols, [relocation])
        self.assertEqual(struct.unpack_from("<H", valid, 18)[0], 183)
        for changed in ({**relocation, "type": 4}, {**relocation, "addend": -4},
                        {**relocation, "offset": 1}, {**relocation, "offset": True}):
            with self.subTest(changed=changed), self.assertRaises(MachineObjectError):
                write_elf_object(code, symbols, [changed])
        with self.assertRaises(MachineObjectError):
            write_elf_object(code, symbols, [relocation, relocation])
        with self.assertRaises(MachineObjectError):
            write_elf_object(code, [{**symbols[0], "offset": 1, "size": 4}], [])


class A64ObjectControls(unittest.TestCase):
    def test_core_origin_explicit_target_and_no_plan_fallback(self):
        checked = verify_program(minimal_document())
        first = emit_program_aarch64_direct_with_native_inputs(checked)
        self.assertEqual(first, emit_program_aarch64_direct_with_native_inputs(verify_program(checked.canonical_bytes)))
        self.assertEqual(first.sha256, sha256(first.object_bytes).hexdigest())
        self.assertEqual((first.target, first.profile), (TARGET, NATIVE_INPUT_PROFILE))
        for kwargs in ({"target": "x86_64-unknown-linux-gnu"}, {"target": "arm64-apple-ios"},
                       {"machine_plan": {}}, {"foreign_buffer_exports": []}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                emit_program_aarch64_direct_with_native_inputs(checked, **kwargs)
        with self.assertRaises(ValueError):
            emit_program_aarch64_direct_with_native_inputs(replace(checked, canonical_bytes=b"{}"))

    def test_fresh_object_process_cannot_import_llvm_x86_emitter_or_launch_tools(self):
        script = r'''
import builtins,json,subprocess,sys
original=builtins.__import__
def admitted(name,*args,**kwargs):
    if any(part in name for part in ("llvm","hia_program_native","hia_machine_x64")):
        raise AssertionError("forbidden backend import: "+name)
    return original(name,*args,**kwargs)
builtins.__import__=admitted
def forbidden(*args,**kwargs): raise AssertionError("external process launched")
subprocess.Popen=forbidden
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct_with_native_inputs
image=emit_program_aarch64_direct_with_native_inputs(verify_program(json.loads(sys.argv[1])))
assert image.object_bytes[18:20] == b"\xb7\x00"
assert not any("llvm" in name for name in sys.modules)
print(json.dumps({"sha256":image.sha256,"bytes":len(image.object_bytes),"no_external_process":True}))
'''
        result = subprocess.run([sys.executable, "-B", "-c", script, json.dumps(minimal_document())],
                                cwd=ROOT, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(json.loads(result.stdout)["no_external_process"])

    def test_invalid_unused_function_is_checked_before_emission(self):
        document = minimal_document()
        extra = deepcopy(document["functions"][0]); extra["name"] = "unused"
        extra["blocks"][0]["term"]["values"] = ["absent"]
        document["functions"].append(extra)
        document["exports"] = ["answer"]
        with patch.object(A64Code, "_word", side_effect=AssertionError("emission before complete Core check")):
            with self.assertRaises(ValueError):
                emit_program_aarch64_direct_with_native_inputs(verify_program(document))


class A64CoreExecutionControls(unittest.TestCase):
    checked_calls = 0
    checked_traps = 0

    @classmethod
    def setUpClass(cls):
        cls.document = scalar_document()
        cls.functions = {f["name"]: f for f in cls.document["functions"]}
        checked = verify_program(cls.document)
        eligible = sorted(name for name in checked.scalar_entrypoints
                          if len(cls.functions[name]["returns"]) <= 1)
        cls.runners, cls.oracles = {}, {}
        for offset in range(0, len(eligible), 128):
            document = {**cls.document, "exports": eligible[offset:offset + 128]}
            image = emit_program_aarch64_direct_with_native_inputs(verify_program(document))
            runner = A64Emulator(image.object_bytes)
            for name in document["exports"]:
                cls.runners[name] = runner
        for name in eligible:
            required, pending = {name}, [name]
            while pending:
                current = pending.pop()
                for block in cls.functions[current]["blocks"]:
                    for op in block["ops"]:
                        if op["op"] == "call" and op["attrs"]["function"] not in required:
                            target = op["attrs"]["function"]
                            required.add(target); pending.append(target)
            cls.oracles[name] = verify_program({**cls.document, "exports": [name],
                "functions": [spec for key, spec in cls.functions.items() if key in required]})

    def assert_oracle(self, name, arguments, *, fail_alloc_on=None):
        oracle = self.oracles[name]
        returns = self.functions[name]["returns"]
        expected_result = execute_program(oracle, name, arguments, allocation_fail_at=fail_alloc_on)
        actual = self.runners[name].call(name, arguments, returns[0] if returns else None,
                                         fail_alloc_on=fail_alloc_on)
        # A zero-result Core call returns an empty result vector; the scalar
        # public C ABI has void return. Do not treat an undefined x0 as data.
        expected_value = expected_result["result"] if returns else None
        self.assertEqual(actual["result"], expected_value, (name, arguments))
        self.assertEqual(actual["live_owners"], 0, (name, arguments, actual))
        self.assertEqual(actual["allocations"], actual["releases"])
        self.assertEqual(expected_result["resources"]["live_owners"], 0)
        type(self).checked_calls += 1
        return actual

    def assert_trap(self, name, arguments):
        with self.assertRaises(HIAProgramTrap):
            execute_program(self.oracles[name], name, arguments)
        returns = self.functions[name]["returns"]
        with self.assertRaises(EmulatedAbort):
            self.runners[name].call(name, arguments, returns[0] if returns else None)
        type(self).checked_traps += 1

    def test_complete_retained_qualification_cases(self):
        for name, args in qualification_cases():
            with self.subTest(name=name, args=args): self.assert_oracle(name, args)

    def test_integer_widths_conditions_overflow_and_cast_boundaries(self):
        rng = random.Random(0x41413634)
        for typ in TYPES:
            bits = 64 if typ.endswith("size") else int(typ[1:])
            signed = typ.startswith("i")
            low, high = (-(1 << (bits - 1)), (1 << (bits - 1)) - 1) if signed else (0, (1 << bits) - 1)
            values = [(low, high), (high, low), (0, 0), (high, 1), (low, 1),
                      (low, -1 if signed else high), (high, high)]
            values += [(rng.randint(low, high), rng.randint(low, high)) for _ in range(8)]
            for a, b in values:
                for op, answer in (("add", a + b), ("sub", a - b), ("mul", a * b)):
                    name = f"checked_{op}_{typ}"
                    with self.subTest(name=name, a=a, b=b):
                        if low <= answer <= high: self.assert_oracle(name, [a, b])
                        else: self.assert_trap(name, [a, b])
                for op in ("eq", "ne", "lt", "le", "gt", "ge"):
                    self.assert_oracle(f"compare_{op}_{typ}", [a, b])
            for value in sorted({low, high, 0, 1, -1 if signed else high}):
                if low <= -value <= high: self.assert_oracle(f"neg_{typ}", [value])
                else: self.assert_trap(f"neg_{typ}", [value])
                for target in ("i8", "u8", "i64", "u64"):
                    n = int(target[1:]); lo, hi = (-(1 << (n-1)), (1 << (n-1))-1) if target[0] == "i" else (0, (1 << n)-1)
                    name = f"cast_{typ}_to_{target}"
                    if lo <= value <= hi: self.assert_oracle(name, [value])
                    else: self.assert_trap(name, [value])

    def test_eight_registers_stack_arguments_calls_and_parallel_edges(self):
        cases = [(-128, 65535, -(1 << 31), (1 << 64)-1, 255, -32768, -(1 << 63), (1 << 32)-1, True),
                 (127, 0, (1 << 31)-1, 9, 0, 32767, (1 << 63)-1, 0, False),
                 (-7, 3, -8, 13, 29, -4, -27, 22, True)]
        for args in cases:
            for name in ("nine_arguments", "call_nine"):
                self.assert_oracle(name, list(args))
        for n in (0, 1, 2, 3, 8, 99):
            self.assert_oracle("edge_swap", [12, 93, n])
        self.assert_oracle("no_result", [])

    def test_allocator_failure_and_runtime_clobbers_keep_original_effects(self):
        for failure in (1, 2):
            for count in (0, 1, 7, 4096):
                name, args = "lifecycle", [count, 73]
                try:
                    execute_program(self.oracles[name], name, args, allocation_fail_at=failure)
                except HIAProgramTrap:
                    with self.assertRaises(EmulatedAbort):
                        self.runners[name].call(name, args, "u64", fail_alloc_on=failure)
                    type(self).checked_traps += 1
                else:
                    self.assert_oracle(name, args, fail_alloc_on=failure)


class A64WordExecutionControls(unittest.TestCase):
    checked_calls = 0
    checked_traps = 0

    def test_all_word_orders_unaligned_values_and_64_bit_offset_refusals(self):
        checked = verify_program(owned_program())
        runner = A64Emulator(emit_program_aarch64_direct_with_native_inputs(checked).object_bytes)
        for order in ORDERS:
            for size in (8, 9, 17, 32):
                for offset in sorted({0, min(1, size - 8), size - 8}):
                    for value in (0, 0x0123456789abcdef, (1 << 64)-1):
                        for mode, probe in (("load", 0), ("store", offset), ("store", offset + 7)):
                            name, args = mode + "_" + order, [size, offset, value, probe]
                            actual = runner.call(name, args, "u64" if mode == "load" else "u8")
                            self.assertEqual(actual["result"], expected(mode, order, *args), (name, args))
                            self.assertEqual(actual["result"], execute_program(checked, name, args)["result"])
                            self.assertEqual(actual["live_owners"], 0)
                            type(self).checked_calls += 1
            for size, offset in ((0, 0), (7, 0), (8, 1), (17, 10), (32, 1 << 32), (32, (1 << 64)-1)):
                for mode in ("load", "store"):
                    args = [size, offset, 91, 0]
                    with self.assertRaises(HIAProgramTrap): execute_program(checked, mode + "_" + order, args)
                    with self.assertRaises(EmulatedAbort): runner.call(mode + "_" + order, args, "u64")
                    type(self).checked_traps += 1


if __name__ == "__main__":
    unittest.main()
