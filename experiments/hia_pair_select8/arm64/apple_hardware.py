"""Relink the pinned HIA selector objects on macOS arm64 and run on hardware."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import platform
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WRITER = "hepta/hia_machine_aarch64_macho.py"
PINS = {
    "matrix.json": "9a427cc62265a8d61f26ce1d3b238bc786f056e9b522ce54efe4c7684b8843cc",
    "native12.json": "6eb3727e29041524390cdf63ccbf8c98243b2671d9e178202e246f274e38436b",
    "reference.json": "237cc4c2539bfe7b6fef859e0ca2bffbaa466dce91856190cfed2ea1ba0bec79",
    WRITER: "1bb62a114f63f63f8d88701df5119bc0751e43eb371095b5d5ac5447f5690fe5",
}
OPS = ("eq", "ne", "lt", "le", "gt", "ge")
TARGET = "arm64-apple-macos13"
C = r"""
#include <stdint.h>
#include <stdio.h>
#include <sys/sysctl.h>
#include <errno.h>
#if !defined(__APPLE__) || !defined(__aarch64__) || defined(__arm64e__)
#error requires ordinary Apple arm64
#endif
extern uint32_t calculate(uint32_t, uint32_t);
int main(void) {
    int trans = 0;
    size_t n = sizeof trans;
    if (sysctlbyname("sysctl.proc_translated", &trans, &n, NULL, 0) != 0) {
        if (errno != ENOENT) return 16;
    } else if (n != sizeof trans || trans) return 17;
    uint32_t pair[2];
    for (;;) {
        size_t got = fread(pair, 1, sizeof pair, stdin);
        if (!got) return feof(stdin) && !ferror(stdin) && !fflush(stdout) ? 0 : 18;
        if (got != sizeof pair) return 19;
        uint32_t value = calculate(pair[0], pair[1]);
        if (fwrite(&value, sizeof value, 1, stdout) != 1) return 20;
    }
}
"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(ok):
    if not ok:
        raise ValueError("macOS hardware replay invariant failed")


def linked(raw, expected):
    # Only inspect binaries freshly linked below by the system linker.
    u = lambda fmt, offset: struct.unpack_from("<" + fmt, raw, offset)
    magic, cpu, sub, kind, count, size, _, _ = u("8I", 0)
    check((magic, cpu, sub, kind) == (0xfeedfacf, 0x0100000c, 0, 2))
    pos, sections, tables, builds = 32, [], [], []
    check(0 < count <= 256 and 32 + size <= len(raw))
    for _ in range(count):
        cmd, length = u("II", pos)
        check(length >= 8 and length % 8 == 0 and pos + length <= 32 + size)
        if cmd == 0x19:
            seg, va, vs, off, fs, _, perm, n, _ = u("16s4Q4I", pos + 8)
            check(length == 72 + n * 80 and off + fs <= len(raw))
            for i in range(n):
                s, owner, addr, extent, start = u("16s16sQQI", pos + 72 + i * 80)
                check(seg == owner)
                valid = (seg.rstrip(b"\0") == b"__TEXT" and s.rstrip(b"\0") == b"__text"
                         and perm == 5 and va <= addr <= addr + extent <= va + vs
                         and off <= start <= start + extent <= off + fs and addr - va == start - off)
                sections.append((valid, addr, extent, start))
        elif cmd == 2:
            check(length == 24)
            tables.append(u("4I", pos + 8))
        elif cmd == 0x32:
            builds.append(u("II", pos + 8))
        pos += length
    check(pos == 32 + size and len(tables) == 1 and builds == [(1, 13 << 16)])
    base, n, names, capacity = tables[0]
    check(base + 16 * n <= names and names + capacity <= len(raw))
    hits = []
    for i in range(n):
        name, typ, idx, _, value = u("IBBHQ", base + 16 * i)
        check(name < capacity)
        if raw[names + name:raw.index(b"\0", names + name, names + capacity)] != b"_calculate":
            continue
        check(typ == 0xf and 1 <= idx <= len(sections))
        valid, addr, size, start = sections[idx - 1]
        check(valid and value % 4 == 0 and addr <= value <= addr + size - len(expected))
        at = start + value - addr
        check(raw[at:at + len(expected)] == expected)
        hits.append(at)
    check(len(hits) == 1)
    return hits[0]


def vectors():
    edges = [0, 1, 2, 127, 128, 255, 256, 65535, 65536, 0x7ffffffe,
             0x7fffffff, 0x80000000, 0x80000001, 0xfffffffe, 0xffffffff, 0x55555555]
    pairs = [(a, b) for a in edges for b in edges]
    for i in range(65536):
        a, b = struct.unpack_from("<II", hashlib.sha256(b"HIA-A64-v1" + struct.pack("<I", i)).digest())
        pairs.append((a, a if i % 8 == 0 else b))
    return pairs


def oracle(key, pairs):
    r, flip = bytes.fromhex(key)
    def select(a, b):
        take = (a == b, a != b, a < b, a <= b, a > b, a >= b)[r]
        return a if take != bool(flip) else b
    return b"".join(struct.pack("<I", select(a, b)) for a, b in pairs)


def run(args, cwd, data=b""):
    p = subprocess.run(args, cwd=cwd, input=data, capture_output=True, timeout=25)
    if p.returncode:
        raise RuntimeError((p.returncode, p.stderr.decode(errors="replace")[:500]))
    return p.stdout


def main():
    check(platform.system() == "Darwin" and platform.machine() == "arm64")
    pinned = {k: ((ROOT if k == WRITER else HERE) / k).read_bytes() for k in PINS}
    check({k: sha(v) for k, v in pinned.items()} == PINS)
    # This module consists of the stdlib writer only. Load the exact checked bytes.
    mod = {}
    exec(compile(pinned[WRITER], WRITER, "exec"), mod)
    matrix, native, refs = (json.loads(pinned[k]) for k in ("matrix.json", "native12.json", "reference.json"))
    check(matrix["status"] == native["status"] == "PASS" and native["prior_matrix_sha256"] == PINS["matrix.json"])
    keys = [bytes([i, j]).hex() for i in range(6) for j in range(2)]
    check(sorted(matrix["subjects"]) == sorted(native["subjects"]) == keys)
    pairs = vectors()
    inputs = b"".join(struct.pack("<II", a, b) for a, b in pairs)
    outputs = {k: oracle(k, pairs) for k in keys}
    rows, texts, changed, cross, equivalent = {}, {}, 0, 0, 0
    for key in keys:
        r, flip = bytes.fromhex(key)
        item, prior = matrix["subjects"][key], native["subjects"][key]
        check(item["x64"]["core_sha256"] == prior["core_sha256"]
              and item["x64"]["source_sha256"] == prior["assembly_sha256"]
              and item["x64"]["relation"] == OPS[r] and item["x64"]["reverse"] is bool(flip))
        check(prior["text"] == item["a64_text"] == refs[OPS[r] + ":" + str(flip)])
        texts[key] = bytes.fromhex(prior["text"])
    check(len(set(texts.values())) == 12 and {len(v) for v in texts.values()} == {12})
    with TemporaryDirectory(prefix="hia-apple-") as tmp:
        work = Path(tmp)
        cmd = ["/usr/bin/xcrun", "--sdk", "macosx"]
        compiler = run(cmd + ["clang", "--version"], work).decode().splitlines()[0]
        sdk = run(cmd + ["--show-sdk-version"], work).decode().strip()
        (work / "runner.c").write_bytes(C.encode())
        flags = ["-arch", "arm64", "-mmacosx-version-min=13.0", "-std=c11", "-O2", "-Wall", "-Werror"]
        run(cmd + ["clang"] + flags + ["-c", "runner.c", "-o", "runner.o"], work)
        for key in keys:
            body = texts[key]
            symbol = {"name": "calculate", "offset": 0, "size": 12, "global": True}
            obj = mod["write_macho_object"](body, [symbol], [], platform="macos")
            expected = native["subjects"][key]["objects"][TARGET]
            check(sha(obj) == expected == matrix["subjects"][key]["arm_targets"][TARGET]["object"])
            image = work / ("leaf_" + key)
            (work / "leaf.o").write_bytes(obj)
            run(cmd + ["clang"] + flags[:3] + ["runner.o", "leaf.o", "-o", image.name], work)
            raw = image.read_bytes()
            at = linked(raw, body)
            for other in keys:
                if other == key:
                    continue
                try:
                    linked(raw, texts[other])
                except ValueError:
                    cross += 1
                else:
                    raise ValueError("accepted a different instruction sequence")
            for bit in range(96):
                copy = bytearray(raw)
                copy[at + bit // 8] ^= 1 << (bit % 8)
                try:
                    linked(bytes(copy), body)
                except ValueError:
                    changed += 1
                else:
                    raise ValueError("accepted changed instruction bytes")
            # No modified image is ever written or run.
            check(image.read_bytes() == raw)
            actual = run([str(image)], work, inputs)
            check(actual == outputs[key] and image.read_bytes() == raw)
            matches = [other for other in keys if actual == outputs[other]]
            equivalent += len(matches)
            rows[key] = dict(core_sha256=native["subjects"][key]["core_sha256"],
                             object_sha256=sha(obj), text=body.hex(), file_offset=at,
                             executable_sha256=sha(raw), output_sha256=sha(actual), matches=matches)
    check((cross, changed, equivalent) == (132, 1152, 40))
    result = dict(schema="hia.experiment.apple-arm64.v1", status="PASS", platform=TARGET,
                  macos=platform.mac_ver()[0], sdk=sdk, compiler=compiler, python=platform.python_version(),
                  machine=platform.machine(), flags=flags, sources=PINS, runner_sha256=sha(C.encode()),
                  script_sha256=sha(Path(__file__).read_bytes()), input_sha256=sha(inputs),
                  pairs_per_subject=len(pairs), calls=len(pairs) * len(keys), hardware_processes=len(keys),
                  same_output_matrix_cells=equivalent, changed_instruction_refusals=changed,
                  cross_object_refusals=cross, deployment_authority=False, subjects=rows)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
