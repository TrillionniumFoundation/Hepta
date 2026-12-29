# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Keep authored checked casts through HIAWRD01, row adaptation and both Linux backends."""
import argparse
import copy
from hashlib import sha256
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
CHECKS = "96ecdf21e9c6e8b17e6732c10bc522cebcec026378f0f58f3f209b05f41d7ea1"
ROWS = "9b60bbf8f6cb5605ed8804868ea7319323d1466050b62080d47d74f75e603b63"
BASE = "36058ecdf23431ca5967819314751f84a94f00f19d947fefefb25b82792f032a"
DELTA = "faa0add9e639f2b8fa1d1d853643ffd9401b5776cf1c5b574e96f44ee24e492b"
SOURCE = "6f86564ed9986ef1be84ec262654cf5eba21e3bc0f6334be89297586b2dd6aa8"
X64 = "001c9162ace996d4fab186828bc28dad6c1db2a45566e67cf928d5f0c3c5256e"
A64 = "f32569ccfda79cfe6e42ccaa8ac871f537e18cd3c0da3e802d34f51e36ef3d43"
TRACE = "6385fac9564265b5938104cd046f8aaef5084fd5a023b1b46705e7c11f331de6"
MANIFEST = "d33cadfcdaf83526fc7fa51275c522868c94c8c8dd28204e5ec54d066f839e93"
CHANGED = {0: b"v14", 1: b"v8", 42: b"v14"}


def need(value, why):
    if not value:
        raise ValueError(why)


def digest(raw):
    return sha256(raw).hexdigest()


def load_helper(name, pin):
    path = HERE / name
    need(path.is_file() and not path.is_symlink() and digest(path.read_bytes()) == pin, name)
    return SimpleNamespace(**runpy.run_path(str(path)))


def fixtures(root, row):
    tools = load_helper("run_products.py", row.BASE)
    pin, module = tools.pinned, tools.module
    locks = json.loads(pin(HERE / "rows_expected.json", row.PINS))
    cold = module("bootstrap_cold.py", tools.COLD)
    base = module("bootstrap_word.py", cold["BASE"])
    pins = json.loads(pin(HERE / "bootstrap_cold_pins.json", cold["PINS"]))
    sys.path.insert(0, str(root))
    module("bootstrap_reference.py", base["REFERENCE"])
    _, _, workload = cold["inputs"](root, base, pins)
    front, writer, arm, _, _, _ = workload
    items, _ = tools.fixtures(root, front, writer)
    corpus = [s.encode("ascii") for _, s, _, _ in items]
    return corpus, list(tools.cases(items)), locks, writer, arm


def adapter(c):
    text = c.read(HERE, "word_adapter.hepta", BASE)
    patch = c.read(HERE, "checked_adapter.diff", DELTA)
    chunks = re.split(rb"(?m)^@@ -\d+,\d+ \+\d+,\d+ @@ fn f\d+\n", patch)[1:]
    need(len(chunks) == 3, "adapter changes")
    for chunk in chunks:
        lines = chunk.splitlines(keepends=True)
        old = b"".join(line[1:] for line in lines if not line.startswith(b"+"))
        new = b"".join(line[1:] for line in lines if not line.startswith(b"-"))
        need(text.count(old) == 1, "adapter context")
        text = text.replace(old, new)
    need(digest(text) == SOURCE, "adapter identity")
    return text


def guest_text(image):
    (extent,) = unpack_from("<Q", image, 96)
    need(8192 < extent <= len(image), "ELF extent")
    return image[8192:extent]


def prove_range(row, current):
    # Interpret the actual f1 prefix up to its unique checked cast,
    # asking for the untruncated operand. No executable or Core edits.
    fn = copy.deepcopy(current.as_dict()["functions"][1])
    block, = fn["blocks"]
    (index,) = [i for i, op in enumerate(block["ops"]) if
                op["op"] == "int.cast" and op["attrs"]["mode"] == "checked"]
    op = block["ops"][index]
    need(op["out"][0]["type"] == "u8" and len(op["args"]) == 1, "unsigned byte")
    block["term"]["values"] = op["args"]
    block["ops"] = block["ops"][:index]
    x, start = z.BitVec("input", 32), z.BitVec("row_start", 64)
    value, faults = row.scalar(z, fn, [z.ZeroExt(32, x)], start)
    need(value.size() == 32, "untruncated width")
    s = z.Solver()
    s.add(z.ULE(start, 8 * 1023), z.Or(z.UGT(value, 255), *faults))
    return row.check(z, s, "unsat")


def run(tmp, root, rev):
    ck = load_helper("checked_cast.py", CHECKS)
    c = load_helper("reverse_corpus.py", ck.HELPER)
    row = load_helper("run_rows.py", ROWS)
    inputs, specs, locks, writer, arm = fixtures(root, row)
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    qemu = shutil.which("qemu-aarch64", path="/usr/bin:/bin") or shutil.which(
        "qemu-aarch64-static", path="/usr/bin:/bin")
    need(qemu and c.process([qemu, "--version"], b"", 0, tmp).startswith(
        b"qemu-aarch64 version 10.2.1"), "QEMU AArch64 10.2.1 required")
    entries = c.read(rev, "products.sha256", MANIFEST).decode("ascii").splitlines()
    pins = {path: value for value, path in (line.split("  ", 1) for line in entries)}
    host, guest = {}, {}

    def image(role, native, a64, xpin, apin):
        host[role] = c.private_image(tmp, "x-" + role, native, xpin)
        guest[role] = (c.private_image(tmp, "a-" + role, a64, apin), guest_text(a64))

    for role in ("normalizer", "indenter", "frontend"):
        x, a = "x64/" + role, "arm/" + role
        image(role, c.read(rev, x, pins[x]), c.read(rev, a, pins[a]), pins[x], pins[a])
    for role in ("compiler", "reverse"):
        path = "x64/" + role
        host[role] = c.private_image(tmp, role, c.read(rev, path, pins[path]), pins[path])

    def native(role, data, rc=0):
        return c.process([host[role]], data, rc, tmp)

    def paired(role, items, reject=False):
        cap, area = {"frontend": (8192, 4096), "adapter": (32768, 4096)}.get(role, (c.CAP, c.CAP))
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
    source = adapter(c)
    verified = assemble_program(source)
    compact, = paired("normalizer", [source])
    canonical, = paired("indenter", [compact])
    need(render_assembly(verified).encode("ascii") == canonical, "adapter Core")
    a64_product, = paired("checked", [ck.frame(canonical)])
    image("adapter", native("compiler", compact), a64_product, X64, A64)
    negative = [inputs[0].replace(b"const 65280", b"const 0"),
                inputs[1].replace(b"const 255", b"const 511")]
    malformed = paired("frontend", negative)
    need([digest(packet) for packet in malformed] == [
        "0229be0032c0dc7c116a196cf3755ac4c77c0bcfc49f8b91f6b15f7544ea8d12",
        "96ecad5c31b66dd029e08f74b55c2befe704837a82688919ed4c780b830b0abe"], "controls")
    paired("adapter", malformed, reject=True)

    packets = paired("frontend", inputs)
    adapted = paired("adapter", packets)
    compact = paired("normalizer", adapted)
    raw = paired("indenter", compact)
    machines = paired("checked", [ck.frame(r) for r in raw])
    x64 = [native("compiler", s) for s in compact]
    paths = zip(inputs, packets, adapted, compact, raw, x64, machines, strict=True)
    trace = digest("".join("".join(map(digest, path)) + "\n" for path in paths).encode())
    # Pre-execution identity gate for all generated arithmetic images.
    need(len(inputs) == 43 and trace == TRACE, "all source and executable commitments")

    def marker(a, b, step):
        need(len(a) <= len(b), "splice length")
        for pos in range(0, len(a), step):
            if a[pos:pos+step] != b[pos:pos+step]:
                return pos
        raise ValueError("expected a changed operation")

    tasks, edits = [], []
    for i, ((name, core, widths, values), lock) in enumerate(zip(specs, locks, strict=True)):
        width, = set(widths)
        stride = 8 * len(widths)
        need(name == lock["name"] and i == lock["index"] and len(values) == lock["cases"] and
             digest(inputs[i]) == lock["source_sha256"] and
             packets[i] == writer["serialize"](core), "word input")
        actual = assemble_program(adapted[i])
        need(render_assembly(actual).encode("ascii") == raw[i], "row program Core")
        baseline = adapted[i]
        if i in CHANGED:
            # Prove that the checked guard is always satisfied in this exact
            # program before reusing the existing wrap equivalence check.
            need(widths and width == 32 and stride == 8, "range proof input")
            bound = prove_range(row, actual)
            key = b'int.cast(' + CHANGED[i] + b') {"mode":"checked"}'
            need(adapted[i].count(key) == 1, "checked site")
            baseline = adapted[i].replace(key, key.replace(b"checked", b"wrap"))
            earlier = render_assembly(assemble_program(baseline)).encode("ascii")
            need(digest(earlier) == lock["canonical_sha256"] and
                 raw[i] == earlier.replace(key.replace(b"checked", b"wrap"), key), "one canonical edit")
            before = [native("reverse", ck.frame(earlier, j, old=True)) for j in range(4)]
            after = paired("checked", [ck.frame(raw[i], j) for j in range(4)])
            need(digest(before[0]) == lock["executable_sha256"] and after[0] == machines[i]
                 and before[2] == guest_text(before[0]) and after[2] == guest_text(after[0]),
                 "checked guest body")
            sites = {"text_site": marker(before[2], after[2], 4),
                     "packet_site": marker(before[1], after[1], 8)}
            proof = ck.prove(before, after, 8, sites, name)
            need(digest(x64[i]) != lock["x64_sha256"] and digest(machines[i]) != lock["executable_sha256"],
                 "new guarded images")
            edits.append(dict(index=i, name=name, range_proof=bound, machine_guard=proof,
                              source_sha256=digest(adapted[i]), x64_sha256=digest(x64[i]),
                              arm_sha256=digest(machines[i])))
        else:
            need(digest(x64[i]) == lock["x64_sha256"] and digest(machines[i]) == lock["executable_sha256"]
                 and digest(compact[i]) == lock["compact_sha256"] and
                 digest(raw[i]) == lock["canonical_sha256"], "unrelated program changed")
        need(digest(baseline) == lock["batch_source_sha256"], "prior row source")
        previous = SimpleNamespace(doc=assemble_program(baseline).as_dict())
        row.prove(z, arm, core, previous, stride, width, specs[0][1] if i == 42 else None)
        wire = b"".join(pack("<Q", x) for args, _ in values for x in args)
        expected = b"".join(pack("<Q", result) for _, result in values)
        need(len(wire) == stride * len(values) and digest(wire) == lock["request_sha256"]
             and digest(expected) == lock["returned_sha256"], "fixed arithmetic")
        tasks.append((wire, expected))
    need(len(tasks) == 43 and len(edits) == 3, "workload coverage")

    observed = bytearray()
    for i, (wire, expected) in enumerate(tasks):
        role = "row" + str(i)
        # The aggregate TRACE above binds these exact per-image digests before execution.
        image(role, x64[i], machines[i], digest(x64[i]), digest(machines[i]))
        answer = native(role, wire)
        (rc, data, _), = ck.qbatch(c, qemu, *guest[role], [wire], cap=8192, area=8)
        need(rc == len(answer) and answer == data == expected, "arithmetic result")
        observed.extend(answer)
        need(native(role, wire+b"!", 2) == b"", "native malformed batch")
        need(ck.qbatch(c, qemu, *guest[role], [wire+b"!"], cap=8192, area=8) ==
             [(ck.REFUSED, b"", 1)], "guest malformed batch")
    need(digest(observed[:-8]) == row.EXPECTED and digest(observed) == row.WITH_CONTROL,
         "ordered outputs")
    need(len(observed) == 1932*8 and unpack_from("<Q", observed, 16) == (1,)
         and unpack_from("<Q", observed, len(observed)-8) == (0,), "32640 control")
    return dict(schema="hia.a64_checked_author.v1", physical_device=False,
                source_sha256=SOURCE, core_sha256=verified.sha256,
                qemu_linux_user="10.2.1", z3=z.get_version_string(),
                trace_sha256=trace, programs=42, controls=1, scalar_proofs=43,
                changed=edits, unchanged_products_per_isa=40,
                malformed_rows_per_isa=43, rejected_packets_per_isa=2,
                rows_per_isa=1931, witness_per_isa=1,
                output_sha256=digest(observed[:-8]), with_control_sha256=digest(observed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", required=True, type=Path)
    parser.add_argument("--reverse", required=True, type=Path)
    args = parser.parse_args()
    need(sys.platform == "linux" and os.uname().machine == "x86_64" and sys.flags.isolated and
         sys.dont_write_bytecode and not sys.flags.optimize and z.get_version_string() == "4.15.4"
         and not any(k.startswith("HEPTA_") for k in os.environ), "clean Linux x86-64 Python -IB")
    with TemporaryDirectory(prefix="hia-author-") as folder:
        report = run(Path(folder).resolve(), args.hepta.resolve(strict=True), args.reverse.resolve(strict=True))
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
