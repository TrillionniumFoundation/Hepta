# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent Clang assembler reference. Normal boot never invokes it."""
from pathlib import Path
import json
from struct import unpack_from
import subprocess
import sys
import shutil

HERE = Path(__file__).resolve().parent
STUBS, TEXT = 0x680000-64,16384


def need(ok,info):
    if not ok:
        raise ValueError(info)


def assembly(lengths):
    src = (HERE/"entry.S").read_text()
    for i, n in enumerate(lengths):
        src += f"\n_hia_mod{i:02d}:\n    .space {n}\n"
    src += f"\n    .org {STUBS-TEXT}\nLread:\n    adrp x16, 4096\n    ldr x16,[x16]\n    br x16\n"
    src += "Lwrite:\n    adrp x16, 4096\n    ldr x16,[x16,#8]\n    br x16\n"
    raw = subprocess.check_output([shutil.which("clang-21") or "clang", "--target=aarch64-linux-gnu", "-c", "-x", "assembler",
                                   "-", "-o", "-"], input=src.encode())
    table, = unpack_from("<Q", raw, 40)
    all_rows = [unpack_from("<IIQQQQIIQQ", raw, table+i*64) for i in range(unpack_from("<H", raw, 60)[0])]
    need(not any(r[1] in (4,9) for r in all_rows), "unresolved relocation")
    row, = [r for r in all_rows if r[1:3] == (1,6)]
    return raw[row[4]:row[4]+row[5]]


def reference():
    # Put each module entry at a distinct sentinel just after the bridge.
    src = (HERE/"entry.S").read_text()
    n = sum(1 for line in src.splitlines() if line.startswith("    "))
    data = assembly([4]*23)
    words = unpack_from(f"<{n}I", data)
    result = []
    for i, word in enumerate(words):
        to = i+(word & 0x3ffffff)
        if word >> 26 == 37 and n <= to < n+23:
            result.append(str(to-n))
        else:
            result.append(word)
    need(sorted(set(w for w in result if isinstance(w, str))) == ["0","17","18","19","2","20","21","22"], "module calls")
    return result


if __name__ == "__main__":
    print(json.dumps(reference(), separators=(",", ":")))
