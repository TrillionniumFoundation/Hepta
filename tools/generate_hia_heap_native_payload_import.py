"""Import a real payload-kernel result through the fixed native Value owner.

The original payload packet, complete output allocation and complete workspace
remain bound to one original HP_PAYLOAD permission. Role 108 materializes the
old graph and adopts its root once. Role 109 exports that actual root twice,
compares the complete wires, and publishes the original [identifier, data]
wire in the same native call as its final custody checks.
"""
import ast

C = dict(
    PI_IMPORT=108, PI_EXPORT=109,
    PI_MAGIC_AT=4096, PI_PHASE=4104, PI_SEQUENCE=4112,
    PI_CUSTODY=4120, PI_SOURCE=4128, PI_SOURCE_N=4136,
    PI_SOURCE_COPY=4144, PI_INPUT=4152, PI_INPUT_N=4160,
    PI_INPUT_COPY=4168, PI_GRAPH=4176, PI_GRAPH_N=4184,
    PI_GRAPH_COPY=4192, PI_POOL_N=4200, PI_POOL_COPY=4208,
    PI_IDENTIFIER=4216, PI_ADOPTED=4224, PI_ADOPT_COPY=4232,
    PI_OLD_BUFFER=4264, PI_OLD_BUFFER_N=4272, PI_OLD_COPY=4280,
    PI_ALLOC_BASE=4288, PI_ALLOC_HEAD=4296, PI_ALLOC_N=4304,
    PI_WIRE=4312, PI_WIRE_N=4320, PI_WIRE_COPY=4328,
    PI_FIRST_EXPORT=4336, PI_FIRST_EXPORT_N=4344,
    PI_SYNTHETIC=4352, PI_SYNTHETIC_N=4360,
    PI_ENCODED=4368, PI_ENCODED_N=4376,
    PI_PACKET=4384, PI_PACKET_N=4392,
    PI_OUTPUT=4400, PI_OUTPUT_N=4408,
    PI_ARENA=4416, PI_ARENA_N=4424, PI_READY=4432,
    PI_HI_PHASE=5488,
    PI_HI_PENDING=5504, PI_HI_INPUT=5512, PI_HI_INPUT_N=5520,
    PI_HI_SNAPSHOT=5528, PI_HI_OUTPUT=5536, PI_HI_OUTPUT_N=5544,
    PI_HI_WORK=5552, PI_HI_WORK_N=5560,
    PI_HI_RETURN=5568, PI_HI_RETURNED=5576,
    PI_HI_SEQUENCE=5584, PI_HI_OUTER=5592, PI_HI_CAPTURE=5632,
    PI_CUSTODY_N=24576,
    PI_MAGIC=int.from_bytes(b'HIAPIC01','little'),
    PI_ENVELOPE_MAGIC=int.from_bytes(b'HIAPPQ01','little'),
    PI_RESULT_MAGIC=int.from_bytes(b'HIAPAL01','little'),
    PK_PHASE=9120, PK_SEQUENCE=9128, PK_MODE=9152,
    PK_PACKET=9224, PK_PACKET_N=9232, PK_PACKET_COPY=9240,
    PK_ENVELOPE=9280, PK_ENVELOPE_N=9288, PK_ENVELOPE_COPY=9296,
    PK_POOL_N=9328, PK_POOL_COPY=9336,
    PK_SYNTHETIC=9472, PK_SYNTHETIC_N=9480,
    PK_ENCODED=9488, PK_ENCODED_N=9496,
)

ENTRY_IMPORT = r'''
def payload_import(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o)<HMC_DATA or length(w)!=0:
        return HMC_BAD
    if hget(o,PI_MAGIC_AT)!=PI_MAGIC or hget(o,PI_SEQUENCE)!=hget(o,HMC_SEQUENCE):
        if length(s)<128:
            return hfail(o,47000)
        return pi_start(s,o)
    if hget(o,PI_PHASE)>2 or pi_check(s,o)==False:
        return hfail(o,47001)
    if length(s)==8:
        command=hword(s,0)
        entered=False
        if command==67:
            entered=hv_enter(o)
        elif command==69:
            entered=hg_enter(o,1)
        elif command==70:
            entered=hg_enter(o,2)
        if entered==False or pi_capture(o)==False:
            return hfail(o,47002)
        return 0
    result=pi_code(pi_import_step(o))
    if result==HMC_BAD:
        return result
    if pi_capture(o)==False:
        return hfail(o,47003)
    return result
'''

ENTRY_EXPORT = r'''
def payload_export(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o)<HMC_DATA or length(w)!=0:
        return HMC_BAD
    phase=hget(o,PI_PHASE)
    if phase<20 or phase>22 or pi_check(s,o)==False:
        return hfail(o,47004)
    if length(s)==8:
        command=hword(s,0)
        entered=False
        if command==67:
            entered=hv_enter(o)
        elif command==70:
            entered=hi_enter(o)
        if entered==False or pi_capture(o)==False:
            return hfail(o,47005)
        return 0
    result=pi_code(pi_export_step(o))
    if result==HMC_BAD or result==0:
        return result
    if pi_capture(o)==False:
        return hfail(o,47006)
    return result
'''

SOURCE = r'''
def pi_code(value:u32) -> u64:
    return value

def pi_equal(o:mutbuf,a:u64,b:u64,n:u64) -> bool:
    if hspan(o,a,n)==False or hspan(o,b,n)==False:
        return False
    i=0
    while n-i>=64:
        difference=(word_load(o,a+i+0)^word_load(o,b+i+0))|(word_load(o,a+i+8)^word_load(o,b+i+8))|(word_load(o,a+i+16)^word_load(o,b+i+16))|(word_load(o,a+i+24)^word_load(o,b+i+24))|(word_load(o,a+i+32)^word_load(o,b+i+32))|(word_load(o,a+i+40)^word_load(o,b+i+40))|(word_load(o,a+i+48)^word_load(o,b+i+48))|(word_load(o,a+i+56)^word_load(o,b+i+56))
        if difference!=0:
            return False
        i=i+64
    while i<n:
        if byte(o,a+i)!=byte(o,b+i):
            return False
        i=i+1
    return True

def pi_input_equal(s:readbuf,o:mutbuf,at:u64,n:u64) -> bool:
    if length(s)!=n or hspan(o,at,n)==False:
        return False
    i=0
    while n-i>=64:
        difference=(word_load(s,i+0)^word_load(o,at+i+0))|(word_load(s,i+8)^word_load(o,at+i+8))|(word_load(s,i+16)^word_load(o,at+i+16))|(word_load(s,i+24)^word_load(o,at+i+24))|(word_load(s,i+32)^word_load(o,at+i+32))|(word_load(s,i+40)^word_load(o,at+i+40))|(word_load(s,i+48)^word_load(o,at+i+48))|(word_load(s,i+56)^word_load(o,at+i+56))
        if difference!=0:
            return False
        i=i+64
    while i<n:
        if byte(s,i)!=byte(o,at+i):
            return False
        i=i+1
    return True

def pi_empty(o:mutbuf,at:u64,n:u64) -> bool:
    if hspan(o,at,n)==False:
        return False
    i=0
    while n-i>=64:
        difference=word_load(o,at+i+0)|word_load(o,at+i+8)|word_load(o,at+i+16)|word_load(o,at+i+24)|word_load(o,at+i+32)|word_load(o,at+i+40)|word_load(o,at+i+48)|word_load(o,at+i+56)
        if difference!=0:
            return False
        i=i+64
    while i<n:
        if byte(o,at+i)!=0:
            return False
        i=i+1
    return True

def pi_piece(o:mutbuf,source:u64,n:u64,destination:u64,compare:bool,skip:bool) -> u64:
    if destination==0 or hspan(o,source,n)==False or hspan(o,destination,n)==False:
        return 0
    if compare:
        if skip==False and pi_equal(o,source,destination,n)==False:
            return 0
    else:
        hwithin(o,destination,source,n)
    return destination+n

def pi_dynamic_equal(o:mutbuf,at:u64,copy:u64,n:u64) -> bool:
    if hspan(o,at,n)==False or hspan(o,copy,n)==False:
        return False
    changed=0
    size=0
    if hget(o,HG_FOREIGN)==2:
        changed=hget(o,HG_OUTPUT)
        size=hget(o,HG_OUTPUT_N)+hget(o,HG_WORK_N)
    elif hget(o,HI_PENDING)==2:
        changed=hget(o,HI_OUTPUT)
        size=hget(o,HI_OUTPUT_N)+hget(o,HI_WORK_N)
    if changed>=at and changed-at<n:
        prefix=changed-at
        if size>n-prefix:
            return False
        return pi_equal(o,at,copy,prefix) and pi_equal(o,changed+size,copy+prefix+size,n-prefix-size)
    return pi_equal(o,at,copy,n)

def pi_custody(o:mutbuf,compare:bool) -> bool:
    base=hget(o,PI_CUSTODY)
    if base<HMC_DATA or hspan(o,base,PI_CUSTODY_N)==False:
        return False
    at=pi_piece(o,HMC_MAGIC_AT,320,base,compare,False)
    at=pi_piece(o,HMC_RECEIPT_AT,128,at,compare,False)
    at=pi_piece(o,HMC_INPUT,312,at,compare,False)
    at=pi_piece(o,HMC_POOL,48,at,compare,False)
    at=pi_piece(o,HMC_ISSUED,128,at,compare,False)
    at=pi_piece(o,HV_STATE,HV_RETURN-HV_STATE,at,compare,False)
    at=pi_piece(o,HV_RETURN,16,at,compare,hget(o,HV_PENDING)==2)
    at=pi_piece(o,HV_RETURNED+8,1984-HV_RETURNED-8,at,compare,False)
    at=pi_piece(o,HMC_TEMP,568,at,compare,False)
    at=pi_piece(o,PI_MAGIC_AT,HI_RETURN-PI_MAGIC_AT,at,compare,False)
    at=pi_piece(o,HI_RETURN,16,at,compare,hget(o,HI_PENDING)==2)
    at=pi_piece(o,HI_RETURNED+8,6144-HI_RETURNED-8,at,compare,False)
    at=pi_piece(o,HG_PHASE,HG_RETURN-HG_PHASE,at,compare,False)
    at=pi_piece(o,HG_RETURN,16,at,compare,hget(o,HG_FOREIGN)==2)
    at=pi_piece(o,HG_RETURNED+8,6944-HG_RETURNED-8,at,compare,False)
    at=pi_piece(o,HE_PHASE,192,at,compare,False)
    at=pi_piece(o,PK_PHASE,1120,at,compare,False)
    at=pi_piece(o,HMC_VALUE_REPLY,HV_REPLY_BYTES,at,compare,hget(o,HV_PENDING)==2)
    if at==0 or at>base+PI_CUSTODY_N:
        return False
    old=hget(o,PI_OLD_BUFFER)
    n=hget(o,PI_OLD_BUFFER_N)
    held=hget(o,PI_OLD_COPY)
    if n!=0:
        if old<HMC_DATA or held<HMC_DATA or hspan(o,old,n)==False or hspan(o,held,n)==False:
            return False
        if compare:
            if pi_equal(o,old,held,n)==False:
                return False
        else:
            hwithin(o,held,old,n)
    row=hget(o,PI_ALLOC_HEAD)
    count=hget(o,PI_ALLOC_N)
    end=hget(o,HMC_DATA_NEXT)
    while count!=0:
        if row<hget(o,PI_ALLOC_BASE) or row>=end or hspan(o,row,64)==False or pi_equal(o,row,row+32,32)==False:
            return False
        next=hget(o,row)
        source=hget(o,row+8)
        n=hget(o,row+16)
        stop=hget(o,row+24)
        if source!=row+64 or n%8!=0 or n>(HMC_MAX-source)//2 or stop!=source+n*2 or stop!=end:
            return False
        if compare:
            if pi_dynamic_equal(o,source,source+n,n)==False:
                return False
        else:
            hwithin(o,source+n,source,n)
        end=row
        row=next
        count=count-1
    return row==0 and end==hget(o,PI_ALLOC_BASE)

def pi_capture(o:mutbuf) -> bool:
    return pi_custody(o,False)

def halloc(o:mutbuf,n:u64) -> u64:
    if hget(o,PI_MAGIC_AT)!=PI_MAGIC or hget(o,PI_SEQUENCE)!=hget(o,HMC_SEQUENCE):
        return pi_alloc_raw(o,n)
    if n>9223372036854775768:
        return 0
    n=(n+7)&18446744073709551608
    at=pi_alloc_raw(o,64+n*2)
    if at==0:
        return 0
    hput(o,at,hget(o,PI_ALLOC_HEAD))
    hput(o,at+8,at+64)
    hput(o,at+16,n)
    hput(o,at+24,at+64+n*2)
    hwithin(o,at+32,at,32)
    hput(o,PI_ALLOC_HEAD,at)
    hput(o,PI_ALLOC_N,hget(o,PI_ALLOC_N)+1)
    return at+64

def pi_sum(a:u64,b:u64) -> u64:
    if a==0 or b>HMC_MAX-a:
        return 0
    return a+b

def pi_header(o:mutbuf,source:u64,n:u64) -> bool:
    if source<HMC_DATA or n<128 or hspan(o,source,n)==False:
        return False
    if hget(o,source)!=PI_ENVELOPE_MAGIC or hget(o,source+8)!=0 or hget(o,source+16)!=0 or hget(o,source+48)!=hget(o,HMC_SEQUENCE):
        return False
    at=56
    while at<128:
        if hget(o,source+at)!=0:
            return False
        at=at+8
    pn=hget(o,source+24)
    on=hget(o,source+32)
    wn=hget(o,source+40)
    if pn<24 or on<32 or wn<112 or pn>n-128 or on>n-128-pn or wn!=n-128-pn-on:
        return False
    packet=source+128
    output=packet+pn
    work=output+on
    if hget(o,packet)!=5 or hget(o,packet+8)!=pn-16 or hget(o,packet+16)!=5 or hget(o,work+80)!=0:
        return False
    used=hget(o,work+104)
    if used<32 or used>on or hget(o,output)!=PI_RESULT_MAGIC or hget(o,output+24)!=0:
        return False
    sn=hget(o,output+8)
    en=hget(o,output+16)
    if sn<16 or en<16 or sn>used-32 or en!=used-32-sn:
        return False
    return True

def pi_source_views(o:mutbuf) -> bool:
    source=hget(o,PI_SOURCE)
    n=hget(o,PI_SOURCE_N)
    if pi_header(o,source,n)==False or pi_equal(o,source,hget(o,PI_SOURCE_COPY),n)==False:
        return False
    packet=source+128
    pn=hget(o,source+24)
    output=packet+pn
    on=hget(o,source+32)
    work=output+on
    sn=hget(o,output+8)
    en=hget(o,output+16)
    if hget(o,PI_PACKET)!=packet or hget(o,PI_PACKET_N)!=pn or hget(o,PI_OUTPUT)!=output or hget(o,PI_OUTPUT_N)!=on:
        return False
    if hget(o,PI_ARENA)!=work or hget(o,PI_ARENA_N)!=hget(o,source+40):
        return False
    if hget(o,PI_SYNTHETIC)!=output+32 or hget(o,PI_SYNTHETIC_N)!=sn or hget(o,PI_ENCODED)!=output+32+sn or hget(o,PI_ENCODED_N)!=en:
        return False
    envelope=hget(o,PK_ENVELOPE)
    if hget(o,PK_PHASE)!=30 or hget(o,PK_SEQUENCE)!=hget(o,PI_SEQUENCE) or hget(o,PK_MODE)!=HP_PAYLOAD or hget(o,PK_ENVELOPE_N)!=n:
        return False
    if pi_equal(o,source,envelope,n)==False or pi_equal(o,source,hget(o,PK_ENVELOPE_COPY),n)==False:
        return False
    if hget(o,PK_PACKET_N)!=pn or pi_equal(o,packet,hget(o,PK_PACKET),pn)==False or pi_equal(o,packet,hget(o,PK_PACKET_COPY),pn)==False:
        return False
    if hget(o,PK_SYNTHETIC)!=0 or hget(o,PK_SYNTHETIC_N)!=0 or hget(o,PK_ENCODED)!=0 or hget(o,PK_ENCODED_N)!=0:
        if hget(o,PK_SYNTHETIC)!=envelope+128+pn+32 or hget(o,PK_SYNTHETIC_N)!=sn or hget(o,PK_ENCODED)!=envelope+128+pn+32+sn or hget(o,PK_ENCODED_N)!=en:
            return False
    input=hget(o,PI_INPUT)
    inn=hget(o,PI_INPUT_N)
    if hget(o,HMC_INPUT)!=input or hget(o,HMC_INPUT_N)!=inn or pi_equal(o,input,hget(o,PI_INPUT_COPY),inn)==False:
        return False
    graph=hget(o,PI_GRAPH)
    gn=hget(o,PI_GRAPH_N)
    if hget(o,HMC_ISSUED+40)!=graph or hget(o,HMC_ISSUED+48)!=gn or pi_equal(o,graph,hget(o,PI_GRAPH_COPY),gn)==False:
        return False
    count=hget(o,PI_POOL_N)
    adopted=hget(o,PI_ADOPTED)
    if adopted>1 or hget(o,HMC_POOL_N)!=count+adopted or count>576460752303423486 or hget(o,PK_POOL_N)!=count:
        return False
    if hp_held_count(o)==HMC_MAX or pi_equal(o,hget(o,HMC_POOL),hget(o,PI_POOL_COPY),count*32)==False:
        return False
    if pi_equal(o,hget(o,PK_POOL_COPY),hget(o,PI_POOL_COPY),count*32)==False:
        return False
    if adopted==1:
        at=hp_slot(o,hget(o,PI_IDENTIFIER))
        if hget(o,PI_IDENTIFIER)!=count or at==0 or pi_equal(o,at,PI_ADOPT_COPY,32)==False:
            return False
    return True

def pi_check(s:readbuf,o:mutbuf) -> bool:
    if hv_outer(o)==False or hget(o,PI_MAGIC_AT)!=PI_MAGIC or hget(o,PI_SEQUENCE)!=hget(o,HMC_SEQUENCE):
        return False
    if hget(o,HMC_PRIMITIVE)!=HP_PAYLOAD or hget(o,HMC_PROFILE)!=HMC_HEAP or hget(o,HMC_OBJECT_FINISHED)!=0:
        return False
    if hget(o,HMC_ROOT)==0 or hget(o,HMC_PID)==0 or pi_custody(o,True)==False or pi_source_views(o)==False:
        return False
    if length(s)!=8 and pi_input_equal(s,o,hget(o,PI_SOURCE),hget(o,PI_SOURCE_N))==False:
        return False
    return True

def pi_retired_graph(o:mutbuf) -> bool:
    if hget(o,HG_FOREIGN)!=0 or hget(o,HG_DEPTH)!=0:
        return False
    group=0
    while group<2:
        at=HG_GROUPS+group*HG_GROUP_BYTES
        count=hget(o,at+32)
        cap=hget(o,at+40)
        if count>384307168202282325 or (count!=0 and (cap<HMC_DATA or hspan(o,cap,count*48)==False)):
            return False
        i=0
        while i<count:
            if pi_empty(o,cap+i*48,32)==False:
                return False
            i=i+1
        group=group+1
    return hget(o,HE_DEPTH)==0

def pi_start(s:readbuf,o:mutbuf) -> u32:
    if hv_outer(o)==False or hget(o,HMC_PRIMITIVE)!=HP_PAYLOAD or hget(o,HMC_PROFILE)!=HMC_HEAP or hget(o,HMC_ROOT)==0 or hget(o,HMC_PID)==0:
        return hfail(o,47010)
    if hget(o,HMC_OBJECT_OUTCOME)!=HMC_MAX or hget(o,HMC_OBJECT_CLASSIFICATION)!=HMC_MAX:
        return hfail(o,47011)
    if hget(o,HMC_OBJECT_FINISHED)!=0 or hget(o,HMC_RESULT)!=0 or hget(o,HMC_RESULT_N)!=0 or hget(o,HMC_VALUE)!=0:
        return hfail(o,47011)
    if hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or pi_empty(o,HMC_TEMP,568)==False or pi_retired_graph(o)==False:
        return hfail(o,47012)
    if hget(o,HV_SEQUENCE)!=0 and hv_saved_reply(o)==False:
        return hfail(o,47013)
    at=8
    while at<40:
        if hget(o,HMC_ISSUED+at)!=0:
            return hfail(o,47014)
        at=at+8
    source=hget(o,PK_ENVELOPE)
    n=hget(o,PK_ENVELOPE_N)
    if pi_input_equal(s,o,source,n)==False or pi_header(o,source,n)==False or pi_equal(o,source,hget(o,PK_ENVELOPE_COPY),n)==False:
        return hfail(o,47015)
    input=hget(o,HMC_INPUT)
    inn=hget(o,HMC_INPUT_N)
    graph=hget(o,HMC_ISSUED+40)
    gn=hget(o,HMC_ISSUED+48)
    count=hget(o,HMC_POOL_N)
    old=hget(o,HV_BUFFER)
    oldn=hget(o,HV_CAPACITY)
    if (inn==0 and input!=0) or (inn!=0 and input<HMC_DATA) or hspan(o,input,inn)==False or graph<HMC_DATA or gn<16 or hspan(o,graph,gn)==False:
        return hfail(o,47016)
    if count>288230376151711743 or hp_held_count(o)==HMC_MAX or (oldn!=0 and old<HMC_DATA) or hspan(o,old,oldn)==False:
        return hfail(o,47017)
    total=pi_sum(PI_CUSTODY_N,n)
    total=pi_sum(total,n)
    total=pi_sum(total,inn)
    total=pi_sum(total,gn)
    total=pi_sum(total,count*32)
    total=pi_sum(total,oldn)
    if total==0:
        return hfail(o,47018)
    base=pi_alloc_raw(o,total)
    if base==0:
        return HMC_RESIZE
    hzero(o,PI_MAGIC_AT,6144-PI_MAGIC_AT)
    hput(o,PI_MAGIC_AT,PI_MAGIC)
    hput(o,PI_PHASE,1)
    hput(o,PI_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,PI_CUSTODY,base)
    at=base+PI_CUSTODY_N
    hput(o,PI_SOURCE,at)
    hput(o,PI_SOURCE_N,n)
    hcopy(s,o,at,0,n)
    hput(o,PI_SOURCE_COPY,at+n)
    hwithin(o,at+n,at,n)
    at=at+n*2
    hput(o,PI_INPUT,input)
    hput(o,PI_INPUT_N,inn)
    hput(o,PI_INPUT_COPY,at)
    hwithin(o,at,input,inn)
    at=at+inn
    hput(o,PI_GRAPH,graph)
    hput(o,PI_GRAPH_N,gn)
    hput(o,PI_GRAPH_COPY,at)
    hwithin(o,at,graph,gn)
    at=at+gn
    hput(o,PI_POOL_N,count)
    hput(o,PI_POOL_COPY,at)
    hwithin(o,at,hget(o,HMC_POOL),count*32)
    at=at+count*32
    hput(o,PI_OLD_BUFFER,old)
    hput(o,PI_OLD_BUFFER_N,oldn)
    hput(o,PI_OLD_COPY,at)
    hput(o,PI_ALLOC_BASE,hget(o,HMC_DATA_NEXT))
    source=hget(o,PI_SOURCE)
    pn=hget(o,source+24)
    output=source+128+pn
    on=hget(o,source+32)
    sn=hget(o,output+8)
    en=hget(o,output+16)
    hput(o,PI_PACKET,source+128)
    hput(o,PI_PACKET_N,pn)
    hput(o,PI_OUTPUT,output)
    hput(o,PI_OUTPUT_N,on)
    hput(o,PI_ARENA,output+on)
    hput(o,PI_ARENA_N,hget(o,source+40))
    hput(o,PI_SYNTHETIC,output+32)
    hput(o,PI_SYNTHETIC_N,sn)
    hput(o,PI_ENCODED,output+32+sn)
    hput(o,PI_ENCODED_N,en)
    hzero(o,HG_PHASE,800)
    hput(o,HG_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,HG_GROUPS+56,output+32)
    hput(o,HG_GROUPS+64,sn)
    hput(o,HG_GROUPS+HG_GROUP_BYTES+56,output+32+sn)
    hput(o,HG_GROUPS+HG_GROUP_BYTES+64,en)
    hput(o,HG_PHASE,33010)
    hzero(o,HE_PHASE,192)
    if pi_source_views(o)==False or pi_capture(o)==False:
        return hfail(o,47019)
    return HMC_CONTINUE

def hg_start(o:mutbuf) -> u32:
    return hfail(o,47020)

def pi_import_step(o:mutbuf) -> u32:
    if hget(o,PI_PHASE)==1:
        result=pi_code(hg_materialize(o))
        if result!=0:
            return result
        if hget(o,HG_READY)!=hget(o,PI_SEQUENCE) or hg_inputs_unchanged(o)==False:
            return hfail(o,47021)
        hput(o,PI_PHASE,2)
        return HMC_CONTINUE
    if hget(o,PI_PHASE)!=2 or hget(o,PI_ADOPTED)!=0 or hget(o,HMC_POOL_N)!=hget(o,PI_POOL_N):
        return hfail(o,47022)
    if hget(o,HMC_TEMP+24)!=1 or hget(o,HV_OWNED_REMAINING)!=0 or hget(o,HV_PENDING)!=0 or hget(o,HG_FOREIGN)!=0:
        return hfail(o,47023)
    hwithin(o,PI_ADOPT_COPY,HMC_TEMP,32)
    identifier=hp_adopt(o,HMC_TEMP)
    if identifier==HMC_MAX:
        return HMC_RESIZE
    if identifier!=hget(o,PI_POOL_N):
        return hfail(o,47024)
    hput(o,PI_IDENTIFIER,identifier)
    hput(o,PI_ADOPTED,1)
    hput(o,PI_PHASE,20)
    return PI_EXPORT

def he_source_unchanged(o:mutbuf) -> bool:
    if hv_outer(o)==False or hget(o,HE_SEQUENCE)!=hget(o,HMC_SEQUENCE):
        return False
    if hget(o,HE_IDENTIFIER)!=hget(o,PI_IDENTIFIER) or hget(o,HE_BINDINGS)!=0 or hget(o,HE_PROFILE)!=HMC_HEAP:
        return False
    at=hp_slot(o,hget(o,PI_IDENTIFIER))
    return at!=0 and pi_equal(o,at,HE_ROOT_COPY,32) and pi_equal(o,at,PI_ADOPT_COPY,32)

def he_start(o:mutbuf) -> u32:
    if hv_outer(o)==False or hget(o,HE_SEQUENCE)==hget(o,HMC_SEQUENCE) or hget(o,HV_PENDING)!=0 or hget(o,HI_PENDING)!=0:
        return hfail(o,47025)
    at=hp_slot(o,hget(o,PI_IDENTIFIER))
    if at==0 or pi_equal(o,at,PI_ADOPT_COPY,32)==False or pi_empty(o,HMC_TEMP,512)==False:
        return hfail(o,47026)
    hzero(o,HE_PHASE,192)
    hput(o,HE_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,HE_IDENTIFIER,hget(o,PI_IDENTIFIER))
    hput(o,HE_PROFILE,HMC_HEAP)
    hwithin(o,HE_ROOT_COPY,at,32)
    return he_again(o,34000)

def pi_wire_build(o:mutbuf,destination:u64) -> u64:
    raw=hget(o,HE_OUTPUT)
    n=hget(o,HE_USED)
    if n<16 or hspan(o,raw,n)==False or hspan(o,destination,n+49)==False:
        return 0
    hput(o,destination,5)
    hput(o,destination+16,2)
    at=hw_u64(o,destination+24,hget(o,PI_IDENTIFIER),HMC_HEAP)
    if at==0:
        return 0
    hwithin(o,at,raw,n)
    hput(o,destination+8,at+n-destination-16)
    return at+n-destination

def pi_final(o:mutbuf) -> u32:
    if hget(o,PI_ADOPTED)!=1 or hget(o,HG_READY)!=hget(o,PI_SEQUENCE) or hget(o,HE_READY)!=hget(o,PI_SEQUENCE):
        return hfail(o,47030)
    if hg_inputs_unchanged(o)==False or he_source_unchanged(o)==False or hget(o,HE_DEPTH)!=0 or hget(o,HG_DEPTH)!=0:
        return hfail(o,47031)
    if hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or hget(o,HI_PENDING)!=0 or hget(o,HG_FOREIGN)!=0 or hv_saved_reply(o)==False:
        return hfail(o,47032)
    if pi_empty(o,HMC_TEMP,568)==False or hget(o,HE_USED)!=hget(o,PI_FIRST_EXPORT_N) or pi_equal(o,hget(o,HE_OUTPUT),hget(o,PI_FIRST_EXPORT),hget(o,HE_USED))==False:
        return hfail(o,47033)
    n=pi_wire_build(o,hget(o,PI_WIRE_COPY))
    if n==0 or n!=hget(o,PI_WIRE_N) or pi_equal(o,hget(o,PI_WIRE),hget(o,PI_WIRE_COPY),n)==False:
        return hfail(o,47034)
    if pi_source_views(o)==False:
        return hfail(o,47035)
    hput(o,HMC_VALUE,hget(o,PI_IDENTIFIER))
    hput(o,HMC_RESULT,hget(o,PI_WIRE))
    hput(o,HMC_RESULT_N,n)
    hput(o,HMC_OBJECT_OUTCOME,0)
    hput(o,HMC_OBJECT_CLASSIFICATION,0)
    hput(o,HMC_OBJECT_FINISHED,hget(o,PI_SEQUENCE))
    hput(o,PI_READY,hget(o,PI_SEQUENCE))
    hput(o,PI_PHASE,90)
    return 0

def pi_export_step(o:mutbuf) -> u32:
    phase=hget(o,PI_PHASE)
    if phase==22:
        return pi_final(o)
    result=he_step(o)
    if result!=0:
        return result
    if hget(o,HE_READY)!=hget(o,PI_SEQUENCE) or he_source_unchanged(o)==False or hget(o,HV_PENDING)!=0 or hget(o,HI_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0:
        return hfail(o,47036)
    if phase==20:
        hput(o,PI_FIRST_EXPORT,hget(o,HE_OUTPUT))
        hput(o,PI_FIRST_EXPORT_N,hget(o,HE_USED))
        hzero(o,HE_PHASE,192)
        hput(o,PI_PHASE,21)
        return HMC_CONTINUE
    if phase!=21 or hget(o,HE_USED)!=hget(o,PI_FIRST_EXPORT_N) or pi_equal(o,hget(o,HE_OUTPUT),hget(o,PI_FIRST_EXPORT),hget(o,HE_USED))==False:
        return hfail(o,47037)
    n=hget(o,HE_USED)
    if n>9223372036854775758:
        return hfail(o,47038)
    at=halloc(o,(n+49)*2)
    if at==0:
        return HMC_RESIZE
    hput(o,PI_WIRE,at)
    hput(o,PI_WIRE_COPY,at+n+49)
    used=pi_wire_build(o,at)
    if used==0:
        return hfail(o,47039)
    hput(o,PI_WIRE_N,used)
    hput(o,PI_PHASE,22)
    return HMC_CONTINUE
'''


def _compact_fixed_integer_guards(tree):
    """Combine only total, side-effect-free u64 comparisons.

    All memory reads in a combined predicate have literal offsets inside the
    mandatory fixed state header. Dynamic pointer reads and division by a
    variable retain their original short-circuit evaluation.
    """
    for function in tree.body:
        integers = {arg.arg for arg in function.args.args
                    if isinstance(arg.annotation, ast.Name) and arg.annotation.id == 'u64'}
        def integer(node):
            if isinstance(node, ast.Constant):
                return type(node.value) is int and 0 <= node.value < 2 ** 64
            if isinstance(node, ast.Name):
                return node.id in integers
            if isinstance(node, ast.Call):
                return (isinstance(node.func, ast.Name) and node.func.id == 'hget'
                        and len(node.args) == 2 and isinstance(node.args[1], ast.Constant)
                        and type(node.args[1].value) is int and 0 <= node.args[1].value <= 32760)
            if isinstance(node, ast.BinOp):
                if isinstance(node.op, (ast.FloorDiv, ast.Mod)):
                    if not isinstance(node.right, ast.Constant) or type(node.right.value) is not int or node.right.value <= 0:
                        return False
                return integer(node.left) and integer(node.right)
            return False
        changed = True
        while changed:
            changed = False
            for node in ast.walk(function):
                if (isinstance(node, ast.Assign) and len(node.targets) == 1
                        and isinstance(node.targets[0], ast.Name) and integer(node.value)
                        and node.targets[0].id not in integers):
                    integers.add(node.targets[0].id)
                    changed = True
        class Compact(ast.NodeTransformer):
            def visit_BoolOp(self, node):
                node = self.generic_visit(node)
                expected = ast.NotEq if isinstance(node.op, ast.Or) else ast.Eq
                def eligible(value):
                    return (isinstance(value, ast.Compare) and len(value.ops) == 1
                            and isinstance(value.ops[0], expected) and len(value.comparators) == 1
                            and integer(value.left) and integer(value.comparators[0]))
                result = []
                run = []
                def flush():
                    if len(run) < 2:
                        result.extend(run)
                    else:
                        parts = [ast.BinOp(left=value.left, op=ast.BitXor(),
                                           right=value.comparators[0]) for value in run]
                        combined = parts[0]
                        for part in parts[1:]:
                            combined = ast.BinOp(left=combined, op=ast.BitOr(), right=part)
                        result.append(ast.Compare(left=combined, ops=[expected()],
                                                  comparators=[ast.Constant(0)]))
                    run.clear()
                for value in node.values:
                    if eligible(value):
                        run.append(value)
                    else:
                        flush()
                        result.append(value)
                flush()
                return result[0] if len(result) == 1 else ast.BoolOp(op=node.op, values=result)
        Compact().visit(function)
    return tree


def source_program(role):
    from tools import generate_hia_heap_native_common as common
    from tools import generate_hia_heap_native_value_protocol as protocol
    from tools import generate_hia_heap_native_pool as pool
    from tools import generate_hia_heap_native_wire as wire
    from tools import generate_hia_heap_native_graph as graph
    from tools import generate_hia_heap_native_export as exporter
    from tools import generate_hia_heap_native_objects as objects
    if role not in ('import', 'export'):
        raise ValueError('unknown fixed payload continuation')
    entry = ENTRY_IMPORT if role == 'import' else ENTRY_EXPORT
    helper_tree = ast.parse(common.HELPERS)
    for node in helper_tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == 'halloc':
            node.name = 'pi_alloc_raw'
    integer_names = {'ho_room', 'hi_unchanged', 'hi_enter', 'hi_issue', 'hi_complete'}
    integer_nodes = [node for node in ast.parse(objects.SOURCE).body
                     if isinstance(node, ast.FunctionDef) and node.name in integer_names]
    assert {node.name for node in integer_nodes} == integer_names
    all_nodes = []
    for raw in (entry, graph.SOURCE, exporter.SOURCE, protocol.HELPERS,
                pool.SOURCE, wire.SOURCE):
        all_nodes.extend(ast.parse(raw).body)
    all_nodes.extend(integer_nodes)
    all_nodes.extend(helper_tree.body)
    replacements = {node.name: node for node in ast.parse(SOURCE).body}
    all_nodes = [replacements.pop(node.name, node) for node in all_nodes]
    all_nodes.extend(replacements.values())
    functions = {node.name: node for node in all_nodes}
    assert len(functions) == len(all_nodes)
    root = 'payload_import' if role == 'import' else 'payload_export'
    keep = {root}
    pending = [root]
    while pending:
        for node in ast.walk(functions[pending.pop()]):
            if isinstance(node, ast.Call):
                assert isinstance(node.func, ast.Name)
                name = node.func.id
                if name in functions and name not in keep:
                    keep.add(name)
                    pending.append(name)
    constants = {**common.C, **protocol.C, **graph.C, **exporter.C, **objects.C, **C}
    constants['HO_INTEGER_CALL'] = 70
    constants['HO_PHASE'] = C['PI_HI_PHASE']
    for name in ('PENDING', 'INPUT', 'INPUT_N', 'SNAPSHOT', 'OUTPUT', 'OUTPUT_N',
                 'WORK', 'WORK_N', 'RETURN', 'RETURNED', 'SEQUENCE', 'OUTER', 'CAPTURE'):
        constants['HI_' + name] = C['PI_HI_' + name]
    class Bind(ast.NodeTransformer):
        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load) and node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]), node)
            return node
    tree = ast.Module(body=[node for node in all_nodes if node.name in keep], type_ignores=[])
    bound = ast.fix_missing_locations(Bind().visit(tree))
    return ast.unparse(ast.fix_missing_locations(_compact_fixed_integer_guards(bound))) + '\n'


def _native_buffer_helpers(result, source):
    """Emit the existing v9 checked word and complete-range buffer operations.

    All callers use captured, validated internal ranges. The final HIA source
    contains these ordinary native instructions; no host callback or compiler
    extension is introduced.
    """
    names = [node.name for node in ast.parse(source).body]
    wanted = {'hget', 'hword', 'hput', 'hzero', 'hcopy', 'hwithin'}
    assert {'hget', 'hput'} <= set(names)
    for name in wanted & set(names):
        index = names.index(name)
        function = result['functions'][index]
        assert function['name'] == 'f' + str(index)
        parameters = function['params']
        arguments = [item['name'] for item in parameters]
        counter = len(arguments)
        operations = []
        def emit(op, args, result_type=None, attrs=None):
            nonlocal counter
            output = []
            value = None
            if result_type is not None:
                value = 'v' + str(counter)
                counter += 1
                output = [dict(name=value, type=result_type)]
            operations.append(dict(op=op, args=args, out=output, attrs=attrs or {}))
            return value
        def offset(value):
            return emit('int.cast', [value], 'usize', dict(mode='wrap'))
        if name in ('hget', 'hword'):
            answer = emit('buffer.load.u64.le', [arguments[0], offset(arguments[1])], 'u64')
        else:
            if name == 'hput':
                emit('buffer.store.u64.le', [arguments[0], offset(arguments[1]), arguments[2]])
            elif name == 'hzero':
                zero = emit('const', [], 'u8', dict(value=0))
                emit('buffer.fill_range', [arguments[0], offset(arguments[1]),
                                          offset(arguments[2]), zero])
            elif name == 'hcopy':
                emit('buffer.copy_range', [arguments[1], arguments[0],
                                          offset(arguments[2]), offset(arguments[3]),
                                          offset(arguments[4])])
            else:
                emit('buffer.move_within', [arguments[0], offset(arguments[1]),
                                           offset(arguments[2]), offset(arguments[3])])
            answer = emit('const', [], 'u64', dict(value=0))
        function['blocks'] = [dict(id='b0', params=[dict(p) for p in parameters],
                                   ops=operations, term=dict(op='ret', values=[answer]))]
    from hepta.hia_program import verify_program
    verify_program(result)
    return result


def program(role):
    from tools.generate_hia_program_llvm_common import document
    source = source_program(role)
    return _native_buffer_helpers(document(source, 'heap_native_payload_' + role), source)


def render(role):
    from tools.generate_hia_program_llvm_common import render_assembly
    return render_assembly(program(role))


if __name__ == '__main__':
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    for role in ('import', 'export'):
        (root / ('examples/hia_bootstrap/heap_native_payload_' + role + '.hepta')).write_text(render(role))
