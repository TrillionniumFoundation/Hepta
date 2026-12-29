"""Compare two four-row HIA vector plans on the frozen grouped-stream protocol."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
import ctypes as C
import json
from pathlib import Path
import platform
import re
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import time_fusion as trial
from time_fusion import base, loop, packed, need, pin, wire, observe, fusion, N

SOURCE = "a97fdd9786dc50d314cff935b4fad90ef40290dd85cdb53a99b3124938270b3b"
PRODUCER = "bc7cedb377780bddbdefa10ba6303f4c2ae261ec55de393512991dd92bf1954f"
SCHEMA = "hepta.hia.four-row-stream.v1"
PANEL = ["packed", "avx2", "avx512"] + trial.PANEL[3:]
SPEC = {256: 3, 512: 4}


def request(core, width, plan, bits):
    loop.proof.profile(core, width, plan)
    need(bits in SPEC and len(plan) >= 7, "four to six columns")
    original = packed.packet(plan, width)
    return original[:2] + bytes([SPEC[bits]]) + original[3:]


def prefix(bits):
    """Closed encoding for one 192-byte block. No masked or partial reads.

    After the loop, YMM0..5 are the six consecutive four-word sums.
    A 512-bit load spans an even register and the upper half subsequently
    moved to its odd neighbor. All displacements are relative to RSI.
    """
    q = bytearray(loop.GUARD)
    if bits == 256:
        q += bytes.fromhex("c5fc77 90")  # VZEROALL, NOP
    else:
        need(bits == 512, "vector width")
        for r in (0, 2, 4):
            q += bytes([0xc5, 0xf9 - 8*r, 0xef, 0xc0 + 9*r])  # VPXOR
    start = len(q)
    for r in range(0, 6, bits // 256):
        off = r * 32
        if bits == 256:
            q += bytes([0xc5, 0xfd - 8*r, 0xd4])
            size = 0 if off == 0 else (1 if off < 128 else 4)
            mode = {0: 0, 1: 64, 4: 128}[size]
            q += bytes([mode + 8*r + 6]) + off.to_bytes(size, "little")
        else:
            q += bytes([0x62, 0xf1, 0xfd - 8*r, 0x48, 0xd4])
            # EVEX full-vector disp8 scales by 64, not by a single lane.
            q += bytes([6]) if not off else bytes([0x46 + 8*r, off // 64])
    q += bytes.fromhex("4881c6c0000000 4883ea04 75")
    q += (start - len(q) - 1).to_bytes(1, "little", signed=True)
    if bits == 512:
        for r in (0, 2, 4):
            q += bytes([0x62, 0xf3, 0xfd, 0x48, 0x3b, 0xc1 + 9*r, 1])
    # YMM0..2 += YMM3..5. Extract their high pairs to XMM3..5.
    for r in range(3):
        q += bytes([0xc5, 0xfd - 8*r, 0xd4, 0xc3 + 9*r])
    for r in range(3):
        q += bytes([0xc4, 0xe3, 0x7d, 0x39, 0xc3 + 9*r, 1])
    # Low halves in order AB EF CD CD AB EF. Recombine like pairs.
    q += bytes.fromhex("c5f9d4c4 c5e1d4da c5f1d4d5 c5f96fcb c5f877")
    return bytes(q)


def tail(plan, width):
    q = bytearray()
    for j in range((len(plan) + 1) // 2):
        r = j // 2
        if j & 1:
            q += bytes([102, 15, 115, 216+r, 8])
        q += bytes([102, 72, 15, 126, 192 + 8*r + int(j != 0)])
        if j:
            if width == 64:
                q.append(72)
            q += bytes([1 if plan[2*j-1] == "+" else 41, 200])
    return bytes(q) + b"\xc3"


def crosscheck(objdump, work, bits):
    """Use GNU objdump as a second reader for every vector operand."""
    sample = work / f"block{bits}"
    sample.write_bytes(prefix(bits))
    output = subprocess.run([objdump, "-D", "-b", "binary", "-m", "i386:x86-64", "-Mintel",
                             "--no-show-raw-insn", sample], cwd=work, check=True,
                            capture_output=True, timeout=10).stdout.decode("ascii", "replace")
    actual = [re.sub(r"\s+", "", s.lower()) for s in
              re.findall(r"^\s*[0-9a-f]+:\s+(.+)$", output, re.M)]
    need(not any("(bad)" in op for op in actual), "vector decoding")
    vec = "ymm" if bits == 256 else "zmm"
    expected = (["vzeroall"] if bits == 256 else
                [f"vpxorxmm{i},xmm{i},xmm{i}" for i in (0, 2, 4)])
    for i in range(0, 6, bits // 256):
        at = f"[rsi+0x{32*i:x}]" if i else "[rsi]"
        expected.append(f"vpaddq{vec}{i},{vec}{i},{vec}wordptr{at}")
    if bits == 512:
        expected += [f"vextracti64x4ymm{i+1},zmm{i},0x1" for i in (0, 2, 4)]
    expected += [f"vpaddqymm{i},ymm{i},ymm{i+3}" for i in range(3)]
    expected += [f"vextracti128xmm{i+3},ymm{i},0x1" for i in range(3)]
    expected += ["vpaddqxmm0,xmm0,xmm4", "vpaddqxmm3,xmm3,xmm2", "vpaddqxmm2,xmm1,xmm5",
                 "vmovdqaxmm1,xmm3", "vzeroupper"]
    need([op for op in actual if op.startswith("v")] == expected, "vector operands " + str(actual))
    return expected


def bounds(bits):
    block, ptr = z.BitVecs("block ptr", 64)
    remaining = N - 4*block
    at = ptr + 192*block
    pre = z.And(z.ULT(block, N//4), z.ULE(ptr, base.FULL - loop.SPAN), ptr & 7 == 0)
    bad = [z.ULT(remaining, 4), z.UGE(remaining-4, remaining),
           (remaining-4 != 0) != z.ULT(block+1, N//4),
           z.ULT(at, ptr), z.UGT(at+192, ptr+loop.SPAN), at+192 != ptr + 192*(block+1)]
    for offset in range(0, 192, bits//8):
        addr = at + offset
        end = addr + bits//8
        bad.extend([z.ULT(addr, at), z.ULT(end, addr), z.UGT(end, at+192), addr & 7 != 0])
    return loop.proof.obligation("four_row_bounds", z.And(pre, z.Or(*bad)), [block, ptr])


def transition(bits, width, plan, text):
    need(text == prefix(bits) + tail(plan, width), "whole four-row function")
    lanes = bits // 64
    old = [z.BitVec(f"v{j}", 64) for j in range(24)]
    rows = [z.BitVec(f"d{j}", 64) for j in range(24)]

    def add(a, b):
        return [x+y for x, y in zip(a, b, strict=True)]

    def project(regs):
        # Order the 256-bit halves as the actual VEXTRACTI64X4 instructions do.
        halves = [reg[j:j+4] for reg in regs for j in range(0, lanes, 4)]
        merged = [add(halves[r], halves[r+3]) for r in range(3)]
        x = [v[:2] for v in merged] + [v[2:] for v in merged]
        x[0] = add(x[0], x[4])
        x[3] = add(x[3], x[2])
        x[2] = add(x[1], x[5])
        x[1] = x[3]
        cols = x[0] + x[1] + x[2]
        return fusion.signed_sum(cols[:(len(plan)+1)//2], "+" + plan[1::2])

    before = [old[j:j+lanes] for j in range(0, 24, lanes)]
    after = [add(reg, rows[i*lanes:(i+1)*lanes]) for i, reg in enumerate(before)]
    want = project(before)
    for start in range(0, 24, 6):
        want += rows[start]
        for j, op in enumerate(plan[1::2], 1):
            want = want + rows[start+j] if op == "+" else want - rows[start+j]
    bad = z.Extract(width-1, 0, project(after)) != z.Extract(width-1, 0, want)
    return loop.proof.obligation(f"four_row_{bits}", bad, old + rows)["smt2_sha256"]


def generate(compiler, paths, work, groups):
    tools, identities = [], []
    for path, src, executable in (
        (HERE/"wide_loop.hepta", SOURCE, PRODUCER),
        (HERE.parent/"hia_multi_leaf/native/link.hepta", loop.LINK_SRC, loop.LINKER)):
        raw = loop.fixed(path, src, 1 << 17)
        core = loop.assemble_program(raw)
        canonical = loop.render_assembly(core).encode()
        need(loop.assemble_program(canonical).canonical_bytes == core.canonical_bytes, "Core")
        tool = loop.invoke(compiler, raw, work)
        need(pin(tool) == executable and tool == loop.invoke(compiler, canonical, work), "tool identity")
        tools.append(tool)
        identities.append(dict(source=src, core=core.sha256, program=executable))
    emit, link = tools
    sample = request(fusion.business("a+b+c-d", 64)[1], 64, "a+b+c-d", 256)
    invalid = [sample[:i]+bytes([sample[i] ^ 128])+sample[i+1:] for i in range(18)]
    invalid.extend([sample[:-1], sample+b"\0", packed.packet("a+b+c-d", 64),
                    sample[:3]+packed.packet("a+b-c", 64)[3:]])
    for packet in invalid:
        loop.invoke(emit, packet, work, True)
    vectors = [crosscheck(paths["objdump"], work, bits) for bits in SPEC]
    reads = [bounds(bits) for bits in SPEC]
    records, result = [], {}
    for i, width, plan in trial.PROFILES:
        core = fusion.business(plan, width)[1]
        need(core.sha256 == groups[plan, width]["core"], "fused Core")
        for bits in SPEC:
            packet = request(core, width, plan, bits)
            obj = loop.invoke(emit, packet, work)
            lib = loop.invoke(link, obj, work)
            bound = loop.bind_scalar_leaf_artifact(obj, lib, "fold_loop")
            code = bound["text"]
            symbol = {"name": "fold_loop", "offset": 0, "size": len(code), "global": True}
            need(bound["entry"] == 0 and bound["text_vaddr"] == 4096 and
                 loop._reference_write_elf_object(code, [symbol], []) == obj, "wide loop ELF")
            digest = transition(bits, width, plan, code)
            for offset in (15, 24, len(code)-3):
                bad = code[:offset] + bytes([code[offset] ^ 1]) + code[offset+1:]
                try:
                    transition(bits, width, plan, bad)
                except ValueError as exc:
                    need(str(exc) == "whole four-row function", "unexpected negative")
                else:
                    raise ValueError("changed loop accepted")
            records.append([plan, width, bits, packet.hex(), pin(obj), pin(lib), pin(code), digest])
            result[i, width, bits] = lib, code
    need(len(records) == 224, "all wide candidates")
    return result, dict(identities=identities, vectors=vectors, reads=reads, products=records,
                        corpus=pin(wire(records)), step_unsat=len(records),
                        mutations_rejected=3*len(records), bad_packets=len(invalid),
                        solver=z.get_version_string())


def measure(phase, seed, raw, stress, built, libs, narrow, wide):
    cpu = C.CDLL(None).sched_getcpu
    cpu.argtypes, cpu.restype = [], C.c_int
    driver = C.CFUNCTYPE(C.c_uint64, C.c_void_p, C.POINTER(C.c_uint64), C.c_uint64)
    tables = {a: trial.allocate(raw, a) for a in (0, 8)}
    check = trial.allocate(stress, 0)
    answers = {(r["plan"], r["width"]): r["checksum"] for _, r in trial.scenarios(phase, seed, stress)}
    result = []
    expected_bytes = raw.tobytes() + bytes(48)
    for i, row in trial.scenarios(phase, seed, raw):
        w, plan = row["width"], row["plan"]
        table = tables[row["alignment"]]
        with ExitStack() as stack:
            jobs, mapped = [], []
            for image, code in (narrow[i, w], wide[i, w, 256], wide[i, w, 512]):
                lib, fd = stack.enter_context(base.loaded(image))
                ptr = base.pointer(lib, "fold_loop", code)
                observe(fd, ptr, code)
                mapped.append((fd, ptr, code))
                jobs.append(driver(ptr))
            for k in base.COMPILERS:
                for kind in ("direct", "blocked"):
                    name = f"{kind}_{i}_{w}"
                    jobs.append(driver(base.pointer(libs[k], name, built[k][1][name][1])))
            need(len(jobs) == len(PANEL) == 9, "panel")
            row["entry_mod64"] = [C.cast(fn, C.c_void_p).value % 64 for fn in jobs]
            for j in row["order"][0]:
                fn = jobs[j]
                for bad in (0, N-1, N+1):
                    need(fn(None, table, bad) == 0, "count guard")
                need(fn(None, check, N) == answers[plan, w], "full-width " + PANEL[j])
                need(fn(None, table, N) == row["checksum"], "warmup " + PANEL[j])
            row["ns"], row["cpus"] = [], []
            for order in row["order"]:
                times, cpus = [None]*9, [None]*9
                for j in order:
                    fn = jobs[j]
                    first = cpu()
                    start = perf_counter_ns()
                    value = fn(None, table, N)
                    elapsed = perf_counter_ns() - start
                    last = cpu()
                    need(value == row["checksum"] and min(elapsed, first+1, last+1) > 0,
                         "timing or checksum " + PANEL[j])
                    times[j], cpus[j] = elapsed, [first, last]
                row["ns"].append(times)
                row["cpus"].append(cpus)
            for binding in mapped:
                observe(*binding)
            need(bytes(table) == expected_bytes, "unexpected table mutation")
        result.append(row)
    need(bytes(check) == stress.tobytes()+bytes(48), "unexpected mutation")
    return result


def fit(rows):
    # Same alternative/default threshold for all four families. Keep
    # packed as a separately measured baseline outside the choice set.
    choices = {}
    for context, families in trial.fit(rows).items():
        chosen = families["hia"]
        chosen["choice"] = PANEL[trial.PANEL.index(chosen["choice"])]
        choices[context] = families
    return choices


def metrics(report, data):
    samples, changes = 0, 0
    for phase, raw in data.items():
        for r, (_, exp) in zip(report[phase], trial.scenarios(phase, report["seed"], raw), strict=True):
            need(all(r[k] == v for k, v in exp.items()), "design and checksum")
            need(len(r["entry_mod64"]) == 9 and r["entry_mod64"][:3] == [0, 0, 0] and
                 all(type(m) is int and 0 <= m < 64 for m in r["entry_mod64"]), "alignment")
            need(len(r["ns"]) == 18, "rounds")
            for times, cpus in zip(r["ns"], r["cpus"], strict=True):
                need(len(times) == len(cpus) == 9 and
                     all(type(dt) is int and 0 < dt < 1 << 63 for dt in times), "times")
                for a, b in cpus:
                    need(type(a) is type(b) is int and min(a, b) >= 0, "CPU numbers")
                    changes += a != b
                    samples += 1
    policy = fit(report["train"])
    need(policy == report["policy"] and samples == 36288, "training or sample count")
    rows = report["holdout"]

    def chosen(r, name):
        if name in trial.FAMILIES:
            name = policy[trial.key(r)][name]["choice"]
        return PANEL.index(name)

    def ratios(group):
        out = {}
        for ref in (*PANEL, *base.COMPILERS):
            values = [trial.ratio(r, chosen(r, "hia"), chosen(r, ref)) for r in group]
            out[ref] = dict(cells=len(values), median=median(values),
                            faster_2pct=sum(x < 0.98 for x in values),
                            slower_2pct=sum(x > 1.02 for x in values))
        return out

    holdout = dict(all=ratios(rows), aligned=ratios([r for r in rows if r["alignment"] == 0]),
                   shifted=ratios([r for r in rows if r["alignment"] == 8]),
                   inventory=ratios([r for r in rows if r["plan"] == "a-b+c-d+e-f"]),
                   choices={k: dict(Counter(PANEL[chosen(r, k)] for r in rows)) for k in trial.FAMILIES})
    return dict(samples=samples, observed_cpu_changes=changes, wrong_counts=224*9*3,
                wide_checks=224*9, warmups=224*9, holdout=holdout)


def metadata(checks, data, seed):
    original = trial.metadata(checks, data, seed)
    original["sources"]["wide_fusion.py"] = pin(Path(__file__).read_bytes())
    del original["scalar"]
    original.update(schema=SCHEMA, panel=PANEL, wide_source=SOURCE, wide_emitter=PRODUCER)
    return original


def replay(report, checks, data):
    expected = metadata(checks, data, report["seed"])
    need(all(report[k] == v for k, v in expected.items()), "metadata")
    wide = report["wide"]
    need(wide["corpus"] == pin(wire(wide["products"])) and wide["step_unsat"] == 224 and
         wide["mutations_rejected"] == 672 and wide["bad_packets"] == 22 and
         wide["reads"] == [bounds(bits) for bits in SPEC], "preflight")
    keys = [(w, p, b) for _, w, p in trial.PROFILES for b in SPEC]
    for (w, p, b), record in zip(keys, wide["products"], strict=True):
        core = fusion.business(p, w)[1]
        text = prefix(b) + tail(p, w)
        symbol = {"name": "fold_loop", "offset": 0, "size": len(text), "global": True}
        obj = loop._reference_write_elf_object(text, [symbol], [])
        need(record[:5] == [p, w, b, request(core, w, p, b).hex(), pin(obj)]
             and record[6:] == [pin(text), transition(b, w, p, text)], "product checks")
    build = report["compilation"]
    need([build[k] for k in ("cpp", "rust", "link")] == [trial.CPP, trial.RUST, base.LD], "options")
    for k in base.COMPILERS:
        digest = pin(trial.controls(checks["groups"], k == "rustc"))
        need(build["builds"][k]["source"] == digest, "compiled source")
    result = metrics(report, data)
    need(report["metrics"] == result, "statistics")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--replay", type=Path)
    action.add_argument("--compiler", type=Path)
    cli.add_argument("--static-only", action="store_true")
    cli.add_argument("--seed", type=int, default=738401)
    for k, name in zip((*base.COMPILERS, "ld", "objdump"),
                       ("g++", "clang++", "rustc", "ld", "objdump"), strict=True):
        cli.add_argument("--" + k, default=name)
    opts = cli.parse_args()
    need(sys.byteorder == "little" and N == 32768 and loop.SPAN == N*48, "fixed layout")
    checks = fusion.check()
    if opts.replay:
        with opts.replay.open("rb") as f:
            raw = f.read((8 << 20) + 1)
        need(0 < len(raw) <= 8 << 20, "report size")
        report = json.loads(raw)
        seed = report["seed"]
        need(raw == wire(report)+b"\n" and type(seed) is int and 0 <= seed < 1 << 32,
             "canonical report")
        result = replay(report, checks, trial.tables(seed))
        sys.stdout.buffer.write(wire(result)+b"\n")
        return
    need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64")
    need(0 <= opts.seed < 1 << 32, "seed")
    compiler = loop.fixed(opts.compiler.resolve(strict=True), loop.COMPILER, 2 << 20)
    paths = base.tool_names(opts)
    groups = {(r["plan"], r["width"]): r for r in checks["groups"]}
    data = trial.tables(opts.seed)
    report = metadata(checks, data, opts.seed)
    with TemporaryDirectory(prefix="hia-four-row-") as cwd:
        work = Path(cwd)
        wide, report["wide"] = generate(compiler, paths, work, groups)
        if opts.static_only:
            sys.stdout.buffer.write(wire(report)+b"\n")
            return
        flags = [set(line.split(":", 1)[1].split()) for line in
                 Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("flags")]
        need(flags and all({"avx2", "avx512f"} <= f for f in flags), "AVX2 and AVX-512F required")
        narrow, proof = packed.generate(compiler, work, trial.EMITTER)
        need(proof["ordered_records_sha256"] == packed.CORPUS, "packed comparator")
        built, report["compilation"] = trial.build(paths, work, checks["groups"])
        with ExitStack() as stack:
            libs = {k: stack.enter_context(base.loaded(v[0]))[0] for k, v in built.items()}
            args = (data["train"], built, libs, narrow, wide)
            report["train"] = measure("train", opts.seed, data["train"], *args)
            report["policy"] = fit(report["train"])
            frozen = wire(report["policy"])
            report["holdout"] = measure("holdout", opts.seed, data["holdout"], *args)
            need(wire(report["policy"]) == frozen, "policy drift")
    report["metrics"] = metrics(report, data)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
