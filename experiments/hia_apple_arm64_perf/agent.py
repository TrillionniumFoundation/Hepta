# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author an explicit, fixed-shape HIAREG01 strength reduction and counted-loop recipe."""
from pathlib import Path
import sys


PLAN = [
    0x2a0003e9, 0x2b010129, 0x2a0003ea, 0x6b01014a, 0x4a0a0129,
    "literal", 0x1b0b7d29, 0x2b000129, 0x4a010129, 0x2a0903e0,
]
FUSED = [0x0b010009, 0x4b01000a, 0x4a0a0129, "shifted", 0x0b000129, 0x4a010120]
RET = 0xd65f03c0


def word_pair(a, b):
    if isinstance(a, int) and isinstance(b, int):
        return str(a | (b << 32))
    return f"{a} | ({b} << 32)"


def pair_stores(words):
    return "\n".join(f"        store_word(o,{320+4*i},{word_pair(a,b)})"
                     for i, (a, b) in enumerate_pairs(words))


def enumerate_pairs(words):
    for i in range(0, len(words), 2):
        yield i, words[i:i+2]


def program(body):
    # step(data,index) and hot(seed,count). w2 carries the loop bound.
    # The input step has already been checked to leave the counter and bound intact.
    prefix = [0x2a0103e2, 0x52800001, 0x34000002 | ((len(body)+4) << 5)]
    again = 0x54000003 | (((-len(body)-2) & 0x7ffff) << 5)
    return body + [RET] + prefix + body + [0x11000421, 0x6b02003f, again, RET]


def generate(root):
    sys.path[:0] = [str(root/"experiments/hia_a64_self"), str(root)]
    from author import source
    code = """
def main(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) != 56 or length(o) < 480:
        return INVALID
    mode = load_word(s,0)
    if mode > 1:
        return INVALID
    literal = load_word(s,24) >> 32
    if (literal & 0xffe0001f) != 0x5280000b:
        return INVALID
    factor = (literal >> 5) & 65535
    shift = 1
    while shift <= 4 and factor != (1 << shift)+1:
        shift = shift+1
    if shift > 4:
        return INVALID
    shifted = 0x0b090129 | (shift << 10)
"""
    for i, (a, b) in enumerate_pairs(PLAN+[RET, 0]):
        code += f"    if load_word(s,{8+4*i}) != ({word_pair(a,b)}):\n        return INVALID\n"
    code += """
    fill_range(o,0,480,0)
    split = 44
    size = 112
    if mode == 0:
""" + pair_stores(program(PLAN)) + """
    else:
        split = 28
        size = 80
""" + pair_stores(program(FUSED)) + """
    table = size+320
    strings = table+32
    store_word(o,0,0x0100000cfeedfacf)
    store_word(o,8,1 << 32)
    store_word(o,16,4 | (280 << 32))
    store_word(o,32,25 | (152 << 32))
    store_word(o,64,size)
    store_word(o,72,320)
    store_word(o,80,size)
    store_word(o,88,7 | (7 << 32))
    store_word(o,96,1)
    store_word(o,104,0x747865745f5f)
    store_word(o,120,0x545845545f5f)
    store_word(o,144,size)
    store_word(o,152,320 | (4 << 32))
    store_word(o,160,table)
    store_word(o,168,0x80000400)
    store_word(o,184,50 | (24 << 32))
    store_word(o,192,1 | (13 << 48))
    store_word(o,208,2 | (24 << 32))
    store_word(o,216,table | (2 << 32))
    store_word(o,224,strings | (16 << 32))
    store_word(o,232,11 | (80 << 32))
    store_word(o,248,2 << 32)
    store_word(o,256,2)
    store_word(o,table,1 | (15 << 32) | (1 << 40))
    store_word(o,table+16,7 | (15 << 32) | (1 << 40))
    store_word(o,table+24,split)
    store_word(o,strings,0x5f00706574735f00)
    store_word(o,strings+8,0x746f68)
    return strings+16
"""
    return source(text=code, module="m5_agent")


if __name__ == "__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
