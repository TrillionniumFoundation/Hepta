"""Generate a HIA parser for a private (u64, usize) return in non-entry functions."""
import ast
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'hia_a64_bool')]
from author_bool import src,bind,named,bulk,need,eat,READER,EMIT,helpers,encoding,container,parser

# 256 is a descriptor in the private intermediate packet. It cannot be
# produced by a source type. Slots are assigned in declaration order.
def reader():
    nodes=bind.reader()
    bind.edit(nodes,'named_fn','result = kind_width(typ(arena))',
              f"""kind = typ(arena)
        result = kind_width(kind)
        if {eat(',usize')}:
            if expected == 0 or kind != 64:
                fail(arena)
                return 0
            result = 256""")
    bind.edit(nodes,'named_expression','width = kind_width(kind)',
              f"""width = kind_width(kind)
        if {eat(',')}:
            second = named_lookup(arena, o, 2, 1)
            must(arena, 1, 58, 0, 0, 0)
            ty = typ(arena)
            if ty != 65 or kind != 64 or second != d + 1 or d >= 2239:
                fail(arena)
                return 0
            declare_slot(arena, o, second, ty)
            width = 256""")
    bind.edit(nodes,'named_expression','tag = opcode(arena)',"""tag = opcode(arena)
    if width == 256 and tag != 13:
        fail(arena)
        return 0""")
    bind.edit(nodes,'named_instruction',"""append(o, arena, named_lookup(arena, o, 2, 0))
        must(arena, 1, 41, 0, 0, 0)
        if load_word(o, 876032) != 0:
            fail(arena)
            return 0
        row(o, start, 3, 0, 0, 0, 1)""","""first = named_lookup(arena, o, 2, 0)
        append(o, arena, first)
        amount = 1
        if load_word(o, 876096) == 256:
            must(arena, 1, 44, 0, 0, 0)
            second = named_lookup(arena, o, 2, 0)
            if load_word(o, 858112 + 8 * first) != 64 or load_word(o, 858112 + 8 * second) != 65:
                fail(arena)
                return 0
            append(o, arena, second)
            amount = 2
        must(arena, 1, 41, 0, 0, 0)
        if load_word(o, 876032) != 0:
            fail(arena)
            return 0
        row(o, start, 3, 0, 0, 0, amount)""")
    return nodes


def pair_lower(nodes):
    bind.edit(nodes,'binding_results','return choose(load_word(arena, row + 24) == 0, 0, 1)',
              """width = load_word(arena, row + 24)
    return choose(width == 256, 2, choose(width == 0, 0, 1))""")
    bind.edit(nodes,'valid','if width != 64 and width != 32 and (width != 8) and (width != 1):',
              """if width == 256:
        return choose(tag == 13 and imm > 0 and imm < functions and count <= 64, 1, 0)
    if width != 64 and width != 32 and (width != 8) and (width != 1):""")
    bind.edit(nodes,'index_rows','if d >= 1984:',"""if width == 256 and d >= 2239:
                    return 0
                if d >= 1984 or (width == 256 and d == 1983):""")
    bind.edit(nodes,'compile','if count == 1:',"""if count == 2:
                load(o, arena, 1, 64 + load_word(arena, start + 8), 0)
            if count >= 1:""")
    # Do not allow the one-result tail-call fast path to skip a pair check.
    bind.edit(nodes,'compile','tag == 13 and immediate == fn and (is_tail',
              'tag == 13 and width != 256 and binding_results(arena, fn) == 1 and immediate == fn and (is_tail')
    bind.edit(nodes,'lower','outgoing(arena, o, start, count)',"""if (width == 256 and binding_results(arena, imm) != 2) or (width != 256 and binding_results(arena, imm) == 2):
            store_word(arena, 858112 + 8, INVALID)
            return 0
        outgoing(arena, o, start, count)""")
    bind.edit(nodes,'lower','emit(o, arena, MOVE)',"""emit(o, arena, MOVE)
        if width == 256:
            save(o, arena, 1, d + 1, 0)
            save(o, arena, 31, d + 1, 1)""")


def assembly():
    entry = src.ENTRY.replace("    k = widen(read(o, w))", """    if obj_request(o) == 1:
        return obj_read(o, w)
    k = widen(read(o, w))
    if k > 858112:
        k = widen(named_read(o, w))""")
    startup = entry + src.cold.START[src.cold.START.index("    used = 8192 + m"):]
    compiler = src.compiler_nodes()
    names = {n.name:n for n in compiler}
    limit = [n for n in ast.walk(names["index_rows"]) if isinstance(n,ast.Compare) and ast.unparse(n) == "tag > 33"]
    need(len(limit) == 1 and len(bulk.ref.TAGS) == 42, "known opcodes")
    limit[0].comparators[0] = ast.Constant(42)
    for i, (width, arity) in enumerate(((0,5), (128,1), (0,1), (64,2), (0,3), (0,2), (0,3), (0,4),(1,1)),34):
        test = f"if tag == {i}:\n    return choose(width == {width} and count == {arity} and imm == 0, 1, 0)"
        names["valid"].body.insert(0, ast.parse(test).body[0])
    lower = names["lower"].body
    need(ast.unparse(lower[5]) == "start = row + 40", "operand layout")
    lower[6:6] = ast.parse(bulk.EMIT + bulk.LOWER + bulk.MOVE).body
    bind.update_compiler(compiler)
    # For unary tag 42 the shared lowerer already loaded x9. The two
    # instructions are TST x9,x9 and CSET x9,EQ. Reuse the common stores.
    bind.edit(compiler,'lower','elif tag >= 15:', """elif tag == 42:
            emit(o, arena, 3926458687)
            emit(o, arena, 2594117609)
        elif tag >= 15:""")
    pair_lower(compiler)
    nodes = [*ast.parse(startup).body, *ast.parse(src.compose.MAIN).body[1:3],
             *src.frontend_nodes(), *parser(), *reader(), *compiler,
             *ast.parse(src.cold.ASSEMBLE).body, *src.runtime_nodes(),
             *ast.parse(READER + EMIT).body,
             *helpers(encoding.SOURCE, {"constant","normalize","address","emit_word","get","put"}, "enc_"),
             *helpers(container.SOURCE, {"elf_size","elf","copy","field","section","section_names","put"}, "obj_")]
    need(len(nodes) == len({n.name for n in nodes}) <= 192, "unique bounded functions")
    code = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])))
    return src.compact(src.cold.author.source(text=code, module="selfhost_exec"))
