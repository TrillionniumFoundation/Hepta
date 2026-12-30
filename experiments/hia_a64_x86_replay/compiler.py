"""Construct one opt-in HIA source variant over the pinned wide profile."""

import hashlib
import re
import runpy
import sys


def need(value, why):
    if not value:
        raise ValueError(why)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def checked(raw, expected, label):
    need(digest(raw) == expected, f"unexpected digest for {label}")
    return raw


def once(text, old, new):
    need(text.count(old) == 1, f"context drift at {old!r}")
    return text.replace(old, new)


def extend(src):
    # Signature and entry records still hold sixteen parameters. Type codes
    # 1 and 5 denote u64 and bool. Neither can carry a capability origin.
    src = once(src, """        if count >= 16:
            return fail(w, 7)""", """        if count >= 16:
            if count >= 18 or signature == 1 or state_get32(w, 96) == get(w, base + 264) or (t != 1 and t != 5):
                return fail(w, 7)""")
    src = once(src, """        if n >= 16:
            return fail(w, 15)""", """        if n >= 16:
            if n >= 18 or is_edge != 1 or (t != 1 and t != 5):
                return fail(w, 15)""")

    # Pack block-local pairs as little-endian (u32 id, u32 type).
    # No changes to the 320-byte stride, successor IDs or loan metadata.
    for old, new, field in ((32, 32, "v"), (40, 36, "t")):
        base = "1048576 + state_get32(w, 88) * 320"
        src = once(src, f"put(w, {base} + {old} + count * 16, {field})",
                   f"state_put32(w, {base} + {new} + count * 8, {field})")

    def load(m):
        offset = 32 if m[1] == "32" else 36
        return f"state_get32(w, bb + {offset} + {m[2]} * 8)"

    src, count = re.subn(r"get\(w, bb \+ (32|40) \+ (i|root|parent) \* 16\)", load, src)
    need(count == 13, "block descriptor readers")
    # define() zeroes each origin. Only the first 16 slots can hold resources.
    return once(src, """    while i < count:
        v = state_get32(w, bb + 32 + i * 8)""", """    while i < count and i < 16:
        v = state_get32(w, bb + 32 + i * 8)""")


def generate(root):
    for name, witness in {
        "tools/generate_hia_selfhost.py": "46ec42b4a400628d05f3058c2826a3cfa77f5a20ab66f74025584a1b07f1c5ce",
        "tools/hia_selfhost_cli.py": "b81d8aa2406dde6943ad4ced4743de4f00e90102a830de7b35c6a13411b13730",
        "experiments/hia_wide_direct/generate.py": "d60b88eefcaaa0895b714c933409b28552f94975e4bfd9947e80ba929134f6b3",
        "experiments/hia_partition_next/backend.py": "3999eb74880a7254c42bd35114532a908e3cd52cb4c5a476d9fb1001ab124aaa",
    }.items():
        checked((root / name).read_bytes(), witness, name)
    sys.path.insert(0, str(root))
    from tools import generate_hia_selfhost as author
    from tools.hia_selfhost_cli import _bytes

    profile = runpy.run_path(str(root / "experiments/hia_wide_direct/generate.py"))
    emit = runpy.run_path(str(root / "experiments/hia_partition_next/backend.py"))["emit"]
    original = profile["widen"](profile["entry"](author.source_program(), _bytes))
    checked(original.encode(), "67bc02d72143f9bd0008d0f415d64cbab928a6a43f3360733b8a241e032de9fe", "wide authoring")

    def render(src):
        return once(emit(author, src), b" selfhost\n", b" selfhost_exec\n")

    need(render(original) == (root / "experiments/hia_wide_direct/wide.hepta").read_bytes(), "wide assembly")
    return checked(render(extend(original)), "996db12911427d6fa87a8fc1ceee4ec9395b0191e9422ed0f0f444d87b2c9094",
                   "edge18.hepta")


def diagnostic(source):
    # Only instrument the pinned *old* CLI. On rejection return the
    # compiler's first error, token offset, phase and function counter.
    for rc, output, work in ((499, 489, 490), (550, 540, 541), (577, 567, 568), (733, 723, 724)):
        old = f'  v{rc}:u32 = const() {{"value":4294967295}}\n  ret(v{rc})'
        replacement = ""
        for i, offset in enumerate((40, 104, 48, 64)):
            p = f"x{rc}p{i}"
            replacement += f'  {p}a:usize = const() {{"value":{offset}}}\n'
            replacement += f'  {p}b:u64 = buffer.load.u64.le(v{work},{p}a)\n'
            replacement += f'  {p}c:usize = const() {{"value":{i*8}}}\n'
            replacement += f'  _ = buffer.store.u64.le(v{output},{p}c,{p}b)\n'
        replacement += f'  v{rc}:u32 = const() {{"value":32}}\n  ret(v{rc})'
        source = once(source, old.encode(), replacement.encode())
    return source
