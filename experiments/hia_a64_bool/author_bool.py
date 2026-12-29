"""Build an opt-in native bool.not instruction in both ARM64 reader paths."""
import ast
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'hia_a64_export')]
from export_source import src,bind,named,bulk,need,eat,READER,EMIT,helpers,encoding,container
from hepta.hia_machine_aarch64_direct import A64Code


def parser():
    nodes=named.numeric_reader()
    op=next(f for f in nodes if f.name=='opcode')
    op.body.insert(0,ast.parse('if '+eat('bool.not(')+':\n    return 42').body[0])
    bind.edit(nodes,'bulk_check','if active != 0:',"""if tag == 42:
        if active != 0 or count != 1 or kind != 1 or width != 1:
            fail(arena)
        return 0
    if active != 0:""")
    return nodes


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
    nodes = [*ast.parse(startup).body, *ast.parse(src.compose.MAIN).body[1:3],
             *src.frontend_nodes(), *parser(), *bind.reader(), *compiler,
             *ast.parse(src.cold.ASSEMBLE).body, *src.runtime_nodes(),
             *ast.parse(READER + EMIT).body,
             *helpers(encoding.SOURCE, {"constant","normalize","address","emit_word","get","put"}, "enc_"),
             *helpers(container.SOURCE, {"elf_size","elf","copy","field","section","section_names","put"}, "obj_")]
    need(len(nodes) == len({n.name for n in nodes}) <= 192, "unique bounded functions")
    code = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])))
    return src.compact(src.cold.author.source(text=code, module="selfhost_exec"))


def oracle(raw):
    """Use two independently checked binary placeholders of the same machine extent."""
    core=src.asm.assemble_program(raw)
    doc=core.as_dict()
    targets=[op for f in doc['functions'] for b in f['blocks'] for op in b['ops']
             if op['op']=='bool.not']
    if not targets:
        return bind.oracle(raw),[]
    for ins in targets:
        need(len(ins['args'])==1 and ins['out'][0]['type']=='bool','unary shape')
        ins['args']=ins['args']*2
    def alternative(op):
        for ins in targets:
            ins['op']=op
        return bind.oracle(src.asm.render_assembly(doc).encode())
    first,second=alternative('bool.or'),alternative('bool.and')
    need(len(first)==len(second) and len(first)%4==0,'extent')
    points=[i for i in range(0,len(first),4) if first[i:i+4]!=second[i:i+4]]
    need(len(points)==len(targets),'ambiguous bool sites')
    code=A64Code()
    code.test('x9','x9')
    code.setcc('e','x9')
    need(len(code.data)==8,'unary size')
    data=bytearray(first)
    for i in points:
        need(i>=8200 and first[i:i+4]==(0xaa0a0129).to_bytes(4,'little')
             and second[i:i+4]==(0xea0a0129).to_bytes(4,'little'),'operand opcode')
        a,b=[int.from_bytes(data[j:j+4],'little') for j in (i-8,i-4)]
        need(a&31==9 and b&31==10 and b==a+1 and a&0xffc003e0==0xf94003e0,'equal input loads')
        data[i-4:i+4]=code.data
    return bytes(data),[p-4 for p in points]
