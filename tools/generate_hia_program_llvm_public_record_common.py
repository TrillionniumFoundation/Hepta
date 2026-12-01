"""Fixed record construction from the completed native LLVM workspace."""
from tools import generate_hia_clang_capture_common as capture
C=dict(PHASE=256,RESULT=264,ERROR=272,ERROR_NO=280,
 R_STATE=104,R_MODE=112,R_BASE=312,R_SOURCE=320,R_SN=328,R_OUTPUT=336,R_ON=344,
 R_MAP=352,R_MAP_CAP=360,R_MAP_NEED=368,R_INDEX=376,R_COUNT=384,R_CLEAN_INDEX=392,
 R_PRIMARY=408,R_RETIRING=424,R_MAP_PENDING=432,R_QUEUE_PENDING=440,R_CLEAN_ERROR=448,
 R_UNKNOWN=456,R_AFTER=464,R_SCALAR_SOURCE=472,R_SCALAR_N=480,R_SCALAR_KIND=488,R_HOLD=496,
 R_PARENT=128,R_PARENT_N=136,R_TOKEN=72,R_TOKEN_HELD=96,
 R_EXPORT_AT=216,R_EXPORT_INDEX=224,R_IR_N=232,R_SCHEMA=240,R_TARGET=248,R_LAYOUT=288,
 R_REFS=512,R_RQ=2048,R_VR=4096,R_TEXT=24576,
 R_REQUEST=int.from_bytes(b'HIAPLRQ1','little'),R_REPLY=int.from_bytes(b'HIAPLRR1','little'),
 R_META=int.from_bytes(b'HIALLR01','little'),R_Q5=int.from_bytes(b'HIABVQ05','little'),
 R_Q6=int.from_bytes(b'HIABVQ06','little'),R_Q7=int.from_bytes(b'HIABVQ07','little'),
 R_Q11=int.from_bytes(b'HIABVQ11','little'),R_V1=int.from_bytes(b'HIABVR01','little'),
 R_V2=int.from_bytes(b'HIABVR02','little'),R_WORK=4<<20,R_INNER=512<<20,
 P_IR=29<<20,P_META=278<<20,P_META_N=336,P_IR_N=328,
 P_IMPL_SHA=368,P_CORE_SHA=400,P_IR_SHA=432,P_INPUT_SHA=1664,P_INPUT_HASH=1696)
COMMON=r'''
def r_invoke(w:mutbuf,next:u64,role:u64,si:u64,sn:u64,oi:u64,on:u64) -> u32:
    put(w,PHASE,next)
    put(w,160,role)
    put(w,168,si)
    put(w,176,sn)
    put(w,184,oi)
    put(w,192,on)
    put(w,200,0)
    put(w,208,0)
    return 2

def r_value(w:mutbuf,next:u64,si:u64,sn:u64) -> u32:
    return r_invoke(w,next,1,si,sn,get(w,R_BASE)+R_VR,16384)

def r_copy(w:mutbuf,next:u64,si:u64,oi:u64,n:u64) -> u32:
    return r_invoke(w,next,0,si,n,oi,n)

def r_request(w:mutbuf,magic:u64,op:u64) -> u64:
    clear(w,R_RQ,128)
    put(w,R_RQ,magic)
    put(w,R_RQ+8,op)
    return 0

def r_argument(w:mutbuf,at:u64,slot:u64) -> u64:
    copy_within(w,R_REFS+slot*32,R_RQ+at,24)
    return 0

def copy_within(w:mutbuf,source:u64,target:u64,n:u64) -> u64:
    i=0
    while i<n:
        store(w,target+i,byte(w,source+i))
        i=i+1
    return 0

def r_valid(w:mutbuf,magic:u64) -> bool:
    return get(w,RESULT)==0 and get(w,R_VR)==magic

def r_success(w:mutbuf) -> bool:
    return r_valid(w,R_V1) and get(w,R_VR+8)==0

def r_hold(w:mutbuf,slot:u64) -> bool:
    if r_valid(w,R_V1)==False or get(w,R_REFS+slot*32+24)!=0:
        put(w,R_UNKNOWN,1)
        return False
    if get(w,R_VR+24)!=0:
        if get(w,R_VR+32)==0 or get(w,R_VR+40)==0:
            put(w,R_UNKNOWN,1)
            return False
        copy_within(w,R_VR+24,R_REFS+slot*32,24)
        put(w,R_REFS+slot*32+24,1)
    return get(w,R_VR+8)==0 and get(w,R_REFS+slot*32+24)==1

def r_drop(w:mutbuf,next:u64,slot:u64) -> u32:
    r_request(w,R_Q5,78)
    r_argument(w,24,slot)
    return r_value(w,next,get(w,R_BASE)+R_RQ,128)

def r_released(w:mutbuf,slot:u64) -> bool:
    if r_valid(w,R_V2)==False or get(w,R_VR+88)!=1 or get(w,R_VR+96)>1 or get(w,R_VR+104)>1 or get(w,R_VR+112)>1 or get(w,R_VR+120)!=1:
        put(w,R_UNKNOWN,1)
        return False
    put(w,R_MAP_PENDING,get(w,R_MAP_PENDING)|get(w,R_VR+104))
    put(w,R_QUEUE_PENDING,get(w,R_VR+112))
    if get(w,R_VR+8)!=0 and get(w,R_VR+112)==0:
        put(w,R_CLEAN_ERROR,get(w,R_VR+8))
    if get(w,R_VR+96)==1:
        clear(w,R_REFS+slot*32,32)
    return get(w,R_VR+96)==1 and get(w,R_VR+104)==0

def r_clean(w:mutbuf) -> u32:
    put(w,R_CLEAN_INDEX,32)
    return jump(w,600)

def r_fail(w:mutbuf,code:u64,detail:u64) -> u32:
    if get(w,ERROR)==0:
        put(w,ERROR,code)
        put(w,ERROR_NO,detail)
    if get(w,R_MODE)==0:
        put(w,R_RETIRING,1)
    put(w,R_STATE,4)
    return r_clean(w)

def r_unknown(w:mutbuf) -> u32:
    put(w,R_UNKNOWN,1)
    put(w,ERROR,19)
    put(w,R_STATE,5)
    return jump(w,699)

def r_failure(w:mutbuf) -> u32:
    if r_valid(w,R_V1)==False or get(w,R_UNKNOWN)!=0:
        return r_unknown(w)
    return r_fail(w,choose(get(w,R_VR+8)==5,5,11),get(w,R_VR+8))

def r_pending(w:mutbuf) -> u32:
    put(w,R_CLEAN_ERROR,11)
    put(w,R_STATE,5)
    return jump(w,699)

def r_scalar(w:mutbuf,next:u64,source:u64,n:u64,kind:u64,slot:u64) -> u32:
    if n>16777216:
        return r_fail(w,2,901)
    put(w,R_AFTER,next)
    put(w,R_SCALAR_SOURCE,source)
    put(w,R_SCALAR_N,n)
    put(w,R_SCALAR_KIND,kind)
    put(w,R_HOLD,slot)
    put(w,R_MAP_NEED,(n+128+4095)&18446744073709547520)
    r_request(w,R_Q6,2)
    put(w,R_RQ+96,n)
    put(w,R_RQ+104,kind)
    return jump(w,17)

def r_hex(s:readbuf,w:mutbuf,offset:u64) -> u64:
    i=0
    while i<32:
        value=byte(s,offset+i)
        high=value>>4
        low=value&15
        store(w,R_TEXT+2*i,choose(high<10,48+high,87+high))
        store(w,R_TEXT+2*i+1,choose(low<10,48+low,87+low))
        i=i+1
    return 64

def r_retry(w:mutbuf) -> u32:
    r_request(w,R_Q5,93)
    return r_value(w,606,get(w,R_BASE)+R_RQ,128)

def r_reply(o:mutbuf,w:mutbuf) -> u32:
    clear(o,0,128)
    put(o,0,R_REPLY)
    code=choose(get(w,ERROR)==0,get(w,R_CLEAN_ERROR),get(w,ERROR))
    put(o,8,choose(get(w,R_UNKNOWN)!=0,19,code))
    put(o,16,get(w,ERROR_NO))
    if get(w,R_PRIMARY)!=0 and get(w,R_REFS+29*32+24)==1:
        r_deliver(o,w)
    return r_reply_facts(o,w)

def r_deliver(o:mutbuf,w:mutbuf) -> u64:
    i=0
    while i<24:
        store(o,24+i,byte(w,R_REFS+29*32+i))
        i=i+1
    put(o,64,1)
    put(o,96,1)
    clear(w,R_REFS+29*32,32)
    put(w,R_PRIMARY,0)
    return 0

def r_reply_facts(o:mutbuf,w:mutbuf) -> u32:
    put(o,48,get(w,R_IR_N))
    put(o,56,get(w,R_COUNT))
    put(o,72,get(w,R_UNKNOWN))
    pending=get(w,R_MAP)!=0 or get(w,R_MAP_PENDING)!=0 or get(w,R_QUEUE_PENDING)!=0
    put(o,80,choose(pending,1,0))
    put(o,88,choose(get(w,R_UNKNOWN)==0,1,0))
    pending=get(w,R_MAP)!=0 or get(w,R_MAP_PENDING)!=0
    put(o,104,choose(pending,1,0))
    put(o,112,get(w,R_QUEUE_PENDING))
    put(o,120,choose(get(w,R_STATE)==6,1,0))
    return 0
'''
def write_module(name,source,entry='advance'):
    capture.C.update(C)
    return capture.write_module(name,source+'\n'+COMMON,entry)
