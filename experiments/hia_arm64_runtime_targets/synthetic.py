# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Only synthesize and execute this file's fixed integer folds, never a corpus object."""
import json
from pathlib import Path
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from emit import IMAGE, HOST, check, call, digest, need, TARGETS
from review import setup


def program(arity, override=None):
    name = f"fold{arity}"
    params = ",".join(f"a{i}:u32" for i in range(arity))
    if override:
        params = params.replace(f"a{arity-1}:u32", f"a{arity-1}:"+override)
    lines = [f"hia-asm.v1 hepta.hia.program.v8 {name}", f"exports({name})",
             f"fn {name}({params}) -> (u32) effects() entry(entry)", f"block entry({params})",
             '  k:u32 = const() {"value":33}']
    last = "a0"
    for i in range(1, arity):
        lines.append(f"  t{i}:u32 = int.mul.wrap({last},k)")
        arg = f"a{i}"
        if override and i == arity-1:
            lines.append('  v:u32 = int.cast('+arg+') {"mode":"wrap"}')
            arg = "v"
        lines.append(f"  z{i}:u32 = int.add.wrap(t{i},{arg})")
        last = f"z{i}"
    lines.extend([f"  ret({last})", "end", ""])
    return "\n".join(lines).encode()


def run(work, args, src=b""):
    return subprocess.check_output(args, input=src, timeout=35, cwd=work)


def compile_c(work, target, source, out):
    run(work, ["clang-21", "--target="+target, "-ffreestanding", "-O2", "-fno-optimize-sibling-calls",
               "-c", "-x", "c", "-", "-o", out], source.encode())


def section(data, k):
    from model_win import u32, u64
    from link_check import string
    if k < 2:
        count, names = unpack_from("<HH", data, 60)
        table = u64(data, 40)
        strings = u64(data, table+64*names+24)
        for i in range(count):
            at = table+i*64
            if string(data, strings+u32(data, at)) == ".text":
                start, span = unpack_from("<QQ", data, at+24)
                return data[start:start+span]
    elif k < 4:
        offset = 32
        for _ in range(u32(data, 16)):
            if u32(data, offset) == 0x19:
                for i in range(u32(data, offset+64)):
                    at = offset+72+i*80
                    if string(data, at) == "__text":
                        n, pos = unpack_from("<QI", data, at+40)
                        return data[pos:pos+n]
            offset += u32(data, offset+4)
    else:
        at = u32(data, 60)
        base = at+24+unpack_from("<H", data, at+20)[0]
        for i in range(unpack_from("<H", data, at+6)[0]):
            pos = base+40*i
            if string(data, pos) == ".text":
                start, span = u32(data, pos+20), u32(data, pos+8)
                return data[start:start+span]
    raise ValueError("linked .text")


def linked(work, k, n, raw, expected):
    from model_win import u32
    target = TARGETS[k] if k != 1 else "aarch64-linux-android24"
    sig = ",".join("unsigned" for _ in range(n))
    values = ",".join(f"x[{i}]" for i in range(n))
    caller = (f"extern unsigned fold{n}({sig});\n"
              f"unsigned test(const unsigned *x) {{ return fold{n}({values}); }}\n")
    compile_c(work, target, caller, "caller.obj")
    (work/"fold.obj").write_bytes(raw)
    if k < 2:
        cmd = ["ld.lld-21", "-m", "aarch64elf", "-shared", "--no-undefined", "-Bsymbolic",
               "-z", "max-page-size=16384", "-o", "pair"]
    elif k < 4:
        os, version = ("macos", "13.0") if k == 2 else ("ios", "16.0")
        cmd = ["ld64.lld-21", "-arch", "arm64", "-platform_version", os, version, version,
               "-dylib", "-o", "pair", "-install_name", "pair"]
    else:
        cmd = ["ld.lld-21", "-flavor", "link", "/machine:arm64", "/dll", "/noentry",
               "/nodefaultlib", "/opt:noref,noicf", "/timestamp:0", "/out:pair", "/export:test"]
    run(work, cmd+["caller.obj", "fold.obj"])
    pair = (work/"pair").read_bytes()
    code = section(pair, k)
    start = code.index(expected)
    need(start > 0 and start % 4 == 0 and code.count(expected) == 1, "one linked HIA body")
    calls = [i for i in range(0, start, 4) if u32(code, i) >> 26 == 37]
    need(len(calls) == 1, "one BL from the Clang caller")
    pos = calls[0]
    need(pos+4*(u32(code, pos) & 0x3ffffff) == start, "BL directly to the HIA body")
    # Clang on this host timestamps COFF. Normalize just the recorded caller
    # fingerprint, after linking the unmodified original object.
    obj = (work/"caller.obj").read_bytes()
    if k == 4:
        need(obj[:2] == b"\x64\xaa", "Clang ARM64 COFF")
        obj = obj[:4]+bytes(4)+obj[8:]
    return code, dict(target=target, caller=digest(obj), caller_time_normalized=(k == 4),
                      pair=digest(pair), text=digest(code), offset=start, call=pos)


def test(work, code, n):
    # Test code consists solely of this file's Clang caller and HIA arithmetic body.
    # Preserve all branch distances. The Linux harness and Linux exit stay outside it.
    (work/"code.bin").write_bytes(code)
    start = b"""
.text
.global _start
_start:
    bl probe
    mov x8, #93
    svc #0
.global test
test:
    .incbin "code.bin"
"""
    run(work, ["clang-21", "--target=aarch64-linux-gnu", "-c", "-x", "assembler", "-",
               "-o", "test.o"], start)
    harness = """
extern unsigned test(const unsigned *);
int probe(void) {
    unsigned x[N], seed=0xb721d419u;
    for (unsigned r=0; r<N+66; ++r) {
        unsigned expected=0;
        for (unsigned j=0; j<N; ++j) {
            seed = seed*1664525u + 1013904223u;
            x[j] = r<N ? (r==j ? 0x80000101u+j : 0)
                 : r==N ? 0u : r==N+1 ? ~0u : seed;
            expected = expected*33u + x[j];
        }
        if (test(x)!=expected) return 1;
    }
    return 0;
}
"""
    compile_c(work, "aarch64-linux-gnu", "#define N "+str(n)+"\n"+harness, "probe.o")
    run(work, ["ld.lld-21", "-m", "aarch64elf", "-static", "-e", "_start", "-o",
               "test-elf", "test.o", "probe.o"])
    need(run(work, HOST+["./test-elf"]) == b"", "unexpected output")
    return n+66


def main(exe, prior, win, mach, typed):
    check(exe, IMAGE)
    setup(prior, win, mach, typed)
    import model_runtime
    stats = []
    for n in (9, 18, 108, 128):
        src = program(n)
        objects = [call(exe, t.encode()+b"\n"+src) for t in TARGETS]
        bodies, _, _ = model_runtime.verify(objects, {f"fold{n}": n})
        results = []
        for k, obj in enumerate(objects):
            with TemporaryDirectory() as folder:
                work = Path(folder)
                code, result = linked(work, k, n, obj, bodies[k][0])
                result.update(object=digest(obj), vectors=test(work, code, n))
                results.append(result)
        stats.append(dict(source=digest(src), arity=n, results=results))
    for target in TARGETS:
        prefix = target.encode()+b"\n"
        for bad in (program(129), program(18, "u64"), b"", b"hia-asm.v1"):
            call(exe, prefix+bad, 75)
    for header in (b"", b"auto\n", b"arm64-apple-ios16.0-simulator\n",
                   b"aarch64-linux-android\r\n", b"arm64-apple-ios16.0"):
        call(exe, header+program(18), 75)
    print(json.dumps(dict(groups=stats, rejected=25, corpus_executions=0,
                          vectors=sum(r["vectors"] for s in stats for r in s["results"])),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
