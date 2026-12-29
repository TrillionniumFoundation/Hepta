# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare the private raw HIA CLI with earlier ARM64 products. No service is launched."""
import argparse
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import shutil
from struct import iter_unpack, unpack_from
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import z3 as z


HERE = Path(__file__).resolve().parent
CLI = "experiments/hia_a64_cli/"
HELPER = "72eaa0990ff15a5abdb086116f1c7230f69fcec3b5861543e76a36298f348258"
SCHEDULE = "74f310789b10214d8f244aa4ec0b505ffe8bb38f820a26b5da01cbd41706e536"
SUBJECTS = "c2232286905ebf91795d99512c2557f3ccd3565f2f1c19b036bc7c822940c60c"
CASES = "7d97662908ffec8ed73d0d8f12140ada368da9051b6700f5a409b8d5588de5da"
AUTHOR = "c87bb61c552615b968aa9bdf181ec220c373f24f7ccc0e9458cab9e85c745788"
SOURCE = "bf9a36263df5f69a0dd2e392af052fdae1ba328e455e56c0e1e5166f3dc58771"
EDITED = "a189cc198413ce166eed4225c8192670fe646cf2e5b607a687622336ec97a243"
COMPILER = "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
REVERSE = "5f8a39332db45618e267a36dab9a9f80f41416a55e65443a8e5887e2de51c8de"
EDITOR = "2020a7f427d021d279d1895b94a8cc6eeadb1f3a71493300e331cd90c8fb904e"
TRACE = "3ec8afcad62e5a3fe26962300df9648f81562d64043f60047e2676b54ca5797d"
PLANS = "5a4c37512bdb872aad9d6d9156094227819e35f2347cd8d7331d47d2bfd72bb0"
RESTORE = {
    "edit1": "95e1da83fc1f5920ac07e0649de7673fd4013a8c5cc036053a4fe1a6c30072a2",
    "edit2": "4005561033eb9cb1f61ac5a348644f399fb8ca0d71b5e6d63f2c7396f00498a4",
    "edit3": "4005561033eb9cb1f61ac5a348644f399fb8ca0d71b5e6d63f2c7396f00498a4",
    "rollback": "e4ea135cda9d515bff66193e7acf2dfb9bf5111998d770d2280fab0888088df4",
    "restored": "f7297cd68687f432b5a62e339fa725084631c5735e7e88d50882cb7417b76d43",
}
MOVE, OTHER = 0xaa0003e9, 0x91000009


def need(value, reason):
    if not value:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def changed(raw):
    match = ('{"value":%d}' % MOVE).encode()
    need(raw.count(match) == 1, "unique transfer constant")
    return raw.replace(match, ('{"value":%d}' % OTHER).encode())


def body(blob):
    end, = unpack_from("<Q", blob, 96)
    need(blob[:6] == b"\x7fELF\x02\x01" and blob[18:20] == b"\xb7\0"
         and 8192 < end <= len(blob) and end % 4 == 0, "ELF64 AArch64 text extent")
    return blob[8192:end]


def compare_moves(a, b):
    # Both inputs have the same compiler source. Only the encoding of
    # the transfer after a call can differ in their generated bodies.
    old = iter_unpack("<I", body(a))
    new = iter_unpack("<I", body(b))
    changes = [(x, y) for (x,), (y,) in zip(old, new, strict=True) if x != y]
    need(changes and set(changes) == {(MOVE, OTHER)}, "instruction substitutions")
    return len(changes)


def prove_move():
    # ORR X9, XZR, X0 and ADD X9, X0, #0. Neither writes flags.
    need((MOVE >> 24, (MOVE >> 16) & 255, (MOVE >> 10) & 63, (MOVE >> 5) & 31, MOVE & 31)
         == (0xaa, 0, 0, 31, 9), "ORR fields")
    need((OTHER >> 22, (OTHER >> 10) & 4095, (OTHER >> 5) & 31, OTHER & 31)
         == (0x244, 0, 0, 9), "ADD fields")
    x = z.BitVec("call_return", 64)
    q = z.Solver()
    q.add((x | 0) != x + ((OTHER >> 10) & 4095))
    need(q.check() == z.unsat, "register equivalence")
    q = z.Solver()
    q.add((x | 0) != x + 1)
    need(q.check() == z.sat, "changed immediate")
    return dict(equivalence="unsat", changed_immediate="sat")


def historical_sources(c, root, subjects):
    sources, _, _, _, _, totals = c.fixtures(root)
    raw = {"role-"+name: src for name, src in sources.items()}
    raw["partition"] = c.read(root, "experiments/hia_native_partition/partition.hepta",
                              subjects["partition"][1])
    for name in ("arm64_scalar_packet", "arm64_scalar_lowering", "arm64_object_container",
                 "arm64_encoding", "selfhost"):
        raw[name] = c.read(root, "examples/hia_bootstrap/"+name+".hepta", subjects[name][1])

    # Reproduce just the frozen echo source. Read its literal from the
    # schedule without loading the device runner or its imports.
    data = c.read(root, CLI+"cli_cases.py", CASES)
    mirror, = (node.value.value for node in ast.parse(data).body
               if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
               and node.targets[0].id == "MIRROR" and isinstance(node.value, ast.Constant))
    path = "experiments/hia_a64_self/author.py"
    c.read(root, path, AUTHOR)
    raw["echo"] = runpy.run_path(str(root / path))["source"](text=mirror, module="native64_echo")
    cli = c.read(root, CLI+"cli.hepta", subjects["restored"][1])
    for label in RESTORE:
        raw[label] = changed(cli) if label.startswith("edit") else cli
    need(len(raw) == 74 and raw.keys() == subjects.keys(), "coverage")
    return raw, totals


def summarize(records, expected):
    data = "".join(f"{k} {digest(v[0])} {len(v[1])} {digest(v[1])}\n"
                   for k, v in sorted(records.items())).encode()
    need(digest(data) == expected, "trace")
    return dict(count=len(records), input_bytes=sum(len(row[0]) for row in records.values()),
                output_bytes=sum(len(row[1]) for row in records.values()), trace=expected)


def run(c, tmp, root, work):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program

    qemu = shutil.which("qemu-aarch64", path="/usr/bin:/bin") or shutil.which(
        "qemu-aarch64-static", path="/usr/bin:/bin")
    need(qemu and c.process([qemu, "--version"], b"", 0, tmp).startswith(
        b"qemu-aarch64 version 10.2.1"), "QEMU AArch64 10.2.1 required")
    subjects = json.loads(c.read(root, CLI+"subjects.json", SUBJECTS))
    jobs = json.loads(c.read(root, CLI+"tasks.json", SCHEDULE))
    old, totals = historical_sources(c, root, subjects)
    src = c.read(work, "build/checked.hepta", SOURCE)
    mod = changed(src)
    need(digest(mod) == EDITED and sum(i != j for i, j in zip(src.splitlines(), mod.splitlines(),
         strict=True)) == 1, "one source change")

    def copied(key, pin):
        exe = c.read(work, key, pin)
        return c.private_image(tmp, key.replace("/", "-"), exe, pin)

    def a64(tool, payload):
        return c.process([qemu, tool], payload, 0, tmp)

    def x64(tool, payload):
        return c.process([tool], payload, 0, tmp)

    cross = copied("arm/cross", subjects["selfhost"][6])
    compiler = copied("x64/compiler", COMPILER)
    reverse = copied("x64/reverse", REVERSE)
    k3 = copied("arm/k3", RESTORE["restored"])
    editor_input = mod.replace(b" native64_cli\n", b" selfhost_exec\n", 1)
    need(digest(editor_input) == "539e434a68a75e7d7e89eafab82fba084b6adf21d4d691e9e90048c44aa1db83",
         "edited executable profile")
    for raw in (src, mod, editor_input):
        assemble_program(raw)
    native_editor = x64(compiler, editor_input)
    need(a64(cross, editor_input) == native_editor, "two builds of edited cross compiler")
    editor = c.private_image(tmp, "editor", native_editor, EDITOR)
    # Check the Core and complete input identity before each compilation.
    for name, raw in old.items():
        size, pin, core = subjects[name][:3]
        need(len(raw) == size and digest(raw) == pin and assemble_program(raw).sha256 == core,
             name + " source and Core")

    records = {}

    def cycle(prefix, base, edit, pins, start):
        generated = {}
        last = start
        for label in RESTORE:
            payload = edit if label.startswith("edit") else base
            other = editor if label in ("edit2", "edit3", "rollback") else reverse
            result = a64(last, payload)
            need(x64(other, payload) == result and digest(result) == pins[label],
                 prefix + " " + label)
            last = c.private_image(tmp, prefix + "-" + label, result, pins[label])
            generated[label] = result
            if prefix == "original":
                records[label] = (payload, result)
        need(generated["edit2"] == generated["edit3"] and
             len(set(generated.values())) == 4, "fixed point and restoration")
        first = compare_moves(generated["edit1"], generated["edit2"])
        second = compare_moves(generated["restored"], generated["rollback"])
        need(first == second, "restored transfer count")
        return last, dict(transfer_sites=first, distinct_images=4, hashes=pins)

    original = {name: subjects[name][6] for name in RESTORE}
    _, original_report = cycle("original", old["restored"], old["edit1"], original, k3)
    restored, update_report = cycle("checked", src, mod, RESTORE, k3)
    need(restored.read_bytes() == k3.read_bytes(), "restored checked compiler")

    # Compile every ordinary subject with the restored checked version.
    # Launch only the pinned planner and compiler tools.
    for name, raw in old.items():
        if name in RESTORE:
            continue
        result = a64(restored, raw)
        need(result == x64(reverse, raw), name + " two compilers")
        records[name] = (raw, result)
    for name, (raw, result) in records.items():
        meta = subjects[name]
        text = body(result)
        need(raw == old[name] and [len(text), digest(text), len(result), digest(result)] == meta[3:],
             name + " historical image")
    builds = summarize(records, TRACE)
    builds["text_bytes"] = sum(len(body(v[1])) for v in records.values())
    arm_plan = c.private_image(tmp, "plan-arm", records["partition"][1], subjects["partition"][6])
    x_plan, = (j for j in jobs if j[0] == "x86-partition")
    partition = old["partition"]
    executable = x64(compiler, partition)
    need(len(executable) == x_plan[7] and a64(cross, partition) == executable,
         "planner cross build")
    host_plan = c.private_image(tmp, "plan-host", executable, x_plan[8])
    plans = {}
    for name, tool, size, pin, cap, rc, status, n, expected, plain in jobs:
        if not name.startswith("plan-"):
            continue
        data = b"\x04" + old["role-" + name[5:]]
        need(name not in plans and tool == "partition" and size == len(data) and pin == digest(data)
             and cap == rc == 0 and status == n and plain == 1, name + " plan request")
        result = a64(arm_plan, data)
        need(len(result) == n and digest(result) == expected and x64(host_plan, data) == result,
             name + " planner disagreement")
        plans[name] = (data, result)
    need(len(plans) == 62, "plans")
    return dict(schema="hia.checked_cli_corpus.v1", qemu_linux_user="10.2.1",
                z3=z.get_version_string(), move=prove_move(), original=original_report,
                checked=update_report, builds=builds, retained_role_totals=totals,
                partition=summarize(plans, PLANS), service_executions=0, physical_device=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", required=True, type=Path)
    parser.add_argument("--checked", required=True, type=Path)
    args = parser.parse_args()
    need(sys.platform == "linux" and os.uname().machine == "x86_64" and sys.flags.isolated
         and sys.dont_write_bytecode and not sys.flags.optimize and z.get_version_string() == "4.15.4"
         and not any(k.startswith("HEPTA_") for k in os.environ), "clean Linux x86-64 Python -IB")
    helper = HERE / "reverse_corpus.py"
    need(not helper.is_symlink() and digest(helper.read_bytes()) == HELPER, "helper identity")
    c = SimpleNamespace(**runpy.run_path(str(helper)))
    with TemporaryDirectory(prefix="hia-cli-") as folder:
        result = run(c, Path(folder).resolve(), args.hepta.resolve(strict=True),
                     args.checked.resolve(strict=True))
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
