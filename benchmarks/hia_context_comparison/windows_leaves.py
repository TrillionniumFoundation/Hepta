"""Explicit Windows x64 integer leaf experiment for the fixed mobile corpus.

A private Windows calling convention plan consumes a pure wrapping integer
expression. Only a single accumulator, one temporary and incoming arguments
are permitted. No calls, stack writes, imports, loader hooks, or default path.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import zipfile

import unicorn as uc
from unicorn import x86_const as reg
import z3

PIN = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"
BITS = {"u8": 8, "u32": 32, "u64": 64}
PARAMS = ("rcx", "rdx", "r8", "r9")
OPS = {"int.add.wrap": "add", "int.sub.wrap": "sub", "int.mul.wrap": "imul"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def lower(function):
    from hepta.hia_machine_x64 import Code
    code = Code()
    block, = function["blocks"]
    out_type, = function["returns"]
    width = BITS[out_type]
    args = {x["name"]: idx for idx, x in enumerate(function["params"])}
    require(not function["effects"] and len(args) <= 6 and block["term"]["op"] == "ret"
            and all(x["type"] == out_type for x in function["params"]), "pure subset")
    ops = {}
    for op in block["ops"]:
        dest, = op["out"]
        require(dest["type"] == out_type and op["op"] in (*OPS, "const"), "wrapping integers only")
        ops[dest["name"]] = op

    def load_leaf(name, register):
        if name in args:
            index = args[name]
            if index < 4:
                code.mov_rr(register, PARAMS[index])
            else:
                code.load(register, "rsp", 40 + 8 * (index - 4))
        else:
            value = ops[name]
            require(value["op"] == "const", "right-hand side requires another accumulator")
            code.mov_imm(register, value["attrs"]["value"])

    value, = block["term"]["values"]
    work = []
    while value in ops and ops[value]["op"] != "const":
        row = ops[value]
        left, right = row["args"]
        work.append((OPS[row["op"]], right))
        value = left
    load_leaf(value, "rax")
    for action, operand in reversed(work):
        load_leaf(operand, "r10")
        getattr(code, action)("rax", "r10")
    # The selected operations commute with projection to the low w bits.
    if width != 64:
        code.mov_imm("r10", (1 << width) - 1)
        code.and_("rax", "r10")
    code.ret()
    require(not code.relocations and not code.fixups, "unexpected relocation")
    return bytes(code.data)


def coff(name, text):
    require(re.fullmatch(r"hia_portable_[A-Za-z0-9_]+", name) and 0 < len(text) < 4096, "COFF bounds")
    strings = name.encode("ascii") + b"\0"
    header = struct.pack("<HHIIIHH", 0x8664, 1, 0, 60 + len(text), 1, 0, 0)
    section = struct.pack("<8sIIIIIIHHI", b".text", 0, 0, len(text), 60, 0, 0, 0, 0, 0x60500020)
    symbol = struct.pack("<IIIhHBB", 0, 4, 0, 1, 0x20, 2, 0)
    return header + section + text + symbol + struct.pack("<I", len(strings) + 4) + strings


def unpack_exports(raw):
    require(raw[:2] == b"MZ", "DOS magic")
    start, = struct.unpack_from("<I", raw, 60)
    require(raw[start:start+4] == b"PE\0\0", "PE header")
    cpu, count, timestamp, _, _, size, flags = struct.unpack_from("<HHIIIHH", raw, start+4)
    opt = start + 24
    require(cpu == 0x8664 and timestamp == 0 and size == 240 and flags & 0x2000
            and struct.unpack_from("<H", raw, opt)[0] == 0x20b
            and struct.unpack_from("<I", raw, opt+16)[0] == 0, "x64 DLL without entry point")
    require(all(struct.unpack_from("<Q", raw, opt+112+8*i)[0] == 0
                for i in (1, 3, 9, 12, 13)), "imports, unwind, or TLS")
    sections = []
    for i in range(count):
        name, used, rva, physical, offset, _, _, _, _, properties = struct.unpack_from(
            "<8sIIIIIIHHI", raw, opt+size+i*40)
        require(used <= physical and offset + physical <= len(raw) and not properties & 0x80000000,
                "section")
        sections.append((rva, rva + used, offset, bool(properties & 0x20000000)))

    def offset(rva, size, rx=False):
        where, = [off + rva - a for a, b, off, executable in sections
                  if a <= rva and rva + size <= b and rx == executable]
        return where

    exports, byte_count = struct.unpack_from("<II", raw, opt+112)
    _, _, _, _, _, base, n, nn, addresses, names, indices = struct.unpack_from(
        "<IIHHIIIIIII", raw, offset(exports, byte_count))
    require(n == nn == 11, "export count")
    result = {}
    for i in range(n):
        index, = struct.unpack_from("<H", raw, offset(indices+2*i, 2))
        name_address, = struct.unpack_from("<I", raw, offset(names+4*i, 4))
        symbol = raw[offset(name_address, 1):].split(b"\0", 1)[0].decode("ascii")
        require(index < n and symbol not in result, "duplicate export")
        address, = struct.unpack_from("<I", raw, offset(addresses+4*index, 4))
        result[symbol] = address
    return result, offset


def prove(function, text):
    width = BITS[function["returns"][0]]
    params = [z3.BitVec(f"arg{i}", 64) for i in range(6)]
    values = {p["name"]: z3.Extract(width-1, 0, v) for p, v in zip(function["params"], params)}
    block, = function["blocks"]
    for op in block["ops"]:
        if op["op"] == "const":
            result = z3.BitVecVal(op["attrs"]["value"], width)
        else:
            x, y = [values[k] for k in op["args"]]
            result = {"int.add.wrap": x+y, "int.sub.wrap": x-y, "int.mul.wrap": x*y}[op["op"]]
        values[op["out"][0]["name"]] = result
    expected = z3.ZeroExt(64-width, values[block["term"]["values"][0]])
    # Independent decoder for the exact instructions in the selected PE range.
    regs = {}
    transfers = {bytes.fromhex(k): v for k, v in (
        ("4889c8", ("a", 0)), ("4889d0", ("a", 1)), ("4c89c0", ("a", 2)), ("4c89c8", ("a", 3)),
        ("4989ca", ("t", 0)), ("4989d2", ("t", 1)), ("4d89c2", ("t", 2)), ("4d89ca", ("t", 3)),
        ("488b842428000000", ("a", 4)), ("488b842430000000", ("a", 5)),
        ("4c8b942428000000", ("t", 4)), ("4c8b942430000000", ("t", 5)))}
    position = 0
    while position < len(text)-1:
        now = text[position:]
        moved = False
        for op, (dest, source) in transfers.items():
            if now.startswith(op):
                require(source < len(function["params"]), "read outside parameters")
                regs[dest] = params[source]
                position += len(op)
                moved = True
                break
        if moved:
            continue
        if now[:2] in (b"\x48\xb8", b"\x49\xba"):
            dest = "a" if now[0] == 0x48 else "t"
            regs[dest] = z3.BitVecVal(struct.unpack_from("<Q", now, 2)[0], 64)
            position += 10
            continue
        x, y = regs["a"], regs["t"]
        operations = {bytes.fromhex("4c01d0"): x+y, bytes.fromhex("4c29d0"): x-y,
                      bytes.fromhex("490fafc2"): x*y, bytes.fromhex("4c21d0"): x & y}
        op, = [op for op in operations if now.startswith(op)]
        regs["a"] = operations[op]
        position += len(op)
    require(text[position:] == b"\xc3", "missing final return")
    solver = z3.SolverFor("QF_BV")
    solver.set(timeout=10000)
    solver.add(regs["a"] != expected)
    require(solver.check() == z3.unsat, "counterexample or unknown")
    solver = z3.SolverFor("QF_BV")
    solver.add((regs["a"] ^ 1) != expected)
    require(solver.check() == z3.sat, "wrong-output control")
    return {"counterexample": "unsat", "flipped_bit": "sat"}

def exercise(cases, width, text):
    vm = uc.Uc(uc.UC_ARCH_X86, uc.UC_MODE_64)
    pc, base, exit_pc = 0x1000000, 0x2000000, 0x3000000
    vm.mem_map(pc, 4096, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
    vm.mem_write(pc, text)
    vm.mem_map(base, 4096, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
    sp = base + 2040
    saved = [getattr(reg, "UC_X86_REG_" + name) for name in
             ("RBX", "RSI", "RDI", "RBP", "R12", "R13", "R14", "R15")]
    inputs = [reg.UC_X86_REG_RCX, reg.UC_X86_REG_RDX, reg.UC_X86_REG_R8, reg.UC_X86_REG_R9]
    for i, case in enumerate(cases):
        state = bytearray([i % 256] * 4096)
        struct.pack_into("<Q", state, sp-base, exit_pc)
        for j in range(4):
            vm.reg_write(inputs[j], 0xfefefefefefefefe)
        for j, x in enumerate(case["arguments"]):
            if width < 64:
                x |= (1 << 64) - (1 << width)
            if j < 4:
                vm.reg_write(inputs[j], x)
            else:
                struct.pack_into("<Q", state, sp-base+40+8*(j-4), x)
        vm.mem_write(base, bytes(state))
        vm.reg_write(reg.UC_X86_REG_RSP, sp)
        for j, r in enumerate(saved):
            vm.reg_write(r, 0x3141592600000000 + (i << 8) + j)
        vm.emu_start(pc, exit_pc, count=128)
        require(vm.reg_read(reg.UC_X86_REG_RIP) == exit_pc and vm.reg_read(reg.UC_X86_REG_RSP) == sp+8
                and vm.reg_read(reg.UC_X86_REG_RAX) == case["expected"], "execution")
        require(vm.mem_read(base, 4096) == state and all(
            vm.reg_read(r) == 0x3141592600000000+(i << 8)+j for j, r in enumerate(saved)), "saved state")


def run(root, linker, output):
    require(sys.flags.isolated and sys.dont_write_bytecode and output != root and root not in output.parents,
            "external build with isolated Python")
    sys.path.insert(0, str(root))
    from hepta.hia_arm64_scalar import _checked_scalar, _source_snapshot
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from hepta.hia_program import verify_program
    from tools.qualify_hia_macos_arm64_scalar import fixtures

    def clean():
        require(subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip() == PIN
                and not subprocess.check_output(["git", "-C", root, "status", "--porcelain"]), "revision")

    clean()
    before = _source_snapshot()
    output.mkdir(mode=0o700)
    results = []
    header = ["#ifndef HIA_WINDOWS_SCALARS_H", "#define HIA_WINDOWS_SCALARS_H", "#include <stdint.h>",
              "#ifdef __cplusplus", 'extern "C" {', "#endif"]
    with tempfile.TemporaryDirectory() as raw:
        d = Path(raw)
        plan = {}
        argv = [str(linker), "-flavor", "link", "/machine:x64", "/dll", "/noentry", "/nodefaultlib",
                "/timestamp:0", "/out:HIAScalars.dll", "/implib:HIAScalars.lib"]
        for fixture in fixtures():
            name = fixture["name"]
            program = verify_program(fixture["document"])
            source = render_assembly(program).encode().replace(b"hia-asm.v1 ", b"hia-asm.v2 ", 1)
            checked, function, block = _checked_scalar(assemble_program(source))
            require(checked.sha256 == program.sha256 and function["name"] == name, "subject")
            text = lower(function)
            obj = coff(name, text)
            (d / (name + ".obj")).write_bytes(obj)
            plan[name] = (function, fixture["cases"], text)
            results.append({"symbol": name, "v2_sha256": digest(source), "core": checked.sha256,
                            "coff_sha256": digest(obj), "text_bytes": len(text), "text_sha256": digest(text)})
            argv += [name + ".obj", "/export:" + name]
            params = ", ".join("uint%d_t" % BITS[x["type"]] for x in function["params"]) or "void"
            header.append("__declspec(dllimport) uint%d_t %s(%s);" % (BITS[fixture["type"]], name, params))
        header += ["#ifdef __cplusplus", "}", "#endif", "#endif", ""]
        (d / "HIAScalars.h").write_text("\n".join(header))
        subprocess.run(argv, cwd=d, capture_output=True, check=True, timeout=30)
        raw = (d / "HIAScalars.dll").read_bytes()
        exports, locate = unpack_exports(raw)
        require(set(exports) == set(plan), "export table")
        for row in results:
            name = row["symbol"]
            function, cases, text = plan[name]
            begin = locate(exports[name], len(text), rx=True)
            actual = raw[begin:begin+len(text)]
            require(actual == text, "linker changed the leaf")
            proof = prove(function, actual)
            exercise(cases, BITS[function["returns"][0]], actual)
            row.update(proof=proof, cases=len(cases), rva=exports[name])
        require(sum(row["cases"] for row in results) == 868, "test population")
        zip_path = output / "HIAScalars-win64.zip"
        members = {}
        with zipfile.ZipFile(zip_path, "x") as archive:
            for path in sorted(d.iterdir()):
                require(path.suffix in (".h", ".dll", ".lib", ".obj"), "unexpected file")
                data = path.read_bytes()
                members[path.name] = digest(data)
                archive.writestr(zipfile.ZipInfo(path.name), data)
    require(_source_snapshot() == before, "source change")
    clean()
    report = {"hepta": PIN, "driver_sha256": digest(Path(__file__).read_bytes()),
              "linker_sha256": digest(linker.read_bytes()), "archive_sha256": digest(zip_path.read_bytes()),
              "windows_loader_exercised": False, "host_execution": False, "complete_abi_proved": False,
              "unicorn": uc.__version__, "z3": z3.get_version_string(), "members": members, "images": results}
    (output / "windows.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print(len(results), sum(row["cases"] for row in results), digest(zip_path.read_bytes()))


if __name__ == "__main__":
    run(*[Path(name).resolve() for name in sys.argv[1:]])
