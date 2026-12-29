"""Check HIA-generated source-statistic projections, their paired execution and shared loop."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import ctypes as C
import json
from pathlib import Path
import re
import shutil
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import source_stats as kit
from source_stats import ordered, prior, ref, U, fixed, observe, digest, wire, need, sealed, git_id, host

SCHEMA = "hepta.hia.source-fusion.qualification.v1"
SOURCE = "1f09228f77d3cfae3d63d8c8ae5f9396f5b33d5b11a3a46d733c023336de8726"
EMITTER = "d347e931cd4badcdf34e43b48cc48e8ae8254fe59b6d02c7ed081ff2a1c56821"
PINS = {"source_fusion.hepta": "f8132110fb2cac1ed6de96abce815761db499004",
        "source_fusion.s": "694e89c9975b996bf77cd8d70443bce15b1cb5d6",
        "source_fusion.cc": "9039455f69f8f019b207815f9f4640731a5a5b0e",
        "source_fusion.rs": "1a9384608ccc15d4e5b92ecdfaf11083f8c0deca",
        "source_stats.py": "37df7e1032536c7ae70c72bb47659b5004aa5e4e"}
TEXT = {"wc": "88364df7accc65a6023694e3219de841164144fead8fd3d7330a75e90395eb9c",
        "lint": "f5eb31f3286bfc320d1886339176ec7e57bacf71c9f5801277c3d5ce1c2f9133",
        "fused": "27d5da8db7653114bd3dcfd23853b8958cd60902668d9d63b78dae19b8fd8259",
        "paired": "5d63f7328b8046d86d11bc3c38bbc194c061db73eb115e844431b7b1a460ad4c"}
NAME = "text_scan"
REQUEST = {key: bytes([i])+NAME.encode() for i, key in enumerate(TEXT, 1)}
STYLES = ("paired", "fused")


class Stats(C.Structure):
    _fields_ = [("wc", U), ("lint", U)]


ABI = C.CFUNCTYPE(Stats, C.c_void_p, U)


def source(name):
    data = (HERE/name).read_bytes()
    need(git_id(data) == PINS[name], "experiment input "+name)
    return data


def identity():
    need(C.sizeof(Stats) == 16 and Stats.lint.offset == 8, "SysV aggregate layout")
    inputs = {k: digest(source(k)) for k in PINS}
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), kit=kit.identity(),
                inputs=inputs, producer=EMITTER, text=TEXT, abi="const u8*, u64 -> {u64 wc, u64 lint}",
                scope="Four closed request modes, including projections and an unchanged two-call "
                      "control. Predicate and schedule lemmas assume instruction semantics.")


def proof():
    record = kit.proof()
    b = z.BitVec("source_byte", 8)
    valid, was_word, was_blank = z.Bools("valid was_word was_blank")
    shared = z.If(valid, b, 0)
    line, space, tab = shared == 10, shared == 32, shared == 9
    word = z.And(valid, z.Not(z.Or(space, z.ULE(shared-9, 4))))
    blank = z.Or(tab, space)
    end = z.Or(line, shared == 13)
    # Both channels and both loop-carried bits use the same loaded byte.
    fused = (line, z.And(word, z.Not(was_word)), word, tab, z.And(end, was_blank), blank)
    independent = z.Not(z.Or(*(b == i for i in (9, 10, 11, 12, 13, 32))))
    separate = (b == 10, z.And(independent, z.Not(was_word)), independent, b == 9,
                z.And(z.Or(b == 10, b == 13), was_blank), z.Or(b == 9, b == 32))
    solver = z.Solver()
    solver.set(timeout=10000)
    need(solver.check() == z.sat, "base case")
    solver.add(z.Or(*(x != z.And(valid, y) for x, y in zip(fused, separate, strict=True))))
    answer = solver.check()
    if answer == z.unknown:
        raise ValueError("projection unknown "+solver.reason_unknown())
    need(answer == z.unsat, "lane divergence")
    record["checks"]["two_projections"] = ["sat", "unsat"]
    return record


def reference(task, work):
    obj, binary = work/(task+".o"), work/(task+".bin")
    mode = REQUEST[task][0]
    subprocess.run(["as", "--64", "--defsym", f"MODE={mode}", HERE/"source_fusion.s", "-o", obj], check=True)
    subprocess.run(["objcopy", "-O", "binary", "-j", ".text", obj, binary], check=True)
    data = binary.read_bytes()
    need(digest(data) == TEXT[task], "reference "+task)
    return data


def layout(work, objdump):
    bodies = {k: reference(k, work) for k in TEXT}
    pair = bodies["paired"]
    need(pair[34:] == bodies["wc"]+bodies["lint"], "two original leaf bodies")
    destinations = []
    for at in (6, 25):
        need(pair[at] == 0xe8, "call opcode")
        destinations.append(at+5+unpack_from("<i", pair, at+1)[0])
    need(destinations == [34, 34+len(bodies["wc"])], "two call targets")
    observed = {}
    for k in TEXT:
        text = subprocess.check_output([objdump, "-d", "-Mintel", "--no-show-raw-insn", work/(k+".o")],
                                       text=True, timeout=10)
        ops = re.findall(r"^\s*[0-9a-f]+:\s+([a-z0-9]+)", text, re.M)
        loads = ops.count("vmovdqu8")
        carries = ops.count("shld")
        need(loads == (2 if k == "paired" else 1) and carries == (2 if k in STYLES else 1)
             and ops.count("popcnt") == carries*2 and ops.count("call") == (2 if k == "paired" else 0),
             "scan shape "+k)
        observed[k] = dict(load_sites=loads, carry_sites=carries, popcnt_sites=ops.count("popcnt"),
                           text_bytes=len(bodies[k]))
    return dict(bodies=observed, destinations=destinations)


def build(opts, work, stack, *, expected=None):
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact
    from hepta.hia_machine_elf import _reference_write_elf_object
    host()
    compiler = fixed(opts.compiler.resolve(strict=True), ordered.COMPILER, 2 << 20)
    data = fixed(HERE/"source_fusion.hepta", SOURCE, 1 << 17)
    producer = ordered.invoke(compiler, data, work)
    need(digest(producer) == EMITTER, "text emitter")
    linker = ordered.invoke(compiler, fixed(HERE.parent/"hia_multi_leaf/native/link.hepta",
                            ordered.LINK_SRC, 1 << 17), work)
    need(digest(linker) == ordered.LINKER, "pinned linker")
    targets, bindings, products = {}, [], {}
    for task, request in REQUEST.items():
        obj = ordered.invoke(producer, request, work)
        image = ordered.invoke(linker, obj, work)
        bound = bind_scalar_leaf_artifact(obj, image, NAME)
        code = bound["text"]
        if expected is None:
            other = reference(task, work)
            if code != other:
                offset = next((i for i, (x, y) in enumerate(zip(code, other)) if x != y), min(len(code), len(other)))
                raise ValueError(f"{task} byte {offset} HIA {code[offset:offset+20].hex()} "
                                 f"GNU {other[offset:offset+20].hex()} lengths {len(code)}, {len(other)}")
        need(digest(code) == TEXT[task] and bound["entry"] == 0 and bound["text_vaddr"] == 4096,
             "text image "+task)
        symbol = {"name": NAME, "global": True, "offset": 0, "size": len(code)}
        need(obj == _reference_write_elf_object(code, [symbol], []), "complete object")
        products[task] = dict(object=digest(obj), image=digest(image), text=digest(code),
                              text_bytes=len(code), request=request.hex())
        if expected is not None:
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
        bad = [b"", request[:-1], request+b"x"]+[bytes([j])+request[1:] for j in range(256) if j not in (1, 2, 3, 4)]
        bad += [request[:i]+bytes([request[i]^(1 << b)])+request[i+1:]
                for i in range(1, len(request)) for b in range(8)]
        for raw in bad:
            ordered.invoke(producer, raw, work, rejected=True)
        products["malformed_refused"] = len(bad)
    return targets, bindings, products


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
        data = source("source_fusion"+ext)
        (folder/("test"+ext)).write_bytes(data)
        run(key, kit.RUST if rust else kit.CPP, folder)
        run("ld", prior.LD, folder)
        path = folder/"test.so"
        libraries[key] = C.CDLL(str(path))
        symbols = {}
        for style in STYLES:
            targets[key, style] = ABI((style, libraries[key]))
            asm = run("objdump", ["--disassemble="+style, "--no-show-raw-insn", "test.so"], folder)
            need("<"+style+">:" in asm and "zmm" in asm and "popcnt" in asm, "vector "+key+" "+style)
            branches = re.findall(r"^\s*([0-9a-f]+):\s+j[a-z]+\s+([0-9a-f]+)\s", asm, re.M)
            symbols[style] = dict(zmm=asm.count("zmm"), popcnt=asm.count("popcnt"),
                                  backward_branches=sum(int(a, 16) > int(b, 16) for a, b in branches),
                                  load_sites=asm.count("vmovdqu8"))
        products[key] = dict(source=digest(data), image=digest(path.read_bytes()), symbols=symbols)
    return targets, libraries, dict(tools=info, products=products)


def qualify(hia, foreign):
    targets = [*hia.values(), *foreign.values()]
    for fn in targets:
        for n in (0, kit.LIMIT+1, 2**64-1):
            result = fn(None, n)
            need((result.wc, result.lint) == (0, 0), "short circuit")
    count = 0
    for data, offset in kit.cases():
        block = b"\xa5"*offset+data+b"\xa5"
        ptr = C.cast(C.c_char_p(block), C.c_void_p).value+offset
        expect = (kit.oracle("wc", data), kit.oracle("lint", data))
        wc, lint = (hia[k](ptr, len(data)) for k in ("wc", "lint"))
        need((wc.wc, lint.lint) == expect and (wc.lint, lint.wc) == (0, 0), "projections")
        for fn in (hia["paired"], hia["fused"], *foreign.values()):
            result = fn(ptr, len(data))
            need((result.wc, result.lint) == expect, f"joint input {count}")
        need(block == b"\xa5"*offset+data+b"\xa5", "input intact")
        count += 1
    return dict(cases=count, pairs=65536, functions=len(targets), null_calls=len(targets)*3)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--source-root", type=Path)
    action.add_argument("--replay", type=Path)
    kit.configure(cli)
    opts = cli.parse_args()
    report = identity()
    report["proof"] = proof()
    with TemporaryDirectory(prefix="source-fusion-") as directory, ExitStack() as stack:
        work = Path(directory)
        report["layout"] = layout(work, opts.objdump)
        if opts.replay:
            raw = opts.replay.read_bytes()
            record = json.loads(raw)
            need(raw == wire(record)+b"\n" and all(record[k] == v for k, v in report.items()),
                 "qualification identity")
            for task in TEXT:
                entry = record["products"][task]
                need(entry["text"] == TEXT[task] and
                     entry["text_bytes"] == report["layout"]["bodies"][task]["text_bytes"], "shape")
            need(record["products"]["malformed_refused"] == 327 and
                 record["checks"] == dict(cases=66743, pairs=65536, functions=10, null_calls=30),
                 "coverage")
            sys.stdout.buffer.write(raw)
            return
        need(opts.compiler is not None, "fixed compiler required")
        ref.load_main(opts.source_root.resolve(strict=True))
        hia, bindings, report["products"] = build(opts, work, stack)
        foreign, libraries, report["controls"] = controls(opts, work)
        report["checks"] = qualify(hia, foreign)
        for fd, address, code, library in bindings:
            observe(fd, address, code)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
