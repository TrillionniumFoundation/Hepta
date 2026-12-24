"""Native HIA word/relocation plan for bounded pure closed A64 call graphs."""
import ast,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
from hepta.hia_agent_assembly import render_assembly
SOURCE='''
def calc_word(k:u64,src:u64)->u64:
    if src!=1 and src!=2:
        return 18446744073709551615
    base=0
    if k==1:
        base=0x8b000000
    elif k==2:
        base=0xcb000000
    elif k==3:
        base=0x9b007c00
    elif k==4:
        base=0x8a000000
    elif k==5:
        base=0xaa000000
    elif k==6:
        base=0xca000000
    else:
        return 18446744073709551615
    return base|(src<<16)

def arm_words(post:u64,imm:u64)->u64:
    if post>6 or imm>65535 or (post==0 and imm!=0):
        return 18446744073709551615
    if post==0:
        return 3
    return 5

def arm_word(post:u64,imm:u64,pc:u64)->u64:
    n=arm_words(post,imm)
    if n==18446744073709551615 or pc>=n:
        return 18446744073709551615
    if pc==0:
        return 0x94000000
    if post!=0:
        if pc==1:
            return 0xd2800002|(imm<<5)
        if pc==2:
            return calc_word(post,2)
    if pc==n-2:
        return 0xa8c17bfd
    return 0xd65f03c0

def leaf_word(op:u64,q:u64)->u64:
    w=calc_word(op,1)
    if w==18446744073709551615 or q>2:
        return 18446744073709551615
    if q==0:
        return 2
    if q==1:
        return w
    return 0xd65f03c0

def call_word(post:u64,imm:u64,q:u64)->u64:
    n=arm_words(post,imm)
    if n==18446744073709551615 or q>1+n:
        return 18446744073709551615
    if q==0:
        return 1+n
    if q==1:
        return 0xa9bf7bfd
    return arm_word(post,imm,q-2)

def branch_word(kind:u64,fp:u64,fi:u64,tp:u64,ti:u64,q:u64)->u64:
    nf=arm_words(fp,fi)
    nt=arm_words(tp,ti)
    if kind<1 or kind>3 or nf==18446744073709551615 or nt==18446744073709551615 or q>3+nf+nt:
        return 18446744073709551615
    if q==0:
        return 3+nf+nt
    if q==1:
        return 0xa9bf7bfd
    if q==2:
        return 0xeb01001f
    if q==3:
        cond=0
        if kind==1:
            cond=3
        if kind==2:
            cond=11
        return 0x54000000|((nf+1)<<5)|cond
    pc=q-4
    if pc<nf:
        return arm_word(fp,fi,pc)
    return arm_word(tp,ti,pc-nf)

def site(kind:u64,fp:u64,fi:u64,q:u64)->u64:
    n=arm_words(fp,fi)
    if n==18446744073709551615 or kind<1 or kind>2:
        return 18446744073709551615
    if kind==1:
        if q==0:
            return 1
        if q==1:
            return 4
        return 18446744073709551615
    if q==0:
        return 2
    if q==1:
        return 12
    if q==2:
        return (3+n)*4
    return 18446744073709551615

def resolve(pc:u64,target:u64)->u64:
    if pc>252 or target>252 or (pc&3)!=0 or (target&3)!=0 or pc==target:
        return 18446744073709551615
    return 0x94000000|(((target>>2)-(pc>>2))&0x3ffffff)
'''
def document():
    nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'pure_a64_closed_call_graph_word_plan','exports':['leaf_word','call_word','branch_word','site','resolve'],'functions':fs})
if __name__=='__main__':
    Path(sys.argv[1]).write_text(render_assembly(document()))
