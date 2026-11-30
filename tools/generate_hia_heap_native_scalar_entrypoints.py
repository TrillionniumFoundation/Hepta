"""Exact native VerifiedProgram.scalar_entrypoints for both original profiles.

The actual document is the earlier record leaf's independently retained JSON
Value. This leaf preserves exports precedence and the original twelve exact
scalar type strings, traverses all functions/parameters/returns, and constructs
the result with the actual native frozenset operation. It never accepts a host
computed name list or a synthetic Value capability.
"""
import ast

C=dict(
 HSC_PHASE=9504,HSC_SEQUENCE=9512,HSC_DOCUMENT=9520,HSC_BLOCK=9528,
 HSC_RESULT=9536,HSC_MISSING=9544,HSC_TARGET=9552,HSC_KEY=9560,
 HSC_LOOK_RETURN=9568,HSC_ALLOW_MISSING=9576,HSC_DROP=9584,HSC_DROP_RETURN=9592,
 HSC_ROW_TARGET=9600,HSC_ROW_INDEX=9608,HSC_ROW_DEST=9616,HSC_ROW_RETURN=9624,
 HSC_FUNCTION_INDEX=9632,HSC_FUNCTION_N=9640,HSC_TYPE_KIND=9648,
 HSC_ITEM_INDEX=9656,HSC_ITEM_N=9664,HSC_ACCEPT=9672,HSC_CLEAN_INDEX=9680,
 HSC_BYTES_N=9688,HSC_WIRE=9696,HSC_DOCUMENT_COPY=9704,HSC_RESULT_COPY=9736,
 HSC_TARGET_COPY=9768,HSC_ROW_COPY=9800,HSC_CAPTURE_N=328,
)

SOURCE=r'''
def hsc_again(o:mutbuf,phase:u64) -> u32:
    hput(o,HSC_PHASE,phase)
    return HMC_CONTINUE

def hsc_source(o:mutbuf) -> bool:
    if hd_source(o)==False or hget(o,HD_READY)!=hget(o,HMC_SEQUENCE) or hget(o,HD_OPERATION)!=HP_ATTRIBUTE or hget(o,HD_CHOICE)!=2:
        return False
    if hget(o,HSC_SEQUENCE)!=hget(o,HMC_SEQUENCE) or hget(o,HSC_DOCUMENT)!=hget(o,HD_RESULT_ID) or hget(o,HMC_OBJECT_FINISHED)!=0:
        return False
    block=hget(o,HSC_BLOCK)
    if block<HMC_DATA or hspan(o,block,2048)==False or hget(o,HSC_WIRE)!=block+608:
        return False
    if hget(o,block+512)!=32497657166461029 or hget(o,block+528)!=7957695015192261990 or byte(o,block+536)!=115:
        return False
    if hget(o,block+544)!=126913623515504 or hget(o,block+560)!=32491060197614962 or hget(o,block+576)!=1701667182 or hget(o,block+592)!=1701869940:
        return False
    slot=hp_slot(o,hget(o,HSC_DOCUMENT))
    if slot==0:
        return False
    i=0
    while i<32:
        if byte(o,slot+i)!=byte(o,HSC_DOCUMENT_COPY+i):
            return False
        i=i+1
    i=0
    while i<512:
        if byte(o,HMC_TEMP+i)!=byte(o,block+i):
            return False
        i=i+1
    identifier=hget(o,HSC_RESULT)
    if identifier!=HMC_MAX:
        slot=hp_slot(o,identifier)
        if slot==0:
            return False
        i=0
        while i<32:
            if byte(o,slot+i)!=byte(o,HSC_RESULT_COPY+i):
                return False
            i=i+1
    return True

def hsc_call_unchanged(o:mutbuf) -> bool:
    if hsc_source(o)==False:
        return False
    at=hget(o,HSC_BLOCK)+704
    i=0
    while i<HSC_CAPTURE_N:
        if byte(o,HSC_PHASE+i)!=byte(o,at+i):
            return False
        i=i+1
    return True

def hsc_enter(o:mutbuf) -> bool:
    return hsc_call_unchanged(o) and hv_enter(o)

def hsc_issue(o:mutbuf,phase:u64,magic:u64,op:u64,a:u64,b:u64,arg0:u64,arg1:u64,tail:u64,n:u64) -> u32:
    if hsc_source(o)==False:
        return hfail(o,40001)
    result=hv_issue(o,magic,op,a,b,0,arg0,arg1,tail,n,phase)
    if hget(o,HV_PENDING)==1:
        hput(o,HSC_PHASE,phase)
        hwithin(o,hget(o,HSC_BLOCK)+704,HSC_PHASE,HSC_CAPTURE_N)
    return result

def hsc_complete(o:mutbuf,phase:u64) -> bool:
    return hsc_call_unchanged(o) and hv_complete(o,phase)

def hsc_owned(o:mutbuf,phase:u64,slot:u64) -> bool:
    if hsc_complete(o,phase)==False or hget(o,HV_STATUS)!=0 or hv_take_owned(o,slot)==False:
        return False
    hwithin(o,hget(o,HSC_BLOCK)+slot-HMC_TEMP,slot,32)
    return True

def hsc_move(o:mutbuf,to:u64,source:u64) -> bool:
    if to<HMC_TEMP or to>=HMC_TEMP_END or source<HMC_TEMP or source>=HMC_TEMP_END or to%32!=0 or source%32!=0:
        return False
    if hget(o,to)!=0 or hget(o,to+8)!=0 or hget(o,to+16)!=0 or hget(o,to+24)!=0 or hget(o,source+24)!=1:
        return False
    hwithin(o,to,source,32)
    hzero(o,source,32)
    block=hget(o,HSC_BLOCK)
    hwithin(o,block+to-HMC_TEMP,to,32)
    hzero(o,block+source-HMC_TEMP,32)
    return True

def hsc_drop(o:mutbuf,slot:u64,after:u64) -> u32:
    hput(o,HSC_DROP,slot)
    hput(o,HSC_DROP_RETURN,after)
    return hsc_issue(o,40301,HV_Q5,78,slot,0,0,0,0,0)

def hsc_drop_finish(o:mutbuf) -> u32:
    if hsc_complete(o,40301)==False or hget(o,HV_KNOWN)!=1 or hget(o,HV_CONSUMED)!=1:
        return hfail(o,40301)
    at=hget(o,HSC_DROP)
    if at<HMC_TEMP or at>=HMC_TEMP_END or at%32!=0:
        return hfail(o,40302)
    hzero(o,at,32)
    hzero(o,hget(o,HSC_BLOCK)+at-HMC_TEMP,32)
    return hsc_again(o,hget(o,HSC_DROP_RETURN))

def hsc_key_length(which:u64) -> u64:
    if which==0 or which==3:
        return 7
    if which==1:
        return 9
    if which==2:
        return 6
    if which==4 or which==5:
        return 4
    return 0

def hsc_lookup(o:mutbuf,target:u64,key:u64,after:u64,missing:u64) -> u32:
    if hsc_key_length(key)==0 or target==0 or missing>1:
        return hfail(o,40100)
    hput(o,HSC_TARGET,target)
    hput(o,HSC_KEY,key)
    hput(o,HSC_LOOK_RETURN,after)
    hput(o,HSC_ALLOW_MISSING,missing)
    hput(o,HSC_MISSING,0)
    hwithin(o,HSC_TARGET_COPY,target,32)
    return hsc_again(o,40100)

def hsc_lookup_step(o:mutbuf,phase:u64) -> u32:
    target=hget(o,HSC_TARGET)
    i=0
    while i<32:
        if byte(o,target+i)!=byte(o,HSC_TARGET_COPY+i):
            return hfail(o,40101)
        i=i+1
    if phase==40100:
        key=hget(o,HSC_KEY)
        return hsc_issue(o,40101,HV_Q6,2,0,0,4,0,hget(o,HSC_BLOCK)+512+key*16,hsc_key_length(key))
    if phase==40101:
        if hsc_owned(o,phase,HMC_TEMP)==False:
            return hfail(o,40102)
        return hsc_again(o,40102)
    if phase==40102:
        return hsc_issue(o,40103,HV_Q6,9,target,HMC_TEMP,0,0,0,0)
    if phase==40103:
        if hsc_complete(o,phase)==False:
            return hfail(o,40103)
        if hget(o,HV_STATUS)==3 and hget(o,HSC_ALLOW_MISSING)==1:
            if hget(o,HV_OWNED_REMAINING)!=0:
                return hfail(o,40104)
            hput(o,HSC_MISSING,1)
        else:
            if hget(o,HV_STATUS)!=0 or hv_take_owned(o,HMC_TEMP+32)==False:
                return hfail(o,40105)
            hwithin(o,hget(o,HSC_BLOCK)+32,HMC_TEMP+32,32)
        return hsc_again(o,40104)
    if phase==40104:
        return hsc_drop(o,HMC_TEMP,hget(o,HSC_LOOK_RETURN))
    return hfail(o,40199)

def hsc_row(o:mutbuf,target:u64,index:u64,to:u64,after:u64) -> u32:
    hput(o,HSC_ROW_TARGET,target)
    hput(o,HSC_ROW_INDEX,index)
    hput(o,HSC_ROW_DEST,to)
    hput(o,HSC_ROW_RETURN,after)
    hwithin(o,HSC_ROW_COPY,target,32)
    return hsc_issue(o,40201,HV_Q1,23,target,0,index,1,0,0)

def hsc_row_finish(o:mutbuf) -> u32:
    if hsc_complete(o,40201)==False or hget(o,HV_STATUS)!=0 or hget(o,HV_ROW_COUNT)!=1 or hget(o,HMC_VALUE_REPLY+16)!=5:
        return hfail(o,40201)
    target=hget(o,HSC_ROW_TARGET)
    i=0
    while i<32:
        if byte(o,target+i)!=byte(o,HSC_ROW_COPY+i):
            return hfail(o,40202)
        i=i+1
    to=hget(o,HSC_ROW_DEST)
    if hv_take_row_owned(o,0,1,to)==False or hget(o,HV_OWNED_REMAINING)!=0:
        return hfail(o,40203)
    hwithin(o,hget(o,HSC_BLOCK)+to-HMC_TEMP,to,32)
    return hsc_again(o,hget(o,HSC_ROW_RETURN))

def hsc_scalar(o:mutbuf,at:u64,n:u64) -> bool:
    if n==2:
        return (byte(o,at)==105 or byte(o,at)==117) and byte(o,at+1)==56
    if n==3:
        if byte(o,at)!=105 and byte(o,at)!=117:
            return False
        a=byte(o,at+1)
        b=byte(o,at+2)
        return (a==49 and b==54) or (a==51 and b==50) or (a==54 and b==52)
    if n==4:
        a=byte(o,at)
        b=byte(o,at+1)
        c=byte(o,at+2)
        d=byte(o,at+3)
        return (a==98 and b==111 and c==111 and d==108) or (a==117 and b==110 and c==105 and d==116)
    if n==5:
        return (byte(o,at)==105 or byte(o,at)==117) and byte(o,at+1)==115 and byte(o,at+2)==105 and byte(o,at+3)==122 and byte(o,at+4)==101
    return False

def hsc_start(o:mutbuf) -> u32:
    if hd_source(o)==False or hget(o,HD_OPERATION)!=HP_ATTRIBUTE or hget(o,HD_CHOICE)!=2 or hget(o,HD_READY)!=hget(o,HMC_SEQUENCE):
        return hfail(o,40002)
    if hget(o,HSC_SEQUENCE)==hget(o,HMC_SEQUENCE) or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0:
        return hfail(o,40003)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
            return hfail(o,40004)
        i=i+32
    document=hp_slot(o,hget(o,HD_RESULT_ID))
    if document==0:
        return hfail(o,40005)
    block=halloc(o,2048)
    if block==0:
        return HMC_RESIZE
    hzero(o,HSC_PHASE,HSC_CAPTURE_N)
    hzero(o,block,2048)
    hput(o,HSC_BLOCK,block)
    hput(o,HSC_WIRE,block+608)
    hput(o,HSC_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,HSC_DOCUMENT,hget(o,HD_RESULT_ID))
    hput(o,HSC_RESULT,HMC_MAX)
    hwithin(o,HSC_DOCUMENT_COPY,document,32)
    hput(o,block+512,32497657166461029)
    hput(o,block+528,7957695015192261990)
    store(o,block+536,115)
    hput(o,block+544,126913623515504)
    hput(o,block+560,32491060197614962)
    hput(o,block+576,1701667182)
    hput(o,block+592,1701869940)
    return hsc_again(o,40010)

def hsc_loop(o:mutbuf,phase:u64) -> u32:
    if phase==40500:
        if hget(o,HSC_FUNCTION_INDEX)==hget(o,HSC_FUNCTION_N):
            return hsc_again(o,40800)
        if hget(o,HSC_FUNCTION_INDEX)>hget(o,HSC_FUNCTION_N):
            return hfail(o,40500)
        hput(o,HSC_ACCEPT,1)
        return hsc_row(o,HMC_TEMP+64,hget(o,HSC_FUNCTION_INDEX),HMC_TEMP+96,40501)
    if phase==40501:
        return hsc_lookup(o,HMC_TEMP+96,2,40502,0)
    if phase==40502:
        if hsc_move(o,HMC_TEMP+128,HMC_TEMP+32)==False:
            return hfail(o,40502)
        hput(o,HSC_TYPE_KIND,0)
        return hsc_again(o,40503)
    if phase==40503:
        return hsc_issue(o,40504,HV_Q6,7,HMC_TEMP+128,0,0,0,0,0)
    if phase==40504:
        if hsc_complete(o,phase)==False or hget(o,HV_STATUS)!=0 or hget(o,HMC_VALUE_REPLY+16)!=5:
            return hfail(o,40504)
        hput(o,HSC_ITEM_N,hget(o,HMC_VALUE_REPLY+48))
        hput(o,HSC_ITEM_INDEX,0)
        return hsc_again(o,40600)
    if phase==40600:
        i=hget(o,HSC_ITEM_INDEX)
        n=hget(o,HSC_ITEM_N)
        if i==n:
            return hsc_drop(o,HMC_TEMP+128,40620)
        if i>n:
            return hfail(o,40600)
        to=HMC_TEMP+160
        after=40601
        if hget(o,HSC_TYPE_KIND)==1:
            to=HMC_TEMP+192
            after=40603
        return hsc_row(o,HMC_TEMP+128,i,to,after)
    if phase==40601:
        return hsc_lookup(o,HMC_TEMP+160,5,40602,0)
    if phase==40602:
        if hsc_move(o,HMC_TEMP+192,HMC_TEMP+32)==False:
            return hfail(o,40602)
        return hsc_again(o,40603)
    if phase==40603:
        return hsc_issue(o,40604,HV_Q6,7,HMC_TEMP+192,0,0,0,0,0)
    if phase==40604:
        if hsc_complete(o,phase)==False or hget(o,HV_STATUS)!=0:
            return hfail(o,40604)
        n=hget(o,HMC_VALUE_REPLY+72)
        if hget(o,HMC_VALUE_REPLY+16)!=4 or n<2 or n>5:
            hput(o,HSC_ACCEPT,0)
            hput(o,HSC_CLEAN_INDEX,HMC_TEMP+32)
            return hsc_again(o,40700)
        hput(o,HSC_BYTES_N,n)
        return hsc_again(o,40605)
    if phase==40605:
        return hsc_issue(o,40606,HV_Q6,19,HMC_TEMP+192,0,0,hget(o,HSC_BYTES_N),0,0)
    if phase==40606:
        if hsc_complete(o,phase)==False or hget(o,HV_STATUS)!=0 or hget(o,HMC_VALUE_REPLY+16)!=4 or hget(o,HMC_VALUE_REPLY+56)!=0 or hget(o,HMC_VALUE_REPLY+64)!=hget(o,HSC_BYTES_N):
            return hfail(o,40606)
        if hsc_scalar(o,HMC_VALUE_REPLY+8192,hget(o,HSC_BYTES_N))==False:
            hput(o,HSC_ACCEPT,0)
            hput(o,HSC_CLEAN_INDEX,HMC_TEMP+32)
            return hsc_again(o,40700)
        return hsc_drop(o,HMC_TEMP+192,40607)
    if phase==40607:
        if hget(o,HSC_TYPE_KIND)==0:
            return hsc_drop(o,HMC_TEMP+160,40608)
        return hsc_again(o,40608)
    if phase==40608:
        hput(o,HSC_ITEM_INDEX,hget(o,HSC_ITEM_INDEX)+1)
        return hsc_again(o,40600)
    if phase==40620:
        if hget(o,HSC_TYPE_KIND)==1:
            return hsc_lookup(o,HMC_TEMP+96,4,40623,0)
        hput(o,HSC_TYPE_KIND,1)
        return hsc_lookup(o,HMC_TEMP+96,3,40621,0)
    if phase==40621:
        if hsc_move(o,HMC_TEMP+128,HMC_TEMP+32)==False:
            return hfail(o,40621)
        return hsc_again(o,40503)
    if phase==40623:
        if hsc_move(o,HMC_TEMP+256,HMC_TEMP+32)==False:
            return hfail(o,40623)
        return hsc_again(o,40624)
    if phase==40624:
        return hsc_issue(o,40625,HV_Q7,16,HMC_TEMP+224,HMC_TEMP+256,0,0,0,0)
    if phase==40625:
        if hsc_complete(o,phase)==False or hget(o,HV_STATUS)!=0:
            return hfail(o,40625)
        hput(o,HSC_CLEAN_INDEX,HMC_TEMP+32)
        return hsc_again(o,40700)
    if phase==40700:
        i=hget(o,HSC_CLEAN_INDEX)
        while i<=HMC_TEMP+256:
            hput(o,HSC_CLEAN_INDEX,i+32)
            if i!=HMC_TEMP+64 and i!=HMC_TEMP+224 and hget(o,i+24)==1:
                return hsc_drop(o,i,40700)
            i=i+32
        hput(o,HSC_FUNCTION_INDEX,hget(o,HSC_FUNCTION_INDEX)+1)
        return hsc_again(o,40500)
    return hfail(o,40799)

def hsc_step(o:mutbuf) -> u32:
    phase=hget(o,HSC_PHASE)
    if phase==0:
        return hsc_start(o)
    if hsc_source(o)==False:
        return hfail(o,40006)
    if phase>=40100 and phase<=40104:
        return hsc_lookup_step(o,phase)
    if phase==40201:
        return hsc_row_finish(o)
    if phase==40301:
        return hsc_drop_finish(o)
    if phase>=40500 and phase<=40700:
        return hsc_loop(o,phase)
    if phase==40010:
        return hsc_issue(o,40011,HV_Q7,3,0,0,0,0,0,0)
    if phase==40011:
        if hsc_owned(o,phase,HMC_TEMP+224)==False:
            return hfail(o,40011)
        return hsc_lookup(o,hp_slot(o,hget(o,HSC_DOCUMENT)),0,40012,1)
    if phase==40012:
        if hget(o,HSC_MISSING)==0:
            return hsc_again(o,40810)
        return hsc_lookup(o,hp_slot(o,hget(o,HSC_DOCUMENT)),1,40013,0)
    if phase==40013:
        if hsc_move(o,HMC_TEMP+64,HMC_TEMP+32)==False:
            return hfail(o,40013)
        return hsc_again(o,40014)
    if phase==40014:
        return hsc_issue(o,40015,HV_Q6,7,HMC_TEMP+64,0,0,0,0,0)
    if phase==40015:
        if hsc_complete(o,phase)==False or hget(o,HV_STATUS)!=0 or hget(o,HMC_VALUE_REPLY+16)!=5:
            return hfail(o,40015)
        hput(o,HSC_FUNCTION_N,hget(o,HMC_VALUE_REPLY+48))
        return hsc_again(o,40500)
    if phase==40800 or phase==40810:
        at=HMC_TEMP+224
        if phase==40810:
            at=HMC_TEMP+32
        return hsc_issue(o,40801,HV_Q21,125,at,0,1,0,0,0)
    if phase==40801:
        if hsc_owned(o,phase,HMC_TEMP+288)==False:
            return hfail(o,40801)
        return hsc_again(o,40802)
    if phase==40802:
        identifier=hp_adopt(o,HMC_TEMP+288)
        if identifier==HMC_MAX:
            return HMC_RESIZE
        hzero(o,hget(o,HSC_BLOCK)+288,32)
        hput(o,HSC_RESULT,identifier)
        hwithin(o,HSC_RESULT_COPY,hp_slot(o,identifier),32)
        hput(o,HSC_CLEAN_INDEX,HMC_TEMP)
        return hsc_again(o,40900)
    if phase==40900:
        i=hget(o,HSC_CLEAN_INDEX)
        while i<HMC_TEMP_END:
            hput(o,HSC_CLEAN_INDEX,i+32)
            if hget(o,i+24)==1:
                return hsc_drop(o,i,40900)
            i=i+32
        return hsc_again(o,40990)
    if phase==40990:
        if hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or hget(o,HSC_RESULT)==HMC_MAX:
            return hfail(o,40990)
        i=HMC_TEMP
        while i<HMC_TEMP_END:
            if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
                return hfail(o,40991)
            i=i+32
        at=hget(o,HSC_WIRE)
        end=hw_u64(o,at,hget(o,HSC_RESULT),hget(o,HMC_PROFILE))
        if end==0:
            return hfail(o,40992)
        hput(o,HMC_RESULT,at)
        hput(o,HMC_RESULT_N,end-at)
        hput(o,HMC_VALUE,hget(o,HSC_RESULT))
        hput(o,HMC_OBJECT_OUTCOME,0)
        hput(o,HMC_OBJECT_CLASSIFICATION,0)
        hput(o,HMC_OBJECT_FINISHED,hget(o,HMC_SEQUENCE))
        hput(o,HD_PHASE,0)
        # Retire only completed private scratch; keep the sequence replay guard.
        hzero(o,HSC_DOCUMENT,HSC_CAPTURE_N-16)
        hput(o,HSC_PHASE,0)
        return 0
    return hfail(o,40999)
'''


def bind(source,common,protocol,pool,wire,record):
    wanted={'hd_source','hd_bytes_unchanged'}
    held=[n for n in ast.parse(record.SOURCE).body if isinstance(n,ast.FunctionDef)and n.name in wanted]
    assert {n.name for n in held}==wanted
    tree=ast.parse(source+'\n'+SOURCE+'\n'+pool.SOURCE+'\n'+wire.SOURCE)
    tree.body+=held
    constants={**record.C,**C}
    class Constants(ast.NodeTransformer):
        def visit_Name(self,node):
            if isinstance(node.ctx,ast.Load)and node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]),node)
            return node
    return protocol.bind(ast.unparse(ast.fix_missing_locations(Constants().visit(tree))),common)
