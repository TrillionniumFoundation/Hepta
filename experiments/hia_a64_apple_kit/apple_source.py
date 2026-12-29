"""Author a bounded HIA ELF-object reader, Mach-O writer and single-member Darwin archive writer."""
from __future__ import annotations

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/"hia_a64_leaf")]
import leaf_source as leaf
from leaf_source import ex, src, need

# Reuse the ordinary and register-only instruction validators. Require
# exact ELF object bytes after a 16 byte, little endian platform prefix.
def reader():
    source = leaf.LINK.split("    fill_range(o, 0, 66160, 0)")[0]
    for before,after in [
        ("length(o) < 66160","length(o) < 1024"),
        ("    m = length(s)","""    if length(s) < 16:
        return INVALID
    platform = load_word(s, 0)
    mode = load_word(s, 8)
    if (platform != 1 and platform != 2 and platform != 7) or mode > 1:
        return INVALID
    m = length(s) - 16"""),
        ("load_word(s, m - 352)","load_word(s, m - 336)"),
        ("byte(s, 67 + at)","byte(s, 83 + at)"),
        ("load_word(s, i)","load_word(s, i + 16)"),
    ]:
        need(source.count(before)==1,"object reader anchor")
        source = source.replace(before,after)
    return source


EMIT = """
    fill_range(o, 0, 1024, 0)
    obj_macho(w, o, 7, size)
    obj_put(o, 192, platform, 4)
    obj_put(o, 196, choose(platform == 1, 13, 16) << 16, 4)
    total = obj_macho_size(7, size)
    if mode == 0:
        return total
    return archive(o, total)

def archive(o:mutbuf, total:u64) -> u64:
    payload = (total + 7) & 0xfffffffffffffff8
    i = total
    while i > 0:
        i = i - 1
        store(o, 184 + i, byte(o, i))
    fill_range(o, 184 + total, payload - total, 10)
    fill_range(o, 0, 184, 0)
    archive_constants(o)
    decimal(o, 160, 12 + payload)
    return 184 + payload

def decimal(o:mutbuf, start:u64, amount:u64) -> u64:
    hundreds = 0
    units = amount
    while units >= 100:
        hundreds = hundreds + 1
        units = units - 100
    tens = 0
    while units >= 10:
        tens = tens + 1
        units = units - 10
    store(o, start, hundreds + 48)
    store(o, start + 1, tens + 48)
    store(o, start + 2, units + 48)
    return 0
"""


def constants():
    # Each ar header uses BSD #1/12 names. The one ranlib entry points
    # at the object member header (112), with _combine\0 at strx zero.
    begin = b"!<arch>\n"
    head = b"#1/12           0           0     0     "
    head += b"0       44        "+bytes([96,10])
    toc = b"__.SYMDEF"+bytes(3)+bytes.fromhex("08000000 00000000 70000000 09000000")
    toc += b"_combine"+bytes(8)
    member = b"#1/12           0           0     0     100644            "+bytes([96,10])
    prefix = begin+head+toc+member+b"combine.o"+bytes(3)
    need(len(prefix)==184 and prefix[112:117]==b"#1/12" and prefix[160:170]==b" "*10,"Darwin headers")
    lines = ["def archive_constants(o:mutbuf) -> u64:"]
    for i in range(0,len(prefix),8):
        word = int.from_bytes(prefix[i:i+8],"little")
        if word:
            lines.append(f"    store_word(o, {i}, {word})")
    return "\n".join(lines+["    return 0",""])


def assembly():
    original = "def ordinary("+leaf.LINK.split("def ordinary(")[1].split("def headers(")[0]
    text = ex.container.SOURCE.replace("8 + destination + at","destination + at").replace(
        "put(o, 8 + at, value, size)","put(o, at, value, size)")
    chosen = {"elf_size","elf","copy","field","section","section_names","put","macho","macho_size"}
    nodes = [*ast.parse(reader()+EMIT+original+leaf.COMMON+constants()).body,*ex.helpers(text,chosen,"obj_")]
    code = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])))
    return src.compact(src.cold.author.source(text=code,module="selfhost_exec"))


if __name__=="__main__":
    sys.stdout.buffer.write(assembly())
