# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Optional, deterministic regeneration from the existing HIA scalar flow writer."""
from hashlib import sha256
from pathlib import Path
import ast
import runpy
import sys

PROLOGUE=r'''
def prologue(w:mutbuf, o:mutbuf, block:u64) -> u64:
    # Entry RSP is 8 modulo 16. 576 bytes of frame data and 8 of alignment.
    ins(o, 3, 0xec8148)
    ins(o, 4, 584)
    p = child(w, field(w, block, K_params))
    i = 0
    while p != NONE:
        if i >= 6:
            put(o, ERROR, 1)
            return 0
        if i < 4:
            reg = (0x09080201 >> (8 * i)) & 255
            memory(o, 1, reg, slot_id(o, p))
        else:
            # Incoming a4/a5 after the return address and the 32-byte home area.
            ins(o, 3, 0x24848b)
            ins(o, 4, 584 + 8 * (i + 1))
            memory(o, 1, 0, slot_id(o, p))
        i = i + 1
        p = next_node(w, p)
    return 0
'''

FINISH=r'''
    if relocate(o, count(w, blocks)) == 0:
        return BAD
    fill_range(o, 0, 16384, 0)
    i = 0
    while i < end - CODE:
        store(o, 144 + i, byte(o, CODE + i))
        i = i + 1
    return coff(o, w, name, i)
'''

COFF=r'''
def coff(o:mutbuf, w:mutbuf, name:u64, extent:u64) -> u32:
    xdata = (144 + extent + 3) & 0xfffffffffffffffc
    pdata = xdata + 8
    fix = pdata + 12
    symbols = fix + 30
    table = symbols + 36
    section(o, 20, 0x747865742e, 144, extent, 0, 0, 0x60500020)
    section(o, 60, 0x61746164782e, xdata, 8, 0, 0, 0x40300040)
    section(o, 100, 0x61746164702e, pdata, 12, fix, 3, 0x40300040)
    # UNWIND_INFO v1, seven-byte prologue, UWOP_ALLOC_LARGE, size / 8 = 73.
    store_word(o, xdata, 0x0049010700020701)
    store_word(o, pdata + 4, extent)
    coff_fix(o, fix, 0, 0)
    coff_fix(o, fix + 10, 4, 0)
    coff_fix(o, fix + 20, 8, 1)
    store_word(o, 0, 0x38664)
    store_word(o, 8, symbols | (2 << 32))
    target = symbols
    string_size = 4
    size = count(w, name)
    if size > 8:
        store_word(o, symbols, 4 << 32)
        target = table + 4
        string_size = size + 5
    store_word(o, table, string_size)
    write_name(o, w, name, target)
    store_word(o, symbols + 8, (1 << 32) | (32 << 48))
    store(o, symbols + 16, 2)
    store_word(o, symbols + 18, 0x415441445755)
    store_word(o, symbols + 26, 2 << 32)
    store(o, symbols + 34, 3)
    return table + string_size

def section(o:mutbuf, at:u64, name:u64, offset:u64, size:u64, reloc:u64, count:u64, flags:u64) -> u64:
    store_word(o, at, name)
    store_word(o, at + 16, size | (offset << 32))
    store_word(o, at + 24, reloc)
    store_word(o, at + 32, count | (flags << 32))
    return 0

def coff_fix(o:mutbuf, at:u64, offset:u64, symbol:u64) -> u64:
    store_word(o, at, offset | (symbol << 32))
    store(o, at + 8, 3)
    return 0
'''


class X64(ast.NodeTransformer):
    """Choose x86 branches at author time. No unused targets in the command."""
    def visit_If(self,node):
        self.generic_visit(node)
        if ast.unparse(node.test) in {"x != 0","get(o, X64) != 0"}:
            return node.body
        return node

    def visit_Call(self,node):
        self.generic_visit(node)
        if node.func.id=="choose" and ast.unparse(node.args[0]) in {"x != 0","get(o, X64) != 0"}:
            return node.args[1]
        return node


def generate(root):
    path=root/"experiments/hia_portable_flow/author.py"
    if sha256(path.read_bytes()).hexdigest() not in {
        "2534e7008cb6aee63e4f7bf3b3048e6ef556a6eff3ef2a5375074a9919a62883",
        "0610eced71ed16ca00f52b2c08571a7e9284059df3c3cdada48c7388252ad185",
    }:
        raise ValueError("flow author changed")
    # prologue, epilogue, target dispatch and output format are the only changes
    # in lowering. Consume exactly the raw Core JSON, with no target prefix.
    author=runpy.run_path(str(path))["author"]
    body=author.__globals__["BODY"]
    body=body[:body.index("    if length(s) <= 8")] + (
        "    if length(s) == 0 or length(s) > 65536 or length(o) < 1048576:\n        return BAD\n"
    ) + body[body.index("    if widen(core_admission("):]
    body=body[:body.index("    if target != X86")] + FINISH + body[body.index("\ndef index_graph("):]
    body=body[:body.index("\ndef prologue(")] + PROLOGUE + body[body.index("\ndef lower("):]
    body=body[:body.index("\ndef elf(")] + COFF
    for old,new in (("put(o, X64, choose(target == X86, 1, 0))","put(o, X64, 1)"),
                    ("ins(o, 4, 576)","ins(o, 4, 584)")):
        if body.count(old)!=1:
            raise ValueError("unexpected author text")
        body=body.replace(old,new)
    body=body[:body.index("\ndef aop(")] + body[body.index("\ndef xop("):]
    body=body.replace("    x = get(o, X64)\n","").replace("    put(o, X64, 1)\n","")
    trimmed=ast.unparse(X64().visit(ast.parse(body)))
    if "X64" in trimmed or "aop(" in trimmed:
        raise ValueError("unhandled target")
    author.__globals__["BODY"]=trimmed
    prefix=author()
    core=(root/"examples/hia_bootstrap/core_admission.hepta").read_text()
    return prefix+core.split("\n",1)[1].replace("fn f0(","fn f76(",1)


if __name__=="__main__":
    sys.stdout.write(generate(Path(sys.argv[1]).resolve(strict=True)))
