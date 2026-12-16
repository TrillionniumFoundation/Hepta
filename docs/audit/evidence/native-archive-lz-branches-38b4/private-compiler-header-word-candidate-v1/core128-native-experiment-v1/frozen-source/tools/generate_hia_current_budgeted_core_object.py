"""Complete current compiler operations with positional borrowed arguments.

The finite loop owner remains unchanged. This owner adds the actual shared
operations and permits only the named current f45 self SCC. Recursive calls
still enter the original budget prologue; they are not replaced by tail jumps.
All four original parse/admission/sizing/emission passes and link checks remain.
"""
from __future__ import annotations
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_current_budgeted_loop_object as prior
from tools import generate_hia_scalar_module_object as scalar
from tools import generate_hia_selfhost as current
from tools import hia_current_budgeted_core_author as profile

PROFILE = profile.PROFILE
SOURCE_PATH = Path(__file__).resolve().parents[1] / "examples/hia_bootstrap/current_budgeted_core_object.hepta"
WORDS = dict(prior.WORDS)
EXTRA_TOKENS = ("buffer.len", "buffer.fill_range", "buffer.store.u64.le", "bool.and", "bool.or",
                "select", "compare.le", "compare.ge")
for _token in EXTRA_TOKENS:
    if _token not in WORDS:
        WORDS[_token] = max(WORDS.values()) + 1
REUSED = prior.REUSED + ("select_scalar",)

SIGNATURE = r'''
def borrowed_signature(w:mutbuf, fb:u64, count:u64, result:u64) -> u64:
    if count == 0 or count > 16 or (result != 1 and result != 3):
        return 0
    i = 0
    nr = 0
    while i < count:
        t = get(w, fb + 48 + i * 8)
        if t < 1 or t > 7:
            return 0
        if t == 6 or t == 7:
            nr = nr + 1
        i = i + 1
    if nr > 3:
        return 0
    return 1

def cfg_resource_count(w:mutbuf, fb:u64) -> u64:
    i = 0
    nr = 0
    while i < get(w, fb + 24):
        t = get(w, fb + 48 + i * 8)
        if t == 6 or t == 7:
            nr = nr + 1
        i = i + 1
    return nr

def core_resource_type(w:mutbuf, fb:u64, ordinal:u64) -> u64:
    i = 0
    nr = 0
    while i < get(w, fb + 24):
        t = get(w, fb + 48 + i * 8)
        if t == 6 or t == 7:
            if nr == ordinal:
                return t
            nr = nr + 1
        i = i + 1
    return 0

def cfg_resource_origin(w:mutbuf, v:u64) -> u64:
    t = variable(w, v)
    if t != 6 and t != 7:
        fail(w, 62)
        return 16
    fb = FBASE + get(w, 72) * FSTRIDE
    bb = BBASE + get(w, 88) * BSTRIDE
    i = 0
    ordinal = 0
    while i < get(w, bb + 8):
        actual = get(w, bb + 40 + i * 16)
        if actual == 6 or actual == 7:
            if get(w, bb + 32 + i * 16) == v:
                if actual != core_resource_type(w, fb, ordinal):
                    fail(w, 62)
                    return 16
                return ordinal
            ordinal = ordinal + 1
        i = i + 1
    fail(w, 62)
    return 16

def core_self_call_allowed(s:readbuf, w:mutbuf, fb:u64) -> u64:
    # f45 is the only self SCC in the fixed complete source. Exact source
    # projection separately binds its full body and sole original call site.
    if get(w, fb + 24) != 4 or get(w, fb + 32) != 1 or get(w, fb + 176) != 14:
        return 0
    if get(w, fb + 48) != 7 or get(w, fb + 56) != 7 or get(w, fb + 64) != 1 or get(w, fb + 72) != 1:
        return 0
    if match(s, get(w, fb + 240), get(w, fb + 248), 3, 3486822, 0, 0, 0) != 1:
        return 0
    if match(s, 64, get(w, MBASE + 8), 21, SELF_MODULE_WORD0, SELF_MODULE_WORD1, SELF_MODULE_WORD2, 0) != 1:
        return 0
    return 1
'''

VALUE_OPERATIONS = r'''
def module_value_operation(o:mutbuf, w:mutbuf, op:u64, n:u64, t:u64) -> u64:
    if n < 1:
        return fail(w, 32)
    a = get(w, ARGS)
    at = variable(w, a)
    if op == @buffer.len@:
        if n != 1 or (at != 6 and at != 7) or t != 2 or cfg_resource_origin(w, a) >= 16:
            return fail(w, 28)
        load_var(o, w, 0, a, 1)
        return 0
    if n < 2:
        return fail(w, 32)
    b = get(w, ARGS + 8)
    bt = variable(w, b)
    if op == @select@:
        if t != 1:
            return fail(w, 60)
        return select_scalar(o, w, n, a, b, at, bt, t)
    if n != 2:
        return fail(w, 32)
    if op == @buffer.load@ or op == @buffer.load.u64.le@:
        return core_memory_operation(o, w, op, n, a, b, at, bt, t)
    if op == @compare.eq@ or op == @compare.gt@ or op == @compare.ne@ or op == @compare.lt@ or op == @compare.le@ or op == @compare.ge@:
        if at != bt or t != 5 or (at != 1 and (at != 5 or (op != @compare.eq@ and op != @compare.ne@))):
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
        if op == @compare.le@:
            cond = 150
        if op == @compare.ge@:
            cond = 147
        emit(o, w, 15)
        emit(o, w, cond)
        emit(o, w, 192)
        emit_bytes(o, w, 12629519, 3)
        return 0
    if op == @bool.and@ or op == @bool.or@:
        if at != 5 or bt != 5 or t != 5:
            return fail(w, 35)
        load_var(o, w, 0, a, 0)
        load_var(o, w, 1, b, 0)
        emit(o, w, 72)
        if op == @bool.and@:
            emit(o, w, 33)
        else:
            emit(o, w, 9)
        emit(o, w, 200)
        normalize(o, w, t)
        return 0
    if op == @int.shl.checked@ or op == @int.shr.checked@:
        if at != 1 or bt != 1 or t != 1:
            return fail(w, 34)
        require_effects(w, 8)
        if get(w, 40) != 0:
            return 0
        load_var(o, w, 0, a, 0)
        load_var(o, w, 1, b, 0)
        # Original unsigned 64-bit checked shift: trap count >= 64.
        emit_bytes(o, w, 796858348807488328, 8)
        if op == @int.shl.checked@:
            emit_bytes(o, w, 14734152, 3)
        else:
            emit_bytes(o, w, 15258440, 3)
        return 0
    if at != t or bt != t or t < 1 or t > 4:
        return fail(w, 34)
    return module_operation(o, w, op, a, b, t)

def core_memory_operation(o:mutbuf, w:mutbuf, op:u64, n:u64, a:u64, b:u64, at:u64, bt:u64, t:u64) -> u64:
    word = op == @buffer.load.u64.le@ or op == @buffer.store.u64.le@
    if (at != 6 and at != 7) or bt != 2 or cfg_resource_origin(w, a) >= 16:
        return fail(w, 29)
    is_load = op == @buffer.load@ or op == @buffer.load.u64.le@
    value_type = 4
    if word:
        value_type = 1
    if is_load:
        if n != 2 or t != value_type:
            return fail(w, 30)
        require_effects(w, 10)
    else:
        if n != 3 or t != 0 or at != 7 or variable(w, get(w, ARGS + 16)) != value_type:
            return fail(w, 30)
        require_effects(w, 12)
    if get(w, 40) != 0:
        return 0
    load_var(o, w, 1, b, 0)
    load_var(o, w, 2, a, 1)
    if word:
        # Original word check: offset <= extent, then extent-offset >= 8.
        emit_bytes(o, w, 0x0b0f0276d13948, 7)
        emit8(o, w, 0x7308fa8348ca2948)
        emit_bytes(o, w, 0x0b0f02, 3)
    else:
        emit_bytes(o, w, 0x0b0f0272d13948, 7)
    load_var(o, w, 0, a, 0)
    emit_bytes(o, w, 0xc80148, 3)
    if is_load:
        if word:
            emit_bytes(o, w, 0x008b48, 3)
        else:
            emit_bytes(o, w, 0x00b60f, 3)
    else:
        load_var(o, w, 2, get(w, ARGS + 16), 0)
        if word:
            emit_bytes(o, w, 0x108948, 3)
        else:
            emit_bytes(o, w, 0x1088, 2)
    return 0
'''

WRITE_OPERATIONS = r'''
def borrowed_store_instruction(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    expect(s, w, 95)
    expect(s, w, 61)
    op = get(w, 8)
    if op != @buffer.store@ and op != @buffer.store.u64.le@ and op != @buffer.fill_range@:
        return fail(w, 36)
    next_token(s, w)
    adjacent(w)
    n = module_arguments(s, w)
    account_nodes(w, 6 + n)
    if op == @buffer.fill_range@:
        core_fill_range(o, w, n)
    else:
        if n != 3:
            return fail(w, 30)
        a = get(w, ARGS)
        b = get(w, ARGS + 8)
        core_memory_operation(o, w, op, n, a, b, variable(w, a), variable(w, b), 0)
    expect(s, w, 10)
    return 0

def core_fill_range(o:mutbuf, w:mutbuf, n:u64) -> u64:
    if n != 4:
        return fail(w, 61)
    a = get(w, ARGS)
    b = get(w, ARGS + 8)
    c = get(w, ARGS + 16)
    d = get(w, ARGS + 24)
    if variable(w, a) != 7 or variable(w, b) != 2 or variable(w, c) != 2 or variable(w, d) != 4 or cfg_resource_origin(w, a) >= 16:
        return fail(w, 61)
    require_effects(w, 12)
    if get(w, 40) != 0:
        return 0
    bulk_range_guard(o, w, a, b, c)
    # Validate even empty ranges; only then skip derived pointers at count 0.
    emit_bytes(o, w, 567200548168, 5)
    done = get(w, 56)
    emit4(o, w, 0)
    load_var(o, w, 7, a, 0)
    load_var(o, w, 0, b, 0)
    emit_bytes(o, w, 13041992, 3)
    load_var(o, w, 0, d, 0)
    emit_bytes(o, w, 11203580, 3)
    if get(w, 48) == 2:
        write4(o, done, get(w, 56) - done - 4)
    return 0
'''


def owner_template():
    source = prior.owner_template()
    # Remove the retained narrow helpers before installing one complete set.
    source = profile.replace_definition(source, "cfg_resource_count", "")
    source = profile.replace_definition(source, "cfg_resource_origin", "")
    source = profile.replace_definition(source, "borrowed_signature", SIGNATURE)
    patches = (
        ("if t == 1 or t == 2 or t == 4 or t == 5 or t == 6 or t == 7:",
         "if t >= 1 and t <= 7:"),
        ("if count == 0 or count > 16 or result != 1:",
         "if count == 0 or count > 16 or (result != 1 and result != 3):"),
        ("blocks > 8 or first + blocks > 1536", "blocks > 256 or first + blocks > 1536"),
        ("b >= 8 or get(w, 80) >= 1536", "b >= 256 or get(w, 80) >= 1536"),
        ("if variable(w, v) != 1:\n            return fail(w, 24)",
         "if variable(w, v) != get(w, fb + 32):\n            return fail(w, 24)"),
        ("if x >= get(w, 1024) or x == get(w, 72):\n                    return fail(w, 23)",
         "if x >= get(w, 1024):\n                    return fail(w, 23)\n"
         "                if x == get(w, 72) and core_self_call_allowed(s, w, FBASE + x * FSTRIDE) != 1:\n"
         "                    return fail(w, 23)"),
        ("if at != get(w, fb + 48 + i * 8) or ((at == 6 or at == 7) and cfg_resource_origin(w, av) >= 2):",
         "if at != get(w, fb + 48 + i * 8) or ((at == 6 or at == 7) and cfg_resource_origin(w, av) >= 16):"),
        ("if (at != 1 or t != 2) and (at != 4 or t != 1) and (at != 1 or t != 4):",
         "if (at != 1 or t != 2) and (at != 4 or t != 1) and (at != 1 or t != 4) and (at != 2 or t != 1) and (at != 1 or t != 3):"),
        ("if get(w, fb + 184) != 1 or get(w, fb + 176) != 14 or cfg_resource_count(w, fb) != 2:",
         "if get(w, fb + 184) != 1 or get(w, fb + 176) != 14 or get(w, fb + 24) != 3 or get(w, fb + 32) != 3:\n"
         "            return fail(w, 68)\n"
         "        if get(w, fb + 48) != 6 or get(w, fb + 56) != 7 or get(w, fb + 64) != 7:"),
    )
    for before, after in patches:
        source = profile.replace_once(source, before, after)
    before = """    nr = cfg_resource_count(w, fb)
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
"""
    after = """    nr = cfg_resource_count(w, fb)
    if count < nr or (b == 0 and count != get(w, fb + 24)):
        return fail(w, 12)
    i = 0
    ordinal = 0
    while i < count:
        t = get(w, bb + 40 + i * 16)
        if b == 0 and t != get(w, fb + 48 + i * 8):
            return fail(w, 12)
        if t == 6 or t == 7:
            if t != core_resource_type(w, fb, ordinal):
                return fail(w, 62)
            ordinal = ordinal + 1
        else:
            if t < 1 or t > 5:
                return fail(w, 62)
        i = i + 1
    if ordinal != nr:
        return fail(w, 62)
"""
    source = profile.replace_once(source, before, after)
    edge = profile.definition(source, "cfg_edge")
    edge = profile.replace_once(edge, "    i = 0\n    while i < n:\n", "    i = 0\n    ordinal = 0\n    while i < n:\n")
    edge = profile.replace_once(edge, """        if i < nr:
            if cfg_resource_origin(w, v) != i:
                return fail(w, 62)
        else:
            if t == 6 or t == 7:
                return fail(w, 62)
""", """        if t == 6 or t == 7:
            if cfg_resource_origin(w, v) != ordinal:
                return fail(w, 62)
            ordinal = ordinal + 1
""")
    edge = profile.replace_once(edge, "    put(w, bb + 24, 1)\n",
                                "    if ordinal != nr:\n        return fail(w, 62)\n    put(w, bb + 24, 1)\n")
    source = profile.replace_definition(source, "cfg_edge", edge)
    instruction = profile.definition(source, "module_instruction")
    whitelist = [line for line in instruction.splitlines() if line.startswith("    if op != @const@")]
    if len(whitelist) != 1:
        raise ValueError("retained operation admission changed")
    additions = " and op != @buffer.len@ and op != @compare.le@ and op != @compare.ge@ and op != @bool.and@ and op != @bool.or@ and op != @select@"
    instruction = profile.replace_once(instruction, whitelist[0], whitelist[0][:-1] + additions + ":")
    source = profile.replace_definition(source, "module_instruction", instruction)
    source = profile.replace_definition(source, "module_value_operation", VALUE_OPERATIONS)
    source = profile.replace_definition(source, "borrowed_store_instruction", WRITE_OPERATIONS)
    source += "\n" + profile.definition(current.SOURCE, "bulk_range_guard")
    raw = b"compiler_core_helpers".ljust(24, b"\0")
    for i in range(3):
        source = source.replace("SELF_MODULE_WORD" + str(i), str(int.from_bytes(raw[i*8:i*8+8], "little")))
    return source


def support_definitions():
    retained = prior.support_definitions()
    retained["select_scalar"] = profile.definition(current.SOURCE, "select_scalar")
    # Every actual self edge was checked against the unique f45 name/interface
    # before entering the graph. Only that diagonal is ignored by the retained
    # acyclic inter-function traversal; malformed targets and mutual SCCs fail.
    retained["check_calls"] = profile.replace_once(retained["check_calls"],
        "                        if get(w, 874752 + target * 8) == 0:",
        "                        if target != f and get(w, 874752 + target * 8) == 0:")
    prefix = "def keyword(s:readbuf, begin:u64, size:u64) -> u64:\n"
    extra = ""
    for token in EXTRA_TOKENS:
        if token in prior.WORDS:
            continue
        raw = token.encode().ljust(32, b"\0")
        values = ", ".join(str(int.from_bytes(raw[i:i+8], "little")) for i in range(0, 32, 8))
        extra += ("    if match(s, begin, size, " + str(len(token)) + ", " + values + ") == 1:\n"
                  "        return " + str(WORDS[token]) + "\n")
    retained["keyword"] = profile.replace_once(retained["keyword"], prefix, prefix + extra)
    return retained


def source_program():
    source = owner_template()
    retained = support_definitions()
    replacements = {
        "NAMESPACE_PREFIX_SIZE": len(profile.NAMESPACE_PREFIX),
        "PUBLIC_PREFIX_SIZE": len(profile.PUBLIC_PREFIX),
        "PUBLIC_PREFIX_EMIT": scalar._emissions(profile.PUBLIC_PREFIX),
        "NAMESPACE_PREFIX_EMIT": scalar._emissions(profile.NAMESPACE_PREFIX),
        "SECTION_NAMES_EMIT": scalar._emissions(prior.prior.SECTION_NAMES),
        "MBASE": prior.prior.MBASE, "IMPORTS": prior.prior.IMPORTS, "EXPORTS": prior.prior.EXPORTS,
        "MAGIC": profile.MAGIC, "ELF_FLAGS": profile.ELF_FLAGS, "CALL_BUDGET": profile.CALL_BUDGET,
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
        raise ValueError("unexpanded complete-Core owner token")
    return source


def document():
    return profile.document(source_program(), "current_budgeted_core_object", "compile")


def main():
    import sys
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit("usage: python -m tools.generate_hia_current_budgeted_core_object [--check]")
    raw = render_assembly(document()).encode()
    if sys.argv[1:]:
        if SOURCE_PATH.read_bytes() != raw:
            raise SystemExit("generated current-budgeted Core object is stale")
    else:
        SOURCE_PATH.write_bytes(raw)
    print(SOURCE_PATH)


if __name__ == "__main__":
    main()
