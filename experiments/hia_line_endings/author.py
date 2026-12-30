# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reproduce the HIA v1 wire change using the original development author and Core checker."""
from hashlib import sha256
from pathlib import Path
import sys

ORIGINAL = "108b845a17cd806dffd77b5ff692f6b7bfd123ac792c11e194745adefd9b7855"
AUTHOR = "3ccfadf231358b057276659cdbbdc9c08b795d5d064eafc2d7782387bed223be"
BUILDER = "46ec42b4a400628d05f3058c2826a3cfa77f5a20ab66f74025584a1b07f1c5ce"
SOURCE = "ef9a3980d0025299bddd42739472308ac8fea8a5c4cc0a233432a376d0bb09ad"

OLD = """            append(o, w, byte(s, start))
            start = start + 1"""
NEW = """            ch = byte(s, start)
            if ch == 13:
                start = start + 1
                if start == end or byte(s, start) != 10:
                    store_word(w, 8, 4294967295)
                    return 0
                ch = 10
            append(o, w, ch)
            start = start + 1"""


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def checked(path, pin):
    raw = path.read_bytes()
    require(path.is_file() and not path.is_symlink() and digest(raw) == pin, "unexpected " + path.name)
    return raw


def generate(root):
    checked(root / "tools/generate_hia_assembly_v2_frontend.py", AUTHOR)
    checked(root / "tools/generate_hia_selfhost.py", BUILDER)
    original = checked(root / "examples/hia_bootstrap/assembly_v2_frontend.hepta", SOURCE)
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from tools import generate_hia_assembly_v2_frontend as author

    def flat(doc):
        raw = render_assembly(doc).encode().replace(b" assembly_v2_frontend\n", b" pipeline_native\n", 1)
        return raw

    old = author.document()
    require(render_assembly(old).encode() == original and digest(flat(old)) == ORIGINAL, "normalizer baseline")
    before = author.SOURCE
    require(before.count(OLD) == 1 and OLD in before.split("def copy(", 1)[1], "unexpected copy routine")
    try:
        author.SOURCE = before.replace(OLD, NEW)
        new = author.document()
    finally:
        author.SOURCE = before
    require(len(new["functions"]) == len(old["functions"]) == 21 and
            [f["name"] for f, g in zip(new["functions"], old["functions"]) if f != g] == ["f18"],
            "expected exactly one changed HIA function")
    output = flat(new)
    require(render_assembly(assemble_program(output)).encode() == output, "Core round trip")
    return output


if __name__ == "__main__":
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:
        raise SystemExit("use python -IB author.py HEPTA_ROOT")
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
