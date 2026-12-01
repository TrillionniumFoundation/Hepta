"""Source-bound builtin Value representation in the actual BG worker context.

Every snapshot row is an actual owner-issued strong capability.  Traversal moves
that capability into a native frame and consumes it only after its real child
representation has completed.  No JSON rendering or hosted callback is used.
"""
C = dict(
    F_TOP=5504, F_BUFFER=5512, F_CAPACITY=5520, F_LENGTH=5528,
    F_NEXT=5536, F_MASK=5544, F_SOURCE=5552, F_COUNT=5560,
    F_NEW_BUFFER=5568, F_NEW_CAPACITY=5576, F_ROOT_MODE=5584,
    F_NEW_NODE=5592, F_FRAME=5600, F_TRANSFER=5856,
    F_SCALAR=5920, F_SCALAR_SIZE=5928, F_SCALAR_OUT=5936,
    F_SCALAR_CAPACITY=5944, F_SCALAR_WORK=5952, F_SCALAR_WORK_SIZE=5960,
    F_OFFSET=5968, F_TOTAL=5976, F_ERROR=5984, F_RETURN=5992,
    F_LITERAL=6000, F_SCAN=6064, F_PARENT=6072, F_ROW=6080,
    F_SLOT=6088, F_BODY_SIZE=6096, F_WAIT=6104,
    F_MAGIC=int.from_bytes(b'HIASRP01', 'little'),
)

SOURCE = r'''
def repr_begin(o:mutbuf,w:mutbuf,cap:u64,mode:u64) -> u32:
    if get(o,LOCK)!=0 or get(o,F_TOP)!=0 or get(o,F_BUFFER)!=0 or get(o,MESSAGE_VALUE)!=0:
        return quarantine(o,w,5500)
    zero(o,F_TOP,640)
    put(o,F_ROOT_MODE,mode)
    within(o,F_TRANSFER,cap,24)
    return repr_allocate(o,5501,256)

def managed_repr(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o)<OUT or length(w)<16384 or get(w,0)!=CONTEXT or get(o,LOCK)!=0:
        return 4294967293
    phase=get(o,PHASE)
    if phase<5500 or phase>=6000:
        return 4294967293
    if phase>=5900:
        return repr_finish(o,w,phase)
    if phase>=5800:
        return repr_pop(o,w,phase)
    if phase>=5750:
        return repr_push(o,w,phase)
    if phase>=5700:
        return repr_container(o,w,phase)
    if phase>=5630:
        return repr_scalar(o,w,phase)
    if phase>=5600:
        return repr_value(o,w,phase)
    if phase>=5520:
        return repr_copy(o,w,phase)
    if phase==5501:
        ptr=get(o,FEEDBACK)
        if ptr==0:
            return quarantine(o,w,5501)
        put(o,F_TOP,ptr)
        zero(o,F_FRAME,256)
        within(o,F_FRAME+24,F_TRANSFER,24)
        zero(o,F_TRANSFER,24)
        put(o,F_FRAME+128,get(o,F_ROOT_MODE))
        return again(o,5600)
    return quarantine(o,w,phase)

def repr_copy(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==5520:
        old=get(o,F_LENGTH)
        n=get(o,F_COUNT)
        if old>MAX-n or old+n>4294967290:
            return quarantine(o,w,5520)
        required=old+n
        if required<=get(o,F_CAPACITY):
            return again(o,5524)
        capacity=get(o,F_CAPACITY)
        if capacity==0:
            capacity=4096
        while capacity<required:
            capacity=capacity*2
        put(o,F_NEW_CAPACITY,capacity)
        return repr_allocate(o,5521,capacity)
    if phase==5521:
        ptr=get(o,FEEDBACK)
        if ptr==0:
            return quarantine(o,w,5521)
        put(o,F_NEW_BUFFER,ptr)
        if get(o,F_LENGTH)==0:
            return again(o,5522)
        return memory(o,5522,0,get(o,F_BUFFER),0,ptr,get(o,F_LENGTH))
    if phase==5522:
        if get(o,F_BUFFER)==0:
            return again(o,5523)
        return repr_free(o,5523,get(o,F_BUFFER))
    if phase==5523:
        put(o,F_BUFFER,get(o,F_NEW_BUFFER))
        put(o,F_CAPACITY,get(o,F_NEW_CAPACITY))
        put(o,F_NEW_BUFFER,0)
        put(o,F_NEW_CAPACITY,0)
        return again(o,5524)
    if phase==5524:
        if get(o,F_COUNT)==0:
            return again(o,5525)
        return memory(o,5525,get(o,F_MASK),get(o,F_SOURCE),0,get(o,F_BUFFER)+get(o,F_LENGTH),get(o,F_COUNT))
    if phase==5525:
        put(o,F_LENGTH,get(o,F_LENGTH)+get(o,F_COUNT))
        return again(o,get(o,F_NEXT))
    return quarantine(o,w,phase)

def repr_value(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==5600:
        request(o,D_QUERY,7)
        within(o,RQ+24,F_FRAME+24,24)
        return values(o,w,5601,128)
    if phase==5601:
        if error_native_ok(o)==0:
            return quarantine(o,w,5601)
        kind=get(o,RP+16)
        put(o,F_FRAME+56,kind)
        put(o,F_FRAME+64,get(o,RP+104))
        put(o,F_FRAME+72,get(o,RP+112))
        if kind==5 or kind==6 or kind==11:
            put(o,F_FRAME+80,get(o,RP+48))
            put(o,F_SCAN,get(o,F_FRAME))
            return again(o,5602)
        if kind!=0 and kind!=1 and kind!=2 and kind!=3 and kind!=4 and kind!=7:
            return quarantine(o,w,5601)
        put(o,F_TOTAL,get(o,RP+72))
        return again(o,5630)
    if phase==5602:
        if get(o,F_SCAN)==0:
            return again(o,5610)
        return memory(o,5603,0,get(o,F_SCAN)+64,3,F_LITERAL,16)
    if phase==5603:
        if get(o,F_LITERAL)==get(o,F_FRAME+64) and get(o,F_LITERAL+8)==get(o,F_FRAME+72):
            kind=get(o,F_FRAME+56)
            word=400206736987
            if kind==6:
                word=537645690491
            elif kind==11:
                word=176868437544
            return repr_literal(o,5800,word,5)
        return memory(o,5604,0,get(o,F_SCAN),3,F_SCAN,8)
    if phase==5604:
        return again(o,5602)
    if phase==5610:
        n=get(o,F_FRAME+80)
        if n>288230376151711615:
            return quarantine(o,w,5610)
        size=8192+n*64
        put(o,F_FRAME+104,size)
        return repr_allocate(o,5611,size)
    if phase==5611:
        ptr=get(o,FEEDBACK)
        if ptr==0:
            return quarantine(o,w,5611)
        put(o,F_FRAME+96,ptr)
        request(o,D_SNAPSHOT,23)
        within(o,RQ+24,F_FRAME+24,24)
        put(o,RQ+112,get(o,F_FRAME+80))
        return invoke(o,5612,get(w,8),3,RQ,128,ptr,get(o,F_FRAME+104),get(w,16),get(w,24))
    if phase==5612:
        if get(o,FEEDBACK)!=0:
            return quarantine(o,w,5612)
        return memory(o,5613,0,get(o,F_FRAME+96),3,RP,128)
    if phase==5613:
        if get(o,RP)!=VALUE_REPLY or get(o,RP+8)!=0 or get(o,RP+64)>get(o,F_FRAME+80):
            return quarantine(o,w,5613)
        put(o,F_FRAME+80,get(o,RP+64))
        put(o,F_FRAME+88,0)
        put(o,F_FRAME+120,0)
        kind=get(o,F_FRAME+56)
        opening=91
        if kind==6:
            opening=123
        elif kind==11:
            opening=40
        return repr_literal(o,5700,opening,1)
    return quarantine(o,w,phase)

def repr_scalar(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==5630:
        n=get(o,F_TOTAL)
        if n>357913920:
            return quarantine(o,w,5630)
        capacity=n*12+64
        size=32+n+capacity+32+n+16384
        put(o,F_SCALAR_SIZE,size)
        put(o,F_SCALAR_CAPACITY,capacity)
        return repr_allocate(o,5631,size)
    if phase==5631:
        ptr=get(o,FEEDBACK)
        if ptr==0:
            return quarantine(o,w,5631)
        put(o,F_SCALAR,ptr)
        put(o,F_SCALAR_OUT,ptr+32+get(o,F_TOTAL))
        put(o,F_SCALAR_WORK,ptr+32+get(o,F_TOTAL)+get(o,F_SCALAR_CAPACITY))
        put(o,F_SCALAR_WORK_SIZE,32+get(o,F_TOTAL)+16384)
        put(o,F_LITERAL,F_MAGIC)
        put(o,F_LITERAL+8,get(o,F_FRAME+56))
        put(o,F_LITERAL+16,get(o,F_FRAME+128))
        put(o,F_LITERAL+24,4300)
        put(o,F_OFFSET,0)
        return memory(o,5632,3,F_LITERAL,0,ptr,32)
    if phase==5632:
        offset=get(o,F_OFFSET)
        if offset==get(o,F_TOTAL):
            return again(o,5635)
        n=get(o,F_TOTAL)-offset
        if n>8192:
            n=8192
        put(o,F_BODY_SIZE,n)
        request(o,D_QUERY,19)
        within(o,RQ+24,F_FRAME+24,24)
        put(o,RQ+104,offset)
        put(o,RQ+112,n)
        return values(o,w,5633,128)
    if phase==5633:
        if error_native_ok(o)==0 or get(o,RP+64)!=get(o,F_BODY_SIZE) or get(o,RP+72)!=get(o,F_TOTAL):
            return quarantine(o,w,5633)
        return memory(o,5634,3,RP+8192,0,get(o,F_SCALAR)+32+get(o,F_OFFSET),get(o,F_BODY_SIZE))
    if phase==5634:
        put(o,F_OFFSET,get(o,F_OFFSET)+get(o,F_BODY_SIZE))
        return again(o,5632)
    if phase==5635:
        put(o,PHASE,5636)
        put(o,8,0)
        put(o,16,get(o,F_SCALAR))
        put(o,24,32+get(o,F_TOTAL))
        put(o,32,get(o,F_SCALAR_OUT))
        put(o,40,get(o,F_SCALAR_CAPACITY))
        put(o,48,get(o,F_SCALAR_WORK))
        put(o,56,get(o,F_SCALAR_WORK_SIZE))
        return 11
    if phase==5636:
        n=get(o,FEEDBACK)
        if n>=4294967291 or n>get(o,F_SCALAR_CAPACITY):
            return quarantine(o,w,5636)
        return repr_append(o,5637,0,get(o,F_SCALAR_OUT),n)
    if phase==5637:
        return repr_free(o,5638,get(o,F_SCALAR))
    if phase==5638:
        zero(o,F_SCALAR,48)
        return again(o,5800)
    return quarantine(o,w,phase)

def repr_container(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==5700:
        index=get(o,F_FRAME+88)
        if index==get(o,F_FRAME+80):
            kind=get(o,F_FRAME+56)
            if kind==11 and index==1:
                return repr_literal(o,5704,44,1)
            return again(o,5704)
        if index>get(o,F_FRAME+80):
            return quarantine(o,w,5700)
        if get(o,F_FRAME+120)!=0:
            return again(o,5702)
        if index!=0:
            return repr_literal(o,5701,8236,2)
        return again(o,5701)
    if phase==5701:
        kind=get(o,F_FRAME+56)
        put(o,F_ROW,get(o,F_FRAME+96)+8192+get(o,F_FRAME+88)*64+40)
        put(o,F_FRAME+16,5703)
        if kind==6:
            put(o,F_ROW,get(o,F_FRAME+96)+8192+get(o,F_FRAME+88)*64+16)
            put(o,F_FRAME+16,5702)
        return again(o,5750)
    if phase==5702:
        put(o,F_FRAME+120,1)
        return repr_literal(o,5705,8250,2)
    if phase==5705:
        put(o,F_ROW,get(o,F_FRAME+96)+8192+get(o,F_FRAME+88)*64+40)
        put(o,F_FRAME+16,5703)
        return again(o,5750)
    if phase==5703:
        put(o,F_FRAME+88,get(o,F_FRAME+88)+1)
        put(o,F_FRAME+120,0)
        return again(o,5700)
    if phase==5704:
        kind=get(o,F_FRAME+56)
        closing=93
        if kind==6:
            closing=125
        elif kind==11:
            closing=41
        return repr_literal(o,5800,closing,1)
    return quarantine(o,w,phase)

def repr_push(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==5750:
        return memory(o,5751,3,F_FRAME,0,get(o,F_TOP),256)
    if phase==5751:
        return repr_allocate(o,5752,256)
    if phase==5752:
        ptr=get(o,FEEDBACK)
        if ptr==0:
            return quarantine(o,w,5752)
        put(o,F_NEW_NODE,ptr)
        depth=get(o,F_FRAME+8)
        zero(o,F_FRAME,256)
        put(o,F_FRAME,get(o,F_TOP))
        put(o,F_FRAME+8,depth+1)
        put(o,F_FRAME+48,1)
        put(o,F_FRAME+128,1)
        return memory(o,5753,0,get(o,F_ROW),3,F_FRAME+24,24)
    if phase==5753:
        if get(o,F_FRAME+24)==0 or (get(o,F_FRAME+32)==0 and get(o,F_FRAME+40)==0):
            return quarantine(o,w,5753)
        zero(o,F_TRANSFER,24)
        return memory(o,5754,3,F_TRANSFER,0,get(o,F_ROW),24)
    if phase==5754:
        put(o,F_TOP,get(o,F_NEW_NODE))
        put(o,F_NEW_NODE,0)
        return again(o,5600)
    return quarantine(o,w,phase)

def repr_pop(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==5800:
        if get(o,F_FRAME+96)!=0:
            return repr_free(o,5801,get(o,F_FRAME+96))
        return again(o,5802)
    if phase==5801:
        put(o,F_FRAME+96,0)
        put(o,F_FRAME+104,0)
        return again(o,5802)
    if phase==5802:
        if get(o,F_FRAME+48)!=0:
            return drop_value(o,w,5803,F_FRAME+24)
        return again(o,5804)
    if phase==5803:
        if cleared(o,F_FRAME+24)==0 or get(o,VALUE_PENDING)!=0:
            return quarantine(o,w,5803)
        return again(o,5804)
    if phase==5804:
        put(o,F_PARENT,get(o,F_FRAME))
        return repr_free(o,5805,get(o,F_TOP))
    if phase==5805:
        put(o,F_TOP,get(o,F_PARENT))
        if get(o,F_PARENT)==0:
            zero(o,F_FRAME,256)
            return again(o,5900)
        return memory(o,5806,0,get(o,F_PARENT),3,F_FRAME,256)
    if phase==5806:
        return again(o,get(o,F_FRAME+16))
    return quarantine(o,w,phase)

def repr_finish(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==5900:
        return repr_allocate(o,5901,128+get(o,F_LENGTH))
    if phase==5901:
        ptr=get(o,FEEDBACK)
        if ptr==0:
            return quarantine(o,w,5901)
        put(o,F_SCALAR,ptr)
        request(o,D_QUERY,2)
        put(o,RQ+96,get(o,F_LENGTH))
        put(o,RQ+104,4)
        return memory(o,5902,3,RQ,0,ptr,128)
    if phase==5902:
        if get(o,F_LENGTH)==0:
            return again(o,5903)
        return memory(o,5903,0,get(o,F_BUFFER),0,get(o,F_SCALAR)+128,get(o,F_LENGTH))
    if phase==5903:
        return invoke(o,5904,get(w,8),48,get(o,F_SCALAR),128+get(o,F_LENGTH),RP,RP_N,get(w,16),get(w,24))
    if phase==5904:
        if error_native_take(o,MESSAGE_VALUE)==0:
            return quarantine(o,w,5904)
        return repr_free(o,5905,get(o,F_SCALAR))
    if phase==5905:
        put(o,F_SCALAR,0)
        if get(o,F_BUFFER)==0:
            return again(o,5906)
        return repr_free(o,5906,get(o,F_BUFFER))
    if phase==5906:
        put(o,F_BUFFER,0)
        put(o,F_CAPACITY,0)
        put(o,F_LENGTH,0)
        return again(o,5440)
    return quarantine(o,w,phase)

def repr_literal(o:mutbuf,next:u64,word:u64,n:u64) -> u32:
    put(o,F_LITERAL,word)
    return repr_append(o,next,3,F_LITERAL,n)

def repr_append(o:mutbuf,next:u64,mask:u64,source:u64,n:u64) -> u32:
    put(o,F_NEXT,next)
    put(o,F_MASK,mask)
    put(o,F_SOURCE,source)
    put(o,F_COUNT,n)
    return again(o,5520)

def repr_allocate(o:mutbuf,next:u64,size:u64) -> u32:
    put(o,PHASE,next)
    put(o,0,size)
    return 6

def repr_free(o:mutbuf,next:u64,ptr:u64) -> u32:
    put(o,PHASE,next)
    put(o,0,ptr)
    return 7
'''
