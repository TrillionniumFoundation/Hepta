"""Author an opt-in ARM64 generator for the 3 MiB workspace entry."""
from __future__ import annotations

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"hia_a64_status")]
import status_source as status
from status_source import src, need

# Keep the entry's input and output buffers and its status convention.
# x4 points to 0x820000. A 3 MiB length in x5 needs at least 0xb20000.
# The ELF RW allocation ends at 0xc40000, preserving the existing slack.
def statements():
    rows = status.statements()
    original = ("movk", 5, 1, 16)
    need(rows.count(original) == 1, "one f0 workspace argument")
    rows[rows.index(original)] = ("movk", 5, 1, 48)
    return rows


def runtime():
    rows = statements()
    labels = [d for op,d,_,_ in rows if op == "label"]
    need(len(labels) == len(set(labels)), "startup labels")
    body = ["def runtime(o:mutbuf, w:mutbuf) -> u64:"]
    for op,d,a,b in rows:
        if op in ("label","jump","call"):
            d = labels.index(d)
        else:
            need(d != 18, "platform register")
        need(all(type(x) is int and 0 <= x < 65536 for x in (d,a,b)), "startup fields")
        packed = (src.cold.TAGS.index(op)<<48)|(d<<32)|(a<<16)|b
        body.append(f"    ins(o, w, {packed})")
    return ast.parse("\n".join([*body,"    return 0"])).body


def assembly():
    tail = src.cold.START[src.cold.START.index("    used = 8192 + m"):]
    field = "store_word(buf, 160, 0x540000)"
    need(tail.count(field) == 1, "one RW memory extent")
    entry = src.ENTRY + tail.replace(field, "store_word(buf, 160, 0x740000)")
    nodes = [*ast.parse(entry).body,*ast.parse(src.compose.MAIN).body[1:3],
             *src.frontend_nodes(),*src.reader_nodes(),*src.compiler_nodes(),
             *ast.parse(src.cold.ASSEMBLE).body,*runtime()]
    need(len(nodes) == len({n.name for n in nodes}) <= 192,"bounded profile")
    code = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])))
    return src.compact(src.cold.author.source(text=code,module="selfhost_exec"))


if __name__ == "__main__":
    sys.stdout.buffer.write(assembly())
