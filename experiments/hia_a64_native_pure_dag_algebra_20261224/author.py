"""Same exact bounded pure SSA descriptor, separate HIA-native AArch64 word planner."""
from pathlib import Path
import ast,sys
CORE,OUT=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
SOURCE='''
def reg(v:u64) -> u64:
    if v < 2:
        return v
    if v == 6:
        return 31
    return 7 + v

def encode_op(op:u64, a:u64, b:u64, dst:u64) -> u64:
    raw = 0
    if op == 1:
        raw = 2332033024
    if op == 2:
        raw = 3405774848
    if op == 3:
        raw = 2600500224
    if op == 4:
        raw = 2315255808
    if op == 5:
        raw = 2852126720
    if op == 6:
        raw = 3388997632
    return raw | (b << 16) | (a << 5) | dst

def plan_word(desc:u64, q:u64) -> u64:
    count = desc & 7
    result = (desc >> 3) & 7
    if count == 0 or count > 4 or result > count + 1:
        return 4294967295
    used = 6 + count * 9
    if (desc >> used) != 0:
        return 4294967295
    at = 0
    while at < count:
        row = (desc >> (6 + at * 9)) & 511
        op = row & 7
        a = (row >> 3) & 7
        b = (row >> 6) & 7
        if op == 0 or op > 6 or a >= at + 2 or b >= at + 2:
            return 4294967295
        at = at + 1
    alias_map = 8
    reduced = 0
    k = 0
    while k < count:
        rowa = (desc >> (6+k*9)) & 511
        opa = rowa & 7
        va = (rowa >> 3) & 7
        vb = (rowa >> 6) & 7
        ca = (alias_map >> (3*va)) & 7
        cb = (alias_map >> (3*vb)) & 7
        representative = k + 2
        if ca == cb:
            if opa == 2 or opa == 6:
                representative = 6
            if opa == 4 or opa == 5:
                representative = ca
        if opa == 3 or opa == 4:
            if ca == 6 or cb == 6:
                representative = 6
        if opa == 1 or opa == 5 or opa == 6:
            if ca == 6:
                representative = cb
            if cb == 6:
                representative = ca
        if opa == 2 and cb == 6:
            representative = ca
        if representative == k + 2:
            reduced = reduced | ((opa | (ca<<3) | (cb<<6)) << (6+k*9))
        alias_map = alias_map | (representative << (3*(k+2)))
        k = k + 1
    result = (alias_map >> (3*result)) & 7
    if result == 6:
        if q == 0:
            return 2
        if q == 1:
            return 2854159328
        if q == 2:
            return 3596551104
        return 4294967295
    desc = reduced
    live = 1 << result
    j = count
    while j > 0:
        idx = j - 1
        if ((live >> (idx+2)) & 1) != 0:
            row2 = (desc >> (6+idx*9)) & 511
            x = (row2 >> 3) & 7
            y = (row2 >> 6) & 7
            live = live | (1<<x) | (1<<y)
        j = j - 1
    at = 0
    total = 0
    selected = 4294967295
    while at < count:
        if ((live >> (at+2)) & 1) != 0:
            row3 = (desc >> (6+at*9)) & 511
            op3 = row3 & 7
            a3 = (row3 >> 3) & 7
            b3 = (row3 >> 6) & 7
            dst = reg(at+2)
            if result == at+2:
                dst = 0
            if q == total + 1:
                selected = encode_op(op3,reg(a3),reg(b3),dst)
            total = total + 1
        at = at + 1
    if result == 1:
        if q == total + 1:
            selected = 2852127712 | (1 << 16)
        total = total + 1
    if q == total + 1:
        selected = 3596551104
    total = total + 1
    if q == 0:
        return total
    if q > total:
        return 4294967295
    return selected
'''
# Independent literal review by exact ordinary ISA opcode constants, no host runtime per-op output.
assert [int(x) for x in ['2332033024','3405774848','2600500224','2315255808','2852126720','3388997632','2852127712','3596551104']]==[0x8b000000,0xcb000000,0x9b007c00,0x8a000000,0xaa000000,0xca000000,0xaa0003e0,0xd65f03c0]
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'pure_a64_bounded_dag_algebra_planner','exports':['plan_word'],'functions':functions}
OUT.write_text(render_assembly(doc));p=assemble_program(OUT.read_bytes());print(p.sha256)
