"""Qualify the exact HIA ADD/SUB EAX,ECX model with independent observations.

The symbolic controls use the real byte executor. A separately compiled CPU
witness observes exact 01 c8 / 29 c8 bytes, full RAX, preserved RCX and CF/ZF.
Neither finite observations nor this instruction model grant execution authority
or prove arbitrary Core programs, a producer, a loader or the complete ISA.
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

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_safe_core import _Theory, _checker_source_identity, _solver_identity
from hepta.hia_safe_core_x64 import Executor, SafeCoreMachineRejected, decode

PROFILE = "hia.source-exact-u32-add-sub-instructions.v1"
OPTIONS = {"selfhost_scalar_forms": True, "selfhost_u32_forms": True,
           "selfhost_u32_arithmetic_forms": True}
ENCODINGS = {"add": bytes.fromhex("01c8"), "sub": bytes.fromhex("29c8")}


def decoder_controls():
    refused_gates = [dict(), {"selfhost_scalar_forms": True},
        {"selfhost_scalar_forms": True, "selfhost_u32_forms": True},
        {"selfhost_u32_arithmetic_forms": True},
        {"selfhost_scalar_forms": True, "selfhost_u32_arithmetic_forms": True},
        {**OPTIONS, "selfhost_u32_arithmetic_forms": 1}]
    result = {}
    for action, encoding in ENCODINGS.items():
        for options in refused_gates:
            try:
                decode(encoding + b"\xc3", **options)
            except SafeCoreMachineRejected:
                pass
            else:
                raise AssertionError("arithmetic accepted without its separate explicit gate")
        accepted, refused = [], []
        for modrm in range(256):
            try:
                instructions = decode(encoding[:1] + bytes([modrm, 0xc3]), **OPTIONS)
            except SafeCoreMachineRejected:
                refused.append(modrm)
            else:
                accepted.append(modrm)
                assert instructions[0].op == "alu_rax_u32" and instructions[0].args == (action,)
                assert instructions[0].size == 2 and instructions[2].op == "ret"
        assert accepted == [0xc8] and len(refused) == 255
        variants = [encoding[:1], b"\x66" + encoding, b"\x67" + encoding,
                    b"\xf0" + encoding, b"\xf3" + encoding,
                    b"\x40" + encoding, b"\x41" + encoding, b"\x44" + encoding,
                    b"\xc3" + encoding[:1] + b"\xc9"]
        for raw in variants:
            try:
                decode(raw + b"\xc3", **OPTIONS)
            except SafeCoreMachineRejected:
                pass
            else:
                raise AssertionError("unreviewed prefix or register spelling accepted")
        for options in ({}, {"selfhost_scalar_forms": True}, OPTIONS):
            old = decode(b"\x48" + encoding + b"\xc3", **options)
            assert old[0].op == action and old[0].args == (0, 1)
        result[action] = {"modrm_accepted": accepted, "modrm_refused": refused,
            "gate_refusals": len(refused_gates), "variant_refusals": len(variants),
            "original_64bit_decoding_unchanged": True}
    return result


def symbolic_controls(output, timeout_ms=10000):
    import z3 as z
    assert type(timeout_ms) is int and 1 <= timeout_ms <= 10000
    identity = _solver_identity(z)
    deadline = time.monotonic() + timeout_ms / 1000
    rows = []

    def remaining():
        left = int((deadline - time.monotonic()) * 1000)
        assert left > 0, "one symbolic qualification deadline exhausted"
        return left

    def model(raw, *, arguments=True):
        theory = _Theory(z, remaining())
        words = [z.BitVec("argument_" + str(i), 64, ctx=theory.ctx) for i in range(2)] if arguments else []
        machine = Executor(theory, {"text": raw, "entry": 0, "calls": {}}, words, None, **OPTIONS)
        merged = theory.merge(machine.run())
        domain = [z.UGE(machine.sp, 16384), z.ULE(machine.sp, (1 << 64) - 16),
                  machine.sp & theory.bv(15) == 8]
        return theory, machine, words, merged, domain

    def query(name, theory, domain, formula, expected):
        solver = z.Solver(ctx=theory.ctx)
        solver.set(timeout=remaining())
        solver.add(*domain, formula)
        raw = (solver.sexpr() + "\n(check-sat)\n").encode()
        (output / (name + ".smt2")).write_bytes(raw)
        start = time.monotonic()
        actual = str(solver.check())
        row = {"name": name, "expected": expected, "result": actual,
            "query_file": name + ".smt2", "query_sha256": sha256(raw).hexdigest(),
            "seconds": time.monotonic() - start}
        if actual == "sat":
            row["model"] = str(solver.model())
        (output / (name + ".result.json")).write_text(json.dumps(row, indent=2) + "\n")
        rows.append(row)
        remaining()
        assert actual == expected, row

    move_inputs = bytes.fromhex("4889f84889f1")
    for action, instruction in ENCODINGS.items():
        t, machine, words, (covered, aborted, value, memory), domain = model(move_inputs + instruction + b"\xc3")
        # Independently zero-extend each low word to 33 bits. The low result
        # and bit32 encode wrap and carry/borrow; no 64-bit carry is reused.
        left, right = [z.ZeroExt(1, z.Extract(31, 0, word)) for word in words]
        full = left + right if action == "add" else left - right
        expected = z.ZeroExt(32, z.Extract(31, 0, full))
        query(action + "_domain_nonempty", t, domain, z.BoolVal(True, ctx=t.ctx), "sat")
        query(action + "_normal_complete_return", t, domain, z.Or(z.Not(covered), aborted), "unsat")
        query(action + "_stack_and_saved_registers", t, domain,
              z.Or(*machine.faults, *machine.abi_faults, z.BoolVal(False, ctx=t.ctx)), "unsat")
        query(action + "_full_rax_low32_zero_extended", t, domain, value != expected, "unsat")
        query(action + "_caller_memory_unchanged", t, domain, memory != t.memory, "unsat")
        wide = words[0] + words[1] if action == "add" else words[0] - words[1]
        query(action + "_64bit_result_is_not_a_replacement", t, domain, value != wide, "sat")
        for condition in (2, 3, 4, 5, 6, 7):
            raw = move_inputs + instruction + b"\x48\xb8" + bytes(8)
            raw += bytes([0x40, 0x0f, 0x90 + condition, 0xc0, 0xc3])
            t, machine, words, (_, _, value, _), domain = model(raw)
            left, right = [z.ZeroExt(1, z.Extract(31, 0, word)) for word in words]
            full = left + right if action == "add" else left - right
            cf, zf = z.Extract(32, 32, full) == 1, z.Extract(31, 0, full) == 0
            expected = {2: cf, 3: z.Not(cf), 4: zf, 5: z.Not(zf),
                        6: z.Or(cf, zf), 7: z.And(z.Not(cf), z.Not(zf))}[condition]
            query(action + "_flags_cc_" + str(condition), t, domain,
                  value != z.If(expected, t.bv(1), t.bv(0)), "unsat")
            if condition == 2:
                wide_left = z.ZeroExt(32, z.Extract(31, 0, words[0]))
                wide_right = z.ZeroExt(32, z.Extract(31, 0, words[1]))
                wrong = (z.ULT(wide_left + wide_right, wide_left) if action == "add"
                         else z.ULT(words[0], words[1]))
                query(action + "_64bit_carry_is_not_a_replacement", t, domain,
                      value != z.If(wrong, t.bv(1), t.bv(0)), "sat")
        for register in range(1, 16):
            capture = bytes([0x48 | (4 if register >= 8 else 0), 0x89,
                             0xc0 | ((register & 7) << 3)])
            t, machine, _, (_, _, value, _), domain = model(instruction + capture + b"\xc3", arguments=False)
            query(action + "_other_register_" + str(register), t, domain,
                  value != machine.initial[register], "unsat")
    assert identity == _solver_identity(z)
    return {"solver": identity, "obligations": rows, "total_timeout_ms": timeout_ms,
            "modeled_flags": ["CF", "ZF"], "complete_isa_proved": False}


def native_witness(output):
    assert platform.machine() == "x86_64", "native witness requires actual x86-64"
    compiler, disassembler = shutil.which("cc"), shutil.which("objdump")
    assert compiler and disassembler, "native witness tools are required"
    values = [0, 1, 255, 256, 32767, 32768, 0x7fffffff, 0x80000000, 0xfffffffe, 0xffffffff]
    pairs = []
    for first in values:
        for second in values:
            for left_high, right_high in ((0, 0), (0xffffffff, 0x80000000), (1, 0xffffffff)):
                pairs.append(((left_high << 32) | first, (right_high << 32) | second))
    for index in range(256):
        pairs.append((((index * 0x0102040810204081) ^ 0xfedcba9876543210) & ((1 << 64) - 1),
                      ((index * 0x0305070b0d111317) ^ 0x0123456789abcdef) & ((1 << 64) - 1)))
    source = '#include <inttypes.h>\n#include <stdint.h>\n#include <stdio.h>\n'
    for action, encoding in ENCODINGS.items():
        source += (f'static __attribute__((noinline)) void case_{action}(uint64_t a,uint64_t b) {{\n'
                   ' uint64_t value=a, right=b, flags;\n'
                   f' __asm__ volatile(".byte 0x{encoding[0]:02x},0xc8; pushfq; popq %2; "\n'
                   '  : "+a"(value), "+c"(right), "=&r"(flags) : : "cc", "memory");\n'
                   f' printf("{{\\"operation\\":\\"{action}\\",\\"a\\":\\"%016" PRIx64 '
                   '"\\",\\"b\\":\\"%016" PRIx64 "\\",\\"result\\":\\"%016" PRIx64 '
                   '"\\",\\"right\\":\\"%016" PRIx64 "\\",\\"flags\\":\\"%016" PRIx64 '
                   '"\\"}\\n",a,b,value,right,flags);\n}\n')
    source += 'static const uint64_t pairs[][2]={' + ','.join(
        '{UINT64_C(' + str(a) + '),UINT64_C(' + str(b) + ')}' for a, b in pairs) + '};\n'
    source += ('int main(void) { for(unsigned i=0;i<sizeof(pairs)/sizeof(pairs[0]);++i) {'
               ' case_add(pairs[i][0],pairs[i][1]); case_sub(pairs[i][0],pairs[i][1]); } return 0; }\n')
    source_path, binary = output / "u32_add_sub_witness.c", output / "u32_add_sub_witness"
    source_path.write_text(source)
    commands = []

    def command(name, argv, timeout):
        start = time.monotonic()
        process = subprocess.run(argv, cwd=output, capture_output=True, timeout=timeout)
        for stream in ("stdout", "stderr"):
            (output / (name + "." + stream)).write_bytes(getattr(process, stream))
        row = {"name": name, "argv": argv, "returncode": process.returncode,
               "seconds": time.monotonic() - start, "timeout_seconds": timeout,
               "stdout_bytes": len(process.stdout), "stderr_bytes": len(process.stderr),
               "stdout_sha256": sha256(process.stdout).hexdigest(), "stderr_sha256": sha256(process.stderr).hexdigest()}
        commands.append(row)
        (output / "native-commands.json").write_text(json.dumps(commands, indent=2) + "\n")
        assert process.returncode == 0, row
        return process

    command("compiler-version", [compiler, "--version"], 5)
    command("compile", [compiler, "-std=c11", "-O2", "-mno-red-zone", "-fno-inline",
                        "-Wall", "-Wextra", "-Werror", str(source_path), "-o", str(binary)], 15)
    disassembly = command("disassemble", [disassembler, "-d", str(binary)], 5)
    for action, encoding in ENCODINGS.items():
        section = disassembly.stdout.split(("<case_" + action + ">:").encode(), 1)[1].split(b"\n\n", 1)[0]
        assert section.count(encoding.hex(" ").encode()) == 1
    binary_sha = sha256(binary.read_bytes()).hexdigest()
    observed = command("execute", [str(binary)], 5)
    rows = [json.loads(line) for line in observed.stdout.splitlines()]
    assert len(rows) == 2 * len(pairs)
    for index, row in enumerate(rows):
        a, b = pairs[index // 2]
        action = "add" if index % 2 == 0 else "sub"
        assert row["operation"] == action and int(row["a"], 16) == a and int(row["b"], 16) == b
        left, right = a & 0xffffffff, b & 0xffffffff
        full = left + right if action == "add" else left - right
        expected = full & 0xffffffff
        cf = full > 0xffffffff if action == "add" else full < 0
        flags = int(row["flags"], 16)
        assert int(row["result"], 16) == expected and int(row["right"], 16) == b
        assert bool(flags & 1) == cf and bool(flags & 0x40) == (expected == 0)
    assert sha256(binary.read_bytes()).hexdigest() == binary_sha
    return {"native_observations": len(rows), "input_pairs": len(pairs),
        "platform": platform.platform(), "binary_sha256": binary_sha,
        "source_sha256": sha256(source_path.read_bytes()).hexdigest(), "commands": commands,
        "all_result_rcx_cf_zf_checks_passed": True, "finite_hardware_observations_only": True,
        "unmodeled_flags": ["OF", "SF", "AF", "PF"]}


def qualify(output, *, native=False):
    output = Path(output).absolute()
    output.mkdir(parents=False, exist_ok=False)
    queries = output / "queries"
    queries.mkdir()
    before = _checker_source_identity()
    report = {"schema": PROFILE, "status": "incomplete", "python": sys.version,
        "checker_source_identity": before, "whole_core_program_proved": False,
        "producer_qualified": False, "ordinary_mcp_qualified": False}
    start = time.monotonic()
    try:
        report["decoder"] = decoder_controls()
        report["symbolic"] = symbolic_controls(queries)
        if native:
            report["native"] = native_witness(output)
        assert _checker_source_identity() == before
        report.update(status="PASS", seconds=time.monotonic() - start)
    except Exception as error:
        report.update(error_type=type(error).__name__, error=str(error), seconds=time.monotonic() - start)
        raise
    finally:
        (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--native", action="store_true")
    args = parser.parse_args()
    report = qualify(args.output, native=args.native)
    print(json.dumps({"status": report["status"], "obligations": len(report["symbolic"]["obligations"]),
        "native_observations": report.get("native", {}).get("native_observations", 0),
        "seconds": report["seconds"]}, sort_keys=True))


if __name__ == "__main__":
    main()
