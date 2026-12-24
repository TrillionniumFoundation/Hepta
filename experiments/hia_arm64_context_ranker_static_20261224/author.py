"""Explicit fixed contextual ranker AArch64 word planner; source VM only."""
import ast,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
from hepta.hia_agent_assembly import render_assembly
SOURCE='''
def select_word(sf:u64,d:u64,n:u64,m:u64,c:u64)->u64:
    return 0x1a800000|(sf<<31)|(m<<16)|(c<<12)|(n<<5)|d

def cost_word(p:u64,q:u64)->u64:
    if q==0:
        return 0x2a0003e9|(p<<16)
    if q==1:
        return 0xd360fc00|(p<<5)|10
    if q==2:
        return 0x9b057d4a
    if q==3:
        return 0x9b06292a
    return 0xeb00013f

def rank_word(profile:u64,q:u64)->u64:
    if profile!=1 or q>32:
        return 18446744073709551615
    if q==0:
        return 32
    if q==1:
        return 0xd3403c25
    if q==2:
        return 0xd3507c26
    if q==3:
        return 0x9280000b
    if q==4:
        return 0x52800068
    if q<=9:
        return cost_word(2,q-5)
    if q==10:
        return select_word(1,7,10,11,9)
    if q==11:
        return select_word(0,8,31,8,9)
    if q<=16:
        return cost_word(3,q-12)
    if q==17:
        return select_word(1,10,10,11,9)
    if q==18:
        return 0xeb07015f
    if q==19:
        return select_word(1,7,10,7,3)
    if q==20:
        return 0x5280002c
    if q==21:
        return select_word(0,8,12,8,3)
    if q<=26:
        return cost_word(4,q-22)
    if q==27:
        return select_word(1,10,10,11,9)
    if q==28:
        return 0xeb07015f
    if q==29:
        return 0x5280004c
    if q==30:
        return select_word(0,8,12,8,3)
    if q==31:
        return 0x2a0803e0
    return 0xd65f03c0
'''
def document():
    nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'pure_a64_context_ranker_plan','exports':['rank_word'],'functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))
