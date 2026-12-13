"""Author the native selected-compiler receipt from held physical evidence.

This private Worker port consumes the complete immutable compiler observation,
independent Emit facts, the installed identity and independently derived export
names. It does not select or execute a compiler and creates no publication
authority. The distinct native schema must not claim the hosted v1 lifecycle.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
import re

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_worker_config_json import document
from tools.generate_hia_mcp_request import WIRE_HELPERS, comparison_table
from tools.generate_hia_worker_compiler_selection import _decoder

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "examples/hia_bootstrap/worker_compiler_report.hepta"
INPUT_MAGIC = b"HIAWCR01"
SCHEMA = "hepta.hia.program.selfhost-native.v2"
BINDINGS = (
    "artifact_bytes", "artifact_sha256", "core_sha256", "foreign_buffer_exports",
    "implementation_sha256", "input_sha256", "kind", "machine_plan_sha256", "object_sha256",
)
KEYS = (*BINDINGS, "backend_sha256")
IMPORTS = ("abort", "calloc", "free", "malloc", "memcpy", "memmove", "memset")
CLAIMS = {
    "compiler_executed": True,
    "external_linker_used": False,
    "fallback_used": False,
    "generated_program_executed": False,
    "host_semantic_fallback": False,
    "hosted_cli_and_publication": False,
    "native_representation_and_codegen": True,
    "operator_pin_is_correctness_proof": False,
    "production_activated": False,
    "python_emitter_used": False,
    "whole_native_delivery_qualified": False,
}
REPORT_FIELDS = tuple(sorted((
    *BINDINGS, "binary_inventory", "capture", "claims", "compiler_wire_sha256", "exports",
    "frozen_configuration_sha256", "kernel_executable_seals", "ok", "producer", "profile",
    "schema", "status", "target",
)))

POLICY = r'''
def compiler_report(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 640 or length(s) > 2162688 or length(o) < 65536 or length(w) < 131072:
        return INVALID
    if framing(s, w) == False:
        return INVALID
    at = get(w, META + 8)
    n = length(s) - at
    put(o, 48, 512)
    put(o, 56, 32)
    if widen(json_decode_json(s, w, o, (at << 32) | n)) >= 4294967292:
        return INVALID
    if get(w, 64) != 5 or get(w, 96) != 3:
        return INVALID
    facts = 64 + get(w, 88) * 72
    installation = 64 + get(w, facts + 16) * 72
    names = 64 + get(w, installation + 16) * 72
    if get(w, facts) != 6 or get(w, facts + 32) != 9 or get(w, installation) != 6:
        return INVALID
    if checked_facts(s, w, facts, installation) == False or checked_names(s, w, names) == False:
        return INVALID
    if checked_inventory(s, w, names) == False or checked_process(s, w) == False:
        return INVALID
    put(w, META, 0)
    render_report(s, o, w, facts, names)
    return get(w, META)

def framing(s:readbuf, w:mutbuf) -> bool:
    if word_load(s, 0) != INPUT_MAGIC or word_load(s, 24) != 0:
        return False
    bundle = word_load(s, 8)
    envelope = word_load(s, 16)
    if bundle < 608 or bundle > 2097152 or envelope < 5 or envelope > 65536 or length(s) != 32 + bundle + envelope:
        return False
    if word_load(s, 32) != BOUND_MAGIC or word_load(s, 128) != PRODUCT_MAGIC or word_load(s, 288) != SELECTION_MAGIC:
        return False
    original = word_load(s, 40)
    names = word_load(s, 112)
    if original < 2 or original > 8388608 or names < 3 or names > 16384 or word_load(s, 120) > 1:
        return False
    selected = word_load(s, 136)
    object = word_load(s, 144)
    core = word_load(s, 152)
    count = word_load(s, 160)
    vector = word_load(s, 168)
    inventory = word_load(s, 176)
    if selected < 160 or selected > 65536 or object < 64 or object > 1048576 or core < 2 or core > 8388608:
        return False
    if count < 1 or count > 128 or vector < 9 or vector > 65536 or inventory < 64 or inventory > 65536:
        return False
    if word_load(s, 184) != 128 or bundle != 384 + selected + object + vector + inventory:
        return False
    path = word_load(s, 304)
    basename = word_load(s, 312)
    producer = word_load(s, 320)
    if word_load(s, 296) != selected or path < 1 or path > 4096 or basename < 1 or basename > 255 or producer < 2 or producer > 16384:
        return False
    if selected != 160 + path + basename + producer or word_load(s, 344) != 0:
        return False
    if word_load(s, 328) > 1 or word_load(s, 336) > word_load(s, 328):
        return False
    put(w, META + 8, 32 + bundle)
    put(w, META + 16, 288 + selected)
    put(w, META + 24, 288 + selected + object)
    put(w, META + 32, 288 + selected + object + vector)
    put(w, META + 40, 288 + selected + object + vector + inventory)
    put(w, META + 48, 448 + path + basename)
    return True

def checked_facts(s:readbuf, w:mutbuf, facts:u64, installation:u64) -> bool:
    field = 1
    while field <= 9:
        if lookup(w, facts, field) == NONE:
            return False
        field = field + 1
    if number(s, w, lookup(w, facts, K_artifact_bytes)) != word_load(s, 144):
        return False
    if pin(s, w, lookup(w, facts, K_artifact_sha256), 224) == False or pin(s, w, lookup(w, facts, K_object_sha256), 224) == False:
        return False
    if pin(s, w, lookup(w, facts, K_core_sha256), 48) == False or hex_text(w, lookup(w, facts, K_input_sha256)) == False:
        return False
    if hex_text(w, lookup(w, facts, K_implementation_sha256)) == False:
        return False
    if pin(s, w, lookup(w, installation, K_backend_sha256), 352) == False:
        return False
    foreign = lookup(w, facts, K_foreign_buffer_exports)
    plan = lookup(w, facts, K_machine_plan_sha256)
    kind = lookup(w, facts, K_kind)
    return get(w, foreign) == 5 and get(w, foreign + 32) == 0 and get(w, plan) == 0 and get(w, kind) == 4 and get(w, kind + 32) == 6 and match_word(w, get(w, kind + 24), 6) == OBJECT_WORD

def number(s:readbuf, w:mutbuf, node:u64) -> u64:
    if node == NONE or get(w, node) != 3 or get(w, node + 32) < 1 or get(w, node + 32) > 8:
        return NONE
    at = get(w, META + 8) + get(w, node + 24)
    value = 0
    i = 0
    while i < get(w, node + 32):
        digit = byte(s, at + i)
        if digit < 48 or digit > 57:
            return NONE
        value = value * 10 + digit - 48
        i = i + 1
    return value

def hex_text(w:mutbuf, node:u64) -> bool:
    if node == NONE or get(w, node) != 4 or get(w, node + 32) != 64:
        return False
    i = 0
    at = get(w, node + 24)
    while i < 64:
        c = byte(w, at + i)
        if (c < 48 or c > 57) and (c < 97 or c > 102):
            return False
        i = i + 1
    return True

def pin(s:readbuf, w:mutbuf, node:u64, observed:u64) -> bool:
    if hex_text(w, node) == False:
        return False
    at = get(w, node + 24)
    i = 0
    while i < 32:
        c = byte(s, observed + i)
        if byte(w, at + 2 * i) != hex_digit(c >> 4) or byte(w, at + 2 * i + 1) != hex_digit(c & 15):
            return False
        i = i + 1
    return True

def checked_names(s:readbuf, w:mutbuf, names:u64) -> bool:
    if get(w, names) != 5 or get(w, names + 32) != word_load(s, 160) or get(w, names + 64) != word_load(s, 112):
        return False
    at = get(w, META + 24)
    end = get(w, META + 32)
    child = get(w, names + 24)
    previous = NONE
    while child != NONE:
        node = 64 + child * 72
        if end - at < 8 or get(w, node) != 4:
            return False
        size = get(w, node + 32)
        if size < 1 or size > 128 or size != word_load(s, at) or size > end - at - 8:
            return False
        at = at + 8
        i = 0
        while i < size:
            c = byte(w, get(w, node + 24) + i)
            if c != byte(s, at + i) or identifier(c, i == 0) == False:
                return False
            i = i + 1
        if previous != NONE and lexical(w, previous, node) == False:
            return False
        previous = node
        at = at + size
        child = get(w, node + 16)
    return at == end

def identifier(c:u64, first:bool) -> bool:
    return c == 95 or (c >= 65 and c <= 90) or (c >= 97 and c <= 122) or (first == False and c >= 48 and c <= 57)

def lexical(w:mutbuf, left:u64, right:u64) -> bool:
    a = get(w, left + 32)
    b = get(w, right + 32)
    i = 0
    while i < a and i < b:
        x = byte(w, get(w, left + 24) + i)
        y = byte(w, get(w, right + 24) + i)
        if x != y:
            return x < y
        i = i + 1
    return a < b

def named(s:readbuf, w:mutbuf, names:u64, at:u64, size:u64) -> u64:
    child = get(w, names + 24)
    ordinal = 0
    while child != NONE:
        node = 64 + child * 72
        if get(w, node + 32) == size:
            same = True
            i = 0
            while i < size:
                if byte(s, at + i) != byte(w, get(w, node + 24) + i):
                    same = False
                i = i + 1
            if same:
                return ordinal
        ordinal = ordinal + 1
        child = get(w, node + 16)
    return NONE

def checked_inventory(s:readbuf, w:mutbuf, names:u64) -> bool:
    at = get(w, META + 32)
    count = word_load(s, at + 16)
    exported = word_load(s, at + 24)
    imported = word_load(s, at + 32)
    if word_load(s, at) != INVENTORY_MAGIC or word_load(s, at + 8) != 0 or word_load(s, at + 48) != 0 or word_load(s, at + 56) != 0:
        return False
    if exported != word_load(s, 160) or imported > 7 or count != exported + imported or word_load(s, 176) != 64 + count * 24:
        return False
    low = 0
    high = 0
    imports = 0
    row = 0
    while row < count:
        item = at + 64 + row * 24
        offset = word_load(s, item)
        size = word_load(s, item + 8)
        kind = word_load(s, item + 16)
        extent = word_load(s, 144) + word_load(s, 168)
        if offset < 64 or offset - 64 > extent or size < 1 or size > 128 or size > extent - (offset - 64) or kind > 1:
            return False
        start = get(w, META + 16) + offset - 64
        if kind == 1:
            ordinal = named(s, w, names, start, size)
            if ordinal == NONE:
                return False
            bit = 1 << (ordinal & 63)
            if ordinal < 64:
                if low & bit != 0:
                    return False
                low = low | bit
            else:
                if high & bit != 0:
                    return False
                high = high | bit
        else:
            imported_id = import_id(s, start, size)
            if imported_id == 0 or imports & imported_id != 0:
                return False
            imports = imports | imported_id
        row = row + 1
    put(w, META + 56, imports)
    return True

def checked_process(s:readbuf, w:mutbuf) -> bool:
    at = get(w, META + 40)
    if word_load(s, at) != PROCESS_MAGIC or word_load(s, at + 32) <= 1 or word_load(s, at + 112) == 0:
        return False
    if word_load(s, at + 40) != word_load(s, 144) or word_load(s, at + 48) != word_load(s, 144):
        return False
    i = 8
    while i <= 24:
        if word_load(s, at + i) != 0:
            return False
        i = i + 8
    i = 56
    while i <= 88:
        if word_load(s, at + i) != 0:
            return False
        i = i + 8
    return word_load(s, at + 96) == 1 and word_load(s, at + 104) == 1 and word_load(s, at + 120) == 1

def append_input(s:readbuf, o:mutbuf, w:mutbuf, at:u64, size:u64) -> u64:
    cursor = get(w, META)
    if cursor > length(o) or size > length(o) - cursor or at > length(s) or size > length(s) - at:
        put(w, META, INVALID)
        return INVALID
    i = 0
    while i < size:
        store(o, cursor + i, byte(s, at + i))
        i = i + 1
    put(w, META, cursor + size)
    return 0

def append_word(o:mutbuf, w:mutbuf, word:u64, size:u64) -> u64:
    cursor = get(w, META)
    if cursor > length(o) or size > length(o) - cursor:
        put(w, META, INVALID)
        return INVALID
    i = 0
    while i < size:
        store(o, cursor + i, (word >> (8 * i)) & 255)
        i = i + 1
    put(w, META, cursor + size)
    return 0

def append_node(s:readbuf, o:mutbuf, w:mutbuf, node:u64) -> u64:
    at = get(w, node + 56)
    size = get(w, node + 64)
    if get(w, node) <= 3:
        at = get(w, node + 24)
        size = get(w, node + 32)
    return append_input(s, o, w, get(w, META + 8) + at, size)

def append_pin(s:readbuf, o:mutbuf, w:mutbuf, at:u64) -> u64:
    i = 0
    while i < 32:
        c = byte(s, at + i)
        append_word(o, w, hex_digit(c >> 4) | (hex_digit(c & 15) << 8), 2)
        i = i + 1
    return 0

def hex_digit(c:u64) -> u64:
    return choose(c < 10, c + 48, c + 87)

def append_decimal(o:mutbuf, w:mutbuf, value:u64) -> u64:
    divisor = 1
    while value >= divisor * 10:
        divisor = divisor * 10
    while divisor > 0:
        digit = 0
        while value >= divisor:
            value = value - divisor
            digit = digit + 1
        append_word(o, w, 48 + digit, 1)
        if divisor == 1:
            return 0
        next_divisor = 1
        while next_divisor * 10 < divisor:
            next_divisor = next_divisor * 10
        divisor = next_divisor
    return 0
'''


def renderers():
    """Generate bounded literal emission, keeping all variable spans observed."""
    fragments = []
    rows = ["def render_report(s:readbuf, o:mutbuf, w:mutbuf, facts:u64, names:u64) -> u64:"]

    def literal(raw, indent=4):
        fragments.append(raw.encode())
        rows.append(" " * indent + f"literal(o, w, {len(fragments)})")

    def raw(value):
        rows.append("    " + value)

    def pin(at):
        literal('"'); raw(f"append_pin(s, o, w, {at})"); literal('"')

    literal('{"artifact_bytes":'); raw("append_decimal(o, w, word_load(s, 144))")
    literal(',"artifact_sha256":'); pin(224)
    literal(',"binary_inventory":{"defined":'); raw("append_node(s, o, w, names)")
    literal(',"undefined":[')
    raw("emitted = 0")
    for index, name in enumerate(IMPORTS):
        rows.append(f"    if get(w, META + 56) & {1 << index} != 0:")
        rows.append("        if emitted != 0:")
        literal(",", 12)
        literal(json.dumps(name), 8)
        rows.append("        emitted = 1")
    literal(']},"capture":{"execution":"sealed-memfd-exec","leader_reaped":true,"returncode":0,"stderr_bytes":0,"stderr_complete":true,"stdin_sha256":')
    pin(192)
    literal(',"stdin_written_bytes":'); raw("append_decimal(o, w, word_load(s, 152))")
    literal(',"stdout_bytes":'); raw("append_decimal(o, w, word_load(s, 144))")
    literal(',"stdout_complete":true,"stdout_sha256":'); pin(224)
    literal('},"claims":' + json.dumps(CLAIMS, sort_keys=True, separators=(",", ":")))
    literal(',"compiler_wire_sha256":'); pin(192)
    literal(',"core_sha256":'); pin(48)
    literal(',"exports":'); raw("append_node(s, o, w, names)")
    literal(',"foreign_buffer_exports":[],"frozen_configuration_sha256":'); pin(80)
    literal(',"implementation_sha256":'); raw("append_node(s, o, w, lookup(w, facts, K_implementation_sha256))")
    literal(',"input_sha256":'); raw("append_node(s, o, w, lookup(w, facts, K_input_sha256))")
    literal(',"kernel_executable_seals":15,"kind":"object","machine_plan_sha256":null,"object_sha256":'); pin(224)
    literal(',"ok":true,"producer":'); raw("append_input(s, o, w, get(w, META + 48), word_load(s, 320))")
    literal(',"profile":"hepta.hia.program.selfhost-elf-linux-x86_64.v1","schema":"' + SCHEMA + '","status":"native_emitted_not_executed","target":"x86_64-unknown-linux-gnu"}')
    rows.extend(("    return 0", "", "def literal(o:mutbuf, w:mutbuf, id:u64) -> u64:"))
    for index, value in enumerate(fragments, 1):
        rows.append(f"    if id == {index}:")
        for at in range(0, len(value), 8):
            part = value[at:at + 8]
            rows.append(f"        append_word(o, w, {int.from_bytes(part, 'little')}, {len(part)})")
        rows.append("        return 0")
    rows.extend(("    return INVALID", ""))
    return "\n".join(rows)


def import_table():
    rows = ["def import_id(s:readbuf, at:u64, n:u64) -> u64:", "    value = 0", "    i = 0", "    if n > 7:", "        return 0", "    while i < n:", "        value = value | (byte(s, at + i) << (i * 8))", "        i = i + 1"]
    for index, name in enumerate(IMPORTS):
        rows.extend((f"    if n == {len(name)} and value == {int.from_bytes(name.encode(), 'little')}:", f"        return {1 << index}"))
    return "\n".join((*rows, "    return 0", ""))


def source_program():
    words = {f"K_{name}": i for i, name in enumerate(KEYS, 1)}
    words.update(INVALID=4294967293, NONE=(1 << 64) - 1, META=120000,
        INPUT_MAGIC=int.from_bytes(INPUT_MAGIC, "little"),
        BOUND_MAGIC=int.from_bytes(b"HIAWCER1", "little"),
        PRODUCT_MAGIC=int.from_bytes(b"HIAWCPB1", "little"),
        SELECTION_MAGIC=int.from_bytes(b"HIACPSR1", "little"),
        INVENTORY_MAGIC=int.from_bytes(b"HIAOER01", "little"),
        PROCESS_MAGIC=int.from_bytes(b"HIASBR01", "little"),
        OBJECT_WORD=int.from_bytes(b"object", "little"))
    result = "\n".join((POLICY, renderers(), import_table(),
        WIRE_HELPERS.split("\ndef signed_id", 1)[0], comparison_table("key_id", KEYS), _decoder()))
    result = re.sub(r"\b(" + "|".join(words) + r")\b", lambda m: str(words[m[0]]), result)
    tree = ast.parse(result)
    names = [node.name for node in tree.body]
    if len(names) != len(set(names)):
        raise ValueError("duplicate selected compiler report function")
    return result


def render():
    return render_assembly(document(source_program(), "worker_compiler_report"))


if __name__ == "__main__":
    (ROOT / SOURCE).write_text(render(), encoding="utf-8")
