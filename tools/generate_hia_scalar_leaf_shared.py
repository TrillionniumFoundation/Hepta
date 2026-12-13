"""Author the closed HIA leaf ET_DYN owner accepted by the original ELF binder.

The image consumes one complete HIALFV01 producer object. It admits its exact
zero-import, zero-relocation object envelope before writing output, then emits
the original LEAF_LAYOUT section, symbol, lookup, segment and RELRO authorities.
The independent checker remains unchanged and still proves actual final bytes.
"""
from __future__ import annotations

import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_scalar_leaf_protocol import ABI, BAD, MAX_NAME
from tools.generate_hia_scalar_leaf_native import SHSTRINGS, source_program as leaf_source
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

SOURCE_PATH = ROOT / "examples/hia_bootstrap/scalar_leaf_shared.hepta"
INPUT_BYTES = 4096
OUTPUT_BYTES = 16384
WORKSPACE_BYTES = 4096
SECTION_NAMES = (".hash", ".gnu.hash", ".dynsym", ".dynstr", ".text",
                 ".eh_frame", ".dynamic", ".symtab", ".strtab", ".shstrtab")

POLICY = r'''
def link_leaf(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < OUTPUT_BYTES or length(w) < WORKSPACE_BYTES:
        return ABI
    if admit_leaf(s, w) != 1:
        return BAD
    names = 12360 + get(w, 16) + 11
    sections = (names + FINAL_NAMES_SIZE + 7) & 18446744073709551608
    total = sections + 704
    put(w, 24, total)
    put(w, 32, names)
    put(w, 40, sections)
    zero(o, 0, total)
    headers(o, w)
    copy_bytes(s, o, 64, 4096, get(w, 0))
    copy_bytes(s, o, get(w, 8), 561, get(w, 16))
    copy_bytes(s, o, get(w, 8), 12370, get(w, 16))
    symbols(o, w)
    hashes(s, o, w)
    dynamic(o, w)
    final_names(o, names)
    return total

def section_is(s:readbuf, at:u64, name:u64, kind:u64, flags:u64, offset:u64, size:u64, links:u64, align:u64, item:u64) -> u64:
    if word(s, at) != name | (kind << 32) or word(s, at + 8) != flags or word(s, at + 16) != 0:
        return 0
    if word(s, at + 24) != offset or word(s, at + 32) != size or word(s, at + 40) != links:
        return 0
    if word(s, at + 48) != align or word(s, at + 56) != item:
        return 0
    return 1

def zero_span(s:readbuf, first:u64, end:u64) -> u64:
    while first < end:
        if byte(s, first) != 0:
            return 0
        first = first + 1
    return 1

def admit_leaf(s:readbuf, w:mutbuf) -> u64:
    size = length(s)
    if size < 512 or size > INPUT_BYTES:
        return 0
    if word(s, 0) != 282584257676671 or word(s, 8) != 0:
        return 0
    if word(s, 16) != 4299030529 or word(s, 24) != 0 or word(s, 32) != 0:
        return 0
    if word(s, 48) != 274877906944 or word(s, 56) != 1407404952518656:
        return 0
    sections = word(s, 40)
    if sections != size - 448 or (sections & 7) != 0:
        return 0
    if zero_span(s, sections, sections + 64) == 0:
        return 0
    text_size = word(s, sections + 96)
    string_size = word(s, sections + 288)
    if text_size == 0 or text_size > INPUT_BYTES or string_size < 3 or string_size > MAX_NAME + 2:
        return 0
    symbols = (64 + text_size + 7) & 18446744073709551608
    strings = symbols + 72
    names = strings + string_size
    stack = names + OBJECT_NAMES_SIZE
    if ((stack + 7) & 18446744073709551608) != sections:
        return 0
    if section_is(s, sections + 64, 1, 1, 6, 64, text_size, 0, 16, 0) == 0:
        return 0
    if section_is(s, sections + 128, 7, 4, 0, symbols, 0, 4294967299, 8, 24) == 0:
        return 0
    if section_is(s, sections + 192, 18, 2, 0, symbols, 72, 8589934596, 8, 24) == 0:
        return 0
    if section_is(s, sections + 256, 26, 3, 0, strings, string_size, 0, 1, 0) == 0:
        return 0
    if section_is(s, sections + 320, 34, 3, 0, names, OBJECT_NAMES_SIZE, 0, 1, 0) == 0:
        return 0
    if section_is(s, sections + 384, 44, 1, 0, stack, 0, 0, 1, 0) == 0:
        return 0
    if object_names(s, names) == 0 or zero_span(s, 64 + text_size, symbols) == 0 or zero_span(s, stack, sections) == 0:
        return 0
    if zero_span(s, symbols, symbols + 24) == 0:
        return 0
    if word(s, symbols + 24) != 281487861612544 or word(s, symbols + 32) != 0 or word(s, symbols + 40) != 0:
        return 0
    if word(s, symbols + 48) != 281552286121985 or word(s, symbols + 56) != 0 or word(s, symbols + 64) != text_size:
        return 0
    name_size = string_size - 2
    if byte(s, strings) != 0 or byte(s, strings + name_size + 1) != 0:
        return 0
    i = 0
    while i < name_size:
        if name_character(byte(s, strings + 1 + i), choose(i == 0, 1, 0)) == 0:
            return 0
        i = i + 1
    if reserved_name(s, strings + 1, name_size) != 0:
        return 0
    put(w, 0, text_size)
    put(w, 8, strings + 1)
    put(w, 16, name_size)
    return 1
'''

EMISSION = r'''
def copy_bytes(s:readbuf, o:mutbuf, source:u64, target:u64, size:u64) -> u64:
    i = 0
    while i < size:
        store(o, target + i, byte(s, source + i))
        i = i + 1
    return 0

def segment(o:mutbuf, at:u64, kind:u64, flags:u64, offset:u64, size:u64, align:u64) -> u64:
    out_n(o, at, kind, 4)
    out_n(o, at + 4, flags, 4)
    out_word(o, at + 8, offset)
    out_word(o, at + 16, offset)
    out_word(o, at + 24, offset)
    out_word(o, at + 32, size)
    out_word(o, at + 40, size)
    out_word(o, at + 48, align)
    return 0

def final_section(o:mutbuf, at:u64, name:u64, kind:u64, flags:u64, offset:u64, size:u64, link:u64, info:u64, align:u64, item:u64) -> u64:
    out_n(o, at, name, 4)
    out_n(o, at + 4, kind, 4)
    out_word(o, at + 8, flags)
    if flags != 0:
        out_word(o, at + 16, offset)
    out_word(o, at + 24, offset)
    out_word(o, at + 32, size)
    out_n(o, at + 40, link, 4)
    out_n(o, at + 44, info, 4)
    out_word(o, at + 48, align)
    out_word(o, at + 56, item)
    return 0

def headers(o:mutbuf, w:mutbuf) -> u64:
    out_word(o, 0, 282584257676671)
    out_word(o, 16, 4299030531)
    out_word(o, 32, 64)
    out_word(o, 40, get(w, 40))
    out_n(o, 52, 64, 2)
    out_n(o, 54, 56, 2)
    out_n(o, 56, 7, 2)
    out_n(o, 58, 64, 2)
    out_n(o, 60, 11, 2)
    out_n(o, 62, 10, 2)
    segment(o, 64, 1, 4, 0, 562 + get(w, 16), 4096)
    segment(o, 120, 1, 5, 4096, get(w, 0), 4096)
    segment(o, 176, 1, 4, 8192, 0, 4096)
    segment(o, 232, 1, 6, 12144, 144, 4096)
    segment(o, 288, 2, 6, 12144, 144, 8)
    segment(o, 344, 1685382481, 6, 0, 0, 16)
    segment(o, 400, 1685382482, 4, 12144, 144, 1)
    at = get(w, 40)
    final_section(o, at + 64, N_HASH, 5, 2, 456, 20, 3, 0, 4, 4)
    final_section(o, at + 128, N_GNU_HASH, 1879048182, 2, 480, 32, 3, 0, 8, 0)
    final_section(o, at + 192, N_DYNSYM, 11, 2, 512, 48, 4, 1, 8, 24)
    final_section(o, at + 256, N_DYNSTR, 3, 2, 560, get(w, 16) + 2, 0, 0, 1, 0)
    final_section(o, at + 320, N_TEXT, 1, 6, 4096, get(w, 0), 0, 0, 16, 0)
    final_section(o, at + 384, N_EH_FRAME, 1, 2, 8192, 0, 0, 0, 8, 0)
    final_section(o, at + 448, N_DYNAMIC, 6, 3, 12144, 144, 4, 0, 8, 16)
    final_section(o, at + 512, N_SYMTAB, 2, 0, 12288, 72, 9, 2, 8, 24)
    final_section(o, at + 576, N_STRTAB, 3, 0, 12360, get(w, 16) + 11, 0, 0, 1, 0)
    final_section(o, at + 640, N_SHSTRTAB, 3, 0, get(w, 32), FINAL_NAMES_SIZE, 0, 0, 1, 0)
    return 0

def symbols(o:mutbuf, w:mutbuf) -> u64:
    out_n(o, 536, 1, 4)
    out_n(o, 540, 18, 1)
    out_n(o, 542, 5, 2)
    out_word(o, 544, 4096)
    out_word(o, 552, get(w, 0))
    out_n(o, 12312, 1, 4)
    out_n(o, 12316, 1, 1)
    out_n(o, 12318, 7, 2)
    out_word(o, 12320, 12144)
    out_n(o, 12336, 10, 4)
    out_n(o, 12340, 18, 1)
    out_n(o, 12342, 5, 2)
    out_word(o, 12344, 4096)
    out_word(o, 12352, get(w, 0))
    out_word(o, 12361, DYNAMIC_NAME)
    return 0

def hashes(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    out_n(o, 456, 1, 4)
    out_n(o, 460, 2, 4)
    out_n(o, 464, 1, 4)
    out_n(o, 480, 1, 4)
    out_n(o, 484, 1, 4)
    out_n(o, 488, 1, 4)
    out_n(o, 492, 6, 4)
    value = 5381
    i = 0
    while i < get(w, 16):
        value = (value * 33 + byte(s, get(w, 8) + i)) & 4294967295
        i = i + 1
    bloom = (1 << (value & 63)) | (1 << ((value >> 6) & 63))
    out_word(o, 496, bloom)
    out_n(o, 504, 1, 4)
    out_n(o, 508, value | 1, 4)
    return 0

def dynamic(o:mutbuf, w:mutbuf) -> u64:
    out_word(o, 12144, 4)
    out_word(o, 12152, 456)
    out_word(o, 12160, 1879047925)
    out_word(o, 12168, 480)
    out_word(o, 12176, 5)
    out_word(o, 12184, 560)
    out_word(o, 12192, 6)
    out_word(o, 12200, 512)
    out_word(o, 12208, 10)
    out_word(o, 12216, get(w, 16) + 2)
    out_word(o, 12224, 11)
    out_word(o, 12232, 24)
    out_word(o, 12240, 30)
    out_word(o, 12248, 8)
    out_word(o, 12256, 1879048187)
    out_word(o, 12264, 1)
    return 0
'''


def source_program():
    final_names = bytearray(b"\0")
    constants = {"ABI": ABI, "BAD": BAD, "MAX_NAME": MAX_NAME,
                 "INPUT_BYTES": INPUT_BYTES, "OUTPUT_BYTES": OUTPUT_BYTES,
                 "WORKSPACE_BYTES": WORKSPACE_BYTES, "OBJECT_NAMES_SIZE": len(SHSTRINGS),
                 "DYNAMIC_NAME": int.from_bytes(b"_DYNAMIC", "little")}
    for name in SECTION_NAMES:
        constants["N_" + name[1:].upper().replace(".", "_")] = len(final_names)
        final_names.extend(name.encode("ascii") + b"\0")
    constants["FINAL_NAMES_SIZE"] = len(final_names)
    checked = ["def object_names(s:readbuf, at:u64) -> u64:"]
    for offset, value in enumerate(SHSTRINGS):
        checked.extend([f"    if byte(s, at + {offset}) != {value}:", "        return 0"])
    checked.append("    return 1")
    written = ["def final_names(o:mutbuf, at:u64) -> u64:"]
    for offset in range(0, len(final_names), 8):
        part = final_names[offset:offset + 8]
        written.append(f"    out_n(o, at + {offset}, {int.from_bytes(part, 'little')}, {len(part)})")
    written.append("    return 0")
    wanted = {"reserved_name", "name_character", "word", "out_n", "out_word", "put", "get", "zero"}
    helpers = [n for n in ast.parse(leaf_source()).body if n.name in wanted]
    if {n.name for n in helpers} != wanted:
        raise ValueError("exact leaf source helper inventory differs")
    source = "\n\n".join([POLICY, EMISSION, "\n".join(checked), "\n".join(written),
                           *(ast.unparse(n) for n in helpers)])

    class Expand(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]), node)
            return node

    return ast.unparse(ast.fix_missing_locations(Expand().visit(ast.parse(source)))) + "\n"


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(v) for v in builder.params],
                          "returns": [builder.returns], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": builder.blocks})
    return compact_authoring_cfg({"schema": "hepta.hia.program.v8", "module": "scalar_leaf_shared",
                                  "functions": functions})


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else SOURCE_PATH
    path.write_text(render_assembly(document()))
    print(path.name, path.stat().st_size)
