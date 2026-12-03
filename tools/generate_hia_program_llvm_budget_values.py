"""Actual Value policy snapshot and native bounded-resource report owner.

This private component borrows a previously verified Core span.  It creates
all public report and exception objects through the sole native Value arena.
The raw analyzer is a fixed six-role HIA dependency, never a request callback.
"""
from pathlib import Path
import ast
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_program_llvm_common as llvm
ROOT=Path(__file__).resolve().parents[1]
C=dict(
 REQUEST=int.from_bytes(b'HIABGV01','little'),REPLY=int.from_bytes(b'HIABGVR1','little'),
 STATE_MAGIC=int.from_bytes(b'HIABGVC1','little'),ROOT_MAGIC=int.from_bytes(b'HIAGLOW1','little'),
 R1=int.from_bytes(b'HIABVR01','little'),R2=int.from_bytes(b'HIABVR02','little'),
 DEFERRED=int.from_bytes(b'HIABVD01','little'),
 V5=int.from_bytes(b'HIABVQ05','little'),V6=int.from_bytes(b'HIABVQ06','little'),
 V7=int.from_bytes(b'HIABVQ07','little'),V9=int.from_bytes(b'HIABVQ09','little'),
 V10=int.from_bytes(b'HIABVQ10','little'),V11=int.from_bytes(b'HIABVQ11','little'),
 V12=int.from_bytes(b'HIABVQ12','little'),V13=int.from_bytes(b'HIABVQ13','little'),
 PIPE_REQUEST=int.from_bytes(b'HIABGQ01','little'),PIPE_REPLY=int.from_bytes(b'HIABPR01','little'),
 DECIMAL_REQUEST=int.from_bytes(b'HIABGIC1','little'),NONE=(1<<64)-1,BAD=(1<<32)-3,
 OMAGIC=192,SELF=200,ROOT_PTR=208,PID=216,STATE=224,GUARD=232,LOCK=240,
 PHASE=256,FEEDBACK=264,ERROR=272,DETAIL=280,PENDING=288,UNKNOWN=296,
 TRANSFER=304,DISPOSITION=312,CLASS=320,CODE_N=328,BODY_N=336,INDEX=344,
 KEY_INDEX=352,MASK=360,SNAP_N=368,CORE_N=376,PROFILE=384,DIGITS=392,
 BINARY_N=400,DIGIT_OFFSET=408,AMOUNT=416,MAP=424,MAP_N=432,RPTR=440,RN=448,
 BOUT=456,BOUT_N=464,NEXT=472,SYS=480,SOURCE=544,SOURCE_N=552,OUT_N=560,
 FACT_SELF=568,FACT_ROOT=576,FACT_SOURCE=584,FACT_SOURCE_N=592,
 ERROR_BUILD=600,TEMP=608,LOCAL_PENDING=616,OPERATION=624,
 ORDER=640,NUMBERS=680,TIMEVAL=760,REFS=1024,RQ=4096,VR=16384,
 PIPE_OUT=1<<20,PIPE_OUT_N=16<<20,PIPE_WORK=32<<20,PIPE_WORK_N=128<<20,
 OUTPUT_N=160<<20,MAX_CORE=8<<20,
)
HELPERS=r'''
def get(o:mutbuf,p:u64) -> u64:
    v=0
    i=0
    while i<8:
        v=v|(byte(o,p+i)<<(i*8))
        i=i+1
    return v

def word(s:readbuf,p:u64) -> u64:
    v=0
    i=0
    while i<8:
        v=v|(byte(s,p+i)<<(i*8))
        i=i+1
    return v

def put(o:mutbuf,p:u64,v:u64) -> u64:
    i=0
    while i<8:
        store(o,p+i,(v>>(i*8))&255)
        i=i+1
    return 0

def zero(o:mutbuf,p:u64,n:u64) -> u64:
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

def again(o:mutbuf,phase:u64) -> u32:
    put(o,PHASE,phase)
    return 7

def ref(slot:u64) -> u64:
    return REFS+slot*32

def capture(o:mutbuf,slot:u64,p:u64) -> bool:
    r=ref(slot)
    if get(o,r+24)!=0 or get(o,p)==0 or get(o,p+8)==0 or get(o,p+16)==0:
        put(o,UNKNOWN,1)
        return False
    within(o,r,p,24)
    put(o,r+24,1)
    return True

def value_request(o:mutbuf,magic:u64,op:u64,a:u64) -> u64:
    zero(o,RQ,128)
    put(o,RQ,magic)
    put(o,RQ+8,op)
    if a!=NONE:
        within(o,RQ+24,ref(a),24)
    return 0

def value_arg(o:mutbuf,at:u64,slot:u64) -> u64:
    within(o,RQ+at,ref(slot),24)
    return 0

def value_call(o:mutbuf,phase:u64,n:u64) -> u32:
    zero(o,VR,192)
    put(o,RPTR,get(o,SELF)+RQ)
    put(o,RN,n)
    put(o,PHASE,phase)
    return 4

def value_external(o:mutbuf,phase:u64,p:u64,n:u64) -> u32:
    zero(o,VR,192)
    put(o,RPTR,p)
    put(o,RN,n)
    put(o,PHASE,phase)
    return 4

def simple(o:mutbuf,phase:u64,magic:u64,op:u64,a:u64) -> u32:
    value_request(o,magic,op,a)
    return value_call(o,phase,128)

def raw_reply(o:mutbuf) -> bool:
    if get(o,FEEDBACK)!=0 or get(o,VR)!=R1:
        put(o,UNKNOWN,1)
        return False
    return True

def protocol(o:mutbuf) -> bool:
    if get(o,VR+128)!=DEFERRED or get(o,VR+136)!=1 or get(o,VR+144)>1 or get(o,VR+152)>1 or get(o,VR+160)!=1:
        put(o,UNKNOWN,1)
        return False
    if get(o,VR+152)!=0:
        put(o,PENDING,1)
    if get(o,VR+144)!=0:
        put(o,LOCAL_PENDING,1)
        return False
    return True

def reply_ok(o:mutbuf,deferred:bool) -> bool:
    if raw_reply(o)==False:
        return False
    if deferred and protocol(o)==False:
        return False
    return get(o,VR+8)==0

def new_reply(o:mutbuf,slot:u64,deferred:bool) -> bool:
    if raw_reply(o)==False:
        return False
    if get(o,VR+24)!=0 or get(o,VR+32)!=0 or get(o,VR+40)!=0:
        if capture(o,slot,VR+24)==False:
            return False
    if deferred and protocol(o)==False:
        return False
    return get(o,VR+8)==0 and get(o,ref(slot)+24)==1

def retained(o:mutbuf,slot:u64) -> bool:
    if raw_reply(o)==False:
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
    if get(o,VR+112)!=0:
        put(o,PENDING,1)
    if get(o,VR+104)!=0:
        put(o,LOCAL_PENDING,1)
    return get(o,VR+96)==1 and get(o,VR+104)==0 and (get(o,VR+8)==0 or (get(o,VR+8)==11 and get(o,VR+112)==1))

def syscall(o:mutbuf,phase:u64,n:u64,a:u64,b:u64,c:u64,d:u64,e:u64,f:u64) -> u32:
    put(o,SYS,n)
    put(o,SYS+8,a)
    put(o,SYS+16,b)
    put(o,SYS+24,c)
    put(o,SYS+32,d)
    put(o,SYS+40,e)
    put(o,SYS+48,f)
    put(o,PHASE,phase)
    return 1

def lock_root(o:mutbuf,phase:u64) -> u32:
    put(o,PHASE,phase)
    return 2

def unlock_root(o:mutbuf,phase:u64) -> u32:
    put(o,LOCK,0)
    put(o,PHASE,phase)
    return 3

def lock_wait(o:mutbuf,phase:u64) -> u32:
    put(o,TIMEVAL,0)
    put(o,TIMEVAL+8,10000000)
    return syscall(o,phase,202,get(o,ROOT_PTR)+64,128,1,get(o,SELF)+TIMEVAL,0,0)

def fail(o:mutbuf,code:u64,detail:u64) -> u32:
    if get(o,ERROR)==0:
        put(o,ERROR,code)
        put(o,DETAIL,detail)
    return again(o,500)

def value_failed(o:mutbuf,detail:u64) -> u32:
    if get(o,UNKNOWN)!=0:
        return fail(o,3,detail)
    if get(o,FEEDBACK)==0 and get(o,VR)==R1 and get(o,VR+8)==5 and get(o,ERROR_BUILD)==0:
        put(o,CLASS,27)
        put(o,CODE_N,0)
        put(o,BODY_N,0)
        return again(o,200)
    return fail(o,3,detail)

def reject_policy(o:mutbuf,index:u64) -> u32:
    n=literal(o,index,PIPE_OUT+65536)
    put(o,CLASS,47)
    put(o,CODE_N,19)
    put(o,BODY_N,n)
    return again(o,200)

def scalar_literal(o:mutbuf,phase:u64,index:u64) -> u32:
    value_request(o,V6,2,NONE)
    n=literal(o,index,RQ+128)
    put(o,RQ+96,n)
    put(o,RQ+104,4)
    return value_call(o,phase,128+n)

def scalar_body(o:mutbuf,phase:u64,n:u64) -> u32:
    at=PIPE_OUT+65536-128
    zero(o,at,128)
    put(o,at,V6)
    put(o,at+8,2)
    put(o,at+96,n)
    put(o,at+104,4)
    return value_external(o,phase,get(o,SELF)+at,128+n)

def pipe(o:mutbuf,phase:u64,p:u64,n:u64,out:u64,capacity:u64) -> u32:
    put(o,RPTR,p)
    put(o,RN,n)
    put(o,BOUT,out)
    put(o,BOUT_N,capacity)
    put(o,PHASE,phase)
    return 6
'''
SOURCE=r'''
def advance(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    phase=get(o,PHASE)
    if phase==0:
        return begin(s,o,w)
    if phase>=10 and phase<=19:
        return admission(s,o,w)
    if phase>=20 and phase<=39:
        return snapshot(s,o,w)
    if phase>=40 and phase<=59:
        return keys(s,o,w)
    if phase>=60 and phase<=79:
        return numbers(s,o,w)
    if phase>=80 and phase<=99:
        return analyze(s,o,w)
    if phase>=200 and phase<=219:
        return exception(s,o,w)
    if phase>=500 and phase<=609:
        return cleanup(s,o,w)
    if phase>=650 and phase<=659:
        return release(s,o,w)
    return fail(o,3,phase)

def begin(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w)!=2048 or length(o)<OUTPUT_N or length(s)<128 or word(s,0)!=REQUEST or word(s,8)>1:
        return BAD
    op=word(s,8)
    i=56
    while i<128:
        if word(s,i)!=0:
            return BAD
        i=i+8
    self=get(o,FACT_SELF)
    root=get(o,FACT_ROOT)
    source=get(o,FACT_SOURCE)
    sn=get(o,FACT_SOURCE_N)
    if get(w,0)!=ROOT_MAGIC or get(w,16)!=root or get(w,40)==0 or get(w,48)!=root+512 or get(w,56)!=256 or get(w,80)!=1:
        return BAD
    if op==1:
        if length(s)!=128 or word(s,16)!=0 or word(s,24)!=0 or word(s,32)!=0 or word(s,40)!=0 or word(s,48)!=0:
            return BAD
        if get(o,OMAGIC)!=STATE_MAGIC or get(o,SELF)!=self or get(o,ROOT_PTR)!=root or get(o,PID)!=get(w,8):
            return BAD
        if get(o,STATE)!=2 and get(o,STATE)!=3:
            return BAD
        zero(o,0,192)
        put(o,OPERATION,1)
        if get(o,STATE)==3:
            return finish(o)
        put(o,LOCAL_PENDING,0)
        put(o,ERROR,0)
        return again(o,500)
    n=word(s,16)
    if n==0 or n>MAX_CORE or length(s)!=128+n or word(s,48)>4:
        return BAD
    if word(s,24)==0 or word(s,32)==0 or word(s,40)==0:
        return BAD
    if get(o,OMAGIC)!=0 and (get(o,OMAGIC)!=STATE_MAGIC or get(o,STATE)!=3):
        return BAD
    zero(o,0,2048)
    put(o,OMAGIC,STATE_MAGIC)
    put(o,SELF,self)
    put(o,ROOT_PTR,root)
    put(o,SOURCE,source)
    put(o,SOURCE_N,sn)
    put(o,OUT_N,length(o))
    put(o,CORE_N,n)
    put(o,PROFILE,word(s,48))
    put(o,STATE,1)
    return syscall(o,10,39,0,0,0,0,0,0)

def admission(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    phase=get(o,PHASE)
    if phase==10:
        if get(o,FEEDBACK)!=get(w,8):
            put(o,STATE,3)
            return fail(o,3,10)
        put(o,PID,get(o,FEEDBACK))
        return lock_root(o,11)
    if phase==11:
        if get(o,FEEDBACK)!=0:
            return lock_wait(o,13)
        put(o,LOCK,1)
        if get(w,80)!=1 or get(w,72)==NONE:
            put(o,ERROR,6)
            put(o,DETAIL,11)
            return unlock_root(o,14)
        put(w,72,get(w,72)+1)
        put(o,GUARD,1)
        return unlock_root(o,12)
    if phase==13:
        return lock_root(o,11)
    if phase==14:
        put(o,STATE,3)
        return finish(o)
    value_request(o,V5,91,NONE)
    from_source(s,o,RQ+24,24,24)
    return value_call(o,20,128)

def snapshot(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    phase=get(o,PHASE)
    if phase==20:
        if retained(o,0)==False:
            return value_failed(o,20)
        return simple(o,21,V6,7,0)
    if phase==21:
        if reply_ok(o,False)==False:
            return value_failed(o,21)
        if get(o,VR+16)!=6:
            return reject_policy(o,5)
        value_request(o,V9,23,0)
        put(o,RQ+112,5)
        return value_call(o,22,128)
    if phase==22:
        if reply_ok(o,False)==False:
            return value_failed(o,22)
        n=get(o,VR+64)
        if n>5:
            put(o,UNKNOWN,1)
            return fail(o,3,22)
        put(o,SNAP_N,n)
        i=0
        while i<n:
            if capture(o,1+i,VR+8192+i*64+16)==False:
                return fail(o,3,23)
            if capture(o,6+i,VR+8192+i*64+40)==False:
                return fail(o,3,24)
            i=i+1
        if n!=4 or get(o,VR+48)!=4:
            return reject_policy(o,6)
        put(o,KEY_INDEX,0)
        return scalar_literal(o,23,0)
    if new_reply(o,11+get(o,KEY_INDEX),False)==False:
        return value_failed(o,25)
    k=get(o,KEY_INDEX)+1
    put(o,KEY_INDEX,k)
    if k<4:
        return scalar_literal(o,23,k)
    put(o,INDEX,0)
    put(o,KEY_INDEX,0)
    put(o,MASK,0)
    return again(o,40)

def keys(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    phase=get(o,PHASE)
    if phase==40:
        value_request(o,V13,62,1+get(o,INDEX))
        value_arg(o,48,11+get(o,KEY_INDEX))
        return value_call(o,41,128)
    if reply_ok(o,True)==False:
        return value_failed(o,41)
    match=get(o,VR+48)
    if get(o,VR+16)!=1 or match>1 or get(o,VR+24)!=0 or get(o,VR+32)!=0 or get(o,VR+40)!=0:
        put(o,UNKNOWN,1)
        return fail(o,3,42)
    i=get(o,INDEX)
    k=get(o,KEY_INDEX)
    if match==1:
        mask=get(o,MASK)
        bit=1<<k
        if (mask&bit)!=0:
            return reject_policy(o,6)
        put(o,MASK,mask|bit)
        put(o,ORDER+k*8,6+i)
        i=i+1
        put(o,INDEX,i)
        put(o,KEY_INDEX,0)
        if i<4:
            return again(o,40)
        if get(o,MASK)!=15:
            return reject_policy(o,6)
        put(o,INDEX,0)
        return again(o,60)
    k=k+1
    put(o,KEY_INDEX,k)
    if k==4:
        return reject_policy(o,6)
    return again(o,40)

def numbers(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    phase=get(o,PHASE)
    i=get(o,INDEX)
    if phase==60:
        return simple(o,61,V6,7,get(o,ORDER+i*8))
    if phase==61:
        if reply_ok(o,False)==False:
            return value_failed(o,61)
        if get(o,VR+16)!=2 or get(o,VR+72)==0:
            return reject_policy(o,6)
        n=get(o,VR+72)
        if i!=0 and n>10:
            return reject_policy(o,6)
        put(o,AMOUNT,n)
        value_request(o,V6,19,get(o,ORDER+i*8))
        put(o,RQ+112,choose(n<4096,n,4096))
        return value_call(o,62,128)
    if reply_ok(o,False)==False:
        return value_failed(o,62)
    n=get(o,AMOUNT)
    if get(o,VR+56)!=0 or get(o,VR+64)!=choose(n<4096,n,4096) or get(o,VR+72)!=n:
        put(o,UNKNOWN,1)
        return fail(o,3,63)
    if byte(o,VR+8192)==45:
        return reject_policy(o,6)
    if i==0:
        put(o,DIGITS,n)
    else:
        value=0
        j=0
        while j<n:
            b=byte(o,VR+8192+j)
            if b<48 or b>57:
                put(o,UNKNOWN,1)
                return fail(o,3,64)
            value=value*10+b-48
            j=j+1
        if (i==1 and (value<1 or value>10000000)) or (i==2 and (value<1 or value>256)) or (i==3 and value>1073741824):
            return reject_policy(o,6)
        put(o,NUMBERS+i*8,value)
    i=i+1
    put(o,INDEX,i)
    if i<4:
        return again(o,60)
    return again(o,80)

def analyze(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    phase=get(o,PHASE)
    if phase==80:
        n=64+get(o,CORE_N)+get(o,DIGITS)//2+1
        if n<65536:
            n=65536
        put(o,MAP_N,n)
        return syscall(o,81,9,0,n,3,34,NONE,0)
    if phase==81:
        p=get(o,FEEDBACK)
        if p>=18446744073709547521 or p==0:
            put(o,MAP_N,0)
            put(o,CLASS,27)
            put(o,CODE_N,0)
            put(o,BODY_N,0)
            return again(o,200)
        put(o,MAP,p)
        put(o,SYS,get(o,SOURCE)+128)
        put(o,SYS+8,p+64)
        put(o,SYS+16,get(o,CORE_N))
        put(o,PHASE,82)
        return 5
    if phase==82:
        put(o,DIGIT_OFFSET,0)
        put(o,BINARY_N,0)
        return again(o,83)
    if phase==83:
        offset=get(o,DIGIT_OFFSET)
        n=get(o,DIGITS)-offset
        if n>4096:
            n=4096
        put(o,AMOUNT,n)
        value_request(o,V6,19,get(o,ORDER))
        put(o,RQ+104,offset)
        put(o,RQ+112,n)
        return value_call(o,84,128)
    if phase==84:
        if reply_ok(o,False)==False:
            return value_failed(o,84)
        n=get(o,AMOUNT)
        if get(o,VR+56)!=get(o,DIGIT_OFFSET) or get(o,VR+64)!=n or get(o,VR+72)!=get(o,DIGITS):
            put(o,UNKNOWN,1)
            return fail(o,3,85)
        at=VR+8192-64
        zero(o,at,64)
        put(o,at,DECIMAL_REQUEST)
        base=64+get(o,CORE_N)
        put(o,at+8,base)
        put(o,at+16,get(o,MAP_N)-base)
        put(o,at+24,get(o,BINARY_N))
        put(o,at+32,n)
        return pipe(o,85,get(o,SELF)+at,64+n,get(o,MAP),get(o,MAP_N))
    if phase==85:
        n=get(o,FEEDBACK)
        if n==0 or n>=4294967292 or n>get(o,MAP_N)-64-get(o,CORE_N):
            return fail(o,3,86)
        put(o,BINARY_N,n)
        offset=get(o,DIGIT_OFFSET)+get(o,AMOUNT)
        put(o,DIGIT_OFFSET,offset)
        if offset<get(o,DIGITS):
            return again(o,83)
        zero(o,RQ,64)
        put(o,RQ,PIPE_REQUEST)
        put(o,RQ+16,get(o,CORE_N))
        put(o,RQ+24,get(o,PROFILE))
        put(o,RQ+32,get(o,BINARY_N))
        put(o,RQ+40,get(o,NUMBERS+8))
        put(o,RQ+48,get(o,NUMBERS+16))
        put(o,RQ+56,get(o,NUMBERS+24))
        put(o,SYS,get(o,SELF)+RQ)
        put(o,SYS+8,get(o,MAP))
        put(o,SYS+16,64)
        put(o,PHASE,86)
        return 5
    if phase==86:
        return pipe(o,87,get(o,MAP),64+get(o,CORE_N)+get(o,BINARY_N),get(o,SELF)+PIPE_OUT,PIPE_OUT_N)
    if phase==87:
        if get(o,FEEDBACK)!=0 or get(o,PIPE_OUT)!=PIPE_REPLY or get(o,PIPE_OUT+8)>1:
            return fail(o,3,87)
        n=get(o,PIPE_OUT+64)
        if n>PIPE_OUT_N-65536:
            put(o,UNKNOWN,1)
            return fail(o,3,88)
        put(o,BODY_N,n)
        if get(o,PIPE_OUT+8)==1:
            put(o,CLASS,get(o,PIPE_OUT+24))
            put(o,CODE_N,get(o,PIPE_OUT+32))
            return again(o,200)
        at=PIPE_OUT+65536-128
        zero(o,at,128)
        put(o,at,V10)
        put(o,at+8,1)
        put(o,at+96,n)
        return value_external(o,88,get(o,SELF)+at,128+n)
    if new_reply(o,31,False)==False:
        if get(o,ref(31)+24)!=0:
            put(o,DISPOSITION,1)
            return fail(o,3,89)
        return value_failed(o,89)
    put(o,DISPOSITION,1)
    return again(o,500)

def exception(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    phase=get(o,PHASE)
    if phase==200:
        put(o,ERROR_BUILD,1)
        id=get(o,CLASS)
        magic=V11
        op=32
        if id==47:
            op=99
        elif id==75:
            magic=V12
            op=116
        elif id!=24 and id!=27:
            return fail(o,3,200)
        value_request(o,magic,op,NONE)
        put(o,RQ+104,id)
        return value_call(o,201,128)
    if phase==201:
        if new_reply(o,20,True)==False:
            return value_failed(o,201)
        return simple(o,202,V7,3,NONE)
    if phase==202:
        if new_reply(o,22,False)==False:
            return value_failed(o,202)
        if get(o,CLASS)==27:
            return again(o,205)
        return scalar_body(o,203,get(o,BODY_N))
    if phase==203:
        if new_reply(o,21,False)==False:
            return value_failed(o,203)
        value_request(o,V7,16,22)
        value_arg(o,48,21)
        return value_call(o,204,128)
    if phase==204:
        if reply_ok(o,False)==False:
            return value_failed(o,204)
        return again(o,205)
    if phase==205:
        return simple(o,206,V11,40,22)
    if phase==206:
        if new_reply(o,23,True)==False:
            return value_failed(o,206)
        if get(o,CODE_N)==0:
            return again(o,214)
        return simple(o,207,V6,4,NONE)
    if phase==207:
        if new_reply(o,25,False)==False:
            return value_failed(o,207)
        return scalar_literal(o,208,4)
    if phase==208:
        if new_reply(o,26,False)==False:
            return value_failed(o,208)
        return scalar_body(o,209,get(o,CODE_N))
    if phase==209:
        if new_reply(o,27,False)==False:
            return value_failed(o,209)
        value_request(o,V6,10,25)
        value_arg(o,48,26)
        value_arg(o,72,27)
        return value_call(o,210,128)
    if phase==210:
        if reply_ok(o,False)==False:
            return value_failed(o,210)
        return again(o,214)
    if phase==214:
        value_request(o,V11,75,20)
        value_arg(o,48,23)
        if get(o,CODE_N)!=0:
            value_arg(o,72,25)
        return value_call(o,215,128)
    if new_reply(o,31,True)==False:
        if get(o,ref(31)+24)!=0:
            put(o,DISPOSITION,2)
            return fail(o,3,215)
        return value_failed(o,215)
    put(o,DISPOSITION,2)
    return again(o,500)

def cleanup(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    phase=get(o,PHASE)
    if get(o,UNKNOWN)!=0:
        put(o,STATE,2)
        return finish(o)
    if phase==500:
        put(o,INDEX,0)
        return again(o,501)
    if phase==501:
        i=get(o,INDEX)
        while i<31:
            if get(o,ref(i)+24)!=0:
                put(o,INDEX,i)
                return simple(o,502,V5,78,i)
            i=i+1
        if get(o,MAP)!=0:
            return syscall(o,600,11,get(o,MAP),get(o,MAP_N),0,0,0,0)
        return again(o,603)
    if phase==502:
        if get(o,FEEDBACK)!=0 or get(o,VR)!=R2 or get(o,VR+88)!=1 or get(o,VR+96)>1 or get(o,VR+104)>1 or get(o,VR+112)>1 or get(o,VR+120)!=1:
            put(o,UNKNOWN,1)
            put(o,STATE,2)
            return finish(o)
        if get(o,VR+112)!=0:
            put(o,PENDING,1)
        if get(o,VR+96)==1:
            zero(o,ref(get(o,INDEX)),32)
        if get(o,VR+96)==0 or get(o,VR+104)!=0:
            put(o,LOCAL_PENDING,1)
            put(o,STATE,2)
            return finish(o)
        put(o,INDEX,get(o,INDEX)+1)
        return again(o,501)
    if phase==600:
        if get(o,FEEDBACK)!=0:
            put(o,LOCAL_PENDING,1)
            put(o,STATE,2)
            return finish(o)
        put(o,MAP,0)
        put(o,MAP_N,0)
        return again(o,603)
    if phase==603:
        if get(o,GUARD)==0:
            put(o,STATE,3)
            return finish(o)
        return simple(o,604,V5,93,NONE)
    if get(o,FEEDBACK)!=0 or get(o,VR)!=R2 or get(o,VR+88)!=1 or get(o,VR+104)>1 or get(o,VR+112)>1 or get(o,VR+120)!=1:
        put(o,UNKNOWN,1)
        put(o,STATE,2)
        return finish(o)
    put(o,PENDING,get(o,VR+112))
    if get(o,VR+104)!=0:
        put(o,LOCAL_PENDING,1)
        put(o,STATE,2)
        return finish(o)
    return lock_root(o,650)

def release(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    phase=get(o,PHASE)
    if phase==650:
        if get(o,FEEDBACK)!=0:
            return lock_wait(o,652)
        put(o,LOCK,1)
        if get(o,GUARD)!=1 or get(w,72)==0:
            put(o,UNKNOWN,1)
            put(o,STATE,2)
            return unlock_root(o,653)
        put(w,72,get(w,72)-1)
        put(o,GUARD,0)
        return unlock_root(o,651)
    if phase==652:
        return lock_root(o,650)
    if phase==651:
        put(o,STATE,3)
    return finish(o)

def finish(o:mutbuf) -> u32:
    zero(o,0,192)
    put(o,0,REPLY)
    status=get(o,ERROR)
    if get(o,UNKNOWN)!=0:
        status=3
    elif get(o,STATE)!=3 and status==0:
        status=11
    put(o,8,status)
    put(o,16,get(o,DISPOSITION))
    if get(o,ref(31)+24)!=0 and get(o,TRANSFER)==0:
        within(o,24,ref(31),24)
        put(o,96,1)
        zero(o,ref(31),32)
        put(o,TRANSFER,1)
    put(o,48,get(o,CLASS))
    put(o,72,get(o,DETAIL))
    pending=get(o,STATE)!=3 or get(o,PENDING)!=0
    put(o,80,choose(pending,1,0))
    put(o,88,choose(get(o,UNKNOWN)==0,1,0))
    put(o,104,get(o,LOCAL_PENDING))
    put(o,112,get(o,UNKNOWN))
    put(o,120,choose(get(o,STATE)==3,1,0))
    put(o,128,get(o,PENDING))
    put(o,136,get(o,GUARD))
    return 0
'''
LITERALS=[
 b'max_allocator_interactions',b'max_vm_ticks',b'max_call_depth',b'max_live_heap_bytes',b'code',
 b'E_HIA_BUDGET_POLICY: bounded resource limits must be a plain object',
 b'E_HIA_BUDGET_POLICY: complete exact integer limits required: allocator interactions >=0, VM ticks 1..10000000, call frames 1..256, payload bytes 0..1073741824',
]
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
 tree=ast.parse(SOURCE+'\n'+HELPERS)
 class Constants(ast.NodeTransformer):
  def visit_Name(self,node):
   return ast.copy_location(ast.Constant(C[node.id]),node) if node.id in C else node
 tree=ast.fix_missing_locations(Constants().visit(tree))
 nodes={node.name:node for node in tree.body}
 selected={'advance'};pending=['advance']
 while pending:
  for call in ast.walk(nodes[pending.pop()]):
   if isinstance(call,ast.Call)and isinstance(call.func,ast.Name)and call.func.id in nodes and call.func.id not in selected:
    selected.add(call.func.id);pending.append(call.func.id)
 source=ast.unparse(ast.Module(body=[nodes['advance']]+[n for n in tree.body if n.name in selected and n.name!='advance'],type_ignores=[]))
 return llvm.document(source,'program_llvm_budget_values')
def main():
 doc=program()
 f=len(doc['functions']);b=sum(len(x['blocks'])for x in doc['functions']);ops=sum(len(y['ops'])for x in doc['functions']for y in x['blocks'])
 assert f<=128 and b<=1536 and ops<=8192 and all(len(x['blocks'])<256 for x in doc['functions']),(f,b,ops)
 path=ROOT/'examples/hia_bootstrap/program_llvm_budget_values.hepta';path.write_text(render_assembly(doc))
 print(path.name,path.stat().st_size,f,b,ops,flush=True)
 return doc
if __name__=='__main__':main()
