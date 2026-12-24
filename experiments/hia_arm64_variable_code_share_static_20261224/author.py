"""Native HIA streaming exact 1–64-word body comparison and layout placement."""
import ast,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
from hepta.hia_agent_assembly import render_assembly
SOURCE='''
def bucket(n:u64,first:u64)->u64:
    if n<1 or n>64 or (first>>32)!=0:
        return 18446744073709551615
    return (n<<32)|first

def pair_begin(n:u64,m:u64)->u64:
    if n<1 or n>64 or m!=n:
        return 18446744073709551615
    return n

def pair_word(state:u64,slot:u64,a:u64,b:u64)->u64:
    if (state>>15)!=0 or (a>>32)!=0 or (b>>32)!=0:
        return 18446744073709551615
    n=state&127
    pos=(state>>7)&127
    if n<1 or n>64 or pos>=n or slot!=pos or ((state>>14)&1)!=0:
        return 18446744073709551615
    if a!=b:
        return n|((pos+1)<<7)|(1<<14)
    return n|((pos+1)<<7)

def pair_finish(state:u64)->u64:
    if (state>>15)!=0:
        return 18446744073709551615
    n=state&127
    pos=(state>>7)&127
    if n<1 or n>64 or pos>n:
        return 18446744073709551615
    if ((state>>14)&1)!=0:
        if pos==0:
            return 18446744073709551615
        return 0
    if pos!=n:
        return 18446744073709551615
    return 1

def place(n:u64,used:u64,off:u64,rep_n:u64,match:u64,q:u64)->u64:
    if n<1 or n>64 or used>4096 or match>1 or q>1:
        return 18446744073709551615
    if match==1:
        if rep_n!=n or off>used or off+n>used:
            return 18446744073709551615
        if q==0:
            return off*4
        return used*4
    if off!=0 or rep_n!=0 or used+n>4096:
        return 18446744073709551615
    if q==0:
        return used*4
    return (used+n)*4
'''
def document():
    nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'pure_a64_variable_exact_code_alias_plan','exports':['bucket','pair_begin','pair_word','pair_finish','place'],'functions':fs})
if __name__=='__main__':
    Path(sys.argv[1]).write_text(render_assembly(document()))
