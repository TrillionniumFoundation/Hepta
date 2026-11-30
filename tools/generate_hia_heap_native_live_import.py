"""Import completed native live facts through the actual fixed Value owner.

Role 81 appends the exact original scalar capabilities and their identifiers.
Role 86 independently reruns the complete retained arena representation checks
at entry and at delivery. Neither role consumes the outer heap permission.
The full original envelope, its completed wire, every old and newly appended
pool slot, and each continuation remain in custody across foreign calls.
"""
import ast

C = dict(
    HM_CALL=81, HM_VALIDATE_CALL=86,
    HM_PHASE=4096, HM_SEQUENCE=4104, HM_SHADOW=4112, HM_READY=4120,
    HM_DISPOSITION=4128, HM_NEEDED=4136, HM_WIRE=4144,
    HM_WIRE_CAP=4152, HM_WIRE_N=4160, HM_FIRST_ID=4168,
    HM_COUNT=4176, HM_ADOPTED=4184, HM_CURSOR=4192,
    HM_SOURCE_END=4200, HM_ROW_END=4208, HM_TARGET=4216,
    HM_SCALAR=4224, HM_NEXT_SCALAR=4232, HM_ROW_TARGET=4240,
    HM_ROWS_END=4248, HM_LEGACY=4256,
    HM_POOL=4264, HM_POOL_N=4272, HM_POOL_CAP=4280,
    HM_SOURCE_COPY=4288, HM_WIRE_COPY=4296,
    HM_PREFIX=4304, HM_PREFIX_CAP=4312, HM_TARGET_COPY=4320,
    HM_VALIDATE_PENDING=4328, HM_VALIDATE_RETURN=4336,
    HM_VALIDATE_RETURNED=4344,
    HM_FOREIGN_COPY=4352, HM_FOREIGN_N=4360, HM_FOREIGN_SAVED=4368,
    HM_INPUT=4376, HM_INPUT_N=4384, HM_INPUT_COPY=4392,
    HM_CAPTURE_N=1024, HM_SHADOW_N=4096,
    HM_TEMP_COPY=0, HM_VALUE_COPY=512, HM_GRAPH_COPY=1216,
    HM_LIVE_COPY=2016, HM_OWNER_COPY=2440, HM_ISSUED_COPY=2528,
    HM_STATE_COPY=2688, HM_NEXT_COPY=3728,
)

ENTRY = r'''
def heap_live_import(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o)<HMC_DATA or length(w)!=0:
        return HMC_BAD
    if length(s)==8:
        if hm_enter(o,hword(s,0)):
            return 0
        return 1
    phase=hget(o,HM_PHASE)
    if phase==0 or phase==10:
        return hm_start(s,o)
    if hm_source(o)==False or hl_input_equal(s,o,hget(o,HL_SOURCE))==False or length(s)!=hget(o,HL_SOURCE_N):
        return hfail(o,45001)
    result=hm_code(hm_step(o))
    if result==0:
        return 0
    if result!=HMC_CONTINUE and result!=HMC_RESIZE and result!=HV_CALL and result!=HG_INTEGER_CALL and result!=HM_VALIDATE_CALL:
        return hfail(o,45002)
    if result==HMC_RESIZE and hget(o,HMC_RESIZE_NEEDED)<=length(o):
        return hfail(o,45003)
    if hm_capture(o)==False:
        return hfail(o,45004)
    return result
'''

VALIDATOR = r'''
def heap_live_validate(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o)<HMC_DATA or length(w)!=0:
        return HMC_BAD
    if hget(o,HM_PHASE)==10:
        if hget(o,HM_READY)!=hget(o,HMC_SEQUENCE) or hget(o,HM_VALIDATE_PENDING)!=0 or hget(o,HM_VALIDATE_RETURN)!=0 or hget(o,HM_VALIDATE_RETURNED)!=1:
            return hfail(o,45110)
        if hm_source(o)==False or hm_completed_sources(s,o)==False:
            return hfail(o,45111)
        if hl_result(o,2)==False or hget(o,HL_CURSOR)!=hget(o,HL_MEASURED) or hm_source(o)==False or hm_represented(o)==False:
            return hfail(o,45112)
        return 0
    if hget(o,HM_VALIDATE_PENDING)!=2 or hget(o,HM_VALIDATE_RETURNED)!=0 or hget(o,HM_VALIDATE_RETURN)!=HMC_MAX:
        return hfail(o,45100)
    if hget(o,HM_PHASE)!=1 and hget(o,HM_PHASE)!=9:
        return hfail(o,45101)
    if hm_source(o)==False or hm_completed_sources(s,o)==False:
        return hfail(o,45102)
    if hl_result(o,2)==False or hget(o,HL_CURSOR)!=hget(o,HL_MEASURED) or hm_source(o)==False:
        return hfail(o,45103)
    if hm_represented(o)==False:
        return hfail(o,45104)
    return 0
'''

SOURCE = r'''
def hm_code(value:u32) -> u64:
    return value

def hm_shadow(o:mutbuf) -> u64:
    at=hget(o,HM_SHADOW)
    if at<HMC_DATA or at%8!=0 or hspan(o,at,HM_SHADOW_N)==False:
        return 0
    if hget(o,HMC_DATA_NEXT)<at+HM_SHADOW_N:
        return 0
    return at

def hm_written(o:mutbuf) -> u64:
    target=hget(o,HM_TARGET)
    if target==0:
        return 0
    at=hget(o,HM_WIRE)
    if at<HMC_DATA or target<at or target-at>hget(o,HM_WIRE_CAP):
        return HMC_MAX
    return target-at

def hm_capture(o:mutbuf) -> bool:
    at=hm_shadow(o)
    if at==0 or hm_written(o)==HMC_MAX:
        return False
    hput(o,HM_POOL,hget(o,HMC_POOL))
    hput(o,HM_POOL_N,hget(o,HMC_POOL_N))
    hput(o,HM_POOL_CAP,hget(o,HMC_POOL_CAP))
    hwithin(o,at+HM_TEMP_COPY,HMC_TEMP,512)
    hwithin(o,at+HM_VALUE_COPY,HV_STATE,704)
    hwithin(o,at+HM_GRAPH_COPY,HG_PHASE,800)
    hwithin(o,at+HM_LIVE_COPY,HL_PHASE,424)
    hwithin(o,at+HM_STATE_COPY,HM_PHASE,HM_CAPTURE_N)
    hput(o,at+HM_NEXT_COPY,hget(o,HMC_DATA_NEXT))
    hwithin(o,hget(o,HM_TARGET_COPY),hget(o,HM_WIRE),hm_written(o))
    return True

def hm_return_equal(o:mutbuf,live:u64,copy:u64,n:u64,skip:u64,pending:u64) -> bool:
    if skip<live or skip-live>n or n-(skip-live)<16:
        return False
    if hl_equal(o,live,copy,skip-live)==False or hl_equal(o,skip+16,copy+skip-live+16,n-(skip-live)-16)==False:
        return False
    if pending!=2:
        return hl_equal(o,skip,copy+skip-live,16)
    return hget(o,skip+8)<=1 and (hget(o,skip+8)==1 or hget(o,skip)==HMC_MAX)

def hm_source(o:mutbuf) -> bool:
    if hv_outer(o)==False or hget(o,HMC_PRIMITIVE)!=HP_LIVE or hget(o,HMC_OBJECT_FINISHED)!=0:
        return False
    if hget(o,HMC_RESULT)!=0 or hget(o,HMC_RESULT_N)!=0 or hget(o,HMC_VALUE)!=0:
        return False
    if hget(o,HMC_OBJECT_OUTCOME)!=HMC_MAX or hget(o,HMC_OBJECT_CLASSIFICATION)!=HMC_MAX:
        return False
    if hget(o,HM_SEQUENCE)!=hget(o,HMC_SEQUENCE) or hget(o,HL_SEQUENCE)!=hget(o,HM_SEQUENCE):
        return False
    if hget(o,HL_PHASE)!=3 or hget(o,HL_READY)!=hget(o,HM_SEQUENCE):
        return False
    at=hm_shadow(o)
    if at==0 or hget(o,at+HM_NEXT_COPY)!=hget(o,HMC_DATA_NEXT):
        return False
    if hl_equal(o,HMC_MAGIC_AT,at+HM_OWNER_COPY,64)==False or hl_equal(o,HMC_ISSUED,at+HM_ISSUED_COPY,128)==False:
        return False
    if hl_equal(o,HMC_TEMP,at+HM_TEMP_COPY,512)==False or hl_equal(o,HL_PHASE,at+HM_LIVE_COPY,424)==False:
        return False
    if hm_return_equal(o,HM_PHASE,at+HM_STATE_COPY,HM_CAPTURE_N,HM_VALIDATE_RETURN,hget(o,HM_VALIDATE_PENDING))==False:
        return False
    if hm_return_equal(o,HV_STATE,at+HM_VALUE_COPY,704,HV_RETURN,hget(o,HV_PENDING))==False:
        return False
    if hm_return_equal(o,HG_PHASE,at+HM_GRAPH_COPY,800,HG_RETURN,hget(o,HG_FOREIGN))==False:
        return False
    if hget(o,HM_POOL)!=hget(o,HMC_POOL) or hget(o,HM_POOL_N)!=hget(o,HMC_POOL_N) or hget(o,HM_POOL_CAP)!=hget(o,HMC_POOL_CAP):
        return False
    if hget(o,HM_ADOPTED)>hget(o,HM_COUNT) or hget(o,HM_FIRST_ID)>HMC_MAX-hget(o,HM_COUNT):
        return False
    count=hget(o,HM_FIRST_ID)+hget(o,HM_ADOPTED)
    if count!=hget(o,HMC_POOL_N) or count>hget(o,HMC_POOL_CAP) or count>576460752303423487:
        return False
    if hget(o,HM_PREFIX_CAP)!=(hget(o,HM_FIRST_ID)+hget(o,HM_COUNT))*32:
        return False
    if hl_equal(o,hget(o,HMC_POOL),hget(o,HM_PREFIX),count*32)==False:
        return False
    if hget(o,HM_SOURCE_COPY)!=at+HM_SHADOW_N:
        return False
    if hl_equal(o,hget(o,HL_SOURCE),hget(o,HM_SOURCE_COPY),hget(o,HL_SOURCE_N))==False:
        return False
    if hget(o,HM_INPUT)!=hget(o,HMC_INPUT) or hget(o,HM_INPUT_N)!=hget(o,HMC_INPUT_N):
        return False
    if hl_equal(o,hget(o,HM_INPUT),hget(o,HM_INPUT_COPY),hget(o,HM_INPUT_N))==False:
        return False
    if hl_equal(o,hget(o,HL_WIRE),hget(o,HM_WIRE_COPY),hget(o,HL_WIRE_N))==False:
        return False
    n=hm_written(o)
    if n==HMC_MAX or hl_equal(o,hget(o,HM_WIRE),hget(o,HM_TARGET_COPY),n)==False:
        return False
    if hget(o,HG_FOREIGN)!=0 or hget(o,HM_FOREIGN_SAVED)!=0:
        if hg_foreign_unchanged(o)==False or hm_integer_source(o)==False:
            return False
    if hget(o,HM_FOREIGN_SAVED)!=0:
        if hget(o,HM_FOREIGN_SAVED)!=1 or hget(o,HM_FOREIGN_N)!=hget(o,HG_OUTPUT_N)+hget(o,HG_WORK_N):
            return False
        if hl_equal(o,hget(o,HG_OUTPUT),hget(o,HM_FOREIGN_COPY),hget(o,HM_FOREIGN_N))==False:
            return False
    phase=hget(o,HM_PHASE)
    if hget(o,HV_PENDING)!=0 or phase==8 or ((phase==3 or phase==9 or phase==10) and hget(o,HM_ADOPTED)!=0):
        if hm_value_source(o)==False:
            return False
    return True

def hm_integer_source(o:mutbuf) -> bool:
    scalar=hget(o,HM_SCALAR)
    n=hget(o,scalar+8)
    at=hget(o,HG_INPUT)
    if hget(o,scalar)!=12 or hget(o,HG_INPUT_N)!=n+32:
        return False
    if hget(o,at)!=HG_INTEGER_MAGIC or hget(o,at+8)!=1 or hget(o,at+16)!=n or hget(o,at+24)!=0:
        return False
    return hl_equal(o,at+32,scalar+16,n)

def hm_value_source(o:mutbuf) -> bool:
    scalar=hget(o,HM_SCALAR)
    n=hget(o,scalar+8)
    tail=scalar+16
    kind=4
    if hget(o,scalar)==12:
        if hget(o,HM_FOREIGN_SAVED)!=1:
            return False
        tail=hget(o,HG_OUTPUT)+64
        n=hget(o,hget(o,HG_OUTPUT)+16)
        kind=2
    elif hget(o,scalar)!=4:
        return False
    at=hget(o,HV_REQUEST)
    if hget(o,HV_REQUEST_N)!=n+128 or hget(o,at)!=HV_Q6 or hget(o,at+8)!=2 or hget(o,at+96)!=n or hget(o,at+104)!=kind:
        return False
    if hget(o,at+112)!=0 or hget(o,at+120)!=0:
        return False
    i=16
    while i<96:
        if hget(o,at+i)!=0:
            return False
        i=i+8
    return hl_equal(o,at+128,tail,n)

def hm_identifier(o:mutbuf,at:u64,limit:u64,expected:u64) -> u64:
    end=hl_end(o,at,limit)
    if end==0 or hget(o,at)!=12 or end-at<17 or end-at>25 or byte(o,at+16)!=0:
        return 0
    n=end-at-17
    value=0
    i=0
    while i<n:
        value=value|(byte(o,at+17+i)<<(8*i))
        i=i+1
    if value!=expected or (n!=0 and byte(o,end-1)==0):
        return 0
    return end

def hm_represented(o:mutbuf) -> bool:
    status=hget(o,hget(o,HL_SOURCE)+16)
    count=0
    if status==0:
        count=4
        if hget(o,HL_MODE)<2:
            count=hget(o,HL_FUNCTION_N)*2
    if hget(o,HM_COUNT)!=count:
        return False
    if hget(o,HM_PHASE)==1:
        return hget(o,HM_ADOPTED)==0 and hget(o,HM_TARGET)==0 and hget(o,HM_WIRE_N)==0
    if (hget(o,HM_PHASE)!=9 and hget(o,HM_PHASE)!=10) or hget(o,HM_ADOPTED)!=count:
        return False
    if status==1:
        return hget(o,HM_DISPOSITION)==1 and hget(o,HM_NEEDED)==hget(o,HL_ARENA_NEEDED) and hget(o,HM_WIRE_N)==0
    source=hget(o,HL_WIRE)
    sn=hget(o,HL_WIRE_N)
    target=hget(o,HM_WIRE)
    tn=hget(o,HM_WIRE_N)
    if hget(o,HM_DISPOSITION)!=0 or hget(o,HM_NEEDED)!=0 or tn!=hm_written(o):
        return False
    if status==3:
        return sn==tn and hl_equal(o,source,target,sn)
    if status!=0 or tn<sn or hget(o,target)!=5 or hget(o,target+8)!=tn-16:
        return False
    identifier=hget(o,HM_FIRST_ID)
    if hget(o,HL_MODE)>=2:
        if hget(o,target+16)!=10 or hl_equal(o,source+24,target+24,sn-24)==False:
            return False
        at=target+sn
        i=0
        while i<4:
            at=hm_identifier(o,at,target+tn,identifier+i)
            if at==0:
                return False
            i=i+1
        return at==target+tn
    if hget(o,target+16)!=6 or hl_equal(o,source+24,target+24,17)==False or hget(o,target+41)!=5 or hget(o,target+57)!=hget(o,HL_FUNCTION_N):
        return False
    se=hl_end(o,source+41,source+sn)
    te=hl_end(o,target+41,target+tn)
    if se==0 or te==0:
        return False
    si=source+65
    ti=target+65
    i=0
    while i<hget(o,HL_FUNCTION_N):
        sr=hl_end(o,si,se)
        tr=hl_end(o,ti,te)
        if sr==0 or tr==0 or sr-si<24 or tr-ti<24 or hget(o,ti)!=5 or hget(o,ti+16)!=4:
            return False
        if hl_equal(o,si+24,ti+24,sr-si-24)==False:
            return False
        at=hm_identifier(o,ti+sr-si,tr,identifier)
        if at==0:
            return False
        at=hm_identifier(o,at,tr,identifier+1)
        if at!=tr:
            return False
        identifier=identifier+2
        si=sr
        ti=tr
        i=i+1
    return si==se and ti==te and source+sn-se==target+tn-te and hl_equal(o,se,te,source+sn-se)

def hm_validate_issue(o:mutbuf,phase:u64) -> u32:
    if hget(o,HM_VALIDATE_PENDING)!=0:
        return hfail(o,45010)
    hput(o,HM_PHASE,phase)
    hput(o,HM_VALIDATE_PENDING,1)
    hput(o,HM_VALIDATE_RETURN,HMC_MAX)
    hput(o,HM_VALIDATE_RETURNED,0)
    return HM_VALIDATE_CALL

def hm_enter(o:mutbuf,kind:u64) -> bool:
    if hm_source(o)==False:
        return False
    if kind==1:
        if hget(o,HM_PHASE)!=7 or hv_enter(o)==False:
            return False
    elif kind==2:
        if hget(o,HM_PHASE)!=5 or hg_enter(o,2)==False:
            return False
    elif kind==3:
        if hget(o,HM_PHASE)!=1 and hget(o,HM_PHASE)!=9:
            return False
        if hget(o,HM_VALIDATE_PENDING)!=1 or hget(o,HM_VALIDATE_RETURNED)!=0 or hget(o,HM_VALIDATE_RETURN)!=HMC_MAX:
            return False
        hput(o,HM_VALIDATE_PENDING,2)
    else:
        return False
    return hm_capture(o)

def hm_start(s:readbuf,o:mutbuf) -> u32:
    if hm_completed_sources(s,o)==False or hget(o,HM_SEQUENCE)==hget(o,HMC_SEQUENCE):
        return hfail(o,45020)
    if hget(o,HL_ALLOCATION_END)!=hget(o,HMC_DATA_NEXT) or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or hget(o,HG_FOREIGN)!=0:
        return hfail(o,45021)
    if hget(o,HMC_OBJECT_FINISHED)!=0 or hget(o,HMC_RESULT)!=0 or hget(o,HMC_RESULT_N)!=0 or hget(o,HMC_VALUE)!=0:
        return hfail(o,45022)
    if hget(o,HMC_OBJECT_OUTCOME)!=HMC_MAX or hget(o,HMC_OBJECT_CLASSIFICATION)!=HMC_MAX or hp_held_count(o)==HMC_MAX:
        return hfail(o,45023)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0:
            return hfail(o,45024)
        i=i+8
    count=0
    status=hword(s,16)
    if status==0:
        count=4
        if hget(o,HL_MODE)<2:
            if hget(o,HL_FUNCTION_N)>HMC_MAX//2:
                return hfail(o,45025)
            count=hget(o,HL_FUNCTION_N)*2
    elif status!=1 and status!=3:
        return hfail(o,45026)
    old=hget(o,HMC_POOL_N)
    if hget(o,HMC_INPUT_N)==0:
        if hget(o,HMC_INPUT)!=0:
            return hfail(o,45034)
    elif hget(o,HMC_INPUT)<HMC_DATA or hspan(o,hget(o,HMC_INPUT),hget(o,HMC_INPUT_N))==False:
        return hfail(o,45035)
    if old>576460752303423487 or count>576460752303423487-old:
        return hfail(o,45027)
    if count>(HMC_MAX-64-hget(o,HL_WIRE_N))//36:
        return hfail(o,45028)
    capacity=hget(o,HL_WIRE_N)+count*36+64
    total=HM_SHADOW_N+48
    if length(s)>HMC_MAX-total:
        return hfail(o,45029)
    total=total+length(s)
    if hget(o,HMC_INPUT_N)>HMC_MAX-total:
        return hfail(o,45036)
    total=total+hget(o,HMC_INPUT_N)
    if hget(o,HL_WIRE_N)>HMC_MAX-total:
        return hfail(o,45030)
    total=total+hget(o,HL_WIRE_N)
    if (old+count)*32>HMC_MAX-total:
        return hfail(o,45031)
    total=total+(old+count)*32
    if capacity>(HMC_MAX-total)//2:
        return hfail(o,45032)
    total=total+capacity*2
    at=halloc(o,total)
    if at==0:
        return HMC_RESIZE
    hzero(o,HM_PHASE,HM_CAPTURE_N)
    hzero(o,at,HM_SHADOW_N)
    hput(o,HM_SHADOW,at)
    hput(o,HM_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,HM_COUNT,count)
    hput(o,HM_FIRST_ID,old)
    hput(o,HM_SOURCE_COPY,at+HM_SHADOW_N)
    hwithin(o,hget(o,HM_SOURCE_COPY),hget(o,HL_SOURCE),length(s))
    hput(o,HM_INPUT,hget(o,HMC_INPUT))
    hput(o,HM_INPUT_N,hget(o,HMC_INPUT_N))
    hput(o,HM_INPUT_COPY,(hget(o,HM_SOURCE_COPY)+length(s)+7)&18446744073709551608)
    hwithin(o,hget(o,HM_INPUT_COPY),hget(o,HM_INPUT),hget(o,HM_INPUT_N))
    hput(o,HM_WIRE_COPY,(hget(o,HM_INPUT_COPY)+hget(o,HM_INPUT_N)+7)&18446744073709551608)
    hwithin(o,hget(o,HM_WIRE_COPY),hget(o,HL_WIRE),hget(o,HL_WIRE_N))
    hput(o,HM_PREFIX,(hget(o,HM_WIRE_COPY)+hget(o,HL_WIRE_N)+7)&18446744073709551608)
    hput(o,HM_PREFIX_CAP,(old+count)*32)
    hwithin(o,hget(o,HM_PREFIX),hget(o,HMC_POOL),old*32)
    hput(o,HM_WIRE,hget(o,HM_PREFIX)+hget(o,HM_PREFIX_CAP))
    hput(o,HM_WIRE_CAP,capacity)
    hput(o,HM_TARGET_COPY,(hget(o,HM_WIRE)+capacity+7)&18446744073709551608)
    hwithin(o,at+HM_OWNER_COPY,HMC_MAGIC_AT,64)
    hwithin(o,at+HM_ISSUED_COPY,HMC_ISSUED,128)
    result=hm_code(hm_validate_issue(o,1))
    if hm_capture(o)==False:
        return hfail(o,45033)
    return result

def hm_prepare(o:mutbuf) -> u32:
    disposition=hget(o,HL_DISPOSITION)
    if disposition==1:
        if hget(o,HL_WIRE_N)!=0 or hget(o,HM_COUNT)!=0 or hget(o,HL_ARENA_NEEDED)==0:
            return hfail(o,45040)
        hput(o,HM_DISPOSITION,1)
        hput(o,HM_NEEDED,hget(o,HL_ARENA_NEEDED))
        return hm_validate_issue(o,9)
    if disposition!=0 or hget(o,HL_ARENA_NEEDED)!=0:
        return hfail(o,45041)
    source=hget(o,HL_WIRE)
    n=hget(o,HL_WIRE_N)
    target=hget(o,HM_WIRE)
    if n<65 or hget(o,source)!=5 or hget(o,source+8)!=n-16:
        return hfail(o,45042)
    hput(o,HM_SOURCE_END,source+n)
    if hget(o,hget(o,HL_SOURCE)+16)==3:
        if hget(o,HM_COUNT)!=0 or hget(o,source+16)!=5:
            return hfail(o,45043)
        hwithin(o,target,source,n)
        hput(o,HM_TARGET,target+n)
        hput(o,HM_WIRE_N,n)
        return hm_validate_issue(o,9)
    if hget(o,source+16)!=6 or hget(o,source+24)!=12 or hget(o,source+32)!=1 or byte(o,source+40)!=0:
        return hfail(o,45044)
    if hget(o,source+41)!=5 or hget(o,source+49)>n-57:
        return hfail(o,45045)
    rows_end=source+57+hget(o,source+49)
    if hget(o,HL_MODE)<2:
        if hget(o,source+57)!=hget(o,HL_FUNCTION_N) or hget(o,HM_COUNT)!=hget(o,HL_FUNCTION_N)*2:
            return hfail(o,45046)
        hput(o,HM_LEGACY,1)
        hput(o,HM_ROWS_END,rows_end)
        hwithin(o,target,source,65)
        hput(o,HM_TARGET,target+65)
    else:
        if rows_end!=source+65 or hget(o,source+57)!=0 or hget(o,HM_COUNT)!=4:
            return hfail(o,45047)
        hwithin(o,target,source,n)
        hput(o,target+16,10)
        hput(o,HM_TARGET,target+n)
    hput(o,HM_CURSOR,source+65)
    hput(o,HM_PHASE,3)
    return HMC_CONTINUE

def hm_wire_finish(o:mutbuf) -> u32:
    if hget(o,HM_LEGACY)==1:
        end=hget(o,HM_ROWS_END)
        if hget(o,HM_CURSOR)!=end or end>hget(o,HM_SOURCE_END):
            return hfail(o,45050)
        if hw_list(o,hget(o,HM_WIRE)+41,hget(o,HM_TARGET),hget(o,HL_FUNCTION_N))==False:
            return hfail(o,45051)
        n=hget(o,HM_SOURCE_END)-end
        if n>hget(o,HM_WIRE_CAP)-hm_written(o):
            return hfail(o,45052)
        hwithin(o,hget(o,HM_TARGET),end,n)
        hput(o,HM_TARGET,hget(o,HM_TARGET)+n)
    elif hget(o,HM_CURSOR)!=hget(o,HM_SOURCE_END):
        return hfail(o,45053)
    count=10
    if hget(o,HM_LEGACY)==1:
        count=6
    if hw_list(o,hget(o,HM_WIRE),hget(o,HM_TARGET),count)==False:
        return hfail(o,45054)
    hput(o,HM_WIRE_N,hm_written(o))
    return hm_validate_issue(o,9)

def hm_select(o:mutbuf) -> u32:
    if hget(o,HM_ADOPTED)==hget(o,HM_COUNT):
        return hm_wire_finish(o)
    scalar=hget(o,HM_CURSOR)
    limit=hget(o,HM_SOURCE_END)
    if hget(o,HM_LEGACY)==1:
        if hget(o,HM_ADOPTED)%2==0:
            limit=hl_end(o,scalar,hget(o,HM_ROWS_END))
            if limit==0 or limit-scalar<24 or hget(o,scalar)!=5 or hget(o,scalar+16)!=2:
                return hfail(o,45060)
            hput(o,HM_ROW_END,limit)
            hput(o,HM_ROW_TARGET,hget(o,HM_TARGET))
            n=limit-scalar
            if n>hget(o,HM_WIRE_CAP)-hm_written(o):
                return hfail(o,45061)
            hwithin(o,hget(o,HM_TARGET),scalar,n)
            hput(o,HM_TARGET,hget(o,HM_TARGET)+n)
            scalar=scalar+24
        else:
            scalar=hget(o,HM_NEXT_SCALAR)
            limit=hget(o,HM_ROW_END)
    end=hl_end(o,scalar,limit)
    if end==0:
        return hfail(o,45062)
    kind=hget(o,scalar)
    expected=12
    if hget(o,HM_LEGACY)==1 and hget(o,HM_ADOPTED)%2==0:
        expected=4
    if kind!=expected:
        return hfail(o,45063)
    hput(o,HM_SCALAR,scalar)
    hput(o,HM_NEXT_SCALAR,end)
    hput(o,HM_FOREIGN_COPY,0)
    hput(o,HM_FOREIGN_N,0)
    hput(o,HM_FOREIGN_SAVED,0)
    if kind==4:
        hput(o,HM_PHASE,6)
    else:
        if end-scalar<17 or byte(o,scalar+16)!=0:
            return hfail(o,45064)
        hput(o,HM_PHASE,4)
    return HMC_CONTINUE

def hm_integer(o:mutbuf) -> u32:
    n=hget(o,hget(o,HM_SCALAR)+8)
    if n==0 or n>2305843009213693000:
        return hfail(o,45070)
    on=66+n*3
    wn=64+(n//3+2)*8
    if on>HMC_MAX-wn:
        return hfail(o,45071)
    if hget(o,HM_FOREIGN_COPY)==0:
        at=halloc(o,on+wn)
        if at==0:
            return HMC_RESIZE
        hput(o,HM_FOREIGN_COPY,at)
        hput(o,HM_FOREIGN_N,on+wn)
    result=hm_code(hg_foreign(o,2,hget(o,HM_SCALAR)+16,n,1,56005))
    if result==HG_INTEGER_CALL:
        hput(o,HM_PHASE,5)
    return result

def hm_integer_complete(o:mutbuf) -> u32:
    if hg_foreign_complete(o,56005)==False or hget(o,HG_FOREIGN_KIND)!=2:
        return hfail(o,45072)
    out=hget(o,HG_OUTPUT)
    n=hget(o,out+16)
    if hget(o,out)!=HG_INTEGER_REPLY or hget(o,out+8)!=0 or n==0 or n>hget(o,HG_OUTPUT_N)-64 or hget(o,out+24)!=n+64 or hget(o,out+32)>hget(o,HG_WORK_N):
        return hfail(o,45073)
    if hget(o,HM_FOREIGN_N)!=hget(o,HG_OUTPUT_N)+hget(o,HG_WORK_N) or hspan(o,hget(o,HM_FOREIGN_COPY),hget(o,HM_FOREIGN_N))==False:
        return hfail(o,45074)
    hwithin(o,hget(o,HM_FOREIGN_COPY),out,hget(o,HM_FOREIGN_N))
    hput(o,HM_FOREIGN_SAVED,1)
    hput(o,HM_PHASE,6)
    return HMC_CONTINUE

def hm_value_issue(o:mutbuf) -> u32:
    scalar=hget(o,HM_SCALAR)
    kind=4
    at=scalar+16
    n=hget(o,scalar+8)
    if hget(o,scalar)==12:
        kind=2
        if hget(o,HM_FOREIGN_SAVED)!=1:
            return hfail(o,45075)
        at=hget(o,HG_OUTPUT)+64
        n=hget(o,hget(o,HG_OUTPUT)+16)
    elif hget(o,scalar)!=4:
        return hfail(o,45076)
    if n==0:
        at=0
    result=hm_code(hv_issue(o,HV_Q6,2,0,0,0,kind,0,at,n,56007))
    if result==HV_CALL:
        hput(o,HM_PHASE,7)
    return result

def hm_value_complete(o:mutbuf) -> u32:
    if hv_complete(o,56007)==False or hget(o,HV_STATUS)!=0 or hv_take_owned(o,HMC_TEMP)==False:
        return hfail(o,45077)
    if hget(o,HV_OWNED_REMAINING)!=0:
        return hfail(o,45078)
    hput(o,HM_PHASE,8)
    return HMC_CONTINUE

def hm_adopt(o:mutbuf) -> u32:
    if hv_saved_reply(o)==False or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0:
        return hfail(o,45080)
    identifier=hp_adopt(o,HMC_TEMP)
    if identifier==HMC_MAX:
        if hget(o,HMC_RESIZE_NEEDED)>length(o):
            return HMC_RESIZE
        return hfail(o,45081)
    if identifier!=hget(o,HM_FIRST_ID)+hget(o,HM_ADOPTED) or hp_slot(o,identifier)==0:
        return hfail(o,45082)
    hwithin(o,hget(o,HM_PREFIX)+identifier*32,hp_slot(o,identifier),32)
    if hget(o,HM_WIRE_CAP)-hm_written(o)<36:
        return hfail(o,45083)
    end=hw_u64(o,hget(o,HM_TARGET),identifier,HMC_HEAP)
    if end==0:
        return hfail(o,45084)
    hput(o,HM_TARGET,end)
    hput(o,HM_ADOPTED,hget(o,HM_ADOPTED)+1)
    if hget(o,HM_LEGACY)==1:
        if hget(o,HM_ADOPTED)%2==0:
            if hget(o,HM_NEXT_SCALAR)!=hget(o,HM_ROW_END) or hw_list(o,hget(o,HM_ROW_TARGET),end,4)==False:
                return hfail(o,45085)
            hput(o,HM_CURSOR,hget(o,HM_ROW_END))
    else:
        hput(o,HM_CURSOR,hget(o,HM_NEXT_SCALAR))
    hput(o,HM_PHASE,3)
    return HMC_CONTINUE

def hm_finish(o:mutbuf) -> u32:
    if hget(o,HM_ADOPTED)!=hget(o,HM_COUNT) or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or hget(o,HG_FOREIGN)!=0:
        return hfail(o,45090)
    if hget(o,HM_ADOPTED)!=0 and hv_saved_reply(o)==False:
        return hfail(o,45091)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0:
            return hfail(o,45092)
        i=i+8
    if hget(o,HM_DISPOSITION)==1:
        if hget(o,HM_COUNT)!=0 or hget(o,HM_WIRE_N)!=0 or hget(o,HM_NEEDED)==0:
            return hfail(o,45093)
    elif hget(o,HM_DISPOSITION)!=0 or hget(o,HM_WIRE_N)!=hm_written(o) or hget(o,HM_NEEDED)!=0:
        return hfail(o,45094)
    hput(o,HM_READY,hget(o,HM_SEQUENCE))
    hput(o,HM_PHASE,10)
    if hm_capture(o)==False:
        return hfail(o,45097)
    return 0

def hm_step(o:mutbuf) -> u32:
    phase=hget(o,HM_PHASE)
    if phase==1 or phase==9:
        if hget(o,HM_VALIDATE_PENDING)!=2 or hget(o,HM_VALIDATE_RETURNED)!=1 or hget(o,HM_VALIDATE_RETURN)!=0:
            return hfail(o,45095)
        hput(o,HM_VALIDATE_PENDING,0)
        if phase==9:
            return hm_finish(o)
        return hm_prepare(o)
    if phase==3:
        return hm_select(o)
    if phase==4:
        return hm_integer(o)
    if phase==5:
        return hm_integer_complete(o)
    if phase==6:
        return hm_value_issue(o)
    if phase==7:
        return hm_value_complete(o)
    if phase==8:
        return hm_adopt(o)
    return hfail(o,45096)
'''


def completed_sources(arena):
    """Change only the two documented completed-state preconditions."""
    original = next(n for n in ast.parse(arena.SOURCE).body
                    if n.name == 'hl_sources')
    text = ast.unparse(original)
    before = ('if hget(o, HL_ALLOCATION_END) != hget(o, HMC_DATA_NEXT) '
              'or hget(o, HL_READY) != 0:')
    after = ('if hget(o, HL_ALLOCATION_END) > hget(o, HMC_DATA_NEXT) '
             'or hget(o, HL_READY) != hget(o, HL_SEQUENCE) '
             'or hget(o, HL_PHASE) != 3:')
    assert text.count(before) == 1
    updated = text.replace(before, after)
    assert updated.replace(after, before) == text
    node = ast.parse(updated).body[0]
    node.name = 'hm_completed_sources'
    return ast.unparse(node) + '\n'


def bound_source(validator=False):
    from tools import generate_hia_heap_native_common as common
    from tools import generate_hia_heap_native_value_protocol as protocol
    from tools import generate_hia_heap_native_pool as pool
    from tools import generate_hia_heap_native_wire as wire
    from tools import generate_hia_heap_native_graph as graph
    from tools import generate_hia_heap_native_live_arena as arena
    entry = VALIDATOR if validator else ENTRY
    fragments = (entry, SOURCE, completed_sources(arena), arena.SOURCE,
                 graph.SOURCE, protocol.HELPERS, pool.SOURCE,
                 wire.SOURCE, common.HELPERS)
    tree = ast.parse('\n'.join(fragments))
    constants = {**common.C, **protocol.C, **graph.C, **arena.C, **C}
    functions = {node.name: node for node in tree.body}
    assert len(functions) == len(tree.body)
    assert all(isinstance(node, ast.FunctionDef) for node in tree.body)
    keep = {ast.parse(entry).body[0].name}
    pending = list(keep)
    while pending:
        for call in ast.walk(functions[pending.pop()]):
            if isinstance(call, ast.Call):
                assert isinstance(call.func, ast.Name)
                name = call.func.id
                if name in functions and name not in keep:
                    keep.add(name)
                    pending.append(name)
    tree.body = [node for node in tree.body if node.name in keep]

    class Bind(ast.NodeTransformer):
        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load) and node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]), node)
            return node

    return ast.unparse(ast.fix_missing_locations(Bind().visit(tree))) + '\n'


def program(validator=False):
    from tools.generate_hia_program_llvm_common import document
    return document(bound_source(validator),
                    'heap_live_validate' if validator else 'heap_live_import')


def render(validator=False):
    from tools.generate_hia_program_llvm_common import render_assembly
    return render_assembly(program(validator))


if __name__ == '__main__':
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    for name, validator in (('heap_native_live_import', False),
                            ('heap_native_live_validate', True)):
        path = root / 'examples/hia_bootstrap' / (name + '.hepta')
        path.write_text(render(validator))
