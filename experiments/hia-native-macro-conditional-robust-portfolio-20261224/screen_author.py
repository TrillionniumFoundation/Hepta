from pathlib import Path
import ast,sys
CORE,D=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program_native import emit_program_machine
SOURCE='''def advance(state:u64,option:u64,group:u64,budget:u64)->u64:
    if state==18446744073709551615 or (state>>54)!=0 or (option>>39)!=0 or group>=6 or budget>4095:
        return 18446744073709551615
    cost=state&16777215
    size=(state>>24)&4095
    choice=(state>>36)&262143
    oc=option&16777215
    os=(option>>24)&4095
    op=(option>>36)&7
    if op>=5 or os==0 or cost+oc>16777215 or size+os>budget:
        return 18446744073709551615
    if (choice>>(3*group))!=0:
        return 18446744073709551615
    return (cost+oc)|((size+os)<<24)|((choice|(op<<(3*group)))<<36)

def better(a:u64,b:u64)->u64:
    if a==18446744073709551615:
        return b
    if b==18446744073709551615:
        return a
    ac=a&16777215
    bc=b&16777215
    if ac<bc:
        return a
    if bc<ac:
        return b
    ab=(a>>24)&4095
    bb=(b>>24)&4095
    if ab<bb:
        return a
    if bb<ab:
        return b
    if (a>>36)<(b>>36):
        return a
    return b

def screen_step(state:u64,observed:u64,incumbent:u64)->u64:
    count=state&7
    wins=(state>>3)&7
    if state>>6!=0 or count>=5 or wins>count or observed==0 or incumbent==0 or observed>16777215 or incumbent>16777215:
        return 18446744073709551615
    add=0
    if observed*100<=incumbent*99:
        add=1
    return (count+1)|((wins+add)<<3)

def screen_finish(state:u64)->u64:
    if state>>6!=0 or (state&7)!=5 or ((state>>3)&7)>5:
        return 18446744073709551615
    if ((state>>3)&7)>=4:
        return 1
    return 0
'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'detached_native_contextual_stability_screened_portfolio','exports':['advance','better','screen_step','screen_finish'],'functions':functions}
(D/'screen.hepta').write_text(render_assembly(doc));p=assemble_program((D/'screen.hepta').read_bytes());(D/'screen.o').write_bytes(emit_program_machine(p).object_bytes);print(p.sha256)
