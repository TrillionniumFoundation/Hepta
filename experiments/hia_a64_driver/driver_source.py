"""Preserve direct executable input and require an explicit packet for private objects."""
from pathlib import Path
import ast
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'hia_a64_unit'))
import unit_source as unit
from unit_source import need,src,bind

PREFIX=b'local-elf\n'


def assembly(runtime=src.runtime_nodes):
    front=src.frontend_nodes()
    check=f'v2_matches(s, 0, length(s), {len(PREFIX)}, {int.from_bytes(PREFIX[:8],"little")}, {int.from_bytes(PREFIX[8:],"little")}, 0)'
    bind.edit(front,'v2_expand','first = 0',f"""prefix = {check} * {len(PREFIX)}
    first = prefix""")
    bind.edit(front,'v2_expand','v2_copy(s, o, w, 0, length(s))','v2_copy(s, o, w, prefix, length(s))')
    bind.edit(front,'v2_expand','start = 0','start = prefix')
    branch,helpers=unit.stages()
    head=f"""    requested = {check}
    if obj_request(o) == 1:
        if requested != 0:
            return INVALID
        return obj_read(o, w)
    mode = unit_mode(o)
    if requested != 0:
        if mode != 1:
            return INVALID
    elif mode == 1:
        mode = 0
"""
    branch=head+branch[branch.index('    store_word(w, 1048560, mode)'):]
    entry=src.ENTRY.replace("    k = widen(read(o, w))",branch)
    startup=entry+src.cold.START[src.cold.START.index("    used = 8192 + m"):]
    nodes=[*ast.parse(startup).body,*ast.parse(src.compose.MAIN).body[1:3],
           *front,*unit.grammar(),*unit.backend(),*ast.parse(src.cold.ASSEMBLE).body,
           *runtime(),*helpers]
    need(len(nodes)==len({n.name for n in nodes})<=192,'function count')
    code=ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])))
    return src.compact(src.cold.author.source(text=code,module="selfhost_exec"))


if __name__=='__main__':
    sys.stdout.buffer.write(assembly())
