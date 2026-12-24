"""Same exact bounded pure SSA descriptor, separate HIA-native AArch64 word planner."""
from pathlib import Path
import ast,sys
CORE,OUT=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
SOURCE='''
def reg(v:u64) -> u64:
    if v<2:
        return v
    return 7+v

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


def row(lo:u64,hi:u64,i:u64) -> u64:
    if i<5:
        return (lo>>(8+11*i))&2047
    return (hi>>(11*(i-5)))&2047

def plan_word(lo:u64,hi:u64,q:u64) -> u64:
    n=lo&15
    ret=(lo>>4)&15
    if n==0 or n>8 or ret>n+1:
        return 4294967295
    if n<=5:
        if (lo>>(8+11*n))!=0 or hi!=0:
            return 4294967295
    else:
        if (lo>>63)!=0 or (hi>>(11*(n-5)))!=0:
            return 4294967295
    k=0
    while k<n:
        r=row(lo,hi,k)
        op=r&7
        a=(r>>3)&15
        b=(r>>7)&15
        if op==0 or op>6 or a>=k+2 or b>=k+2:
            return 4294967295
        k=k+1
    live=1<<ret
    k=n
    while k>0:
        k=k-1
        if ((live>>(k+2))&1)!=0:
            r=row(lo,hi,k)
            live=live|(1<<((r>>3)&15))|(1<<((r>>7)&15))
    total=0
    selected=4294967295
    at=0
    while at<n:
        if ((live>>(at+2))&1)!=0:
            r=row(lo,hi,at)
            op=r&7
            a=(r>>3)&15
            b=(r>>7)&15
            dst=reg(at+2)
            if at+2==ret:
                dst=0
            if q==total+1:
                selected=encode_op(op,reg(a),reg(b),dst)
            total=total+1
        at=at+1
    if ret==1:
        if q==total+1:
            selected=2852127712|(1<<16)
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
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'pure_a64_wide_dag_planner','exports':['plan_word'],'functions':functions}
OUT.write_text(render_assembly(doc));p=assemble_program(OUT.read_bytes());print(p.sha256)
