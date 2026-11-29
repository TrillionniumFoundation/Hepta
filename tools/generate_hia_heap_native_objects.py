"""Native Value continuations used by the complete heap mechanical adapter.

Each primitive runs underneath one immutable outer permission.  Value calls
use the common single-consumption transport and the sole native arena.  Wire
facts are derived from real replies.  The integer continuation invokes the
fixed lossless native leaf; it never asks a host runtime to inspect a Value.
Rich protocol operations are supplied by the separately bound native Value
extension, not by an exact-type approximation in this module.
"""
import ast

C = dict(
    HO_PHASE=4096, HO_SEQUENCE=4104, HO_IDENTIFIER=4112, HO_KIND=4120,
    HO_COUNT=4128, HO_BYTES=4136, HO_RAW=4144, HO_INDEX=4152,
    HO_CHUNK=4160, HO_WIRE=4168, HO_WIRE_N=4176, HO_RESULT_ID=4184,
    HO_EXHAUSTED=4192, HO_ERROR_CLASS=4200, HO_ERROR_MESSAGE=4208,
    HO_ERROR_MESSAGE_N=4216, HO_DROP_INDEX=4224, HO_AFTER_DROP=4232,
    HO_OUTCOME=4240, HO_NEGATIVE=4248, HO_BITS=4256, HO_LOW=4264,
    HO_INTEGER_CALL=68,
    HI_PENDING=4352, HI_INPUT=4360, HI_INPUT_N=4368, HI_SNAPSHOT=4376,
    HI_OUTPUT=4384, HI_OUTPUT_N=4392, HI_WORK=4400, HI_WORK_N=4408,
    HI_RETURN=4416, HI_RETURNED=4424, HI_SEQUENCE=4432, HI_OUTER=4440,
    HI_CAPTURE=4480,
    HI_REQUEST_MAGIC=int.from_bytes(b'HIAHIN01','little'),
    HI_REPLY_MAGIC=int.from_bytes(b'HIAHIR01','little'),
)

SOURCE = r'''
def ho_again(o:mutbuf,phase:u64) -> u32:
    hput(o,HO_PHASE,phase)
    return HMC_CONTINUE

def ho_issue(o:mutbuf,phase:u64,magic:u64,op:u64,a:u64,b:u64,c:u64,arg0:u64,arg1:u64,tail:u64,n:u64) -> u32:
    result=hv_issue(o,magic,op,a,b,c,arg0,arg1,tail,n,phase)
    if hget(o,HV_PENDING)==1:
        hput(o,HO_PHASE,phase)
    return result

def ho_slot(o:mutbuf) -> u64:
    if hget(o,HO_IDENTIFIER)!=hget(o,HMC_ISSUED+8):
        return 0
    return hp_slot(o,hget(o,HO_IDENTIFIER))

def ho_room(o:mutbuf,n:u64) -> u64:
    at=halloc(o,n)
    if at!=0:
        hzero(o,at,n)
    return at

def ho_owned(o:mutbuf,slot:u64) -> bool:
    if hget(o,HV_STATUS)!=0 or hv_take_owned(o,slot)==False:
        return False
    return True

def ho_finished(o:mutbuf) -> u32:
    if hv_outer(o)==False or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or hget(o,HI_PENDING)!=0:
        return hfail(o,32001)
    if hget(o,HO_SEQUENCE)!=hget(o,HMC_SEQUENCE) or hget(o,HMC_OBJECT_FINISHED)!=0:
        return hfail(o,32002)
    outcome=hget(o,HO_OUTCOME)
    if outcome>1:
        return hfail(o,32003)
    identifier=hget(o,HO_RESULT_ID)
    if outcome==1 and hp_slot(o,identifier)==0:
        return hfail(o,32004)
    at=hget(o,HO_WIRE)
    n=hget(o,HO_WIRE_N)
    if n==0:
        if at!=0:
            return hfail(o,32005)
    elif at<HMC_DATA or hspan(o,at,n)==False:
        return hfail(o,32006)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
            return hfail(o,32007)
        i=i+32
    hput(o,HMC_VALUE,identifier)
    hput(o,HMC_RESULT,at)
    hput(o,HMC_RESULT_N,n)
    hput(o,HMC_OBJECT_OUTCOME,outcome)
    hput(o,HMC_OBJECT_CLASSIFICATION,0)
    hput(o,HMC_OBJECT_FINISHED,hget(o,HMC_SEQUENCE))
    hput(o,HO_PHASE,0)
    return 0

def ho_value_error(o:mutbuf,detail:u64) -> u32:
    if hget(o,HV_STATUS)==5:
        hput(o,HO_ERROR_CLASS,27)
        hput(o,HO_ERROR_MESSAGE,0)
        hput(o,HO_ERROR_MESSAGE_N,0)
        return ho_again(o,32900)
    return hfail(o,detail)

def ho_delivered(o:mutbuf,normal:u64) -> u32:
    if hget(o,HV_KNOWN)!=1 or hget(o,HV_DELIVERED)!=1:
        return ho_value_error(o,32510)
    disposition=hget(o,HV_DISPOSITION)
    if disposition!=1 and disposition!=2:
        return hfail(o,32511)
    if hv_take_owned(o,HMC_TEMP)==False:
        return hfail(o,32512)
    if disposition==2:
        return ho_again(o,32502)
    if hget(o,HV_STATUS)!=0 or hget(o,HV_LOCAL_PENDING)!=0:
        return hfail(o,32513)
    return ho_again(o,normal)

def ho_literal(o:mutbuf,which:u64) -> u64:
    at=ho_room(o,64)
    if at==0:
        return 0
    if which==14:
        hput(o,at,7020671367832103268)
        hput(o,at+8,7453001534312315250)
        hput(o,at+16,2334406575183127653)
        hput(o,at+24,7575168297150346596)
        hput(o,at+32,7957695015158965620)
        hput(o,HO_ERROR_MESSAGE_N,40)
    else:
        hput(o,at,7020671367832103268)
        hput(o,at+8,2338346108031367538)
        hput(o,at+16,2334102001792673891)
        hput(o,at+24,7575168297150346596)
        hput(o,at+32,7957695015158965620)
        hput(o,HO_ERROR_MESSAGE_N,40)
    hput(o,HO_ERROR_MESSAGE,at)
    return at

def hi_unchanged(o:mutbuf) -> bool:
    if hv_outer(o)==False or hget(o,HI_SEQUENCE)!=hget(o,HMC_SEQUENCE) or hget(o,HI_OUTER)!=hget(o,HMC_PRIMITIVE):
        return False
    i=0
    while i<56:
        if byte(o,HI_INPUT+i)!=byte(o,HI_CAPTURE+i):
            return False
        i=i+1
    if hget(o,HI_SEQUENCE)!=hget(o,HI_CAPTURE+56) or hget(o,HI_OUTER)!=hget(o,HI_CAPTURE+64):
        return False
    i=0
    while i<128:
        if byte(o,HMC_ISSUED+i)!=byte(o,HI_CAPTURE+72+i):
            return False
        i=i+1
    at=hget(o,HI_INPUT)
    n=hget(o,HI_INPUT_N)
    held=hget(o,HI_SNAPSHOT)
    out=hget(o,HI_OUTPUT)
    on=hget(o,HI_OUTPUT_N)
    work=hget(o,HI_WORK)
    wn=hget(o,HI_WORK_N)
    if at<HMC_DATA or n<33 or held!=at+n or out!=held+n or work!=out+on:
        return False
    if hspan(o,at,n)==False or hspan(o,held,n)==False or hspan(o,out,on)==False or hspan(o,work,wn)==False:
        return False
    if hget(o,at)!=HI_REQUEST_MAGIC or hget(o,at+8)>2 or hget(o,at+16)!=n-32 or hget(o,at+24)!=0:
        return False
    i=0
    while i<n:
        if byte(o,at+i)!=byte(o,held+i):
            return False
        i=i+1
    return True

def hi_enter(o:mutbuf) -> bool:
    if hget(o,HI_PENDING)!=1 or hget(o,HI_RETURNED)!=0 or hget(o,HI_RETURN)!=HMC_MAX or hi_unchanged(o)==False:
        return False
    hput(o,HI_PENDING,2)
    return True

def hi_issue(o:mutbuf,raw:u64,n:u64,mode:u64) -> u32:
    if hget(o,HI_PENDING)!=0 or n==0 or n>2305843009213693000 or mode>2 or hspan(o,raw,n)==False:
        return hfail(o,32010)
    total=n+32
    on=n+65
    wn=64+(n//9+2)*8
    at=ho_room(o,total*2+on+wn)
    if at==0:
        return HMC_RESIZE
    hput(o,at,HI_REQUEST_MAGIC)
    hput(o,at+8,mode)
    hput(o,at+16,n)
    hwithin(o,at+32,raw,n)
    hwithin(o,at+total,at,total)
    hput(o,HI_INPUT,at)
    hput(o,HI_INPUT_N,total)
    hput(o,HI_SNAPSHOT,at+total)
    hput(o,HI_OUTPUT,at+total*2)
    hput(o,HI_OUTPUT_N,on)
    hput(o,HI_WORK,at+total*2+on)
    hput(o,HI_WORK_N,wn)
    hput(o,HI_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,HI_OUTER,hget(o,HMC_PRIMITIVE))
    hwithin(o,HI_CAPTURE,HI_INPUT,56)
    hput(o,HI_CAPTURE+56,hget(o,HI_SEQUENCE))
    hput(o,HI_CAPTURE+64,hget(o,HI_OUTER))
    hwithin(o,HI_CAPTURE+72,HMC_ISSUED,128)
    hput(o,HI_RETURN,HMC_MAX)
    hput(o,HI_RETURNED,0)
    hput(o,HI_PENDING,1)
    hput(o,HO_PHASE,32014)
    return HO_INTEGER_CALL

def hi_complete(o:mutbuf) -> bool:
    if hget(o,HI_PENDING)!=2 or hget(o,HI_RETURNED)!=1 or hget(o,HI_RETURN)!=0 or hi_unchanged(o)==False:
        return False
    out=hget(o,HI_OUTPUT)
    on=hget(o,HI_OUTPUT_N)
    n=hget(o,out+16)
    if hget(o,out)!=HI_REPLY_MAGIC or hget(o,out+8)!=0 or n>on-64 or hget(o,out+24)!=64+n or hget(o,out+32)>hget(o,HI_WORK_N) or hget(o,out+40)>1:
        return False
    hput(o,HI_PENDING,0)
    return True

def ho_drop_temporaries(o:mutbuf) -> u32:
    phase=hget(o,HO_PHASE)
    if phase==32801:
        if hv_complete(o,32801)==False:
            return hfail(o,32801)
        at=hget(o,HO_DROP_INDEX)
        if hget(o,HV_KNOWN)!=1 or hget(o,HV_CONSUMED)!=1:
            return hfail(o,32802)
        hzero(o,at,32)
        hput(o,HO_DROP_INDEX,at+32)
        hput(o,HO_PHASE,32800)
    i=hget(o,HO_DROP_INDEX)
    while i<HMC_TEMP_END:
        state=hget(o,i+24)
        if state==1:
            hput(o,HO_DROP_INDEX,i)
            return ho_issue(o,32801,HV_Q5,78,i,0,0,0,0,0,0)
        if state==2:
            hzero(o,i,32)
        elif state!=0 or hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0:
            return hfail(o,32803)
        i=i+32
    return ho_again(o,hget(o,HO_AFTER_DROP))

def ho_exception(o:mutbuf) -> u32:
    phase=hget(o,HO_PHASE)
    if phase==32900:
        return ho_issue(o,32901,HV_Q6,32,0,0,0,hget(o,HO_ERROR_CLASS),0,0,0)
    if phase==32901:
        if hv_complete(o,32901)==False or ho_owned(o,HMC_TEMP)==False:
            return hfail(o,32901)
        return ho_again(o,32902)
    if phase==32902:
        return ho_issue(o,32903,HV_Q7,3,0,0,0,0,0,0,0)
    if phase==32903:
        if hv_complete(o,32903)==False or ho_owned(o,HMC_TEMP+32)==False:
            return hfail(o,32903)
        if hget(o,HO_ERROR_MESSAGE_N)==0:
            return ho_again(o,32908)
        return ho_again(o,32904)
    if phase==32904:
        return ho_issue(o,32905,HV_Q6,2,0,0,0,4,0,hget(o,HO_ERROR_MESSAGE),hget(o,HO_ERROR_MESSAGE_N))
    if phase==32905:
        if hv_complete(o,32905)==False or ho_owned(o,HMC_TEMP+64)==False:
            return hfail(o,32905)
        return ho_again(o,32906)
    if phase==32906:
        return ho_issue(o,32907,HV_Q7,16,HMC_TEMP+32,HMC_TEMP+64,0,0,0,0,0)
    if phase==32907:
        if hv_complete(o,32907)==False or hget(o,HV_STATUS)!=0:
            return hfail(o,32907)
        return ho_again(o,32908)
    if phase==32908:
        return ho_issue(o,32909,HV_Q11,40,HMC_TEMP+32,0,0,0,0,0,0)
    if phase==32909:
        if hv_complete(o,32909)==False or ho_owned(o,HMC_TEMP+96)==False:
            return hfail(o,32909)
        return ho_again(o,32910)
    if phase==32910:
        return ho_issue(o,32911,HV_Q11,75,HMC_TEMP,HMC_TEMP+96,0,0,0,0,0)
    if phase==32911:
        if hv_complete(o,32911)==False or ho_owned(o,HMC_TEMP+128)==False:
            return hfail(o,32911)
        return ho_again(o,32912)
    if phase==32912:
        identifier=hp_adopt(o,HMC_TEMP+128)
        if identifier==HMC_MAX:
            return HMC_RESIZE
        hput(o,HO_RESULT_ID,identifier)
        hput(o,HO_OUTCOME,1)
        hput(o,HO_WIRE,0)
        hput(o,HO_WIRE_N,0)
        hput(o,HO_DROP_INDEX,HMC_TEMP)
        hput(o,HO_AFTER_DROP,32999)
        return ho_again(o,32800)
    return hfail(o,32998)

def ho_step(o:mutbuf) -> u32:
    if hv_outer(o)==False or hget(o,HMC_OBJECT_FINISHED)!=0:
        return hfail(o,32020)
    sequence=hget(o,HMC_SEQUENCE)
    phase=hget(o,HO_PHASE)
    if phase==0:
        if hget(o,HO_SEQUENCE)==sequence:
            return hfail(o,32021)
        i=HMC_TEMP
        while i<HMC_TEMP_END:
            if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
                return hfail(o,32022)
            i=i+32
        hzero(o,HO_PHASE,HI_PENDING-HO_PHASE)
        hput(o,HO_SEQUENCE,sequence)
        hput(o,HO_IDENTIFIER,hget(o,HMC_ISSUED+8))
        operation=hget(o,HMC_PRIMITIVE)
        if ho_slot(o)==0:
            return hfail(o,32023)
        if operation==HP_METADATA or operation==HP_STRING or operation==HP_BINARY_INT or operation==HP_LENGTH:
            return ho_again(o,32010)
        if operation==HP_COPY:
            return ho_again(o,32100)
        if operation==HP_ITER_VALUES or operation==HP_ITER_KEYS:
            return ho_again(o,32200)
        if operation==HP_NEXT:
            return ho_again(o,32300)
        if operation==HP_KEY_SET:
            return ho_again(o,32500)
        if operation==HP_NOT_EQUAL:
            if hp_slot(o,hget(o,HMC_ISSUED+16))==0:
                return hfail(o,32514)
            return ho_again(o,32600)
        return hfail(o,32024)
    if hget(o,HO_SEQUENCE)!=sequence or ho_slot(o)==0:
        return hfail(o,32025)
    if phase>=32900 and phase<32999:
        return ho_exception(o)
    if phase==32800 or phase==32801:
        return ho_drop_temporaries(o)
    if phase==32999:
        return ho_finished(o)
    if phase==32010:
        return ho_issue(o,32011,HV_Q6,7,ho_slot(o),0,0,0,0,0,0)
    if phase==32011:
        if hv_complete(o,32011)==False:
            return hfail(o,32026)
        if hget(o,HV_STATUS)!=0:
            return ho_value_error(o,32027)
        kind=hget(o,HMC_VALUE_REPLY+16)
        hput(o,HO_KIND,kind)
        hput(o,HO_COUNT,hget(o,HMC_VALUE_REPLY+48))
        hput(o,HO_BYTES,hget(o,HMC_VALUE_REPLY+72))
        operation=hget(o,HMC_PRIMITIVE)
        if operation==HP_METADATA:
            if kind==1 or kind==2:
                return ho_again(o,32012)
            if kind!=0 and kind!=4 and kind!=5 and kind!=6:
                hput(o,HO_KIND,7)
            return ho_again(o,32016)
        if operation==HP_STRING:
            if kind!=4:
                return hfail(o,32028)
            return ho_again(o,32012)
        if operation==HP_BINARY_INT:
            if kind!=2:
                return hfail(o,32029)
            return ho_again(o,32012)
        if operation==HP_LENGTH:
            if kind!=4 and kind!=5 and kind!=6 and kind!=11:
                return hfail(o,32030)
            return ho_again(o,32017)
        return hfail(o,32031)
    if phase==32012:
        n=hget(o,HO_BYTES)
        if hget(o,HO_RAW)==0:
            if n>HMC_MAX-16:
                return hfail(o,32032)
            raw=ho_room(o,n+16)
            if raw==0:
                return HMC_RESIZE
            hput(o,HO_RAW,raw)
        at=hget(o,HO_INDEX)
        if at==n:
            if hget(o,HO_KIND)==2:
                return ho_again(o,32018)
            if hget(o,HO_KIND)==1:
                if n!=1 or byte(o,hget(o,HO_RAW))>1:
                    return hfail(o,32033)
                hput(o,HO_LOW,byte(o,hget(o,HO_RAW)))
                return ho_again(o,32016)
            return ho_again(o,32015)
        if at>n:
            return hfail(o,32034)
        take=n-at
        if take>8192:
            take=8192
        hput(o,HO_CHUNK,take)
        return ho_issue(o,32013,HV_Q6,19,ho_slot(o),0,0,at,take,0,0)
    if phase==32013:
        if hv_complete(o,32013)==False:
            return hfail(o,32035)
        if hget(o,HV_STATUS)!=0:
            return ho_value_error(o,32036)
        take=hget(o,HO_CHUNK)
        at=hget(o,HO_INDEX)
        n=hget(o,HO_BYTES)
        if at>n or take>n-at or hget(o,HMC_VALUE_REPLY+16)!=hget(o,HO_KIND) or hget(o,HMC_VALUE_REPLY+56)!=at or hget(o,HMC_VALUE_REPLY+64)!=take:
            return hfail(o,32037)
        hwithin(o,hget(o,HO_RAW)+at,HMC_VALUE_REPLY+8192,take)
        hput(o,HO_INDEX,at+take)
        return ho_again(o,32012)
    if phase==32018:
        mode=2
        if hget(o,HMC_PRIMITIVE)==HP_BINARY_INT:
            mode=0
        return hi_issue(o,hget(o,HO_RAW),hget(o,HO_BYTES),mode)
    if phase==32014:
        if hi_complete(o)==False:
            return hfail(o,32038)
        at=hget(o,HI_OUTPUT)
        hput(o,HO_NEGATIVE,hget(o,at+40))
        hput(o,HO_BITS,hget(o,at+48))
        hput(o,HO_LOW,hget(o,at+56))
        if hget(o,HMC_PRIMITIVE)==HP_METADATA:
            if hget(o,HMC_PROFILE)!=HMC_STATIC and hget(o,HO_BITS)>64:
                hput(o,HO_LOW,0)
            return ho_again(o,32016)
        return ho_again(o,32019)
    if phase==32015:
        n=hget(o,HO_BYTES)
        at=hget(o,HO_RAW)
        hwithin(o,at+16,at,n)
        hput(o,at,4)
        hput(o,at+8,n)
        hput(o,HO_WIRE,at)
        hput(o,HO_WIRE_N,n+16)
        return ho_again(o,32999)
    if phase==32016:
        at=ho_room(o,168)
        if at==0:
            return HMC_RESIZE
        end=hw_metadata(o,at,hget(o,HO_KIND),hget(o,HO_NEGATIVE),hget(o,HO_BITS),hget(o,HO_LOW),hget(o,HMC_PROFILE))
        if end==0:
            return hfail(o,32039)
        hput(o,HO_WIRE,at)
        hput(o,HO_WIRE_N,end-at)
        return ho_again(o,32999)
    if phase==32017:
        at=ho_room(o,36)
        if at==0:
            return HMC_RESIZE
        end=hw_u64(o,at,hget(o,HO_COUNT),hget(o,HMC_PROFILE))
        if end==0:
            return hfail(o,32040)
        hput(o,HO_WIRE,at)
        hput(o,HO_WIRE_N,end-at)
        return ho_again(o,32999)
    if phase==32019:
        source=hget(o,HI_OUTPUT)
        n=hget(o,source+16)
        at=ho_room(o,n+16)
        if at==0:
            return HMC_RESIZE
        hput(o,at,12)
        hput(o,at+8,n)
        hwithin(o,at+16,source+64,n)
        hput(o,HO_WIRE,at)
        hput(o,HO_WIRE_N,n+16)
        return ho_again(o,32999)
    if phase==32100:
        return ho_issue(o,32101,HV_PRIVATE,1,ho_slot(o),0,0,0,0,0,0)
    if phase==32101:
        if hv_complete(o,32101)==False:
            return hfail(o,32101)
        if ho_owned(o,HMC_TEMP)==False:
            return ho_value_error(o,32102)
        return ho_again(o,32400)
    if phase==32200:
        mode=2
        if hget(o,HMC_PRIMITIVE)==HP_ITER_KEYS:
            mode=0
        return ho_issue(o,32201,HV_Q2,27,ho_slot(o),0,0,mode,0,0,0)
    if phase==32201:
        if hv_complete(o,32201)==False:
            return hfail(o,32201)
        if ho_owned(o,HMC_TEMP)==False:
            return ho_value_error(o,32202)
        return ho_again(o,32400)
    if phase==32300:
        return ho_issue(o,32301,HV_Q2,28,ho_slot(o),0,0,0,0,0,0)
    if phase==32301:
        if hv_complete(o,32301)==False:
            return hfail(o,32301)
        status=hget(o,HV_STATUS)
        if status==14 or status==15:
            return ho_again(o,32304)
        if status!=0:
            return ho_value_error(o,32302)
        count=hget(o,HV_ROW_COUNT)
        if count==0:
            hput(o,HO_EXHAUSTED,1)
            return ho_again(o,32303)
        if count!=1:
            return hfail(o,32303)
        kind=1
        if hget(o,HMC_VALUE_REPLY+HV_ROWS_AT+16)!=0:
            if hget(o,HMC_VALUE_REPLY+HV_ROWS_AT+40)!=0:
                return hfail(o,32304)
            kind=0
        if hv_take_row_owned(o,0,kind,HMC_TEMP)==False:
            return hfail(o,32305)
        return ho_again(o,32400)
    if phase==32303:
        at=ho_room(o,80)
        if at==0:
            return HMC_RESIZE
        end=hw_next(o,at,hget(o,HO_EXHAUSTED),hget(o,HO_RESULT_ID),hget(o,HMC_PROFILE))
        if end==0:
            return hfail(o,32306)
        hput(o,HO_WIRE,at)
        hput(o,HO_WIRE_N,end-at)
        return ho_again(o,32999)
    if phase==32304:
        hput(o,HO_ERROR_CLASS,26)
        if ho_literal(o,hget(o,HV_STATUS))==0:
            return HMC_RESIZE
        return ho_again(o,32900)
    if phase==32400:
        identifier=hp_adopt(o,HMC_TEMP)
        if identifier==HMC_MAX:
            return HMC_RESIZE
        hput(o,HO_RESULT_ID,identifier)
        if hget(o,HMC_PRIMITIVE)==HP_NEXT:
            return ho_again(o,32303)
        return ho_again(o,32401)
    if phase==32401:
        at=ho_room(o,36)
        if at==0:
            return HMC_RESIZE
        end=hw_u64(o,at,hget(o,HO_RESULT_ID),hget(o,HMC_PROFILE))
        if end==0:
            return hfail(o,32401)
        hput(o,HO_WIRE,at)
        hput(o,HO_WIRE_N,end-at)
        return ho_again(o,32999)
    if phase==32500:
        return ho_issue(o,32501,HV_Q21,125,ho_slot(o),0,0,0,0,0,0)
    if phase==32501:
        if hv_complete(o,32501)==False:
            return hfail(o,32501)
        return ho_delivered(o,32400)
    if phase==32502:
        identifier=hp_adopt(o,HMC_TEMP)
        if identifier==HMC_MAX:
            return HMC_RESIZE
        hput(o,HO_RESULT_ID,identifier)
        hput(o,HO_OUTCOME,1)
        hput(o,HO_WIRE,0)
        hput(o,HO_WIRE_N,0)
        hput(o,HO_DROP_INDEX,HMC_TEMP)
        hput(o,HO_AFTER_DROP,32999)
        return ho_again(o,32800)
    if phase==32600:
        return ho_issue(o,32601,HV_Q21,138,ho_slot(o),hp_slot(o,hget(o,HMC_ISSUED+16)),0,0,0,0,0)
    if phase==32601:
        if hv_complete(o,32601)==False:
            return hfail(o,32601)
        return ho_delivered(o,32602)
    if phase==32602:
        return ho_issue(o,32603,HV_Q6,7,HMC_TEMP,0,0,0,0,0,0)
    if phase==32603:
        if hv_complete(o,32603)==False or hget(o,HV_STATUS)!=0 or hget(o,HMC_VALUE_REPLY+16)!=1 or hget(o,HMC_VALUE_REPLY+72)!=1:
            return hfail(o,32603)
        return ho_again(o,32604)
    if phase==32604:
        return ho_issue(o,32605,HV_Q6,19,HMC_TEMP,0,0,0,1,0,0)
    if phase==32605:
        if hv_complete(o,32605)==False or hget(o,HV_STATUS)!=0 or hget(o,HMC_VALUE_REPLY+16)!=1 or hget(o,HMC_VALUE_REPLY+56)!=0 or hget(o,HMC_VALUE_REPLY+64)!=1:
            return hfail(o,32605)
        value=byte(o,HMC_VALUE_REPLY+8192)
        if value>1:
            return hfail(o,32606)
        hput(o,HO_LOW,1-value)
        return ho_again(o,32607)
    if phase==32607:
        at=ho_room(o,17)
        if at==0:
            return HMC_RESIZE
        end=hw_bool(o,at,hget(o,HO_LOW))
        if end!=at+17:
            return hfail(o,32607)
        hput(o,HO_WIRE,at)
        hput(o,HO_WIRE_N,17)
        hput(o,HO_DROP_INDEX,HMC_TEMP)
        hput(o,HO_AFTER_DROP,32999)
        return ho_again(o,32800)
    return hfail(o,32997)
'''


def bind(source, common, protocol, pool, wire):
    tree = ast.parse(source + '\n' + SOURCE + '\n' + pool.SOURCE + '\n' + wire.SOURCE)
    class Constants(ast.NodeTransformer):
        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load) and node.id in C:
                return ast.copy_location(ast.Constant(C[node.id]), node)
            return node
    return protocol.bind(ast.unparse(ast.fix_missing_locations(Constants().visit(tree))), common)
