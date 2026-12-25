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
