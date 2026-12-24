"""Author explicit pure bounded two-param SSA DAG byte planner in HIA."""
from pathlib import Path
import ast,sys
CORE,OUT=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
SOURCE='''
def reg(v:u64) -> u64:
    if v == 0:
        return 7
    if v == 1:
        return 6
    if v == 2:
        return 0
    if v == 3:
        return 1
    if v == 4:
        return 2
    return 8

def rex(r:u64, b:u64) -> u64:
    return 72 + ((r >> 3) * 4) + (b >> 3)

def modrm(r:u64, b:u64) -> u64:
    return 192 + ((r & 7) * 8) + (b & 7)

def opbyte(op:u64, left:u64, right:u64, dst:u64, i:u64) -> u64:
    if i == 0:
        return rex(left,dst)
    if i == 1:
        return 137
    if i == 2:
        return modrm(left,dst)
    if op == 3:
        if i == 3:
            return rex(dst,right)
        if i == 4:
            return 15
        if i == 5:
            return 175
        return modrm(dst,right)
    if i == 3:
        return rex(right,dst)
    if i == 5:
        return modrm(right,dst)
    if op == 1:
        return 1
    if op == 2:
        return 41
    if op == 4:
        return 33
    if op == 5:
        return 9
    return 49

def live_after(desc:u64,count:u64,result:u64,at:u64,v:u64,live:u64) -> u64:
    if result == v:
        return 1
    j = at + 1
    while j < count:
        if ((live >> (j+2)) & 1) != 0:
            row = (desc >> (6+j*9)) & 511
            x = (row >> 3) & 7
            y = (row >> 6) & 7
            if x == v or y == v:
                return 1
        j = j + 1
    return 0

def plan_byte(desc:u64, q:u64) -> u64:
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
            return 4
        if q == 1:
            return 72
        if q == 2:
            return 49
        if q == 3:
            return 192
        if q == 4:
            return 195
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
    register_map = 103 | (9<<24)
    if ((live >> 6) & 1) != 0:
        if q == 1:
            selected = rex(9,9)
        if q == 2:
            selected = 49
        if q == 3:
            selected = modrm(9,9)
        total = 3
    while at < count:
        if ((live >> (at+2)) & 1) != 0:
            row3 = (desc >> (6+at*9)) & 511
            op3 = row3 & 7
            a3 = (row3 >> 3) & 7
            b3 = (row3 >> 6) & 7
            left = (register_map >> (4*a3)) & 15
            right = (register_map >> (4*b3)) & 15
            dst = reg(at+2)
            if live_after(desc,count,result,at,a3,live) == 0:
                dst = left
            else:
                if op3 != 2 and live_after(desc,count,result,at,b3,live) == 0:
                    dst = right
                    tmp = right
                    right = left
                    left = tmp
            skip_move = 0
            if dst == left:
                skip_move = 3
            size = 6 - skip_move
            if op3 == 3:
                size = 7 - skip_move
            if q > total and q <= total + size:
                selected = opbyte(op3,left,right,dst,q-total-1+skip_move)
            total = total + size
            register_map = register_map | (dst << (4*(at+2)))
        at = at + 1
    retreg = (register_map >> (4*result)) & 15
    if retreg != 0:
        if q == total + 1:
            selected = rex(retreg,0)
        if q == total + 2:
            selected = 137
        if q == total + 3:
            selected = modrm(retreg,0)
        total = total + 3
    if q == total + 1:
        selected = 195
    total = total + 1
    if q == 0:
        return total
    if q > total:
        return 4294967295
    return selected
'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'pure_x64_bounded_dag_algebra_planner','exports':['plan_byte'],'functions':functions}
OUT.write_text(render_assembly(doc));p=assemble_program(OUT.read_bytes());print(p.sha256)
