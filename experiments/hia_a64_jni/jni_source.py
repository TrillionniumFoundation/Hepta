"""Static authoring for the fixed Android single-symbol HIA shared linker."""
from __future__ import annotations
import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/"hia_a64_leaf")]
import leaf_source as leaf
from leaf_source import src,need

# Reuse the bounded ELF and instruction reader of the Linux single-export
# linker. Both input forms retain their entire original combine function.
ENTRY = leaf.LINK.split("    fill_range(o, 0, 66160, 0)")[0].replace("length(o) < 66160","length(o) < 2048")
ORDINARY = "def ordinary("+leaf.LINK.split("def ordinary(")[1].split("def headers(")[0]
SHARED = """
    fill_range(o, 0, 2048, 0)
    extent = size + 32
    dyn = (624 + extent + 7) & 0xfffffffffffffff8
    tables = dyn + 240
    headers(o, tables, dyn, extent)
    dynamic(o, dyn)
    strings(o, dyn + 160)
    entry(o)
    i = 0
    while i < size:
        store(o, 656 + i, byte(s, 64 + i))
        i = i + 1
    sections(o, tables, dyn, extent)
    return tables + 576

def segment(o:mutbuf, p:u64, tag:u64, file:u64, addr:u64, used:u64, mem:u64, align:u64) -> u64:
    store_word(o, p, tag)
    store_word(o, p + 8, file)
    store_word(o, p + 16, addr)
    store_word(o, p + 24, addr)
    store_word(o, p + 32, used)
    store_word(o, p + 40, mem)
    store_word(o, p + 48, align)
    return 0

def headers(o:mutbuf, tables:u64, dyn:u64, extent:u64) -> u64:
    store_word(o, 0, 0x10102464c457f)
    store_word(o, 16, 0x100b70003)
    store_word(o, 32, 64)
    store_word(o, 40, tables)
    store_word(o, 48, 0x38004000000000)
    store_word(o, 56, 0x8000900400007)
    segment(o, 64, 0x400000006, 64, 64, 392, 392, 8)
    segment(o, 120, 0x400000001, 0, 0, 616, 616, 16384)
    segment(o, 176, 0x500000001, 624, 17008, extent, extent, 16384)
    segment(o, 232, 0x600000001, dyn, dyn + 32768, 160, 16384 - dyn, 16384)
    segment(o, 288, 0x600000002, dyn, dyn + 32768, 160, 160, 8)
    segment(o, 344, 0x46474e552, dyn, dyn + 32768, 160, 16384 - dyn, 1)
    segment(o, 400, 0x66474e551, 0, 0, 0, 0, 0)
    return 0

def dynamic(o:mutbuf, dyn:u64) -> u64:
    store_word(o, 480, 0x5001200000001)
    store_word(o, 488, 17008)
    store_word(o, 496, 28)
    store_word(o, 504, 0x100000001)
    store_word(o, 512, 0x1a00000001)
    store_word(o, 520, 0x402000000000000)
    store_word(o, 528, 0xc6f848fb00000001)
    store_word(o, 536, 0x200000002)
    store_word(o, 544, 0x100000000)
    store_word(o, dyn, 14)
    store_word(o, dyn + 8, 39)
    store_word(o, dyn + 16, 30)
    store_word(o, dyn + 24, 8)
    store_word(o, dyn + 32, 0x6ffffffb)
    store_word(o, dyn + 40, 1)
    store_word(o, dyn + 48, 6)
    store_word(o, dyn + 56, 456)
    store_word(o, dyn + 64, 11)
    store_word(o, dyn + 72, 24)
    store_word(o, dyn + 80, 5)
    store_word(o, dyn + 88, 560)
    store_word(o, dyn + 96, 10)
    store_word(o, dyn + 104, 56)
    store_word(o, dyn + 112, 0x6ffffef5)
    store_word(o, dyn + 120, 504)
    store_word(o, dyn + 128, 4)
    store_word(o, dyn + 136, 536)
    return 0

def entry(o:mutbuf) -> u64:
    index = 0
    while index < 6:
        word = 0x2a0003e0 | ((index + 2) << 16) | index
        obj_put(o, 624 + index * 4, word, 4)
        index = index + 1
    obj_put(o, 648, 0x14000000 | ((656 - 648) >> 2), 4)
    return 0

def sections(o:mutbuf, at:u64, dyn:u64, extent:u64) -> u64:
    obj_section(o, at + 64, 1, 11, 2, 456, 48, 4, 1, 8, 24)
    store_word(o, at + 80, 456)
    obj_section(o, at + 128, 9, 0x6ffffff6, 2, 504, 32, 1, 0, 8, 0)
    store_word(o, at + 144, 504)
    obj_section(o, at + 192, 19, 5, 2, 536, 24, 1, 0, 4, 4)
    store_word(o, at + 208, 536)
    obj_section(o, at + 256, 25, 3, 2, 560, 56, 0, 0, 1, 0)
    store_word(o, at + 272, 560)
    obj_section(o, at + 320, 33, 1, 6, 624, extent, 0, 0, 16, 0)
    store_word(o, at + 336, 17008)
    obj_section(o, at + 384, 39, 6, 3, dyn, 160, 4, 0, 8, 16)
    store_word(o, at + 400, dyn + 32768)
    obj_section(o, at + 448, 48, 8, 3, dyn + 160, 16384 - dyn - 160, 0, 0, 1, 0)
    store_word(o, at + 464, dyn + 32928)
    obj_section(o, at + 512, 63, 3, 0, dyn + 160, 73, 0, 0, 1, 0)
    return 0
"""


def strings():
    dyn = b"\0Java_org_hepta_hia_HiaCombine_combine\0libhiacombine.so\0"
    names = b"\0.dynsym\0.gnu.hash\0.hash\0.dynstr\0.text\0.dynamic\0.relro_padding\0.shstrtab\0"
    need((len(dyn),len(names))==(56,73),"fixed dynamic and section names")
    lines = ["def strings(o:mutbuf, pos:u64) -> u64:"]
    for base,raw in (("560",dyn),("pos",names)):
        for i in range(0,len(raw),8):
            word = int.from_bytes(raw[i:i+8],"little")
            lines.append(f"    store_word(o, {base} + {i}, {word})")
    return "\n".join(lines+["    return 0",""])


def assembly():
    nodes = [*ast.parse(ENTRY+SHARED+ORDINARY+leaf.COMMON+strings()).body,*leaf.elf_helpers()]
    text = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])))
    return src.compact(src.cold.author.source(text=text,module="selfhost_exec"))


if __name__=="__main__":
    sys.stdout.buffer.write(assembly())
