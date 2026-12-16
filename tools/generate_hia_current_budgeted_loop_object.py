"""Independent loop object owner for readbuf/mutbuf and mutable helper origins.

Retains four complete parser/sizing/emission passes. Every edge preserves the
ordered resource prefix and stages all arguments before overwriting any target
slot. Symbolic origins are not physical storage ownership. The current RDX
depth/stack prologue, fixed capacities and object checks remain in force.
"""
from __future__ import annotations
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_borrowed_write_module_object as prior
from tools import generate_hia_borrowed_cfg_module_object as retained_cfg
from tools import generate_hia_scalar_module_object as scalar
from tools.hia_scalar_module_support import EXTENDED_SUPPORT
from tools import hia_current_budgeted_loop_author as profile

PROFILE = profile.PROFILE
SOURCE_PATH = Path(__file__).resolve().parents[1] / "examples/hia_bootstrap/current_budgeted_loop_object.hepta"
WORDS = dict(scalar.WORDS)
for _token in ("hepta.hia.program.v9", "buffer.load.u64.le"):
    WORDS[_token] = max(WORDS.values()) + 1
REUSED = prior.REUSED + ("read_block_name", "discover_blocks", "instruction_ahead")

# Preserve the existing complete local-block/function relocation checks.
FIX_ALL = retained_cfg.CFG_FIXUPS

WORD_BRANCH = r'''
    if op == @buffer.load.u64.le@:
        if at != 7 or bt != 2 or t != 1 or cfg_resource_origin(w, a) >= 2:
            return fail(w, 29)
        require_effects(w, 10)
        if get(w, 40) != 0:
            return 0
        load_var(o, w, 1, b, 0)
        load_var(o, w, 2, a, 1)
        emit_bytes(o, w, 0x0b0f0276d13948, 7)
        emit8(o, w, 0x7308fa8348ca2948)
        emit_bytes(o, w, 0x0b0f02, 3)
        load_var(o, w, 0, a, 0)
        emit_bytes(o, w, 0xc80148, 3)
        emit_bytes(o, w, 0x008b48, 3)
        return 0
'''

COMPARISON_BRANCH = r'''
    if op == @compare.eq@ or op == @compare.gt@ or op == @compare.ne@ or op == @compare.lt@:
        if at != 1 or bt != 1 or t != 5:
            return fail(w, 33)
        load_var(o, w, 0, a, 0)
        load_var(o, w, 1, b, 0)
        emit_bytes(o, w, 13121864, 3)
        cond = 148
        if op == @compare.gt@:
            cond = 151
        if op == @compare.ne@:
            cond = 149
        if op == @compare.lt@:
            cond = 146
        emit(o, w, 15)
        emit(o, w, cond)
        emit(o, w, 192)
        emit_bytes(o, w, 12629519, 3)
        return 0
'''

SIGNATURE = r'''
def borrowed_signature(w:mutbuf, fb:u64, count:u64, result:u64) -> u64:
    if count == 0 or count > 16 or result != 1:
        return 0
    nr = cfg_resource_count(w, fb)
    if nr == 0:
        return 0
    i = nr
    while i < count:
        if get(w, fb + 48 + i * 8) != 1:
            return 0
        i = i + 1
    return 1

def cfg_resource_count(w:mutbuf, fb:u64) -> u64:
    n = get(w, fb + 24)
    if n == 0:
        return 0
    first = get(w, fb + 48)
    if first == 7:
        return 1
    if first == 6 and n > 1 and get(w, fb + 56) == 7:
        return 2
    return 0

def cfg_resource_origin(w:mutbuf, v:u64) -> u64:
    t = variable(w, v)
    if t != 6 and t != 7:
        fail(w, 62)
        return 2
    fb = FBASE + get(w, 72) * FSTRIDE
    bb = BBASE + get(w, 88) * BSTRIDE
    nr = cfg_resource_count(w, fb)
    i = 0
    while i < nr:
        if get(w, bb + 32 + i * 16) == v and get(w, bb + 40 + i * 16) == get(w, fb + 48 + i * 8):
            return i
        i = i + 1
    fail(w, 62)
    return 2
'''

FUNCTION = r'''
def module_function(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    expect(s, w, @fn@)
    separated(w)
    f = read_function_name(s, w, 1)
    adjacent(w)
    if f != get(w, 64) or f >= 128:
        return fail(w, 2)
    put(w, 72, f)
    put(w, 64, f + 1)
    fb = FBASE + f * FSTRIDE
    if get(w, 432) == 1:
        put(w, fb + 8, get(w, 80))
        put(w, fb + 40, 0)
        put(w, fb + 184, 1)
        put(w, fb + 264, 0)
    else:
        if get(w, fb + 8) != get(w, 80):
            return fail(w, 3)
    fill_range(w, 955152, 49152, 0)
    fill_range(w, VBASE, 32768, 0)
    put(w, 480, 0)
    put(w, 88, get(w, 80))
    put(w, 96, 0)
    count = parse_params(s, w, 1)
    account_nodes(w, 12 + count * 6)
    expect(s, w, 45)
    adjacent(w)
    expect(s, w, 62)
    expect(s, w, 40)
    rt = read_type(s, w)
    expect(s, w, 41)
    if get(w, 432) == 1:
        put(w, fb + 24, count)
        put(w, fb + 32, rt)
    else:
        if count != get(w, fb + 24) or rt != get(w, fb + 32):
            return fail(w, 24)
    separated(w)
    expect(s, w, @effects@)
    adjacent(w)
    expect(s, w, 40)
    effects = parse_effects(s, w)
    if effects != 14 or borrowed_signature(w, fb, count, rt) != 1:
        return fail(w, 65)
    if get(w, 432) == 1:
        put(w, fb + 176, effects)
    else:
        if effects != get(w, fb + 176):
            return fail(w, 65)
    separated(w)
    expect(s, w, @entry@)
    adjacent(w)
    expect(s, w, 40)
    adjacent(w)
    discover_blocks(s, w)
    entry = expect(s, w, 258)
    blocks = get(w, 488)
    first = get(w, 80)
    if entry != 0 or blocks == 0 or blocks > 8 or first + blocks > 1536:
        return fail(w, 4)
    adjacent(w)
    expect(s, w, 41)
    expect(s, w, 10)
    if get(w, 432) == 1:
        put(w, fb + 16, blocks)
        fill_range(w, BBASE + first * BSTRIDE, blocks * BSTRIDE, 0)
    else:
        if blocks != get(w, fb + 16):
            return fail(w, 4)
    i = 0
    while i < blocks:
        put(w, BBASE + (first + i) * BSTRIDE + 24, 0)
        i = i + 1
    put(w, BBASE + first * BSTRIDE + 24, 1)
    function_start(o, w)
    while get(w, 8) == @block@ and get(w, 40) == 0:
        cfg_block(s, o, w)
    expect(s, w, @end@)
    expect(s, w, 10)
    if get(w, 96) != blocks or get(w, 80) != first + blocks:
        return fail(w, 6)
    return 0

def cfg_block(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    expect(s, w, @block@)
    separated(w)
    b = expect(s, w, 258)
    adjacent(w)
    if b != get(w, 96) or b >= 8 or get(w, 80) >= 1536:
        return fail(w, 11)
    put(w, 88, get(w, 80))
    put(w, 80, get(w, 80) + 1)
    fb = FBASE + get(w, 72) * FSTRIDE
    bb = BBASE + get(w, 88) * BSTRIDE
    if get(w, bb + 24) != 1:
        return fail(w, 59)
    if get(w, 48) > 0:
        put(w, bb, get(w, 56))
    count = parse_params(s, w, 0)
    account_nodes(w, 4 + count * 3)
    if get(w, 432) == 1:
        put(w, bb + 8, count)
        put(w, bb + 16, get(w, 72))
    else:
        if count != get(w, bb + 8) or get(w, bb + 16) != get(w, 72):
            return fail(w, 12)
    nr = cfg_resource_count(w, fb)
    if count < nr or (b == 0 and count != get(w, fb + 24)):
        return fail(w, 12)
    i = 0
    while i < count:
        t = get(w, bb + 40 + i * 16)
        if i < nr:
            if t != get(w, fb + 48 + i * 8):
                return fail(w, 62)
        else:
            if t == 6 or t == 7 or module_type(t) == 0:
                return fail(w, 62)
        i = i + 1
    if get(w, 40) != 0:
        return 0
    put(w, 96, b + 1)
    expect(s, w, 10)
    while get(w, 40) == 0 and instruction_ahead(s, w) != 0:
        module_instruction(s, o, w)
    if get(w, 8) == @ret@:
        next_token(s, w)
        adjacent(w)
        expect(s, w, 40)
        v = expect(s, w, 256)
        if variable(w, v) != 1:
            return fail(w, 24)
        expect(s, w, 41)
        account_nodes(w, 1)
        load_var(o, w, 0, v, 0)
        mem(o, w, 139, 6, 5, 18446744073709551608)
        mem(o, w, 137, 0, 6, 0)
        emit(o, w, 201)
        emit(o, w, 195)
    else:
        if get(w, 8) == @jump@:
            next_token(s, w)
            cfg_edge(s, o, w)
        else:
            expect(s, w, @branch@)
            account_nodes(w, 1)
            separated(w)
            v = expect(s, w, 256)
            if variable(w, v) != 5:
                return fail(w, 14)
            load_var(o, w, 0, v, 0)
            emit_bytes(o, w, 567199958344, 5)
            at = get(w, 56)
            emit4(o, w, 0)
            cfg_edge(s, o, w)
            if get(w, 48) == 2:
                write4(o, at, get(w, 56) - at - 4)
            cfg_edge(s, o, w)
    expect(s, w, 10)
    return 0

def cfg_edge(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    separated(w)
    b = expect(s, w, 258)
    adjacent(w)
    fb = FBASE + get(w, 72) * FSTRIDE
    bid = get(w, fb + 8) + b
    if b >= get(w, fb + 16) or bid >= 1536:
        return fail(w, 18)
    bb = BBASE + bid * BSTRIDE
    n = module_arguments(s, w)
    account_nodes(w, 4 + n)
    nr = cfg_resource_count(w, fb)
    if n < nr:
        return fail(w, 62)
    i = 0
    while i < n:
        v = get(w, ARGS + i * 8)
        t = variable(w, v)
        if i < nr:
            if cfg_resource_origin(w, v) != i:
                return fail(w, 62)
        else:
            if t == 6 or t == 7:
                return fail(w, 62)
        if get(w, 432) == 0:
            if n != get(w, bb + 8) or get(w, bb + 16) != get(w, 72) or t != get(w, bb + 40 + i * 16):
                return fail(w, 20)
        i = i + 1
    put(w, bb + 24, 1)
    if get(w, 40) != 0:
        return 0
    if get(w, 48) > 0:
        # Complete staging precedes the first destination write.
        i = 0
        while i < n:
            v = get(w, ARGS + i * 8)
            copy_argument(o, w, v, i, variable(w, v))
            i = i + 1
        i = 0
        while i < n:
            v = get(w, bb + 32 + i * 16)
            t = get(w, bb + 40 + i * 16)
            mem(o, w, 139, 0, 5, 0 - frame(w) + i * 16)
            store_var(o, w, v, 0)
            if t == 6 or t == 7:
                mem(o, w, 139, 0, 5, 0 - frame(w) + i * 16 + 8)
                store_var(o, w, v, 1)
            i = i + 1
        emit(o, w, 233)
        relocation(o, w, 2, bid)
    return 0
'''


def owner_template():
    source = prior.SOURCE
    patches = (
        ("module_uint(s, 8) != 2", "module_uint(s, 8) != 1"),
        ("expect(s, w, @hepta.hia.program.v8@)", "expect(s, w, @hepta.hia.program.v9@)"),
        ("if t == 1 or t == 2 or t == 4 or t == 7:", "if t == 1 or t == 2 or t == 4 or t == 5 or t == 6 or t == 7:"),
        ("    value = get(w, 16)\n    if get(w, 8) != kind:",
         "    if kind == 258:\n        return read_block_name(s, w, 0)\n    value = get(w, 16)\n    if get(w, 8) != kind:"),
        ("and op != @int.shr.checked@:",
         "and op != @int.shr.checked@ and op != @buffer.load.u64.le@ and op != @compare.eq@ and op != @compare.gt@ and op != @compare.ne@ and op != @compare.lt@:"),
        ("if at != get(w, fb + 48 + i * 8) or (i == 0 and av != 0):",
         "if at != get(w, fb + 48 + i * 8) or ((at == 6 or at == 7) and cfg_resource_origin(w, av) >= 2):"),
        ("                mem(o, w, 141, 6, 5, 0 - frame(w) + 512)\n                emit(o, w, 232)",
         "                mem(o, w, 141, 6, 5, 0 - frame(w) + 512)\n"
         "                # Internal calls only reuse the saved debited remainder.\n"
         "                mem(o, w, 139, 2, 5, 18446744073709551600)\n                emit(o, w, 232)"),
        ("    emit_bytes(o, w, 3850979413, 4)\n    emit(o, w, 232)",
         "    emit_bytes(o, w, 3850979413, 4)\n"
         "    # Only an explicit public root initializes the fixed budget.\n"
         "    emit(o, w, 186)\n    emit4(o, w, CALL_BUDGET)\n    emit(o, w, 232)"),
        ("if at != t or bt != t or t == 7:", "if at != t or bt != t or t == 6 or t == 7 or t == 5:"),
        ("if a != 0 or at != 7 or bt != 2 or t != 4:",
         "if (at != 6 and at != 7) or bt != 2 or t != 4 or cfg_resource_origin(w, a) >= 2:"),
        ("if a != 0 or variable(w, a) != 7 or variable(w, b) != 2 or variable(w, value) != 4:",
         "if variable(w, a) != 7 or variable(w, b) != 2 or variable(w, value) != 4 or cfg_resource_origin(w, a) >= 2:"),
        ("        if get(w, fb + 184) != 1 or get(w, fb + 176) != 14:",
         "        if get(w, fb + 184) != 1 or get(w, fb + 176) != 14 or cfg_resource_count(w, fb) != 2:"),
    )
    for before, after in patches:
        source = profile.replace_once(source, before, after)
    source = profile.replace_definition(source, "borrowed_signature", SIGNATURE)
    source = profile.replace_definition(source, "module_function", FUNCTION)
    instruction = profile.definition(source, "module_instruction")
    instruction = profile.replace_once(instruction, "    if t == 7:\n", "    if t == 6 or t == 7:\n")
    source = profile.replace_definition(source, "module_instruction", instruction)
    source = profile.replace_definition(source, "fix_all", FIX_ALL)
    for name in ("module_value_operation", "borrowed_store_instruction"):
        before = profile.definition(source, name)
        after = profile.replace_once(before, "load_var(o, w, 2, 0, 1)", "load_var(o, w, 2, a, 1)")
        after = profile.replace_once(after, "load_var(o, w, 0, 0, 0)", "load_var(o, w, 0, a, 0)")
        source = profile.replace_once(source, before, after)
    source = profile.replace_once(source, "    if op == @buffer.load@:\n",
                                  WORD_BRANCH + COMPARISON_BRANCH + "    if op == @buffer.load@:\n")
    arguments = profile.definition(source, "module_arguments")
    arguments = profile.replace_once(arguments, "    v = 0\n", "    v = 0\n    t = 0\n    j = 0\n")
    arguments = profile.replace_once(arguments, "        variable(w, v)\n",
        "        t = variable(w, v)\n        j = 0\n        while j < n:\n"
        "            if t == 7 and v == get(w, ARGS + j * 8):\n                return fail(w, 16)\n"
        "            j = j + 1\n")
    source = profile.replace_definition(source, "module_arguments", arguments)
    return source


def support_definitions():
    nodes = ast.parse(EXTENDED_SUPPORT).body
    if not all(isinstance(node, ast.FunctionDef) for node in nodes):
        raise ValueError("retained support is not the complete function inventory")
    definitions = {node.name: ast.get_source_segment(EXTENDED_SUPPORT, node) + "\n" for node in nodes}
    if len(definitions) != len(nodes):
        raise ValueError("duplicate retained support definition")
    result = {name: definitions[name] for name in REUSED}
    result.update(profile.current_budget_definitions())
    prefix = "def keyword(s:readbuf, begin:u64, size:u64) -> u64:\n"
    extra = ""
    for token in ("hepta.hia.program.v9", "buffer.load.u64.le"):
        raw = token.encode().ljust(32, b"\0")
        words = ", ".join(str(int.from_bytes(raw[i:i+8], "little")) for i in range(0, 32, 8))
        extra += ("    if match(s, begin, size, " + str(len(token)) + ", " + words + ") == 1:\n"
                  "        return " + str(WORDS[token]) + "\n")
    result["keyword"] = profile.replace_once(result["keyword"], prefix, prefix + extra)
    return result


def source_program():
    retained = support_definitions()
    source = owner_template()
    replacements = {
        "NAMESPACE_PREFIX_SIZE": len(profile.NAMESPACE_PREFIX),
        "PUBLIC_PREFIX_SIZE": len(profile.PUBLIC_PREFIX),
        "PUBLIC_PREFIX_EMIT": scalar._emissions(profile.PUBLIC_PREFIX),
        "NAMESPACE_PREFIX_EMIT": scalar._emissions(profile.NAMESPACE_PREFIX),
        "SECTION_NAMES_EMIT": scalar._emissions(prior.SECTION_NAMES),
        "MBASE": prior.MBASE, "IMPORTS": prior.IMPORTS, "EXPORTS": prior.EXPORTS,
        "MAGIC": profile.MAGIC, "ELF_FLAGS": profile.ELF_FLAGS,
        "CALL_BUDGET": profile.CALL_BUDGET,
    }
    for key, value in replacements.items():
        source = source.replace(key, str(value))
    source += "\n" + "\n".join(retained[name] for name in REUSED)
    for key in ("FBASE", "FSTRIDE", "BBASE", "BSTRIDE", "VBASE", "ARGS", "FIXBASE",
                "CBASE", "CSTATE", "MAX_INSTRUCTIONS", "MAX_CORE_NODES", "MAX_RELOCATIONS"):
        source = source.replace(key, str(scalar.CONSTANTS[key]))
    for key, value in WORDS.items():
        source = source.replace("@" + key + "@", str(value))
    if "@" in source:
        raise ValueError("unexpanded finite-CFG source")
    return source


def document():
    return profile.document(source_program(), "current_budgeted_loop_object", "compile")


def main():
    import sys
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit("usage: python -m tools.generate_hia_current_budgeted_loop_object [--check]")
    raw = render_assembly(document()).encode()
    if sys.argv[1:]:
        if SOURCE_PATH.read_bytes() != raw:
            raise SystemExit("generated current-budgeted CFG object is stale")
    else:
        SOURCE_PATH.write_bytes(raw)
    print(SOURCE_PATH)


if __name__ == "__main__":
    main()
