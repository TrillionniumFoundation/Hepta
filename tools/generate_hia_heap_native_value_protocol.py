"""Private single-consumption transport for the real native Value entry.

The fixed mechanical bridge alone executes the captured Value entry.  Neither
the original heap/static request nor a public caller supplies a function
pointer or a completion.  Every issued Value request is retained in full and
rechecked before the call and after its actual return.  Primary result,
delivery, arena pending and deferred retirement facts remain separate.
"""
import ast

C = dict(
    HV_CALL=67,
    HV_STATE=1280, HV_PENDING=1288, HV_SEQUENCE=1296, HV_COMPLETED=1304,
    HV_RESUME=1312, HV_REQUEST=1320, HV_REQUEST_N=1328, HV_SNAPSHOT=1336,
    HV_RETURN=1344, HV_RETURNED=1352, HV_OPERATION=1360, HV_MAGIC=1368,
    HV_STATUS=1376, HV_ACK_PROFILE=1384, HV_KNOWN=1392,
    HV_CONSUMED=1400, HV_LOCAL_PENDING=1408, HV_QUEUE_PENDING=1416,
    HV_DELIVERED=1424, HV_DISPOSITION=1432, HV_CLASSIFICATION=1440,
    HV_A_SLOT=1448, HV_B_SLOT=1456, HV_C_SLOT=1464,
    HV_A_COPY=1472, HV_B_COPY=1504, HV_C_COPY=1536,
    HV_HEADER_COPY=1568, HV_REPLY_COPY=1696,
    HV_REQUEST_PROFILE=1824, HV_CAPTURED_OPERATION=1832,
    HV_CAPTURED_RESUME=1840, HV_CAPTURED_SEQUENCE=1848,
    HV_CAPTURED_REQUEST=1856, HV_CAPTURED_REQUEST_N=1864,
    HV_CAPTURED_SNAPSHOT=1872,
    HV_REPLY_SNAPSHOT=1904, HV_CAPTURED_REPLY_SNAPSHOT=1912,
    HV_OWNED_REMAINING=1920, HV_ROW_COUNT=1928,
    HV_BUFFER=1936, HV_CAPACITY=1944, HV_BUFFER_COPY=1952,
    HV_CAPACITY_COPY=1960, HV_TAIL=1968,
    HV_REPLY_BYTES=16384, HV_ROWS_AT=8192, HV_ROW_BYTES=64,
    HV_Q1=int.from_bytes(b'HIABVQ01','little'),
    HV_Q2=int.from_bytes(b'HIABVQ02','little'),
    HV_Q3=int.from_bytes(b'HIABVQ03','little'),
    HV_Q4=int.from_bytes(b'HIABVQ04','little'),
    HV_Q5=int.from_bytes(b'HIABVQ05','little'),
    HV_Q6=int.from_bytes(b'HIABVQ06','little'),
    HV_Q7=int.from_bytes(b'HIABVQ07','little'),
    HV_Q8=int.from_bytes(b'HIABVQ08','little'),
    HV_Q9=int.from_bytes(b'HIABVQ09','little'),
    HV_Q10=int.from_bytes(b'HIABVQ10','little'),
    HV_Q11=int.from_bytes(b'HIABVQ11','little'),
    HV_Q12=int.from_bytes(b'HIABVQ12','little'),
    HV_Q13=int.from_bytes(b'HIABVQ13','little'),
    HV_Q14=int.from_bytes(b'HIABVQ14','little'),
    HV_Q21=int.from_bytes(b'HIABVQ21','little'),
    HV_PRIVATE=int.from_bytes(b'HIAHVP01','little'),
    HV_REPLY=int.from_bytes(b'HIABVR01','little'),
    HV_DROP_REPLY=int.from_bytes(b'HIABVR02','little'),
    HV_DEFERRED=int.from_bytes(b'HIABVD01','little'),
)

HELPERS = r'''
def hv_outer(o:mutbuf) -> bool:
    if length(o)<HMC_DATA or hget(o,HMC_MAGIC_AT)!=HMC_MAGIC or hget(o,HMC_STATE)!=1:
        return False
    if hget(o,HMC_UNKNOWN)!=0 or hget(o,HMC_CLEANUP_KNOWN)!=1 or hget(o,HMC_PENDING)!=1:
        return False
    sequence=hget(o,HMC_SEQUENCE)
    if sequence==0 or sequence-1!=hget(o,HMC_COMPLETED):
        return False
    at=0
    while at<128:
        if byte(o,HMC_ISSUED+at)!=byte(o,HMC_EFFECT_AT+at):
            return False
        at=at+1
    if hget(o,HMC_ISSUED+64)!=sequence or hget(o,HMC_ISSUED)!=hget(o,HMC_PRIMITIVE) or hget(o,HMC_ISSUED+56)!=hget(o,HMC_RESUME):
        return False
    if hget(o,HMC_FLAGS)!=hget(o,HMC_ISSUED+72) or hget(o,HMC_PROFILE)!=hget(o,HMC_FLAGS):
        return False
    return True

def hv_slot(o:mutbuf,at:u64,drop:bool) -> bool:
    if at==0:
        return True
    if at%8!=0 or hspan(o,at,32)==False:
        return False
    temp=at>=HMC_TEMP and at<HMC_TEMP_END and at%32==0
    base=hget(o,HMC_POOL)
    count=hget(o,HMC_POOL_N)
    pooled=False
    if base>=HMC_DATA and count<=576460752303423487 and hspan(o,base,count*32):
        pooled=at>=base and at-base<count*32 and (at-base)%32==0
    if temp==False and pooled==False:
        return False
    state=hget(o,at+24)
    if state!=1 and state!=2:
        if drop==False or state!=3 or pooled==False or hget(o,HMC_POOL_PENDING_ACTIVE)!=1 or at!=hget(o,HMC_POOL_PENDING_SLOT):
            return False
        i=0
        while i<32:
            if byte(o,at+i)!=byte(o,HMC_POOL_PENDING+i):
                return False
            i=i+1
    return hget(o,at)!=0

def hv_is_drop(magic:u64,operation:u64) -> bool:
    magic=hv_base_magic(magic,operation)
    if magic==HV_Q2:
        return operation>=29 and operation<=31
    if magic!=HV_Q5:
        return False
    return (operation>=77 and operation<=79) or operation==89 or operation==90 or operation==92 or operation==93 or operation==95 or operation==96

def hv_base_magic(magic:u64,operation:u64) -> u64:
    if magic==HV_PRIVATE or magic==HV_Q21:
        return magic
    if magic==HV_Q1 or magic==HV_Q2 or magic==HV_Q3 or magic==HV_Q4 or magic==HV_Q5:
        return magic
    if operation<=24:
        return HV_Q1
    if operation<=31:
        return HV_Q2
    if operation<=39:
        return HV_Q3
    if operation<=47:
        return HV_Q4
    return HV_Q5

def hv_magic(magic:u64) -> bool:
    return magic==HV_Q1 or magic==HV_Q2 or magic==HV_Q3 or magic==HV_Q4 or magic==HV_Q5 or magic==HV_Q6 or magic==HV_Q7 or magic==HV_Q8 or magic==HV_Q9 or magic==HV_Q10 or magic==HV_Q11 or magic==HV_Q12 or magic==HV_Q13 or magic==HV_Q14 or magic==HV_Q21 or magic==HV_PRIVATE

def hv_general_request(operation:u64,a:u64,b:u64,c:u64,arg0:u64,arg1:u64,n:u64) -> bool:
    if c!=0 or arg1!=0 or n!=0:
        return False
    if operation==125:
        return b==0 and arg0<=1
    if operation==127:
        return a!=0 and b!=0 and arg0==0
    if operation==131:
        return a==0 and b==0
    if operation==138:
        return a!=0 and b!=0 and arg0==0
    if operation==139 or operation==142:
        return a!=0 and b==0 and arg0==0
    return False

def hv_storage(o:mutbuf,total:u64,tail:u64,n:u64) -> u64:
    need=total*2+HV_REPLY_BYTES
    at=hget(o,HV_BUFFER)
    capacity=hget(o,HV_CAPACITY)
    if at==0:
        if capacity!=0:
            return 0
    elif at<HMC_DATA or capacity<HV_REPLY_BYTES+256 or hspan(o,at,capacity)==False:
        return 0
    if capacity<need:
        at=halloc(o,need)
        if at==0:
            return 0
        capacity=need
    if n!=0 and tail<at+capacity and at<tail+n:
        saved=halloc(o,n)
        if saved==0:
            return 0
        hwithin(o,saved,tail,n)
        tail=saved
    hput(o,HV_BUFFER,at)
    hput(o,HV_CAPACITY,capacity)
    hput(o,HV_BUFFER_COPY,at)
    hput(o,HV_CAPACITY_COPY,capacity)
    hput(o,HV_TAIL,tail)
    return at

def hv_issue(o:mutbuf,magic:u64,operation:u64,a:u64,b:u64,c:u64,arg0:u64,arg1:u64,tail:u64,n:u64,resume:u64) -> u32:
    if hv_outer(o)==False or hv_magic(magic)==False or resume==0 or hget(o,HV_PENDING)!=0:
        return hfail(o,30000)
    if magic==HV_Q21 and hv_general_request(operation,a,b,c,arg0,arg1,n)==False:
        return hfail(o,30008)
    sequence=hget(o,HV_SEQUENCE)
    if sequence!=hget(o,HV_COMPLETED) or sequence==HMC_MAX:
        return hfail(o,30001)
    if sequence!=0:
        if hv_saved_reply(o)==False or hget(o,HV_OWNED_REMAINING)!=0:
            return hfail(o,30007)
    drop=hv_is_drop(magic,operation)
    if hv_slot(o,a,drop)==False or hv_slot(o,b,False)==False or hv_slot(o,c,False)==False:
        return hfail(o,30002)
    if n==0:
        if tail!=0:
            return hfail(o,30003)
    elif tail<HMC_DATA or hspan(o,tail,n)==False:
        return hfail(o,30004)
    if n>9223372036854767487:
        return hfail(o,30005)
    total=n+128
    at=hv_storage(o,total,tail,n)
    if at==0:
        if hget(o,HMC_RESIZE_NEEDED)!=0:
            return HMC_RESIZE
        return hfail(o,30006)
    hzero(o,at,128)
    hput(o,at,magic)
    hput(o,at+8,operation)
    if a!=0:
        hwithin(o,at+24,a,24)
    if b!=0:
        hwithin(o,at+48,b,24)
    if c!=0:
        hwithin(o,at+72,c,24)
    hput(o,at+96,n)
    hput(o,at+104,arg0)
    hput(o,at+112,arg1)
    if n!=0:
        hwithin(o,at+128,hget(o,HV_TAIL),n)
    hwithin(o,at+total,at,total)
    hzero(o,HMC_VALUE_REPLY,HMC_DATA-HMC_VALUE_REPLY)
    hzero(o,HV_A_COPY,96)
    if a!=0:
        hwithin(o,HV_A_COPY,a,32)
    if b!=0:
        hwithin(o,HV_B_COPY,b,32)
    if c!=0:
        hwithin(o,HV_C_COPY,c,32)
    hput(o,HV_A_SLOT,a)
    hput(o,HV_B_SLOT,b)
    hput(o,HV_C_SLOT,c)
    hwithin(o,HV_HEADER_COPY,HMC_ISSUED,128)
    hzero(o,HV_REPLY_COPY,128)
    hput(o,HV_REQUEST_PROFILE,magic)
    hput(o,HV_CAPTURED_OPERATION,operation)
    hput(o,HV_CAPTURED_RESUME,resume)
    hput(o,HV_CAPTURED_SEQUENCE,sequence+1)
    hput(o,HV_CAPTURED_REQUEST,at)
    hput(o,HV_CAPTURED_REQUEST_N,total)
    hput(o,HV_CAPTURED_SNAPSHOT,at+total)
    hput(o,HV_REPLY_SNAPSHOT,at+total*2)
    hput(o,HV_CAPTURED_REPLY_SNAPSHOT,at+total*2)
    hput(o,HV_OWNED_REMAINING,0)
    hput(o,HV_ROW_COUNT,0)
    hput(o,HV_STATE,1)
    hput(o,HV_PENDING,1)
    hput(o,HV_SEQUENCE,sequence+1)
    hput(o,HV_RESUME,resume)
    hput(o,HV_REQUEST,at)
    hput(o,HV_REQUEST_N,total)
    hput(o,HV_SNAPSHOT,at+total)
    hput(o,HV_OPERATION,operation)
    hput(o,HV_MAGIC,magic)
    hput(o,HV_RETURN,HMC_MAX)
    hput(o,HV_RETURNED,0)
    hput(o,HV_STATUS,HMC_MAX)
    hput(o,HV_ACK_PROFILE,0)
    hput(o,HV_KNOWN,HMC_MAX)
    hput(o,HV_CONSUMED,HMC_MAX)
    hput(o,HV_LOCAL_PENDING,HMC_MAX)
    hput(o,HV_QUEUE_PENDING,HMC_MAX)
    hput(o,HV_DELIVERED,HMC_MAX)
    hput(o,HV_DISPOSITION,HMC_MAX)
    hput(o,HV_CLASSIFICATION,HMC_MAX)
    return HV_CALL

def hv_request_caps(o:mutbuf,at:u64) -> bool:
    if at<HMC_DATA or hspan(o,at,128)==False:
        return False
    i=0
    while i<3:
        j=0
        while j<24:
            if byte(o,at+24+i*24+j)!=byte(o,HV_A_COPY+i*32+j):
                return False
            j=j+1
        i=i+1
    return True

def hv_unchanged(o:mutbuf) -> bool:
    if hv_outer(o)==False or hget(o,HV_STATE)!=1:
        return False
    sequence=hget(o,HV_SEQUENCE)
    if sequence==0 or sequence-1!=hget(o,HV_COMPLETED) or sequence!=hget(o,HV_CAPTURED_SEQUENCE):
        return False
    if hget(o,HV_MAGIC)!=hget(o,HV_REQUEST_PROFILE) or hget(o,HV_OPERATION)!=hget(o,HV_CAPTURED_OPERATION) or hget(o,HV_RESUME)!=hget(o,HV_CAPTURED_RESUME):
        return False
    at=hget(o,HV_REQUEST)
    n=hget(o,HV_REQUEST_N)
    held=hget(o,HV_SNAPSHOT)
    if at!=hget(o,HV_BUFFER) or at!=hget(o,HV_BUFFER_COPY) or hget(o,HV_CAPACITY)!=hget(o,HV_CAPACITY_COPY) or n*2+HV_REPLY_BYTES>hget(o,HV_CAPACITY):
        return False
    if at!=hget(o,HV_CAPTURED_REQUEST) or n!=hget(o,HV_CAPTURED_REQUEST_N) or held!=hget(o,HV_CAPTURED_SNAPSHOT):
        return False
    if at<HMC_DATA or held<HMC_DATA or n<128 or hspan(o,at,n)==False or hspan(o,held,n)==False:
        return False
    if held!=at+n or hget(o,at)!=hget(o,HV_MAGIC) or hget(o,at+8)!=hget(o,HV_OPERATION) or hget(o,at+96)!=n-128:
        return False
    reply=hget(o,HV_REPLY_SNAPSHOT)
    if reply!=held+n or reply!=hget(o,HV_CAPTURED_REPLY_SNAPSHOT) or hspan(o,reply,HV_REPLY_BYTES)==False:
        return False
    if hv_request_caps(o,at)==False:
        return False
    i=0
    while i<n:
        if byte(o,at+i)!=byte(o,held+i):
            return False
        i=i+1
    i=0
    while i<128:
        if byte(o,HMC_ISSUED+i)!=byte(o,HV_HEADER_COPY+i):
            return False
        i=i+1
    i=0
    while i<3:
        slot=hget(o,HV_A_SLOT+i*8)
        copy=HV_A_COPY+i*32
        if slot==0:
            j=0
            while j<32:
                if byte(o,copy+j)!=0:
                    return False
                j=j+1
        else:
            drop=i==0 and hv_is_drop(hget(o,HV_MAGIC),hget(o,HV_OPERATION))
            if hv_slot(o,slot,drop)==False:
                return False
            j=0
            while j<32:
                if byte(o,slot+j)!=byte(o,copy+j):
                    return False
                j=j+1
        i=i+1
    return True

def hv_enter(o:mutbuf) -> bool:
    if hv_unchanged(o)==False or hget(o,HV_PENDING)!=1 or hget(o,HV_RETURNED)!=0 or hget(o,HV_RETURN)!=HMC_MAX:
        return False
    hput(o,HV_PENDING,2)
    return True

def hv_complete(o:mutbuf,resume:u64) -> bool:
    if length(o)<HMC_DATA:
        return False
    if hv_unchanged(o)==False or hget(o,HV_PENDING)!=2 or hget(o,HV_RETURNED)!=1 or hget(o,HV_RESUME)!=resume:
        if hget(o,HV_PENDING)==2 or hget(o,HV_RETURNED)==1:
            hv_unknown(o)
        return False
    if hget(o,HV_RETURN)!=0:
        hv_unknown(o)
        return False
    magic=hget(o,HV_MAGIC)
    operation=hget(o,HV_OPERATION)
    reply=HMC_VALUE_REPLY
    expected=HV_REPLY
    if hv_is_drop(magic,operation):
        expected=HV_DROP_REPLY
    if hget(o,reply)!=expected:
        hv_unknown(o)
        return False
    hput(o,HV_STATUS,hget(o,reply+8))
    if expected==HV_DROP_REPLY:
        if hv_drop_facts(o,reply)==False:
            hv_unknown(o)
            return False
        hput(o,HV_ACK_PROFILE,1)
    elif magic==HV_Q21:
        if hv_delivery_facts(o,reply,operation)==False:
            hv_unknown(o)
            return False
        disposition=hget(o,reply+64)
        if disposition>2 or (hget(o,HV_DELIVERED)==1 and disposition==0) or (hget(o,HV_DELIVERED)==0 and disposition!=0):
            hv_unknown(o)
            return False
        hput(o,HV_DISPOSITION,disposition)
        hput(o,HV_ACK_PROFILE,2)
    elif hv_base_magic(magic,operation)==HV_Q5 and (operation==48 or (operation>=68 and operation<=70) or operation==91 or operation==97 or (operation>=101 and operation<=116)):
        if hv_delivery_facts(o,reply,operation)==False:
            hv_unknown(o)
            return False
        hput(o,HV_ACK_PROFILE,2)
    if magic==HV_Q11 or magic==HV_Q12 or magic==HV_Q13 or magic==HV_Q14 or magic==HV_PRIVATE or (magic==HV_Q5 and (operation==113 or operation==114 or operation==115)):
        if hv_deferred_facts(o,reply)==False:
            hv_unknown(o)
            return False
        hput(o,HV_ACK_PROFILE,hget(o,HV_ACK_PROFILE)|4)
    if hv_capture_owned(o,reply)==False:
        hv_unknown(o)
        return False
    hwithin(o,HV_REPLY_COPY,reply,128)
    hwithin(o,hget(o,HV_REPLY_SNAPSHOT),reply,HV_REPLY_BYTES)
    hput(o,HV_COMPLETED,hget(o,HV_SEQUENCE))
    hput(o,HV_PENDING,0)
    hput(o,HV_STATE,0)
    return True

def hv_capture_owned(o:mutbuf,reply:u64) -> bool:
    owned=0
    count=0
    if hget(o,reply)==HV_REPLY:
        primary=False
        if (hget(o,HV_ACK_PROFILE)&2)!=0:
            primary=hget(o,HV_DELIVERED)==1 and hget(o,HV_KNOWN)==1
        else:
            primary=hget(o,HV_STATUS)==0 and hget(o,reply+24)!=0
        if primary:
            owned=1
        operation=hget(o,HV_OPERATION)
        magic=hv_base_magic(hget(o,HV_MAGIC),operation)
        rows=(magic==HV_Q1 and operation==23) or (magic==HV_Q2 and operation==28)
        if rows and hget(o,HV_STATUS)==0:
            count=hget(o,reply+64)
            if count>(HV_REPLY_BYTES-HV_ROWS_AT)//HV_ROW_BYTES or (operation==28 and count>1):
                return False
            kind=hget(o,reply+16)
            if operation==23 and kind!=5 and kind!=6 and kind!=11:
                return False
            if operation==28 and kind!=9:
                return False
            if count!=0 and hget(o,reply+72)!=HV_ROWS_AT+count*HV_ROW_BYTES:
                return False
            i=0
            while i<count:
                row=reply+HV_ROWS_AT+i*HV_ROW_BYTES
                key=hget(o,row+16)
                value=hget(o,row+40)
                if operation==23:
                    if value==0 or (kind==6 and key==0) or (kind!=6 and key!=0):
                        return False
                elif key==0 and value==0:
                    return False
                if key!=0:
                    owned=owned+1
                elif hget(o,row+24)!=0 or hget(o,row+32)!=0:
                    return False
                if value!=0:
                    owned=owned+1
                elif hget(o,row+48)!=0 or hget(o,row+56)!=0:
                    return False
                i=i+1
    hput(o,HV_ROW_COUNT,count)
    hput(o,HV_OWNED_REMAINING,owned)
    return True

def hv_saved_reply(o:mutbuf) -> bool:
    if length(o)<HMC_DATA:
        return False
    sequence=hget(o,HV_SEQUENCE)
    if hget(o,HV_PENDING)!=0 or hget(o,HV_STATE)!=0 or sequence==0 or sequence!=hget(o,HV_COMPLETED) or sequence!=hget(o,HV_CAPTURED_SEQUENCE):
        return False
    if hget(o,HV_MAGIC)!=hget(o,HV_REQUEST_PROFILE) or hget(o,HV_OPERATION)!=hget(o,HV_CAPTURED_OPERATION) or hget(o,HV_RESUME)!=hget(o,HV_CAPTURED_RESUME):
        return False
    at=hget(o,HV_REQUEST)
    n=hget(o,HV_REQUEST_N)
    held=hget(o,HV_SNAPSHOT)
    snapshot=hget(o,HV_REPLY_SNAPSHOT)
    if at!=hget(o,HV_BUFFER) or at!=hget(o,HV_BUFFER_COPY) or hget(o,HV_CAPACITY)!=hget(o,HV_CAPACITY_COPY) or n*2+HV_REPLY_BYTES>hget(o,HV_CAPACITY):
        return False
    if at!=hget(o,HV_CAPTURED_REQUEST) or n!=hget(o,HV_CAPTURED_REQUEST_N) or held!=hget(o,HV_CAPTURED_SNAPSHOT) or snapshot!=hget(o,HV_CAPTURED_REPLY_SNAPSHOT):
        return False
    if at<HMC_DATA or n<128 or hspan(o,at,n)==False or hspan(o,held,n)==False or hspan(o,snapshot,HV_REPLY_BYTES)==False:
        return False
    if held!=at+n or snapshot!=held+n:
        return False
    if hv_request_caps(o,at)==False:
        return False
    i=0
    while i<n:
        if byte(o,at+i)!=byte(o,held+i):
            return False
        i=i+1
    i=0
    while i<128:
        if byte(o,HMC_VALUE_REPLY+i)!=byte(o,HV_REPLY_COPY+i):
            return False
        i=i+1
    i=0
    while i<HV_REPLY_BYTES:
        if byte(o,HMC_VALUE_REPLY+i)!=byte(o,snapshot+i):
            return False
        i=i+1
    return True

def hv_reply_unchanged(o:mutbuf) -> bool:
    if hv_outer(o)==False or hv_saved_reply(o)==False:
        return False
    i=0
    while i<128:
        if byte(o,HMC_ISSUED+i)!=byte(o,HV_HEADER_COPY+i):
            return False
        i=i+1
    return True

def hv_drop_facts(o:mutbuf,reply:u64) -> bool:
    pending=hget(o,reply+80)
    known=hget(o,reply+88)
    consumed=hget(o,reply+96)
    if pending>1 or known>1 or consumed>1 or known==0:
        return False
    hput(o,HV_KNOWN,known)
    hput(o,HV_CONSUMED,consumed)
    hput(o,HV_LOCAL_PENDING,pending)
    if pending!=0:
        hput(o,HMC_NEEDS_CLEANUP,1)
    operation=hget(o,HV_OPERATION)
    if hv_base_magic(hget(o,HV_MAGIC),operation)==HV_Q5 and (operation==78 or operation==92 or operation==93):
        local=hget(o,reply+104)
        queue=hget(o,reply+112)
        if hget(o,reply+120)!=1 or local>1 or queue>1:
            return False
        hput(o,HV_LOCAL_PENDING,local)
        hput(o,HV_QUEUE_PENDING,queue)
        if local!=0 or queue!=0:
            hput(o,HMC_NEEDS_CLEANUP,1)
    return True

def hv_delivery_facts(o:mutbuf,reply:u64,operation:u64) -> bool:
    pending=hget(o,reply+80)
    known=hget(o,reply+88)
    delivered=hget(o,reply+96)
    if pending>1 or known!=1 or delivered>1:
        return False
    if delivered==0:
        if hget(o,reply+24)!=0 or hget(o,reply+32)!=0 or hget(o,reply+40)!=0:
            return False
    elif hget(o,reply+24)==0:
        return False
    hput(o,HV_KNOWN,known)
    hput(o,HV_DELIVERED,delivered)
    hput(o,HV_LOCAL_PENDING,pending)
    if pending!=0:
        hput(o,HMC_NEEDS_CLEANUP,1)
    if operation==70 or operation==97 or operation==115:
        disposition=hget(o,reply+64)
        if disposition>2 or (delivered==1 and disposition==0):
            return False
        hput(o,HV_DISPOSITION,disposition)
        if operation==97:
            classification=hget(o,reply+56)
            if classification>2 or (disposition==1 and classification!=0) or (disposition==2 and classification==0):
                return False
            hput(o,HV_CLASSIFICATION,classification)
    return True

def hv_deferred_facts(o:mutbuf,reply:u64) -> bool:
    if hget(o,reply+128)!=HV_DEFERRED or hget(o,reply+136)!=1 or hget(o,reply+144)>1 or hget(o,reply+152)>1 or hget(o,reply+160)!=1:
        return False
    hput(o,HV_LOCAL_PENDING,hget(o,reply+144))
    hput(o,HV_QUEUE_PENDING,hget(o,reply+152))
    if hget(o,reply+144)!=0 or hget(o,reply+152)!=0:
        hput(o,HMC_NEEDS_CLEANUP,1)
    return True

def hv_unknown(o:mutbuf) -> u64:
    hput(o,HV_STATE,2)
    hput(o,HMC_UNKNOWN,1)
    hput(o,HMC_CLEANUP_KNOWN,0)
    hput(o,HMC_STATE,2)
    return 0

def hv_take_owned(o:mutbuf,destination:u64) -> bool:
    if hv_reply_unchanged(o)==False:
        return False
    if destination<HMC_TEMP or destination>=HMC_TEMP_END or destination%32!=0 or hspan(o,destination,32)==False:
        return False
    if hget(o,destination)!=0 or hget(o,destination+8)!=0 or hget(o,destination+16)!=0 or hget(o,destination+24)!=0:
        return False
    reply=HMC_VALUE_REPLY
    if hget(o,reply)!=HV_REPLY:
        return False
    if (hget(o,HV_ACK_PROFILE)&2)!=0:
        if hget(o,HV_DELIVERED)!=1 or hget(o,HV_KNOWN)!=1:
            return False
    elif hget(o,HV_STATUS)!=0:
        return False
    if hget(o,reply+24)==0 or hget(o,HV_OWNED_REMAINING)==0:
        return False
    hwithin(o,destination,reply+24,24)
    hput(o,destination+24,1)
    hzero(o,reply+24,24)
    hzero(o,HV_REPLY_COPY+24,24)
    hzero(o,hget(o,HV_REPLY_SNAPSHOT)+24,24)
    hput(o,HV_OWNED_REMAINING,hget(o,HV_OWNED_REMAINING)-1)
    return True

def hv_take_row_owned(o:mutbuf,index:u64,kind:u64,destination:u64) -> bool:
    if hv_reply_unchanged(o)==False or kind>1 or hget(o,HV_STATUS)!=0:
        return False
    if destination<HMC_TEMP or destination>=HMC_TEMP_END or destination%32!=0 or hspan(o,destination,32)==False:
        return False
    if hget(o,destination)!=0 or hget(o,destination+8)!=0 or hget(o,destination+16)!=0 or hget(o,destination+24)!=0:
        return False
    count=hget(o,HV_ROW_COUNT)
    if index>=count or hget(o,HV_OWNED_REMAINING)==0:
        return False
    operation=hget(o,HV_OPERATION)
    magic=hv_base_magic(hget(o,HV_MAGIC),operation)
    if (magic!=HV_Q1 or operation!=23) and (magic!=HV_Q2 or operation!=28):
        return False
    if count!=hget(o,HMC_VALUE_REPLY+64) or count>(HV_REPLY_BYTES-HV_ROWS_AT)//HV_ROW_BYTES:
        return False
    offset=HV_ROWS_AT+index*HV_ROW_BYTES+16+kind*24
    at=HMC_VALUE_REPLY+offset
    if hget(o,at)==0:
        return False
    hwithin(o,destination,at,24)
    hput(o,destination+24,1)
    hzero(o,at,24)
    hzero(o,hget(o,HV_REPLY_SNAPSHOT)+offset,24)
    hput(o,HV_OWNED_REMAINING,hget(o,HV_OWNED_REMAINING)-1)
    return True
'''


def bind(source, common):
    constants = {**common.C, **C}
    tree = ast.parse(source + '\n' + HELPERS + '\n' + common.HELPERS)
    class Bind(ast.NodeTransformer):
        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load) and node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]), node)
            return node
    return ast.unparse(ast.fix_missing_locations(Bind().visit(tree))) + '\n'
