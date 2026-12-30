# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent model for the restricted Darwin length-returning command profile."""
import importlib.util
import json
from pathlib import Path
from struct import unpack_from
import subprocess
import sys

HERE = Path(__file__).resolve().parent
GOT = 0xc8000
DATA = GOT+0x4000
STUBS = GOT-64
TEXT = 0x4000


def need(test, what):
    if not test:
        raise ValueError(what)


def layout(older):
    # Load a private copy to keep the compiler's larger layout unchanged.
    spec = importlib.util.spec_from_file_location("command_mach", older/"mach.py")
    mach = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mach)
    mach.GOT, mach.DATA, mach.STUBS, mach.WORK = GOT, DATA, STUBS, 4 << 20
    return mach


def bridge():
    src = (HERE/"entry.S").read_text()
    size = 4*sum(line.startswith("    ") for line in src.splitlines())
    src += f"\nLf0:\n    .space 4\n    .org {STUBS-TEXT}\n"
    src += "Lread:\n    adrp x16,4096\n    ldr x16,[x16]\n    br x16\n"
    src += "Lwrite:\n    adrp x16,4096\n    ldr x16,[x16,#8]\n    br x16\n"
    raw = subprocess.check_output(["clang-21","--target=aarch64-linux-gnu","-c","-x","assembler",
                                   "-","-o","-"], input=src.encode())
    at, = unpack_from("<Q", raw, 40)
    sections = [unpack_from("<IIQQQQIIQQ", raw, at+i*64)
                for i in range(unpack_from("<H", raw, 60)[0])]
    need(not any(s[1] in (4,9) for s in sections), "unresolved relocations")
    row, = [s for s in sections if s[1:3] == (1,6)]
    data = raw[row[4]:row[4]+size]
    return list(unpack_from(f"<{size//4}I", data))


def model(mach, code):
    words = json.loads((HERE/"entry.json").read_bytes())
    # The generic layout reference puts the first module immediately after the wrapper.
    raw = mach.image(words, [code]+[b""]*10)
    return raw


if __name__ == "__main__":
    print(json.dumps(bridge(), separators=(",",":")))
