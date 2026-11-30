"""Create the actual five-argument UnicodeEncodeError in the retained Value.

HIAHUX01 is a private receipt envelope from the fixed native Unicode-object
capture and payload reader. It holds every actual request/reply and the whole
copied canonical WTF8 string. The original hash permission and refusal remain
held while this role creates the exception. No public caller supplies this
envelope and no field is a callable address or a policy result.
"""
import ast

C=dict(HU_MAGIC=int.from_bytes(b'HIAHUX01','little'),
       HU_REQUEST=int.from_bytes(b'HIAHUQ01','little'),HU_REPLY=int.from_bytes(b'HIAHUR01','little'),
       HU_PHASE=4096,HU_SEQUENCE=4104,HU_SOURCE=4112,HU_SOURCE_N=4120,
       HU_BUFFER=4128,HU_ARGUMENT=4136,HU_RESULT=4144,HU_DROP=4152,
       HU_TEXT=4160,HU_TEXT_N=4168,HU_KIND=4176,HU_CAPTURE=4184,
       HU_RESULT_COPY=4192,HU_POOL_PREFIX=4224,HU_POOL_COUNT=4232,HU_DATA_NEXT=4240,
       HU_TEMP_COPY=4256,HU_SNAPSHOT_N=768,
       HU_UTF8=int.from_bytes(b'utf-8','little'),
       HU_REASON_N=len(b'surrogates not allowed'),
       HU_REASON0=int.from_bytes(b'surrogat','little'),
       HU_REASON1=int.from_bytes(b'es not a','little'),
       HU_REASON2=int.from_bytes(b'llowed','little'))

SOURCE=r'''
def hu_equal(o:mutbuf,left:u64,right:u64,n:u64) -> bool:
    if hspan(o,left,n)==False or hspan(o,right,n)==False:
        return False
    i=0
    while n-i>=8:
        if hget(o,left+i)!=hget(o,right+i):
            return False
        i=i+8
    while i<n:
        if byte(o,left+i)!=byte(o,right+i):
            return False
        i=i+1
    return True

def hu_request_zero(s:readbuf,at:u64,op:u64,cap:bool) -> bool:
    if hword(s,at+8)!=op:
        return False
    i=16
    while i<128:
        if (cap==False or i<24 or i>40) and hword(s,at+i)!=0:
            return False
        i=i+8
    return True

def hu_envelope(s:readbuf,o:mutbuf,w:mutbuf) -> bool:
    if length(s)<896 or hword(s,0)!=HU_MAGIC or hword(s,8)<1 or hword(s,8)>4 or hword(s,8)==3:
        return False
    n=hword(s,24)
    if n==0 or n!=length(s)-896 or hword(s,16)!=hget(o,HMC_SEQUENCE):
        return False
    at=32
    while at<128:
        if hword(s,at)!=0:
            return False
        at=at+8
    if hr_source(o,w)==False or hr_context_unchanged(o,w)==False or hget(o,HR_PHASE)!=38200:
        return False
    context=hget(o,HR_CONTEXT)
    if hget(o,HR_FREEZE_ACTIVE)!=0 or hget(o,HR_PAYLOAD)!=0 or hget(o,HR_PENDING)!=0 or hget(o,context+96)!=0 or hget(o,context+104)!=0 or hget(o,context+112)!=0:
        return False
    old=hget(o,HR_OUTPUT)+17044594
    if hget(o,old+8)!=1 or hget(o,old+64)!=5:
        return False
    if hword(s,128)!=HU_REQUEST or hu_request_zero(s,128,0,True)==False:
        return False
    slot=hp_slot(o,hget(o,HR_IDENTIFIER))
    if slot==0:
        return False
    i=0
    while i<24:
        if byte(s,128+24+i)!=byte(o,slot+i):
            return False
        i=i+1
    if hword(s,256)!=HU_REPLY or hword(s,264)!=0 or hword(s,272)==0 or hword(s,296)!=n or hword(s,320)!=5:
        return False
    if hword(s,304)!=0 or hword(s,312)!=0 or hword(s,360)!=0 or hword(s,368)!=0 or hword(s,376)!=0:
        return False
    at=72
    while at<=96:
        if hword(s,256+at)!=hget(o,old+at):
            return False
        at=at+8
    if hword(s,384)!=HR_PAYLOAD_REQUEST or hu_request_zero(s,384,6,True)==False:
        return False
    if hword(s,640)!=HR_PAYLOAD_REQUEST or hu_request_zero(s,640,3,True)==False:
        return False
    i=0
    while i<24:
        if byte(s,256+16+i)!=byte(s,384+24+i) or byte(s,256+16+i)!=byte(s,640+24+i):
            return False
        i=i+1
    if hword(s,512)!=HR_PAYLOAD_REPLY or hword(s,520)!=0 or hword(s,552)!=n or hword(s,576)==0:
        return False
    if hword(s,768)!=HR_PAYLOAD_REPLY or hword(s,776)!=0:
        return False
    return True

def hu_source(s:readbuf,o:mutbuf,w:mutbuf) -> bool:
    if hu_envelope(s,o,w)==False or hget(o,HU_SEQUENCE)!=hget(o,HMC_SEQUENCE):
        return False
    at=hget(o,HU_SOURCE)
    n=hget(o,HU_SOURCE_N)
    if at<HMC_DATA or n!=length(s) or hspan(o,at,n)==False:
        return False
    i=0
    while i<n:
        if (i<8 or i>=16) and byte(s,i)!=byte(o,at+i):
            return False
        i=i+1
    if hget(o,HU_CAPTURE)!=at+n or hspan(o,at+n,n)==False or hu_equal(o,at,at+n,n)==False:
        return False
    buffer=hget(o,HU_BUFFER)
    if buffer!=at+n*2 or hspan(o,buffer,HU_SNAPSHOT_N+128)==False:
        return False
    count=hget(o,HU_POOL_COUNT)
    prefix=hget(o,HU_POOL_PREFIX)
    if count>HMC_MAX//32 or prefix!=buffer+HU_SNAPSHOT_N+128:
        return False
    if hget(o,HU_DATA_NEXT)!=hget(o,HMC_DATA_NEXT):
        return False
    if hu_equal(o,hget(o,HMC_POOL),prefix,count*32)==False:
        return False
    if hu_equal(o,HMC_TEMP,HU_TEMP_COPY,HMC_TEMP_END-HMC_TEMP)==False:
        return False
    if hget(o,HU_RESULT_COPY)!=0:
        if hget(o,HU_RESULT)!=count or hget(o,HMC_POOL_N)!=count+1:
            return False
        slot=hp_slot(o,hget(o,HU_RESULT))
        if slot==0 or hu_equal(o,slot,HU_RESULT_COPY,32)==False:
            return False
    elif hget(o,HMC_POOL_N)!=count:
        return False
    return True

def hu_snapshot(o:mutbuf) -> u64:
    hput(o,HU_DATA_NEXT,hget(o,HMC_DATA_NEXT))
    hwithin(o,hget(o,HU_BUFFER),HU_PHASE,HU_SNAPSHOT_N)
    return 0

def hu_issue(s:readbuf,o:mutbuf,w:mutbuf,phase:u64,magic:u64,op:u64,a:u64,b:u64,arg0:u64,tail:u64,n:u64) -> u32:
    if hu_source(s,o,w)==False:
        return hfail(o,38501)
    result=hv_issue(o,magic,op,a,b,0,arg0,0,tail,n,phase)
    if hget(o,HV_PENDING)==1:
        hput(o,HU_PHASE,phase)
        hu_snapshot(o)
    return result

def hu_enter(s:readbuf,o:mutbuf,w:mutbuf) -> bool:
    return hu_source(s,o,w) and hu_equal(o,HU_PHASE,hget(o,HU_BUFFER),HU_SNAPSHOT_N) and hv_enter(o)

def hu_complete(s:readbuf,o:mutbuf,w:mutbuf,phase:u64) -> bool:
    return hu_source(s,o,w) and hu_equal(o,HU_PHASE,hget(o,HU_BUFFER),HU_SNAPSHOT_N) and hv_complete(o,phase)

def hu_owned(s:readbuf,o:mutbuf,w:mutbuf,phase:u64,slot:u64) -> bool:
    if hu_complete(s,o,w,phase)==False or hget(o,HV_STATUS)!=0 or hv_take_owned(o,slot)==False:
        return False
    hwithin(o,HU_TEMP_COPY+slot-HMC_TEMP,slot,32)
    return True

def hu_again(o:mutbuf,phase:u64) -> u32:
    hput(o,HU_PHASE,phase)
    hput(o,HU_DATA_NEXT,hget(o,HMC_DATA_NEXT))
    return HMC_CONTINUE

def hu_start(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if hu_envelope(s,o,w)==False or hget(o,HU_SEQUENCE)==hget(o,HMC_SEQUENCE) or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or hget(o,HMC_OBJECT_FINISHED)!=0:
        return hfail(o,38502)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
            return hfail(o,38503)
        i=i+32
    n=length(s)
    if n>(HMC_MAX-HU_SNAPSHOT_N-128)//2:
        return hfail(o,38504)
    total=n*2+HU_SNAPSHOT_N+128
    count=hget(o,HMC_POOL_N)
    if count>(HMC_MAX-total)//32 or hspan(o,hget(o,HMC_POOL),count*32)==False:
        return hfail(o,38505)
    at=halloc(o,total+count*32)
    if at==0:
        return HMC_RESIZE
    hzero(o,HU_PHASE,HU_SNAPSHOT_N)
    hput(o,HU_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,HU_SOURCE,at)
    hput(o,HU_SOURCE_N,n)
    hput(o,HU_CAPTURE,at+n)
    hput(o,HU_BUFFER,at+n*2)
    hput(o,HU_POOL_PREFIX,at+total)
    hput(o,HU_POOL_COUNT,count)
    hcopy(s,o,at,0,n)
    hwithin(o,at+n,at,n)
    hwithin(o,at+total,hget(o,HMC_POOL),count*32)
    hput(o,HU_RESULT,HMC_MAX)
    return hu_again(o,38510)

def hu_argument(o:mutbuf) -> bool:
    index=hget(o,HU_ARGUMENT)
    at=hget(o,HU_BUFFER)+HU_SNAPSHOT_N
    hzero(o,at,128)
    kind=4
    n=0
    if index==0:
        hput(o,at,HU_UTF8)
        n=5
    elif index==1:
        at=hget(o,HU_SOURCE)+896
        n=hget(o,HU_SOURCE_N)-896
    elif index==2 or index==3:
        old=hget(o,HR_OUTPUT)+17044594
        number=hget(o,old+80)
        if index==3:
            number=hget(o,old+88)
        end=hw_u64(o,at,number,HMC_STATIC)
        if end==0:
            return False
        at=at+16
        n=end-at
        kind=2
    elif index==4:
        hput(o,at,HU_REASON0)
        hput(o,at+8,HU_REASON1)
        hput(o,at+16,HU_REASON2)
        n=HU_REASON_N
    else:
        return False
    hput(o,HU_TEXT,at)
    hput(o,HU_TEXT_N,n)
    hput(o,HU_KIND,kind)
    return True

def hu_finish(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if hu_source(s,o,w)==False or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or hget(o,HU_ARGUMENT)!=5 or hget(o,HU_RESULT)==HMC_MAX or hget(o,HU_RESULT_COPY)==0:
        return hfail(o,38590)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
            return hfail(o,38591)
        i=i+32
    hput(o,HMC_RESULT,0)
    hput(o,HMC_RESULT_N,0)
    hput(o,HMC_VALUE,hget(o,HU_RESULT))
    hput(o,HMC_OBJECT_OUTCOME,1)
    hput(o,HMC_OBJECT_CLASSIFICATION,0)
    hput(o,HMC_OBJECT_FINISHED,hget(o,HMC_SEQUENCE))
    hput(o,HU_PHASE,0)
    return 0

def hu_step(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if hget(o,HMC_OBJECT_FINISHED)!=0:
        return hfail(o,38520)
    phase=hget(o,HU_PHASE)
    if phase==0:
        return hu_start(s,o,w)
    if hu_source(s,o,w)==False:
        return hfail(o,38521)
    if phase==38510:
        return hu_issue(s,o,w,38511,HV_Q11,98,0,0,44,0,0)
    if phase==38511:
        if hu_owned(s,o,w,phase,HMC_TEMP)==False:
            return hfail(o,38511)
        return hu_again(o,38512)
    if phase==38512:
        return hu_issue(s,o,w,38513,HV_Q7,3,0,0,0,0,0)
    if phase==38513:
        if hu_owned(s,o,w,phase,HMC_TEMP+32)==False:
            return hfail(o,38513)
        return hu_again(o,38530)
    if phase==38530:
        if hget(o,HU_ARGUMENT)==5:
            return hu_again(o,38540)
        if hu_argument(o)==False:
            return hfail(o,38530)
        return hu_again(o,38531)
    if phase==38531:
        return hu_issue(s,o,w,38532,HV_Q6,2,0,0,hget(o,HU_KIND),hget(o,HU_TEXT),hget(o,HU_TEXT_N))
    if phase==38532:
        slot=HMC_TEMP+64+hget(o,HU_ARGUMENT)*32
        if hu_owned(s,o,w,phase,slot)==False:
            return hfail(o,38532)
        return hu_again(o,38533)
    if phase==38533:
        return hu_issue(s,o,w,38534,HV_Q7,16,HMC_TEMP+32,HMC_TEMP+64+hget(o,HU_ARGUMENT)*32,0,0,0)
    if phase==38534:
        if hu_complete(s,o,w,phase)==False or hget(o,HV_STATUS)!=0:
            return hfail(o,38534)
        hput(o,HU_ARGUMENT,hget(o,HU_ARGUMENT)+1)
        return hu_again(o,38530)
    if phase==38540:
        return hu_issue(s,o,w,38541,HV_Q11,40,HMC_TEMP+32,0,0,0,0)
    if phase==38541:
        if hu_owned(s,o,w,phase,HMC_TEMP+224)==False:
            return hfail(o,38541)
        return hu_again(o,38542)
    if phase==38542:
        return hu_issue(s,o,w,38543,HV_Q11,75,HMC_TEMP,HMC_TEMP+224,0,0,0)
    if phase==38543:
        if hu_owned(s,o,w,phase,HMC_TEMP+256)==False:
            return hfail(o,38543)
        return hu_again(o,38544)
    if phase==38544:
        identifier=hp_adopt(o,HMC_TEMP+256)
        if identifier==HMC_MAX:
            return HMC_RESIZE
        hzero(o,HU_TEMP_COPY+256,32)
        hput(o,HU_RESULT,identifier)
        hwithin(o,HU_RESULT_COPY,hp_slot(o,identifier),32)
        hput(o,HU_DROP,HMC_TEMP)
        return hu_again(o,38560)
    if phase==38561:
        if hu_complete(s,o,w,phase)==False or hget(o,HV_KNOWN)!=1 or hget(o,HV_CONSUMED)!=1:
            return hfail(o,38561)
        at=hget(o,HU_DROP)
        hzero(o,at,32)
        hzero(o,HU_TEMP_COPY+at-HMC_TEMP,32)
        hput(o,HU_DROP,at+32)
        return hu_again(o,38560)
    if phase==38560:
        at=hget(o,HU_DROP)
        while at<HMC_TEMP_END:
            if hget(o,at+24)==1:
                hput(o,HU_DROP,at)
                return hu_issue(s,o,w,38561,HV_Q5,78,at,0,0,0,0)
            if hget(o,at)!=0 or hget(o,at+8)!=0 or hget(o,at+16)!=0 or hget(o,at+24)!=0:
                return hfail(o,38560)
            at=at+32
        return hu_again(o,38599)
    if phase==38599:
        return hu_finish(s,o,w)
    return hfail(o,38598)
'''


def bind(source,common,protocol,pool,wire,graph,hashing):
    chosen=[]
    for raw,names in((hashing.SOURCE,{'hr_front','hr_source','hr_error_unchanged','hr_layout','hr_bytes_unchanged','hr_context_unchanged','hr_payload_read_unchanged'}),
                      (graph.SOURCE,{'hg_group','hg_inputs_unchanged'})):
        nodes=[node for node in ast.parse(raw).body if isinstance(node,ast.FunctionDef)and node.name in names]
        assert{node.name for node in nodes}==names;chosen.extend(nodes)
    tree=ast.parse(source+'\n'+SOURCE+'\n'+pool.SOURCE+'\n'+wire.SOURCE);tree.body+=chosen
    constants={**graph.C,**hashing.C,**C}
    class Bind(ast.NodeTransformer):
        def visit_Name(self,node):
            if isinstance(node.ctx,ast.Load)and node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]),node)
            return node
    return protocol.bind(ast.unparse(ast.fix_missing_locations(Bind().visit(tree))),common)
