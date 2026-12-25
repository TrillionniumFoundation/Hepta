"""Author an opt-in HIA primitive importer for the separate ELF entry.

No schema widening takes place in the normal Agent entry. The importer uses
the checked-in decoder, renders exactly one checked assembly module, and is
always paired with the cold-built HIA compiler. There is no host adaptation
at run time. Whole-program admission stays with the compiler.
"""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_opcodes import OPCODES, SCALARS
from hepta.hia_schema import PRIMITIVE_PROFILES, SCHEMA_V2
from tools.generate_hia_core_json_frontend import FRONTEND, LITERALS, document as core_document


PATH = Path(__file__).resolve().parents[1] / "examples/hia_bootstrap/primitive_import.hepta"
# In this entry the contract is a scalar ELF. The decoded header's byte count
# at offset 40 is no longer used after decode. Save the original revision
# there before lifting the syntax. This does not overlap the node arena.
HEADER = """
    revision = declared(w, schema)
    if revision == 0 or output_profile != 1:
        return 4294967291
    put(w, 40, revision)
    module = field(w, 0, K_module)
    if text_is(w, module, L_selfhost_exec) == 1 or text_is(w, module, L_selfhost_elf) == 1:
        return 4294967291
    functions = field(w, 0, K_functions)
    if kind(w, functions) != 5 or count(w, functions) == 0 or count(w, functions) > 128:
        return 4294967291
    emit(o, w, L_header)
    if revision < 8:
        emit(o, w, L_hepta_hia_program_v8)
    else:
        token(o, w, schema, 1)
    emit(o, w, L_space)
    token(o, w, module, 0)
    emit(o, w, L_lf)
    emit(o, w, L_exports_open)
    if exports != 18446744073709551615:
        tokens(o, w, exports, 0)
    else:
        if infer_exports(o, w, functions) == 0:
            return 4294967291
    emit(o, w, L_close_lf)
"""

CHECK_FN = """
    if get(w, 40) < 8 and loans != 18446744073709551615:
        return fail(w)
    results = child(w, field(w, fn, K_returns))
    while results != 18446744073709551615:
        if get(w, 40) < 7 and text_is(w, results, L_chain) == 1:
            return fail(w)
        if get(w, 40) < 8:
            if text_is(w, results, L_readbuf) == 1 or text_is(w, results, L_mutbuf) == 1:
                return fail(w)
        results = next_node(w, results)
"""

HELPERS = """
def scalar_interface(w:mutbuf, fn:u64) -> u64:
    params = field(w, fn, K_params)
    results = field(w, fn, K_returns)
    if kind(w, params) != 5 or kind(w, results) != 5:
        return 0
    p = child(w, params)
    while p != 18446744073709551615:
        if is_scalar(w, field(w, p, K_type)) == 0:
            return 0
        p = next_node(w, p)
    t = child(w, results)
    while t != 18446744073709551615:
        if is_scalar(w, t) == 0:
            return 0
        t = next_node(w, t)
    return 1

def before_name(w:mutbuf, left:u64, right:u64) -> u64:
    a = get(w, 64 + left * 56 + 24)
    b = get(w, 64 + right * 56 + 24)
    i = 0
    while i < count(w, left) and i < count(w, right):
        if byte(w, a + i) != byte(w, b + i):
            return choose(byte(w, a + i) < byte(w, b + i), 1, 0)
        i = i + 1
    return choose(count(w, left) < count(w, right), 1, 0)

def infer_exports(o:mutbuf, w:mutbuf, functions:u64) -> u64:
    if length(o) < 1049600 or count(w, functions) > 128:
        return 0
    # The renderer only writes below 1 MiB. Use the next 128 words
    # for insertion-sorted node IDs, never any part of the source.
    n = 0
    fn = child(w, functions)
    while fn != 18446744073709551615:
        if scalar_interface(w, fn) == 1:
            name = field(w, fn, K_name)
            if kind(w, name) != 4 or count(w, name) == 0 or count(w, name) > 128:
                return 0
            index = n
            moving = True
            while index > 0 and moving:
                previous = get(o, 1048576 + (index - 1) * 8)
                if before_name(w, name, previous) == 1:
                    put(o, 1048576 + index * 8, previous)
                    index = index - 1
                else:
                    moving = False
            put(o, 1048576 + index * 8, name)
            n = n + 1
        fn = next_node(w, fn)
    i = 0
    while i < n:
        if i != 0:
            emit(o, w, L_comma)
        token(o, w, get(o, 1048576 + i * 8), 0)
        i = i + 1
    return n
"""


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Core renderer changed, check the importer integration")
    return text.replace(old, new)


def document():
    literals = {**LITERALS, "chain": "chain", "mutbuf": "mutbuf", "readbuf": "readbuf"}
    start = FRONTEND.index("    if text_is(w, schema, L_hepta_hia_program_v8)")
    stop = FRONTEND.index("    fn = child(w, functions)", start)
    source = FRONTEND[:start] + HEADER + FRONTEND[stop:]
    source = replace_once(source, "    emit(o, w, L_fn)", CHECK_FN + "    emit(o, w, L_fn)")
    source = replace_once(source, "    token(o, w, field(w, ins, K_op), 1)",
                          """    op = field(w, ins, K_op)
    if required_revision(w, op) > get(w, 40):
        return fail(w)
    token(o, w, op, 1)""")
    source = replace_once(source, "        token(o, w, field(w, item, K_type), 0)",
                          """        typ = field(w, item, K_type)
        if get(w, 40) < 7 and text_is(w, typ, L_chain) == 1:
            return fail(w)
        token(o, w, typ, 0)""")
    source += HELPERS

    def table(name, entries, default):
        lines = [f"def {name}(w:mutbuf, node:u64) -> u64:"]
        for index, (key, result) in enumerate(entries):
            literal = name + "_" + str(index)
            literals[literal] = key
            lines += [f"    if text_is(w, node, L_{literal}) == 1:", f"        return {result}"]
        lines.append(f"    return {default}")
        return "\n".join(lines) + "\n"

    # The historical v2 spelling also denoted nominal programs. Neither
    # interpretation is selected implicitly in this primitive-only entry.
    revisions = [(schema, i) for i, schema in enumerate(PRIMITIVE_PROFILES, 1)
                 if i <= 9 and schema != SCHEMA_V2]
    source += table("declared", revisions, 0)
    source += table("is_scalar", [(typ, 1) for typ in sorted(SCALARS)], 0)
    # v1 and unknown instructions fall through to the same closed compiler.
    source += table("required_revision", sorted((x.name, x.since) for x in OPCODES.values() if x.since > 1), 1)
    return core_document(frontend_text=source, literal_values=literals, module="primitive_import")


if __name__ == "__main__":
    PATH.write_text(render_assembly(document()), encoding="utf-8")
    print(PATH.name, PATH.stat().st_size)
