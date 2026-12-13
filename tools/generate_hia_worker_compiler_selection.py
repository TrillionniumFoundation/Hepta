"""Author native admission of an operator-selected canonical HIA compiler.

This pure owner consumes exact captured selection, manifest, executable and
source bytes. It returns an immutable producer identity, never filesystem or
execution authority. The Worker installation/transport must retain and recheck
the corresponding file observations before it may execute the selected bytes.
The legacy canonical compiler domain is intentionally separate from the leaf
compiler's different manifest and machine-plan domain.
"""
from __future__ import annotations

import ast
from pathlib import Path
import re
import struct

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_json_decode import source_program as json_source
from tools.generate_hia_mcp_request import comparison_table
from tools.generate_hia_sha256 import source_program as hash_source
from tools.generate_hia_worker_config_json import document

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "examples/hia_bootstrap/worker_compiler_selection.hepta"
INPUT_MAGIC = b"HIACPS01"
OUTPUT_MAGIC = b"HIACPSR1"
INTAKE_MAGIC = b"HIACPSQ1"
HEADER_BYTES = 104
OUTPUT_HEADER_BYTES = 160
OUTPUT_BYTES = 65536
WORKSPACE_BYTES = 131072
MAX_INPUT_BYTES = HEADER_BYTES + 2 * 16384 + 5 * 1048576
SOURCE_FILES = (
    "docs/HIA_SELFHOST_CORE_SUPPORT.json",
    "examples/hia_bootstrap/core_json_cli_packer.hepta",
    "examples/hia_bootstrap/core_json_frontend.hepta",
    "examples/hia_bootstrap/selfhost.hepta",
)
KEYS = (
    "selfhost_compiler_manifest", "selfhost_compiler_sha256",
    "selfhost_delivery_profile", "selfhost_execution_profile",
    "schema", "profile", "target", "output_profile", "executable_path",
    "executable_sha256", "executable_bytes", "compiler_sha256",
    "frontend_sha256", "packer_sha256", "source_sha256", "cold_report_sha256",
    *SOURCE_FILES,
)
FIELD = {key: index + 1 for index, key in enumerate(KEYS)}
VALUES = (
    "selfhost-scalar-shared-v1", "selfhost-scalar-shared-execution-v1",
    "hepta.hia.program-selfhost-compiler.v1",
    "hepta.hia.program.selfhost-elf-linux-x86_64.v1",
    "x86_64-unknown-linux-gnu", "elf",
)
REFUSALS = {
    "frame": 0xffffffe0, "selection": 0xffffffe1, "pin": 0xffffffe2,
    "manifest": 0xffffffe3, "executable": 0xffffffe4, "source": 0xffffffe5,
}

# The SHA scratch, JSON duplicate-key scratch and all retained fields are
# disjoint. Seven source spans are fixed by the public frame, not supplied as
# unchecked pointers. The compiler and each original source retain their 1 MiB
# bounds; no existing Worker request or operation deadline is enlarged here.
C = {
    "NONE": (1 << 64) - 1,
    "INPUT_CAP": MAX_INPUT_BYTES, "OUTPUT_CAP": OUTPUT_BYTES,
    "WORKSPACE_CAP": WORKSPACE_BYTES,
    "INPUT_MAGIC": int.from_bytes(INPUT_MAGIC, "little"),
    "OUTPUT_MAGIC": int.from_bytes(OUTPUT_MAGIC, "little"),
    "INTAKE_MAGIC": int.from_bytes(INTAKE_MAGIC, "little"),
    "META": 32768, "SPANS": 32832, "MANIFEST_PIN": 33024,
    "EXECUTABLE_PIN": 33056, "PROVENANCE": 33088,
    "SOURCE_PINS": 33184, "COLD_PIN": 33312, "WORKER_PIN": 33344,
    "PATH": 33792, "BASENAME": 37888,
    "JSON_AT": 65536, "JSON_SIZE": 64000,
    "DESCRIPTION_AT": 42000, "PREIMAGE_AT": 50000,
    **{"E_" + key.upper(): value for key, value in REFUSALS.items()},
    **{"K_" + key.upper(): value for key, value in FIELD.items() if "/" not in key},
}

POLICY = r'''
def select(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) != OUTPUT_CAP or length(w) != WORKSPACE_CAP:
        return E_FRAME
    if framing(s, w) == False:
        return E_FRAME
    if parse_piece(s, o, w, 0) == False or selection(o, w) == False:
        return E_SELECTION
    if word_load(s, 8) == 3:
        return intake(o, w, 3)
    if widen(hash_span(s, o, w, 1, 0)) != 32 or equal(o, 0, w, MANIFEST_PIN, 32) == False:
        return E_PIN
    if parse_piece(s, o, w, 1) == False or manifest(o, w) == False:
        return E_MANIFEST
    if word_load(s, 8) == 2:
        return intake(o, w, 2)
    if extent(w, 2) != get(w, META + 48) or executable(s, start(w, 2), extent(w, 2)) == False:
        return E_EXECUTABLE
    if widen(hash_span(s, o, w, 2, 0)) != 32 or equal(o, 0, w, EXECUTABLE_PIN, 32) == False:
        return E_EXECUTABLE
    index = 0
    while index < 4:
        if widen(hash_span(s, o, w, index + 3, 0)) != 32 or equal(o, 0, w, SOURCE_PINS + index * 32, 32) == False:
            return E_SOURCE
        index = index + 1
    return result(o, w)

def framing(s:readbuf, w:mutbuf) -> bool:
    if length(s) < 104 or length(s) > INPUT_CAP or word_load(s, 0) != INPUT_MAGIC:
        return False
    mode = word_load(s, 8)
    if mode < 1 or mode > 3:
        return False
    required = choose(mode == 1, 7, choose(mode == 2, 2, 1))
    at = 104
    index = 0
    while index < 7:
        n = word_load(s, 16 + index * 8)
        if (index < required and n == 0) or (index >= required and n != 0) or n > choose(index < 2, 16384, 1048576) or n > length(s) - at:
            return False
        put(w, SPANS + index * 16, at)
        put(w, SPANS + index * 16 + 8, n)
        at = at + n
        index = index + 1
    if at != length(s):
        return False
    copy_input(s, w, 72, WORKER_PIN, 32)
    put(w, META + 24, 0)
    put(w, META + 32, 0)
    put(w, META + 40, 0)
    put(w, META + 48, 0)
    put(w, META + 56, 0)
    return True

def start(w:mutbuf, index:u64) -> u64:
    return get(w, SPANS + index * 16)

def extent(w:mutbuf, index:u64) -> u64:
    return get(w, SPANS + index * 16 + 8)

def parse_piece(s:readbuf, o:mutbuf, w:mutbuf, index:u64) -> bool:
    n = extent(w, index)
    copy_input(s, w, start(w, index), JSON_AT, n)
    put(w, JSON_SIZE, n)
    put(w, 48, 128)
    put(w, 56, 16)
    if index == 0:
        return widen(selection_decode_json(s, o, w)) < 4294967292
    return widen(manifest_decode_json(s, o, w)) < 4294967292

def selection(o:mutbuf, w:mutbuf) -> bool:
    if closed(o, 64, 1, 4) == False:
        return False
    path = lookup(o, 64, K_SELFHOST_COMPILER_MANIFEST)
    pin = lookup(o, 64, K_SELFHOST_COMPILER_SHA256)
    if normal_path(o, path) == False or save_pin(o, w, pin, MANIFEST_PIN) == False:
        return False
    put(w, META + 16, get(o, path + 32))
    copy_private(o, w, get(o, path + 24), PATH, get(o, path + 32))
    delivery = lookup(o, 64, K_SELFHOST_DELIVERY_PROFILE)
    execution = lookup(o, 64, K_SELFHOST_EXECUTION_PROFILE)
    if delivery != NONE and get(o, delivery) != 0:
        if literal(o, delivery, 1) == False:
            return False
        put(w, META + 32, 1)
    if execution != NONE and get(o, execution) != 0:
        if get(w, META + 32) != 1 or literal(o, execution, 2) == False:
            return False
        put(w, META + 40, 1)
    return True

def manifest(o:mutbuf, w:mutbuf) -> bool:
    if closed(o, 64, 5, 16) == False or get(o, 96) != 12:
        return False
    if literal(o, lookup(o, 64, K_SCHEMA), 3) == False or literal(o, lookup(o, 64, K_PROFILE), 4) == False:
        return False
    if literal(o, lookup(o, 64, K_TARGET), 5) == False or literal(o, lookup(o, 64, K_OUTPUT_PROFILE), 6) == False:
        return False
    name = lookup(o, 64, K_EXECUTABLE_PATH)
    if basename(o, name) == False:
        return False
    put(w, META + 24, get(o, name + 32))
    copy_private(o, w, get(o, name + 24), BASENAME, get(o, name + 32))
    size = unsigned(o, w, lookup(o, 64, K_EXECUTABLE_BYTES))
    if size <= 176 or size > 1048576:
        return False
    put(w, META + 48, size)
    if save_pin(o, w, lookup(o, 64, K_EXECUTABLE_SHA256), EXECUTABLE_PIN) == False:
        return False
    index = 0
    while index < 3:
        if save_pin(o, w, lookup(o, 64, K_COMPILER_SHA256 + index), PROVENANCE + index * 32) == False:
            return False
        index = index + 1
    sources = lookup(o, 64, K_SOURCE_SHA256)
    if closed(o, sources, 17, 20) == False or get(o, sources + 32) != 4:
        return False
    index = 0
    while index < 4:
        if save_pin(o, w, lookup(o, sources, 17 + index), SOURCE_PINS + index * 32) == False:
            return False
        index = index + 1
    cold = lookup(o, 64, K_COLD_REPORT_SHA256)
    if cold == NONE:
        return False
    if get(o, cold) != 0:
        if save_pin(o, w, cold, COLD_PIN) == False:
            return False
        put(w, META + 56, 1)
    return True

def closed(o:mutbuf, node:u64, first:u64, last:u64) -> bool:
    if node == NONE or get(o, node) != 6:
        return False
    child = get(o, node + 24)
    while child != NONE:
        row = 64 + child * 72
        key = key_id(o, get(o, row + 40), get(o, row + 48))
        if key < first or key > last:
            return False
        child = get(o, row + 16)
    return True

def lookup(o:mutbuf, node:u64, field:u64) -> u64:
    child = get(o, node + 24)
    while child != NONE:
        row = 64 + child * 72
        if key_id(o, get(o, row + 40), get(o, row + 48)) == field:
            return row
        child = get(o, row + 16)
    return NONE

def literal(o:mutbuf, node:u64, expected:u64) -> bool:
    return node != NONE and get(o, node) == 4 and value_id(o, get(o, node + 24), get(o, node + 32)) == expected

def match_word(w:mutbuf, at:u64, n:u64) -> u64:
    value = 0
    i = 0
    while i < n:
        value = value | (byte(w, at + i) << (i * 8))
        i = i + 1
    return value

def save_pin(o:mutbuf, w:mutbuf, node:u64, target:u64) -> bool:
    if node == NONE or get(o, node) != 4 or get(o, node + 32) != 64:
        return False
    at = get(o, node + 24)
    i = 0
    while i < 32:
        high = hex_value(byte(o, at + i * 2))
        low = hex_value(byte(o, at + i * 2 + 1))
        if high == NONE or low == NONE:
            return False
        store(w, target + i, (high << 4) | low)
        i = i + 1
    return True

def hex_value(value:u64) -> u64:
    if value >= 48 and value <= 57:
        return value - 48
    if value >= 97 and value <= 102:
        return value - 87
    return NONE

def basename(o:mutbuf, node:u64) -> bool:
    if node == NONE or get(o, node) != 4:
        return False
    at = get(o, node + 24)
    n = get(o, node + 32)
    if n == 0 or n > 4095 or dot(o, at, n):
        return False
    i = 0
    while i < n:
        if byte(o, at + i) == 47 or byte(o, at + i) == 0:
            return False
        i = i + 1
    return True

def normal_path(o:mutbuf, node:u64) -> bool:
    if node == NONE or get(o, node) != 4:
        return False
    at = get(o, node + 24)
    n = get(o, node + 32)
    if n < 2 or n > 4095 or byte(o, at) != 47:
        return False
    first = 1
    i = 1
    while i <= n:
        if i < n and byte(o, at + i) == 0:
            return False
        if i == n or byte(o, at + i) == 47:
            if i == first or dot(o, at + first, i - first):
                return False
            first = i + 1
        i = i + 1
    return True

def dot(o:mutbuf, at:u64, n:u64) -> bool:
    return (n == 1 and byte(o, at) == 46) or (n == 2 and byte(o, at) == 46 and byte(o, at + 1) == 46)

def unsigned(o:mutbuf, w:mutbuf, node:u64) -> u64:
    if node == NONE or get(o, node) != 3:
        return NONE
    at = get(o, node + 24)
    n = get(o, node + 32)
    if n == 0 or n > 7:
        return NONE
    value = 0
    i = 0
    while i < n:
        c = byte(w, JSON_AT + at + i)
        if c < 48 or c > 57:
            return NONE
        value = value * 10 + c - 48
        i = i + 1
    return value

def equal(a:mutbuf, left:u64, b:mutbuf, right:u64, n:u64) -> bool:
    i = 0
    while i < n:
        if byte(a, left + i) != byte(b, right + i):
            return False
        i = i + 1
    return True

def copy_input(s:readbuf, o:mutbuf, at:u64, target:u64, n:u64) -> u64:
    i = 0
    while i < n:
        store(o, target + i, byte(s, at + i))
        i = i + 1
    return 0

def copy_private(s:mutbuf, o:mutbuf, at:u64, target:u64, n:u64) -> u64:
    i = 0
    while i < n:
        store(o, target + i, byte(s, at + i))
        i = i + 1
    return 0

def append(o:mutbuf, w:mutbuf, value:u64) -> u64:
    at = get(w, META)
    store(o, at, value)
    put(w, META, at + 1)
    return 0

def append_word(o:mutbuf, w:mutbuf, value:u64, n:u64) -> u64:
    i = 0
    while i < n:
        append(o, w, (value >> (i * 8)) & 255)
        i = i + 1
    return 0

def append_pin(o:mutbuf, w:mutbuf, at:u64) -> u64:
    i = 0
    while i < 32:
        value = byte(w, at + i)
        append(o, w, hex_digit(value >> 4))
        append(o, w, hex_digit(value & 15))
        i = i + 1
    return 0

def hex_digit(value:u64) -> u64:
    return value + choose(value < 10, 48, 87)

def intake(o:mutbuf, w:mutbuf, mode:u64) -> u32:
    put(o, 0, INTAKE_MAGIC)
    put(o, 8, mode)
    put(o, 24, get(w, META + 16))
    put(o, 32, get(w, META + 24))
    put(o, 40, get(w, META + 48))
    put(o, 48, get(w, META + 32))
    put(o, 56, get(w, META + 40))
    copy_private(w, o, MANIFEST_PIN, 64, 32)
    i = 0
    while i < 32:
        store(o, 96 + i, choose(mode == 2, byte(w, EXECUTABLE_PIN + i), 0))
        i = i + 1
    copy_private(w, o, PATH, 128, get(w, META + 16))
    n = 128 + get(w, META + 16)
    if mode == 2:
        copy_private(w, o, BASENAME, n, get(w, META + 24))
        n = n + get(w, META + 24)
    put(o, 16, n)
    return n

def result(o:mutbuf, w:mutbuf) -> u32:
    put(w, META, 0)
    description(o, w)
    n = get(w, META)
    if n > 8000:
        return E_FRAME
    put(w, META + 8, n)
    copy_private(o, w, 0, DESCRIPTION_AT, n)
    put(w, META, 0)
    text(o, w, 1)
    copy_private(w, o, DESCRIPTION_AT, get(w, META), n)
    put(w, META, get(w, META) + n)
    text(o, w, 2)
    append_pin(o, w, WORKER_PIN)
    text(o, w, 3)
    size = get(w, META)
    if widen(hash_inplace(o, w, 0, size, 64)) != 32:
        return E_FRAME
    put(o, 0, OUTPUT_MAGIC)
    put(o, 16, get(w, META + 16))
    put(o, 24, get(w, META + 24))
    put(o, 32, n)
    put(o, 40, get(w, META + 32))
    put(o, 48, get(w, META + 40))
    put(o, 56, 0)
    copy_private(w, o, MANIFEST_PIN, 96, 32)
    copy_private(w, o, EXECUTABLE_PIN, 128, 32)
    at = 160
    copy_private(w, o, PATH, at, get(w, META + 16))
    at = at + get(w, META + 16)
    copy_private(w, o, BASENAME, at, get(w, META + 24))
    at = at + get(w, META + 24)
    copy_private(w, o, DESCRIPTION_AT, at, n)
    at = at + n
    put(o, 8, at)
    return at
'''


def _decoder():
    """Use the unchanged strict JSON grammar on a bounded captured slice."""
    common = {"get", "put", "widen"}
    fragments = []
    for index, prefix in enumerate(("selection_", "manifest_")):
        tree = ast.parse(json_source(wire_spans=True))
        names = {node.name for node in tree.body} - common
        offset = "104" if index == 0 else "104 + word_load(s, 16)"
        size = f"word_load(s, {16 + index * 8})"

        class Slice(ast.NodeTransformer):
            def visit_FunctionDef(self, node):
                node = self.generic_visit(node)
                if node.name in names:
                    node.name = prefix + node.name
                return node

            def visit_Call(self, node):
                node = self.generic_visit(node)
                if isinstance(node.func, ast.Name):
                    if node.args and isinstance(node.args[0], ast.Name) and node.args[0].id == "s":
                        if node.func.id == "length":
                            return ast.parse(size, mode="eval").body
                        if node.func.id in ("byte", "word_load"):
                            node.args[1] = ast.BinOp(ast.parse(offset, mode="eval").body, ast.Add(), node.args[1])
                    if node.func.id in names:
                        node.func.id = prefix + node.func.id
                return node

        if index:
            tree.body = [node for node in tree.body if node.name not in common]
        fragments.append(ast.unparse(ast.fix_missing_locations(Slice().visit(tree))))
    return "\n".join(fragments)


def _hashes():
    body = hash_source(word_memory=True, inline_helpers=True)
    body = body[:body.index("\ndef padded_byte(")]
    body = body.replace("length(s)", "get(w, 1112)")
    body = body.replace("length(o) < 32 or length(w) < 1088",
        "get(w, 1120) > length(o) or length(o) - get(w, 1120) < 32 or length(w) < 1128")
    body = body.replace("padded_byte(s, block + i * 4 + j, padded)",
                        "padded_piece(s, w, block + i * 4 + j, padded)")
    body = body.replace("store(o, i * 4 + j,", "store(o, get(w, 1120) + i * 4 + j,")
    padding = '''
def padded_piece(s:readbuf, w:mutbuf, index:u64, total:u64) -> u64:
    if index < get(w, 1112):
        return byte(s, get(w, 1104) + index)
    if index == get(w, 1112):
        return 128
    if index < total - 8:
        return 0
    return ((get(w, 1112) << 3) >> ((total - 1 - index) * 8)) & 255

def hash_piece(s:readbuf, o:mutbuf, w:mutbuf, at:u64, n:u64, target:u64) -> u32:
    if at > length(s) or n > length(s) - at:
        return 4294967293
    put(w, 1104, at)
    put(w, 1112, n)
    put(w, 1120, target)
    return sha256(s, o, w)
'''
    raw = body + padding
    private = raw.replace("s:readbuf", "s:mutbuf")
    for name in ("sha256", "padded_piece", "hash_piece"):
        private = re.sub(r"\b" + name + r"\b", {"hash_piece": "hash_inplace"}.get(name, name + "_private"), private)
    tree = ast.parse(private)

    class Inplace(ast.NodeTransformer):
        def visit_arg(self, node):
            if node.arg == "s" and isinstance(node.annotation, ast.Name):
                node.annotation.id = "mutbuf"
            return node

        def visit_FunctionDef(self, node):
            node.args.args = [arg for arg in node.args.args if arg.arg != "o"]
            return self.generic_visit(node)

        def visit_Call(self, node):
            if isinstance(node.func, ast.Name) and node.func.id == "sha256_private":
                del node.args[1]
            return self.generic_visit(node)

        def visit_Name(self, node):
            if node.id == "o":
                node.id = "s"
            return node

    private = ast.unparse(ast.fix_missing_locations(Inplace().visit(tree)))
    return raw + private + '''
def hash_span(s:readbuf, o:mutbuf, w:mutbuf, index:u64, target:u64) -> u32:
    return hash_piece(s, o, w, start(w, index), extent(w, index), target)
'''


def _elf():
    header = b"\x7fELF\x02\x01\x01" + bytes(9)
    header += struct.pack("<HHIQQQIHHHHHH", 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
    header += struct.pack("<IIQQQQQQ", 1, 5, 0, 0x400000, 0x400000, 0, 0, 4096)
    header += struct.pack("<IIQQQQQQ", 0x6474e551, 6, 0, 0, 0, 0, 0, 16)
    rows = ["def executable(s:readbuf, at:u64, n:u64) -> bool:",
            "    if n <= 176 or n > 1048576:", "        return False"]
    for index in range(0, 176, 8):
        expected = "n" if index in (96, 104) else str(int.from_bytes(header[index:index + 8], "little"))
        rows.extend((f"    if word_load(s, at + {index}) != {expected}:", "        return False"))
    return "\n".join((*rows, "    return True", ""))


def _renderers():
    # These fragments are canonical JSON. No filename or path is interpolated
    # into the producer description: the independently hashed bytes identify it.
    fragments = [b'{"producer":', b',"worker_source_sha256":"', b'"}']
    rows = ["def description(o:mutbuf, w:mutbuf) -> u64:"]

    def literal(value, indent=4):
        fragments.append(value.encode())
        rows.append(" " * indent + f"text(o, w, {len(fragments)})")

    def pin(at, indent=4):
        rows.append(" " * indent + f"append_pin(o, w, {at})")

    literal('{"compiler_cold_report_sha256":')
    rows.append("    if get(w, META + 56) == 0:")
    literal("null", 8)
    rows.append("    else:")
    literal('"', 8); pin("COLD_PIN", 8); literal('"', 8)
    literal(',"compiler_executable_sha256":"'); pin("EXECUTABLE_PIN")
    literal('","compiler_manifest_sha256":"'); pin("MANIFEST_PIN")
    literal('","compiler_provenance":{"compiler_sha256":"'); pin("PROVENANCE")
    literal('","frontend_sha256":"'); pin("PROVENANCE + 32")
    literal('","packer_sha256":"'); pin("PROVENANCE + 64")
    literal('"},"compiler_source_sha256":{')
    for index, path in enumerate(SOURCE_FILES):
        literal(("," if index else "") + '"' + path + '":"')
        pin(f"SOURCE_PINS + {32 * index}")
        literal('"')
    literal("}")
    rows.append("    if get(w, META + 32) != 0:")
    literal(',"delivery_profile":"selfhost-scalar-shared-v1"', 8)
    rows.append("    if get(w, META + 40) != 0:")
    literal(',"execution_profile":"selfhost-scalar-shared-execution-v1"', 8)
    literal(',"kind":"selfhost","manifest_schema":"hepta.hia.program-selfhost-compiler.v1",'
            '"profile":"hepta.hia.program.selfhost-elf-linux-x86_64.v1","qualification":"')
    rows.append("    if get(w, META + 56) == 0:")
    literal("development", 8)
    rows.append("    else:")
    literal("operator_pinned_cold_report_identity_not_independent_replay", 8)
    literal('","schema":"hepta.hia.agent.compiler-producer.v1",'
            '"target":"x86_64-unknown-linux-gnu","whole_worker_self_hosted":false}')
    rows.extend(("    return 0", "", "def text(o:mutbuf, w:mutbuf, label:u64) -> u64:"))
    for index, raw in enumerate(fragments, 1):
        rows.append(f"    if label == {index}:")
        for at in range(0, len(raw), 8):
            part = raw[at:at + 8]
            rows.append(f"        append_word(o, w, {int.from_bytes(part, 'little')}, {len(part)})")
        rows.append("        return 0")
    rows.extend(("    return 0", ""))
    return "\n".join(rows)


def source_program():
    source = "\n".join((POLICY, _decoder(), _hashes(), _elf(), _renderers(),
        comparison_table("key_id", KEYS), comparison_table("value_id", VALUES)))
    nodes = ast.parse(source).body
    names = [node.name for node in nodes]
    if len(names) != len(set(names)):
        raise ValueError("duplicate compiler-selection function")
    for index, node in enumerate(nodes):
        if node.name == "get":
            nodes[index] = ast.parse("def get(w:mutbuf, at:u64) -> u64:\n    return word_load(w, at)\n").body[0]
        if node.name == "put":
            nodes[index] = ast.parse("def put(w:mutbuf, at:u64, value:u64) -> u64:\n    word_store(w, at, value)\n    return 0\n").body[0]
    source = "\n".join(ast.unparse(node) for node in nodes) + "\n"
    for name in sorted(C, key=len, reverse=True):
        source = re.sub(r"\b" + name + r"\b", str(C[name]), source)
    return source


def render():
    return render_assembly(document(source_program(), "worker_compiler_selection"))


if __name__ == "__main__":
    (ROOT / SOURCE).write_text(render(), encoding="utf-8")
