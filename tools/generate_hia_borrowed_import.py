"""Author a separate, explicit HIA borrowed-buffer entry lowering.

The HIA program consumes a single primitive function, validates its borrowed
signature and writes an ordinary Core wrapper. The original callee is not
renamed, copied to a scalar signature, or exposed as a scalar export.
"""
from __future__ import annotations

import ast
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_core_json_frontend import FRONTEND, LITERALS, document as core_document
from tools.generate_hia_primitive_import import replace_once

PATH = Path(__file__).resolve().parents[1]/"examples/hia_bootstrap/borrowed_import.hepta"

HEADER = r'''
    if output_profile != 1 or exports != 18446744073709551615:
        return 4294967291
    module = field(w, 0, K_module)
    if text_is(w, module, L_selfhost_elf) == 1 or text_is(w, module, L_selfhost_exec) == 1:
        return 4294967291
    token(o, w, module, 0)
    if get(w, 48) != 0:
        return 4294967291
    put(w, 56, 0)
    put(w, 40, text_is(w, schema, L_hepta_hia_program_v9))
    functions = field(w, 0, K_functions)
    if kind(w, functions) != 5 or count(w, functions) != 1:
        return 4294967291
    if wrapper(o, w, child(w, functions)) == 0:
        return 4294967291
'''

HELPERS = r'''
def wrapper(o:mutbuf, w:mutbuf, function:u64) -> u64:
    args = field(w, function, K_params)
    results = field(w, function, K_returns)
    if kind(w, args) != 5 or count(w, args) < 1 or count(w, args) > 7:
        return 0
    if kind(w, results) != 5 or count(w, results) != 1 or text_is(w, child(w, results), L_u32) == 0:
        return 0
    if field(w, function, K_return_loans) != 18446744073709551615:
        return 0
    name = field(w, function, K_name)
    if kind(w, name) != 4 or text_is(w, name, L_adapter) == 1:
        return 0
    first = child(w, args)
    typ = field(w, first, K_type)
    if text_is(w, typ, L_readbuf) == 0 and text_is(w, typ, L_mutbuf) == 0:
        return 0
    literal('hia-asm.v1 hepta.hia.program.v9 selfhost_elf\n')
    literal('fn hia_entry(src:readbuf,dst:mutbuf,frame:mutbuf) -> (u32) effects(read,write,trap) entry(check)\n')
    literal('block check(src:readbuf,dst:mutbuf,frame:mutbuf)\n')
    literal('  n:usize = buffer.len(frame)\n  width:usize = const() {"value":')
    position(o, w, count(w, args) - 1)
    literal('}\n  same:bool = compare.eq(n,width)\n  branch same args(')
    if text_is(w, typ, L_readbuf) == 1:
        literal('src')
    else:
        literal('dst')
    literal(',frame) refuse()\nblock args(b:')
    token(o, w, typ, 0)
    literal(',w:mutbuf)\n')
    item = next_node(w, first)
    i = 0
    previous = 6
    while item != 18446744073709551615:
        t = field(w, item, K_type)
        literal('  a#:usize = const() {"value":')
        position(o, w, i)
        literal('}\n')
        if text_is(w, t, L_u64) == 1:
            literal('  y#:u64 = buffer.load.u64.le(w,a#)\n')
        else:
            literal('  x#:u64 = buffer.load.u64.le(w,a#)\n')
            if text_is(w, t, L_bool) == 1:
                literal('  max#:u64 = const() {"value":1}\n')
                literal('  y#:bool = compare.eq(x#,max#)\n')
                if previous == 6:
                    literal('  ok#:bool = compare.le(x#,max#)\n')
                else:
                    literal('  want#:bool = compare.le(x#,max#)\n')
                    literal('  ok#:bool = bool.and(ok~,want#)\n')
                previous = i
            else:
                if text_is(w, t, L_u8) == 0 and text_is(w, t, L_u32) == 0 and text_is(w, t, L_usize) == 0:
                    return 0
                literal('  y#:')
                token(o, w, t, 0)
                literal(' = int.cast(x#) {"mode":"checked"}\n')
        item = next_node(w, item)
        i = i + 1
    if previous == 6:
        literal('  jump go(b')
    else:
        literal('  branch ok~ go(b')
    i = 0
    while i + 1 < count(w, args):
        literal(',y#')
        i = i + 1
    if previous == 6:
        literal(')\n')
    else:
        literal(') refuse()\n')
    literal('block go(z:')
    token(o, w, typ, 0)
    item = next_node(w, first)
    i = 0
    while item != 18446744073709551615:
        literal(',p#:')
        token(o, w, field(w, item, K_type), 0)
        item = next_node(w, item)
        i = i + 1
    literal(')\n  result:u32 = call(z')
    i = 0
    while i + 1 < count(w, args):
        literal(',p#')
        i = i + 1
    literal(') {"function":"')
    token(o, w, name, 0)
    literal('"}\n  ret(result)\nblock refuse()\n  trap user\nend\n')
    return 1

def position(o:mutbuf, w:mutbuf, i:u64) -> u64:
    if i == 0:
        literal('0')
    if i == 1:
        literal('8')
    if i == 2:
        literal('16')
    if i == 3:
        literal('24')
    if i == 4:
        literal('32')
    if i == 5:
        literal('40')
    if i == 6:
        literal('48')
    return 0
'''


def expand_tokens(helpers, literals):
    # Expand only static ASCII snippets at authoring time. The checked HIA
    # renderer emits the variable slot and previous boolean indices at run time.
    import re

    class Expand(ast.NodeTransformer):
        def visit_Expr(self, node):
            fn = node.value
            if not (isinstance(fn,ast.Call) and isinstance(fn.func,ast.Name) and fn.func.id=="literal"):
                return node
            value = ast.literal_eval(fn.args[0])
            result = []
            for part in re.findall(r"[#~]|[^#~]{1,24}",value):
                if part in {"#","~"}:
                    variable = "i" if part=="#" else "previous"
                    result.extend(ast.parse("append_byte(o, w, 48 + "+variable+")").body)
                else:
                    key = "snippet" + str(len(literals))
                    literals[key] = part
                    result.extend(ast.parse("emit(o, w, L_"+key+")").body)
            return result

    return ast.unparse(ast.fix_missing_locations(Expand().visit(ast.parse(helpers))))


def document():
    literals = {**LITERALS, "adapter":"hia_entry",
                **{t:t for t in ("u8","u32","u64","usize","bool","readbuf","mutbuf")}}
    start = FRONTEND.index("    module = field(w, 0, K_module)")
    end = FRONTEND.index("    fn = child(w, functions)",start)
    source = FRONTEND[:start] + HEADER + FRONTEND[end:]
    # The adapter uses v9 LE loads. Never give a v8 *input function* access
    # to newer instructions as a side effect of adding the wrapper.
    from hepta.hia_opcodes import OPCODES
    gate = ["    op = field(w, ins, K_op)", "    if get(w, 40) == 0:"]
    for key, spec in sorted(OPCODES.items()):
        if spec.since > 8:
            literal = "op" + str(len(literals))
            literals[literal] = key
            gate += ["        if text_is(w, op, L_"+literal+") == 1:", "            return fail(w)"]
    gate += ["    token(o, w, op, 1)"]
    source = replace_once(source, "    token(o, w, field(w, ins, K_op), 1)", "\n".join(gate))
    source += "\n" + expand_tokens(HELPERS, literals) + "\n"
    return core_document(frontend_text=source, literal_values=literals, module="borrowed_import")


if __name__=="__main__":
    PATH.write_text(render_assembly(document()), encoding="utf-8")
    print(PATH.name, PATH.stat().st_size)
