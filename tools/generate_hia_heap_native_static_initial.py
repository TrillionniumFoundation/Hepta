"""Native initialization of the original structural-budget object context.

The sole foreign entry is fixed native Value role 67. Six caller-owned
capabilities are retained, and the exact original twelve pool identifiers are
created by this role. Schema and document are complete typed wires from the
fixed upstream exporter; this component does not claim an independent
relationship to another capability. The original outer permission remains
pending until the enclosing native owner consumes the actual final receipt.
"""
import ast

C = dict(
    SI_CALL=89, SI_PHASE=2048, SI_SEQUENCE=2056, SI_SHADOW=2064,
    SI_READY=2072, SI_SOURCE=2080, SI_SOURCE_N=2088, SI_SOURCE_COPY=2096,
    SI_INPUT=2104, SI_INPUT_N=2112, SI_INPUT_COPY=2120,
    SI_POOL=2128, SI_POOL_N=2136, SI_POOL_CAP=2144, SI_COUNT=2152,
    SI_INDEX=2160, SI_VALUE_ACTION=2168, SI_VALUE_INDEX=2176,
    SI_DICT_STATE=2184, SI_WIRE=2192, SI_WIRE_N=2200,
    SI_WIRE_CAP=2208, SI_WIRE_COPY=2216,
    SI_CAPTURE_N=1024, SI_SHADOW_N=4096,
    SI_TEMP_COPY=0, SI_VALUE_COPY=512, SI_STATE_COPY=1216,
    SI_OWNER_COPY=2240, SI_ISSUED_COPY=2560, SI_VIEWS_COPY=2688,
    SI_NEXT_COPY=3000, SI_DICT_COPY=3008, SI_TEXT=3040, SI_PREFIX=3168,
    SI_MAGIC=int.from_bytes(b'HIASHQ01','little'),
)

ENTRY = r'''
def static_initial(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o)<HMC_DATA or length(w)!=0:
        return HMC_BAD
    if length(s)>=8 and hword(s,0)==2:
        if hget(o,SI_PHASE)!=32 or length(s)!=hget(o,SI_SOURCE_N)+8 or si_sources(o)==False:
            return hfail(o,46000)
        if si_input_equal(s,o,hget(o,SI_SOURCE),8)==False or si_final_wire(o)==False:
            return hfail(o,46002)
        return 0
    if length(s)==8:
        if hword(s,0)!=1 or hget(o,SI_PHASE)==32 or si_sources(o)==False or hv_enter(o)==False or si_capture(o)==False:
            return hfail(o,46001)
        return 0
    if hget(o,SI_PHASE)==0:
        return si_start(s,o)
    if hget(o,SI_PHASE)==32 or si_sources(o)==False or length(s)!=hget(o,SI_SOURCE_N) or si_input_equal(s,o,hget(o,SI_SOURCE),0)==False:
        return hfail(o,46004)
    result=si_code(si_step(o))
    if result==0:
        return 0
    if result!=HMC_CONTINUE and result!=HMC_RESIZE and result!=HV_CALL:
        return hfail(o,46005)
    if result==HMC_RESIZE and hget(o,HMC_RESIZE_NEEDED)<=length(o):
        return hfail(o,46006)
    if si_capture(o)==False:
        return hfail(o,46007)
    return result
'''

SOURCE = r'''
def si_code(value:u32) -> u64:
    return value

def si_equal(o:mutbuf,a:u64,b:u64,n:u64) -> bool:
    if hspan(o,a,n)==False or hspan(o,b,n)==False:
        return False
    i=0
    while i<n:
        if byte(o,a+i)!=byte(o,b+i):
            return False
        i=i+1
    return True

def si_input_equal(s:readbuf,o:mutbuf,at:u64,skip:u64) -> bool:
    if skip>length(s) or hspan(o,at,length(s)-skip)==False:
        return False
    i=0
    while i<length(s)-skip:
        if byte(s,skip+i)!=byte(o,at+i):
            return False
        i=i+1
    return True

def si_shadow(o:mutbuf) -> u64:
    at=hget(o,SI_SHADOW)
    if at<HMC_DATA or at%8!=0 or hspan(o,at,SI_SHADOW_N)==False:
        return 0
    if hget(o,HMC_DATA_NEXT)<at+SI_SHADOW_N:
        return 0
    return at

def si_capture(o:mutbuf) -> bool:
    at=si_shadow(o)
    if at==0:
        return False
    hput(o,SI_POOL,hget(o,HMC_POOL))
    hput(o,SI_POOL_N,hget(o,HMC_POOL_N))
    hput(o,SI_POOL_CAP,hget(o,HMC_POOL_CAP))
    hwithin(o,at+SI_TEMP_COPY,HMC_TEMP,512)
    hwithin(o,at+SI_VALUE_COPY,HV_STATE,704)
    hwithin(o,at+SI_STATE_COPY,SI_PHASE,SI_CAPTURE_N)
    hwithin(o,at+SI_OWNER_COPY,HMC_MAGIC_AT,320)
    hwithin(o,at+SI_ISSUED_COPY,HMC_ISSUED,128)
    hwithin(o,at+SI_VIEWS_COPY,HMC_INPUT,312)
    hput(o,at+SI_NEXT_COPY,hget(o,HMC_DATA_NEXT))
    return True

def si_value_equal(o:mutbuf,copy:u64) -> bool:
    before=HV_RETURN-HV_STATE
    if si_equal(o,HV_STATE,copy,before)==False or si_equal(o,HV_RETURN+16,copy+before+16,704-before-16)==False:
        return False
    if hget(o,HV_PENDING)!=2:
        return si_equal(o,HV_RETURN,copy+before,16)
    return hget(o,HV_RETURNED)<=1 and (hget(o,HV_RETURNED)==1 or hget(o,HV_RETURN)==HMC_MAX)

def si_key_word(index:u64) -> u64:
    if index==0:
        return 8028911401164104045
    if index==1:
        return 7955995161827500387
    if index==2:
        return 8028075780950091124
    if index==3:
        return 29550
    if index==4:
        return 8385541386362446189
    if index==5:
        return 1936417641
    if index==6:
        return 0
    if index==7:
        return 0
    if index==8:
        return 7812726533012349293
    if index==9:
        return 114849311188063
    if index==10:
        return 0
    if index==11:
        return 0
    if index==12:
        return 7311146959261688173
    if index==13:
        return 8746658362581936223
    if index==14:
        return 7562612
    if index==15:
        return 0
    return 0

def si_key_n(index:u64) -> u64:
    if index==0:
        return 26
    if index==1:
        return 12
    if index==2:
        return 14
    if index==3:
        return 19
    return 0

def si_text_equal(o:mutbuf,at:u64) -> bool:
    i=0
    while i<16:
        if hget(o,at+i*8)!=si_key_word(i):
            return False
        i=i+1
    return True

def si_cap_equal(o:mutbuf,at:u64,source:u64) -> bool:
    if source!=0:
        return si_equal(o,at,source,24)
    return hget(o,at)==0 and hget(o,at+8)==0 and hget(o,at+16)==0

def si_request_source(o:mutbuf) -> bool:
    action=hget(o,SI_VALUE_ACTION)
    if action==0:
        return hget(o,HV_PENDING)==0
    index=hget(o,SI_VALUE_INDEX)
    magic=HV_Q6
    operation=2
    a=0
    b=0
    c=0
    kind=0
    n=0
    tail=0
    shadow=si_shadow(o)
    if action==2:
        if index>=6:
            return False
        magic=HV_Q1
        operation=5
        a=hget(o,SI_SOURCE)+32+index*24
    elif action==3:
        operation=4
    elif action==4:
        if index>=4:
            return False
        kind=4
        n=si_key_n(index)
        tail=shadow+SI_TEXT+index*32
    elif action==5:
        if index>=4 or hget(o,SI_DICT_STATE)!=1 or hp_slot(o,0)==0:
            return False
        magic=HV_Q1
        operation=10
        a=shadow+SI_DICT_COPY
        b=HMC_TEMP+64+index*32
        c=hp_slot(o,0)
    elif action==6:
        magic=HV_Q21
        operation=125
        a=shadow+SI_DICT_COPY
    elif action==7:
        magic=HV_Q5
        operation=78
        a=shadow+SI_DICT_COPY
    elif action!=1:
        return False
    at=hget(o,HV_REQUEST)
    if at<HMC_DATA or hget(o,HV_REQUEST_N)!=128+n or hspan(o,at,128+n)==False:
        return False
    if hget(o,at)!=magic or hget(o,at+8)!=operation or hget(o,at+16)!=0 or hget(o,at+96)!=n or hget(o,at+104)!=kind or hget(o,at+112)!=0 or hget(o,at+120)!=0:
        return False
    if si_cap_equal(o,at+24,a)==False or si_cap_equal(o,at+48,b)==False or si_cap_equal(o,at+72,c)==False:
        return False
    return si_equal(o,at+128,tail,n)

def si_sources(o:mutbuf) -> bool:
    if hv_outer(o)==False or hget(o,HMC_PRIMITIVE)!=HP_WIRE_INITIAL or hget(o,HMC_PROFILE)!=HMC_STATIC:
        return False
    if hget(o,SI_SEQUENCE)!=hget(o,HMC_SEQUENCE) or hget(o,HMC_OBJECT_FINISHED)!=0 or hget(o,HMC_VALUE)!=0:
        return False
    if hget(o,HMC_OBJECT_OUTCOME)!=HMC_MAX or hget(o,HMC_OBJECT_CLASSIFICATION)!=HMC_MAX:
        return False
    at=si_shadow(o)
    if at==0 or hget(o,at+SI_NEXT_COPY)!=hget(o,HMC_DATA_NEXT):
        return False
    if si_equal(o,HMC_MAGIC_AT,at+SI_OWNER_COPY,320)==False or si_equal(o,HMC_ISSUED,at+SI_ISSUED_COPY,128)==False:
        return False
    if si_equal(o,HMC_INPUT,at+SI_VIEWS_COPY,312)==False or si_equal(o,HMC_TEMP,at+SI_TEMP_COPY,512)==False:
        return False
    if si_equal(o,SI_PHASE,at+SI_STATE_COPY,SI_CAPTURE_N)==False or si_value_equal(o,at+SI_VALUE_COPY)==False:
        return False
    if hget(o,SI_SOURCE)!=at+SI_SHADOW_N or hget(o,SI_SOURCE_COPY)!=hget(o,SI_SOURCE)+hget(o,SI_SOURCE_N):
        return False
    if si_equal(o,hget(o,SI_SOURCE),hget(o,SI_SOURCE_COPY),hget(o,SI_SOURCE_N))==False:
        return False
    source=hget(o,SI_SOURCE)
    if hget(o,HMC_MODE)!=hget(o,source+8) or hget(o,HMC_ALLOW_HEAP_CALLBACK)!=hget(o,source+24):
        return False
    if hget(o,SI_INPUT)!=hget(o,HMC_INPUT) or hget(o,SI_INPUT_N)!=hget(o,HMC_INPUT_N):
        return False
    if si_equal(o,hget(o,SI_INPUT),hget(o,SI_INPUT_COPY),hget(o,SI_INPUT_N))==False:
        return False
    if hget(o,SI_POOL)!=hget(o,HMC_POOL) or hget(o,SI_POOL_N)!=hget(o,HMC_POOL_N) or hget(o,SI_POOL_CAP)!=hget(o,HMC_POOL_CAP):
        return False
    count=hget(o,SI_COUNT)
    if count>12 or count!=hget(o,HMC_POOL_N) or hp_held_count(o)!=count:
        return False
    if si_equal(o,hget(o,HMC_POOL),at+SI_PREFIX,count*32)==False:
        return False
    state=hget(o,SI_DICT_STATE)
    if state==1:
        if si_equal(o,HMC_TEMP,at+SI_DICT_COPY,32)==False:
            return False
    elif state==2:
        if hget(o,HMC_TEMP)!=0 or hget(o,HMC_TEMP+8)!=0 or hget(o,HMC_TEMP+16)!=0 or hget(o,HMC_TEMP+24)!=0:
            return False
    elif state!=0:
        return False
    if si_text_equal(o,at+SI_TEXT)==False or si_request_source(o)==False:
        return False
    n=hget(o,SI_WIRE_N)
    if n!=0 and (n!=hget(o,SI_WIRE_CAP) or si_equal(o,hget(o,SI_WIRE),hget(o,SI_WIRE_COPY),n)==False):
        return False
    if hget(o,SI_PHASE)==32:
        return hget(o,SI_READY)==hget(o,SI_SEQUENCE) and hget(o,HMC_RESULT)==hget(o,SI_WIRE) and hget(o,HMC_RESULT_N)==n
    return hget(o,SI_READY)==0 and hget(o,HMC_RESULT)==0 and hget(o,HMC_RESULT_N)==0

def si_start(s:readbuf,o:mutbuf) -> u32:
    if length(s)<288 or length(s)>2305843009213693000 or hword(s,0)!=SI_MAGIC:
        return hfail(o,46010)
    if hv_outer(o)==False or hget(o,HMC_PRIMITIVE)!=HP_WIRE_INITIAL or hget(o,HMC_PROFILE)!=HMC_STATIC:
        return hfail(o,46011)
    mode=hword(s,8)
    if mode<1 or mode>4 or hget(o,HMC_MODE)!=mode or hword(s,16)>1 or hword(s,24)>1 or hget(o,HMC_ALLOW_HEAP_CALLBACK)!=hword(s,24):
        return hfail(o,46012)
    if hget(o,HMC_ROOT)==0 or hget(o,HMC_PID)==0 or hget(o,SI_SEQUENCE)==hget(o,HMC_SEQUENCE):
        return hfail(o,46013)
    i=32
    while i<176:
        if hword(s,i)==0:
            return hfail(o,46014)
        i=i+24
    i=176
    while i<240:
        if hword(s,i)!=0:
            return hfail(o,46015)
        i=i+8
    schema=hword(s,240)
    doc=hword(s,248)
    if schema<16 or doc<16 or schema>length(s)-256 or doc!=length(s)-256-schema:
        return hfail(o,46016)
    if hword(s,264)!=schema-16 or hword(s,264+schema)!=doc-16:
        return hfail(o,46017)
    if hget(o,HMC_POOL)!=0 or hget(o,HMC_POOL_N)!=0 or hget(o,HMC_POOL_CAP)!=0 or hget(o,HMC_POOL_PENDING_ACTIVE)!=0:
        return hfail(o,46018)
    if hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or hget(o,HMC_OBJECT_FINISHED)!=0 or hget(o,HMC_VALUE)!=0:
        return hfail(o,46019)
    if hget(o,HMC_RESULT)!=0 or hget(o,HMC_RESULT_N)!=0 or hget(o,HMC_OBJECT_OUTCOME)!=HMC_MAX or hget(o,HMC_OBJECT_CLASSIFICATION)!=HMC_MAX:
        return hfail(o,46020)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0:
            return hfail(o,46021)
        i=i+8
    n=hget(o,HMC_INPUT_N)
    if n==0:
        if hget(o,HMC_INPUT)!=0:
            return hfail(o,46022)
    elif hget(o,HMC_INPUT)<HMC_DATA or hspan(o,hget(o,HMC_INPUT),n)==False or hget(o,HMC_INPUT)>hget(o,HMC_DATA_NEXT) or n>hget(o,HMC_DATA_NEXT)-hget(o,HMC_INPUT):
        return hfail(o,46023)
    capacity=length(s)+56
    total=SI_SHADOW_N+length(s)*2+capacity*2+64
    if n>HMC_MAX-total:
        return hfail(o,46024)
    at=halloc(o,total+n)
    if at==0:
        return HMC_RESIZE
    hzero(o,SI_PHASE,SI_CAPTURE_N)
    hzero(o,at,total+n)
    hput(o,SI_SHADOW,at)
    hput(o,SI_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,SI_SOURCE,at+SI_SHADOW_N)
    hput(o,SI_SOURCE_N,length(s))
    hput(o,SI_SOURCE_COPY,at+SI_SHADOW_N+length(s))
    hcopy(s,o,hget(o,SI_SOURCE),0,length(s))
    hcopy(s,o,hget(o,SI_SOURCE_COPY),0,length(s))
    hput(o,SI_INPUT,hget(o,HMC_INPUT))
    hput(o,SI_INPUT_N,n)
    hput(o,SI_INPUT_COPY,(hget(o,SI_SOURCE_COPY)+length(s)+7)&18446744073709551608)
    hwithin(o,hget(o,SI_INPUT_COPY),hget(o,SI_INPUT),n)
    hput(o,SI_WIRE,(hget(o,SI_INPUT_COPY)+n+7)&18446744073709551608)
    hput(o,SI_WIRE_CAP,capacity)
    hput(o,SI_WIRE_COPY,(hget(o,SI_WIRE)+capacity+7)&18446744073709551608)
    i=0
    while i<16:
        hput(o,at+SI_TEXT+i*8,si_key_word(i))
        i=i+1
    hput(o,SI_PHASE,1)
    if si_capture(o)==False:
        return hfail(o,46025)
    return HMC_CONTINUE

def si_again(o:mutbuf,phase:u64) -> u32:
    hput(o,SI_PHASE,phase)
    return HMC_CONTINUE

def si_issue(o:mutbuf,phase:u64,action:u64,index:u64,magic:u64,operation:u64,a:u64,b:u64,c:u64,kind:u64,tail:u64,n:u64) -> u32:
    result=si_code(hv_issue(o,magic,operation,a,b,c,kind,0,tail,n,phase))
    if result==HV_CALL:
        hput(o,SI_VALUE_ACTION,action)
        hput(o,SI_VALUE_INDEX,index)
        hput(o,SI_PHASE,phase)
    return result

def si_complete(o:mutbuf,resume:u64,destination:u64) -> bool:
    if hv_complete(o,resume)==False or hget(o,HV_STATUS)!=0:
        return False
    if destination!=0:
        if hv_take_owned(o,destination)==False:
            return False
    return hget(o,HV_OWNED_REMAINING)==0

def si_adopt(o:mutbuf,slot:u64,expected:u64,phase:u64) -> u32:
    if hget(o,SI_COUNT)!=expected or hget(o,HMC_POOL_N)!=expected or hv_saved_reply(o)==False:
        return hfail(o,46030)
    identifier=hp_adopt(o,slot)
    if identifier==HMC_MAX:
        if hget(o,HMC_RESIZE_NEEDED)>length(o):
            return HMC_RESIZE
        return hfail(o,46031)
    at=hp_slot(o,identifier)
    if identifier!=expected or at==0:
        return hfail(o,46032)
    hwithin(o,si_shadow(o)+SI_PREFIX+identifier*32,at,32)
    hput(o,SI_COUNT,expected+1)
    return si_again(o,phase)

def si_none(o:mutbuf) -> u32:
    phase=hget(o,SI_PHASE)
    if phase==1:
        return si_issue(o,2,1,0,HV_Q6,2,0,0,0,0,0,0)
    if phase==2:
        if si_complete(o,2,HMC_TEMP)==False:
            return hfail(o,46040)
        return si_again(o,3)
    if phase==3:
        return si_adopt(o,HMC_TEMP,0,4)
    return hfail(o,46041)

def si_retain(o:mutbuf) -> u32:
    phase=hget(o,SI_PHASE)
    index=hget(o,SI_INDEX)
    if index>=6:
        return hfail(o,46042)
    if phase==4:
        hwithin(o,HMC_TEMP,hget(o,SI_SOURCE)+32+index*24,24)
        hput(o,HMC_TEMP+24,2)
        return si_issue(o,5,2,index,HV_Q1,5,HMC_TEMP,0,0,0,0,0)
    if phase==5:
        if si_complete(o,5,HMC_TEMP+32)==False:
            return hfail(o,46043)
        return si_again(o,6)
    if phase==6:
        result=si_code(si_adopt(o,HMC_TEMP+32,index+1,4))
        if result!=HMC_CONTINUE:
            return result
        hzero(o,HMC_TEMP,32)
        hput(o,SI_INDEX,index+1)
        if index==5:
            return si_again(o,7)
        return HMC_CONTINUE
    return hfail(o,46044)

def si_dictionary(o:mutbuf) -> u32:
    if hget(o,SI_PHASE)==7:
        return si_issue(o,8,3,0,HV_Q6,4,0,0,0,0,0,0)
    if hget(o,SI_PHASE)==8:
        if si_complete(o,8,HMC_TEMP)==False:
            return hfail(o,46045)
        hwithin(o,si_shadow(o)+SI_DICT_COPY,HMC_TEMP,32)
        hput(o,SI_DICT_STATE,1)
        hput(o,SI_INDEX,0)
        return si_again(o,10)
    return hfail(o,46046)

def si_literals(o:mutbuf) -> u32:
    phase=hget(o,SI_PHASE)
    index=hget(o,SI_INDEX)
    if index>=4:
        return hfail(o,46050)
    slot=HMC_TEMP+64+index*32
    if phase==10:
        return si_issue(o,11,4,index,HV_Q6,2,0,0,0,4,si_shadow(o)+SI_TEXT+index*32,si_key_n(index))
    if phase==11:
        if si_complete(o,11,slot)==False:
            return hfail(o,46051)
        return si_again(o,12)
    if phase==12:
        at=hp_slot(o,0)
        if at==0:
            return hfail(o,46052)
        return si_issue(o,13,5,index,HV_Q1,10,HMC_TEMP,slot,at,0,0,0)
    if phase==13:
        if si_complete(o,13,0)==False:
            return hfail(o,46053)
        hput(o,SI_INDEX,index+1)
        if index==3:
            return si_again(o,14)
        return si_again(o,10)
    return hfail(o,46054)

def si_key_set(o:mutbuf) -> u32:
    phase=hget(o,SI_PHASE)
    if phase==14:
        return si_issue(o,15,6,0,HV_Q21,125,HMC_TEMP,0,0,0,0,0)
    if phase==15:
        if hv_complete(o,15)==False or hget(o,HV_STATUS)!=0 or hget(o,HV_KNOWN)!=1 or hget(o,HV_DELIVERED)!=1 or hget(o,HV_DISPOSITION)!=1:
            return hfail(o,46055)
        if hv_take_owned(o,HMC_TEMP+32)==False or hget(o,HV_OWNED_REMAINING)!=0:
            return hfail(o,46056)
        return si_again(o,16)
    if phase==16:
        result=si_code(si_adopt(o,HMC_TEMP+32,7,17))
        if result==HMC_CONTINUE:
            hput(o,SI_INDEX,0)
        return result
    if phase==17:
        index=hget(o,SI_INDEX)
        if index>=4:
            return hfail(o,46057)
        result=si_code(si_adopt(o,HMC_TEMP+64+index*32,index+8,17))
        if result!=HMC_CONTINUE:
            return result
        hput(o,SI_INDEX,index+1)
        if index==3:
            return si_again(o,18)
        return HMC_CONTINUE
    return hfail(o,46058)

def si_drop(o:mutbuf) -> u32:
    if hget(o,SI_PHASE)==18:
        return si_issue(o,19,7,0,HV_Q5,78,HMC_TEMP,0,0,0,0,0)
    if hget(o,SI_PHASE)==19:
        if si_complete(o,19,0)==False or hget(o,HV_KNOWN)!=1 or hget(o,HV_CONSUMED)!=1:
            return hfail(o,46060)
        hzero(o,HMC_TEMP,32)
        hput(o,SI_DICT_STATE,2)
        return si_again(o,30)
    return hfail(o,46061)

def si_wire_digits(value:u64) -> u64:
    n=1
    while value>=10:
        value=value//10
        n=n+1
    return n

def si_wire_integer(o:mutbuf,at:u64,value:u64) -> u64:
    n=si_wire_digits(value)
    hput(o,at,2)
    hput(o,at+8,n)
    stop=at+16
    cursor=stop+n
    while cursor>stop:
        cursor=cursor-1
        store(o,cursor,48+value%10)
        value=value//10
    return stop+n

def si_wire_list(o:mutbuf,at:u64,n:u64) -> u64:
    hput(o,at,5)
    hput(o,at+8,0)
    hput(o,at+16,n)
    return at+24

def si_wire_build(o:mutbuf,start:u64) -> bool:
    source=hget(o,SI_SOURCE)
    schema=hget(o,source+240)
    doc=hget(o,source+248)
    at=si_wire_list(o,start,10)
    at=si_wire_integer(o,at,hget(o,source+8))
    at=si_wire_integer(o,at,1)
    limits=at
    at=si_wire_list(o,at,4)
    index=2
    while index<6:
        at=si_wire_integer(o,at,index)
        index=index+1
    hput(o,limits+8,at-limits-16)
    at=si_wire_integer(o,at,6)
    at=si_wire_integer(o,at,7)
    at=si_wire_integer(o,at,0)
    hwithin(o,at,source+256,schema)
    at=at+schema
    at=si_wire_integer(o,at,hget(o,source+16))
    hwithin(o,at,source+256+schema,doc)
    at=at+doc
    literals=at
    at=si_wire_list(o,at,4)
    index=8
    while index<12:
        at=si_wire_integer(o,at,index)
        index=index+1
    hput(o,literals+8,at-literals-16)
    hput(o,start+8,at-start-16)
    return at-start==hget(o,SI_WIRE_CAP)

def si_final_wire(o:mutbuf) -> bool:
    if hget(o,SI_COUNT)!=12 or hget(o,HMC_POOL_N)!=12 or hget(o,SI_DICT_STATE)!=2:
        return False
    if hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or hv_saved_reply(o)==False:
        return False
    if hget(o,SI_WIRE_N)!=hget(o,SI_WIRE_CAP):
        return False
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0:
            return False
        i=i+8
    if si_wire_build(o,hget(o,SI_WIRE_COPY))==False:
        return False
    return si_equal(o,hget(o,SI_WIRE),hget(o,SI_WIRE_COPY),hget(o,SI_WIRE_N))

def si_finish(o:mutbuf) -> u32:
    if si_final_wire(o)==False:
        return hfail(o,46070)
    hput(o,HMC_RESULT,hget(o,SI_WIRE))
    hput(o,HMC_RESULT_N,hget(o,SI_WIRE_N))
    hput(o,SI_READY,hget(o,SI_SEQUENCE))
    hput(o,SI_PHASE,32)
    if si_capture(o)==False:
        return hfail(o,46071)
    return 0

def si_step(o:mutbuf) -> u32:
    phase=hget(o,SI_PHASE)
    if phase>=1 and phase<=3:
        return si_none(o)
    if phase>=4 and phase<=6:
        return si_retain(o)
    if phase==7 or phase==8:
        return si_dictionary(o)
    if phase>=10 and phase<=13:
        return si_literals(o)
    if phase>=14 and phase<=17:
        return si_key_set(o)
    if phase==18 or phase==19:
        return si_drop(o)
    if phase==30:
        if si_wire_build(o,hget(o,SI_WIRE))==False:
            return hfail(o,46072)
        n=hget(o,SI_WIRE_CAP)
        hput(o,SI_WIRE_N,n)
        hwithin(o,hget(o,SI_WIRE_COPY),hget(o,SI_WIRE),n)
        return si_again(o,31)
    if phase==31:
        return si_finish(o)
    return hfail(o,46073)
'''

def bound_source():
    from tools import generate_hia_heap_native_common as common
    from tools import generate_hia_heap_native_value_protocol as protocol
    from tools import generate_hia_heap_native_pool as pool
    tree=ast.parse(ENTRY+'\n'+SOURCE+'\n'+protocol.HELPERS+'\n'+pool.SOURCE+'\n'+common.HELPERS)
    constants={**common.C,**protocol.C,**C}
    functions={node.name:node for node in tree.body}
    assert len(functions)==len(tree.body) and all(isinstance(n,ast.FunctionDef) for n in tree.body)
    keep={'static_initial'};pending=list(keep)
    while pending:
        for node in ast.walk(functions[pending.pop()]):
            if isinstance(node,ast.Call):
                assert isinstance(node.func,ast.Name)
                name=node.func.id
                if name in functions and name not in keep:
                    keep.add(name);pending.append(name)
    tree.body=[node for node in tree.body if node.name in keep]
    class Bind(ast.NodeTransformer):
        def visit_Name(self,node):
            if isinstance(node.ctx,ast.Load) and node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]),node)
            return node
    return ast.unparse(ast.fix_missing_locations(Bind().visit(tree)))+'\n'


def program():
    from tools.generate_hia_program_llvm_common import document
    return document(bound_source(),'heap_native_static_initial')


def render():
    from tools.generate_hia_program_llvm_common import render_assembly
    return render_assembly(program())


if __name__=='__main__':
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    (root/'examples/hia_bootstrap/heap_native_static_initial.hepta').write_text(render())
