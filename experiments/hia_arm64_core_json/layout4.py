# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Expand only the CLI's two private mutable buffers in the generated HIA source."""
from hashlib import sha256
import difflib
import inspect
from pathlib import Path
import sys
from types import SimpleNamespace

PINS = {
    "oracle.py": "3d13108819682e11c8863756098dc2f947f61b9319575d00371b691b2f362198",
    "extend.py": "1ae12d1ae283c1111cc74a668687a70de2c2c22a46cd072f39dff7befc9a10a2",
    "anchor.S": "4e027ed8798708360b23d430484f4dd6c13f1b447dc26a14af55be83bbc5dd1a",
    "result.jsonl": "bccb4b96002c5418bd3cb95cc5cb07977761613a3c58830b80f4661b5987db12",
    "new.hepta": "b81d15e97584ca4e89da7808913b2cb69905265f7af052eee024758240b18256",
    "g3": "faf0dfc09d695c875735c3205fb4ac0043b318c3680c5451b19c640d8e2149aa",
}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def pin(path, wanted):
    raw = path.read_bytes()
    need(digest(raw) == wanted, ("digest", path))
    return raw


def setup(root, region):
    for name, wanted in PINS.items():
        pin(region/name, wanted)
    sys.path.insert(0, str(region))
    import extend
    import oracle
    g, cli = extend.setup(root)
    return extend, oracle.model(root), cli


def source(root, region, extend, cli):
    base = pin(region/"new.hepta", PINS["new.hepta"])
    # Preserve the input and all offsets within the image and the stack.
    # Update movk chunks for x25/x26 capacity, fill extents, work address
    # in both original and readback phases, and both checked guard ends.
    rows = cli.program()
    updates = [
        (197, 25, 16, 64), (199, 26, 16, 64),
        (231, 1, 16, 64), (245, 1, 16, 64),
        (243, 0, 146, 194), (253, 23, 146, 194), (416, 0, 146, 194),
        (408, 1, 145, 193), (425, 1, 162, 258),
    ]
    for index, rd, old, new in updates:
        need(rows[index] == ("movk", rd, 1, old), ("layout", index))
        rows[index] = ("movk", rd, 1, new)
    # Keep the launcher's original input and size limit, but initialize the
    # two mutable buffers with zero as in the previous Linux JSON pipeline.
    for i in (258, 439):
        need(rows[i] == ("movz", 2, 0, 165), "output fill")
        rows[i] = ("movz", 2, 0, 0)

    def program(sparse=False):
        need(not sparse, "sparse")
        return rows

    cold = SimpleNamespace(**vars(cli.cold))
    cold.START = cold.START.replace("0x540000", "0xb40000")
    derived = SimpleNamespace(**vars(cli))
    derived.source = cli.bind(cli.source, program=program, cold=cold)
    generate = cli.bind(extend.source, setup=lambda r: (extend.setup(r)[0], derived))
    raw = generate(root)
    old = base.splitlines(keepends=True)
    new = raw.splitlines(keepends=True)
    delta = difflib.diff_bytes(difflib.unified_diff, old, new, b"new.hepta", b"json4.hepta")
    return raw, b"".join(delta)


def image4(cli, body):
    # Recompute addresses and guard sizes from a region description
    # independent of the embedded constants and row numbers above.
    spec = cli.observer
    size = 4 << 20
    work = spec.OUTPUT + size + 65536
    need(work == 0xc20000 and work + size + 64 <= spec.STATE + 0xb40000,
         "private layout")

    def revised(fn, substitutions, **changes):
        text = inspect.getsource(fn)
        for old, new in substitutions:
            need(text.count(old) == 1, ("template", old))
            text = text.replace(old, new)
        scope = dict(fn.__globals__, **changes)
        exec(text, scope)
        return scope[fn.__name__]
    observer = revised(spec.program, [
        ("imm(1, MAX+64)", "imm(1, (MAX if dest == 21 else size)+64)"),
        ("imm(1, base+MAX+64)", "imm(1, base+(MAX if start == 21 else size)+64)"),
        ("    imm(2, 0xa5)\n    call(\"fill\")", "    imm(2, 0)\n    call(\"fill\")"),
        ("    imm(2, 0xa5)\n    call(\"same\")", "    imm(2, 0)\n    call(\"same\")"),
    ], size=size, WORK=work)
    program = revised(cli.program, [
        ("imm(25,MAX)", "imm(25,size)"),
        ("imm(26,MAX)", "imm(26,size)"),
    ], observer=SimpleNamespace(program=observer), size=size)
    start = SimpleNamespace(program=program, START=spec.START, TEXT=spec.TEXT)
    entry = cli.bind(cli.layout.entry, observer=start)
    expected = revised(cli.layout.expected, [
        ("0, 0x540000, 65536", "0, 0xb40000, 65536"),
        ("rw_bytes=0x540000", "rw_bytes=0xb40000"),
    ], entry=entry)
    return expected(body)[0]


if __name__ == "__main__":
    root, region = (Path(s).resolve(strict=True) for s in sys.argv[1:])
    extend, _, cli = setup(root, region)
    sys.stdout.buffer.write(source(root, region, extend, cli)[1])
