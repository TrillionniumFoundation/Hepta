# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Read back the three command calls and each actual signed command body."""
from pathlib import Path
import json
import re
from struct import unpack_from
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from alias import digest, need, pinned, tool
from model import TEXT, STUBS, DATA


def inspect(kit):
    lean = pinned(HERE/"Command.lean", "44e62dd1d0a61ccefd11dd245a850c09b6f54537e8707cb5852d7446edc24914")
    literal = lean.decode().split("def rows : ",1)[1].split("def callOK",1)[0]
    rows = [[int(n,0) for n in rec] for rec in re.findall(r"\((\d+), (0x[0-9a-f]+), (\d+)\)", literal)]
    table = json.loads((HERE/"entry.json").read_bytes())
    objdump = subprocess.check_output(["xcrun","--find","llvm-objdump"]).decode().strip()
    recorded = json.loads((HERE/"build.json").read_bytes())
    totals = {}
    for key, record in recorded["tools"].items():
        cmd = tool(kit, "hia-"+key)
        signed = cmd.read_bytes()
        prefix = list(unpack_from("<53I", signed, TEXT))
        need(prefix == table, "startup bytes")
        calls = []
        for i, word in enumerate(prefix):
            if word>>26 == 37:
                pc = TEXT+4*i
                dest = pc+4*(((word & 0x3ffffff)^0x2000000)-0x2000000)
                calls.append([pc,word,dest])
        start = TEXT+4*len(prefix)
        end = start+record["length"]
        need(len(rows) == 3 and rows == calls and [c[2] for c in calls] == [STUBS,start,STUBS+12], "BL")
        need(end <= STUBS and unpack_from("<Q",signed,216)[0] == end-TEXT, "text range")
        need(digest(signed[start:end]) == record["text"], "text digest")
        # ADRP x28 for the first page of the zero-filled storage.
        page = prefix[6]
        rel = (((page>>5) & 0x7ffff)<<2) | ((page>>29)&3)
        need(page & 0x9f00001f == 0x9000001c and TEXT+(rel<<12) == DATA, "storage")
        lines = subprocess.check_output([objdump,"-d","--no-show-raw-insn",cmd],timeout=60)
        need(not re.search(rb"\b[wx]18\b|<unknown>|\t(?:svc|blr|udf|hvc|smc|\.\w+)\b",lines), "register or opcode")
        pos = TEXT
        for addr, op, tail in re.findall(rb"(?m)^([a-f0-9]+):\s+(\S+)(.*)$",lines):
            need(int(addr,16) == (1<<32)+pos,"complete disassembly")
            if start <= pos < end:
                need(not re.search(rb"\b[wx](?:19|2[0-8])\b",tail), "non-volatile registers")
            if op == b"br":
                need(pos in (STUBS+8,STUBS+20) and tail.strip() == b"x16","stubs")
            if op == b"ret":
                need(not tail.strip(),"return register")
            pos += 4
            if pos == end:
                pos = STUBS
        need(pos == STUBS+24,"last instruction")
        totals[key] = record["length"]//4
    need(set(totals) == {"frontend","coff","bind","check"},"command set")
    return dict(calls=rows, module_instructions=totals, library_stubs=2, startup_words=len(table))


if __name__ == "__main__":
    print(json.dumps(inspect(Path(sys.argv[1]).resolve(strict=True)),indent=2,sort_keys=True))
