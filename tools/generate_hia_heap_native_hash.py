"""Native canonical freeze and digest for the retained heap query graph.

The actual graph leaf owns the supplied Value. This leaf adopts it once,
uses only the installed frontend's fixed freezer/payload capabilities, and
hashes the exact retained canonical bytes with the fixed HIA SHA role.
The caller supplies neither an entry address nor a frozen representation.
"""
import ast

C = dict(
 HR_CALL=72, HR_EXCEPTION=77, HR_UNICODE=80, HR_PHASE=11264, HR_SEQUENCE=11272, HR_IDENTIFIER=11280,
 HR_WIRE=11288, HR_WIRE_N=11296, HR_OUTPUT=11304, HR_CONTEXT=11312,
 HR_PAYLOAD=11320, HR_PAYLOAD_N=11344, HR_PAYLOAD_PTR=11352,
 HR_BYTES=11360, HR_BYTES_SHADOW=11368, HR_SHA_WORK=11376,
 HR_SHA_INPUT=11384, HR_SHA_INPUT_N=11392, HR_SHA_CURSOR=11400,
 HR_PENDING=11408, HR_KIND=11416, HR_RESUME=11424,
 HR_RETURN=11432, HR_RETURNED=11440, HR_CALL_SEQUENCE=11448,
 HR_CALL_COMPLETED=11456, HR_COPY_N=11464, HR_CALL_IN=11472,
 HR_CALL_IN_N=11480, HR_CALL_OUT=11488, HR_CALL_OUT_N=11496,
 HR_CALL_WORK=11504, HR_CALL_WORK_N=11512, HR_INPUT_COPY=11520,
 HR_SOURCE_COPY=11536, HR_OUTER_COPY=11568, HR_FRONT_COPY=11696,
 HR_VERIFY_COPY=11760, HR_REQUEST=12032, HR_REQUEST_COPY=12160,
 HR_CALL_COPY=12288, HR_PAYLOAD_COPY=12416, HR_REPLY=12448,
 HR_DIGEST=12576, HR_FREEZE_ACTIVE=12608, HR_SHA_STATE_COPY=12616,
 HR_SHA_STARTED=12624, HR_BYTES_READY=12632, HR_SHA_CHUNK=12640,
 HR_DIGEST_COPY=12648,
 HR_RESULT_CAPTURE=12656, HR_READ_CAPTURE=12664,
 HR_MAGIC=int.from_bytes(b'HIABFZQ2','little'),
 HR_REPLY_MAGIC=int.from_bytes(b'HIABFZR2','little'),
 HR_CONTEXT_MAGIC=int.from_bytes(b'HIABFZC2','little'),
 HR_FRONT_MAGIC=int.from_bytes(b'HIARTFC1','little'),
 HR_VERIFY_MAGIC=int.from_bytes(b'HIARTVC1','little'),
 HR_PAYLOAD_REQUEST=int.from_bytes(b'HIABPY01','little'),
 HR_PAYLOAD_REPLY=int.from_bytes(b'HIABPYR1','little'),
)

SOURCE = r'''
def hr_again(o:mutbuf,phase:u64) -> u32:
    hput(o,HR_PHASE,phase)
    return HMC_CONTINUE

def hr_front(w:mutbuf) -> bool:
    if length(w)!=1048576 or hget(w,0)!=HR_FRONT_MAGIC:
        return False
    if hget(w,8)==0 or hget(w,16)==0 or hget(w,24)==0 or hget(w,32)==0 or hget(w,40)==0 or hget(w,48)!=256:
        return False
    if hget(w,128)!=1 or hget(w,248)!=1 or hget(w,16384)!=HR_VERIFY_MAGIC:
        return False
    if hget(w,16392)!=hget(w,32) or hget(w,16400)!=hget(w,40) or hget(w,16408)!=256:
        return False
    if hget(w,16424)==0 or hget(w,16432)==0 or hget(w,16440)!=256:
        return False
    if hget(w,16472)!=0 and hget(w,16472)<640:
        return False
    if hget(w,16472)>2147483647 or hget(w,16528)!=hget(w,8):
        return False
    return hget(w,16480)!=0 and hget(w,16488)!=0 and hget(w,16496)!=0 and hget(w,16512)!=0

def hr_source(o:mutbuf,w:mutbuf) -> bool:
    if hv_outer(o)==False or hr_front(w)==False or hget(o,HMC_PRIMITIVE)!=HP_HASH:
        return False
    if hget(o,HR_SEQUENCE)!=hget(o,HMC_SEQUENCE) or hg_inputs_unchanged(o)==False:
        return False
    if hr_layout(o)==False:
        return False
    at=hp_slot(o,hget(o,HR_IDENTIFIER))
    if at==0:
        return False
    i=0
    while i<32:
        if byte(o,at+i)!=byte(o,HR_SOURCE_COPY+i):
            return False
        i=i+1
    i=0
    while i<128:
        if byte(o,HMC_ISSUED+i)!=byte(o,HR_OUTER_COPY+i):
            return False
        i=i+1
    i=0
    while i<64:
        if byte(w,i)!=byte(o,HR_FRONT_COPY+i):
            return False
        i=i+1
    i=0
    while i<256:
        if byte(w,16384+i)!=byte(o,HR_VERIFY_COPY+i):
            return False
        i=i+1
    if hget(o,HR_BYTES_READY)!=0 and hr_bytes_unchanged(o)==False:
        return False
    if hget(o,HR_COPY_N)!=0:
        held=hget(o,HR_RESULT_CAPTURE)
        if hget(o,held)!=HR_REPLY_MAGIC or hget(o,held+8)!=0 or hget(o,held+16)==0:
            return False
        if hget(o,HR_COPY_N)!=hget(o,held+40) or hget(o,HR_PAYLOAD_N)!=hget(o,held+40):
            return False
        if hget(o,HR_PAYLOAD)!=0:
            i=0
            while i<24:
                if byte(o,HR_PAYLOAD+i)!=byte(o,held+16+i):
                    return False
                i=i+1
    if hr_payload_read_unchanged(o)==False or hr_error_unchanged(o)==False:
        return False
    return True

def hr_error_unchanged(o:mutbuf) -> bool:
    at=hget(o,HR_OUTPUT)+17044594
    if hget(o,at)==0:
        return True
    if hget(o,at)!=HR_REPLY_MAGIC or hget(o,at+8)!=1 or hget(o,at+48)>896:
        return False
    if hget(o,at+64)<1 or hget(o,at+64)>5:
        return False
    if hget(o,at+64)==5:
        if hget(o,at+80)>=hget(o,at+88) or hget(o,at+88)>hget(o,at+72) or hget(o,at+96)<55296 or hget(o,at+96)>57343:
            return False
    i=16
    while i<=40:
        if hget(o,at+i)!=0:
            return False
        i=i+8
    if hget(o,at+56)!=0 or hget(o,at+104)!=0 or hget(o,at+112)!=0:
        return False
    i=0
    while i<1024:
        if byte(o,at+i)!=byte(o,at+1024+i):
            return False
        i=i+1
    i=0
    while i<128:
        if byte(o,at+i)!=byte(o,hget(o,HR_RESULT_CAPTURE)+i):
            return False
        i=i+1
    return hget(o,HR_COPY_N)==0 and hget(o,HR_BYTES_READY)==0

def hr_payload_read_unchanged(o:mutbuf) -> bool:
    at=hget(o,HR_READ_CAPTURE)
    if hget(o,at)==0:
        return hget(o,HR_PAYLOAD_PTR)==0
    if hget(o,at)!=HR_PAYLOAD_REQUEST or hget(o,at+8)!=6:
        return False
    reply=at+128
    if hget(o,reply)!=HR_PAYLOAD_REPLY or hget(o,reply+8)!=0 or hget(o,reply+64)==0:
        return False
    if hget(o,HR_PAYLOAD_PTR)!=hget(o,reply+64) or hget(o,HR_PAYLOAD_N)!=hget(o,reply+40):
        return False
    frozen=hget(o,HR_RESULT_CAPTURE)
    if hget(o,HR_PAYLOAD_N)!=hget(o,frozen+40):
        return False
    i=0
    while i<24:
        if byte(o,at+24+i)!=byte(o,frozen+16+i):
            return False
        i=i+1
    i=0
    while i<256:
        if byte(o,at+i)!=byte(o,at+256+i):
            return False
        i=i+1
    return True

def hr_layout(o:mutbuf) -> bool:
    at=hget(o,HR_OUTPUT)
    if at<HMC_DATA or hspan(o,at,17046642)==False:
        return False
    if hget(o,HR_CONTEXT)!=at+262144 or hget(o,HR_SHA_WORK)!=at+264192 or hget(o,HR_SHA_STATE_COPY)!=at+265376:
        return False
    return hget(o,HR_DIGEST_COPY)==at+266560 and hget(o,HR_SHA_INPUT)==at+266592 and hget(o,HR_WIRE)==at+17043810 and hget(o,HR_RESULT_CAPTURE)==at+17043954 and hget(o,HR_READ_CAPTURE)==at+17044082

def hr_bytes_unchanged(o:mutbuf) -> bool:
    at=hget(o,HR_BYTES)
    n=hget(o,HR_PAYLOAD_N)
    held=hget(o,HR_BYTES_SHADOW)
    if at<HMC_DATA or n==0 or held!=at+n or hspan(o,at,n)==False or hspan(o,held,n)==False:
        return False
    i=0
    while i<n:
        if byte(o,at+i)!=byte(o,held+i):
            return False
        i=i+1
    return True

def hr_context_unchanged(o:mutbuf,w:mutbuf) -> bool:
    at=hget(o,HR_CONTEXT)
    if at<HMC_DATA or hspan(o,at,2048)==False or hget(o,at)!=HR_CONTEXT_MAGIC:
        return False
    if hget(o,at+8)!=hget(w,16392) or hget(o,at+16)!=hget(w,16400) or hget(o,at+24)!=256:
        return False
    if hget(o,at+32)!=hget(w,16480) or hget(o,at+40)!=hget(w,16488) or hget(o,at+48)!=hget(w,16496):
        return False
    if hget(o,at+56)!=hget(w,16424) or hget(o,at+64)!=hget(w,16432) or hget(o,at+72)!=256 or hget(o,at+80)!=hget(w,16472):
        return False
    return hget(o,at+88)==hget(w,8) and hget(o,at+120)==0

def hr_call_unchanged(o:mutbuf,w:mutbuf) -> bool:
    if hr_source(o,w)==False or hr_context_unchanged(o,w)==False:
        return False
    seq=hget(o,HR_CALL_SEQUENCE)
    if seq==0 or seq-1!=hget(o,HR_CALL_COMPLETED):
        return False
    i=0
    while i<128:
        if byte(o,HR_REQUEST+i)!=byte(o,HR_REQUEST_COPY+i):
            return False
        i=i+1
    at=HR_KIND
    n=0
    while at<=HR_INPUT_COPY:
        if at!=HR_RETURN and at!=HR_RETURNED:
            if hget(o,at)!=hget(o,HR_CALL_COPY+n):
                return False
            n=n+8
        at=at+8
    i=0
    while i<32:
        if byte(o,HR_PAYLOAD+i)!=byte(o,HR_PAYLOAD_COPY+i):
            return False
        i=i+1
    kind=hget(o,HR_KIND)
    if kind==1:
        return hget(o,HR_CALL_IN)==HR_REQUEST and hget(o,HR_CALL_IN_N)==128 and hget(o,HR_CALL_OUT)==hget(o,HR_OUTPUT) and hget(o,HR_CALL_OUT_N)==262144 and hget(o,HR_CALL_WORK)==hget(o,HR_CONTEXT) and hget(o,HR_CALL_WORK_N)==2048
    if kind==2:
        return hget(o,HR_CALL_IN)==HR_REQUEST and hget(o,HR_CALL_IN_N)==128 and hget(o,HR_CALL_OUT)==hget(o,HR_OUTPUT) and hget(o,HR_CALL_OUT_N)==262144 and hget(o,HR_CALL_WORK)==0 and hget(o,HR_CALL_WORK_N)==256
    if kind==3:
        ptr=hget(o,HR_PAYLOAD_PTR)
        size=hget(o,HR_PAYLOAD_N)
        return hget(o,HR_PAYLOAD)!=0 and ptr!=0 and size!=0 and ptr<=HMC_MAX-size and hget(o,HR_CALL_IN)==ptr and hget(o,HR_CALL_IN_N)==size and hget(o,HR_CALL_OUT)==hget(o,HR_BYTES) and hget(o,HR_CALL_OUT_N)==size and hget(o,HR_CALL_WORK)==0 and hget(o,HR_CALL_WORK_N)==0 and hspan(o,hget(o,HR_BYTES),size)
    if kind==4:
        at=hget(o,HR_CALL_IN)
        n=hget(o,HR_CALL_IN_N)
        held=hget(o,HR_INPUT_COPY)
        if at!=hget(o,HR_SHA_INPUT) or at<HMC_DATA or n==0 or n>8388609 or held!=at+8388609 or hspan(o,at,n)==False or hspan(o,held,n)==False:
            return False
        i=0
        while i<n:
            if byte(o,at+i)!=byte(o,held+i):
                return False
            i=i+1
        return hget(o,HR_CALL_OUT)==HR_DIGEST and hget(o,HR_CALL_OUT_N)==32 and hget(o,HR_CALL_WORK)==hget(o,HR_SHA_WORK) and hget(o,HR_CALL_WORK_N)==1184
    return False

def hr_enter(o:mutbuf,w:mutbuf) -> bool:
    if hget(o,HR_PENDING)!=1 or hget(o,HR_RETURNED)!=0 or hget(o,HR_RETURN)!=HMC_MAX or hr_call_unchanged(o,w)==False:
        return False
    if hget(o,HR_KIND)==4 and hget(o,HR_SHA_STARTED)!=0:
        at=hget(o,HR_SHA_WORK)
        held=hget(o,HR_SHA_STATE_COPY)
        if at<HMC_DATA or held!=at+1184 or hspan(o,at,2368)==False:
            return False
        i=0
        while i<1184:
            if byte(o,at+i)!=byte(o,held+i):
                return False
            i=i+1
    hput(o,HR_PENDING,2)
    return True

def hr_issue(o:mutbuf,w:mutbuf,kind:u64,resume:u64,op:u64) -> u32:
    if hr_source(o,w)==False or hr_context_unchanged(o,w)==False or hget(o,HR_PENDING)!=0 or hget(o,HV_PENDING)!=0:
        return hfail(o,38001)
    seq=hget(o,HR_CALL_SEQUENCE)
    if seq!=hget(o,HR_CALL_COMPLETED) or seq==HMC_MAX or kind==0 or kind>4:
        return hfail(o,38002)
    hzero(o,HR_REQUEST,128)
    hput(o,HR_CALL_IN,HR_REQUEST)
    hput(o,HR_CALL_IN_N,128)
    hput(o,HR_CALL_OUT,hget(o,HR_OUTPUT))
    hput(o,HR_CALL_OUT_N,262144)
    hput(o,HR_CALL_WORK,0)
    hput(o,HR_CALL_WORK_N,0)
    hput(o,HR_INPUT_COPY,0)
    if kind==1:
        if op>1:
            return hfail(o,38003)
        hput(o,HR_REQUEST,HR_MAGIC)
        hput(o,HR_REQUEST+8,op)
        if op==0:
            hwithin(o,HR_REQUEST+24,hp_slot(o,hget(o,HR_IDENTIFIER)),24)
        hput(o,HR_CALL_WORK,hget(o,HR_CONTEXT))
        hput(o,HR_CALL_WORK_N,2048)
    elif kind==2:
        if op!=3 and op!=6:
            return hfail(o,38004)
        hput(o,HR_REQUEST,HR_PAYLOAD_REQUEST)
        hput(o,HR_REQUEST+8,op)
        hwithin(o,HR_REQUEST+24,HR_PAYLOAD,24)
        hput(o,HR_CALL_WORK_N,256)
    elif kind==3:
        if op!=0:
            return hfail(o,38005)
        hput(o,HR_CALL_IN,hget(o,HR_PAYLOAD_PTR))
        hput(o,HR_CALL_IN_N,hget(o,HR_PAYLOAD_N))
        hput(o,HR_CALL_OUT,hget(o,HR_BYTES))
        hput(o,HR_CALL_OUT_N,hget(o,HR_PAYLOAD_N))
    else:
        if op>2:
            return hfail(o,38006)
        at=hget(o,HR_SHA_INPUT)
        n=1
        store(o,at,op)
        if op==1:
            cursor=hget(o,HR_SHA_CURSOR)
            total=hget(o,HR_PAYLOAD_N)
            if cursor>=total:
                return hfail(o,38007)
            chunk=total-cursor
            if chunk>8388608:
                chunk=8388608
            hwithin(o,at+1,hget(o,HR_BYTES)+cursor,chunk)
            hput(o,HR_SHA_CHUNK,chunk)
            n=n+chunk
        hwithin(o,at+8388609,at,n)
        hput(o,HR_CALL_IN,at)
        hput(o,HR_CALL_IN_N,n)
        hput(o,HR_INPUT_COPY,at+8388609)
        hput(o,HR_CALL_OUT,HR_DIGEST)
        hput(o,HR_CALL_OUT_N,32)
        hput(o,HR_CALL_WORK,hget(o,HR_SHA_WORK))
        hput(o,HR_CALL_WORK_N,1184)
    hwithin(o,HR_REQUEST_COPY,HR_REQUEST,128)
    hput(o,HR_KIND,kind)
    hput(o,HR_RESUME,resume)
    hput(o,HR_CALL_SEQUENCE,seq+1)
    at=HR_KIND
    n=0
    while at<=HR_INPUT_COPY:
        if at!=HR_RETURN and at!=HR_RETURNED:
            hput(o,HR_CALL_COPY+n,hget(o,at))
            n=n+8
        at=at+8
    hwithin(o,HR_PAYLOAD_COPY,HR_PAYLOAD,32)
    hput(o,HR_RETURN,HMC_MAX)
    hput(o,HR_RETURNED,0)
    hput(o,HR_PENDING,1)
    return hr_again(o,resume)

def hr_complete(o:mutbuf,w:mutbuf,resume:u64) -> bool:
    expected=0
    if hget(o,HR_KIND)==4 and byte(o,hget(o,HR_CALL_IN))==2:
        expected=32
    if hget(o,HR_PENDING)!=2 or hget(o,HR_RETURNED)!=1 or hget(o,HR_RETURN)!=expected or hget(o,HR_RESUME)!=resume or hr_call_unchanged(o,w)==False:
        hfail(o,38008)
        return False
    kind=hget(o,HR_KIND)
    if kind==1 or kind==2:
        hwithin(o,HR_REPLY,hget(o,HR_OUTPUT),128)
    elif kind==4:
        hwithin(o,hget(o,HR_SHA_STATE_COPY),hget(o,HR_SHA_WORK),1184)
        hput(o,HR_SHA_STARTED,1)
        if expected==32:
            hwithin(o,hget(o,HR_DIGEST_COPY),HR_DIGEST,32)
    hput(o,HR_CALL_COMPLETED,hget(o,HR_CALL_SEQUENCE))
    hput(o,HR_PENDING,0)
    return True

def hr_start(o:mutbuf,w:mutbuf) -> u32:
    if hv_outer(o)==False or hr_front(w)==False or hget(o,HMC_PRIMITIVE)!=HP_HASH or hget(o,HMC_OBJECT_FINISHED)!=0:
        return hfail(o,38100)
    if hget(o,HMC_PROFILE)!=HMC_HEAP and hget(o,HMC_PROFILE)!=HMC_STATIC:
        return hfail(o,38101)
    if hget(o,HMC_ISSUED+8)!=0 or hget(o,HMC_ISSUED+16)!=0 or hget(o,HMC_ISSUED+24)!=0 or hget(o,HMC_ISSUED+32)!=0:
        return hfail(o,38102)
    if hget(o,HR_SEQUENCE)==hget(o,HMC_SEQUENCE) or hget(o,HR_PENDING)!=0 or hget(o,HR_PAYLOAD)!=0 or hget(o,HR_FREEZE_ACTIVE)!=0:
        return hfail(o,38103)
    if hget(o,HG_READY)!=hget(o,HMC_SEQUENCE) or hget(o,HG_PHASE)!=33900 or hg_inputs_unchanged(o)==False or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0:
        return hfail(o,38104)
    i=HMC_TEMP+32
    while i<HMC_TEMP_END:
        if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
            return hfail(o,38105)
        i=i+32
    if hget(o,HR_OUTPUT)==0:
        at=halloc(o,262144+2048+2400+16777218+144+128+512+2048)
        if at==0:
            return HMC_RESIZE
        hput(o,HR_OUTPUT,at)
        hput(o,HR_CONTEXT,at+262144)
        hput(o,HR_SHA_WORK,at+264192)
        hput(o,HR_SHA_STATE_COPY,at+265376)
        hput(o,HR_DIGEST_COPY,at+266560)
        hput(o,HR_SHA_INPUT,at+266592)
        hput(o,HR_WIRE,at+17043810)
        hput(o,HR_RESULT_CAPTURE,at+17043954)
        hput(o,HR_READ_CAPTURE,at+17044082)
    if hr_layout(o)==False:
        return hfail(o,38106)
    identifier=hp_adopt(o,HMC_TEMP)
    if identifier==HMC_MAX:
        return HMC_RESIZE
    hput(o,HR_IDENTIFIER,identifier)
    hput(o,HR_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,HR_BYTES_READY,0)
    hput(o,HR_COPY_N,0)
    hput(o,HR_SHA_STARTED,0)
    hput(o,HR_SHA_CURSOR,0)
    hput(o,HR_PAYLOAD_N,0)
    hput(o,HR_PAYLOAD_PTR,0)
    hzero(o,hget(o,HR_READ_CAPTURE),512)
    hzero(o,hget(o,HR_OUTPUT)+17044594,2048)
    hput(o,HR_BYTES,0)
    hput(o,HR_BYTES_SHADOW,0)
    hwithin(o,HR_SOURCE_COPY,hp_slot(o,identifier),32)
    hwithin(o,HR_OUTER_COPY,HMC_ISSUED,128)
    i=0
    while i<64:
        store(o,HR_FRONT_COPY+i,byte(w,i))
        i=i+1
    i=0
    while i<256:
        store(o,HR_VERIFY_COPY+i,byte(w,16384+i))
        i=i+1
    at=hget(o,HR_CONTEXT)
    hzero(o,at,2048)
    hput(o,at,HR_CONTEXT_MAGIC)
    hput(o,at+8,hget(w,16392))
    hput(o,at+16,hget(w,16400))
    hput(o,at+24,256)
    hput(o,at+32,hget(w,16480))
    hput(o,at+40,hget(w,16488))
    hput(o,at+48,hget(w,16496))
    hput(o,at+56,hget(w,16424))
    hput(o,at+64,hget(w,16432))
    hput(o,at+72,256)
    hput(o,at+80,hget(w,16472))
    hput(o,at+88,hget(w,8))
    hput(o,HR_FREEZE_ACTIVE,1)
    return hr_again(o,38110)

def hr_finish(o:mutbuf,w:mutbuf) -> u32:
    if hr_source(o,w)==False or hr_context_unchanged(o,w)==False or hget(o,HR_PAYLOAD)!=0 or hget(o,HR_FREEZE_ACTIVE)!=0 or hget(o,HR_PENDING)!=0:
        return hfail(o,38990)
    context=hget(o,HR_CONTEXT)
    if hget(o,context+96)!=0 or hget(o,context+104)!=0 or hget(o,context+112)!=0 or hget(o,HR_SHA_CURSOR)!=hget(o,HR_PAYLOAD_N):
        return hfail(o,38991)
    i=0
    while i<1184:
        if byte(o,hget(o,HR_SHA_WORK)+i)!=byte(o,hget(o,HR_SHA_STATE_COPY)+i):
            return hfail(o,38993)
        i=i+1
    i=0
    while i<32:
        if byte(o,HR_DIGEST+i)!=byte(o,hget(o,HR_DIGEST_COPY)+i):
            return hfail(o,38994)
        i=i+1
    at=hget(o,HR_WIRE)
    hput(o,at,5)
    hput(o,at+16,2)
    end=hw_u64(o,at+24,hget(o,HR_IDENTIFIER),hget(o,HMC_PROFILE))
    if end==0:
        return hfail(o,38992)
    hput(o,end,4)
    hput(o,end+8,64)
    i=0
    while i<32:
        value=byte(o,HR_DIGEST+i)
        hi=value>>4
        lo=value&15
        if hi>=10:
            hi=hi+39
        if lo>=10:
            lo=lo+39
        store(o,end+16+i*2,48+hi)
        store(o,end+17+i*2,48+lo)
        i=i+1
    n=end+80-at
    hput(o,at+8,n-16)
    hput(o,HMC_RESULT,at)
    hput(o,HMC_RESULT_N,n)
    hput(o,HMC_VALUE,hget(o,HR_IDENTIFIER))
    hput(o,HMC_OBJECT_OUTCOME,0)
    hput(o,HMC_OBJECT_CLASSIFICATION,0)
    hput(o,HMC_OBJECT_FINISHED,hget(o,HMC_SEQUENCE))
    hput(o,HR_PHASE,0)
    return 0

def hr_step(o:mutbuf,w:mutbuf) -> u32:
    if hget(o,HR_PHASE)==0:
        return hr_start(o,w)
    if hr_source(o,w)==False or hget(o,HMC_OBJECT_FINISHED)!=0:
        return hfail(o,38020)
    if hget(o,HR_PENDING)==1:
        if hr_call_unchanged(o,w)==False:
            return hfail(o,38021)
        return HR_CALL
    phase=hget(o,HR_PHASE)
    if phase==38110:
        return hr_issue(o,w,1,38111,0)
    if phase==38111:
        if hr_complete(o,w,phase)==False:
            return HMC_BAD
        context=hget(o,HR_CONTEXT)
        if hget(o,HR_REPLY)!=HR_REPLY_MAGIC or hget(o,HR_REPLY+56)!=0 or hget(o,context+96)!=0 or hget(o,context+104)!=0 or hget(o,context+112)!=0:
            return hfail(o,38111)
        if hget(o,HR_REPLY+8)==1:
            n=hget(o,HR_REPLY+48)
            if n>896 or hget(o,HR_REPLY+64)<1 or hget(o,HR_REPLY+64)>5:
                return hfail(o,38113)
            at=hget(o,HR_OUTPUT)+17044594
            hwithin(o,hget(o,HR_RESULT_CAPTURE),HR_REPLY,128)
            hwithin(o,at,hget(o,HR_OUTPUT),128+n)
            hwithin(o,at+1024,at,1024)
            if hr_error_unchanged(o)==False:
                return hfail(o,38114)
            return hr_again(o,38160)
        if hget(o,HR_REPLY+8)!=0:
            return hfail(o,38115)
        n=hget(o,HR_REPLY+40)
        if hget(o,HR_REPLY+16)==0 or n==0 or n>9223372036854775807:
            return hfail(o,38112)
        hwithin(o,hget(o,HR_RESULT_CAPTURE),HR_REPLY,128)
        hwithin(o,HR_PAYLOAD,HR_REPLY+16,24)
        hput(o,HR_PAYLOAD_N,n)
        hput(o,HR_COPY_N,n)
        return hr_again(o,38120)
    if phase==38120:
        return hr_issue(o,w,2,38121,6)
    if phase==38121:
        if hr_complete(o,w,phase)==False:
            return HMC_BAD
        if hget(o,HR_REPLY)!=HR_PAYLOAD_REPLY or hget(o,HR_REPLY+8)!=0 or hget(o,HR_REPLY+40)!=hget(o,HR_PAYLOAD_N) or hget(o,HR_REPLY+64)==0:
            return hfail(o,38121)
        at=hget(o,HR_READ_CAPTURE)
        hwithin(o,at,HR_REQUEST,128)
        hwithin(o,at+128,HR_REPLY,128)
        hwithin(o,at+256,at,256)
        hput(o,HR_PAYLOAD_PTR,hget(o,HR_REPLY+64))
        return hr_again(o,38122)
    if phase==38122:
        n=hget(o,HR_PAYLOAD_N)
        at=halloc(o,n*2)
        if at==0:
            return HMC_RESIZE
        hput(o,HR_BYTES,at)
        hput(o,HR_BYTES_SHADOW,at+n)
        return hr_again(o,38123)
    if phase==38123:
        return hr_issue(o,w,3,38124,0)
    if phase==38124:
        if hr_complete(o,w,phase)==False:
            return HMC_BAD
        hwithin(o,hget(o,HR_BYTES_SHADOW),hget(o,HR_BYTES),hget(o,HR_PAYLOAD_N))
        hput(o,HR_BYTES_READY,1)
        return hr_again(o,38130)
    if phase==38130:
        return hr_issue(o,w,4,38131,0)
    if phase==38131 or phase==38133 or phase==38135:
        if hr_complete(o,w,phase)==False:
            return HMC_BAD
        if phase==38133:
            hput(o,HR_SHA_CURSOR,hget(o,HR_SHA_CURSOR)+hget(o,HR_SHA_CHUNK))
        if phase==38135:
            return hr_again(o,38140)
        return hr_again(o,38132)
    if phase==38132:
        if hget(o,HR_SHA_CURSOR)==hget(o,HR_PAYLOAD_N):
            return hr_issue(o,w,4,38135,2)
        return hr_issue(o,w,4,38133,1)
    if phase==38140:
        return hr_issue(o,w,2,38141,3)
    if phase==38141:
        if hr_complete(o,w,phase)==False:
            return HMC_BAD
        if hget(o,HR_REPLY)!=HR_PAYLOAD_REPLY or hget(o,HR_REPLY+8)!=0:
            return hfail(o,38141)
        hzero(o,HR_PAYLOAD,24)
        return hr_again(o,38150)
    if phase==38150:
        return hr_issue(o,w,1,38151,1)
    if phase==38151:
        if hr_complete(o,w,phase)==False:
            return HMC_BAD
        if hget(o,HR_REPLY)!=HR_REPLY_MAGIC or hget(o,HR_REPLY+8)!=0 or hget(o,HR_REPLY+56)!=0:
            return hfail(o,38151)
        hput(o,HR_FREEZE_ACTIVE,0)
        return hr_finish(o,w)
    if phase==38160:
        return hr_issue(o,w,1,38161,1)
    if phase==38161:
        if hr_complete(o,w,phase)==False:
            return HMC_BAD
        if hget(o,HR_REPLY)!=HR_REPLY_MAGIC or hget(o,HR_REPLY+8)!=0 or hget(o,HR_REPLY+56)!=0:
            return hfail(o,38161)
        hput(o,HR_FREEZE_ACTIVE,0)
        return hr_again(o,38200)
    if phase==38200 or phase==38201:
        if hget(o,hget(o,HR_OUTPUT)+17044594+64)==5:
            return HR_UNICODE
        return HR_EXCEPTION
    return hfail(o,38999)
'''


def bind(source, common, protocol, pool, wire, graph):
    nodes = []
    for module, selected in ((protocol.HELPERS, {'hv_outer'}),
                             (graph.SOURCE, {'hg_group', 'hg_inputs_unchanged'})):
        chosen = [n for n in ast.parse(module).body if isinstance(n, ast.FunctionDef) and n.name in selected]
        assert {n.name for n in chosen} == selected
        nodes.extend(chosen)
    helpers = ast.unparse(ast.Module(body=nodes, type_ignores=[]))
    tree = ast.parse(source+'\n'+SOURCE+'\n'+helpers+'\n'+pool.SOURCE+'\n'+wire.SOURCE)
    constants = {**protocol.C, **graph.C, **C}
    class Constants(ast.NodeTransformer):
        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load) and node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]), node)
            return node
    return common.bind(ast.unparse(ast.fix_missing_locations(Constants().visit(tree))))
