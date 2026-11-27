"""Native build_program_native composer.

One HIA algorithm body.  Its fixed mechanical bridge calls the existing
fresh-record/public emit/compiler policies and the separately loaded seven
body budget product.  No request carries an entry pointer or an authority bit.
"""
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_program_llvm_common as llvm
ROOT=Path(__file__).resolve().parents[1]
BASE=2097152+(496<<20)
C=dict(
 REQUEST=int.from_bytes(b'HIACVPB1','little'),REPLY=int.from_bytes(b'HIAPBUR1','little'),
 MAGIC=int.from_bytes(b'HIAPBCW1','little'),ROOT_MAGIC=int.from_bytes(b'HIAGLOW1','little'),
 PU_MAGIC=int.from_bytes(b'HIAPUBW1','little'),PUB_REQUEST=int.from_bytes(b'HIACVPU1','little'),
 PUB_REPLY=int.from_bytes(b'HIAPLUR1','little'),PUB_BIND=int.from_bytes(b'HIACVB03','little'),
 PUB_RETIRE=int.from_bytes(b'HIACVPC1','little'),
 REC_BIND=int.from_bytes(b'HIAPLRB2','little'),REC_REQUEST=int.from_bytes(b'HIAPLRQ1','little'),
 REC_REPLY=int.from_bytes(b'HIAPLRR1','little'),FRESH_REPLY=int.from_bytes(b'HIAPLFR1','little'),
 LOAD_REQUEST=int.from_bytes(b'HIANLCF1','little'),LOAD_REPLY=int.from_bytes(b'HIANLCR1','little'),
 BUD_REQUEST=int.from_bytes(b'HIABGV01','little'),BUD_REPLY=int.from_bytes(b'HIABGVR1','little'),
 V5=int.from_bytes(b'HIABVQ05','little'),V6=int.from_bytes(b'HIABVQ06','little'),
 V7=int.from_bytes(b'HIABVQ07','little'),V11=int.from_bytes(b'HIABVQ11','little'),
 R1=int.from_bytes(b'HIABVR01','little'),R2=int.from_bytes(b'HIABVR02','little'),
 DEFERRED=int.from_bytes(b'HIABVD01','little'),NONE=(1<<64)-1,BAD=(1<<32)-3,
 ROOT_N=2048,OUTER_N=538968064,INNER=2097152,INNER_N=536870912,
 PU_BASE=2097152+(294<<20),PU_GUARD=2097152+(294<<20)+16376,
 RECORD=2097152+(292<<20),RECORD_N=4194304,
 CORE=2097152+4194304,ORIGINAL=2097152+20971520,
 BUD_OUT=2097152+(324<<20),BUD_OUT_N=160<<20,
 LOAD_WORK_N=25<<20,LOAD_OUT_N=131072,LOAD_MAP_N=(25<<20)+131072,
 CHILD_MAP_N=2097152,CHILD_OUT_N=1049088,
 BASE=BASE,STATE_MAGIC=BASE,SELF=BASE+8,ROOT_PTR=BASE+16,PID=BASE+24,
 STATE=BASE+32,PHASE=BASE+40,FEEDBACK=BASE+48,ERROR=BASE+56,DETAIL=BASE+64,
 UNKNOWN=BASE+72,QUEUE_PENDING=BASE+80,GUARD=BASE+88,OPERATION=BASE+96,
 SOURCE=BASE+104,SOURCE_N=BASE+112,SOURCE_FD=BASE+120,SOURCE_HELD=BASE+128,
 CHILD_MAP=BASE+136,CHILD_N=BASE+144,PUBLIC_ACTIVE=BASE+152,
 RECORD_ACTIVE=BASE+160,RECORD_READY=BASE+168,
 LOADER_MAP=BASE+176,LOADER_N=BASE+184,LOADER_STATE=BASE+192,LOADER_ENTRY=BASE+200,
 LOADER_CAP=BASE+208,LOADER_CAP_HELD=BASE+232,BUDGET_ACTIVE=BASE+240,
 CORE_N=BASE+248,ORIGINAL_N=BASE+256,PROFILE=BASE+264,
 COPY_PTR=BASE+272,COPY_N=BASE+280,INDEX=BASE+288,TEMP=BASE+296,
 NEXT=BASE+304,NONCE=BASE+312,DISPOSITION=BASE+320,
 LOCAL_PENDING=BASE+328,CLEAN_RETURN=BASE+336,OLD_STATUS=BASE+344,
 NEWMAP_KIND=BASE+352,ORIGIN_CAPTURED=BASE+360,FRONT_BIND=BASE+368,FRONT_VERIFY=BASE+376,
 LOCK=BASE+384,ACTIVE=BASE+392,
 REPLY_AT=BASE+512,SYS=BASE+768,TIMEVAL=BASE+840,
 FACT_SELF=BASE+896,FACT_ROOT=BASE+904,FACT_SOURCE=BASE+912,FACT_SOURCE_N=BASE+920,
 CALL_S=BASE+928,CALL_SN=BASE+936,CALL_O=BASE+944,CALL_ON=BASE+952,
 CALL_W=BASE+960,CALL_WN=BASE+968,
 REFS=BASE+1024,INPUT=BASE+2048,RQ=BASE+4096,FRAME=BASE+8192,VR=BASE+16384,
)
HELPERS=r'''
def get(o:mutbuf,p:u64) -> u64:
    v=0
    i=0
    while i<8:
        v=v|(byte(o,p+i)<<(8*i))
        i=i+1
    return v

def word(s:readbuf,p:u64) -> u64:
    v=0
    i=0
    while i<8:
        v=v|(byte(s,p+i)<<(8*i))
        i=i+1
    return v

def put(o:mutbuf,p:u64,v:u64) -> u64:
    i=0
    while i<8:
        store(o,p+i,(v>>(8*i))&255)
        i=i+1
    return 0

def clear(o:mutbuf,p:u64,n:u64) -> u64:
    i=0
    while i<n:
        store(o,p+i,0)
        i=i+1
    return 0

def within(o:mutbuf,d:u64,p:u64,n:u64) -> u64:
    i=0
    while i<n:
        store(o,d+i,byte(o,p+i))
        i=i+1
    return 0

def from_source(s:readbuf,o:mutbuf,d:u64,p:u64,n:u64) -> u64:
    i=0
    while i<n:
        store(o,d+i,byte(s,p+i))
        i=i+1
    return 0

def jump(o:mutbuf,phase:u64) -> u32:
    put(o,PHASE,phase)
    return 7

def failed(value:u64) -> bool:
    return value>=18446744073709547521

def ref(slot:u64) -> u64:
    return REFS+32*slot

def capture(o:mutbuf,slot:u64,at:u64) -> bool:
    p=ref(slot)
    if get(o,p+24)!=0 or get(o,at)==0 or get(o,at+8)==0 or get(o,at+16)==0:
        put(o,UNKNOWN,1)
        return False
    within(o,p,at,24)
    put(o,p+24,1)
    return True

def transfer(o:mutbuf,d:u64,s:u64) -> bool:
    if get(o,ref(d)+24)!=0 or get(o,ref(s)+24)!=1:
        put(o,UNKNOWN,1)
        return False
    within(o,ref(d),ref(s),32)
    clear(o,ref(s),32)
    return True

def request(o:mutbuf,magic:u64,op:u64,slot:u64) -> u64:
    clear(o,RQ,256)
    put(o,RQ,magic)
    put(o,RQ+8,op)
    if slot!=NONE:
        within(o,RQ+24,ref(slot),24)
    return 0

def arg(o:mutbuf,at:u64,slot:u64) -> u64:
    within(o,RQ+at,ref(slot),24)
    return 0

def call(o:mutbuf,phase:u64,action:u64,s:u64,n:u64,p:u64,m:u64,w:u64,z:u64) -> u32:
    put(o,CALL_S,s)
    put(o,CALL_SN,n)
    put(o,CALL_O,p)
    put(o,CALL_ON,m)
    put(o,CALL_W,w)
    put(o,CALL_WN,z)
    put(o,PHASE,phase)
    return action

def value(o:mutbuf,phase:u64,n:u64) -> u32:
    clear(o,VR,192)
    return call(o,phase,4,get(o,SELF)+RQ,n,get(o,SELF)+VR,65536,get(o,ROOT_PTR)+512,256)

def simple(o:mutbuf,phase:u64,magic:u64,op:u64,slot:u64) -> u32:
    request(o,magic,op,slot)
    return value(o,phase,128)

def syscall(o:mutbuf,phase:u64,nr:u64,a:u64,b:u64,c:u64,d:u64,e:u64,f:u64) -> u32:
    put(o,SYS,nr)
    put(o,SYS+8,a)
    put(o,SYS+16,b)
    put(o,SYS+24,c)
    put(o,SYS+32,d)
    put(o,SYS+40,e)
    put(o,SYS+48,f)
    put(o,PHASE,phase)
    return 1

def root_lock(o:mutbuf,phase:u64) -> u32:
    put(o,PHASE,phase)
    return 2

def root_unlock(o:mutbuf,phase:u64) -> u32:
    put(o,PHASE,phase)
    return 3

def root_wait(o:mutbuf,phase:u64) -> u32:
    put(o,TIMEVAL,0)
    put(o,TIMEVAL+8,10000000)
    return syscall(o,phase,202,get(o,ROOT_PTR)+64,128,1,get(o,SELF)+TIMEVAL,0,0)

def primary(o:mutbuf,slot:u64,disposition:u64) -> bool:
    if slot!=31 and transfer(o,31,slot)==False:
        return False
    put(o,DISPOSITION,disposition)
    return True

def bad(o:mutbuf,detail:u64) -> u32:
    put(o,UNKNOWN,1)
    put(o,ERROR,19)
    put(o,DETAIL,detail)
    return finish(o)

def stop(o:mutbuf,detail:u64) -> u32:
    put(o,LOCAL_PENDING,1)
    if get(o,ERROR)==0:
        put(o,ERROR,11)
    put(o,DETAIL,detail)
    return finish(o)

def abort(o:mutbuf,status:u64,detail:u64) -> u32:
    if get(o,ERROR)==0:
        put(o,ERROR,choose(status==0,11,status))
    put(o,DETAIL,detail)
    return jump(o,500)

def value_valid(o:mutbuf) -> bool:
    if get(o,FEEDBACK)!=0 or get(o,VR)!=R1:
        put(o,UNKNOWN,1)
        return False
    return True

def new_value(o:mutbuf,slot:u64) -> bool:
    if value_valid(o)==False:
        return False
    if get(o,VR+24)!=0:
        if capture(o,slot,VR+24)==False:
            return False
    elif get(o,VR+32)!=0 or get(o,VR+40)!=0:
        put(o,UNKNOWN,1)
        return False
    if get(o,RQ)==V11:
        if get(o,VR+128)!=DEFERRED or get(o,VR+136)!=1 or get(o,VR+144)>1 or get(o,VR+152)>1 or get(o,VR+160)!=1:
            put(o,UNKNOWN,1)
            return False
        if get(o,VR+152)==1:
            put(o,QUEUE_PENDING,1)
        if get(o,VR+144)==1:
            put(o,LOCAL_PENDING,1)
            return False
    return get(o,VR+8)==0 and get(o,ref(slot)+24)==1

def retained(o:mutbuf,slot:u64) -> bool:
    if value_valid(o)==False:
        return False
    if get(o,VR+96)==1:
        if capture(o,slot,VR+24)==False:
            return False
    elif get(o,VR+24)!=0 or get(o,VR+32)!=0 or get(o,VR+40)!=0:
        put(o,UNKNOWN,1)
        return False
    if get(o,VR+88)!=1 or get(o,VR+96)>1 or get(o,VR+104)>1 or get(o,VR+112)>1 or get(o,VR+120)!=1:
        put(o,UNKNOWN,1)
        return False
    if get(o,VR+112)==1:
        put(o,QUEUE_PENDING,1)
    return get(o,VR+96)==1 and get(o,VR+104)==0 and (get(o,VR+8)==0 or (get(o,VR+8)==11 and get(o,VR+112)==1))

def dropped(o:mutbuf,slot:u64) -> bool:
    if get(o,FEEDBACK)!=0 or get(o,VR)!=R2 or get(o,VR+88)!=1 or get(o,VR+96)>1 or get(o,VR+104)>1 or get(o,VR+112)>1 or get(o,VR+120)!=1:
        put(o,UNKNOWN,1)
        return False
    if get(o,VR+112)==1:
        put(o,QUEUE_PENDING,1)
    if get(o,VR+96)==1:
        clear(o,ref(slot),32)
    return get(o,VR+96)==1 and get(o,VR+104)==0

def vfailed(o:mutbuf,detail:u64) -> u32:
    if get(o,UNKNOWN)!=0:
        return bad(o,detail)
    if get(o,VR+8)==5:
        put(o,TEMP,detail)
        return jump(o,400)
    return abort(o,16,detail)

def scalar(o:mutbuf,phase:u64,index:u64) -> u32:
    request(o,V6,2,NONE)
    n=literal(o,index,RQ+128)
    put(o,RQ+96,n)
    put(o,RQ+104,choose(index==2,0,4))
    return value(o,phase,128+n)

def record(o:mutbuf,phase:u64,bind:u64,n:u64) -> u32:
    clear(o,VR,192)
    return call(o,phase,choose(bind==1,5,6),get(o,SELF)+RQ,n,get(o,SELF)+VR,128,get(o,SELF)+RECORD,RECORD_N)

def record_valid(o:mutbuf) -> bool:
    return get(o,FEEDBACK)==0 and get(o,VR)==REC_REPLY and get(o,VR+88)==1 and get(o,VR+72)==0 and get(o,VR+80)<=1 and get(o,VR+104)<=1 and get(o,VR+112)<=1

def loader(o:mutbuf,phase:u64,op:u64) -> u32:
    request(o,LOAD_REQUEST,op,NONE)
    if op==0:
        put(o,RQ+16,2)
        put(o,RQ+24,get(o,SOURCE_FD))
    if op==3:
        within(o,RQ+24,LOADER_CAP,24)
    clear(o,VR,256)
    return call(o,phase,8,get(o,SELF)+RQ,128,get(o,LOADER_MAP)+LOAD_WORK_N,LOAD_OUT_N,get(o,LOADER_MAP),LOAD_WORK_N)

def loader_valid(o:mutbuf) -> bool:
    return get(o,FEEDBACK)==0 and get(o,VR)==LOAD_REPLY and get(o,VR+88)==1 and get(o,VR+80)<=1 and get(o,VR+96)<=1 and get(o,VR+104)<=1

def budget(o:mutbuf,phase:u64,op:u64) -> u32:
    at=CORE-128
    clear(o,at,128)
    put(o,at,BUD_REQUEST)
    put(o,at+8,op)
    if op==0:
        put(o,at+16,get(o,CORE_N))
        within(o,at+24,ref(7),24)
        put(o,at+48,get(o,PROFILE))
    put(o,BUDGET_ACTIVE,1)
    return call(o,phase,9,get(o,SELF)+at,128+choose(op==0,get(o,CORE_N),0),get(o,SELF)+BUD_OUT,BUD_OUT_N,get(o,ROOT_PTR),ROOT_N)

def public(o:mutbuf,phase:u64,mode:u64) -> u32:
    clear(o,FRAME,256)
    put(o,FRAME,PUB_REQUEST)
    put(o,FRAME+8,mode)
    within(o,FRAME+16,ref(8),24)
    if mode==0:
        within(o,FRAME+136,ref(4),24)
        within(o,FRAME+160,ref(5),24)
    else:
        within(o,FRAME+40,ref(9),24)
        within(o,FRAME+64,ref(1),24)
        within(o,FRAME+88,ref(2),24)
        within(o,FRAME+112,ref(3),24)
        within(o,FRAME+184,ref(6),24)
    put(o,PUBLIC_ACTIVE,1)
    return call(o,phase,10,get(o,SELF)+FRAME,256,get(o,CHILD_MAP),CHILD_OUT_N,get(o,SELF),OUTER_N)

def public_valid(o:mutbuf) -> bool:
    return get(o,FEEDBACK)==0 and get(o,VR)==PUB_REPLY and get(o,VR+88)<=1 and get(o,VR+96)<=1 and get(o,VR+120)<=1

def finish(o:mutbuf) -> u32:
    clear(o,REPLY_AT,192)
    put(o,REPLY_AT,REPLY)
    put(o,REPLY_AT+8,choose(get(o,UNKNOWN)!=0,19,get(o,ERROR)))
    put(o,REPLY_AT+16,get(o,OPERATION))
    if get(o,ref(31)+24)==1:
        within(o,REPLY_AT+24,ref(31),24)
        put(o,REPLY_AT+48,get(o,DISPOSITION))
        put(o,REPLY_AT+96,1)
        clear(o,ref(31),32)
    pending=get(o,QUEUE_PENDING)|get(o,LOCAL_PENDING)
    put(o,REPLY_AT+80,choose(pending!=0,1,0))
    put(o,REPLY_AT+88,choose(get(o,UNKNOWN)==0,1,0))
    put(o,REPLY_AT+104,get(o,LOCAL_PENDING))
    put(o,REPLY_AT+112,get(o,DETAIL))
    put(o,REPLY_AT+120,choose(get(o,STATE)==3,1,0))
    put(o,REPLY_AT+128,get(o,QUEUE_PENDING))
    put(o,REPLY_AT+136,get(o,UNKNOWN))
    put(o,REPLY_AT+144,get(o,GUARD))
    return 0
'''

SOURCE=r'''
def advance(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    phase=get(o,PHASE)
    if phase==0:
        return begin(s,o,w)
    if phase<=11:
        return admission(s,o,w,phase)
    if phase>=20 and phase<=39:
        return verified(s,o,w,phase)
    if phase>=40 and phase<=49:
        return prepare_budget(s,o,w,phase)
    if phase>=50 and phase<=69:
        return run_budget(o,w,phase)
    if phase>=100 and phase<=129:
        return compiled(o,w,phase)
    if phase>=400 and phase<=419:
        return memory_error(o,w,phase)
    if phase>=500 and phase<=509:
        return cleanup(o,w,phase)
    if phase>=510 and phase<=519:
        return retire_loader(o,w,phase)
    if phase>=520 and phase<=539:
        return retire_values(o,w,phase)
    if phase>=550 and phase<=559:
        return retired(o,w,phase)
    return bad(o,999)

def input_at(slot:u64) -> u64:
    if slot==0:
        return 16
    if slot==1:
        return 64
    if slot==2:
        return 88
    if slot==3:
        return 112
    if slot==4:
        return 136
    if slot==5:
        return 160
    if slot==6:
        return 184
    return 208

def begin(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)!=256 or length(o)!=OUTER_N or length(w)!=ROOT_N or word(s,0)!=REQUEST or word(s,8)>1:
        return BAD
    if word(s,40)!=0 or word(s,48)!=0 or word(s,56)!=0:
        return BAD
    i=232
    while i<256:
        if word(s,i)!=0:
            return BAD
        i=i+8
    if word(s,8)==1:
        i=16
        while i<256:
            if word(s,i)!=0:
                return BAD
            i=i+8
        if get(o,STATE_MAGIC)!=MAGIC or get(o,SELF)!=get(o,FACT_SELF) or get(o,ROOT_PTR)!=get(o,FACT_ROOT) or get(o,STATE)<1 or get(o,STATE)>3:
            return BAD
        put(o,OPERATION,1)
        if get(o,STATE)==3 or get(o,UNKNOWN)!=0:
            return finish(o)
        put(o,ERROR,0)
        put(o,DETAIL,0)
        put(o,LOCAL_PENDING,0)
        return syscall(o,1,39,0,0,0,0,0,0)
    if word(s,16)==0 or word(s,24)==0 or word(s,32)==0 or word(s,64)==0 or word(s,72)==0 or word(s,80)==0:
        return BAD
    if get(o,STATE_MAGIC)!=0 or get(o,136)!=1 or get(o,PU_BASE)!=PU_MAGIC or get(o,PU_GUARD)!=1:
        return BAD
    if get(w,0)!=ROOT_MAGIC or get(w,16)!=get(o,FACT_ROOT) or get(o,PU_BASE+8)!=get(o,FACT_ROOT) or get(w,80)!=1:
        return BAD
    if get(w,40)!=get(o,40) or get(w,48)!=get(o,48) or get(w,56)!=256 or get(w,664)!=get(o,64):
        return BAD
    if get(o,112)!=1 or get(o,104)>2147483647:
        return BAD
    clear(o,BASE,384)
    clear(o,REFS,1024)
    put(o,STATE_MAGIC,MAGIC)
    put(o,SELF,get(o,FACT_SELF))
    put(o,ROOT_PTR,get(o,FACT_ROOT))
    put(o,SOURCE,get(o,FACT_SOURCE))
    put(o,SOURCE_N,get(o,FACT_SOURCE_N))
    put(o,STATE,1)
    put(o,NONCE,get(o,64))
    put(o,FRONT_BIND,get(o,PU_BASE+16))
    put(o,FRONT_VERIFY,get(o,PU_BASE+24))
    from_source(s,o,INPUT,0,256)
    return syscall(o,1,39,0,0,0,0,0,0)

def admission(s:readbuf,o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==1:
        pid=get(o,FEEDBACK)
        if pid==0 or failed(pid) or pid!=get(w,8):
            return bad(o,1)
        if get(o,OPERATION)==1:
            if pid!=get(o,PID):
                return bad(o,2)
            return jump(o,500)
        put(o,PID,pid)
        return root_lock(o,2)
    if phase==2:
        if get(o,FEEDBACK)!=0:
            return root_wait(o,3)
        if get(w,80)!=1 or get(w,72)==NONE or get(w,72)==0 or get(w,40)!=get(o,40) or get(w,664)!=get(o,NONCE):
            put(o,ERROR,6)
            return root_unlock(o,5)
        put(w,72,get(w,72)+1)
        put(o,GUARD,1)
        return root_unlock(o,4)
    if phase==3:
        return root_lock(o,2)
    if phase==4:
        if failed(get(o,FEEDBACK)):
            return abort(o,12,4)
        put(o,INDEX,0)
        return jump(o,10)
    if phase==5:
        return jump(o,500)
    if phase==10:
        i=get(o,INDEX)
        if i==8:
            return scalar(o,21,0)
        at=INPUT+input_at(i)
        if get(o,at)==0 and get(o,at+8)==0 and get(o,at+16)==0:
            put(o,INDEX,i+1)
            return jump(o,10)
        request(o,V5,91,NONE)
        within(o,RQ+24,at,24)
        return value(o,11,128)
    if phase==11:
        if retained(o,get(o,INDEX))==False:
            return vfailed(o,11)
        put(o,INDEX,get(o,INDEX)+1)
        return jump(o,10)
    return bad(o,12)

def verified(s:readbuf,o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==21:
        if new_value(o,20)==False:
            return vfailed(o,21)
        return scalar(o,22,1)
    if phase==22:
        if new_value(o,21)==False:
            return vfailed(o,22)
        clear(o,RECORD,2097152)
        request(o,REC_BIND,0,NONE)
        put(o,RQ+8,get(w,40))
        put(o,RQ+16,get(w,48))
        put(o,RQ+24,256)
        put(o,RQ+32,get(o,NONCE))
        put(o,RQ+40,get(o,SELF)+INNER)
        put(o,RQ+48,INNER_N)
        put(o,RQ+56,get(o,ROOT_PTR))
        put(o,RQ+64,get(o,PU_BASE+16))
        put(o,RQ+72,get(o,PU_BASE+24))
        put(o,RQ+80,get(o,PU_BASE+32))
        arg(o,96,0)
        arg(o,120,20)
        arg(o,144,21)
        put(o,RECORD_ACTIVE,1)
        return record(o,30,1,192)
    if phase==30:
        if record_valid(o)==False:
            return bad(o,30)
        if get(o,VR+112)==1:
            put(o,QUEUE_PENDING,1)
        if get(o,VR+8)!=0 or get(o,VR+104)!=0:
            return abort(o,11,30)
        put(o,RECORD_READY,1)
        put(o,INNER,4001)
        put(o,INNER+64,get(o,SELF)+INNER)
        clear(o,VR,192)
        return call(o,31,6,get(o,SELF)+INNER,INNER_N,get(o,SELF)+INNER+8192,128,get(o,SELF)+RECORD,RECORD_N)
    if phase==31:
        if get(o,FEEDBACK)!=0 or get(o,VR)!=FRESH_REPLY:
            return bad(o,31)
        if get(o,VR+96)==1:
            if capture(o,31,VR+72)==False:
                return bad(o,32)
            put(o,DISPOSITION,2)
        elif get(o,VR+96)!=0 or get(o,VR+72)!=0 or get(o,VR+80)!=0 or get(o,VR+88)!=0:
            return bad(o,33)
        if get(o,VR+104)!=1 or get(o,VR+112)>1:
            return bad(o,34)
        if get(o,ref(31)+24)==1:
            return jump(o,500)
        if get(o,VR+8)!=0 or get(o,VR+112)!=0:
            return abort(o,11,35)
        cn=get(o,VR+32)
        on=get(o,VR+48)
        profile=get(o,VR+56)
        if cn==0 or cn>8388608 or on==0 or on>8388608 or profile>4 or get(o,VR+64)!=1 or get(o,VR+24)==0 or get(o,VR+40)==0:
            return bad(o,36)
        put(o,CORE_N,cn)
        put(o,ORIGINAL_N,on)
        put(o,PROFILE,profile)
        at=CORE-128
        clear(o,at,128)
        put(o,at,V6)
        put(o,at+8,2)
        put(o,at+96,cn)
        put(o,at+104,7)
        return call(o,32,4,get(o,SELF)+at,128+cn,get(o,SELF)+VR,65536,get(w,48),256)
    if phase==32:
        if new_value(o,11)==False:
            return vfailed(o,37)
        if get(o,PROFILE)==0:
            return scalar(o,33,2)
        at=ORIGINAL-128
        clear(o,at,128)
        put(o,at,V6)
        put(o,at+8,2)
        put(o,at+96,get(o,ORIGINAL_N))
        put(o,at+104,7)
        return call(o,33,4,get(o,SELF)+at,128+get(o,ORIGINAL_N),get(o,SELF)+VR,65536,get(w,48),256)
    if phase==33:
        if new_value(o,12)==False:
            return vfailed(o,38)
        request(o,V5,67,11)
        arg(o,48,12)
        return value(o,34,128)
    if phase==34:
        if new_value(o,8)==False:
            return vfailed(o,39)
        request(o,REC_REQUEST,1,NONE)
        return record(o,35,0,128)
    if phase==35:
        if record_valid(o)==False:
            return bad(o,40)
        if get(o,VR+112)==1:
            put(o,QUEUE_PENDING,1)
        if get(o,VR+120)!=1 or get(o,VR+104)!=0:
            return abort(o,11,41)
        put(o,RECORD_ACTIVE,0)
        put(o,RECORD_READY,0)
        clear(o,RECORD,2097152)
        return syscall(o,40,72,get(o,104),1030,3,0,0,0)
    return bad(o,42)

def prepare_budget(s:readbuf,o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==40:
        fd=get(o,FEEDBACK)
        if failed(fd):
            put(o,TEMP,0-fd)
            return abort(o,12,40)
        if fd>2147483647:
            return bad(o,43)
        put(o,SOURCE_FD,fd)
        put(o,SOURCE_HELD,1)
        if get(o,ref(7)+24)==0:
            return jump(o,100)
        return simple(o,41,V6,7,7)
    if phase==41:
        if value_valid(o)==False or get(o,VR+8)!=0:
            return vfailed(o,44)
        if get(o,VR+16)==0:
            return jump(o,100)
        return syscall(o,42,9,0,LOAD_MAP_N,3,34,NONE,0)
    if phase==42:
        p=get(o,FEEDBACK)
        if failed(p):
            if 0-p==12:
                return jump(o,400)
            return abort(o,12,45)
        put(o,LOADER_MAP,p)
        put(o,LOADER_N,LOAD_MAP_N)
        put(o,LOADER_STATE,1)
        return loader(o,50,0)
    return bad(o,46)

def budget_valid(o:mutbuf) -> bool:
    return get(o,FEEDBACK)==0 and get(o,VR)==BUD_REPLY and get(o,VR+88)==1 and get(o,VR+96)<=1 and get(o,VR+104)<=1 and get(o,VR+112)<=1 and get(o,VR+120)<=1 and get(o,VR+128)<=1

def take_budget(o:mutbuf) -> bool:
    if get(o,FEEDBACK)!=0 or get(o,VR)!=BUD_REPLY:
        put(o,UNKNOWN,1)
        return False
    if get(o,VR+96)==1:
        disp=get(o,VR+16)
        if disp!=1 and disp!=2:
            put(o,UNKNOWN,1)
            return False
        if capture(o,choose(disp==1,10,31),VR+24)==False:
            return False
        if disp==2:
            put(o,DISPOSITION,2)
    elif get(o,VR+96)!=0 or get(o,VR+24)!=0 or get(o,VR+32)!=0 or get(o,VR+40)!=0:
        put(o,UNKNOWN,1)
        return False
    if budget_valid(o)==False or get(o,VR+112)!=0:
        put(o,UNKNOWN,1)
        return False
    if get(o,VR+128)==1:
        put(o,QUEUE_PENDING,1)
    if get(o,VR+120)==1 and get(o,VR+104)==0:
        put(o,BUDGET_ACTIVE,0)
    return True

def run_budget(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==50:
        if loader_valid(o)==False:
            return bad(o,50)
        if get(o,VR+104)==1 and get(o,VR+16)==4 and get(o,VR+80)==0:
            put(o,LOADER_STATE,4)
            return abort(o,get(o,VR+8),51)
        if get(o,VR+8)!=0 or get(o,VR+16)!=2 or get(o,VR+80)!=0 or get(o,VR+104)!=0:
            return abort(o,11,52)
        put(o,LOADER_STATE,2)
        return loader(o,51,2)
    if phase==51:
        if get(o,FEEDBACK)!=0 or get(o,VR)!=LOAD_REPLY:
            return bad(o,53)
        if get(o,VR+96)==1:
            if get(o,LOADER_CAP_HELD)!=0 or get(o,VR+24)==0 or get(o,VR+32)==0 or get(o,VR+40)==0 or get(o,VR+128)==0:
                return bad(o,54)
            within(o,LOADER_CAP,VR+24,24)
            put(o,LOADER_CAP_HELD,1)
            put(o,LOADER_ENTRY,get(o,VR+128))
        if loader_valid(o)==False:
            return bad(o,55)
        if get(o,VR+8)!=0 or get(o,LOADER_CAP_HELD)!=1 or get(o,VR+48)!=1 or get(o,VR+16)!=2:
            return abort(o,11,56)
        return budget(o,52,0)
    if phase==52:
        if take_budget(o)==False:
            return bad(o,57)
        if get(o,BUDGET_ACTIVE)!=0:
            return stop(o,58)
        if get(o,ref(31)+24)==1 or get(o,VR+8)!=0 or get(o,ref(10)+24)!=1:
            return jump(o,500)
        put(o,CLEAN_RETURN,100)
        return jump(o,510)
    return bad(o,59)

def public_result(o:mutbuf,slot:u64) -> bool:
    if public_valid(o)==False:
        put(o,UNKNOWN,1)
        return False
    if get(o,VR+96)==1:
        disp=get(o,VR+48)
        if disp!=1 and disp!=2:
            put(o,UNKNOWN,1)
            return False
        if capture(o,choose(disp==2,31,slot),VR+24)==False:
            return False
        if disp==2:
            put(o,DISPOSITION,2)
    elif get(o,VR+24)!=0 or get(o,VR+32)!=0 or get(o,VR+40)!=0:
        put(o,UNKNOWN,1)
        return False
    if get(o,VR+88)!=1:
        put(o,UNKNOWN,1)
        return False
    if get(o,VR+80)==1:
        put(o,QUEUE_PENDING,1)
    if get(o,VR+120)==1:
        put(o,PUBLIC_ACTIVE,0)
    return True

def private_retire(o:mutbuf,phase:u64) -> u32:
    clear(o,FRAME,256)
    put(o,FRAME,PUB_RETIRE)
    put(o,FRAME+8,1)
    clear(o,VR,512)
    return call(o,phase,13,get(o,SELF)+FRAME,256,get(o,SELF)+VR,512,get(o,SELF),OUTER_N)

def rebind(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if get(o,136)!=5 or get(o,PU_GUARD)!=0 or get(o,PU_BASE+64)!=4 or get(o,SOURCE_HELD)!=1:
        return bad(o,120)
    clear(o,0,65536)
    clear(o,PU_BASE,16384)
    clear(o,RECORD,2097152)
    clear(o,INNER+(290<<20),65536)
    clear(o,INNER+(296<<20),28<<20)
    clear(o,RQ,128)
    put(o,RQ,3693588682339600712)
    put(o,RQ+8,get(w,40))
    put(o,RQ+16,get(w,48))
    put(o,RQ+24,256)
    put(o,RQ+32,get(o,NONCE))
    put(o,RQ+40,get(o,SOURCE_FD))
    put(o,RQ+48,get(o,ROOT_PTR))
    put(o,RQ+56,get(o,FRONT_BIND))
    put(o,RQ+64,get(o,FRONT_VERIFY))
    put(o,RQ+72,get(w,24))
    put(o,PUBLIC_ACTIVE,1)
    return call(o,phase,11,get(o,SELF)+RQ,128,get(o,SELF)+VR,128,get(o,SELF),OUTER_N)

def compiled(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==100:
        return syscall(o,101,9,0,CHILD_MAP_N,3,34,NONE,0)
    if phase==101:
        p=get(o,FEEDBACK)
        if failed(p):
            if 0-p==12:
                return jump(o,400)
            return abort(o,12,101)
        put(o,CHILD_MAP,p)
        put(o,CHILD_N,CHILD_MAP_N)
        return public(o,102,0)
    if phase==102:
        if public_result(o,9)==False:
            return bad(o,102)
        if get(o,PUBLIC_ACTIVE)!=0:
            return stop(o,103)
        if get(o,ref(31)+24)==1 or get(o,VR+8)!=0 or get(o,ref(9)+24)!=1:
            return jump(o,500)
        return rebind(o,w,104)
    if phase==104:
        if get(o,FEEDBACK)!=0:
            return abort(o,11,104)
        if get(o,136)!=1 or get(o,PU_GUARD)!=1 or get(o,PU_BASE+8)!=get(o,ROOT_PTR):
            return bad(o,105)
        put(o,PUBLIC_ACTIVE,0)
        return public(o,106,1)
    if phase==106:
        if public_result(o,31)==False:
            return bad(o,106)
        if get(o,PUBLIC_ACTIVE)!=0:
            return stop(o,107)
        if get(o,ref(31)+24)!=1:
            return abort(o,choose(get(o,VR+8)==0,11,get(o,VR+8)),108)
        if get(o,DISPOSITION)==2:
            return jump(o,500)
        put(o,DISPOSITION,1)
        if get(o,ref(10)+24)==0:
            return jump(o,500)
        return scalar(o,107,3)
    if phase==107:
        if new_value(o,30)==False:
            return vfailed(o,109)
        request(o,V6,10,31)
        arg(o,48,30)
        arg(o,72,10)
        return value(o,108,128)
    if phase==108:
        if value_valid(o)==False or get(o,VR+8)!=0:
            return vfailed(o,110)
        return jump(o,500)
    return bad(o,111)

def memory_error(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==400:
        if get(o,ref(31)+24)==1:
            if transfer(o,29,31)==False:
                return bad(o,400)
        request(o,V11,32,NONE)
        put(o,RQ+104,27)
        return value(o,401,128)
    if phase==401:
        if new_value(o,22)==False:
            return abort(o,5,401)
        return simple(o,402,V7,3,NONE)
    if phase==402:
        if new_value(o,23)==False:
            return abort(o,5,402)
        return simple(o,403,V11,40,23)
    if phase==403:
        if new_value(o,24)==False:
            return abort(o,5,403)
        request(o,V11,75,22)
        arg(o,48,24)
        return value(o,404,128)
    if phase==404:
        if new_value(o,31)==False:
            return abort(o,5,404)
        put(o,DISPOSITION,2)
        put(o,ERROR,0)
        return jump(o,500)
    return bad(o,405)

def cleanup(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==500:
        put(o,STATE,2)
        if get(o,UNKNOWN)!=0:
            return finish(o)
        if get(o,RECORD_ACTIVE)!=0:
            request(o,REC_REQUEST,1,NONE)
            return record(o,501,0,128)
        if get(o,BUDGET_ACTIVE)!=0:
            return budget(o,502,1)
        put(o,CLEAN_RETURN,503)
        return jump(o,510)
    if phase==501:
        if record_valid(o)==False:
            return bad(o,501)
        if get(o,VR+112)==1:
            put(o,QUEUE_PENDING,1)
        if get(o,VR+104)!=0 or get(o,VR+120)!=1:
            return stop(o,502)
        put(o,RECORD_ACTIVE,0)
        put(o,RECORD_READY,0)
        return jump(o,500)
    if phase==502:
        if take_budget(o)==False:
            return bad(o,503)
        if get(o,BUDGET_ACTIVE)!=0:
            return stop(o,504)
        return jump(o,500)
    if phase==503:
        if get(o,136)!=5 or get(o,PU_GUARD)!=0:
            put(o,PUBLIC_ACTIVE,1)
            return private_retire(o,504)
        put(o,PUBLIC_ACTIVE,0)
        put(o,INDEX,0)
        return jump(o,520)
    if phase==504:
        if public_result(o,31)==False:
            return bad(o,505)
        if get(o,PUBLIC_ACTIVE)!=0 or get(o,136)!=5 or get(o,PU_GUARD)!=0:
            return stop(o,506)
        put(o,INDEX,0)
        return jump(o,520)
    return bad(o,507)

def retire_loader(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==510:
        if get(o,LOADER_MAP)==0:
            return jump(o,get(o,CLEAN_RETURN))
        if get(o,LOADER_CAP_HELD)==1:
            return loader(o,511,3)
        if get(o,LOADER_STATE)==4:
            return syscall(o,514,11,get(o,LOADER_MAP),get(o,LOADER_N),0,0,0,0)
        return loader(o,512,4)
    if phase==511:
        if get(o,FEEDBACK)!=0 or get(o,VR)!=LOAD_REPLY or get(o,VR+96)>1:
            return bad(o,510)
        if get(o,VR+96)==1:
            clear(o,LOADER_CAP,24)
            put(o,LOADER_CAP_HELD,0)
            put(o,LOADER_ENTRY,0)
        if loader_valid(o)==False:
            return bad(o,510)
        if get(o,LOADER_CAP_HELD)!=0:
            return stop(o,511)
        return loader(o,512,4)
    if phase==512:
        if loader_valid(o)==False:
            return bad(o,512)
        if get(o,VR+80)!=0:
            return stop(o,513)
        if get(o,VR+104)==1 and get(o,VR+16)==4:
            put(o,LOADER_STATE,4)
            return jump(o,510)
        if get(o,VR+16)!=2:
            return stop(o,514)
        return loader(o,513,1)
    if phase==513:
        if loader_valid(o)==False:
            return bad(o,515)
        if get(o,VR+80)!=0 or get(o,VR+104)!=1 or get(o,VR+16)!=4:
            return stop(o,516)
        put(o,LOADER_STATE,4)
        return jump(o,510)
    if phase==514:
        if get(o,FEEDBACK)!=0:
            return stop(o,517)
        clear(o,LOADER_MAP,32)
        return jump(o,get(o,CLEAN_RETURN))
    return bad(o,518)

def retire_values(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==520:
        i=get(o,INDEX)
        if i==31:
            return jump(o,524)
        if get(o,ref(i)+24)==0:
            put(o,INDEX,i+1)
            return jump(o,520)
        return simple(o,521,V5,78,i)
    if phase==521:
        if dropped(o,get(o,INDEX))==False:
            if get(o,UNKNOWN)!=0:
                return bad(o,520)
            return stop(o,521)
        put(o,INDEX,get(o,INDEX)+1)
        return jump(o,520)
    if phase==524:
        if get(o,CHILD_MAP)!=0:
            return syscall(o,525,11,get(o,CHILD_MAP),get(o,CHILD_N),0,0,0,0)
        return jump(o,526)
    if phase==525:
        if get(o,FEEDBACK)!=0:
            return stop(o,525)
        clear(o,CHILD_MAP,16)
        return jump(o,526)
    if phase==526:
        if get(o,SOURCE_HELD)==1:
            return syscall(o,527,3,get(o,SOURCE_FD),0,0,0,0,0)
        return jump(o,550)
    if phase==527:
        if get(o,FEEDBACK)!=0:
            return bad(o,527)
        put(o,SOURCE_FD,0)
        put(o,SOURCE_HELD,0)
        return jump(o,550)
    return bad(o,528)

def retired(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==550:
        if get(o,GUARD)==0:
            put(o,STATE,3)
            put(o,LOCAL_PENDING,0)
            return finish(o)
        return root_lock(o,551)
    if phase==551:
        if get(o,FEEDBACK)!=0:
            return root_wait(o,553)
        if get(o,GUARD)!=1 or get(w,72)==0:
            put(o,UNKNOWN,1)
            return root_unlock(o,554)
        put(w,72,get(w,72)-1)
        put(o,GUARD,0)
        return root_unlock(o,552)
    if phase==553:
        return root_lock(o,551)
    if phase==552:
        if failed(get(o,FEEDBACK)):
            put(o,ERROR,12)
            put(o,DETAIL,552)
        put(o,STATE,3)
        put(o,LOCAL_PENDING,0)
    return finish(o)
'''
LITERALS=[b'x86_64-unknown-linux-gnu',b'canonical',b'',b'bounded_resources']
HELPERS+='\ndef literal(o:mutbuf,index:u64,at:u64) -> u64:\n'
for index,raw in enumerate(LITERALS):
 HELPERS+=f'    if index=={index}:\n'
 for at in range(0,len(raw),8):
  piece=raw[at:at+8]
  if len(piece)==8:HELPERS+=f'        put(o,at+{at},{int.from_bytes(piece,"little")})\n'
  else:
   for j,b in enumerate(piece):HELPERS+=f'        store(o,at+{at+j},{b})\n'
 HELPERS+=f'        return {len(raw)}\n'
HELPERS+='    return 0\n'
def program():
 import ast
 tree=ast.parse(SOURCE+'\n'+HELPERS)
 class Constants(ast.NodeTransformer):
  def visit_Name(self,node):
   return ast.copy_location(ast.Constant(C[node.id]),node) if node.id in C else node
 tree=ast.fix_missing_locations(Constants().visit(tree))
 nodes={node.name:node for node in tree.body}
 selected={'advance'};pending=['advance']
 while pending:
  for call0 in ast.walk(nodes[pending.pop()]):
   if isinstance(call0,ast.Call)and isinstance(call0.func,ast.Name)and call0.func.id in nodes and call0.func.id not in selected:
    selected.add(call0.func.id);pending.append(call0.func.id)
 source=ast.unparse(ast.Module(body=[nodes['advance']]+[n for n in tree.body if n.name in selected and n.name!='advance'],type_ignores=[]))
 return llvm.document(source,'program_llvm_public_build')
def main():
 doc=program()
 f=len(doc['functions']);b=sum(len(x['blocks'])for x in doc['functions']);ops=sum(len(y['ops'])for x in doc['functions']for y in x['blocks'])
 assert f<=128 and b<=1536 and ops<=8192 and all(len(x['blocks'])<256 for x in doc['functions']),(f,b,ops)
 path=ROOT/'examples/hia_bootstrap/program_llvm_public_build.hepta';path.write_text(render_assembly(doc))
 print(path.name,path.stat().st_size,f,b,ops,flush=True)
 return doc
if __name__=='__main__':main()
