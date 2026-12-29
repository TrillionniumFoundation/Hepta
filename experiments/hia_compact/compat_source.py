"""Independent derivation of the ARM reader and copy lowering changes."""
import ast
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/k) for k in ('hia_a64_owner','hia_a64_status')]
import status_source as previous
import owner_source
from driver_source import unit,bind,src,need

CHECK="""if tag == 67:
        if active != 0 or count != 3 or kind != 129 or width != 0:
            fail(arena)
            return 0
        other = load_word(o, 858112 + 8 * load_word(o, start + 48))
        size = load_word(o, 858112 + 8 * load_word(o, start + 56))
        if other != 128 or size != 65:
            fail(arena)
        return 0
    if tag == 42:"""


def derive():
    saved_grammar=unit.grammar
    saved_backend=unit.backend
    def grammar():
        nodes=saved_grammar()
        names={n.name:n for n in nodes}
        names['opcode'].body.insert(0,ast.parse(f"if {unit.eat('buffer.copy(')}:\n    return 67").body[0])
        bind.edit(nodes,'bulk_check','if (tag < 34 or tag >= 43) and active == 0:',
                  'if (tag < 34 or tag >= 43) and active == 0 and tag != 67:')
        bind.edit(nodes,'bulk_check','if tag == 42:',CHECK)
        return nodes
    def backend():
        nodes=saved_backend()
        names={n.name:n for n in nodes}
        bind.edit(nodes,'index_rows','tag > 66','tag > 67')
        names['valid'].body[:0]=ast.parse('if tag == 67:\n    return choose(width == 0 and count == 3 and imm == 0,1,0)').body
        lower=owner_source.LOWER.split('if tag == 70:')[1]
        names['lower'].body[6:6]=ast.parse('if tag == 67:'+lower).body
        return nodes
    try:
        unit.grammar=grammar
        unit.backend=backend
        generated=previous.assembly()
    finally:
        unit.grammar=saved_grammar
        unit.backend=saved_backend
    old=b'  v207:bool = compare.eq(v205,v206)\n'
    need(generated.count(old)>=1,'known branch')
    i=generated.index(old,generated.index(b'  v204:u64 = const 964046445'))
    return generated[:i]+(HERE/'signed.hia.inc').read_bytes()+generated[i+len(old):]


if __name__=='__main__':
    sys.stdout.buffer.write(derive())
