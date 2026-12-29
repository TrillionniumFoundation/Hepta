# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Replay a fixed HIA identifier pass and three ordinary named v2 applications."""
import argparse
from hashlib import sha256
from itertools import groupby
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import z3 as z


HERE = Path(__file__).resolve().parent
WIDTH = "01d252f6d49827a3966726c8200b9ea5720e87daae8e7b3564b91b04d0ea2f50"
NAMES = "ffb3aaec6ba5c779e406bda7a647d288fbdf2a64c54d0260be4998da1ec78c3a"
LOCK = "263760d62c45bbbc50e6c5119413cbbba1923f7f0f1dbd56d2f51f7179cb88d5"
ROWS = "33d0998fc190756afdd5437c8b13c268a90ae996399c6bc2a603c005ade8f3be"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def helper(name, pin):
    path = HERE / name
    need(not path.is_symlink() and digest(path.read_bytes()) == pin, name)
    return SimpleNamespace(**runpy.run_path(str(path)))


def trace(records):
    return digest("".join("".join(map(digest, fields)) + "\n" for fields in records).encode())


def overlap(compact):
    # Deliberately use identical spellings in all three namespaces.
    head, body = compact.split(b"\n", 1)
    return head + b"\n" + re.sub(rb"\b[fbv]([0-9]+)\b", rb"same\1", body)


def binned(name):
    h = 3 * 256 + ord("v")
    for char in name:
        h = 131 * h + char
    return ((h * 11400714819323198485) % 2**64) >> 52


def controls(named):
    return [
        named[:-1],
        named.replace(b"selfhost_exec", b"selfhost"),
        named.replace(b"ret(byte)", b"ret(absent)"),
        named.replace(b"entry(start)", b"entry(gone)", 1),
        named.replace(b'"function":"sample"', b'"function":"gone"'),
        named.replace(b"block refused()", b"block done()"),
        named.replace(b"byte:u8 = int.cast(gray)", b"gray:u8 = int.cast(gray)"),
        named.replace(b"sample(", b"gray(", 1),
        named.replace(b"sample", b"a" * 129),
        named.replace(b"buffer.len(pixels)", b"buffer.len(red)"),
        named.replace(b"loop(pixels,", b"absent(pixels,"),
        named[:-1] + b" " * (65537-len(named)) + b"\n",
    ]


def frames():
    rgb = [bytes.fromhex("ff0000 00ff00 0000ff 000000 ffffff"),
           bytes(i//3 for i in range(768))]
    sizes = [1, 2, 3, 17, 255, 256, 257, 509, 1024, 4095, 4096]
    rgb += [bytes((j//3*97 + j%3*71 + j//29*13) % 256 for j in range(3*n)) for n in sizes]
    return rgb


def luma(rgb):
    return bytes((77*r + 150*g + 29*b + 128)//256
                 for r, g, b in zip(rgb[::3], rgb[1::3], rgb[2::3], strict=True))


def compress(data):
    out = bytearray()
    for value, group in groupby(data):
        count = len(list(group))
        for j in range(0, count, 255):
            out.extend((min(count-j, 255), value))
    return bytes(out)


def consequences(row):
    # Arithmetic lemmas for the stated loop invariants. No ISA proof.
    n, i, j, p, k, count, before, total, size = z.Ints("n i j p k count before total size")
    r, g, b = z.Ints("r g b")
    value = 77*r + 150*g + 29*b + 128
    queries = {
        "rgb": (z.And(r >= 0, r <= 255, g >= 0, g <= 255, b >= 0, b <= 255),
                z.Or(value < 0, value >= 2**32, value/256 > 255)),
        "gray_offsets": (z.And(n >= 1, n <= 4096, i >= 0, i < n),
                         z.Or(3*i+2 >= 3*n, i+1 > n, i+1 >= 2**32)),
        "scan_step": (z.And(n >= 1, n <= 4096, i >= 0, i < n, j > i, j < n, j < i+255),
                      z.Or(j+1 > n, j+1-i > 255, j+1 <= i)),
        "pair": (z.And(n >= 1, n <= 4096, i >= 0, i < n, j > i, j <= n, j <= i+255,
                       p >= 0, p <= 2*i), z.Or(j-i > 255, j-i < 1, p+2 > 2*n, p+2 > 2*j)),
        "count": (z.And(k >= 0, k < 4096, before >= 0, before <= 255*k,
                        count > 0, count <= 255),
                  z.Or(before+count > (k+1)*255, before+count >= 2**32)),
        "expand": (z.And(before >= 0, count > 0, count <= 255,
                         before+count <= total, total <= 4096, total <= size),
                   z.Or(before+count > size, before+count > 4096)),
        "symbols": (z.And(n >= 47, n <= 65536, k >= 0, k <= n, p >= 0, p <= 4095),
                    z.Or(n-k+5*k > 524288, 128+32*p+32 > 131200)),
    }
    proofs = {}
    for name, (premise, disagreement) in queries.items():
        q = z.Solver()
        q.add(premise, disagreement)
        proofs[name] = row.check(z, q, "unsat")
    return proofs


def run(tmp, root, rev):
    width = helper("width_division.py", WIDTH)
    author = helper("checked_author.py", width.AUTHOR)
    ck = helper("checked_cast.py", author.CHECKS)
    c = helper("reverse_corpus.py", ck.HELPER)
    row = helper("run_rows.py", author.ROWS)
    inputs, _, _, _, _ = author.fixtures(root, row)
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    c.read(root, "tools/hia_selfhost_names.py", NAMES)
    oracle = SimpleNamespace(**runpy.run_path(str(root / "tools/hia_selfhost_names.py")))
    locks = json.loads(c.read(HERE, "symbols_expected.json", LOCK))
    qemu = shutil.which("qemu-aarch64", path="/usr/bin:/bin") or shutil.which(
        "qemu-aarch64-static", path="/usr/bin:/bin")
    need(qemu and c.process([qemu, "--version"], b"", 0, tmp).startswith(
        b"qemu-aarch64 version 10.2.1"), "QEMU AArch64 10.2.1 required")
    manifest = c.read(rev, "products.sha256", author.MANIFEST).decode("ascii").splitlines()
    pins = {path: value for value, path in (line.split("  ", 1) for line in manifest)}
    host, guest = {}, {}

    def image(role, native, a64, xpin, apin):
        host[role] = c.private_image(tmp, "x-" + role, native, xpin)
        guest[role] = (c.private_image(tmp, "a-" + role, a64, apin), author.guest_text(a64))

    for role in ("normalizer", "indenter", "frontend"):
        x, a = "x64/" + role, "arm/" + role
        image(role, c.read(rev, x, pins[x]), c.read(rev, a, pins[a]), pins[x], pins[a])
    for role in ("compiler", "reverse"):
        path = "x64/" + role
        host[role] = c.private_image(tmp, role, c.read(rev, path, pins[path]), pins[path])

    def native(role, data, rc=0):
        return c.process([host[role]], data, rc, tmp)

    def paired(role, items, *, reject=False, compare_native=True, cap=None, area=None):
        limits = {"frontend": (8192, 4096), "adapter": (32768, 4096),
                  "gray": (4096, 8), "pack": (8192, 8), "unpack": (4096, 8)}
        out, work = limits.get(role, (c.CAP, c.CAP))
        answers = []
        for i in range(0, len(items), 16):
            batch = items[i:i+16]
            result = ck.qbatch(c, qemu, *guest[role], batch, cap=cap or out, area=area or work)
            for src, (rc, value, same) in zip(batch, result, strict=True):
                if reject:
                    need(rc == ck.REFUSED and value == b"", role + " refusal")
                    if role != "indenter":
                        need(same == 1, role + " writes before refusal")
                else:
                    need(rc == len(value) > 0, role + " result")
                if compare_native:
                    need(native(role, src, 2 if reject else 0) == value, role + " pair")
                answers.append(value)
        return answers

    def checked(raw):
        return paired("checked", [ck.frame(raw)])[0]

    patch = c.read(HERE, "checked_cast.diff", ck.PATCH)
    arm_src = ck.apply(c.read(root, "experiments/hia_a64_cold/cold.hepta", ck.ORIGINAL),
                       patch, ck.ARM_SOURCE)
    host_src = ck.apply(c.read(rev, "generated/reverse.hepta", ck.REVERSE), patch, ck.HOST_SOURCE)
    image("checked", native("compiler", host_src), native("reverse", ck.frame(arm_src, old=True)),
          ck.CK_X64, ck.CK_ARM)

    def source(role):
        return c.read(HERE, locks[role]["file"], locks[role]["source"])

    def build(src):
        core = assemble_program(src)
        compact, = paired("normalizer", [src])
        canonical, = paired("indenter", [compact])
        need(render_assembly(core).encode("ascii") == canonical, "numbered source Core")
        return compact, canonical, native("compiler", compact), checked(canonical)

    box = locks["symbols"]
    compact, canonical, x64, a64 = build(source("symbols"))
    need(digest(compact) == box["compact"] and digest(canonical) == box["canonical"], "pass identity")
    image("symbols", x64, a64, box["x64"], box["a64"])

    def oracle_check(src, numbered):
        # The existing host oracle operates on typed fields in the Core.
        # It never creates the actual input of either machine-code emitter.
        doc = assemble_program(src).as_dict()
        fns = doc["functions"]
        mapping = {fn["name"]: "f"+str(i) for i, fn in enumerate(fns)}
        oracle._rename_function_document(doc, mapping)
        oracle._rename_block_document(doc, ["b"+str(i) for i in range(4096)])
        oracle._rename_value_document(doc, ["v"+str(i) for i in range(4096)])
        need(doc == assemble_program(numbered).as_dict() and
             render_assembly(doc).encode("ascii") == numbered, "Core renaming disagreement")
        return len(fns), sum(len(fn["blocks"]) for fn in fns)

    same = overlap(compact)
    need(paired("symbols", [compact, same]) == [compact, compact] and
         native("compiler", same) == x64, "self renaming")
    oracle_check(same, canonical)
    applications = {}
    for role in ("gray", "pack", "unpack"):
        lock = locks[role]
        src = source(role)
        symbolic, = paired("normalizer", [src])
        need(digest(symbolic) == lock["symbolic"], role + " names")
        paired("indenter", [symbolic], reject=True)
        numbered, = paired("symbols", [symbolic])
        need(digest(numbered) == lock["compact"], role + " numbering")
        need(paired("symbols", [numbered, overlap(numbered)]) == [numbered, numbered],
             role + " idempotence and namespace overlap")
        raw, = paired("indenter", [numbered])
        need(digest(raw) == lock["canonical"], role + " canonical")
        functions, blocks = oracle_check(src, raw)
        need(assemble_program(symbolic).as_dict() == assemble_program(src).as_dict(),
             role + " compact Core")
        x, a = native("compiler", symbolic), checked(raw)
        need(native("compiler", numbered) == x, role + " native symbolic and numbered output")
        image(role, x, a, lock["x64"], lock["a64"])
        applications[role] = dict(functions=functions, blocks=blocks, x64=len(x), a64=len(a))
        if role == "gray":
            # Two different equal-length value names occupy the same
            # first slot in scope 3. Verify the resolved bindings.
            need(binned(b"color_130") == binned(b"color_509") == 1476, "collision")
            collide = symbolic.replace(b"part_r", b"color_130").replace(b"part_g", b"color_509")
            need(paired("symbols", [collide]) == [numbered] and
                 native("compiler", collide) == x, "name comparison")
            oracle_check(collide, raw)
            bad = controls(symbolic)
            need(len(set(bad)) == 12 and symbolic not in bad, "distinct controls")
            paired("symbols", bad, reject=True)
            paired("symbols", [symbolic], reject=True, compare_native=False, cap=len(numbered)-1)
            paired("symbols", [symbolic], reject=True, compare_native=False, area=c.CAP-1)
            need(paired("symbols", [symbolic]) == [numbered], "post-control recovery")

    def application(role, data, expect, invalid):
        actual = paired(role, data)
        pin = trace(zip(data, actual, strict=True))
        need(actual == expect and pin == locks[role]["trace"] and
             len(actual) == locks[role]["executions"] and
             len(invalid) == locks[role]["refusals"], role + " arithmetic")
        paired(role, invalid, reject=True)
        applications[role].update(trace=pin, inputs=len(data), refusals=len(invalid),
                                  in_bytes=sum(map(len, data)), out_bytes=sum(map(len, actual)))
        return actual

    rgb = frames()
    gray = application("gray", rgb, list(map(luma, rgb)), [b"", b"x", b"yz", b"a"*(4097*3)])
    samples = gray + [b"Z"*n for n in (1, 254, 255, 256, 509, 510, 511, 4095, 4096)]
    samples += [bytes(range(256))*16, bytes(i//257 for i in range(4096))]
    encoded = application("pack", samples, list(map(compress, samples)), [b"", b"x"*4097])
    expanded = application("unpack", encoded, samples,
                           [b"", b"a", b"\x01A\x02", b"\0a", b"\x01a\0b\x02c", b"\x01a\0b",
                            b"\x01A"*4097, b"\xffA"*16+b"\x11B"])
    need(expanded[:len(rgb)] == gray and expanded == samples, "three-program chain")
    for key, frame, capacity in (("gray", rgb[-1], 4095), ("pack", samples[-2], 8191),
                                 ("unpack", encoded[-2], 4095)):
        paired(key, [frame], reject=True, compare_native=False, cap=capacity)

    # Preserve the earlier workload as an independent compatibility gate.
    adapter = width.changed(c, author.adapter(c))
    _, _, native_adapter, guest_adapter = build(adapter)
    image("adapter", native_adapter, guest_adapter, width.X64, width.A64)
    packets = paired("frontend", inputs)
    adapted = paired("adapter", packets)
    compact_rows = paired("normalizer", adapted)
    named_rows = list(map(overlap, compact_rows))
    resolved = paired("symbols", named_rows)
    need(compact_rows == resolved and trace(zip(named_rows, resolved, strict=True)) == ROWS,
         "all 43 symbolic rewrites")
    raw_rows = paired("indenter", resolved)
    host_rows = [native("compiler", item) for item in named_rows]
    arm_rows = paired("checked", list(map(ck.frame, raw_rows)))
    need(len(raw_rows) == 43 and trace(zip(inputs, packets, adapted, resolved, raw_rows,
                                          host_rows, arm_rows, strict=True)) == width.TRACE,
         "existing application identities")
    return dict(schema="hia.named_applications.v1", applications=applications,
                oracle="Core identifier fields", adapter_used_for_new_applications=False,
                symbols=box, name_refusals_per_architecture=12, capacity_refusals_guest=5,
                original_indenter_refusals_per_architecture=3, collision_slot=1476,
                self_numbering=True, retained_rows=43, retained_products=width.TRACE,
                named_rows_trace=ROWS, arithmetic_lemmas=consequences(row),
                qemu_linux_user="10.2.1", z3=z.get_version_string(), physical_device=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", required=True, type=Path)
    parser.add_argument("--reverse", required=True, type=Path)
    args = parser.parse_args()
    need(sys.platform == "linux" and os.uname().machine == "x86_64" and sys.flags.isolated
         and sys.dont_write_bytecode and not sys.flags.optimize and z.get_version_string() == "4.15.4"
         and not any(k.startswith("HEPTA_") for k in os.environ), "clean Linux x86-64 Python -IB")
    with TemporaryDirectory(prefix="hia-symbols-") as folder:
        result = run(Path(folder).resolve(), args.hepta.resolve(strict=True),
                     args.reverse.resolve(strict=True))
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
