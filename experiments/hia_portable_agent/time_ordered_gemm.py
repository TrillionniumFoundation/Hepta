"""Fixed HIA whole-matrix schedules against unchanged R50 and strict C++/Rust controls."""
from __future__ import annotations

import argparse
from array import array
from contextlib import ExitStack
import ctypes as C
from hashlib import sha1
import json
from pathlib import Path
import random
import shutil
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import time_binary64 as prior
from time_binary64 import ref, need, wire, digest, address, U, GEMM, CPU, ns
from typed_linux import sealed, fixed, observe

SCHEMA = "hepta.hia.whole-binary64-matrix.v1"
COMPILER = "f53305e5a323337b8cd9c845fde25efbc2f52c1b7e30e831cd88f32004323a7a"
LINK_SRC = "5479b1ed8cc0669446bdada53603a9123b1cae0bd40542de6e97d57753ee6418"
LINKER = "9f5cd35da1c19efbf50177905a029cc5da446aed94c8f049a20e553ec113fb78"
SOURCE = "9a4f4a47a7a4de3156b6795e6e67788fa9657bc1ab94fb74eedbe3e6d20dcf62"
EMITTER = "da09b85708ba2a322666a147c9fb48fcdf674176872024bfd2d0944aad965ae2"
CORE = "3f07dbc2dc8092ba9b9f01c341ac0470d34106eea92029c4c25a2e3b93fbf975"
REFERENCE = {1: "fb69ed86dccd8efae7439e7dfd23d0b3651cb786df27936e9aaad7be42cafd5c",
             4: "c780b243d103c0dd84f7cc914fd35e8704b6ae62b3af1d9fdf0fd99d8c47aea8"}
PANEL = ("one", "four", *prior.MATRICES)
NAME = "r17_gemm2x128"


def identity(seed):
    for name, oid in (("time_binary64.py", "63fdcb5ebdd8eb4390dbf6c3642799daf0645868"),
                      ("ordered_gemm.s", "2929adc1c384cd5aafa39b787206ea9a486b01e5")):
        raw = (HERE/name).read_bytes()
        need(sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest() == oid, "source "+name)
    fixed(HERE/"ordered_gemm.hepta", SOURCE, 1 << 17)
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), prior=prior.identify(seed),
                compiler=COMPILER, source=SOURCE, emitter=EMITTER, linker=LINKER, core=CORE,
                panel=list(PANEL), seed=seed, reference={str(w): h for w, h in REFERENCE.items()},
                scope="Installed complete matrix ABI. Four is the declared primary. One is an "
                      "ablation. No general Core backend replacement or runtime tuning.")


def invoke(tool, data, work, *, rejected=False):
    with sealed(tool) as (fd, path):
        run = subprocess.run([path], input=data, cwd=work, pass_fds=(fd,),
                             capture_output=True, timeout=60, env={"PATH": ""})
    need(run.returncode == (2 if rejected else 0) and not run.stderr and
         bool(run.stdout) != rejected, "HIA build or rejection")
    return run.stdout


def assemble_reference(width, work):
    # Only a separate cross-check. Neither the object nor the linked image
    # under test takes machine code or relocations from GNU as.
    obj, binary = work/f"ref-{width}.o", work/f"ref-{width}.bin"
    flag = ["--defsym", "FOUR=1"] if width == 4 else []
    subprocess.run(["as", "--64", *flag, HERE/"ordered_gemm.s", "-o", obj], check=True)
    subprocess.run(["objcopy", "-O", "binary", "-j", ".text", obj, binary], check=True)
    text = binary.read_bytes()
    need(digest(text) == REFERENCE[width], "independent reference text")
    return text


def build(compiler, work, gemm, stack, *, static=False):
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact
    from hepta.hia_machine_elf import _reference_write_elf_object
    core = gemm.classify(gemm.reference_program())
    need(core.sha256 == CORE and gemm.BUFFER_EXPORTS == ((NAME, 1 << 20),), "declared GEMM graph")
    gemm.require_host()
    source = fixed(HERE/"ordered_gemm.hepta", SOURCE, 1 << 17)
    producer = invoke(compiler, source, work)
    normal = render_assembly(assemble_program(source)).encode()
    need(digest(producer) == EMITTER and invoke(compiler, normal, work) == producer, "HIA emitter")
    linker = invoke(compiler, fixed(HERE.parent/"hia_multi_leaf/native/link.hepta", LINK_SRC, 1 << 17), work)
    need(digest(linker) == LINKER, "HIA linker")
    record, targets, bindings = {}, [], []
    tail = bytes.fromhex(CORE)+NAME.encode()
    for w in (1, 4):
        request = bytes([w])+tail
        obj = invoke(producer, request, work)
        image = invoke(linker, obj, work)
        bound = bind_scalar_leaf_artifact(obj, image, NAME)
        code = bound["text"]
        reference = assemble_reference(w, work)
        if code != reference:
            offset = next((i for i, pair in enumerate(zip(code, reference)) if pair[0] != pair[1]),
                          min(len(code), len(reference)))
            raise ValueError(f"columns={w}, first difference {offset}, "
                             f"HIA {code[offset:offset+24].hex()}, GNU {reference[offset:offset+24].hex()}")
        symbol = dict(name=NAME, offset=0, size=len(reference), **{"global": True})
        need(obj == _reference_write_elf_object(reference, [symbol], []) and
             bound["entry"] == 0 and bound["text_vaddr"] == 4096, "complete GEMM object")
        record[str(w)] = dict(request=request.hex(), object=digest(obj), image=digest(image),
                              text=digest(code), text_bytes=len(code))
        if not static:
            fd, path = stack.enter_context(sealed(image))
            library = C.CDLL(path)
            fn = GEMM((NAME, library))
            ptr = C.cast(fn, C.c_void_p).value
            need(C.string_at(ptr, len(code)) == code, "entry bytes")
            observe(fd, ptr, code)
            bindings.append((fd, ptr, code))
            targets.append((library, fn))
    if static:
        request = bytes([4])+tail
        malformed = [b"", request[:-1], request+b"x"]+[bytes([i])+tail for i in range(256) if i not in (1, 4)]
        malformed += [request[:i]+bytes([request[i]^1])+request[i+1:] for i in range(1, len(request))]
        for data in malformed:
            invoke(producer, data, work, rejected=True)
        record["refused"] = len(malformed)
    return targets, bindings, record


def exact_f32(word):
    """Test the dyadic precision and exponent, independently of the emitter masks."""
    if word & (ref.SIGN-1) == 0:
        return True
    if word & ref.INF == ref.INF:
        return False
    value, power = ref.finite(word)
    trailing = (value & -value).bit_length()-1
    return (value.bit_length()-trailing <= 24 and power+trailing >= -149
            and power+value.bit_length()-1 <= 127)


def domain(fn):
    h, w, y = (U*256)(), (U*128)(), (U*2)()
    w[0] = ref.ONE
    counted = [0, 0]
    for field in range(2048):
        for j in range(53):
            word = (((field+j) & 1) << 63) | (field << 52) | ((1 << j) if j < 52 else 0)
            h[0], y[0], y[1] = word, ref.NAN, ref.NAN
            ok = exact_f32(word)
            status = fn(h, 2048, w, 1024, y, 16, 1)
            expected = (word if word & (ref.SIGN-1) else 0, 0) if ok else (ref.NAN, ref.NAN)
            need(status == (0 if ok else 2) and tuple(y) == expected, f"domain {word:#x}")
            counted[int(ok)] += 1
    return dict(rejected=counted[0], finite=counted[1])


def qualify(observer, targets, seed):
    spread = {n: ref.matrix(seed, n) for n in (*ref.SHAPES, 4, 5, 6, 7, 509, 510, 511)}
    bounded = {n: prior.bounded(seed, n) for n in ref.SHAPES}
    result = {}
    for w, (lib, fn) in zip((1, 4), targets, strict=True):
        data = dict(spread=ref.matrix_check(observer, lib, spread),
                    bounded=ref.matrix_check(observer, lib, bounded), domain=domain(fn))
        h, m, expected = spread[1]
        # The same valid input repeated as writable output must be rejected.
        p, q = address(h), address(m)
        old = digest(h), digest(m)
        for output in (p, q):
            need(fn(p, 2048, q, 1024, output, 16, 1) == 4 << 32 and
                 old == (digest(h), digest(m)), "alias rejection")
        # Byte-aligned ranges are part of the borrowed-byte contract.
        for n, (a, b, c) in spread.items():
            left = C.create_string_buffer(b"x"+a.tobytes())
            right = C.create_string_buffer(b"yy"+b.tobytes())
            out = C.create_string_buffer(3+8*len(c))
            views = [C.cast(C.byref(arg, off), ref.PTR) for arg, off in
                     ((left, 1), (right, 2), (out, 3))]
            need(fn(views[0], len(a)*8, views[1], len(b)*8, views[2], len(c)*8, n) == 0
                 and out.raw[3:] == c.tobytes(), "unaligned byte matrix")
        result[str(w)] = dict(**data, alias=2, unaligned=len(spread))
    return result


def fixtures(seed):
    rng = random.Random(seed+155)
    for key, data, record in prior.inputs(seed):
        if len(data) == 3:
            record["order"] = prior.schedule(rng, len(PANEL))
            yield key, data, record


def measure(seed, panel):
    records = []
    for key, (h, w, expected), record in fixtures(seed):
        y = array("Q", [ref.NAN])*len(expected)
        output = address(y)
        args = (address(h), len(h)*8, address(w), len(w)*8, output, len(y)*8, len(y)//2)
        record["ns"], record["cpus"] = [], []
        for order in record["order"]:
            elapsed, cpus = [None]*len(PANEL), [None]*len(PANEL)
            for j in order:
                fn = panel[j]
                C.memset(output, 255, C.sizeof(output))
                first = CPU()
                start = ns()
                status = fn(*args)
                dt = ns()-start
                last = CPU()
                need(status == 0 and y == expected, "timed matrix "+key+" "+PANEL[j])
                elapsed[j], cpus[j] = dt, [first, last]
            record["ns"].append(elapsed)
            record["cpus"].append(cpus)
        need(record["digests"] == [digest(x) for x in (h, w, expected)], "immutable inputs")
        records.append(record)
    return records


def metrics(report):
    cells, totals = {}, {k: [0]*len(PANEL) for k in ("all", "spread", "bounded")}
    count = changes = words = 0
    for row in report["observations"]:
        key = row["name"]
        for times, cpus, order in zip(row["ns"], row["cpus"], row["order"], strict=True):
            need(len(times) == len(cpus) == len(order) == len(PANEL) and
                 all(type(x) is int and 0 < x < 1 << 63 for x in times), "observations")
            for a, b in cpus:
                need(type(a) is type(b) is int and min(a, b) >= 0, "CPU")
                changes += a != b
                count += 1
                words += row["words"]
        for group in ("all", key.split("_")[0]):
            for j, col in enumerate(zip(*row["ns"], strict=True)):
                totals[group][j] += sum(col)
        cells[key] = dict(median_ns={k: median(t[j] for t in row["ns"]) for j, k in enumerate(PANEL)},
                          four_over={k: median(t[1]/t[j] for t in row["ns"]) for j, k in enumerate(PANEL)})
    need(count == 1000 and len(cells) == 10 and words == 264400, "complete panel")
    overall = {name: dict(ns=dict(zip(PANEL, series, strict=True)),
                 four_over={k: series[1]/series[j] for j, k in enumerate(PANEL)})
               for name, series in totals.items()}
    return dict(cells=cells, total=overall, samples=count, cpu_changes=changes, results=words,
                elapsed_ns=report["elapsed_ns"], before=report["before"], after=report["after"])


def replay(path):
    raw = path.read_bytes()
    report = json.loads(raw)
    seed = report["seed"]
    need(type(seed) is int and 0 <= seed < 1 << 32 and raw == wire(report)+b"\n", "canonical report")
    need(all(report[k] == v for k, v in identity(seed).items()), "identity")
    for row, (_, _, expected) in zip(report["observations"], fixtures(seed), strict=True):
        need(all(row[k] == v for k, v in expected.items()), "matrix and timing order")
    for w, sha in REFERENCE.items():
        product = report["ordered"][str(w)]
        need(product["text"] == sha and product["request"] ==
             (bytes([w])+bytes.fromhex(CORE)+NAME.encode()).hex(), "schedule and code")
        checks = report["additional"][str(w)]
        need(checks["spread"]["valid_calls"] == 72 and checks["bounded"]["valid_calls"] == 30
             and sum(checks["domain"].values()) == 108544 and checks["alias"] == 2
             and checks["unaligned"] == 12, "additional coverage")
    result = metrics(report)
    need(report["metrics"] == result, "score")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--source-root", type=Path)
    action.add_argument("--replay", type=Path)
    cli.add_argument("--compiler", type=Path)
    cli.add_argument("--static-only", action="store_true")
    cli.add_argument("--seed", type=int, default=710403)
    for key, value in zip((*prior.COMPILERS, "ld", "objdump"), ("g++", "clang++", "rustc", "ld", "objdump"),
                          strict=True):
        cli.add_argument("--"+key, default=value)
    opts = cli.parse_args()
    need(sys.byteorder == "little" and array("Q").itemsize == 8, "word layout")
    if opts.replay:
        sys.stdout.buffer.write(wire(replay(opts.replay))+b"\n")
        return
    need(opts.compiler is not None and 0 <= opts.seed < 1 << 32, "fixed compiler and seed")
    report = identity(opts.seed)
    backend, scalar, gemm = ref.load_main(opts.source_root.resolve(strict=True))
    compiler = fixed(opts.compiler.resolve(strict=True), COMPILER, 2 << 20)
    with TemporaryDirectory(prefix="ordered-gemm-") as directory, ExitStack() as stack:
        work = Path(directory)
        targets, mappings, report["ordered"] = build(compiler, work, gemm, stack, static=opts.static_only)
        if not opts.static_only:
            libraries, report["foreign"] = prior.controls(opts, work)
            _, originals, report["direct"] = prior.load(backend, scalar, gemm, libraries, work)
            observer = libraries["host"]
            report["qualification"] = prior.qualify(opts.seed, libraries, originals, observer)
            report["additional"] = qualify(observer, targets, opts.seed)
            panel = [fn for lib, fn in targets]+originals
            report["before"] = prior.host()
            start = ns()
            report["observations"] = measure(opts.seed, panel)
            report["elapsed_ns"] = ns()-start
            report["after"] = prior.host()
            report["metrics"] = metrics(report)
            for binding in mappings:
                observe(*binding)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
