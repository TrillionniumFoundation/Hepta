"""Source composition: exact four HIA-native planners and finite native cost selection."""
from pathlib import Path
import ast,sys
CORE,B0,B1,B2,B3,OUT=map(Path,sys.argv[1:7]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
from copy import deepcopy
functions=[];selected=[]
for i,path in enumerate((B0,B1,B2,B3)):
 p=assemble_program(path.read_bytes()).as_dict();names={f['name']:f'profile{i}_'+f['name'] for f in p['functions']};assert p['exports']==['plan_byte']
 for f in p['functions']:
  f=deepcopy(f);f['name']=names[f['name']]
  for block in f['blocks']:
   for op in block['ops']:
    if op['op']=='call':op['attrs']['function']=names[op['attrs']['function']]
  functions.append(f)
 selected.append(names['plan_byte'])
SOURCE='''
def profile_query(profile:u64,desc:u64,q:u64) -> u64:
    if profile==0:
        return profile0_plan_byte(desc,q)
    if profile==1:
        return profile1_plan_byte(desc,q)
    if profile==2:
        return profile2_plan_byte(desc,q)
    if profile==3:
        return profile3_plan_byte(desc,q)
    return 4294967295

def instruction_count(profile:u64,desc:u64,length:u64) -> u64:
    if length==0 or length>32:
        return 4294967295
    i=1
    count=0
    while i<=length:
        prefix=profile_query(profile,desc,i)
        if prefix==195:
            if i==length:
                return count+1
            return 4294967295
        if prefix<72 or prefix>79 or i+2>length:
            return 4294967295
        opcode=profile_query(profile,desc,i+1)
        size=3
        if opcode==15:
            if i+3>length or profile_query(profile,desc,i+2)!=175:
                return 4294967295
            size=4
        else:
            if opcode!=137 and opcode!=1 and opcode!=41 and opcode!=33 and opcode!=9 and opcode!=49:
                return 4294967295
        i=i+size
        count=count+1
    return 4294967295

def select_profile(desc:u64,bw:u64,iw:u64) -> u64:
    if bw>1024 or iw>1024 or bw+iw==0:
        return 4294967295
    best=4294967295
    best_cost=4294967295
    profile=0
    while profile<4:
        n=profile_query(profile,desc,0)
        if n==0 or n>32:
            return 4294967295
        c=instruction_count(profile,desc,n)
        if c==0 or c>12:
            return 4294967295
        cost=bw*n+iw*c
        if cost<best_cost:
            best=profile
            best_cost=cost
        profile=profile+1
    return best

def selected_byte(desc:u64,bw:u64,iw:u64,q:u64) -> u64:
    profile=select_profile(desc,bw,iw)
    if profile>3:
        return 4294967295
    return profile_query(profile,desc,q)
'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
for name in selected:names[name]=name;types[name]=(['u64','u64'],'u64')
total=total_scalar_functions(nodes)
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'pure_x64_context_dag_plan','exports':['select_profile','selected_byte'],'functions':functions}
OUT.write_text(render_assembly(doc));p=assemble_program(OUT.read_bytes());print(p.sha256,len(p.as_dict()['functions']))
