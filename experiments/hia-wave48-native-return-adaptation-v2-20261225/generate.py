"""Source-only additive v2 of existing typed expression plan owner (no new image yet)."""
from pathlib import Path
import hashlib,json,sys,tempfile
W=Path(__file__).resolve().parent;ROOT=W.parent;R=Path('/tmp/hia-wave41-extracted/hia_core-0.3.0')
H=lambda b:hashlib.sha256(b).hexdigest()
RET_MAGIC=int.from_bytes(b'HIARET02','little');ACT_MAGIC=int.from_bytes(b'HIAACT01','little');FAIL=0xfffffffd
ADD=r'''
def rr(s:readbuf,i:u64)->u64:
    return load_word(s,96+8*i)
def ret_valid(s:readbuf,o:mutbuf,w:mutbuf)->u64:
    if length(s)!=224 or length(o)<112 or length(o)>256 or length(w)<16 or length(w)>64:
        return 0
    if load_word(s,0)!=RET_MAGIC or load_word(s,8)!=2 or load_word(s,80)!=0 or load_word(s,88)!=0:
        return 0
    f=load_word(s,16)
    b=load_word(s,24)
    stmt=load_word(s,32)
    arm=load_word(s,40)
    role=load_word(s,48)
    slot=load_word(s,56)
    t=load_word(s,64)
    dest=load_word(s,72)
    if f<1 or f>126 or b<1 or b>256 or stmt<1 or stmt>512 or arm<1 or arm>512 or slot<1 or slot>2048 or t!=1:
        return 0
    if f==1 and dest!=3 or f!=1 and dest!=1:
        return 0
    if rr(s,0)!=ACT_MAGIC or rr(s,2)!=stmt or rr(s,5)!=0 or rr(s,11)!=0 or rr(s,12)!=0 or rr(s,13)!=0 or rr(s,14)!=0 or rr(s,15)!=0:
        return 0
    action=rr(s,1)
    if action==4:
        if role!=1 or arm!=stmt or rr(s,3)!=0 or rr(s,4)!=0 or rr(s,6)!=0 or rr(s,7)!=0 or rr(s,8)!=0 or rr(s,9)!=0 or rr(s,10)!=0:
            return 0
        return 1
    if action!=7 or (role!=2 and role!=3):
        return 0
    a=rr(s,3)
    z=rr(s,4)
    if a<1 or a>512 or z<1 or z>512 or a==z or a==stmt or z==stmt:
        return 0
    if role==2 and arm!=a or role==3 and arm!=z:
        return 0
    if rr(s,6)!=2 or rr(s,7)<1 or rr(s,7)>24576 or rr(s,8)!=1 or rr(s,9)<1 or rr(s,9)>24576 or rr(s,10)!=1:
        return 0
    return 1
def return_adaptation(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if ret_valid(s,o,w)==0:
        return FAIL
    choice=1
    op=0
    mode=0
    if load_word(s,64)!=load_word(s,72):
        choice=2
        op=26
        mode=1
    store_word(o,0,RET_MAGIC)
    store_word(o,8,2)
    store_word(o,16,choice)
    store_word(o,24,load_word(s,16))
    store_word(o,32,load_word(s,24))
    store_word(o,40,load_word(s,32))
    store_word(o,48,load_word(s,40))
    store_word(o,56,load_word(s,48))
    store_word(o,64,load_word(s,56))
    store_word(o,72,load_word(s,64))
    store_word(o,80,load_word(s,72))
    store_word(o,88,op)
    store_word(o,96,mode)
    store_word(o,104,0)
    return 112
'''
def generate():
    assert H((R/'tools/generate_hia_author_expression_plan.py').read_bytes())=='243e24f08963077347c5062048083f70098cf3aed119ab253158df4ddfecead6'
    assert H((R/'hepta/hia_author_expression_plan.hepta').read_bytes())=='f70e8193880c9bdb6827722f852cb0cf026277785be68da284d7fa6770774cda'
    sys.path.insert(0,str(R))
    from tools import generate_hia_author_expression_plan as oldgen
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_author_cache_frame import OP_NAMES,TYPES
    assert OP_NAMES[25]=='int.cast' and TYPES['u64']==1 and TYPES['u32']==3
    prior=oldgen.SOURCE;head='def plan(s:readbuf,o:mutbuf,w:mutbuf)->u32:\n';assert prior.count(head)==1
    with tempfile.TemporaryDirectory(prefix='hia-return-v2-source-') as t:
        old=Path(t)/'v1.hepta';oldmeta=oldgen.generate(R,old);oldraw=old.read_bytes();assert oldraw==(R/'hepta/hia_author_expression_plan.hepta').read_bytes()
    new=prior.replace(head,head+'    if length(s)==224:\n        return return_adaptation(s,o,w)\n')+ADD.replace('RET_MAGIC',str(RET_MAGIC)).replace('ACT_MAGIC',str(ACT_MAGIC)).replace('FAIL',str(FAIL))
    try:
        oldgen.SOURCE=new;newmeta=oldgen.generate(R,W/'author-expression-plan-return-v2.hepta')
    finally:oldgen.SOURCE=prior
    newraw=(W/'author-expression-plan-return-v2.hepta').read_bytes()
    od=json.loads(assemble_program(oldraw).canonical_bytes);nd=json.loads(assemble_program(newraw).canonical_bytes);of=od['functions'];nf=nd['functions']
    assert nd['module']==od['module']=='native_author_expression_plan' and len(nf)==len(of)+3 and nf[1:len(of)]==of[1:]
    def counts(fs):
        return {'functions':len(fs),'blocks':sum(len(f['blocks']) for f in fs),'ops':sum(len(b['ops']) for f in fs for b in f['blocks']),'max_block_params':max(len(b['params']) for f in fs for b in f['blocks'])}
    report={'status':'SOURCE_ONLY_EXISTING_TYPED_EXPRESSION_OWNER_ADDITIVE_RETURN_ADAPTATION_V2','old_source_generator_sha256':H((R/'tools/generate_hia_author_expression_plan.py').read_bytes()),'old_source_regenerated_exact':True,'old':{**oldmeta,**counts(of)},'v2':{**newmeta,**counts(nf)},'old_nonentry_functions_core_exact':len(of)-1,'entry_additive_fixed_224_byte_schema_only':True,'existing_392_byte_path_source_retained':True,'packet_bytes':224,'receipt_bytes':112,'output_capacity_min':112,'output_capacity_max':256,'workspace_capacity_min':16,'workspace_capacity_max':64,'new_owner_count':0,'native_image_compiled':False,'native_executed':False,'default_changed':False,'source_integration_performed':False}
    (W/'GENERATION.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True))
if __name__=='__main__':generate()
