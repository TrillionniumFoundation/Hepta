# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check the five fixed v2 paths and explicit portable alternatives. Do not load any object."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import platform
from struct import unpack_from
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from proof import machine, need, relation, z

MATRIX = "b1a4f6fad62b1fc290845f86de3e40c2c22d986cf0544370ca6b5eacda3ee077"
X = "0509d9849004970579408c8db52c07ac2cabf01924055b1827ee94ee96213d60"
A = "7a696b52fc78a7f51c7f86280ebc16e1e56f8d92d623a5b253f2fabeb682d6a3"
KEYS = ("root", "added", "after", "before", "after")
SOURCES = {
    "root":   "af4a69fba864ef49a514d00e214a35a37dab77795e0a019f4096a19caa4bd185",
    "added":  "2ae41fa70aad7b3c1f154d715ace290cdc46fa5bc29d68d9d6a9e0e6fc2d643b",
    "after":  "6952b0dc79d6da601ac18677249bc8bb6e07cd9d16e30b7f56280854c62858c3",
    "before": "781a11491b2bcb233d84fc8e6c387ac80b7b9663a2d210ddaeda680459ea1cc0",
}
TARGETS = ("x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu", "aarch64-linux-android",
           "arm64-apple-macos13", "arm64-apple-ios16.0", "x86_64-pc-windows-msvc")


def digest(raw):
    return sha256(raw).hexdigest()


def pin(path, stamp):
    data = path.read_bytes()
    need(digest(data) == stamp, ("digest", path))
    return data


def invoke(command, data, code):
    p = subprocess.run(command, input=data, capture_output=True, timeout=30,
                       env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
    need(p.returncode == code and not p.stderr and bool(p.stdout) == (code == 0),
         (data[:80], p.returncode, p.stderr[:80]))
    return p.stdout


def cases(key):
    if key == "root":
        endpoints = (0, 1, 2, 254, 255, 256, 257, 2**31-1, 2**31, 2**31+1, 2**32-2, 2**32-1)
        for x in endpoints:
            for y in endpoints:
                yield [x, y], [x, y], 1 if x < y else 4
    else:
        for x in (*range(256), 256, 257, 511, 1024, 2**31, 2**32-1):
            yield [x % 256], [x], (x + (-1 if key == "added" else 51)) % 256


def vm(source, port, old, new, key):
    from hepta.hia_program_runtime import execute_program
    pairs = []
    for small, full, expected in cases(key):
        for prog, fn, args in [(source, old, small), (port, new, full)]:
            result = execute_program(prog, fn["name"], args, max_steps=64)
            need(result["status"] == "returned" and result["result"] == expected,
                 (fn["name"], args, expected))
        pairs.append([small, full, expected])
    return {"pairs": len(pairs), "vectors": digest(json.dumps(pairs, separators=(",", ":")).encode())}


def controls(key, source, old, adapted, name):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import HIAProgramRejected
    from hepta.hia_program_runtime import execute_program
    if key == "root":
        vector = [256, 1]
        mutant = adapted.replace(b"compare.lt(draw,threshold)", b"compare.lt(threshold,draw)")
        expected = 4
    else:
        try:
            execute_program(source, old["name"], [256], max_steps=64)
        except HIAProgramRejected as error:
            need("E_HIA_INPUT" in str(error), "unexpected failure for 256")
        else:
            raise ValueError("original silently accepted 256")
        if key == "added":
            vector = [1]
            mutant = adapted.replace(b"ret(added)", b"ret(subtracted)")
        else:
            vector = [205]
            mutant = adapted.replace(b"ret(result)", b"ret(wide_result)")
        expected = 0
    wrong = assemble_program(mutant)
    wrong_fn, = wrong.as_dict()["functions"]
    result = execute_program(wrong, name, vector, max_steps=64)
    need(result["status"] == "returned" and result["result"] != expected, "ineffective control")
    try:
        relation(key, old, wrong_fn)
    except ValueError as error:
        need(str(error) == "symbolic mismatch", "mutant was not checked semantically")
    else:
        raise ValueError("accepted incorrect alternative")
    return dict(vector=vector, expected=expected, mutant_output=result["result"])


def altered_text(text, fn, args, values, returned, abi):
    # Change the first immediate, leaving instruction encodings well-formed.
    raw = bytearray(text)
    if abi == "arm64":
        offset = next(i for i in range(0, len(raw), 4)
                      if unpack_from("<I", raw, i)[0] & 0xffe0001f == 0x52800009)
        raw[offset] ^= 0x20
    else:
        offset = raw.index(0xb8) + 1
        raw[offset] ^= 1
    try:
        machine(bytes(raw), fn, args, values, returned, abi)
    except ValueError as error:
        need(str(error) == "symbolic mismatch", "mutant failed outside mathematical comparison")
        return offset
    raise ValueError("accepted altered code")


def exercise(root, matrix, x, a):
    need(platform.system() == "Linux" and platform.machine() == "x86_64", "host")
    need(z.get_version_string() == "4.15.4", "z3-solver 4.15.4")
    pin(x, X)
    pin(a, A)
    inputs = [json.loads(line) for line in pin(matrix, MATRIX).splitlines()]
    rows = [r for r in inputs if r["group"] == "v2" and not r["accepted"]]
    need(len(rows) == 5 and len(inputs) == 113, "fixed inventory")
    # Reuse the pre-existing independent symbol and object envelope checks.
    exp = root / "experiments"
    sys.path[:0] = [str(exp / e) for e in
                    ("hia_win64_source", "hia_win64_coff", "hia_portable_flow")] + [str(root)]
    from check import bind
    from objects import expected
    from hepta.hia_agent_assembly import assemble_program

    commands = ([x], ["qemu-aarch64", a])
    for cmd in commands:
        profile = json.loads(invoke(cmd, b"targets\n", 0))["profiles"]
        need(set(profile["flow"]) == set(TARGETS), "inventory")
    records = []
    for r, key in zip(rows, KEYS, strict=True):
        raw = pin(root/r["path"], r["source"])
        source = assemble_program(raw)
        old, = source.as_dict()["functions"]
        version = key + ".hepta.inc"
        adapted = pin(HERE/version, SOURCES[key])
        port = assemble_program(adapted)
        fn, = port.as_dict()["functions"]
        name = fn["name"]
        need(old["name"] != name and old["returns"] == ["u8"] and fn["returns"] == ["u32"]
             and all(p["type"] == "u32" for p in fn["params"])
             and port.as_dict()["exports"] == [name], "explicit ABI")
        need([p["type"] for p in old["params"]] == (["u32", "u32"] if key == "root" else ["u8"]),
             "original ABI")
        args, values, returned, comparisons = relation(key, old, fn)
        checks = vm(source, port, old, fn, key)
        control = controls(key, source, old, adapted, name)
        exported = raw
        if "exports" not in source.as_dict():
            first, rest = raw.split(b"\n", 1)
            exported = first + b"\nexports(" + old["name"].encode() + b")\n" + rest
        no_export = adapted.replace(b"exports(" + name.encode() + b")\n", b"")
        need(no_export != adapted, "negative fixture")

        def compare(target):
            prefix = ("flow " + target + "\n").encode()
            controls = sorted({raw, exported, no_export})
            for data in controls:
                for cmd in commands:
                    invoke(cmd, prefix + data, 2)
            left, right = (invoke(cmd, prefix + adapted, 0) for cmd in commands)
            need(left == right, "host disagreement")
            return left, len(controls)

        artifacts = {}
        negatives = 0
        with ThreadPoolExecutor(max_workers=3) as pool:
            for target, (obj, count) in zip(TARGETS, pool.map(compare, TARGETS), strict=True):
                negatives += count
                if "windows" in target:
                    n, at = unpack_from("<II", obj, 36)
                    text = obj[at:at+n]
                    need(expected(name, text) == obj, "Win64 symbol, unwind, relocations")
                    abi = "win64"
                else:
                    text = bind(obj, target, name)
                    abi = "sysv" if target.startswith("x86_64") else "arm64"
                fields = machine(text, fn, args, values, returned, abi)
                altered = altered_text(text, fn, args, values, returned, abi)
                artifacts[target] = dict(bytes=len(obj), sha256=digest(obj), text=digest(text),
                                         rejected_mutation_offset=altered,
                                         text_bytes=len(text), abi=abi, checked_values=fields)
        records.append(dict(path=r["path"], source=r["source"], origin=old["name"],
                            original_core=source.sha256, alternative=version, symbol=name,
                            portable_core=port.sha256, alternative_sha256=SOURCES[key],
                            symbolic_values=comparisons, negative_pairs=negatives, control=control,
                            objects=artifacts, **checks))
    return dict(paths=len(records), distinct_sources=len({r["source"] for r in rows}),
                targets=list(TARGETS), success_pairs=6*len(rows),
                negative_pairs=sum(r["negative_pairs"] for r in records),
                vector_pairs=sum(r["pairs"] for r in records),
                x86_host=X, arm_host=A, matrix=MATRIX, proofs="unsat", entries=records)


if __name__ == "__main__":
    result = exercise(*(Path(arg).resolve(strict=True) for arg in sys.argv[1:]))
    print(json.dumps(result, indent=2, sort_keys=True))
