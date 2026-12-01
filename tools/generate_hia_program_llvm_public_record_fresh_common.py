"""Fresh verification custody for the real LLVM record owner."""
from tools import generate_hia_program_llvm_public_record_common as original
C=dict(original.C)
C.update(R_Q13=int.from_bytes(b'HIABVQ13','little'),F_VERSION=34816,F_ROOT=34824,F_BIND_ENTRY=34832,F_VERIFY_ENTRY=34840,F_ROOT_ENTRY=34848,F_MODE=34856,
 F_FRONT_STARTED=34864,F_FRONT_BOUND=34872,F_FRONT_RETIRED=34880,F_VFY_ACTIVE=34888,F_XQ_ACTIVE=34896,
 F_PAYLOAD=34904,F_PAYLOAD_N=34928,F_PAYLOAD_PTR=34936,F_CORE_PTR=34944,F_CORE_N=34952,
 F_ORIGINAL_PTR=34960,F_ORIGINAL_N=34968,F_PROFILE=34976,F_INPUT_HASH=34984,F_FORMAT=34992,
 F_ERROR=35000,F_DETAIL=35008,F_UNKNOWN=35016,F_PENDING=35024,F_FLOW=35032,F_XDELIVER=35040,
 F_CLEANED=35048,F_PAYLOAD_ENTRY=35056,F_PAYLOAD_CONTEXT=35064,
 F_FRONT=65536,F_VERIFY_OUT=1114112,
 F_BIND_REQUEST=int.from_bytes(b'HIARTBQ1','little'),F_BIND_REPLY=int.from_bytes(b'HIARTBR1','little'),
 F_FRONT_MAGIC=int.from_bytes(b'HIARTFC1','little'),F_VERIFY_MAGIC=int.from_bytes(b'HIARTVC1','little'),
 F_VERIFY_REQUEST=int.from_bytes(b'HIARTVQ1','little'),F_VERIFY_REPLY=int.from_bytes(b'HIARTVR1','little'),
 F_ERROR_REQUEST=int.from_bytes(b'HIARTXQ1','little'),F_ERROR_REPLY=int.from_bytes(b'HIARTXR1','little'),
 F_PAYLOAD_REQUEST=int.from_bytes(b'HIABPY01','little'),F_PAYLOAD_REPLY=int.from_bytes(b'HIABPYR1','little'),
 F_NORM=int.from_bytes(b'HIAVCF01','little'),
 F_REQUEST=int.from_bytes(b'HIAPLFQ1','little'),F_REPLY=int.from_bytes(b'HIAPLFR1','little'))
COMMON=original.COMMON
old="""def r_clean(w:mutbuf) -> u32:
    put(w,R_CLEAN_INDEX,32)
    return jump(w,600)"""
new="""def r_clean(w:mutbuf) -> u32:
    if get(w,F_VERSION)==2 and get(w,R_RETIRING)!=0 and get(w,F_CLEANED)==0:
        put(w,F_FLOW,3)
        return jump(w,880)
    put(w,R_CLEAN_INDEX,32)
    return jump(w,600)"""
assert COMMON.count(old)==1
COMMON=COMMON.replace(old,new)
COMMON+=r'''
def f_request(w:mutbuf,magic:u64,op:u64) -> u64:
    return r_request(w,magic,op)

def f_front(w:mutbuf,next:u64,op:u64) -> u32:
    f_request(w,F_BIND_REQUEST,op)
    put(w,F_FRONT_STARTED,1)
    return r_invoke(w,next,2,get(w,R_BASE)+R_RQ,128,get(w,R_BASE)+F_FRONT,1048576)

def f_verify(w:mutbuf,next:u64) -> u32:
    return r_invoke(w,next,3,get(w,R_BASE)+R_RQ,128,get(w,R_BASE)+F_VERIFY_OUT,524288)

def f_payload(w:mutbuf,next:u64,op:u64) -> u32:
    f_request(w,F_PAYLOAD_REQUEST,op)
    copy_within(w,F_PAYLOAD,R_RQ+24,24)
    return r_invoke(w,next,4,get(w,R_BASE)+R_RQ,128,get(w,R_BASE)+R_VR,512)

def f_front_valid(w:mutbuf) -> bool:
    at=F_FRONT+1024
    return get(w,RESULT)==0 and get(w,at)==F_BIND_REPLY and get(w,at+88)==1 and get(w,at+80)<=1 and get(w,at+96)<=1

def f_front_live(w:mutbuf) -> bool:
    if get(w,F_FRONT)!=F_FRONT_MAGIC or get(w,F_FRONT+8)!=get(w,16):
        return False
    if get(w,F_FRONT+24)!=get(w,F_ROOT) or get(w,F_FRONT+32)!=get(w,40) or get(w,F_FRONT+40)!=get(w,48) or get(w,F_FRONT+48)!=256:
        return False
    if get(w,F_FRONT+128)!=1 or get(w,F_FRONT+248)!=1 or get(w,F_FRONT+88)==0:
        return False
    at=F_FRONT+16384
    return get(w,at)==F_VERIFY_MAGIC and get(w,at+8)==get(w,40) and get(w,at+16)==get(w,48) and get(w,at+24)==256 and get(w,at+40)!=0 and get(w,at+48)!=0 and get(w,at+56)==256

def f_unknown(w:mutbuf,detail:u64) -> u32:
    put(w,F_UNKNOWN,1)
    put(w,R_UNKNOWN,1)
    put(w,F_ERROR,19)
    put(w,F_DETAIL,detail)
    if get(w,F_FLOW)==0 or get(w,F_FLOW)==3:
        return r_unknown(w)
    return jump(w,849)

def f_error(w:mutbuf,status:u64,detail:u64) -> u32:
    put(w,F_ERROR,choose(status==0,11,status))
    put(w,F_DETAIL,detail)
    return jump(w,849)

def f_stop(w:mutbuf,detail:u64) -> u32:
    put(w,F_PENDING,1)
    put(w,R_CLEAN_ERROR,11)
    put(w,F_DETAIL,detail)
    if get(w,F_FLOW)==3:
        put(w,R_STATE,5)
        return jump(w,699)
    return jump(w,849)

def f_reply(o:mutbuf,w:mutbuf) -> u32:
    clear(o,0,128)
    put(o,0,F_REPLY)
    put(o,8,choose(get(w,F_UNKNOWN)!=0,19,choose(get(w,F_ERROR)==0,get(w,R_CLEAN_ERROR),get(w,F_ERROR))))
    put(o,16,get(w,F_FORMAT))
    if get(w,F_ERROR)==0 and get(w,F_UNKNOWN)==0 and get(w,F_PAYLOAD)!=0:
        put(o,24,get(w,F_CORE_PTR))
        put(o,32,get(w,F_CORE_N))
        put(o,40,get(w,F_ORIGINAL_PTR))
        put(o,48,get(w,F_ORIGINAL_N))
        put(o,56,get(w,F_PROFILE))
        put(o,64,get(w,F_INPUT_HASH))
    if get(w,F_XDELIVER)==1 and get(w,R_REFS+30*32+24)==1:
        f_deliver(o,w)
    return f_reply_facts(o,w)

def f_deliver(o:mutbuf,w:mutbuf) -> u64:
    i=0
    while i<24:
        store(o,72+i,byte(w,R_REFS+30*32+i))
        i=i+1
    put(o,96,1)
    clear(w,R_REFS+30*32,32)
    put(w,F_XDELIVER,0)
    return 0

def f_reply_facts(o:mutbuf,w:mutbuf) -> u32:
    unknown=get(w,F_UNKNOWN)|get(w,R_UNKNOWN)
    put(o,104,choose(unknown==0,1,0))
    pending=get(w,F_PENDING)|get(w,R_MAP_PENDING)|get(w,R_QUEUE_PENDING)
    put(o,112,choose(pending==0,0,1))
    put(o,120,get(w,F_DETAIL))
    return 0

'''
def write_module(name,source,entry='advance'):
    original.capture.C.update(C)
    return original.capture.write_module(name,source+'\n'+COMMON,entry)
