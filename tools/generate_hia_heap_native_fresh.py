"""Fresh native verification for the complete heap mechanical owner.

The fixed bridge supplies an actually installed and bound native frontend.
Only that frontend's verify entry, its leased-payload entry, and a bounded
copy from the same retained payload can be requested. Public inputs supply
native Values, never callback addresses or verification results.
"""
import ast

C=dict(
 HF_CALL=71,HF_PHASE=7424,HF_SEQUENCE=7432,HF_IDENTIFIER=7440,
 HF_RESULT_ID=7448,HF_OUTCOME=7456,HF_PAYLOAD=7464,HF_PAYLOAD_N=7488,
 HF_PAYLOAD_PTR=7496,HF_FORMAT=7504,HF_PROFILE=7512,HF_ORIGINAL_N=7520,
 HF_CORE_N=7528,HF_BYTES=7536,HF_ERROR=7544,HF_DETAIL=7552,
 HF_XACTIVE=7560,HF_VACTIVE=7568,HF_DROP_INDEX=7576,HF_WIRE=7584,
 HF_PENDING=7600,HF_KIND=7608,HF_RESUME=7616,HF_RETURN=7624,
 HF_RETURNED=7632,HF_OUTPUT=7640,HF_OUTPUT_N=7648,HF_COPY_SOURCE=7656,
 HF_COPY_N=7664,HF_COPY_DEST=7672,HF_CALL_SEQUENCE=7680,HF_CALL_COMPLETED=7688,
 HF_REQUEST=8192,HF_SNAPSHOT=8320,HF_OUTER_COPY=8448,HF_POOL_COPY=8576,
 HF_FRONT_COPY=8608,HF_CALL_CAPTURE=8704,HF_REPLY_CAPTURE=8832,
 HF_PAYLOAD_COPY=8960,HF_FRONT_EXTRA=8992,
 HF_CAPTURED_BYTES=9024,HF_BYTES_SHADOW=9032,HF_NORMAL_N=9040,HF_NORMAL_HEADER=9048,
 HF_VERIFY_REQUEST=int.from_bytes(b'HIARTVQ1','little'),
 HF_VERIFY_REPLY=int.from_bytes(b'HIARTVR1','little'),
 HF_ERROR_REQUEST=int.from_bytes(b'HIARTXQ1','little'),
 HF_ERROR_REPLY=int.from_bytes(b'HIARTXR1','little'),
 HF_PAYLOAD_REQUEST=int.from_bytes(b'HIABPY01','little'),
 HF_PAYLOAD_REPLY=int.from_bytes(b'HIABPYR1','little'),
 HF_FRONT_MAGIC=int.from_bytes(b'HIARTFC1','little'),
 HF_NORMAL=int.from_bytes(b'HIAVCF01','little'),
)

SOURCE=r'''
def hf_again(o:mutbuf,phase:u64) -> u32:
    hput(o,HF_PHASE,phase)
    return HMC_CONTINUE

def hf_front(w:mutbuf) -> bool:
    if length(w)!=1048576 or hget(w,0)!=HF_FRONT_MAGIC:
        return False
    if hget(w,8)==0 or hget(w,16)==0 or hget(w,24)==0 or hget(w,32)==0 or hget(w,40)==0 or hget(w,48)!=256:
        return False
    if hget(w,128)!=1 or hget(w,248)!=1:
        return False
    return hget(w,16424)!=0 and hget(w,16432)!=0 and hget(w,16440)==256

def hf_source(o:mutbuf,w:mutbuf) -> bool:
    if hv_outer(o)==False or hf_front(w)==False:
        return False
    if hget(o,HF_SEQUENCE)!=hget(o,HMC_SEQUENCE) or hget(o,HMC_PRIMITIVE)!=HP_VERIFY:
        return False
    if hget(o,HF_IDENTIFIER)!=hget(o,HMC_ISSUED+8):
        return False
    slot=hp_slot(o,hget(o,HF_IDENTIFIER))
    if slot==0:
        return False
    i=0
    while i<128:
        if byte(o,HMC_ISSUED+i)!=byte(o,HF_OUTER_COPY+i):
            return False
        i=i+1
    i=0
    while i<32:
        if byte(o,slot+i)!=byte(o,HF_POOL_COPY+i):
            return False
        i=i+1
    i=0
    while i<64:
        if byte(w,i)!=byte(o,HF_FRONT_COPY+i):
            return False
        i=i+1
    if hget(o,HF_CAPTURED_BYTES)!=0 and hf_normal_unchanged(o)==False:
        return False
    return hget(w,16424)==hget(o,HF_FRONT_EXTRA) and hget(w,16432)==hget(o,HF_FRONT_EXTRA+8) and hget(w,16440)==hget(o,HF_FRONT_EXTRA+16)

def hf_normal_unchanged(o:mutbuf) -> bool:
    at=hget(o,HF_CAPTURED_BYTES)
    n=hget(o,HF_NORMAL_N)
    held=hget(o,HF_BYTES_SHADOW)
    if at<HMC_DATA or hget(o,HF_BYTES)!=at or held!=at+n or n<64 or n>16777280:
        return False
    if hspan(o,at,n)==False or hspan(o,held,n)==False:
        return False
    i=0
    while i<n:
        if byte(o,at+i)!=byte(o,held+i):
            return False
        i=i+1
    i=0
    while i<64:
        if byte(o,at+i)!=byte(o,HF_NORMAL_HEADER+i):
            return False
        i=i+1
    return hget(o,HF_PROFILE)==hget(o,at+24) and hget(o,HF_ORIGINAL_N)==hget(o,at+32) and hget(o,HF_CORE_N)==hget(o,at+40)

def hf_call_unchanged(o:mutbuf,w:mutbuf) -> bool:
    if hf_source(o,w)==False:
        return False
    seq=hget(o,HF_CALL_SEQUENCE)
    if seq==0 or seq-1!=hget(o,HF_CALL_COMPLETED):
        return False
    if hget(o,HF_KIND)==0 or hget(o,HF_KIND)>3 or hget(o,HF_RESUME)==0:
        return False
    i=0
    while i<128:
        if byte(o,HF_REQUEST+i)!=byte(o,HF_SNAPSHOT+i):
            return False
        i=i+1
    at=HF_KIND
    j=0
    while at<=HF_CALL_SEQUENCE:
        if at!=HF_RETURN and at!=HF_RETURNED:
            if hget(o,at)!=hget(o,HF_CALL_CAPTURE+j):
                return False
            j=j+8
        at=at+8
    i=0
    while i<32:
        if byte(o,HF_PAYLOAD+i)!=byte(o,HF_PAYLOAD_COPY+i):
            return False
        i=i+1
    out=hget(o,HF_OUTPUT)
    n=hget(o,HF_OUTPUT_N)
    if out<HMC_DATA or n!=524288 or hspan(o,out,n)==False:
        return False
    if hget(o,HF_KIND)==3:
        ptr=hget(o,HF_PAYLOAD_PTR)
        size=hget(o,HF_PAYLOAD_N)
        if hget(o,HF_PAYLOAD)==0 or ptr==0 or size<64 or size>16777280 or ptr>HMC_MAX-size:
            return False
        if hget(o,HF_COPY_SOURCE)!=ptr or hget(o,HF_COPY_N)!=size or hget(o,HF_COPY_DEST)!=hget(o,HF_BYTES):
            return False
        if hget(o,HF_BYTES)<HMC_DATA or hspan(o,hget(o,HF_BYTES),size)==False:
            return False
    elif hget(o,HF_COPY_SOURCE)!=0 or hget(o,HF_COPY_N)!=0 or hget(o,HF_COPY_DEST)!=0:
        return False
    return True

def hf_enter(o:mutbuf,w:mutbuf) -> bool:
    if hget(o,HF_PENDING)!=1 or hget(o,HF_RETURNED)!=0 or hget(o,HF_RETURN)!=HMC_MAX or hf_call_unchanged(o,w)==False:
        return False
    hput(o,HF_PENDING,2)
    return True

def hf_issue(o:mutbuf,w:mutbuf,kind:u64,resume:u64,magic:u64,op:u64,format:u64,slot:u64) -> u32:
    if hf_source(o,w)==False or hget(o,HF_PENDING)!=0 or hget(o,HV_PENDING)!=0:
        return hfail(o,35001)
    seq=hget(o,HF_CALL_SEQUENCE)
    if seq!=hget(o,HF_CALL_COMPLETED) or seq==HMC_MAX or kind==0 or kind>3:
        return hfail(o,35002)
    if kind==1:
        if (magic!=HF_VERIFY_REQUEST and magic!=HF_ERROR_REQUEST) or op>1:
            return hfail(o,35003)
    elif kind==2:
        if magic!=HF_PAYLOAD_REQUEST or (op!=3 and op!=6) or slot!=HF_PAYLOAD or format!=0:
            return hfail(o,35004)
    elif magic!=0 or op!=0 or format!=0 or slot!=0:
        return hfail(o,35005)
    hzero(o,HF_REQUEST,128)
    hput(o,HF_REQUEST,magic)
    hput(o,HF_REQUEST+8,op)
    hput(o,HF_REQUEST+16,format)
    if slot!=0:
        hwithin(o,HF_REQUEST+24,slot,24)
    hwithin(o,HF_SNAPSHOT,HF_REQUEST,128)
    hput(o,HF_KIND,kind)
    hput(o,HF_RESUME,resume)
    hput(o,HF_COPY_SOURCE,0)
    hput(o,HF_COPY_N,0)
    hput(o,HF_COPY_DEST,0)
    if kind==3:
        hput(o,HF_COPY_SOURCE,hget(o,HF_PAYLOAD_PTR))
        hput(o,HF_COPY_N,hget(o,HF_PAYLOAD_N))
        hput(o,HF_COPY_DEST,hget(o,HF_BYTES))
    hput(o,HF_CALL_SEQUENCE,seq+1)
    at=HF_KIND
    j=0
    while at<=HF_CALL_SEQUENCE:
        if at!=HF_RETURN and at!=HF_RETURNED:
            hput(o,HF_CALL_CAPTURE+j,hget(o,at))
            j=j+8
        at=at+8
    hwithin(o,HF_PAYLOAD_COPY,HF_PAYLOAD,32)
    hput(o,HF_RETURN,HMC_MAX)
    hput(o,HF_RETURNED,0)
    hput(o,HF_PENDING,1)
    hput(o,HF_PHASE,resume)
    return HF_CALL

def hf_complete(o:mutbuf,w:mutbuf,resume:u64) -> bool:
    if hget(o,HF_PENDING)!=2 or hget(o,HF_RETURNED)!=1 or hget(o,HF_RETURN)!=0 or hget(o,HF_RESUME)!=resume or hf_call_unchanged(o,w)==False:
        hfail(o,35006)
        return False
    if hget(o,HF_KIND)!=3:
        hwithin(o,HF_REPLY_CAPTURE,hget(o,HF_OUTPUT),128)
    hput(o,HF_CALL_COMPLETED,hget(o,HF_CALL_SEQUENCE))
    hput(o,HF_PENDING,0)
    return True

def hf_value(o:mutbuf,phase:u64,magic:u64,op:u64,a:u64,b:u64,arg0:u64,tail:u64,n:u64) -> u32:
    result=hv_issue(o,magic,op,a,b,0,arg0,0,tail,n,phase)
    if hget(o,HV_PENDING)==1:
        hput(o,HF_PHASE,phase)
    return result

def hf_owned(o:mutbuf,phase:u64,slot:u64) -> bool:
    return hv_complete(o,phase) and hget(o,HV_STATUS)==0 and hv_take_owned(o,slot)

def hf_finish(o:mutbuf,w:mutbuf) -> u32:
    if hf_source(o,w)==False or hget(o,HF_PENDING)!=0 or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0:
        return hfail(o,35090)
    if hget(o,HF_PAYLOAD)!=0 or hget(o,HF_XACTIVE)!=0 or hget(o,HF_VACTIVE)!=0 or hget(o,HMC_OBJECT_FINISHED)!=0:
        return hfail(o,35091)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
            return hfail(o,35092)
        i=i+32
    result=hget(o,HF_RESULT_ID)
    if hp_slot(o,result)==0 or hget(o,HF_OUTCOME)>1:
        return hfail(o,35093)
    hput(o,HMC_RESULT,0)
    hput(o,HMC_RESULT_N,0)
    if hget(o,HF_OUTCOME)==0:
        at=hget(o,HF_WIRE)
        end=hw_u64(o,at,result,hget(o,HMC_PROFILE))
        if end==0:
            return hfail(o,35094)
        hput(o,HMC_RESULT,at)
        hput(o,HMC_RESULT_N,end-at)
    hput(o,HMC_VALUE,result)
    hput(o,HMC_OBJECT_OUTCOME,hget(o,HF_OUTCOME))
    hput(o,HMC_OBJECT_CLASSIFICATION,0)
    hput(o,HMC_OBJECT_FINISHED,hget(o,HMC_SEQUENCE))
    hput(o,HF_PHASE,0)
    return 0

def hf_start(o:mutbuf,w:mutbuf) -> u32:
    if hv_outer(o)==False or hf_front(w)==False or hget(o,HMC_PRIMITIVE)!=HP_VERIFY or hget(o,HF_PENDING)!=0 or hget(o,HV_PENDING)!=0:
        return hfail(o,35100)
    slot=hp_slot(o,hget(o,HMC_ISSUED+8))
    if slot==0 or hget(o,HF_PAYLOAD)!=0 or hget(o,HF_XACTIVE)!=0 or hget(o,HF_VACTIVE)!=0:
        return hfail(o,35101)
    if hget(o,HF_OUTPUT)==0:
        at=halloc(o,524288)
        if at==0:
            return HMC_RESIZE
        hput(o,HF_OUTPUT,at)
        hput(o,HF_OUTPUT_N,524288)
    at=halloc(o,36)
    if at==0:
        return HMC_RESIZE
    hput(o,HF_WIRE,at)
    hput(o,HF_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,HF_IDENTIFIER,hget(o,HMC_ISSUED+8))
    hput(o,HF_RESULT_ID,HMC_MAX)
    hput(o,HF_OUTCOME,0)
    hput(o,HF_PAYLOAD_PTR,0)
    hput(o,HF_BYTES,0)
    hzero(o,HF_CAPTURED_BYTES,88)
    hput(o,HF_ERROR,0)
    hput(o,HF_DETAIL,0)
    hwithin(o,HF_OUTER_COPY,HMC_ISSUED,128)
    hwithin(o,HF_POOL_COPY,slot,32)
    i=0
    while i<64:
        store(o,HF_FRONT_COPY+i,byte(w,i))
        i=i+1
    hput(o,HF_FRONT_EXTRA,hget(w,16424))
    hput(o,HF_FRONT_EXTRA+8,hget(w,16432))
    hput(o,HF_FRONT_EXTRA+16,hget(w,16440))
    hput(o,HF_VACTIVE,1)
    return hf_again(o,35101)

def hf_verify_result(o:mutbuf,w:mutbuf) -> u32:
    if hf_complete(o,w,35102)==False:
        return HMC_BAD
    at=HF_REPLY_CAPTURE
    if hget(o,at)!=HF_VERIFY_REPLY or hget(o,at+88)!=1 or hget(o,at+80)!=0 or hget(o,at+96)!=0:
        return hfail(o,35102)
    if hget(o,at+24)==0 or hget(o,HF_PAYLOAD)!=0:
        return hfail(o,35103)
    hwithin(o,HF_PAYLOAD,at+24,24)
    hput(o,HF_PAYLOAD_N,hget(o,at+48))
    hput(o,HF_FORMAT,hget(o,at+16))
    if hget(o,at+8)!=0:
        if hget(o,HF_FORMAT)<1 or hget(o,HF_FORMAT)>2:
            return hfail(o,35104)
        hput(o,HF_XACTIVE,1)
        return hf_again(o,35200)
    if hget(o,HF_FORMAT)!=0 or hget(o,HF_PAYLOAD_N)<64 or hget(o,HF_PAYLOAD_N)>16777280:
        return hfail(o,35105)
    return hf_again(o,35110)

def hf_header(o:mutbuf) -> bool:
    at=hget(o,HF_BYTES)
    if hget(o,at)!=HF_NORMAL or hget(o,at+8)!=0 or hget(o,at+16)!=0 or hget(o,at+24)>4 or hget(o,at+48)!=0 or hget(o,at+56)!=0:
        return False
    on=hget(o,at+32)
    cn=hget(o,at+40)
    if on==0 or cn==0 or on>8388608 or cn>8388608 or on>hget(o,HF_PAYLOAD_N)-64 or cn!=hget(o,HF_PAYLOAD_N)-64-on:
        return False
    hput(o,HF_PROFILE,hget(o,at+24))
    hput(o,HF_ORIGINAL_N,on)
    hput(o,HF_CORE_N,cn)
    hput(o,HF_CAPTURED_BYTES,at)
    n=hget(o,HF_PAYLOAD_N)
    hput(o,HF_BYTES_SHADOW,at+n)
    hput(o,HF_NORMAL_N,n)
    hwithin(o,at+n,at,n)
    hwithin(o,HF_NORMAL_HEADER,at,64)
    return True

def hf_cleanup(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==35300:
        if hget(o,HF_PAYLOAD)!=0:
            return hf_issue(o,w,2,35301,HF_PAYLOAD_REQUEST,3,0,HF_PAYLOAD)
        return hf_again(o,35302)
    if phase==35301:
        if hf_complete(o,w,35301)==False:
            return HMC_BAD
        if hget(o,HF_REPLY_CAPTURE)!=HF_PAYLOAD_REPLY or hget(o,HF_REPLY_CAPTURE+8)!=0:
            return hfail(o,35301)
        hzero(o,HF_PAYLOAD,32)
        hput(o,HF_PAYLOAD_PTR,0)
        return hf_again(o,35302)
    if phase==35302:
        if hget(o,HF_XACTIVE)!=0:
            return hf_issue(o,w,1,35303,HF_ERROR_REQUEST,1,0,0)
        return hf_again(o,35304)
    if phase==35303:
        if hf_complete(o,w,35303)==False:
            return HMC_BAD
        at=HF_REPLY_CAPTURE
        if hget(o,at)!=HF_ERROR_REPLY or hget(o,at+8)!=0 or hget(o,at+88)!=1 or hget(o,at+96)!=0 or hget(o,at+24)!=0 or hget(o,at+104)!=0 or hget(o,at+80)!=0:
            return hfail(o,35303)
        hput(o,HF_XACTIVE,0)
        return hf_again(o,35304)
    if phase==35304:
        if hget(o,HF_VACTIVE)!=0:
            return hf_issue(o,w,1,35305,HF_VERIFY_REQUEST,1,0,0)
        return hf_again(o,35306)
    if phase==35305:
        if hf_complete(o,w,35305)==False:
            return HMC_BAD
        at=HF_REPLY_CAPTURE
        if hget(o,at)!=HF_VERIFY_REPLY or hget(o,at+8)!=0 or hget(o,at+88)!=1 or hget(o,at+24)!=0 or hget(o,at+80)!=0 or hget(o,at+96)!=0:
            return hfail(o,35305)
        hput(o,HF_VACTIVE,0)
        return hf_again(o,35306)
    if phase==35306:
        i=hget(o,HF_DROP_INDEX)
        while i<HMC_TEMP_END:
            if hget(o,i+24)==1:
                hput(o,HF_DROP_INDEX,i)
                return hf_value(o,35307,HV_Q5,78,i,0,0,0,0)
            if hget(o,i+24)!=0 or hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0:
                return hfail(o,35306)
            i=i+32
        return hf_again(o,35990)
    if phase==35307:
        if hv_complete(o,35307)==False or hget(o,HV_KNOWN)!=1 or hget(o,HV_CONSUMED)!=1:
            return hfail(o,35307)
        i=hget(o,HF_DROP_INDEX)
        hzero(o,i,32)
        hput(o,HF_DROP_INDEX,i+32)
        return hf_again(o,35306)
    return hfail(o,35399)

def hf_step(o:mutbuf,w:mutbuf) -> u32:
    phase=hget(o,HF_PHASE)
    if phase==0:
        return hf_start(o,w)
    if hf_source(o,w)==False:
        return hfail(o,35190)
    if phase==35101:
        return hf_issue(o,w,1,35102,HF_VERIFY_REQUEST,0,0,hp_slot(o,hget(o,HF_IDENTIFIER)))
    if phase==35102:
        return hf_verify_result(o,w)
    if phase==35110:
        return hf_issue(o,w,2,35111,HF_PAYLOAD_REQUEST,6,0,HF_PAYLOAD)
    if phase==35111:
        if hf_complete(o,w,35111)==False:
            return HMC_BAD
        at=HF_REPLY_CAPTURE
        if hget(o,at)!=HF_PAYLOAD_REPLY or hget(o,at+8)!=0 or hget(o,at+40)!=hget(o,HF_PAYLOAD_N) or hget(o,at+64)==0:
            return hfail(o,35111)
        hput(o,HF_PAYLOAD_PTR,hget(o,at+64))
        return hf_again(o,35112)
    if phase==35112:
        at=halloc(o,hget(o,HF_PAYLOAD_N)*2)
        if at==0:
            return HMC_RESIZE
        hput(o,HF_BYTES,at)
        return hf_issue(o,w,3,35113,0,0,0,0)
    if phase==35113:
        if hf_complete(o,w,35113)==False:
            return HMC_BAD
        if hf_header(o)==False:
            return hfail(o,35113)
        return hf_again(o,35120)
    if phase==35120:
        return hf_value(o,35121,HV_Q6,2,0,0,7,hget(o,HF_BYTES)+64+hget(o,HF_ORIGINAL_N),hget(o,HF_CORE_N))
    if phase==35121:
        if hf_owned(o,35121,HMC_TEMP)==False:
            return hfail(o,35121)
        if hget(o,HF_PROFILE)==0:
            return hf_again(o,35124)
        return hf_again(o,35122)
    if phase==35122:
        return hf_value(o,35123,HV_Q6,2,0,0,7,hget(o,HF_BYTES)+64,hget(o,HF_ORIGINAL_N))
    if phase==35123:
        if hf_owned(o,35123,HMC_TEMP+32)==False:
            return hfail(o,35123)
        return hf_again(o,35124)
    if phase==35124:
        b=0
        if hget(o,HF_PROFILE)!=0:
            b=HMC_TEMP+32
        return hf_value(o,35125,HV_Q5,67,HMC_TEMP,b,0,0,0)
    if phase==35125:
        if hf_owned(o,35125,HMC_TEMP+64)==False:
            return hfail(o,35125)
        return hf_again(o,35126)
    if phase==35126:
        identifier=hp_adopt(o,HMC_TEMP+64)
        if identifier==HMC_MAX:
            return HMC_RESIZE
        hput(o,HF_RESULT_ID,identifier)
        hput(o,HF_DROP_INDEX,HMC_TEMP)
        return hf_again(o,35300)
    if phase==35200:
        return hf_issue(o,w,1,35201,HF_ERROR_REQUEST,0,hget(o,HF_FORMAT),HF_PAYLOAD)
    if phase==35201:
        if hf_complete(o,w,35201)==False:
            return HMC_BAD
        at=HF_REPLY_CAPTURE
        if hget(o,at)!=HF_ERROR_REPLY or hget(o,at+8)!=0 or hget(o,at+16)!=2 or hget(o,at+88)!=1 or hget(o,at+96)!=1 or hget(o,at+80)!=0 or hget(o,at+104)!=0 or hget(o,at+24)==0:
            return hfail(o,35201)
        if hget(o,HMC_TEMP+64)!=0 or hget(o,HMC_TEMP+88)!=0:
            return hfail(o,35202)
        hwithin(o,HMC_TEMP+64,at+24,24)
        hput(o,HMC_TEMP+88,1)
        hput(o,HF_OUTCOME,1)
        return hf_again(o,35126)
    if phase>=35300 and phase<35400:
        return hf_cleanup(o,w,phase)
    if phase==35990:
        return hf_finish(o,w)
    return hfail(o,35999)
'''


def bind(source,common,protocol,pool,wire):
    tree=ast.parse(source+'\n'+SOURCE+'\n'+pool.SOURCE+'\n'+wire.SOURCE)
    class Constants(ast.NodeTransformer):
        def visit_Name(self,node):
            if isinstance(node.ctx,ast.Load)and node.id in C:
                return ast.copy_location(ast.Constant(C[node.id]),node)
            return node
    return protocol.bind(ast.unparse(ast.fix_missing_locations(Constants().visit(tree))),common)
