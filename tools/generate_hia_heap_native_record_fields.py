"""Actual VerifiedProgram fields for the complete native heap owner.

The fixed continuation reads the real native record and retains its complete
source capability and issued permission. Canonical bytes are copied exactly
from the immutable native byte Value and independently shadowed before any
digest or typed export can consume them. The three continuation codes select
fixed native leaves inside the same owner; they are never entry addresses.
"""
import ast

C = dict(
 HD_EXPORT=73, HD_DIGEST=74, HD_SCALARS=75,
 HD_PHASE=9120, HD_SEQUENCE=9128, HD_IDENTIFIER=9136, HD_CHOICE=9144,
 HD_OPERATION=9152, HD_KIND=9160, HD_BYTES_N=9168, HD_CURSOR=9176,
 HD_CHUNK=9184, HD_BYTES=9192, HD_BYTES_SHADOW=9200, HD_RESULT_ID=9208,
 HD_READY=9216, HD_WIRE=9224, HD_WIRE_N=9232, HD_OUTCOME=9240,
 HD_DROP_INDEX=9248, HD_AFTER_DROP=9256, HD_BYTES_READY=9264,
 HD_BOOLEAN=9272, HD_OUTER_COPY=9280, HD_SOURCE_COPY=9408,
 HD_FIELD_COPY=9440, HD_DIGEST_BYTES=9472,
)

SOURCE=r'''
def hd_again(o:mutbuf,phase:u64) -> u32:
    hput(o,HD_PHASE,phase)
    return HMC_CONTINUE

def hd_bytes_unchanged(o:mutbuf) -> bool:
    at=hget(o,HD_BYTES)
    n=hget(o,HD_BYTES_N)
    held=hget(o,HD_BYTES_SHADOW)
    if at<HMC_DATA or held!=at+n or hspan(o,at,n)==False or hspan(o,held,n)==False:
        return False
    i=0
    while i<n:
        if byte(o,at+i)!=byte(o,held+i):
            return False
        i=i+1
    return True

def hd_source(o:mutbuf) -> bool:
    if hv_outer(o)==False or hget(o,HD_SEQUENCE)!=hget(o,HMC_SEQUENCE):
        return False
    if hget(o,HD_IDENTIFIER)!=hget(o,HMC_ISSUED+8) or hget(o,HD_CHOICE)!=hget(o,HMC_ISSUED+16) or hget(o,HD_OPERATION)!=hget(o,HMC_PRIMITIVE):
        return False
    source=hp_slot(o,hget(o,HD_IDENTIFIER))
    if source==0:
        return False
    i=0
    while i<128:
        if byte(o,HMC_ISSUED+i)!=byte(o,HD_OUTER_COPY+i):
            return False
        i=i+1
    i=0
    while i<32:
        if byte(o,source+i)!=byte(o,HD_SOURCE_COPY+i):
            return False
        i=i+1
    if hget(o,HD_BYTES_READY)!=0 and hd_bytes_unchanged(o)==False:
        return False
    return True

def hd_issue(o:mutbuf,phase:u64,magic:u64,op:u64,a:u64,arg0:u64,arg1:u64,tail:u64,n:u64) -> u32:
    if hd_source(o)==False:
        return hfail(o,39001)
    result=hv_issue(o,magic,op,a,0,0,arg0,arg1,tail,n,phase)
    if hget(o,HV_PENDING)==1:
        hput(o,HD_PHASE,phase)
    return result

def hd_complete(o:mutbuf,phase:u64) -> bool:
    return hd_source(o) and hv_complete(o,phase)

def hd_owned(o:mutbuf,phase:u64,slot:u64) -> bool:
    return hd_complete(o,phase) and hget(o,HV_STATUS)==0 and hv_take_owned(o,slot)

def hd_start(o:mutbuf) -> u32:
    if hv_outer(o)==False or hget(o,HD_SEQUENCE)==hget(o,HMC_SEQUENCE) or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0:
        return hfail(o,39002)
    operation=hget(o,HMC_PRIMITIVE)
    choice=hget(o,HMC_ISSUED+16)
    if operation!=HP_DOCUMENT and operation!=HP_ATTRIBUTE:
        return hfail(o,39003)
    if (operation==HP_DOCUMENT and choice!=0) or choice>3:
        return hfail(o,39004)
    if hget(o,HMC_PROFILE)!=HMC_HEAP and hget(o,HMC_PROFILE)!=HMC_STATIC:
        return hfail(o,39005)
    i=24
    while i<=48:
        if hget(o,HMC_ISSUED+i)!=0:
            return hfail(o,39006)
        i=i+8
    source=hp_slot(o,hget(o,HMC_ISSUED+8))
    if source==0:
        return hfail(o,39007)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
            return hfail(o,39008)
        i=i+32
    hzero(o,HD_PHASE,HD_FIELD_COPY+32-HD_PHASE)
    hput(o,HD_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,HD_IDENTIFIER,hget(o,HMC_ISSUED+8))
    hput(o,HD_CHOICE,choice)
    hput(o,HD_OPERATION,operation)
    hput(o,HD_RESULT_ID,HMC_MAX)
    hwithin(o,HD_SOURCE_COPY,source,32)
    hwithin(o,HD_OUTER_COPY,HMC_ISSUED,128)
    return hd_again(o,39010)

def hd_drop(o:mutbuf) -> u32:
    if hget(o,HD_PHASE)==39801:
        if hd_complete(o,39801)==False or hget(o,HV_KNOWN)!=1 or hget(o,HV_CONSUMED)!=1:
            return hfail(o,39801)
        at=hget(o,HD_DROP_INDEX)
        hzero(o,at,32)
        hput(o,HD_DROP_INDEX,at+32)
        hput(o,HD_PHASE,39800)
    i=hget(o,HD_DROP_INDEX)
    while i<HMC_TEMP_END:
        state=hget(o,i+24)
        if state==1:
            hput(o,HD_DROP_INDEX,i)
            return hd_issue(o,39801,HV_Q5,78,i,0,0,0,0)
        if state==2:
            hzero(o,i,32)
        elif state!=0 or hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0:
            return hfail(o,39802)
        i=i+32
    return hd_again(o,hget(o,HD_AFTER_DROP))

def hd_ready(o:mutbuf) -> u32:
    if hd_source(o)==False or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or hget(o,HMC_OBJECT_FINISHED)!=0:
        return hfail(o,39900)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
            return hfail(o,39901)
        i=i+32
    hput(o,HD_READY,hget(o,HMC_SEQUENCE))
    if hget(o,HD_OPERATION)==HP_ATTRIBUTE and hget(o,HD_CHOICE)==3:
        at=halloc(o,17)
        if at==0:
            return HMC_RESIZE
        end=hw_bool(o,at,hget(o,HD_BOOLEAN))
        if end!=at+17:
            return hfail(o,39902)
        hput(o,HMC_VALUE,HMC_MAX)
        hput(o,HMC_RESULT,at)
        hput(o,HMC_RESULT_N,17)
        hput(o,HMC_OBJECT_OUTCOME,0)
        hput(o,HMC_OBJECT_CLASSIFICATION,0)
        hput(o,HMC_OBJECT_FINISHED,hget(o,HMC_SEQUENCE))
        hput(o,HD_PHASE,0)
        return 0
    if hget(o,HD_BYTES_READY)!=1 or hd_bytes_unchanged(o)==False:
        return hfail(o,39903)
    if hget(o,HD_OPERATION)==HP_ATTRIBUTE and hget(o,HD_CHOICE)<2:
        return HD_DIGEST
    if hp_slot(o,hget(o,HD_RESULT_ID))==0:
        return hfail(o,39904)
    if hget(o,HD_OPERATION)==HP_ATTRIBUTE:
        return HD_SCALARS
    return HD_EXPORT

def hd_record_step(o:mutbuf) -> u32:
    if hv_outer(o)==False or hget(o,HMC_OBJECT_FINISHED)!=0:
        return hfail(o,39020)
    phase=hget(o,HD_PHASE)
    if phase==0:
        return hd_start(o)
    if hd_source(o)==False:
        return hfail(o,39021)
    if phase==39010:
        field=0
        if hget(o,HD_OPERATION)==HP_ATTRIBUTE and (hget(o,HD_CHOICE)==1 or hget(o,HD_CHOICE)==3):
            field=1
        return hd_issue(o,39011,HV_Q4,43,hp_slot(o,hget(o,HD_IDENTIFIER)),field,0,0,0)
    if phase==39011:
        if hd_owned(o,phase,HMC_TEMP)==False:
            return hfail(o,39011)
        hwithin(o,HD_FIELD_COPY,HMC_TEMP,32)
        return hd_again(o,39012)
    if phase==39012:
        return hd_issue(o,39013,HV_Q6,7,HMC_TEMP,0,0,0,0)
    if phase==39013:
        if hd_complete(o,phase)==False or hget(o,HV_STATUS)!=0:
            return hfail(o,39013)
        kind=hget(o,HMC_VALUE_REPLY+16)
        if hget(o,HD_OPERATION)==HP_ATTRIBUTE and hget(o,HD_CHOICE)==3:
            value=1
            if kind==0:
                value=0
            hput(o,HD_BOOLEAN,value)
            hput(o,HD_DROP_INDEX,HMC_TEMP)
            hput(o,HD_AFTER_DROP,39900)
            return hd_again(o,39800)
        if kind==0 and hget(o,HD_OPERATION)==HP_ATTRIBUTE and hget(o,HD_CHOICE)==1:
            return hd_again(o,39014)
        if kind!=7:
            return hfail(o,39016)
        n=hget(o,HMC_VALUE_REPLY+72)
        if n>9223372036854775799:
            return hfail(o,39017)
        hput(o,HD_BYTES_N,n)
        return hd_again(o,39100)
    if phase==39014:
        return hd_issue(o,39015,HV_Q5,78,HMC_TEMP,0,0,0,0)
    if phase==39015:
        if hd_complete(o,phase)==False or hget(o,HV_KNOWN)!=1 or hget(o,HV_CONSUMED)!=1:
            return hfail(o,39015)
        hzero(o,HMC_TEMP,32)
        return hd_again(o,39018)
    if phase==39018:
        return hd_issue(o,39011,HV_Q4,43,hp_slot(o,hget(o,HD_IDENTIFIER)),0,0,0,0)
    if phase==39100:
        n=hget(o,HD_BYTES_N)
        at=halloc(o,n*2+8)
        if at==0:
            return HMC_RESIZE
        hput(o,HD_BYTES,at)
        hput(o,HD_BYTES_SHADOW,at+n)
        return hd_again(o,39101)
    if phase==39101:
        i=hget(o,HD_CURSOR)
        n=hget(o,HD_BYTES_N)
        if i==n:
            hwithin(o,hget(o,HD_BYTES_SHADOW),hget(o,HD_BYTES),n)
            hput(o,HD_BYTES_READY,1)
            if hget(o,HD_OPERATION)==HP_ATTRIBUTE and hget(o,HD_CHOICE)<2:
                hput(o,HD_DROP_INDEX,HMC_TEMP)
                hput(o,HD_AFTER_DROP,39900)
                return hd_again(o,39800)
            return hd_again(o,39200)
        if i>n:
            return hfail(o,39101)
        take=n-i
        if take>8192:
            take=8192
        hput(o,HD_CHUNK,take)
        return hd_issue(o,39102,HV_Q6,19,HMC_TEMP,i,take,0,0)
    if phase==39102:
        if hd_complete(o,phase)==False or hget(o,HV_STATUS)!=0 or hget(o,HMC_VALUE_REPLY+16)!=7:
            return hfail(o,39102)
        at=hget(o,HD_CURSOR)
        n=hget(o,HD_CHUNK)
        if hget(o,HMC_VALUE_REPLY+56)!=at or hget(o,HMC_VALUE_REPLY+64)!=n or at>hget(o,HD_BYTES_N) or n>hget(o,HD_BYTES_N)-at:
            return hfail(o,39103)
        i=0
        while i<32:
            if byte(o,HMC_TEMP+i)!=byte(o,HD_FIELD_COPY+i):
                return hfail(o,39104)
            i=i+1
        hwithin(o,hget(o,HD_BYTES)+at,HMC_VALUE_REPLY+8192,n)
        hput(o,HD_CURSOR,at+n)
        return hd_again(o,39101)
    if phase==39200:
        n=hget(o,HD_BYTES_N)
        at=hget(o,HD_BYTES)
        if n==0:
            at=0
        return hd_issue(o,39201,HV_Q10,1,0,0,0,at,n)
    if phase==39201:
        if hd_owned(o,phase,HMC_TEMP+32)==False:
            return hfail(o,39201)
        return hd_again(o,39202)
    if phase==39202:
        identifier=hp_adopt(o,HMC_TEMP+32)
        if identifier==HMC_MAX:
            return HMC_RESIZE
        hput(o,HD_RESULT_ID,identifier)
        hput(o,HD_DROP_INDEX,HMC_TEMP)
        hput(o,HD_AFTER_DROP,39900)
        return hd_again(o,39800)
    if phase==39800 or phase==39801:
        return hd_drop(o)
    if phase==39900:
        return hd_ready(o)
    return hfail(o,39999)
'''


def bind(source, common, protocol, pool, wire):
    tree=ast.parse(source+'\n'+SOURCE+'\n'+pool.SOURCE+'\n'+wire.SOURCE)
    class Constants(ast.NodeTransformer):
        def visit_Name(self,node):
            if isinstance(node.ctx,ast.Load)and node.id in C:
                return ast.copy_location(ast.Constant(C[node.id]),node)
            return node
    return protocol.bind(ast.unparse(ast.fix_missing_locations(Constants().visit(tree))),common)
