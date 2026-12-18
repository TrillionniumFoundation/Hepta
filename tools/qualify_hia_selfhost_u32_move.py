"""Qualify only the explicitly selected HIA MOV EAX,EAX instruction rule.

Retained SMT queries exercise the actual independent byte executor. A fixed C
witness observes the exact 89 c0 bytes on the current x86-64 CPU. Neither step
qualifies a source producer, complete Core program, loader or ordinary MCP.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

from hepta.hia_safe_core import _Theory, _solver_identity
from hepta.hia_safe_core_x64 import Executor, SafeCoreMachineRejected, decode

ROOT = Path(__file__).resolve().parents[1]
NORMALIZE = bytes.fromhex("89c0")
METHOD = "hia.selfhost-exact-u32-move-instruction.v1"


def decoder_controls():
    options = {"selfhost_scalar_forms": True, "selfhost_u32_forms": True}
    for arguments in ({}, {"selfhost_scalar_forms": True},
                      {"selfhost_u32_forms": True},
                      {"selfhost_scalar_forms": True, "selfhost_u32_forms": 1}):
        try:
            decode(NORMALIZE + b"\xc3", **arguments)
        except SafeCoreMachineRejected:
            pass
        else:
            raise AssertionError("u32 instruction accepted without its explicit profile")
    accepted, refused = [], []
    for modrm in range(256):
        raw = b"\x89" + bytes([modrm]) + b"\xc3"
        try:
            result = decode(raw, **options)
        except SafeCoreMachineRejected:
            refused.append(modrm)
        else:
            accepted.append(modrm)
            assert result[0].op == "normalize_rax_u32" and result[0].args == ()
            assert result[0].size == 2 and result[2].op == "ret"
    assert accepted == [0xc0] and len(refused) == 255
    variants = {
        "truncated": "89", "reverse_opcode": "8bc0c3",
        "rex_no_width": "4089c0c3", "rex_b": "4189c0c3",
        "rex_r": "4489c0c3", "rex_rb": "4589c0c3",
        "operand16": "6689c0c3", "address32": "6789c0c3",
        "lock": "f089c0c3", "repeat": "f389c0c3",
        "different_destination": "89c1c3", "different_source": "89c8c3",
        "different_alias": "89c9c3", "jump_into_modrm": "89c0e9faffffffc3",
        "unreachable_unreviewed_move": "c389c1",
    }
    for name, raw in variants.items():
        try:
            decode(bytes.fromhex(raw), **options)
        except SafeCoreMachineRejected:
            pass
        else:
            raise AssertionError("unreviewed form accepted: " + name)
    for arguments in ({}, {"selfhost_scalar_forms": True}, options):
        ordinary = decode(bytes.fromhex("4889c0c3"), **arguments)
        assert ordinary[0].op == "mov" and ordinary[0].args == (0, 0)
    return {"modrm_accepted": accepted, "modrm_refused": refused,
            "explicit_gate_refusals": 4, "other_refusals": variants,
            "existing_64bit_move_profiles_checked": 3}


def symbolic_controls(output, *, timeout_ms=10000):
    import z3 as z
    identity = _solver_identity(z)
    deadline = time.monotonic() + timeout_ms / 1000
    rows = []

    def model(raw, *, argument=False):
        remaining = int((deadline - time.monotonic()) * 1000)
        if remaining <= 0:
            raise AssertionError("one symbolic qualification deadline exhausted")
        theory = _Theory(z, remaining)
        inputs = [z.BitVec("input_word", 64, ctx=theory.ctx)] if argument else []
        machine = Executor(theory, {"text": raw, "entry": 0, "calls": {}},
                           inputs, None, selfhost_scalar_forms=True,
                           selfhost_u32_forms=True)
        observed = machine.run()
        coverage, aborted, value, memory = theory.merge(observed)
        domain = [z.UGE(machine.sp, 16384), z.ULE(machine.sp, (1 << 64) - 16),
                  machine.sp & theory.bv(15) == 8]
        return theory, machine, inputs, (coverage, aborted, value, memory), domain

    def query(name, theory, domain, formula, expected):
        remaining = int((deadline - time.monotonic()) * 1000)
        if remaining <= 0:
            raise AssertionError("one symbolic qualification deadline exhausted")
        solver = z.Solver(ctx=theory.ctx)
        solver.set(timeout=remaining)
        solver.add(*domain, formula)
        raw = (solver.sexpr() + "\n(check-sat)\n").encode()
        path = output / (name + ".smt2")
        path.write_bytes(raw)
        started = time.monotonic()
        actual = str(solver.check())
        row = {"name": name, "expected": expected, "result": actual,
               "query_file": path.name, "query_sha256": sha256(raw).hexdigest(),
               "seconds": time.monotonic() - started}
        if actual == "sat":
            row["model"] = str(solver.model())
        (output / (name + ".result.json")).write_text(json.dumps(row, indent=2) + "\n")
        rows.append(row)
        assert time.monotonic() < deadline, "late solver result cannot qualify"
        assert actual == expected, row

    t, machine, inputs, (covered, aborted, value, memory), domain = model(
        bytes.fromhex("4889f8") + NORMALIZE + b"\xc3", argument=True)
    query("00_domain_nonempty", t, domain, z.BoolVal(True, ctx=t.ctx), "sat")
    query("01_complete_return", t, domain, z.Or(z.Not(covered), aborted), "unsat")
    query("02_stack_and_saved_registers", t, domain,
          z.Or(*machine.faults, *machine.abi_faults, z.BoolVal(False, ctx=t.ctx)), "unsat")
    query("03_full_rax_zero_extended", t, domain,
          value != z.ZeroExt(32, z.Extract(31, 0, inputs[0])), "unsat")
    query("04_caller_memory_unchanged", t, domain, memory != t.memory, "unsat")
    query("05_not_a_64bit_self_copy", t, domain, value != inputs[0], "sat")
    for condition in (2, 3, 4, 5, 6, 7):
        raw = NORMALIZE + b"\x48\xb8" + bytes(8) + bytes([0x40, 0x0f, 0x90 + condition, 0xc0, 0xc3])
        t, machine, _, (_, _, value, _), domain = model(raw)
        cf, zf = (z.Bool("initial_" + flag, ctx=t.ctx) for flag in ("cf", "zf"))
        expected = {2: cf, 3: z.Not(cf), 4: zf, 5: z.Not(zf),
                    6: z.Or(cf, zf), 7: z.And(z.Not(cf), z.Not(zf))}[condition]
        query("flags_preserved_cc_" + str(condition), t, domain,
              value != z.If(expected, t.bv(1), t.bv(0)), "unsat")
    for register in range(1, 16):
        capture = bytes([0x48 | (4 if register >= 8 else 0), 0x89,
                         0xc0 | ((register & 7) << 3)])
        t, machine, _, (_, _, value, _), domain = model(NORMALIZE + capture + b"\xc3")
        query("other_register_" + str(register), t, domain,
              value != machine.initial[register], "unsat")
    for condition, flag in ((2, "cf"), (4, "zf")):
        # AND changes flags: these controls must find a differing assignment.
        raw = bytes.fromhex("482500000000") + b"\x48\xb8" + bytes(8)
        raw += bytes([0x40, 0x0f, 0x90 + condition, 0xc0, 0xc3])
        t, machine, _, (_, _, value, _), domain = model(raw)
        query("and_is_not_mov_" + flag, t, domain,
              value != z.If(z.Bool("initial_" + flag, ctx=t.ctx), t.bv(1), t.bv(0)), "sat")
    assert identity == _solver_identity(z)
    return {"solver": identity, "obligations": rows, "total_timeout_ms": timeout_ms}


def native_witness(output):
    assert platform.machine() == "x86_64", "native witness requires actual x86-64"
    compiler, disassembler = shutil.which("cc"), shutil.which("objdump")
    assert compiler is not None and disassembler is not None, "native tools unavailable"
    values = [0, 1, (1 << 31) - 1, 1 << 31, (1 << 32) - 1, 1 << 32,
              (1 << 32) + 1, (1 << 63) - 1, 1 << 63, (1 << 64) - 1]
    values += [(((index * 0x01010101) & 0xffffffff) << 32) |
               ((0xffffffff - index * 0x01020408) & 0xffffffff) for index in range(256)]
    setups = ("xorl %%ecx,%%ecx; clc; ", "xorl %%ecx,%%ecx; stc; ",
              "movl $1,%%ecx; testl %%ecx,%%ecx; clc; ",
              "movl $1,%%ecx; testl %%ecx,%%ecx; stc; ")
    functions = []
    for index, setup in enumerate(setups):
        functions.append(
            "static __attribute__((noinline)) void case_" + str(index) + "(uint64_t input) {\n"
            " uint64_t value=input, before, after;\n"
            ' __asm__ volatile("' + setup + 'pushfq; popq %1; .byte 0x89,0xc0; pushfq; popq %2; "\n'
            '  : "+a"(value), "=&r"(before), "=&r"(after) : : "rcx", "cc", "memory");\n'
            ' printf("{\\"case\\":' + str(index) + ',\\"input\\":\\"%016" PRIx64 "\\",'
            '\\"result\\":\\"%016" PRIx64 "\\",\\"before\\":\\"%016" PRIx64 "\\",'
            '\\"after\\":\\"%016" PRIx64 "\\"}\\n",input,value,before,after);\n}\n')
    source = "#include <inttypes.h>\n#include <stdint.h>\n#include <stdio.h>\n"
    source += "\n".join(functions)
    source += "static const uint64_t values[]={" + ",".join("UINT64_C(" + str(v) + ")" for v in values) + "};\n"
    source += ("int main(void) { for (unsigned i=0;i<sizeof(values)/sizeof(values[0]);++i) { "
               "case_0(values[i]); case_1(values[i]); case_2(values[i]); case_3(values[i]); } return 0; }\n")
    path, binary = output / "mov_eax_eax_witness.c", output / "mov_eax_eax_witness"
    path.write_text(source)
    commands = []

    def command(name, args, timeout):
        started = time.monotonic()
        process = subprocess.run(args, cwd=output, capture_output=True, timeout=timeout, check=False)
        for stream in ("stdout", "stderr"):
            (output / (name + "." + stream)).write_bytes(getattr(process, stream))
        commands.append({"name": name, "argv": args, "returncode": process.returncode,
                         "seconds": time.monotonic() - started,
                         "stdout_bytes": len(process.stdout), "stderr_bytes": len(process.stderr),
                         "stdout_sha256": sha256(process.stdout).hexdigest(),
                         "stderr_sha256": sha256(process.stderr).hexdigest()})
        assert process.returncode == 0, commands[-1]
        return process

    command("compiler-version", [compiler, "--version"], 5)
    command("compile", [compiler, "-std=c11", "-O2", "-mno-red-zone", "-fno-inline",
                        "-Wall", "-Wextra", "-Werror", str(path), "-o", str(binary)], 15)
    disassembly = command("disassemble", [disassembler, "-d", str(binary)], 5)
    assert disassembly.stdout.count(b"89 c0") == 4, "four exact normalization sites required"
    binary_sha = sha256(binary.read_bytes()).hexdigest()
    observed = command("execute", [str(binary)], 5)
    rows = [json.loads(line) for line in observed.stdout.splitlines()]
    assert len(rows) == len(values) * 4
    for index, row in enumerate(rows):
        original = values[index // 4]
        assert row["case"] == index % 4 and int(row["input"], 16) == original
        assert int(row["result"], 16) == original & 0xffffffff
        before, after = int(row["before"], 16), int(row["after"], 16)
        assert before == after, "MOV modified observed flags"
        assert (before & 1) == row["case"] % 2
        assert bool(before & 0x40) == (row["case"] < 2)
    assert sha256(binary.read_bytes()).hexdigest() == binary_sha
    return {"platform": platform.platform(), "machine": platform.machine(),
            "compiler": compiler, "binary_sha256": binary_sha,
            "source_sha256": sha256(path.read_bytes()).hexdigest(),
            "input_cases": len(values), "flag_cases": 4, "native_observations": len(rows),
            "all_result_and_flags_checks_passed": True, "commands": commands,
            "finite_hardware_observations_only": True}


def qualify(output, *, native=False):
    output = Path(output).absolute()
    output.mkdir(parents=False, exist_ok=False)
    query = output / "queries"
    query.mkdir()
    before = {name: sha256((ROOT / "hepta" / name).read_bytes()).hexdigest()
              for name in ("hia_safe_core.py", "hia_safe_core_x64.py")}
    started = time.monotonic()
    result = {"schema": METHOD, "status": "incomplete", "source_sha256": before,
              "python": sys.version, "whole_core_program_proved": False,
              "hia_producer_qualified": False, "runtime_mcp_qualified": False}
    try:
        result["decoder"] = decoder_controls()
        result["symbolic"] = symbolic_controls(query)
        if native:
            result["native"] = native_witness(output)
        after = {name: sha256((ROOT / "hepta" / name).read_bytes()).hexdigest() for name in before}
        assert before == after
        result.update(status="PASS", seconds=time.monotonic() - started)
    except Exception as error:
        result.update(error_type=type(error).__name__, error=str(error),
                      seconds=time.monotonic() - started)
        raise
    finally:
        (output / "qualification.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--native", action="store_true")
    arguments = parser.parse_args()
    print(json.dumps(qualify(arguments.output, native=arguments.native), indent=2))
