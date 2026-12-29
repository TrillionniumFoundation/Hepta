# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Pair 28 A64 workspace guard exits with the retained sparse caller.

This reuses the historical observer's register-level statement list.
The HIA compiler assembles the caller and every selected program.
"""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import struct
import tempfile
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
CHECKER = "72eaa0990ff15a5abdb086116f1c7230f69fcec3b5861543e76a36298f348258"
ORIGINAL = "ed5306323d1cca630b65e0eee8aef76eb0eb1e14d2dd85c5ca822da76c279dd6"
OBSERVER = "a978d41742954303d82b327bf9cee8b49a3866b858362ca08e23b5c34c87de43"
ARENA = "60b1e03efa698407a50639868f305ceeb463679b01ce04c7cfc81e4b6ba54b31"
EXTENDED = "61be0f5f2f9980f5c1d7b7618edd7eb889d6678dcc6db6f841834a41b37b77aa"
SPARSE = "5a92c1582d6e648ff8a959d803c661a961be65a14fd81bc744e8e8d6b25a058f"
SPARSE_ENTRY = "dfa5d10ddce098e24370f99974353dc661faecd443053a86e359a0c1cee99d5b"
BUILD_TRACE = "4ff5fb2ca7f47683a4794a6d280608be51ae3c84884383ef7a78e717bf7b4f99"
CALL_TRACE = "6aaf60414660603eaf22b3f34abfc4d78be44dd1926c61ce79e2c466aa311e2d"
TAGS = ("label", "jump", "call", "skip", "movz", "movk", "add_i", "sub_i", "add", "sub", "and", "mul",
        "cmp", "cmp_i", "ldr", "str", "ldr_w", "ldrb", "strb", "blr", "svc", "ret", "brk")


def helper(tmp, source, pin):
    # The two helper files are fixed by byte digest before loading.
    raw = source.read_bytes()
    if source.is_symlink() or hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError("helper identity")
    path = tmp / source.name
    with path.open("xb") as stream:
        stream.write(raw)
    return SimpleNamespace(**runpy.run_path(str(path)))


def caller(c, original, program, sparse):
    # Recreate the tail of cold.assembly from the pinned observer statements.
    # Functions f0 through f41, including the instruction encoder, are unchanged.
    ops = program(sparse)
    labels = [d for key, d, _, _ in ops if key == "label"]
    c.need(len(labels) == len(set(labels)) < 6200, "labels")
    rows = []
    for key, d, a, b in ops:
        if key in ("label", "jump", "call"):
            d = labels.index(d)
        fields = (TAGS.index(key), d, a, b)
        c.need(all(type(n) is int and 0 <= n < 65536 for n in fields), "operand")
        rows.append((fields[0] << 48) + (d << 32) + (a << 16) + b)
    prefix, _ = original.decode("ascii").split("\nfn f42(")
    if sparse:
        prefix = prefix.replace(" native64_cold\n", " native64_sparse\n", 1)
    lines = [prefix]
    chunks = [rows[k:k+48] for k in range(0, len(rows), 48)]
    for i in range(-1, len(chunks)):
        lines.extend([f"fn f{43+i}(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)",
                      "block b0(v0:mutbuf,v1:mutbuf)"])
        constants = {}
        number = 2

        def constant(value):
            nonlocal number
            if value not in constants:
                constants[value] = number
                lines.append(f'  v{number}:u64 = const() {{"value":{value}}}')
                number += 1
            return constants[value]

        if i < 0:
            for n in range(len(chunks)):
                lines.append(f'  v{number}:u64 = call(v0,v1) {{"function":"f{43+n}"}}')
                number += 1
        else:
            for value in chunks[i]:
                arg = constant(value)
                lines.append(f'  v{number}:u64 = call(v0,v1,v{arg}) {{"function":"f41"}}')
                number += 1
        lines.extend([f"  ret(v{constant(0)})", "end"])
    result = ("\n".join(lines) + "\n").encode("ascii")
    c.need(c.digest(result) == (SPARSE if sparse else ORIGINAL), "caller HIA source")
    return result


def pair(c, tmp, root, reverse, guest):
    sources, frames, _, standard, probes, _ = c.fixtures(root)
    extended = json.loads(c.read(root, "experiments/hia_a64_cold/extended.json", EXTENDED))
    arena = json.loads(c.read(root, "experiments/hia_a64_arena/results.json", ARENA))
    records = arena["records"]
    traps = [g for g in probes if g["status"] == 86]
    c.need({g["key"] for g in traps} == records.keys() and len(traps) == 28 and len(records) == 7,
           "original trap set")
    c.need((arena["room"], arena["sector"]) == (256 << 20, 65536), "workspace")
    old = c.read(root, "experiments/hia_a64_cold/cold.hepta", ORIGINAL)
    obs = helper(tmp, root / "experiments/hia_a64_cold/observer.py", OBSERVER)
    c.need(caller(c, old, obs.program, False) == old, "original caller regeneration")
    variant = caller(c, old, obs.program, True)
    native = c.private_image(tmp, "reverse", c.read(reverse, "x64/reverse", c.COMPILER), c.COMPILER)
    c3 = c.read(reverse, "arm/c3", c.C3)
    compiler = c.private_image(tmp, "c3", c3, c.C3)
    text = c3[8192:8192+272408]
    generated, ordinary = {}, {}
    trace = hashlib.sha256()

    # Build the sparse compiler independently through x64 and A64.
    group = extended[0]
    requests = [struct.pack("<8s4Q", b"HIA64CF1", mode, 0, 0, len(variant)) + variant
                for _, mode in c.MODES]
    observed = c.emulate(guest, compiler, text, group, requests)
    for row, data, (_, output, _) in zip(group["rows"], requests, observed):
        c.need(output == c.process([native], data, 0, tmp), "compiler agreement")
        c.product(trace, row, output)
        generated[row["name"]] = output
    c.check_layout("sparse", generated)
    compiler = c.private_image(tmp, "sparse", generated["sparse"], group["rows"][-1]["output_sha256"])
    text = generated["sparse.text"]

    # The same HIA inputs must have identical first three products.
    # The new caller occupies the head of the new executable.
    for group in extended[1:3]:
        rows = group["rows"]
        keys = [r["name"].removeprefix("large-") for r in rows]
        requests = [frames[k] for k in keys]
        observed = c.emulate(guest, compiler, text, group, requests)
        for key, row, data, (_, output, _) in zip(keys, rows, requests, observed):
            c.product(trace, row, output)
            generated[row["name"]] = output
            original = c.process([native], data, 0, tmp)
            c.need(c.digest(original) == standard[key]["output_sha256"], key)
            ordinary[key] = original
            if key in records:
                c.need(original != output and original[8192:] == output[8192:]
                       and c.digest(output[240:240+3064]) == SPARSE_ENTRY, "changed caller only")
            else:
                c.need(original == output, key + " unchanged intermediate")
    c.need(trace.hexdigest() == BUILD_TRACE, "build trace")
    small, large = {}, {}
    for name in records:
        alt = "large-" + name
        c.check_layout(name, ordinary)
        c.check_layout(alt, generated)
        small[name] = c.private_image(tmp, name, ordinary[name], standard[name]["output_sha256"])
        pin = next(r["output_sha256"] for g in extended[1:3] for r in g["rows"] if r["name"] == alt)
        large[name] = c.private_image(tmp, alt, generated[alt], pin)

    # Re-observe the exact 28 status-86 cases, without accepting truncated
    # successful returns as equivalent to the original controlled exits.
    for group in traps:
        name = group["key"]
        idx = int(group["rows"][0]["name"][-1])
        c.need(c.emulate(guest, small[name], ordinary[name+".text"], group,
                         [c.PAYLOADS[idx]]) == [(None, b"", None)], "original guard")
    calls = hashlib.sha256()
    coverage = {}
    total = 0
    for group in extended[3:10]:
        key = group["key"]
        name = key.removeprefix("large-")
        table = records[name]
        requests = []
        for index, (meta, payload) in enumerate(zip(table, c.PAYLOADS)):
            pages = meta["sectors"]
            c.need(meta["input_sha256"] == c.digest(payload) and meta["label"] == f"probe{index}"
                   and 1 <= len(pages) <= 14 and pages == sorted(set(pages))
                   and 0 <= pages[0] <= pages[-1] < 4096, "fixed payload and sectors")
            requests.append(struct.pack("<2I", len(payload), len(pages)) +
                            b"".join(struct.pack("<I", v) for v in pages) + payload)
        observed = c.emulate(guest, large[name], generated[key+".text"], group, requests)
        c.need(len(table) == len(observed) == 4, name)
        statuses = []
        for row, meta, (size, data, _) in zip(group["rows"], table, observed):
            value, = struct.unpack_from("<Q", data)
            output, workspace = data[8:8+value], data[8+value:]
            c.need(value == meta["value"] <= 64 and len(output) == value and
                   c.digest(output) == meta["output_sha256"] and
                   len(workspace) == meta["observed_workspace_bytes"] == 65536*len(meta["sectors"])
                   and c.digest(workspace) == meta["workspace_sha256"] and
                   c.digest(data) == meta["response_sha256"], "output and enabled pages")
            calls.update(f"{key} {row['name']} {row['input_sha256']} {size} {c.digest(data)}\n".encode())
            statuses.append(value)
            total += len(workspace)
        coverage[name] = statuses
    c.need(total == 4980736 and calls.hexdigest() == CALL_TRACE, "workspace readback")
    return dict(schema="hia.reverse_sparse.v1", qemu_linux_user="10.2.1", physical_device=False,
                original_guards=len(traps), sparse_returns=28, enabled_bytes_read_back=total,
                matched_texts=len(coverage), returned_u32=coverage, x64_builds=32, aarch64_builds=32,
                sparse_source_sha256=c.digest(variant), sparse_compiler_sha256=c.digest(generated["sparse"]),
                build_trace_sha256=trace.hexdigest(), entry_trace_sha256=calls.hexdigest(),
                followed_actions=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", required=True, type=Path)
    parser.add_argument("--reverse", required=True, type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="hia-sparse-") as folder:
        tmp = Path(folder).resolve()
        c = helper(tmp, HERE / "reverse_corpus.py", CHECKER)
        c.need((c.platform.system(), c.platform.machine()) == ("Linux", "x86_64"), "Linux x86-64")
        qemu = shutil.which("qemu-aarch64", path="/usr/bin:/bin") or shutil.which(
            "qemu-aarch64-static", path="/usr/bin:/bin")
        c.need(qemu and c.process([qemu, "--version"], b"", 0, tmp).startswith(
            b"qemu-aarch64 version 10.2.1"), "QEMU AArch64 10.2.1")
        record = pair(c, tmp, args.hepta.resolve(strict=True), args.reverse.resolve(strict=True), qemu)
    print(json.dumps(record, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
