"""Same exact bounded pure SSA descriptor, separate HIA-native AArch64 word planner."""
from pathlib import Path
import ast,sys
CORE,OUT=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
SOURCE='''
def reg(v:u64) -> u64:
    if v < 4:
        return v
    return 5 + v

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

def conditional_word(op:u64,a:u64,b:u64,c:u64,d:u64,dst:u64,i:u64) -> u64:
    if i==0:
        return 3942645791 | (b<<16) | (a<<5)
    cond=3
    if op==8:
        cond=11
    return 2592079872 | (d<<16) | (cond<<12) | (c<<5) | dst

def plan_word(desc:u64,q:u64) -> u64:
    count=desc&3
    result=(desc>>2)&7
    if count==0 or result>count+3:
        return 4294967295
    if (desc>>(5+count*16))!=0:
        return 4294967295
    at=0
    total=0
    selected=4294967295
    while at<count:
        row=(desc>>(5+at*16))&65535
        op=row&15
        a=(row>>4)&7
        b=(row>>7)&7
        c=(row>>10)&7
        d=(row>>13)&7
        if op==0 or op>8 or a>=at+4 or b>=at+4:
            return 4294967295
        size=1
        if op<=6:
            if c!=0 or d!=0:
                return 4294967295
            if q==total+1:
                selected=encode_op(op,reg(a),reg(b),reg(at+4))
        else:
            if c>=at+4 or d>=at+4:
                return 4294967295
            size=2
            if q>total and q<=total+size:
                selected=conditional_word(op,reg(a),reg(b),reg(c),reg(d),reg(at+4),q-total-1)
        total=total+size
        at=at+1
    retreg=reg(result)
    if retreg!=0:
        if q==total+1:
            selected=2852127712 | (retreg<<16)
        total=total+1
    if q==total+1:
        selected=3596551104
    total=total+1
    if q==0:
        return total
    if q>total:
        return 4294967295
    return selected
'''
# Independent literal review by exact ordinary ISA opcode constants, no host runtime per-op output.
assert [int(x) for x in ['2332033024','3405774848','2600500224','2315255808','2852126720','3388997632','2852127712','3596551104']]==[0x8b000000,0xcb000000,0x9b007c00,0x8a000000,0xaa000000,0xca000000,0xaa0003e0,0xd65f03c0]
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'pure_a64_bounded_conditional_dag_planner','exports':['plan_word'],'functions':functions}
OUT.write_text(render_assembly(doc));p=assemble_program(OUT.read_bytes());print(p.sha256)
