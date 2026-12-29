"""Qualify two isolated HIA source scans, matched controls and the fixed cost gate."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import ctypes as C
from hashlib import sha1
import json
from pathlib import Path
import re
import shutil
from struct import pack
import subprocess
import sys
from tempfile import TemporaryDirectory

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import time_ordered_gemm as ordered
from time_ordered_gemm import prior, ref, U, CPU, ns, fixed, observe, digest, wire, need, sealed

SCHEMA = "hepta.hia.source-scans.qualification.v1"
SOURCE = "770514abd9f2e9994b2254121c3cabb0e3f026791f43fbc615df457e103311d1"
EMITTER = "fa3d4b79727a4fc8eed015092c1b8cb892a8ea150ba0effc913863724be42a00"
GATE = "26f4a82a96159fe7bc3ed87402e0fbfb114bb564f7808215d70b9dcb09866169"
PINS = {"source_stats.hepta": "2a1167e92c5e4cf9d273976d356d080ee71c2ea2",
        "source_stats.s": "c03d4fb81b48b49c6cbf01ea6be20bf2e33be2b7",
        "source_stats.cc": "84a43d98d31f5e2fe95ee9d54629d4c99f02fa94",
        "source_stats.rs": "cd70ad09e6169d99e31e853cc158fc0445140ad5",
        "bitmap_gate.hepta": "6481edc2a6fe425c0e90b2f3f8171ec609060031",
        "time_ordered_gemm.py": "a7792be20848b6126d09baf29a395f3165b5d2d0",
        "time_binary64.py": "63fdcb5ebdd8eb4390dbf6c3642799daf0645868",
        "check_binary64.py": "d2c6cbc0749b8ce7081f3f9307074ccfd96769a2"}
TEXT = {"wc": "241e33e6f7d317074c1384999932df9ed6578f9afde75e7882ee4e251b125f38",
        "lint": "501ad08b5517ff71acbe74d7ce941cad15bb571259df64fe85474ab1b07744d2"}
NAME = "text_stat"
REQUEST = {"wc": b"\x01text_stat", "lint": b"\x04text_stat"}
TARGET = ["avx512f", "avx512bw", "avx2", "bmi1", "bmi2", "popcnt"]
CPP = ["-std=c++17", "-O3", "-march=x86-64", "-mavx512f", "-mavx512bw", "-mavx2",
       "-mpopcnt", "-mbmi", "-mbmi2", "-fPIC", "-fno-exceptions", "-fno-rtti", "-c", "test.cc", "-o", "test.o"]
RUST = ["-Ctarget-feature="+",".join("+"+t for t in TARGET) if s.startswith("-Ctarget-feature=")
        else s for s in prior.RUST]
ABI = C.CFUNCTYPE(U, C.c_void_p, U)
LIMIT = 1 << 24
STYLES = ("direct", "vector")


def git_id(data):
    return sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()


def source(name):
    data = (HERE/name).read_bytes()
    need(git_id(data) == PINS[name], "experiment input "+name)
    return data


def identity():
    inputs = {k: digest(source(k)) for k in PINS}
    inputs["typed_linux.py"] = digest((HERE/"typed_linux.py").read_bytes())
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), main=ref.MAIN,
                inputs=inputs, compiler=ordered.COMPILER, linker=ordered.LINKER, producer=EMITTER,
                text=TEXT, gate=GATE, required=TARGET, cpp=CPP, rust=RUST, ld=prior.LD,
                scope="Two fixed byte predicates. The emitter constants were transcribed from "
                      "the authored GNU assembly. Assembling again checks consistency only.")


def host():
    rows = [set(row.split(":", 1)[1].split()) for row in Path("/proc/cpuinfo").read_text().splitlines()
            if row.startswith("flags")]
    need(sys.platform == "linux" and sys.byteorder == "little" and C.sizeof(C.c_void_p) == 8 and
         rows and all(set(TARGET) <= r for r in rows), "Linux x86-64 vector target")


def oracle(task, data):
    need(task in TEXT and len(data) <= LIMIT, "oracle input")
    if task == "wc":
        return data.count(b"\n") << 32 | len(data.split())
    return data.count(b"\t") << 32 | sum(1 for _ in re.finditer(rb"[ \t](?=\r|\n|\Z)", data))


def proof():
    """Lane and range lemmas on the specified recurrence. No machine-code semantics in Z3."""
    checks = {}
    def prove(name, assume, bad):
        solver = z.Solver()
        solver.set(timeout=10000)
        solver.add(assume)
        for expected in (z.sat, z.unsat):
            result = solver.check()
            if result == z.unknown:
                raise ValueError(name+" unknown "+solver.reason_unknown())
            if result != expected:
                raise ValueError(name+" "+str(result)+(" "+str(solver.model()) if result == z.sat else ""))
            if expected == z.sat:
                solver.add(bad)
        checks[name] = ["sat", "unsat"]
    c = z.BitVec("byte", 8)
    prove("unsigned_range", True, z.ULE(c-9, 4) != z.Or(*(c == x for x in range(9, 14))))
    prev, cur, ends = z.BitVecs("previous current boundaries", 64)
    shld = z.Extract(127, 64, z.Concat(cur, prev) << 1)
    starts = cur & ~shld
    tails = ends & shld
    mismatch = []
    for i in range(64):
        bit = z.Extract(i-1, i-1, cur) if i else z.Extract(63, 63, prev)
        mismatch += [z.Extract(i, i, starts) != (z.Extract(i, i, cur) & ~bit),
                     z.Extract(i, i, tails) != (z.Extract(i, i, ends) & bit)]
    prove("carry_and_predicates", True, z.Or(*mismatch))
    n, j, count, delta = z.Ints("n j count delta")
    take = z.If(n-j > 64, 64, n-j)
    prove("extent_and_count", z.And(0 <= j, j < n, n <= LIMIT, count >= 0, count <= j,
          delta >= 0, delta <= take), z.Or(j+take > n, take < 1, count+delta > j+take,
          count+delta+1 >= 1 << 32, (n-j > 64) != (j+take < n)))
    for n in range(1, 65):
        active = ((1 << 64)-1) & ((1 << n)-1)
        for i in range(64):
            need((active >> i) & 1 == (i < n), "tail lanes")
    need(0 not in (9, 10, 13, 32), "inactive zero bytes never count as tab, blank or line ending")
    return dict(solver=z.get_version_string(), checks=checks, lane_tail_cases=4096, limit=LIMIT)


def reference(task, work):
    obj, binary = work/(task+".o"), work/(task+".bin")
    flag = ["--defsym", "LINT=1"] if task == "lint" else []
    subprocess.run(["as", "--64", *flag, HERE/"source_stats.s", "-o", obj], check=True)
    subprocess.run(["objcopy", "-O", "binary", "-j", ".text", obj, binary], check=True)
    data = binary.read_bytes()
    need(digest(data) == TEXT[task], "reference "+task)
    return data


def build(opts, work, stack, *, expected=None):
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact
    from hepta.hia_machine_elf import _reference_write_elf_object
    host()
    compiler = fixed(opts.compiler.resolve(strict=True), ordered.COMPILER, 2 << 20)
    data = fixed(HERE/"source_stats.hepta", SOURCE, 1 << 17)
    producer = ordered.invoke(compiler, data, work)
    need(digest(producer) == EMITTER, "text emitter")
    linker = ordered.invoke(compiler, fixed(HERE.parent/"hia_multi_leaf/native/link.hepta",
                            ordered.LINK_SRC, 1 << 17), work)
    need(digest(linker) == ordered.LINKER, "pinned linker")
    gate = ordered.invoke(compiler, source("bitmap_gate.hepta"), work)
    need(digest(gate) == GATE, "decision gate")
    targets, bindings, products = {}, [], {}
    for task, request in REQUEST.items():
        obj = ordered.invoke(producer, request, work)
        image = ordered.invoke(linker, obj, work)
        bound = bind_scalar_leaf_artifact(obj, image, NAME)
        code = bound["text"]
        need(digest(code) == TEXT[task] and bound["entry"] == 0 and bound["text_vaddr"] == 4096,
             "text image "+task)
        symbol = {"name": NAME, "global": True, "offset": 0, "size": len(code)}
        need(obj == _reference_write_elf_object(code, [symbol], []), "complete object")
        products[task] = dict(object=digest(obj), image=digest(image), text=digest(code),
                              text_bytes=len(code), request=request.hex())
        if expected is None:
            need(code == reference(task, work), "text consistency")
        else:
            need(products[task] == expected[task], "qualified product")
        fd, path = stack.enter_context(sealed(image))
        library = C.CDLL(path)
        fn = ABI((NAME, library))
        ptr = C.cast(fn, C.c_void_p).value
        observe(fd, ptr, code)
        bindings.append((fd, ptr, code, library))
        targets[task] = fn
    if expected is None:
        normal = render_assembly(assemble_program(data)).encode()
        need(ordered.invoke(compiler, normal, work) == producer, "normalized source")
        request = REQUEST["wc"]
        bad = [b"", request[:-1], request+b"x"]+[bytes([j])+request[1:] for j in range(256) if j not in (1, 4)]
        bad += [request[:i]+bytes([request[i]^(1 << b)])+request[i+1:]
                for i in range(1, len(request)) for b in range(8)]
        for raw in bad:
            ordered.invoke(producer, raw, work, rejected=True)
        products["malformed_refused"] = len(bad)
        for raw in (b"", bytes(543), bytes(545)):
            ordered.invoke(gate, raw, work, rejected=True)
        for flags, a, b, costs in ((63, 101, 1, 100), (63, 102, 1, 100), (62, 102, 1, 100),
                                   (63, 1, 102, 0), (63, 0, 0, 0), (63, 2**64-1, 1, 2**64-1)):
            raw = pack("<68Q", flags, 0, costs, 0, *([a, b]*32))
            need(ordered.invoke(gate, raw, work) == bytes([int(flags == 63 and a-b > costs)]), "gate")
    return targets, bindings, gate, products


def controls(opts, work):
    keys = (*prior.COMPILERS, "ld", "objdump")
    paths = {k: Path(shutil.which(getattr(opts, k))).resolve(strict=True) for k in keys}
    need(paths["rustc"].name != "rustup", "real rustc executable")
    def run(key, args, directory):
        result = subprocess.run([paths[key], *args], cwd=directory, capture_output=True, timeout=90)
        need(result.returncode == 0, result.stderr.decode("utf-8", "replace")[:1800])
        return result.stdout.decode("ascii", "replace")
    info = {k: dict(version=run(k, ["--version"], work).splitlines()[0], sha256=digest(path.read_bytes()))
            for k, path in paths.items()}
    products, targets, libraries = {}, {}, {}
    for key in prior.COMPILERS:
        folder = work/key
        folder.mkdir()
        rust = key == "rustc"
        ext = ".rs" if rust else ".cc"
        data = source("source_stats"+ext)
        (folder/("test"+ext)).write_bytes(data)
        run(key, RUST if rust else CPP, folder)
        run("ld", prior.LD, folder)
        path = folder/"test.so"
        libraries[key] = C.CDLL(str(path))
        symbols = {}
        for task in TEXT:
            for style in STYLES:
                name = task+"_"+style
                targets[task, key, style] = ABI((name, libraries[key]))
                asm = run("objdump", ["--disassemble="+name, "--no-show-raw-insn", "test.so"], folder)
                need("<"+name+">:" in asm, "missing control")
                symbols[name] = dict(zmm=asm.count("zmm"), popcnt=asm.count("popcnt"))
                if style == "vector":
                    need(all(symbols[name].values()), "matched vector "+key+" "+name)
        products[key] = dict(source=digest(data), image=digest(path.read_bytes()), symbols=symbols)
    return targets, libraries, dict(tools=info, products=products)


def cases():
    for a in range(256):
        for b in range(256):
            yield b"x"*63+bytes((a, b)), 0
    pattern = (bytes(range(256))+b"A \t\r\n Z\n\t")*16
    for length in (*range(131), 511, 4095, 4096):
        for offset in (0, 1, 63):
            yield pattern[:length], offset
            yield b" "*length, offset
            yield b"\t\n"*(length//2)+b"\t"*(length % 2), offset
    yield b"x"*LIMIT, 1


def qualify(hia, foreign):
    fns = {k: [hia[k]]+[foreign[k, c, style] for c in prior.COMPILERS for style in STYLES] for k in TEXT}
    for group in fns.values():
        for fn in group:
            need(all(fn(None, n) == 0 for n in (0, LIMIT+1, 2**64-1)), "invalid length or empty")
    count = 0
    for data, offset in cases():
        block = b"\xa5"*offset+data+b"\xa5"
        ptr = C.cast(C.c_char_p(block), C.c_void_p).value+offset
        for task, group in fns.items():
            expected = oracle(task, data)
            for i, fn in enumerate(group):
                need(fn(ptr, len(data)) == expected, f"{task} function {i}, input {count}")
        need(block == b"\xa5"*offset+data+b"\xa5", "immutable input")
        count += 1
    return dict(cases=count, pairs=65536, functions=sum(map(len, fns.values())), null_calls=42)


def configure(cli):
    cli.add_argument("--compiler", type=Path)
    for key, value in zip((*prior.COMPILERS, "ld", "objdump"), ("g++", "clang++", "rustc", "ld", "objdump"),
                          strict=True):
        cli.add_argument("--"+key, default=value)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--source-root", type=Path)
    action.add_argument("--replay", type=Path)
    configure(cli)
    opts = cli.parse_args()
    report = identity()
    report["proof"] = proof()
    with TemporaryDirectory(prefix="source-stats-") as directory, ExitStack() as stack:
        work = Path(directory)
        if opts.replay:
            raw = opts.replay.read_bytes()
            record = json.loads(raw)
            need(raw == wire(record)+b"\n" and all(record[k] == v for k, v in report.items()),
                 "qualification identity")
            for task in TEXT:
                data = reference(task, work)
                entry = record["products"][task]
                need(entry["text_bytes"] == len(data) and entry["text"] == digest(data), "GNU text")
            need(record["products"]["malformed_refused"] == 329 and
                 record["checks"] == dict(cases=66743, pairs=65536, functions=14, null_calls=42),
                 "coverage")
            sys.stdout.buffer.write(raw)
            return
        need(opts.compiler is not None, "fixed compiler required")
        ref.load_main(opts.source_root.resolve(strict=True))
        hia, bindings, gate, report["products"] = build(opts, work, stack)
        foreign, libraries, report["controls"] = controls(opts, work)
        report["checks"] = qualify(hia, foreign)
        for fd, address, code, library in bindings:
            observe(fd, address, code)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
