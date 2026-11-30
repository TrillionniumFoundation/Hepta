"""Native reference, membership and exact sequence continuations.

The private dispatcher retains the full outer permission and the actual
owned source slots.  It performs no policy analysis.  Release is completed
only by the real Value retirement receipt; an unknown receipt retains the
pending slot and never becomes a successful or replayable release.
"""
import ast

C = dict(
    HT_PHASE=12672, HT_SEQUENCE=12680, HT_IDENTIFIER=12688,
    HT_OPERATION=12696, HT_OTHER=12704, HT_RESULT_ID=12712,
    HT_OUTCOME=12720, HT_WIRE=12728, HT_WIRE_N=12736,
    HT_BOOLEAN=12744, HT_CHOICE=12752, HT_DROP_INDEX=12760,
    HT_AFTER_DROP=12768, HT_RELEASED=12776, HT_TEXT=12784,
    HT_TEXT_N=12792, HT_ERROR_CLASS=12800,
    HT_SOURCE_COPY=12832, HT_OTHER_COPY=12864, HT_OUTER_COPY=12928,
)

SOURCE = r'''
def ht_again(o:mutbuf,phase:u64) -> u32:
    hput(o,HT_PHASE,phase)
    return HMC_CONTINUE

def ht_source(o:mutbuf) -> bool:
    if hv_outer(o)==False or hget(o,HT_SEQUENCE)!=hget(o,HMC_SEQUENCE):
        return False
    if hget(o,HT_IDENTIFIER)!=hget(o,HMC_ISSUED+8) or hget(o,HT_OTHER)!=hget(o,HMC_ISSUED+16) or hget(o,HT_OPERATION)!=hget(o,HMC_PRIMITIVE):
        return False
    i=0
    while i<128:
        if byte(o,HMC_ISSUED+i)!=byte(o,HT_OUTER_COPY+i):
            return False
        i=i+1
    base=hget(o,HMC_POOL)
    n=hget(o,HMC_POOL_N)
    identifier=hget(o,HT_IDENTIFIER)
    if identifier>=n or n>576460752303423487 or base<HMC_DATA or hspan(o,base,n*32)==False:
        return False
    slot=base+identifier*32
    if hget(o,HT_OPERATION)==HP_RELEASE:
        state=hget(o,slot+24)
        if hget(o,HT_RELEASED)==1:
            return hget(o,slot)==0 and hget(o,slot+8)==0 and hget(o,slot+16)==0 and state==0
        if state!=1 and state!=3:
            return False
        i=0
        while i<24:
            if byte(o,slot+i)!=byte(o,HT_SOURCE_COPY+i):
                return False
            i=i+1
        return True
    slot=hp_slot(o,identifier)
    if slot==0:
        return False
    i=0
    while i<32:
        if byte(o,slot+i)!=byte(o,HT_SOURCE_COPY+i):
            return False
        i=i+1
    if hget(o,HT_OPERATION)==HP_CONTAINS:
        slot=hp_slot(o,hget(o,HT_OTHER))
        if slot==0:
            return False
        i=0
        while i<32:
            if byte(o,slot+i)!=byte(o,HT_OTHER_COPY+i):
                return False
            i=i+1
    return True

def ht_issue(o:mutbuf,phase:u64,magic:u64,operation:u64,a:u64,b:u64,arg0:u64,tail:u64,n:u64) -> u32:
    if ht_source(o)==False:
        return hfail(o,37001)
    result=hv_issue(o,magic,operation,a,b,0,arg0,0,tail,n,phase)
    if hget(o,HV_PENDING)==1:
        hput(o,HT_PHASE,phase)
    return result

def ht_complete(o:mutbuf,phase:u64) -> bool:
    return ht_source(o) and hv_complete(o,phase)

def ht_owned(o:mutbuf,phase:u64,slot:u64) -> bool:
    return ht_complete(o,phase) and hget(o,HV_STATUS)==0 and hv_take_owned(o,slot)

def ht_start(o:mutbuf) -> u32:
    if hv_outer(o)==False or hget(o,HT_SEQUENCE)==hget(o,HMC_SEQUENCE) or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0:
        return hfail(o,37002)
    operation=hget(o,HMC_PRIMITIVE)
    if operation!=HP_RELEASE and operation!=HP_INDEX and operation!=HP_SEQUENCE_TYPE and operation!=HP_TUPLE and operation!=HP_CONTAINS:
        return hfail(o,37003)
    if hget(o,HMC_PROFILE)!=HMC_HEAP and hget(o,HMC_PROFILE)!=HMC_STATIC:
        return hfail(o,37013)
    if hget(o,HMC_ISSUED+24)!=0 or hget(o,HMC_ISSUED+32)!=0 or hget(o,HMC_ISSUED+40)!=0 or hget(o,HMC_ISSUED+48)!=0:
        return hfail(o,37014)
    if operation!=HP_INDEX and operation!=HP_CONTAINS and hget(o,HMC_ISSUED+16)!=0:
        return hfail(o,37015)
    at=hp_slot(o,hget(o,HMC_ISSUED+8))
    if at==0:
        return hfail(o,37004)
    other=0
    if operation==HP_CONTAINS:
        other=hp_slot(o,hget(o,HMC_ISSUED+16))
        if other==0:
            return hfail(o,37005)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
            return hfail(o,37006)
        i=i+32
    hzero(o,HT_PHASE,HT_OUTER_COPY+128-HT_PHASE)
    hput(o,HT_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,HT_IDENTIFIER,hget(o,HMC_ISSUED+8))
    hput(o,HT_OTHER,hget(o,HMC_ISSUED+16))
    hput(o,HT_OPERATION,operation)
    hwithin(o,HT_SOURCE_COPY,at,32)
    hwithin(o,HT_OUTER_COPY,HMC_ISSUED,128)
    if other!=0:
        hwithin(o,HT_OTHER_COPY,other,32)
    if operation==HP_RELEASE:
        return ht_again(o,37010)
    if operation==HP_INDEX:
        return ht_again(o,37100)
    if operation==HP_CONTAINS:
        return ht_again(o,37200)
    if operation==HP_SEQUENCE_TYPE:
        return ht_again(o,37300)
    return ht_again(o,37400)

def ht_wire(o:mutbuf,kind:u64) -> u32:
    at=halloc(o,36)
    if at==0:
        return HMC_RESIZE
    end=0
    if kind==0:
        hput(o,at,0)
        hput(o,at+8,0)
        end=at+16
    elif kind==1:
        end=hw_bool(o,at,hget(o,HT_BOOLEAN))
    elif kind==2:
        end=hw_u64(o,at,hget(o,HT_RESULT_ID),hget(o,HMC_PROFILE))
    if end<=at or end>at+36:
        return hfail(o,37007)
    hput(o,HT_WIRE,at)
    hput(o,HT_WIRE_N,end-at)
    hput(o,HT_DROP_INDEX,HMC_TEMP)
    hput(o,HT_AFTER_DROP,37999)
    return ht_again(o,37900)

def ht_drop(o:mutbuf) -> u32:
    if hget(o,HT_PHASE)==37901:
        if ht_complete(o,37901)==False or hget(o,HV_KNOWN)!=1 or hget(o,HV_CONSUMED)!=1:
            return hfail(o,37901)
        at=hget(o,HT_DROP_INDEX)
        hzero(o,at,32)
        hput(o,HT_DROP_INDEX,at+32)
        hput(o,HT_PHASE,37900)
    i=hget(o,HT_DROP_INDEX)
    while i<HMC_TEMP_END:
        state=hget(o,i+24)
        if state==1:
            hput(o,HT_DROP_INDEX,i)
            return ht_issue(o,37901,HV_Q5,78,i,0,0,0,0)
        if state==2:
            hzero(o,i,32)
        elif state!=0 or hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0:
            return hfail(o,37902)
        i=i+32
    return ht_again(o,hget(o,HT_AFTER_DROP))

def ht_delivered(o:mutbuf,phase:u64,normal:u64) -> u32:
    if ht_complete(o,phase)==False or hget(o,HV_KNOWN)!=1 or hget(o,HV_DELIVERED)!=1:
        return hfail(o,37008)
    disposition=hget(o,HV_DISPOSITION)
    if disposition!=1 and disposition!=2:
        return hfail(o,37009)
    if hv_take_owned(o,HMC_TEMP+64)==False:
        return hfail(o,37011)
    if disposition==2:
        return ht_again(o,37890)
    if hget(o,HV_STATUS)!=0 or hget(o,HV_LOCAL_PENDING)!=0:
        return hfail(o,37012)
    return ht_again(o,normal)

def ht_bool(o:mutbuf,phase:u64) -> u32:
    if phase==37500:
        return ht_issue(o,37501,HV_Q6,7,HMC_TEMP+64,0,0,0,0)
    if phase==37501:
        if ht_complete(o,phase)==False or hget(o,HV_STATUS)!=0 or hget(o,HMC_VALUE_REPLY+16)!=1 or hget(o,HMC_VALUE_REPLY+72)!=1:
            return hfail(o,37501)
        return ht_again(o,37502)
    if phase==37502:
        result=hv_issue(o,HV_Q6,19,HMC_TEMP+64,0,0,0,1,0,0,37503)
        if hget(o,HV_PENDING)==1:
            hput(o,HT_PHASE,37503)
        return result
    if ht_complete(o,37503)==False or hget(o,HV_STATUS)!=0 or hget(o,HMC_VALUE_REPLY+16)!=1 or hget(o,HMC_VALUE_REPLY+56)!=0 or hget(o,HMC_VALUE_REPLY+64)!=1:
        return hfail(o,37503)
    value=byte(o,HMC_VALUE_REPLY+8192)
    if value>1:
        return hfail(o,37504)
    hput(o,HT_BOOLEAN,value)
    if hget(o,HT_OPERATION)==HP_SEQUENCE_TYPE and value==0 and hget(o,HT_CHOICE)==0:
        hput(o,HT_CHOICE,1)
        hput(o,HT_DROP_INDEX,HMC_TEMP+32)
        hput(o,HT_AFTER_DROP,37302)
        return ht_again(o,37900)
    return ht_again(o,37701)

def ht_finish(o:mutbuf) -> u32:
    if ht_source(o)==False or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or hget(o,HMC_OBJECT_FINISHED)!=0:
        return hfail(o,37990)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
            return hfail(o,37991)
        i=i+32
    at=hget(o,HT_WIRE)
    n=hget(o,HT_WIRE_N)
    outcome=hget(o,HT_OUTCOME)
    if outcome>1:
        return hfail(o,37992)
    if outcome==1:
        if at!=0 or n!=0 or hp_slot(o,hget(o,HT_RESULT_ID))==0:
            return hfail(o,37993)
    elif at<HMC_DATA or n<16 or hspan(o,at,n)==False or hget(o,at+8)!=n-16:
        return hfail(o,37994)
    hput(o,HMC_VALUE,hget(o,HT_RESULT_ID))
    hput(o,HMC_RESULT,at)
    hput(o,HMC_RESULT_N,n)
    hput(o,HMC_OBJECT_OUTCOME,outcome)
    hput(o,HMC_OBJECT_CLASSIFICATION,0)
    hput(o,HMC_OBJECT_FINISHED,hget(o,HMC_SEQUENCE))
    hput(o,HT_PHASE,0)
    return 0

def ht_step(o:mutbuf) -> u32:
    if hv_outer(o)==False or hget(o,HMC_OBJECT_FINISHED)!=0:
        return hfail(o,37020)
    phase=hget(o,HT_PHASE)
    if phase==0:
        return ht_start(o)
    if ht_source(o)==False:
        return hfail(o,37021)
    source=hp_slot(o,hget(o,HT_IDENTIFIER))
    if phase==37010:
        if hp_release_begin(o,hget(o,HT_IDENTIFIER))==0:
            return hfail(o,37022)
        return ht_again(o,37011)
    if phase==37011:
        return ht_issue(o,37012,HV_Q5,78,hget(o,HMC_POOL_PENDING_SLOT),0,0,0,0)
    if phase==37012:
        if ht_complete(o,phase)==False:
            return hfail(o,37023)
        if hp_release_finish(o,hget(o,HT_IDENTIFIER),hget(o,HV_KNOWN),hget(o,HV_CONSUMED),hget(o,HV_LOCAL_PENDING),hget(o,HV_QUEUE_PENDING))==False:
            return hfail(o,37024)
        hput(o,HT_RELEASED,1)
        return ht_again(o,37700)
    if phase==37100:
        at=halloc(o,20)
        if at==0:
            return HMC_RESIZE
        value=hget(o,HT_OTHER)
        n=1
        running=value
        while running>=10:
            running=running//10
            n=n+1
        i=n
        while i!=0:
            i=i-1
            store(o,at+i,48+value%10)
            value=value//10
        hput(o,HT_TEXT,at)
        hput(o,HT_TEXT_N,n)
        return ht_again(o,37101)
    if phase==37101:
        return ht_issue(o,37102,HV_Q6,2,0,0,2,hget(o,HT_TEXT),hget(o,HT_TEXT_N))
    if phase==37102:
        if ht_owned(o,phase,HMC_TEMP)==False:
            return hfail(o,37102)
        return ht_again(o,37103)
    if phase==37103:
        return ht_issue(o,37104,HV_Q7,12,source,HMC_TEMP,0,0,0)
    if phase==37104:
        if ht_owned(o,phase,HMC_TEMP+64)==False:
            return hfail(o,37104)
        return ht_again(o,37710)
    if phase==37200:
        return ht_issue(o,37201,HV_Q21,127,hp_slot(o,hget(o,HT_OTHER)),source,0,0,0)
    if phase==37201:
        return ht_delivered(o,phase,37500)
    if phase==37300:
        return ht_issue(o,37301,HV_Q6,36,source,0,0,0,0)
    if phase==37301:
        if ht_owned(o,phase,HMC_TEMP)==False:
            return hfail(o,37301)
        return ht_again(o,37302)
    if phase==37302:
        if hget(o,HT_CHOICE)==1:
            return ht_issue(o,37303,HV_Q4,46,0,0,28,0,0)
        return ht_issue(o,37303,HV_Q6,32,0,0,8,0,0)
    if phase==37303:
        if ht_owned(o,phase,HMC_TEMP+32)==False:
            return hfail(o,37303)
        return ht_again(o,37304)
    if phase==37304:
        return ht_issue(o,37305,HV_Q1,8,HMC_TEMP+32,HMC_TEMP,0,0,0)
    if phase==37305:
        if ht_complete(o,phase)==False or hget(o,HV_STATUS)!=0 or hget(o,HMC_VALUE_REPLY+16)!=1 or hget(o,HMC_VALUE_REPLY+48)>1:
            return hfail(o,37305)
        if hget(o,HMC_VALUE_REPLY+48)==1:
            hput(o,HT_BOOLEAN,1)
            return ht_again(o,37701)
        return ht_again(o,37306)
    if phase==37306:
        return ht_issue(o,37307,HV_Q21,138,HMC_TEMP+32,HMC_TEMP,0,0,0)
    if phase==37307:
        return ht_delivered(o,phase,37500)
    if phase==37400:
        return ht_issue(o,37401,HV_Q11,40,source,0,0,0,0)
    if phase==37401:
        if ht_owned(o,phase,HMC_TEMP+64)==False:
            return hfail(o,37401)
        return ht_again(o,37710)
    if phase>=37500 and phase<=37503:
        return ht_bool(o,phase)
    if phase>=37700 and phase<=37702:
        return ht_wire(o,phase-37700)
    if phase==37710 or phase==37890:
        identifier=hp_adopt(o,HMC_TEMP+64)
        if identifier==HMC_MAX:
            return HMC_RESIZE
        hput(o,HT_RESULT_ID,identifier)
        if phase==37890:
            hput(o,HT_OUTCOME,1)
            hput(o,HT_DROP_INDEX,HMC_TEMP)
            hput(o,HT_AFTER_DROP,37999)
            return ht_again(o,37900)
        return ht_again(o,37702)
    if phase==37900 or phase==37901:
        return ht_drop(o)
    if phase==37999:
        return ht_finish(o)
    return hfail(o,37998)
'''


def bind(source, common, protocol, pool, wire):
    tree = ast.parse(source+'\n'+SOURCE+'\n'+pool.SOURCE+'\n'+wire.SOURCE)
    class Constants(ast.NodeTransformer):
        def visit_Name(self,node):
            if isinstance(node.ctx,ast.Load) and node.id in C:
                return ast.copy_location(ast.Constant(C[node.id]),node)
            return node
    return protocol.bind(ast.unparse(ast.fix_missing_locations(Constants().visit(tree))),common)
