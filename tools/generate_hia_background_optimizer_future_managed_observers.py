"""Canonical-Future array observation with explicit native Value custody.

The original raw observer and its refusal domain are unchanged.  The private
new domain accepts actual canonical Future Value capabilities.  Notifications
still observe the original cell under its actual registry mutex.
"""
from pathlib import Path
import re
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_ndu_evaluator import document
from tools import generate_hia_background_optimizer_future_public_observers as old
ROOT=Path(__file__).resolve().parents[1]
C=dict(old.C)
C.update({k:int.from_bytes(v,'little') for k,v in {
    'REQ':b'HIABFO03','REQ2':b'HIABFO04','REP':b'HIABFOR2',
    'PUBLIC':b'HIABFP04','PUBLICREP':b'HIABFRP3',
    'M_QUERY':b'HIABVQ06','M_PRIVATE':b'HIABVQ05','M_VDROP_REP':b'HIABVR02',
    'M_PROVIDER_REQ':b'HIAFRQ03','M_PROVIDER_REP':b'HIAFRR03',
    'M_NODE_TAG':b'HIABFOM1'}.items()})
C.update(M_BIND=1800,M_PIN=1632,M_PINS=1664,M_KNOWN=1672,
    M_MAP=1680,M_QUEUE=1688,M_UNKNOWN=1696,M_CONSUMED=1704,
    M_NEXT=1712,M_CAP_AT=1720,M_CAP_PTR=1728,M_NEXT_NODE=1736,
    M_ATTEMPT=1744,M_DELIVERY_KIND=1752,M_YIELD=1760,
    M_PERSIST=1840)
OVERLAY=r'''
def observers(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)<128 or length(o)<OUT or length(w)<256:
        return 4294967293
    phase=get(o,PHASE)
    if phase==0:
        if (word(s,0)!=REQ and word(s,0)!=REQ2) or word(s,8)>4:
            return 4294967293
        op=word(s,8)
        if word(s,0)==REQ2 and op!=1:
            return 4294967293
        if op<2:
            n=word(s,16)
            if n>(MAX-128)//24 or length(s)!=128+n*24 or word(s,24)>3:
                return 4294967293
            if op==1 and word(s,24)!=0:
                return 4294967293
            first=56
        else:
            if length(s)!=128:
                return 4294967293
            first=48
            if op!=3 and word(s,40)!=0:
                return 4294967293
        i=first
        while i<128:
            if word(s,i)!=0:
                return 4294967293
            i=i+8
        zero(o,128,3968)
        put(o,OP,op)
        put(o,WHEN,word(s,24))
        if op<2:
            put(o,NINPUT,word(s,16))
        return system(o,1,39,0,0,0,0,0,0,0)
    if phase<30:
        return initialize(s,o,w,phase)
    if phase<100:
        return capture(s,o,w,phase)
    if phase<150:
        return snapshot(s,o,w,phase)
    if phase<250:
        return lookup(s,o,w,phase)
    if phase<400:
        return waiting(s,o,w,phase)
    if phase<500:
        return exceptions(s,o,w,phase)
    if phase<600:
        return iteration(s,o,w,phase)
    if phase<700:
        return sleeping(s,o,w,phase)
    if phase<800:
        return timeout_start(s,o,w,phase)
    if phase<1000:
        return synchronizing(s,o,w,phase)
    if phase>=1100:
        return managed_retirement(s,o,w,phase)
    return cleanup(s,o,w,phase)

def initialize(s:readbuf,o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==1:
        pid=get(o,FEEDBACK)
        if pid==0 or pid>=NEGATIVE or get(w,0)!=GLOBAL or get(w,8)!=pid or get(w,24)!=0:
            return reply_error(o,1,107)
        if get(w,64)==0 or get(w,72)==0 or get(w,88)==0 or get(w,112)==0 or get(w,120)!=256:
            return reply_error(o,1,107)
        put(o,PID,pid)
        return waddress(o,2,0)
    if phase==2:
        put(o,ROOTPTR,get(o,FEEDBACK))
        if get(o,ROOTPTR)!=get(w,208):
            return reply_error(o,1,107)
        return memory(o,3,0,get(w,112)+224,3,M_BIND,32)
    if phase==3:
        if get(o,M_BIND)==0 or get(o,M_BIND+8)==0 or get(o,M_BIND+16)!=512 or get(o,M_BIND+24)==0:
            return reply_error(o,1,107)
        put(o,M_KNOWN,1)
        if get(o,OP)>=2:
            return lock(o,200)
        if word(s,0)==REQ2:
            return lock(o,150)
        return again(o,4)
    if phase==4:
        return system(o,5,318,3,RAND,16,0,0,0,0)
    if phase==5:
        raw=get(o,FEEDBACK)
        if raw==MAX-3:
            return again(o,4)
        if raw!=16:
            return reply_error(o,1,107)
        if get(o,RAND)==0 and get(o,RAND+8)==0:
            return again(o,4)
        return again(o,30)
    if phase==10:
        put(o,M_ATTEMPT,choose(managed_take(o,VALUECAP),1,0))
        return memory(o,15,3,VALUECAP,0,get(o,NODE)+216,24)
    if phase==15:
        if get(o,M_ATTEMPT)==0:
            return failure(o,1,choose(get(o,CHILD+8)==5,103,107))
        if get(o,M_MAP)!=0:
            put(o,M_NEXT,15)
            return again(o,1104)
        value_packet(o,7)
        within(o,RQ+24,VALUECAP,24)
        return value(o,w,11)
    if phase==11:
        if value_ok(o)==False:
            return failure(o,1,107)
        kind=get(o,CHILD+16)
        put(o,KIND,kind)
        if kind==0:
            put(o,TIMEFLAG,1)
            return again(o,26)
        n=get(o,CHILD+72)
        put(o,RAWN,n)
        if kind==1 or kind==2 or kind==3:
            value_packet(o,19)
            within(o,RQ+24,VALUECAP,24)
            put(o,RQ+112,choose(n<310,n,310))
            return value(o,w,12)
        return system(o,13,228,12,1,CLOCK,0,0,0,0)
    if phase==12:
        if value_ok(o)==False:
            return failure(o,1,107)
        return system(o,13,228,12,1,CLOCK,0,0,0,0)
    if phase==13:
        if clock_ok(o)==False:
            return failure(o,1,107)
        math_packet(o,2,clock_ns(o),0)
        return math(o,14,128)
    if phase==14:
        if math_ok(o)==False:
            return failure(o,1,107)
        put(o,CLOCKBITS,get(o,MO+24))
        kind=get(o,KIND)
        if kind==1:
            put(o,TIMEBITS,choose(byte(o,CHILD+8192)==0,0,4607182418800017408))
            return again(o,24)
        if kind==3:
            put(o,TIMEBITS,get(o,CHILD+8192))
            return again(o,24)
        if kind!=2:
            put(o,DETAIL,kind)
            return failure(o,1,104)
        if get(o,RAWN)>310:
            put(o,DETAIL,1)
            return failure(o,1,106)
        math_packet(o,3,get(o,RAWN),0)
        within(o,MI+128,CHILD+8192,get(o,RAWN))
        return math(o,23,128+get(o,RAWN))
    if phase==23:
        if get(o,FEEDBACK)!=0 or get(o,MO)!=MATHREP:
            return failure(o,1,107)
        if get(o,MO+8)!=0:
            put(o,DETAIL,get(o,MO+32))
            return failure(o,1,get(o,MO+16))
        put(o,TIMEBITS,get(o,MO+24))
        return again(o,24)
    if phase==24:
        math_packet(o,0,get(o,TIMEBITS),get(o,CLOCKBITS))
        return math(o,25,128)
    if phase==25:
        if math_ok(o)==False:
            return failure(o,1,107)
        put(o,TIMEBITS,get(o,MO+24))
        return again(o,26)
    if phase==26:
        return managed_drop(o,w,27,VALUECAP,get(o,NODE)+216)
    if phase==27:
        return again(o,40)
    return failure(o,1,107)

def capture(s:readbuf,o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==30:
        n=get(o,NINPUT)
        if n>(MAX-24)//120 or n>MAX//16:
            return failure(o,3,103)
        capacity=1
        while capacity<n*2:
            if capacity>MAX//2:
                return failure(o,3,103)
            capacity=capacity*2
        if capacity>MAX//8:
            return failure(o,3,103)
        put(o,TABLECAP,capacity)
        return allocate(o,31,512)
    if phase==31:
        ptr=get(o,FEEDBACK)
        if ptr==0:
            return failure(o,3,103)
        put(o,NODE,ptr)
        zero(o,HEADER,256)
        put(o,HEADER,NODEMAGIC)
        put(o,HEADER+16,get(o,ROOTPTR))
        put(o,HEADER+24,get(o,PID))
        put(o,HEADER+128,get(o,RAND))
        put(o,HEADER+136,get(o,RAND+8))
        put(o,HEADER+144,get(o,OP)+2)
        put(o,HEADER+152,1)
        put(o,HEADER+176,get(o,NINPUT))
        put(o,HEADER+240,M_NODE_TAG)
        return lock(o,80)
    if phase==80:
        if get(w,24)!=0:
            return failure(o,1,107)
        put(o,HEADER+8,get(w,48))
        return memory(o,81,3,HEADER,0,get(o,NODE),256)
    if phase==81:
        put(w,48,get(o,NODE))
        put(o,REGISTERED,1)
        return unlock(o,82)
    if phase==82:
        if get(o,NINPUT)==0:
            return again(o,90)
        return allocate(o,83,get(o,NINPUT)*120+24)
    if phase==83:
        ptr=get(o,FEEDBACK)
        if ptr==0:
            return failure(o,3,103)
        put(o,VECTOR,ptr)
        put(o,M_PINS,ptr+get(o,NINPUT)*96)
        put(o,HEADER+40,ptr)
        return memory(o,84,3,HEADER,0,get(o,NODE),256)
    if phase==84:
        return allocate(o,85,get(o,NINPUT)*8)
    if phase==85:
        ptr=get(o,FEEDBACK)
        if ptr==0:
            return failure(o,3,103)
        put(o,QUEUE,ptr)
        put(o,HEADER+56,ptr)
        return memory(o,86,3,HEADER,0,get(o,NODE),256)
    if phase==86:
        return allocate(o,87,get(o,TABLECAP)*8)
    if phase==87:
        ptr=get(o,FEEDBACK)
        if ptr==0:
            return failure(o,3,103)
        put(o,TABLE,ptr)
        put(o,HEADER+104,ptr)
        put(o,HEADER+112,get(o,TABLECAP))
        return memory(o,90,3,HEADER,0,get(o,NODE),256)
    if phase==90:
        if get(o,OP)==0 or word(s,0)==REQ2:
            return again(o,40)
        if word(s,32)==0 and word(s,40)==0 and word(s,48)==0:
            put(o,TIMEFLAG,1)
            return again(o,40)
        value_packet(o,5)
        copy_input(s,32,o,RQ+24,24)
        return value(o,w,10)
    if phase==40:
        if get(o,INPUTI)==get(o,NINPUT):
            return lock(o,100)
        zero(o,RQ,128)
        put(o,RQ,M_PROVIDER_REQ)
        copy_input(s,128+get(o,INPUTI)*24,o,RQ+16,24)
        return invoke(o,41,get(o,M_BIND),RQ,128,CHILD,102400,get(o,M_BIND+8),512)
    if phase==41:
        if get(o,FEEDBACK)!=0 or get(o,CHILD)!=M_PROVIDER_REP or get(o,CHILD+96)!=1 or get(o,CHILD+104)>1 or get(o,CHILD+112)>1:
            put(o,M_UNKNOWN,1)
            return failure(o,1,107)
        if get(o,CHILD+104)==0:
            if get(o,CHILD+24)!=0 or get(o,CHILD+32)!=0 or get(o,CHILD+40)!=0:
                put(o,M_UNKNOWN,1)
            return failure(o,1,choose(get(o,CHILD+8)==5,103,107))
        if get(o,CHILD+24)==0 or get(o,CHILD+32)==0 or get(o,CHILD+40)==0:
            put(o,M_UNKNOWN,1)
            return failure(o,1,107)
        within(o,M_PIN,CHILD+24,24)
        zero(o,ROW,96)
        within(o,ROW,CHILD+48,48)
        put(o,TEMPHELD,1)
        put(o,M_ATTEMPT,get(o,CHILD+8))
        put(o,M_QUEUE,choose(get(o,CHILD+112)!=0,1,get(o,M_QUEUE)))
        put(o,M_DELIVERY_KIND,get(o,CHILD+16))
        return memory(o,47,3,M_PIN,0,get(o,M_PINS)+get(o,NINPUT)*24,24)
    if phase==47:
        if (get(o,M_ATTEMPT)!=0 and get(o,M_ATTEMPT)!=11) or get(o,M_DELIVERY_KIND)!=7:
            return failure(o,1,107)
        public_packet(o,21)
        within(o,RQ+16,ROW,48)
        return public(o,w,42)
    if phase==42:
        if public_ok(o)==False:
            return public_failure(o)
        if get(o,CHILD+16)!=7 or get(o,CHILD+96)==0:
            return failure(o,1,107)
        key=get(o,CHILD+96)
        put(o,ROW+48,key)
        put(o,SLOT,hash(key)&(get(o,TABLECAP)-1))
        put(o,PROBE,0)
        return again(o,43)
    if phase==43:
        if get(o,PROBE)>=get(o,TABLECAP):
            return failure(o,1,107)
        return memory(o,44,0,get(o,TABLE)+get(o,SLOT)*8,3,HASHCELL,8)
    if phase==44:
        index=get(o,HASHCELL)
        if index==0:
            return again(o,50)
        if index>get(o,UNIQUE):
            return failure(o,1,107)
        return memory(o,45,0,get(o,VECTOR)+(index-1)*96+48,3,HASHCELL,8)
    if phase==45:
        if get(o,HASHCELL)==get(o,ROW+48):
            return managed_drop(o,w,46,M_PIN,get(o,M_PINS)+get(o,NINPUT)*24)
        put(o,PROBE,get(o,PROBE)+1)
        put(o,SLOT,(get(o,SLOT)+1)&(get(o,TABLECAP)-1))
        return again(o,43)
    if phase==46:
        put(o,TEMPHELD,0)
        put(o,INPUTI,get(o,INPUTI)+1)
        return again(o,40)
    if phase==50:
        put(o,ROW+56,1)
        put(o,ROW+64,get(o,INPUTI))
        return memory(o,51,3,ROW,0,get(o,VECTOR)+get(o,UNIQUE)*96,96)
    if phase==51:
        return memory(o,53,3,M_PIN,0,get(o,M_PINS)+get(o,UNIQUE)*24,24)
    if phase==53:
        zero(o,M_PIN,24)
        return memory(o,54,3,M_PIN,0,get(o,M_PINS)+get(o,NINPUT)*24,24)
    if phase==54:
        put(o,TEMPHELD,0)
        return write_pointer(o,52,get(o,TABLE)+get(o,SLOT)*8,get(o,UNIQUE)+1)
    if phase==52:
        put(o,UNIQUE,get(o,UNIQUE)+1)
        put(o,INPUTI,get(o,INPUTI)+1)
        return again(o,40)
    return failure(o,1,107)

def exceptions(s:readbuf,o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==401:
        if get(o,HASHCELL)>=get(o,UNIQUE):
            return failure(o,1,107)
        put(o,INDEX,get(o,HASHCELL))
        return write_pointer(o,402,get(o,NODE)+200,get(o,HEADER+200)+1)
    if phase==402:
        return memory(o,403,0,get(o,VECTOR)+get(o,INDEX)*96,3,ROW,96)
    if phase==403:
        return unlock(o,404)
    if phase==404:
        public_packet(o,9)
        within(o,RQ+16,ROW,48)
        return public(o,w,405)
    if phase==405:
        if public_ok(o)==False:
            return public_failure(o)
        if get(o,CHILD+96)==1:
            return again(o,300)
        if get(o,CHILD+96)!=2:
            return failure(o,1,107)
        public_packet(o,11)
        within(o,RQ+16,ROW,48)
        return public(o,w,406)
    if phase==406:
        if get(o,FEEDBACK)!=0 or get(o,CHILD)!=PUBLICREP:
            put(o,M_UNKNOWN,1)
            return failure(o,1,107)
        if get(o,CHILD+16)==200:
            return public_failure(o)
        if get(o,CHILD+16)==0:
            if public_ok(o)==False:
                return public_failure(o)
            return again(o,300)
        if get(o,CHILD+16)!=4 or get(o,CHILD+72)==0 or get(o,CHILD+80)==0 or get(o,CHILD+88)==0:
            put(o,M_UNKNOWN,1)
            return failure(o,1,107)
        within(o,VALUECAP,CHILD+72,24)
        put(o,M_ATTEMPT,choose(public_ok(o),1,0))
        return memory(o,409,3,VALUECAP,0,get(o,NODE)+216,24)
    if phase==409:
        if get(o,M_ATTEMPT)==0 or get(o,CHILD+120)==MAX:
            return failure(o,1,107)
        value_packet(o,7)
        within(o,RQ+24,VALUECAP,24)
        return value(o,w,408)
    if phase==408:
        if value_ok(o)==False:
            return failure(o,1,107)
        put(o,FOUND,choose(get(o,CHILD+16)!=0,1,0))
        return managed_drop(o,w,407,VALUECAP,get(o,NODE)+216)
    if phase==407:
        return again(o,300)
    return failure(o,1,107)

def timeout_start(s:readbuf,o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==700:
        if word(s,32)==0 and word(s,40)==0 and word(s,48)==0:
            put(o,TIMERREADY,1)
            put(o,TIMEFLAG,1)
            return again(o,300)
        if get(w,168)==0 or get(o,UNIQUE)==0 or get(o,VECTOR)==0:
            return failure(o,1,107)
        return memory(o,703,0,get(o,VECTOR),3,ROW,96)
    if phase==703:
        public_packet(o,10)
        within(o,RQ+16,ROW,48)
        copy_input(s,32,o,RQ+104,24)
        return invoke(o,701,get(w,168),RQ,192,CHILD,16384,get(o,ROOTPTR),256)
    if phase==701:
        if get(o,FEEDBACK)!=0 or get(o,CHILD)!=TIMEREP:
            put(o,M_UNKNOWN,1)
            return failure(o,1,107)
        if get(o,CHILD+48)!=1 or get(o,CHILD+56)>1 or get(o,CHILD+64)>1 or get(o,CHILD+72)>1 or get(o,CHILD+80)>1:
            put(o,M_UNKNOWN,1)
            return failure(o,1,107)
        if get(o,CHILD+64)!=0:
            put(o,M_MAP,1)
        if get(o,CHILD+72)!=0:
            put(o,M_QUEUE,1)
        if get(o,CHILD+80)!=0:
            put(o,M_UNKNOWN,1)
        if get(o,CHILD+56)!=0:
            put(o,504,1)
            return failure(o,1,107)
        if get(o,CHILD+8)!=0:
            put(o,DETAIL,get(o,CHILD+40))
            return failure(o,get(o,CHILD+8),get(o,CHILD+16))
        put(o,TIMERREADY,1)
        put(o,TIMEFLAG,get(o,CHILD+32))
        put(o,TIMEOUTNS,get(o,CHILD+24))
        if get(o,TIMEFLAG)!=0 or get(o,TIMEOUTNS)==0:
            return again(o,300)
        return system(o,702,228,12,1,CLOCK,0,0,0,0)
    if phase==702:
        if clock_ok(o)==False:
            return failure(o,1,107)
        now=clock_ns(o)
        ns=get(o,TIMEOUTNS)
        if now>9223372036854775807 or ns>9223372036854775807-now:
            put(o,DEADLINE,9223372036854775807)
        else:
            put(o,DEADLINE,now+ns)
        return again(o,300)
    return failure(o,1,107)

def cleanup(s:readbuf,o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==1000:
        if get(o,NODE)==0:
            return reply_error(o,get(o,ERROR),get(o,CLASS))
        if get(o,HELD)==0:
            return lock(o,1000)
        if get(o,REGISTERED)==0:
            return deallocate(o,1080,get(o,NODE))
        return write_pointer(o,1001,get(o,NODE)+96,0)
    if phase==1001:
        return write_pointer(o,1002,get(o,NODE)+152,1)
    if phase==1002:
        return unlock(o,1010)
    if phase==1010:
        if get(o,M_UNKNOWN)!=0:
            return managed_park(o,w)
        return memory(o,1014,0,get(o,NODE)+288,3,M_YIELD,24)
    if phase==1014:
        return managed_drop(o,w,1015,M_YIELD,get(o,NODE)+288)
    if phase==1015:
        return memory(o,1011,0,get(o,NODE)+216,3,VALUECAP,24)
    if phase==1011:
        return managed_drop(o,w,1012,VALUECAP,get(o,NODE)+216)
    if phase==1012:
        put(o,INDEX,0)
        return again(o,1020)
    if phase==1020:
        if get(o,VECTOR)==0 or get(o,INDEX)>get(o,NINPUT):
            return again(o,1060)
        return memory(o,1021,0,get(o,M_PINS)+get(o,INDEX)*24,3,M_PIN,24)
    if phase==1021:
        return managed_drop(o,w,1022,M_PIN,get(o,M_PINS)+get(o,INDEX)*24)
    if phase==1022:
        put(o,INDEX,get(o,INDEX)+1)
        return again(o,1020)
    if phase==1060:
        if get(o,M_MAP)!=0:
            put(o,M_NEXT,1061)
            return again(o,1104)
        return again(o,1061)
    if phase==1061:
        return deallocate(o,1062,get(o,TABLE))
    if phase==1062:
        if get(o,FEEDBACK)!=0:
            return managed_park(o,w)
        put(o,TABLE,0)
        return write_pointer(o,1063,get(o,NODE)+104,0)
    if phase==1063:
        return deallocate(o,1064,get(o,QUEUE))
    if phase==1064:
        if get(o,FEEDBACK)!=0:
            return managed_park(o,w)
        put(o,QUEUE,0)
        return write_pointer(o,1065,get(o,NODE)+56,0)
    if phase==1065:
        return deallocate(o,1066,get(o,VECTOR))
    if phase==1066:
        if get(o,FEEDBACK)!=0:
            return managed_park(o,w)
        put(o,VECTOR,0)
        put(o,M_PINS,0)
        return write_pointer(o,1067,get(o,NODE)+40,0)
    if phase==1067:
        return lock(o,1070)
    if phase==1070:
        put(o,CURSOR,get(w,48))
        put(o,PREV,0)
        return again(o,1071)
    if phase==1071:
        if get(o,CURSOR)==0:
            put(o,M_UNKNOWN,1)
            return managed_park(o,w)
        return memory(o,1072,0,get(o,CURSOR),3,HEADER,256)
    if phase==1072:
        if get(o,CURSOR)!=get(o,NODE):
            put(o,PREV,get(o,CURSOR))
            put(o,CURSOR,get(o,HEADER+8))
            return again(o,1071)
        put(o,M_NEXT_NODE,get(o,HEADER+8))
        return deallocate(o,1073,get(o,NODE))
    if phase==1073:
        if get(o,FEEDBACK)!=0:
            return managed_park(o,w)
        if get(o,PREV)==0:
            put(w,48,get(o,M_NEXT_NODE))
            return again(o,1074)
        return write_pointer(o,1074,get(o,PREV)+8,get(o,M_NEXT_NODE))
    if phase==1074:
        put(o,REGISTERED,0)
        put(o,NODE,0)
        put(o,M_CONSUMED,1)
        return unlock(o,1090)
    if phase==1080:
        if get(o,FEEDBACK)!=0:
            put(o,M_UNKNOWN,1)
            return managed_park(o,w)
        put(o,NODE,0)
        put(o,M_CONSUMED,1)
        return unlock(o,1090)
    if phase==1090:
        if get(o,ERROR)!=0:
            return reply_error(o,get(o,ERROR),get(o,CLASS))
        zero(o,0,128)
        put(o,0,REP)
        put(o,16,choose(get(o,KIND)==4,4,0))
        return managed_reply_facts(o,0)
    return managed_park(o,w)

def managed_retirement(s:readbuf,o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==1100:
        if managed_drop_reply(o,True)==False:
            put(o,M_UNKNOWN,1)
            return managed_park(o,w)
        if get(o,CHILD+96)!=1:
            return managed_park(o,w)
        zero(o,get(o,M_CAP_AT),24)
        if get(o,M_CAP_PTR)!=0:
            return memory(o,1101,3,get(o,M_CAP_AT),0,get(o,M_CAP_PTR),24)
        return again(o,1101)
    if phase==1101:
        if get(o,M_UNKNOWN)!=0:
            return managed_park(o,w)
        if get(o,M_MAP)!=0:
            return again(o,1104)
        return again(o,get(o,M_NEXT))
    if phase==1104:
        value_packet(o,93)
        return value(o,w,1105)
    if phase==1105:
        if managed_drop_reply(o,False)==False:
            put(o,M_UNKNOWN,1)
            return managed_park(o,w)
        if get(o,CHILD+104)!=0:
            return managed_park(o,w)
        put(o,M_MAP,0)
        return again(o,get(o,M_NEXT))
    if phase==1120:
        if get(o,NODE)==0:
            return reply_error(o,1,107)
        return lock(o,1121)
    if phase==1121:
        if get(o,REGISTERED)==0:
            zero(o,HEADER,256)
            put(o,HEADER,NODEMAGIC)
            put(o,HEADER+8,get(w,48))
            put(o,HEADER+16,get(o,ROOTPTR))
            put(o,HEADER+24,get(o,PID))
            put(o,HEADER+32,get(o,UNIQUE))
            put(o,HEADER+40,get(o,VECTOR))
            put(o,HEADER+56,get(o,QUEUE))
            put(o,HEADER+104,get(o,TABLE))
            put(o,HEADER+128,get(o,RAND))
            put(o,HEADER+136,get(o,RAND+8))
            put(o,HEADER+144,get(o,OP)+2)
            put(o,HEADER+176,get(o,NINPUT))
            put(o,HEADER+240,M_NODE_TAG)
            return memory(o,1131,3,HEADER,0,get(o,NODE),256)
        return write_pointer(o,1122,get(o,NODE)+96,0)
    if phase==1122:
        return write_pointer(o,1123,get(o,NODE)+152,0)
    if phase==1123:
        return write_pointer(o,1124,get(o,NODE)+208,1+get(o,M_UNKNOWN))
    if phase==1124:
        put(o,M_PERSIST,get(o,M_MAP))
        put(o,M_PERSIST+8,get(o,M_QUEUE))
        put(o,M_PERSIST+16,get(o,M_UNKNOWN))
        put(o,M_PERSIST+24,1)
        return memory(o,1126,3,M_PERSIST,0,get(o,NODE)+256,32)
    if phase==1126:
        return memory(o,1127,3,CHILD,0,get(o,NODE)+320,128)
    if phase==1127:
        return unlock(o,1125)
    if phase==1125:
        return reply_error(o,1,107)
    if phase==1130:
        if get(o,NODE)==0:
            return reply_error(o,1,107)
        return again(o,1121)
    if phase==1131:
        put(w,48,get(o,NODE))
        put(o,REGISTERED,1)
        return again(o,1121)
    if phase==1140:
        if get(o,ROW+88)!=0 or get(o,ROW+24)==0:
            return failure(o,1,102)
        within(o,OUTROW,ROW,96)
        return memory(o,1141,0,get(o,M_PINS)+get(o,INDEX)*24,3,M_PIN,24)
    if phase==1141:
        return unlock(o,1142)
    if phase==1142:
        value_packet(o,5)
        within(o,RQ+24,M_PIN,24)
        return value(o,w,1143)
    if phase==1143:
        put(o,M_ATTEMPT,choose(managed_take(o,M_YIELD),1,0))
        return memory(o,1150,3,M_YIELD,0,get(o,NODE)+288,24)
    if phase==1150:
        if get(o,M_ATTEMPT)==0:
            return failure(o,1,choose(get(o,CHILD+8)==5,103,107))
        if get(o,M_MAP)!=0:
            put(o,M_NEXT,1150)
            return again(o,1104)
        return managed_drop(o,w,1144,M_PIN,get(o,M_PINS)+get(o,INDEX)*24)
    if phase==1144:
        return lock(o,1145)
    if phase==1145:
        put(o,ROW+88,1)
        zero(o,ROW+24,24)
        return memory(o,1146,3,ROW,0,get(o,VECTOR)+get(o,INDEX)*96,96)
    if phase==1146:
        if get(o,OP)==2:
            return write_pointer(o,1147,get(o,NODE)+80,get(o,HEADER+80)+1)
        return again(o,1147)
    if phase==1147:
        zero(o,M_PIN,24)
        return memory(o,1151,3,M_PIN,0,get(o,NODE)+288,24)
    if phase==1151:
        return write_pointer(o,1148,get(o,NODE)+152,0)
    if phase==1148:
        return unlock(o,981)
    if phase==1160:
        if get(o,M_PERSIST)>1 or get(o,M_PERSIST+8)>1 or get(o,M_PERSIST+16)>1 or get(o,M_PERSIST+24)>1:
            put(o,M_UNKNOWN,1)
            return managed_park(o,w)
        put(o,M_MAP,get(o,M_PERSIST))
        put(o,M_QUEUE,get(o,M_PERSIST+8))
        put(o,M_UNKNOWN,get(o,M_PERSIST+16))
        if get(o,OP)!=4 and (get(o,M_MAP)!=0 or get(o,M_UNKNOWN)!=0 or get(o,M_PERSIST+24)!=0):
            return managed_park(o,w)
        return write_pointer(o,210,get(o,NODE)+152,1)
    return managed_park(o,w)

def managed_park(o:mutbuf,w:mutbuf) -> u32:
    put(o,504,1)
    if get(o,HELD)!=0:
        return again(o,1130)
    return again(o,1120)

def managed_drop(o:mutbuf,w:mutbuf,next:u64,at:u64,ptr:u64) -> u32:
    if get(o,at)==0:
        return again(o,next)
    put(o,M_NEXT,next)
    put(o,M_CAP_AT,at)
    put(o,M_CAP_PTR,ptr)
    value_packet(o,6)
    within(o,RQ+24,at,24)
    return value(o,w,1100)

def managed_drop_reply(o:mutbuf,consume:bool) -> bool:
    if get(o,FEEDBACK)!=0 or get(o,CHILD)!=M_VDROP_REP or get(o,CHILD+88)!=1 or get(o,CHILD+120)!=1:
        return False
    status=get(o,CHILD+8)
    c=get(o,CHILD+96)
    mapping=get(o,CHILD+104)
    queue=get(o,CHILD+112)
    pending=queue
    if mapping!=0:
        pending=1
    if c>1 or mapping>1 or queue>1 or get(o,CHILD+80)!=pending:
        return False
    if status!=0 and status!=1 and status!=6 and status!=11:
        return False
    if c!=0 and (consume==False or (status!=0 and status!=11)):
        return False
    if status==0 and consume and c!=1:
        return False
    if consume==False and (status==1 or (status==6 and pending!=0)):
        return False
    if consume and status==1 and c==0:
        put(o,M_UNKNOWN,1)
    i=16
    while i<80:
        if get(o,CHILD+i)!=0:
            return False
        i=i+8
    put(o,M_MAP,choose(mapping!=0,1,get(o,M_MAP)))
    put(o,M_QUEUE,choose(queue!=0,1,get(o,M_QUEUE)))
    if c==1 and status==11 and mapping==0 and queue==0:
        put(o,M_UNKNOWN,1)
    return True

def managed_take(o:mutbuf,at:u64) -> bool:
    if get(o,FEEDBACK)!=0 or get(o,CHILD)!=VALUEREP or get(o,at)!=0:
        put(o,M_UNKNOWN,1)
        return False
    if get(o,CHILD+88)!=1 or get(o,CHILD+96)>1:
        put(o,M_UNKNOWN,1)
        return False
    if get(o,CHILD+96)==1:
        if get(o,CHILD+24)==0 or get(o,CHILD+32)==0 or get(o,CHILD+40)==0:
            put(o,M_UNKNOWN,1)
            return False
        within(o,at,CHILD+24,24)
    mapping=get(o,CHILD+104)
    queue=get(o,CHILD+112)
    pending=queue
    if mapping!=0:
        pending=1
    if mapping>1 or queue>1 or get(o,CHILD+80)!=pending or get(o,CHILD+120)!=1:
        put(o,M_UNKNOWN,1)
        return False
    put(o,M_MAP,choose(mapping!=0,1,get(o,M_MAP)))
    put(o,M_QUEUE,choose(queue!=0,1,get(o,M_QUEUE)))
    return get(o,CHILD+96)==1 and (get(o,CHILD+8)==0 or get(o,CHILD+8)==11)

def public_ok(o:mutbuf) -> bool:
    if get(o,FEEDBACK)!=0 or get(o,CHILD)!=PUBLICREP:
        return False
    if get(o,CHILD+128)>1 or get(o,CHILD+136)>1 or get(o,CHILD+144)>1:
        return False
    put(o,M_MAP,choose(get(o,CHILD+128)!=0,1,get(o,M_MAP)))
    put(o,M_QUEUE,choose(get(o,CHILD+136)!=0,1,get(o,M_QUEUE)))
    put(o,M_UNKNOWN,choose(get(o,CHILD+144)!=0,1,get(o,M_UNKNOWN)))
    return get(o,CHILD+8)==0 and get(o,M_UNKNOWN)==0

def value_packet(o:mutbuf,op:u64) -> u64:
    zero(o,RQ,128)
    magic=M_QUERY
    if op==5:
        op=91
        magic=M_PRIVATE
    elif op==6:
        op=78
        magic=M_PRIVATE
    elif op==93:
        magic=M_PRIVATE
    put(o,RQ,magic)
    put(o,RQ+8,op)
    return 0

def reply_handle(o:mutbuf,kind:u64) -> u32:
    zero(o,0,128)
    put(o,0,REP)
    put(o,16,kind)
    put(o,24,get(o,NODE))
    put(o,32,get(o,RAND))
    put(o,40,get(o,RAND+8))
    put(o,48,get(o,UNIQUE)-get(o,HEADER+88))
    put(o,56,get(o,HEADER+88))
    put(o,64,get(o,UNIQUE))
    return managed_reply_facts(o,1)

def reply_future(o:mutbuf) -> u32:
    zero(o,0,128)
    put(o,0,REP)
    put(o,16,3)
    within(o,24,M_YIELD,24)
    put(o,72,get(o,INDEX))
    put(o,80,get(o,OUTROW+64))
    put(o,96,choose(get(o,OUTROW+56)==0,1,0))
    return managed_reply_facts(o,1)

def reply_error(o:mutbuf,status:u64,kind:u64) -> u32:
    zero(o,0,128)
    put(o,0,REP)
    put(o,8,status)
    put(o,16,kind)
    if get(o,NODE)!=0:
        put(o,24,get(o,NODE))
        put(o,32,get(o,RAND))
        put(o,40,get(o,RAND+8))
    within(o,72,832,24)
    put(o,96,get(o,DETAIL))
    put(o,64,get(o,UNIQUE))
    return managed_reply_facts(o,choose(get(o,NODE)!=0,1,0))

def managed_reply_facts(o:mutbuf,delivered:u64) -> u32:
    pending=get(o,504)
    if get(o,M_MAP)!=0:
        pending=1
    if get(o,M_UNKNOWN)!=0:
        pending=1
    put(o,104,get(o,M_KNOWN))
    put(o,112,get(o,M_CONSUMED))
    put(o,120,pending)
    put(o,136,get(o,M_QUEUE))
    put(o,144,get(o,M_UNKNOWN))
    put(o,152,delivered)
    put(o,128,get(o,M_MAP))
    return 0
'''
def replace_function(source,name,replacement):
    pattern=r'^def '+re.escape(name)+r'\(.*?(?=^def |\Z)'
    result,n=re.subn(pattern,lambda m:replacement+'\n\n',source,flags=re.M|re.S)
    if n!=1:raise AssertionError((name,n))
    return result
def source_template():
    source=old.SOURCE
    functions=re.findall(r'^def (\w+)\(',OVERLAY,re.M)
    for name in functions:
        match=re.search(r'^def '+name+r'\(.*?(?=^def |\Z)',OVERLAY,re.M|re.S)
        if re.search(r'^def '+name+r'\(',source,re.M):
            source=replace_function(source,name,match.group())
        else:source+='\n'+match.group()
    # The notification list remains byte-compatible.  Operation tags 2 and 3
    # distinguish managed nodes and make the retained raw lookup refuse them.
    source=source.replace('put(o,HEADER+144,get(o,OP))','put(o,HEADER+144,get(o,OP)+2)')
    source=source.replace('put(o,HEADER+176,get(o,UNIQUE))','put(o,HEADER+176,get(o,NINPUT))')
    source=source.replace('        return memory(o,121,3,HEADER,0,get(o,NODE),256)',
        '        put(o,HEADER+240,M_NODE_TAG)\n        return memory(o,121,3,HEADER,0,get(o,NODE),256)')
    source=source.replace('        put(w,48,get(o,NODE))\n        put(o,REGISTERED,1)\n        if get(o,OP)==1:',
        '        put(o,REGISTERED,1)\n        if get(o,OP)==1:')
    # The record was already linked before capturing the first Value pin.
    source=source.replace('        put(o,HEADER+8,get(w,48))\n        put(o,HEADER+16,get(o,ROOTPTR))',
        '        put(o,HEADER+8,get(o,M_NEXT_NODE))\n        put(o,HEADER+16,get(o,ROOTPTR))')
    source=source.replace('    if phase==100:\n        put(o,INDEX,0)',
        '    if phase==100:\n        return memory(o,109,0,get(o,NODE)+8,3,M_NEXT_NODE,8)\n    if phase==109:\n        put(o,INDEX,0)')
    source=source.replace('get(o,HEADER+144)!=1','get(o,HEADER+144)!=3')
    source=source.replace('get(o,HEADER+144)>1','get(o,HEADER+144)<2 or get(o,HEADER+144)>3')
    source=source.replace('get(o,HEADER+144)!=0','get(o,HEADER+144)!=2')
    source=source.replace('        return unlock(o,30)','        return unlock(o,4)')
    source=source.replace('        put(o,REGISTERED,1)\n        put(o,RAND,get(o,HEADER+128))',
        '        put(o,REGISTERED,1)\n        put(o,NINPUT,get(o,HEADER+176))\n        put(o,M_PINS,get(o,VECTOR)+get(o,NINPUT)*96)\n        put(o,M_UNKNOWN,choose(get(o,HEADER+208)==2,1,0))\n        put(o,RAND,get(o,HEADER+128))')
    source=source.replace('        return write_pointer(o,210,get(o,NODE)+152,1)',
        '        return memory(o,1160,0,get(o,NODE)+256,3,M_PERSIST,64)',1)
    source=source.replace('        if bad:\n', '        if get(o,HEADER+240)!=M_NODE_TAG:\n            bad=True\n        if bad:\n')
    source=source.replace(' or (get(o,WHEN)==1 and get(o,HEADER+208)!=0)','')
    # Both retrieval paths release their registry lock before creating the
    # outgoing strong cap, then consume the actual internal token.
    source=source.replace('    if phase==220:\n', '    if phase==220:\n        return again(o,1140)\n    if phase==223:\n')
    source=source.replace('    if phase==532:\n', '    if phase==532:\n        return again(o,1140)\n    if phase==536:\n')
    return source
def source_program():
    source=source_template()
    for key,value in sorted(C.items(),key=lambda x:-len(x[0])):
        source=re.sub(r'\b'+key+r'\b',str(value),source)
    return source
def main():
    tree=document(source_program(),'background_optimizer_future_managed_observers')
    path=ROOT/'examples/hia_bootstrap/background_optimizer_future_managed_observers.hepta'
    path.write_text(render_assembly(tree))
    print(path.name,path.stat().st_size,len(tree['functions']),
        sum(len(f['blocks'])for f in tree['functions']),
        sum(len(b['ops'])for f in tree['functions']for b in f['blocks']),
        max(len(f['blocks'])for f in tree['functions']),flush=True)
if __name__=='__main__':main()

