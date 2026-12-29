# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Offline comparison of two pinned HIA row adapters. No selected backend changes."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import shutil
from struct import pack
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import z3 as z


HERE = Path(__file__).resolve().parent
AUTHOR = "eedd2bd9eadbb56f01c63047407a1d8b30099cd0cf8266bc2031fac84b96244c"
PATCH = "456cc6bd3291573ff3fc56d6668184ebbb28a91e85cb3a040619487b2cc91d38"
SOURCE = "6111cc2a4e54dcaeb86ab50f0d28d11730e5378aa2eb0d8b0bab0c91a70a0708"
X64 = "02e83f5fa0a6f9c910487d65a9c2945e3671348aaa61b5602e5bafb6e123ac99"
A64 = "ad283f340f85a739f302d7f999392b27b82eba8fabb619fb7e2d8fb74c8604ac"
TRACE = "deae25f0f55a20edaf603b1f375ba95447bf7b04d951c802cc7921e6d7a043d3"
EDITED = (0, 14, 26, 40, 42)


def need(condition, label):
    if not condition:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def changed(c, source):
    raw = c.read(HERE, "width_adapter.diff", PATCH)
    lines = raw.splitlines(keepends=True)[3:]
    old = b"".join(v[1:] for v in lines if not v.startswith(b"+"))
    new = b"".join(v[1:] for v in lines if not v.startswith(b"-"))
    need(source.count(old) == 1, "HIA context")
    result = source.replace(old, new)
    need(digest(result) == SOURCE, "same-width adapter")
    return result


def quotient(row, core, width):
    # Prove the exact unsigned widening-narrowing identity used at this
    # site. The dividend spans the whole width of the source expression.
    f1 = core.as_dict()["functions"][1]
    block, = f1["blocks"]
    ops = block["ops"]
    div, = [op for op in ops if op["op"] == "int.div.checked"]
    const, = [op for op in ops if op["out"][0]["name"] == div["args"][1]]
    need(width in (8, 32) and div["out"][0]["type"] == "u" + str(width)
         and const["op"] == "const", "same-width operands")
    divisor = const["attrs"]["value"]
    need(0 < divisor < 1 << width, "positive divisor")
    dividend = z.Int("dividend")
    native = dividend / divisor
    widened = (dividend % (1 << 64)) / divisor
    query = z.Solver()
    query.add(dividend >= 0, dividend < 1 << width,
              z.Or(native < 0, native >= 1 << width,
                   widened >= 1 << 64, widened % (1 << width) != native))
    return dict(bits=width, divisor=divisor, proof=row.check(z, query, "unsat"))


def extra(index):
    # Whole u8 dividend domain with four addends, then 32-bit edge and
    # modular arithmetic data for both the three- and six-input variants.
    groups = []
    if index == 14:
        groups = [((x, 17, add), (x // 3 + add) & 255)
                  for x in range(256) for add in (0, 1, 128, 255)]
    if index in (26, 40):
        mask = 0xffffffff
        for i in range(1024):
            x = i if i < 512 else mask - (i-512)
            b, c, d, e, f = mask-i, (i*9973) & mask, mask, i, mask-i*11
            if index == 26:
                groups.append(((x, b, c), (x//3+c) & mask))
            else:
                groups.append(((x, b, c, d, e, f), (x//3+b+c*d+e-f) & mask))
    return (b"".join(pack("<Q", v) for args, _ in groups for v in args),
            b"".join(pack("<Q", answer) for _, answer in groups))


def run(tmp, root, rev, author):
    ck = author.load_helper("checked_cast.py", author.CHECKS)
    c = author.load_helper("reverse_corpus.py", ck.HELPER)
    row = author.load_helper("run_rows.py", author.ROWS)
    inputs, specs, locks, writer, arm = author.fixtures(root, row)
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    qemu = shutil.which("qemu-aarch64", path="/usr/bin:/bin") or shutil.which(
        "qemu-aarch64-static", path="/usr/bin:/bin")
    need(qemu and c.process([qemu, "--version"], b"", 0, tmp).startswith(
        b"qemu-aarch64 version 10.2.1"), "QEMU AArch64 10.2.1 required")
    entries = c.read(rev, "products.sha256", author.MANIFEST).decode("ascii").splitlines()
    pins = {path: value for value, path in (line.split("  ", 1) for line in entries)}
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

    def paired(role, items, reject=False):
        loans = {"frontend": (8192, 4096), "adapter": (32768, 4096)}
        cap, area = loans.get("adapter" if role in ("wide", "direct") else role, (c.CAP, c.CAP))
        outputs = []
        for i in range(0, len(items), 20):
            batch = items[i:i+20]
            answers = ck.qbatch(c, qemu, *guest[role], batch, cap=cap, area=area)
            for source, (rc, result, untouched) in zip(batch, answers, strict=True):
                if reject:
                    need(rc == ck.REFUSED and untouched == 1 and result == b"" and
                         native(role, source, 2) == b"", role + " refusal")
                else:
                    need(rc == len(result) > 0 and native(role, source) == result, role + " pair")
                outputs.append(result)
        return outputs

    patch = c.read(HERE, "checked_cast.diff", ck.PATCH)
    a64_src = ck.apply(c.read(root, "experiments/hia_a64_cold/cold.hepta", ck.ORIGINAL),
                       patch, ck.ARM_SOURCE)
    x64_src = ck.apply(c.read(rev, "generated/reverse.hepta", ck.REVERSE), patch, ck.HOST_SOURCE)
    image("checked", native("compiler", x64_src), native("reverse", ck.frame(a64_src, old=True)),
          ck.CK_X64, ck.CK_ARM)
    base = author.adapter(c)
    candidate = changed(c, base)
    variants = [("wide", base, author.X64, author.A64, author.TRACE),
                ("direct", candidate, X64, A64, TRACE)]
    packets = paired("frontend", inputs)
    # The parser accepts these. Both adapters must retain their early
    # refusal for zero divisors and an unproved checked cast.
    invalid = [inputs[i].replace(b"const 3\n", b"const 0\n") for i in (14, 26, 40)]
    invalid += [inputs[0].replace(b"const 65280", b"const 0"),
                inputs[1].replace(b"const 255", b"const 511")]
    bad = paired("frontend", invalid)
    need(len(set(bad)) == 5 and set(bad).isdisjoint(packets), "control packets")
    programs = {}
    for key, source, xpin, apin, expected in variants:
        core = assemble_program(source)
        compact, = paired("normalizer", [source])
        canon, = paired("indenter", [compact])
        need(render_assembly(core).encode("ascii") == canon, key + " adapter Core")
        elf, = paired("checked", [ck.frame(canon)])
        image(key, native("compiler", compact), elf, xpin, apin)
        paired(key, bad, reject=True)
        adapted = paired(key, packets)
        short = paired("normalizer", adapted)
        numbered = paired("indenter", short)
        x64 = [native("compiler", r) for r in short]
        a64 = paired("checked", [ck.frame(r) for r in numbered])
        records = list(zip(inputs, packets, adapted, short, numbered, x64, a64, strict=True))
        trace = digest("".join("".join(map(digest, p)) + "\n" for p in records).encode())
        need(len(records) == 43 and trace == expected, key + " trace before application execution")
        programs[key] = records

    def product_sizes(old, new):
        return dict(x64_elf=[len(old[5]), len(new[5])],
                    a64_text=[len(author.guest_text(old[6])), len(author.guest_text(new[6]))],
                    a64_elf=[len(old[6]), len(new[6])])

    tasks, edits = [], []
    for i, ((name, core, widths, values), lock) in enumerate(zip(specs, locks, strict=True)):
        width, = set(widths)
        stride = len(widths)*8
        old, new = programs["wide"][i], programs["direct"][i]
        need(name == lock["name"] and i == lock["index"] and len(values) == lock["cases"]
             and digest(new[0]) == lock["source_sha256"] and new[1] == writer["serialize"](core),
             "fixed author inputs")
        current = assemble_program(new[2])
        need(render_assembly(current).encode("ascii") == new[4], "actual Core source")
        if i in EDITED:
            before = assemble_program(old[2])
            need(render_assembly(before).encode("ascii") == old[4], "prior Core source")
            previous = before.as_dict()["functions"][1]["blocks"][0]["ops"]
            actual = current.as_dict()["functions"][1]["blocks"][0]["ops"]
            need(len(previous) - len(actual) == 3 and
                 [v["out"][0]["type"] for v in previous if v["op"] == "int.div.checked"] == ["u64"],
                 "previous explicit widening and narrowing")
            data = product_sizes(old, new)
            need(data["x64_elf"][0] > data["x64_elf"][1] and
                 data["a64_text"][0] > data["a64_text"][1] and
                 data["a64_elf"][0] == data["a64_elf"][1], "fixed size expectations")
            edits.append(dict(index=i, name=name, sizes=data, division=quotient(row, current, width)))
        else:
            need(old == new, "unrelated product")
        # Only use a wrapped comparison form after proving that each
        # actual checked cast is lossless over all legal input lanes.
        projected = current
        if i in author.CHANGED:
            need(width == 32 and stride == 8 and new[2].count(b'{"mode":"checked"}') == 1,
                 "checked cast")
            author.prove_range(row, current)
            projected = assemble_program(new[2].replace(b'{"mode":"checked"}', b'{"mode":"wrap"}'))
        row.prove(z, arm, core, SimpleNamespace(doc=projected.as_dict()), stride, width,
                  specs[0][1] if i == 42 else None)
        wire = b"".join(pack("<Q", v) for args, _ in values for v in args)
        expected = b"".join(pack("<Q", result) for _, result in values)
        need(len(wire) == stride * len(values) and digest(wire) == lock["request_sha256"] and
             digest(expected) == lock["returned_sha256"], "historical arithmetic")
        tasks.append((wire, expected))

    results = {}
    for key in ("wide", "direct"):
        normal = bytearray()
        extended = bytearray()
        for i, (wire, expected) in enumerate(tasks):
            role = key + str(i)
            x64, a64 = programs[key][i][-2:]
            # The aggregate trace binds all of these images before use.
            image(role, x64, a64, digest(x64), digest(a64))
            for data, target, trace in ((wire, expected, normal), (*extra(i), extended)):
                if not data:
                    continue
                answer = native(role, data)
                (rc, out, _), = ck.qbatch(c, qemu, *guest[role], [data], cap=8192, area=8)
                need(rc == len(answer) and answer == out == target, "paired arithmetic")
                trace.extend(answer)
            need(native(role, wire + b"!", 2) == b"" and
                 ck.qbatch(c, qemu, *guest[role], [wire + b"!"], cap=8192, area=8) ==
                 [(ck.REFUSED, b"", 1)], "malformed batch")
        need(len(normal) == 1932*8 and digest(normal[:-8]) == row.EXPECTED and
             digest(normal) == row.WITH_CONTROL and len(extended) == 3072*8, "all rows")
        results[key] = (normal, extended)
    need(results["wide"] == results["direct"] and
         digest(extended) == "05099f09edb0a153da00f890c8b23c0b528644de18b40ed1a9e4e5a18cfbc66b", "all answers")

    # A private, explicit comparison only. Measure file and text size
    # independently. Exclude the wrong-rounding control from decisions.
    metrics = {}
    for metric in ("x64_elf", "a64_text", "a64_elf"):
        sizes = [sum(edit["sizes"][metric][i] for edit in edits if edit["index"] != 42)
                 for i in range(2)]
        metrics[metric] = dict(wide=sizes[0], direct=sizes[1],
                               prefer="direct" if sizes[1] < sizes[0] else "wide")
    return dict(schema="hia.width_division.v1", qemu_linux_user="10.2.1",
                z3=z.get_version_string(), physical_device=False, changed=edits,
                source_sha256=SOURCE, baseline_trace=author.TRACE, direct_trace=TRACE,
                programs=42, controls=1, unchanged=38, scalar_proofs=43, checked_cast_bounds=3,
                refused_packets_per_adapter_and_isa=5, malformed_batches_per_adapter_and_isa=43,
                positive_rows_per_adapter_and_isa=1931, control_rows_per_adapter_and_isa=1,
                extra_rows_per_adapter_and_isa=3072, normal_with_control_sha256=row.WITH_CONTROL,
                extra_sha256=digest(extended), four_changed_programs=metrics,
                throughput_measured=False, applied=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", required=True, type=Path)
    parser.add_argument("--reverse", required=True, type=Path)
    args = parser.parse_args()
    need(sys.platform == "linux" and os.uname().machine == "x86_64" and sys.flags.isolated
         and sys.dont_write_bytecode and not sys.flags.optimize and z.get_version_string() == "4.15.4"
         and not any(k.startswith("HEPTA_") for k in os.environ), "clean Linux x86-64 Python -IB")
    driver = HERE / "checked_author.py"
    need(not driver.is_symlink() and digest(driver.read_bytes()) == AUTHOR, "prior driver identity")
    author = SimpleNamespace(**runpy.run_path(str(driver)))
    with TemporaryDirectory(prefix="hia-width-") as folder:
        result = run(Path(folder).resolve(), args.hepta.resolve(strict=True),
                     args.reverse.resolve(strict=True), author)
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
