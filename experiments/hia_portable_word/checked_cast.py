# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Fixed private replay of unsigned checked conversions in the HIA A64 compiler."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
from struct import pack, unpack_from
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import z3 as z


HERE = Path(__file__).resolve().parent
HELPER = "72eaa0990ff15a5abdb086116f1c7230f69fcec3b5861543e76a36298f348258"
PATCH = "10140575ee8c76f13125b58d0b5c5ead1063f4b76092a30920dc7e0ec19bace0"
LOCK = "3511febf9da488ce178f70a1c604219d614ca086399f43c05679102ee29a7c49"
ORIGINAL = "ed5306323d1cca630b65e0eee8aef76eb0eb1e14d2dd85c5ca822da76c279dd6"
REVERSE = "9f14578bc54558f85dd5ed33072d5e7a42cd7dbd25703f65e1a821589b74b000"
ARM_SOURCE = "cfe11fb3c26653012be82d8b395c98d485aba2b67b9bb2aa44f79fc8d09df33b"
HOST_SOURCE = "36852dacc84d7a063e14741011e94868d9d870818514822870e657cc07e6c21e"
SEED = "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
CK_X64 = "f4514581612425df34cfdbbbdfa4f01e871ecf8c0bfa121b01f631c438e17ae7"
CK_ARM = "3121fe42064e4297c4aaf12f3e7c0b3f5c181965b1a7628917c6d1b7e2959c31"
CK_TEXT = "5f6bdd33b1e69adb9c666777195e7a2b89cff586f365cfb42d35ce91f00deca0"
TRACE = "a17ad6b024a3c9ab0952a0f8adda18e30e21e0bcc8276bd187fceee27c27130b"
LEGACY = "e1c6bba4f970385802559197ba14b1c140fa02d944f01184b16b54a15abcba14"
REFUSED = 0xffffffff


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def apply(raw, patch, pin):
    """Use the five exact hunk contexts in memory. Never modify a checkout."""
    chunks = re.split(rb"(?m)^@@ -\d+,\d+ \+\d+,\d+ @@ fn f\d+\n", patch)
    need(len(chunks) == 6, "patch shape")
    for chunk in chunks[1:]:
        rows = chunk.splitlines(keepends=True)
        need(all(r[:1] in (b" ", b"+", b"-") for r in rows), "hunk")
        old = b"".join(r[1:] for r in rows if not r.startswith(b"+"))
        new = b"".join(r[1:] for r in rows if not r.startswith(b"-"))
        need(raw.count(old) == 1, "hunk context")
        raw = raw.replace(old, new)
    need(digest(raw) == pin, "modified HIA source")
    return raw


def sample(width, mode):
    # The width-64 fixture wraps to u32 first, then widens to u64.
    # The other two take the entire u64 domain as their input.
    first, second = (mode, "wrap") if width != 64 else ("wrap", mode)
    middle = 32 if width == 64 else width
    return f"""hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = const() {{"value":0}}
  v4:u64 = buffer.load.u64.le(v0,v3)
  v5:u{middle} = int.cast(v4) {{"mode":"{first}"}}
  v6:u64 = int.cast(v5) {{"mode":"{second}"}}
  _ = buffer.store.u64.le(v1,v3,v6)
  v7:u32 = const() {{"value":8}}
  ret(v7)
end
""".encode("ascii")


def frame(source, mode=0, old=False):
    return pack("<8s4Q", b"HIA64CF1" if old else b"HIA64CK1", mode, 0, 0, len(source)) + source


def qbatch(c, qemu, image, text, items, *, trap=False, fill=0, cap=1 << 20, area=1 << 20):
    need(1 <= len(items) <= 128 and (not trap or len(items) == 1), "batch")
    wire = pack("<I", len(items)) + b"".join(
        pack("<5I", len(data), cap, area, fill, 0) + data for data in items)
    reply = c.process([qemu, image], wire, 86 if trap else 0, image.parent)
    if trap:
        need(reply == text, "exit 86 requires exactly the first text readback")
        return []
    need(reply.startswith(text) and reply.endswith(text), "guest text readback")
    at = len(text)
    values = []
    for _ in items:
        rc, elapsed, unchanged = unpack_from("<3Q", reply, at)
        at += 24
        need(0 < elapsed <= 20_000_000_000 and unchanged in (0, 1), "ABI result")
        size = rc if rc <= cap else 0
        body = reply[at:at+size]
        need(len(body) == size, "guest output size")
        at += size
        values.append((rc, body, unchanged))
    need(at + len(text) == len(reply), "unexpected reply bytes")
    return values


def solver(expr, expected, label):
    s = z.Solver()
    s.set(timeout=15000)
    s.add(expr)
    need(s.check() == expected, label)


def prove(wrap, checked, width, lock, name):
    """Compare the actual SSA row and the local emitted instruction splice."""
    _, packet, text, _ = wrap
    _, new_packet, new_text, _ = checked
    i = lock["packet_site"]
    need(packet[i:i+8] == pack("<Q", 7) and new_packet ==
         packet[:i] + pack("<Q", 34) + packet[i+8:], "exactly one cast tag")
    if width == 64:
        need(wrap[0] == checked[0] and wrap[2:] == checked[2:], "widening code")
        v = z.BitVec("widen", 32)
        solver(z.BV2Int(z.ZeroExt(32, v)) != z.BV2Int(v), z.unsat, "widen")
        return dict(unsat=1, mutation_sat=0, added_bytes=0)
    j = lock["text_site"]
    need(new_text[:j] == text[:j] and new_text[j+24:] == text[j:], "local splice")
    lsr, cmp_zero, branch, code, syscall, svc, narrow = unpack_from("<7I", new_text, j)
    # UBFM X10,X9,#shift,#63 (LSR), CMP X10,#0, B.EQ +16.
    shift = (lsr >> 16) & 63
    need(width in (8, 32) and shift == width and (lsr & ~(63 << 16)) == 0xd340fd2a
         and cmp_zero == 0xf100015f and branch == 0x54000080, "guard operands")
    need((code, syscall, svc) == (0xd2800000 | (86 << 5), 0xd2800008 | (94 << 5), 0xd4000001),
         "existing Linux guarded exit")
    need(narrow == {8: 0x53001d29, 32: 0x2a0903e9}[width], "UXTB or MOV W9,W9")
    x = z.BitVec(name, 64)
    accepted = z.LShR(x, shift) == 0
    fits = z.ULE(x, (1 << width) - 1)
    result = z.ZeroExt(64-width, z.Extract(width-1, 0, x))
    solver(accepted != fits, z.unsat, "guard vs domain")
    solver(z.And(accepted, result != x), z.unsat, "lossless success")
    solver((z.LShR(x, shift-1) == 0) != fits, z.sat, "wrong shift")
    count = 2
    if name == "gray8":
        # Separate integer bound with a no-wrap premise checked below.
        n = z.Int("numerator")
        bounded = z.If(n > 16646400, 16646400, n)
        rounded = bounded + 32640
        result = rounded / 65280
        solver(z.And(n >= 0, n <= 0xffffffff, z.Or(rounded > 0xffffffff,
               result < 0, result > 255)), z.unsat, "gray8 narrowing bound")
        count += 1
    return dict(unsat=count, mutation_sat=1, added_bytes=24)


def exercise(c, qemu, image, text, name, mode, width):
    if name == "gray8":
        inputs = [0] + [i*65280 + 32640 + d for i in range(255) for d in (-1, 0, 1)]
        inputs += [16646400, 16646401, 0xffffffff]
        data = b"".join(pack("<Q", x) for x in inputs)
        expected = b"".join(pack("<Q", (min(x, 16646400)+32640)//65280) for x in inputs)
        (rc, actual, _), = qbatch(c, qemu, image, text, [data], cap=8192, area=8)
        need(rc == len(expected) and actual == expected and digest(actual) ==
             "83af1a3952fa22f16a82d6a943d139e895b49d029905430f732862879a7c2eb4", name)
        return dict(returned_rows=len(inputs), controlled_exits=0)
    inputs = {
        8: [*range(256), 256, 257, (1 << 32)-1, 1 << 32, (1 << 63)+3, (1 << 64)-1],
        32: [0, 1, 255, 256, 65535, 65536, (1 << 31)-1, 1 << 31, (1 << 32)-2,
             (1 << 32)-1, 1 << 32, (1 << 32)+1, 1 << 63, (1 << 64)-1],
        64: [0, 1, (1 << 32)-1, 1 << 32, (1 << 63)+3, (1 << 64)-1],
    }[width]
    mask = (1 << min(width, 32)) - 1
    ok = [(x, x & mask) for x in inputs if mode == "wrap" or x < 1 << width]
    for start in range(0, len(ok), 96):
        chunk = ok[start:start+96]
        values = qbatch(c, qemu, image, text, [pack("<Q", x) for x, _ in chunk], cap=8, area=8)
        need([(rc, out) for rc, out, _ in values] ==
             [(8, pack("<Q", val)) for _, val in chunk], name + " boundary")
    bad = [x for x in inputs if mode == "checked" and x >= 1 << width]
    for x in bad:
        qbatch(c, qemu, image, text, [pack("<Q", x)], trap=True, cap=8, area=8)
    if bad:
        (status, data, _), = qbatch(c, qemu, image, text, [pack("<Q", mask)], cap=8, area=8)
        need((status, data) == (8, pack("<Q", mask)), "valid fresh invocation after guard")
    return dict(returned_rows=len(ok), controlled_exits=len(bad), fresh_recovery=int(bool(bad)))

def suite(c, tmp, root, rev, qemu, corpus):
    # Use the Core verifier on the exact compiler bodies and all eight sample sources.
    need(not any(k.startswith("HEPTA_") for k in os.environ), "isolated environment required")
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program
    changes = c.read(HERE, "checked_cast.diff", PATCH)
    lock = json.loads(c.read(HERE, "checked_cast_pins.json", LOCK))
    original = c.read(root, "experiments/hia_a64_cold/cold.hepta", ORIGINAL)
    arm = apply(original, changes, ARM_SOURCE)
    host = apply(c.read(rev, "generated/reverse.hepta", REVERSE), changes, HOST_SOURCE)
    checked_core = {k: assemble_program(src).sha256 for k, src in (("arm", arm), ("x64", host))}
    samples = {}
    gray = c.read(rev, "generated/gray8.v1", lock["gray8"]["wrap"][0][1])
    for name, width in (("width8", 8), ("width32", 32), ("width64", 64), ("gray8", 8)):
        for mode in ("wrap", "checked"):
            src = (gray.replace(b'cast(v14) {"mode":"wrap"}',
                                b'cast(v14) {"mode":"'+mode.encode()+b'"}')
                   if name == "gray8" else sample(width, mode))
            need([len(src), digest(src)] == lock[name][mode][0], "sample")
            checked_core[name + "." + mode] = assemble_program(src).sha256
            samples[name, mode] = src
    seed = c.private_image(tmp, "seed", c.read(rev, "x64/compiler", SEED), SEED)
    old = c.private_image(tmp, "old", c.read(rev, "x64/reverse", c.COMPILER), c.COMPILER)
    old_arm = c.read(rev, "arm/c3", c.C3)
    old_c3 = c.private_image(tmp, "c3", old_arm, c.C3)
    old_text = old_arm[8192:8192+272408]
    need(digest(old_text) == c.C3_TEXT, "original compiler body")
    backend = c.private_image(tmp, "host", c.process([seed], host, 0, tmp), CK_X64)
    first = c.process([old], frame(arm, old=True), 0, tmp)
    guest = c.private_image(tmp, "guest", first, CK_ARM)
    body = first[8192:8192+274832]
    need(digest(body) == CK_TEXT, "derived compiler body")
    need(c.process([backend], frame(arm), 0, tmp) == first, "cross-host fixed point")
    (rc, result, _), = qbatch(c, qemu, old_c3, old_text, [frame(arm, old=True)])
    need((rc, result) == (len(first), first), "original A64 build")
    for i in (1, 2):
        (rc, result, _), = qbatch(c, qemu, guest, body, [frame(arm)])
        need((rc, result) == (len(first), first), "A64 self-build")
        guest = c.private_image(tmp, "generation"+str(i), result, CK_ARM)

    def reject(binary, target, target_text, requests):
        replies = qbatch(c, qemu, target, target_text, requests)
        for wire, (status, output, _) in zip(requests, replies):
            need(c.process([binary], wire, 2, tmp) == b"" and
                 (status, output) == (REFUSED, b""), "refused input")
        return len(replies)

    # Old readers reject the new envelope and reject checked in every mode.
    earlier = [frame(samples[n, "checked"], i, old=True) for n in lock for i in range(4)]
    earlier.append(frame(samples["width8", "wrap"]))
    old_refusals = reject(old, old_c3, old_text, earlier)
    raw = samples["width8", "checked"]
    invalid = [frame(raw, old=True), frame(raw, 4), frame(raw.replace(b"checked", b"check")),
               frame(raw.replace(b"v5:u8", b"v5:bool")), frame(raw.replace(b"cast(v4)", b"cast(v4,v4)")),
               frame(raw.replace(b"cast(v4)", b"cast()"))]
    new_refusals = reject(backend, guest, body, invalid)

    trace = hashlib.sha256()
    cases = {}
    for name, width in (("width8", 8), ("width32", 32), ("width64", 64), ("gray8", 8)):
        products = {}
        cases[name] = {}
        for mode in ("wrap", "checked"):
            source = samples[name, mode]
            requests = [frame(source, i) for i in range(4)]
            values = qbatch(c, qemu, guest, body, requests)
            outputs = [c.process([backend], wire, 0, tmp) for wire in requests]
            need([(len(v), v) for v in outputs] == [(rc, data) for rc, data, _ in values],
                 "all four modes on both compilers")
            if mode == "wrap":
                need([c.process([old], frame(source, i, old=True), 0, tmp)
                      for i in range(4)] == outputs, "original wrap outputs")
            for raw, (size, pin) in zip([source, *outputs], lock[name][mode]):
                need(size == len(raw) and pin == digest(raw), "predicted bytes")
                trace.update(f"{name} {mode} {size} {pin}\n".encode())
            image, packet, text, obj = products[mode] = outputs
            c.check_layout(name, {name: image, name + ".text": text, name + ".object": obj})
            file = c.private_image(tmp, name+"."+mode, image, lock[name][mode][1][1])
            cases[name][mode] = exercise(c, qemu, file, text, name, mode, width)
        cases[name]["proof"] = prove(products["wrap"], products["checked"], width, lock[name], name)
    need(trace.hexdigest() == TRACE, "source and product trace")
    record = dict(schema="hia.a64_checked_cast.v1", qemu_linux_user="10.2.1", physical_device=False,
                  envelope="HIA64CK1", compiler_arm_sha256=CK_ARM, compiler_x64_sha256=CK_X64,
                  compiler_sources={"arm": ARM_SOURCE, "x64": HOST_SOURCE},
                  arm_generations=2, sample_products_per_compiler=32,
                  old_refusals_per_compiler=old_refusals, new_refusals_per_compiler=new_refusals,
                  core_sha256=checked_core, cases=cases, trace_sha256=trace.hexdigest(),
                  z3=z.get_version_string(), corpus=None)
    if corpus:
        _, wires, groups, work, _, _ = c.fixtures(root)
        transcript = hashlib.sha256()
        for group in groups:
            rows = group["rows"]
            updated = [b"HIA64CK1" + wires[row["name"]][8:] for row in rows]
            observed = qbatch(c, qemu, guest, body, updated, fill=165)
            for row, data, (rc, result, _) in zip(rows, updated, observed):
                value = c.process([backend], data, 0, tmp)
                need(value == result and len(value) == rc == row["output_bytes"] and
                     digest(value) == row["output_sha256"], row["name"] + " compatibility")
                transcript.update(f"{row['name']} {len(value)} {digest(value)}\n".encode())
        need(transcript.hexdigest() == LEGACY, "legacy products")
        record["corpus"] = dict(programs=62, matching_products_per_compiler=len(work),
                                output_trace_sha256=transcript.hexdigest())
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", required=True, type=Path)
    parser.add_argument("--reverse", required=True, type=Path)
    parser.add_argument("--corpus", action="store_true")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="hia-checked-") as folder:
        tmp = Path(folder).resolve()
        helper = (HERE / "reverse_corpus.py").read_bytes()
        need(digest(helper) == HELPER, "replay helper")
        file = tmp / "reverse_corpus.py"
        file.write_bytes(helper)
        c = SimpleNamespace(**runpy.run_path(str(file)))
        need((c.platform.system(), c.platform.machine()) == ("Linux", "x86_64"), "Linux x86-64")
        qemu = shutil.which("qemu-aarch64", path="/usr/bin:/bin") or shutil.which(
            "qemu-aarch64-static", path="/usr/bin:/bin")
        need(qemu and c.process([qemu, "--version"], b"", 0, tmp).startswith(
            b"qemu-aarch64 version 10.2.1"), "QEMU AArch64 10.2.1")
        result = suite(c, tmp, args.hepta.resolve(strict=True),
                       args.reverse.resolve(strict=True), qemu, args.corpus)
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
