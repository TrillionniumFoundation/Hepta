"""Native literal pruning preserves complete syntactic ABI safety."""
from __future__ import annotations

import ctypes
import os
import unittest

from hepta.hia_machine_x64 import Code
from hepta.hia_safe_core_x64_decode_native import (
    SELECTOR, MACHINE_VALUES_HEADER, MACHINE_VALUES_NODE, MACHINE_VALUES_WORKSPACE,
    installed_safe_core_x64_decode,
)
from hepta.hia_cnf_native import CIRCUIT_NODES


class LiteralSafetyNativeTests(unittest.TestCase):
    def setUp(self):
        selected = os.environ.get(SELECTOR)
        if not selected:
            self.skipTest("requires a bound HIA Safe Core x86 decoder")
        self.native = installed_safe_core_x64_decode(selected)

    @staticmethod
    def finish(code):
        text, relocations = code.finalize()
        return {"text": text, "entry": 0,
                "calls": {row["offset"] - 1: row["symbol"] for row in relocations}}

    @staticmethod
    def branching(depth, literal=True, loan=None):
        code = Code()
        registers = ("rdi", "rsi") if loan else ("rdi", "rsi", "rdx", "rcx", "r8", "r9")
        for index in range(depth):
            register = registers[index % len(registers)]
            code.test(register, register)
            code.jcc("e", "exit_" + str(index))
        code.mov_imm("rax", 7)
        code.mov_imm("rcx", 7 if literal else 8)
        code.cmp("rax", "rcx")
        code.jcc("e", "selected")
        code.mov_imm("rax", 7)
        code.ret()
        code.label("selected")
        if loan == "read" or loan == "pair":
            code.load_u8("rax", "rdi", 0)
        elif loan == "write" or loan == "readback":
            code.store_u8("rdi", 0, "rdx")
            if loan == "readback":
                code.load_u8("rax", "rdi", 0)
        else:
            code.mov_imm("rax", 7)
        code.ret()
        for index in range(depth):
            code.label("exit_" + str(index))
            code.mov_imm("rax", 7)
            code.ret()
        return code

    def test_constants_do_not_consume_any_original_symbolic_depth_budget(self):
        profiles = ((None, 4), ("read", 5), ("pair", 6), ("write", 5), ("readback", 6))
        for loan, limit in profiles:
            for truth in (False, True):
                for depth in (limit, limit + 1):
                    with self.subTest(loan=loan, truth=truth, depth=depth):
                        binding = self.finish(self.branching(depth, truth, loan))
                        if loan is None:
                            result = self.native.project_scalar_values(binding, min(depth, 6))
                        elif loan in ("read", "pair"):
                            result = self.native.project_borrowed_read(binding, 16, (0, 1) if loan == "pair" else 0)
                            result = None if result is None else result[0]
                        else:
                            result = self.native.project_borrowed_write(binding, 16, 0, read_back=loan == "readback")
                            result = None if result is None else result[0]
                        if depth > limit:
                            self.assertIsNone(result)
                        else:
                            self.assertIsNotNone(result)
                            self.assertEqual(result[3]["machine_terminal_paths"], depth + 1)
                            self.assertEqual(result[3]["maximum_observed_stack_bytes"], 0)

    @staticmethod
    def dead_region(kind, prefix):
        code = Code()
        if prefix:
            code.alu_imm("sub", "rsp", prefix)
        for branch in ("outer", "inner"):
            code.mov_imm("rax", 1)
            code.test("rax", "rax")
            code.jcc("e", branch)
            if prefix:
                code.alu_imm("add", "rsp", prefix)
            code.mov_imm("rax", 7)
            code.ret()
            code.label(branch)
        if kind == "saved":
            code.push("rbx")
            code.mov_imm("rbx", 99)
            code.pop("rbx")
        elif kind == "local":
            code.alu_imm("sub", "rsp", 16)
            code.mov_imm("rax", 7)
            code.store("rsp", 0, "rax")
            code.load("rax", "rsp", 0)
            code.alu_imm("add", "rsp", 16)
        elif kind == "callee":
            code.mov_imm("rbx", 99)
        elif kind == "return-word":
            code.alu_imm("add", "rsp", 8)
        elif kind == "write-return":
            code.store("rsp", prefix, "rax")
        elif kind == "load-window":
            code.load("rax", "rsp", -8)
        elif kind == "unknown-return":
            code.mov_rr("rax", "rbx")
        elif kind == "unaligned-abort":
            code.call("abort")
            code.ud2()
        elif kind == "cycle":
            code.jmp("inner")
        else:
            raise AssertionError(kind)
        if prefix:
            code.alu_imm("add", "rsp", prefix)
        if kind != "unknown-return":
            code.mov_imm("rax", 7)
        code.ret()
        return code

    def test_nested_unreachable_regions_keep_all_original_instruction_and_abi_refusals(self):
        for prefix in (0, 16):
            for kind in ("callee", "return-word", "write-return", "load-window",
                         "unknown-return", "unaligned-abort", "cycle"):
                with self.subTest(prefix=prefix, kind=kind):
                    result = self.native.project_scalar_values(self.finish(self.dead_region(kind, prefix)), 0)
                    self.assertIsNone(result)

    def test_valid_unreachable_save_restore_does_not_inflate_reachable_stack_or_paths(self):
        for prefix in (0, 16):
            for kind in ("saved", "local"):
                with self.subTest(prefix=prefix, kind=kind):
                    result = self.native.project_scalar_values(self.finish(self.dead_region(kind, prefix)), 0)
                    self.assertIsNotNone(result)
                    nodes, value, abort, counts = result
                    self.assertEqual(nodes[value], (2, 64, 0, 0, 7))
                    self.assertEqual(nodes[abort], (2, 1, 0, 0, 0))
                    self.assertEqual(counts["machine_terminal_paths"], 1)
                    self.assertEqual(counts["maximum_observed_stack_bytes"], prefix)

    def test_dirty_private_buffers_preserve_native_result_and_all_guards(self):
        binding = self.finish(self.branching(4))
        frame, _ = self.native.machine_scalar_frame(binding, 4)
        guard = bytes.fromhex("e03d8561a96f12b9") * 2
        capacity = MACHINE_VALUES_HEADER.size + CIRCUIT_NODES * MACHINE_VALUES_NODE.size
        expected = None
        for fill in (0, 90, 255):
            with self.subTest(fill=fill):
                raw = (frame, bytes([fill]) * capacity, bytes([fill]) * MACHINE_VALUES_WORKSPACE)
                buffers = [ctypes.create_string_buffer(guard + body + guard, len(body) + 32) for body in raw]
                args = []
                for buffer, body in zip(buffers, raw):
                    args.extend((ctypes.byref(buffer, 16), len(body)))
                size = self.native._entry(*args)
                self.assertTrue(MACHINE_VALUES_HEADER.size <= size <= capacity)
                for buffer in buffers:
                    self.assertEqual(buffer.raw[:16], guard)
                    self.assertEqual(buffer.raw[-16:], guard)
                self.assertEqual(buffers[0].raw[16:-16], frame)
                result = buffers[1].raw[16:16 + size]
                if expected is None:
                    expected = result
                self.assertEqual(result, expected)

    def test_existing_node_capacity_and_aggregate_instruction_bound_still_refuse(self):
        code = Code()
        for value in range(CIRCUIT_NODES + 1):
            code.mov_imm("rax", value)
        code.ret()
        self.assertIsNone(self.native.project_scalar_values(self.finish(code), 0))

        code = Code()
        for index in range(20):
            code.test("rdi", "rdi")
            code.jcc("e", "next_" + str(index))
            code.label("next_" + str(index))
        code.mov_imm("rax", 7)
        code.ret()
        self.assertIsNone(self.native.project_scalar_values(self.finish(code), 1))


if __name__ == "__main__":
    unittest.main()
