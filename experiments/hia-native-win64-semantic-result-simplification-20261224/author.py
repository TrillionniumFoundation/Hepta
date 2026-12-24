from pathlib import Path
import ast,sys
CORE,D=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program_native import emit_program_machine
SOURCE='''def alias_of(mapping:u64,index:u64)->u64:
    return (mapping>>(3*index))&7

def simplify(op:u64,a:u64,b:u64,c:u64,d:u64,slot:u64)->u64:
    if op==7 or op==8:
        if a==b:
            return d
        if c==d:
            return c
        return slot
    if op==1:
        if a==7:
            return b
        if b==7:
            return a
    if op==2:
        if a==b:
            return 7
        if b==7:
            return a
    if op==3 or op==4:
        if a==7 or b==7:
            return 7
    if op==4 or op==5:
        if a==b:
            return a
    if op==5 or op==6:
        if a==7:
            return b
        if b==7:
            return a
    if op==6 and a==b:
        return 7
    return slot

def fold(desc:u64)->u64:
    n=desc&3
    ret=(desc>>2)&7
    if n==0 or ret>=n+4 or (desc>>(5+16*n))!=0:
        return 18446744073709551615
    map=1672
    j=0
    while j<n:
        row=(desc>>(5+16*j))&65535
        op=row&15
        a=(row>>4)&7
        b=(row>>7)&7
        c=(row>>10)&7
        d=(row>>13)&7
        slot=j+4
        if op==0 or op>8 or a>=slot or b>=slot:
            return 18446744073709551615
        if op>=7:
            if c>=slot or d>=slot:
                return 18446744073709551615
        else:
            if c!=0 or d!=0:
                return 18446744073709551615
        x=simplify(op,alias_of(map,a),alias_of(map,b),alias_of(map,c),alias_of(map,d),slot)
        map=map|(x<<(3*slot))
        j=j+1
    return alias_of(map,ret)

def rewrite_return(desc:u64,rep:u64)->u64:
    if rep>=7:
        return 18446744073709551615
    return (desc&18446744073709551587)|(rep<<2)

def zero_byte(q:u64)->u64:
    if q==0:
        return 3
    if q==1:
        return 49
    if q==2:
        return 192
    if q==3:
        return 195
    return 4294967295
'''
# packed identity map slots 0,1,2,3 is 0 | (1<<3) | (2<<6) | (3<<9) = 1672.
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'detached_win64_exact_semantic_result_simplifier','exports':['fold','rewrite_return','zero_byte'],'functions':functions}
(D/'simplify.hepta').write_text(render_assembly(doc));p=assemble_program((D/'simplify.hepta').read_bytes());(D/'planner.o').write_bytes(emit_program_machine(p).object_bytes);print(p.sha256)
