"""Author an independent five-result private-call selfhost compiler in HIA.

Keep the existing public ABI, flat executable, seed and production profile
unchanged. This explicit variant is itself a normal HIA source file. It uses
the same IR builder and optimizer as the default authoring driver.
"""
from __future__ import annotations

import ast
from collections import Counter
from pathlib import Path
import re

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as base


ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "examples/hia_bootstrap/selfhost_five.hepta"
RESULT_BASE = 1040576
RETURN_BASE = RESULT_BASE + 5*16
FRAME_FIXED = 608
ORIGINS = 272


def source_program():
    # Function record layout is unchanged except for the result metadata.
    # [192,232) holds types, [240,264) holds the original identifier,
    # [264,272) is its entry block, [272,312) holds parameter provenance.
    # Do not consume the final word of the 320-byte record.
    if not (base.FSTRIDE == 320 and ORIGINS + 5*8 <= base.FSTRIDE-8
            and base.RAX_POSITION+8 == RESULT_BASE and RETURN_BASE+5*8 < 1048568
            and FRAME_FIXED % 16 == 0 and 512+5*16 <= FRAME_FIXED):
        raise ValueError("five-result workspace layout")
    source = base.source_program()
    # Edit only the output vector accesses, not the opcode table or other
    # words sharing the numeric constants. Count every edit as a drift check.
    vector = re.compile(r"\b(get|put)\(w, (296|304|312|320|328|336|400)\b")
    counts = Counter()
    def shift(match):
        original = int(match.group(2))
        counts[original] += 1
        at = RETURN_BASE if original==400 else RESULT_BASE + original-296
        return match.group(1)+"(w, "+str(at)
    source = vector.sub(shift,source)
    if counts != Counter({296:8,304:7,312:2,320:2,328:1,336:1,400:2}):
        raise ValueError("unexpected result accesses "+str(counts))
    for old,new,total in (
            ("if count >= 3:", "if count >= 5:",2),
            ("base + 216 + ", "base + "+str(ORIGINS)+" + ",3),
            ("+ 2) * 16 + 576", "+ 2) * 16 + "+str(FRAME_FIXED),1)):
        if source.count(old)!=total:
            raise ValueError("five-result authoring input drift "+old)
        source = source.replace(old,new)
    return wide_blocks(source)


def wide_blocks(source):
    """Extend only internal CFG edges. Each block keeps its original 320 bytes.

    Six 32-byte arrays occupy [32,224): variable low, variable high, type,
    root, parent and origin. The first three are written only by the parser,
    the last three only by incoming capability transfer. Forward targets
    can receive their state before their own parameter list has been read.
    """
    if (base.BSTRIDE != 320 or base.BBASE != 45056 or base.BBASE+1536*320 != base.VBASE
            or base.ARGS+32*8 > base.FIXBASE or 32*16 != 512):
        raise ValueError("32-input block workspace layout")
    def edit(old,new,n=1):
        nonlocal source
        if source.count(old)!=n:
            raise ValueError("block authoring input drift "+old)
        source = source.replace(old,new)

    edit("if count >= 16:", "if count >= 32 or (count >= 16 and (signature == 1 or state_get32(w, 96) == get(w, base + 264))):")
    edit("if n >= 16:", "if n >= 32 or (n >= 16 and is_edge != 1):")
    bb = "45056 + state_get32(w, 88) * 320"
    edit(f"put(w, {bb} + 32 + count * 16, v)",
         f"store(w, {bb} + 32 + count, v & 255)\n                store(w, {bb} + 64 + count, v >> 8)")
    edit(f"put(w, {bb} + 40 + count * 16, t)",f"store(w, {bb} + 96 + count, t)")
    for idx,n in (("i",2),("root",1),("parent",1)):
        edit(f"get(w, bb + 32 + {idx} * 16)",
             f"(byte(w, bb + 32 + {idx}) | (byte(w, bb + 64 + {idx}) << 8))",n)
        edit(f"get(w, bb + 40 + {idx} * 16)", f"byte(w, bb + 96 + {idx})",7 if idx=="i" else 1)
    edit("while i < 16:", "while i < 32:",3)
    edit("packed = i | (i << 4)", "packed = i | (i << 5)")
    edit("store(w, bb + 304 + i, packed)",
         "store(w, bb + 128 + i, packed & 31)\n            store(w, bb + 160 + i, packed >> 5)")
    edit("930576 + state_get32(w, 88) * 16 + i", "bb + 192 + i",2)
    edit("packed = byte(w, bb + 304 + i)\n            root = packed & 15\n            parent = packed >> 4",
         "root = byte(w, bb + 128 + i)\n            parent = byte(w, bb + 160 + i)")
    edit("    return 16\n","    return 32\n")
    edit("packed = root | (parent << 4)","packed = root | (parent << 5)")
    # No source graph is updated while transferring the destination.
    # Compute and compare each slot from the same immutable predecessor.
    edit("""        store(w, 926464 + i, packed)
        i = i + 1
    i = 0
    while i < 32:
        packed = byte(w, 926464 + i)
        origin = 0
        if i < n:
            origin = byte(w, 928528 + get(w, 569344 + i * 8))""",
         """            origin = byte(w, 928528 + v)
        else:
            origin = 0""")
    dest = "45056 + bid * 320"
    edit("930576 + bid * 16 + i", f"{dest} + 192 + i",2)
    edit(f"byte(w, {dest} + 304 + i)",
         f"(byte(w, {dest} + 128 + i) | (byte(w, {dest} + 160 + i) << 5))")
    edit(f"store(w, {dest} + 304 + i, packed)",
         f"store(w, {dest} + 128 + i, packed & 31)\n            store(w, {dest} + 160 + i, packed >> 5)")
    return source


def document():
    nodes = ast.parse(source_program()).body
    names = base._source_function_names(nodes)
    signatures = {n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total = base.total_scalar_functions(nodes)
    functions = []
    for n in nodes:
        b = base.Builder(n,names,signatures,total)
        b.statements(n.body)
        functions.append({"name":names[n.name],"params":[b.param(v) for v in b.params],
                          "returns":[b.returns],"effects":["read","write","trap"],
                          "entry":"b0","blocks":b.blocks})
    doc = {"schema":base.AUTHORING_SCHEMA,"module":"selfhost_five","functions":functions}
    return base.fold_authoring_constants(base.compact_authoring_cfg(doc))


if __name__=="__main__":
    PATH.write_text(render_assembly(document()),encoding="utf-8")
    print(PATH.name,PATH.stat().st_size)
