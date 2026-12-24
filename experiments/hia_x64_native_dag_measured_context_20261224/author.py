"""Separate finite measured-cost projection, retaining all prior native selector functions."""
from pathlib import Path
import ast,sys
CORE,BASE,OUT=map(Path,sys.argv[1:4]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
p=assemble_program(BASE.read_bytes()).as_dict()
SOURCE='''
def select_measured(desc:u64,bw:u64,iw:u64,tw:u64,packed:u64) -> u64:
    if bw>1024 or iw>1024 or tw>1024 or bw+iw+tw==0:
        return 4294967295
    best=4294967295
    bc=4294967295
    k=0
    while k<4:
        n=profile_query(k,desc,0)
        if n==0 or n>32:
            return 4294967295
        c=instruction_count(k,desc,n)
        if c==0 or c>12:
            return 4294967295
        m=(packed>>(16*k))&65535
        if tw!=0 and m==0:
            return 4294967295
        cost=bw*n+iw*c+tw*m
        if cost<bc:
            best=k
            bc=cost
        k=k+1
    return best

def selected_measured_byte(desc:u64,bw:u64,iw:u64,tw:u64,packed:u64,q:u64) -> u64:
    profile=select_measured(desc,bw,iw,tw,packed)
    if profile>3:
        return 4294967295
    return profile_query(profile,desc,q)
'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
for name in ('profile_query','instruction_count'):names[name]=name;types[name]=(['u64','u64','u64'],'u64')
total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
p['module']='pure_x64_dag_measured_context_plan';p['exports']+=['select_measured','selected_measured_byte'];p['functions']+=functions
OUT.write_text(render_assembly(p));print(assemble_program(OUT.read_bytes()).sha256)
