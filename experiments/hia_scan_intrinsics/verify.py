# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check the paired scan corpus independently and inspect generated loop widths."""
from ctypes import (CDLL, addressof, c_int, c_size_t, c_uint, c_uint32, c_uint64, c_void_p,
                    create_string_buffer)
from hashlib import sha256
import json
from pathlib import Path
import random
import re
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FIXED = [f"{language}{n}" for language in ("cpp", "rust") for n in (1, 2, 4)]
ALL = FIXED + ["rust_auto1", "rust_auto2", "rust_auto4"]
CONTINUATIONS = bytes(range(128, 192))


def require(value, label):
    if not value:
        raise ValueError(label)


def digest(blob):
    return sha256(blob).hexdigest()


def manifest(folder, listing):
    files = {}
    for line in listing.read_text().splitlines():
        sha, name = line.split()
        require(Path(name).name == name and name not in files, "file name")
        path = folder / name
        require(not path.is_symlink() and digest(path.read_bytes()) == sha, name)
        files[name] = sha
    return files


def corpus():
    # Preserve the generator order and RNG state in hia_agent_scan/checked.json.
    rng = random.Random(65535)
    yield "pairs", [i.to_bytes(2, "big") for i in range(65536)]
    for width in (8, 16, 32, 64):
        yield f"lane_{width}", [
            bytes([10]) * j + bytes([i]) + bytes([128]) * (width - 1 - j)
            for j in range(width) for i in range(256)]
    yield "short", [rng.randbytes(n) for n in range(257)]
    for center in (65535, 131070, 1048576):
        docs = []
        for size in range(center - 1, center + 2):
            docs.extend(bytes([byte]) * size for byte in (10, 128, 255))
            docs.append(rng.randbytes(size))
        yield f"boundary_{center}", docs


def oracle(doc):
    # Delete continuation bytes. The survivors may include malformed UTF-8.
    return doc.count(b"\n"), len(doc.translate(None, CONTINUATIONS))


def check_corpus(reference, batch, functions):
    cases = 0
    checked = []
    for label, docs in corpus():
        joined = b"".join(docs)
        lengths = struct.pack(f"<{len(docs)}I", *map(len, docs))
        expected = b"".join(struct.pack("<QQ", *oracle(doc)) for doc in docs)
        details = dict(docs=len(docs), bytes=len(joined), input=digest(joined),
                       shape=digest(lengths), oracle=digest(expected))
        require(details == reference["tests"][label], label + " differs from reference")
        buf = create_string_buffer(joined, len(joined))
        sizes = (c_uint32 * len(docs)).from_buffer_copy(lengths)
        for name, fn in functions.items():
            output = (c_uint64 * (2 * len(docs))).from_buffer_copy(b"\xff" * len(expected))
            status = batch(fn, None, buf, sizes, len(docs), output, 1)
            require(status == 0 and bytes(output) == expected, name + "/" + label)
        checked.append(label)
        cases += len(docs)
    require(set(checked) == set(reference["tests"]) and cases == reference["cases_per_impl"], "coverage")
    return dict(cases_per_impl=cases, checked_groups=checked)


def extra(functions):
    # The original three status inputs are rejected or completed before any load.
    for name, fn in functions.items():
        require(fn(None, 0) == 0 and fn(None, 1) == 2 << 32 and fn(None, 65536) == 1 << 32,
                name + " status")
    # Cover all alignments and tail lengths independently on live storage.
    raw = bytes((10, 0, 127, 128, 191, 192, 255, 10, 196, 158, 129)) * 64
    storage = create_string_buffer(raw, len(raw))
    address = addressof(storage)
    cases = 0
    for blocks in (0, 1, 2, 3, 4, 5, 7, 8):
        for tail in range(64):
            size = blocks * 64 + tail
            for offset in range(64):
                lf, starts = oracle(raw[offset:offset + size])
                expected = lf | (starts << 16)
                for name, fn in functions.items():
                    require(fn(address + offset, size) == expected, name + " tail")
                cases += 1
    return dict(pointer_status_per_impl=3, alignment_tail_cases_per_impl=cases)


def inspect(path):
    text = subprocess.check_output(["objdump", "-M", "intel", "-d", "--no-show-raw-insn",
                                    "--disassemble=both", str(path)], text=True)
    ins = [(int(pc, 16), op, args) for pc, op, args in
           re.findall(r"(?m)^\s*([0-9a-f]+):[ \t]+(\w+)[ \t]*(.*)$", text)]
    require(any(op == "vmovdqu8" and "{z}" in args for _, op, args in ins), "masked tail")
    # Inspect conditional backward branches only. Count full vector memory
    # loads in the largest such loop and check two POPCNTs per vector.
    widths = []
    for end, op, args in ins:
        if not op.startswith("j") or op == "jmp":
            continue
        start = int(args.split()[0], 16)
        if start >= end:
            continue
        body = [(key, arg) for pc, key, arg in ins if start <= pc < end]
        loads = sum(key.startswith("vmov") and "ZMMWORD PTR [" in arg for key, arg in body)
        if loads and sum(key == "popcnt" for key, _ in body) == 2 * loads:
            widths.append(loads)
    require(widths, "no full loop found " + path.name)
    if path.stem in FIXED:
        require(max(widths) == int(path.stem[-1]), "compiler changed width " + path.name)
    return max(widths)


def main(pair, lib):
    require(sys.byteorder == "little" and struct.calcsize("P") == 8, "Linux x86-64 required")
    inputs = manifest(pair, HERE / "inputs.sha256")
    reference = json.loads((pair / "checked.json").read_bytes())
    binaries = manifest(lib, lib / "libraries.sha256")
    require(set(binaries) == {name + ".so" for name in ALL + ["batch"]}, "unexpected build")
    widths = {name: inspect(lib / (name + ".so")) for name in ALL}
    batch = CDLL(str(lib / "batch.so")).batch
    batch.argtypes = [c_void_p] * 4 + [c_size_t, c_void_p, c_uint]
    batch.restype = c_int
    functions = {}
    for name in ALL:
        fn = CDLL(str(lib / (name + ".so"))).both
        fn.argtypes = [c_void_p, c_uint64]
        fn.restype = c_uint64
        functions[name] = fn
    report = dict(schema="hia.scan.intrinsics.v1", inputs=inputs, binaries=binaries,
                  explicit_width=FIXED, native_unroll=ALL[len(FIXED):], max_loop_loads=widths,
                  **check_corpus(reference, batch, functions), **extra(functions))
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
