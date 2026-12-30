# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Larger intermediate records for this experiment only. Keep both original arenas."""
import re

DEPTH = 160400
CORE = 1474560
MAP = 10485760
META = 13107200
FIX = 13172736
IMAGE = 13959168
CALL = 15007744


def nodes(x):
    if type(x) is dict:
        return 1+sum(map(nodes,x.values()))
    if type(x) is list:
        return 1+sum(map(nodes,x))
    return 1


def room(c,program):
    n = nodes(program.as_dict())
    slots = 1 << (3*DEPTH-1).bit_length()
    c.need(n <= DEPTH and len(program.canonical_bytes) <= CORE,"intermediate")
    c.need(128+24*slots+4096*40+120*DEPTH <= 32<<20,"ownership arena")
    c.need(64+56*DEPTH+CORE <= MAP and MAP+16*DEPTH <= META,"decode and slots")
    c.need(META+65536 == FIX and IMAGE+(1<<20) == CALL and CALL+8*DEPTH <= 16<<20,"positions")
    return n


def extend(c,stream):
    parts = re.split(rb"(?<=\n)(?=hia-asm\.v1 )",stream)
    c.need(len(parts) == 9,"modules")
    lines = parts[5].splitlines(keepends=True)
    changes = []
    for i,line in enumerate(lines):
        match = re.search(rb'const\(\) \{"value":([0-9]+)\}',line)
        if not match:
            continue
        value = int(match[1])
        if i == 19:
            c.need(value == 1048576,"Core size")
            new = CORE
        elif i == 40:
            c.need(value == 112000,"nodes")
            new = DEPTH
        elif i in (207,217,228,544,1189):
            c.need(value == 8388608,"map")
            new = MAP
        elif 10485760 <= value <= 10485808:
            new = META + (value-10485760)
        elif value in (10551296,11534336,12582912):
            new = {10551296:FIX,11534336:IMAGE,12582912:CALL}[value]
        else:
            continue
        lines[i] = line[:match.start(1)]+str(new).encode()+line[match.end(1):]
        changes.append((i,value,new))
    parts[5] = b"".join(lines)
    # In the assembly-only dispatch branch, the old writer reuses literals
    # also used by the versioner and source assembler. Give just those
    # two uses dedicated constants. No other branch is redirected.
    lines = parts[8].splitlines(keepends=True)
    # Keep the dense numeric register order used in this boot module.
    end = lines.index(b"end\n",1249)
    def adjust(match):
        k = int(match[1])
        return b"v"+str(k+int(k>=222)+int(k>=232)).encode()
    for j in range(1249,end):
        lines[j] = re.sub(rb"\bv(\d+)\b",adjust,lines[j])
    for row,key,old,new in [(1249,"v222","v69",0xd2a00003 | (23<<5)),
                            (1259,"v233","v182",0x7140001f | ((CORE//4096)<<10))]:
        c.need((","+old+")").encode() in lines[row],"frontend capacity")
        var = key.encode()
        lines[row] = b"  "+var+b':u64 = const() {"value":'+str(new).encode()+b"}\n"+lines[row].replace(
            b","+old.encode()+b")",b","+var+b")")
        changes.append((row,old,new))
    parts[8] = b"".join(lines)
    return b"".join(parts),changes
