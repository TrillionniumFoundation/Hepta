"""Native SHA of complete retained program bytes, followed by a real Value.

The single call selector denotes only the fixed HIA SHA leaf. Input bytes,
the original record, each complete SHA request and persisted SHA state are
captured before consumption. The result is an actual native string Value;
neither the host nor a caller supplies a digest or object capability.
"""
import ast

C=dict(
 HDS_CALL=76,HDS_PHASE=9504,HDS_SEQUENCE=9512,HDS_BLOCK=9520,
 HDS_INPUT=9528,HDS_INPUT_N=9536,HDS_WORK=9544,HDS_OUTPUT=9552,
 HDS_CURSOR=9560,HDS_CHUNK=9568,HDS_PENDING=9576,HDS_CALL_SEQUENCE=9584,
 HDS_COMPLETED=9592,HDS_RESUME=9600,HDS_RETURN=9608,HDS_RETURNED=9616,
 HDS_STARTED=9624,HDS_RESULT_ID=9632,HDS_HEX=9640,HDS_WIRE=9648,
 HDS_CAPTURE=9664,HDS_SOURCE_COPY=9792,HDS_DIGEST_READY=9856,
 HDS_HEX_READY=9864,HDS_VALUE_COPY=9872,
)

SOURCE=r'''
def hds_again(o:mutbuf,phase:u64) -> u32:
    hput(o,HDS_PHASE,phase)
    return HMC_CONTINUE

def hds_source(o:mutbuf) -> bool:
    if hd_source(o)==False or hget(o,HD_READY)!=hget(o,HMC_SEQUENCE) or hget(o,HD_OPERATION)!=HP_ATTRIBUTE or hget(o,HD_CHOICE)>1:
        return False
    if hget(o,HD_BYTES_READY)!=1 or hget(o,HDS_SEQUENCE)!=hget(o,HMC_SEQUENCE) or hget(o,HMC_OBJECT_FINISHED)!=0:
        return False
    at=hget(o,HDS_BLOCK)
    if at<HMC_DATA or hspan(o,at,133712)==False:
        return False
    if hget(o,HDS_OUTPUT)!=at or hget(o,HDS_WORK)!=at+64 or hget(o,HDS_INPUT)!=at+2432 or hget(o,HDS_HEX)!=at+133520 or hget(o,HDS_WIRE)!=at+133648:
        return False
    if hget(o,HDS_SOURCE_COPY)!=hget(o,HD_BYTES) or hget(o,HDS_SOURCE_COPY+8)!=hget(o,HD_BYTES_N) or hget(o,HDS_SOURCE_COPY+16)!=hget(o,HD_BYTES_SHADOW):
        return False
    if hget(o,HDS_SOURCE_COPY+24)!=hget(o,HD_SEQUENCE) or hget(o,HDS_SOURCE_COPY+32)!=hget(o,HD_READY) or hget(o,HDS_SOURCE_COPY+40)!=hget(o,HD_IDENTIFIER):
        return False
    if hget(o,HDS_SOURCE_COPY+48)!=hget(o,HD_CHOICE) or hget(o,HDS_SOURCE_COPY+56)!=hget(o,HD_OPERATION):
        return False
    if hget(o,HDS_DIGEST_READY)!=0:
        if hget(o,HDS_DIGEST_READY)!=1:
            return False
        i=0
        while i<32:
            if byte(o,at+i)!=byte(o,at+32+i):
                return False
            i=i+1
    if hget(o,HDS_HEX_READY)!=0:
        if hget(o,HDS_HEX_READY)!=1:
            return False
        i=0
        while i<64:
            if byte(o,at+133520+i)!=byte(o,at+133584+i):
                return False
            i=i+1
    if hget(o,HDS_RESULT_ID)!=HMC_MAX:
        value=hp_slot(o,hget(o,HDS_RESULT_ID))
        if value==0:
            return False
        i=0
        while i<32:
            if byte(o,value+i)!=byte(o,HDS_VALUE_COPY+i):
                return False
            i=i+1
    return True

def hds_call_unchanged(o:mutbuf) -> bool:
    if hds_source(o)==False or hget(o,HDS_PHASE)!=hget(o,HDS_RESUME):
        return False
    seq=hget(o,HDS_CALL_SEQUENCE)
    if seq==0 or seq-1!=hget(o,HDS_COMPLETED):
        return False
    at=HDS_BLOCK
    copy=HDS_CAPTURE
    while at<=HDS_STARTED:
        if at!=HDS_PENDING and at!=HDS_RETURN and at!=HDS_RETURNED:
            if hget(o,at)!=hget(o,copy):
                return False
            copy=copy+8
        at=at+8
    n=hget(o,HDS_INPUT_N)
    source=hget(o,HDS_INPUT)
    if n==0 or n>65537:
        return False
    op=byte(o,source)
    if op>2 or (op!=1 and n!=1) or (op==1 and n!=hget(o,HDS_CHUNK)+1):
        return False
    i=0
    while i<n:
        if byte(o,source+i)!=byte(o,source+65544+i):
            return False
        i=i+1
    return True

def hds_enter(o:mutbuf) -> bool:
    if hget(o,HDS_PENDING)!=1 or hget(o,HDS_RETURNED)!=0 or hget(o,HDS_RETURN)!=HMC_MAX or hds_call_unchanged(o)==False:
        return False
    at=hget(o,HDS_WORK)
    i=0
    while i<1184:
        if byte(o,at+i)!=byte(o,at+1184+i):
            return False
        i=i+1
    hput(o,HDS_PENDING,2)
    return True

def hds_issue(o:mutbuf,op:u64,phase:u64) -> u32:
    if hds_source(o)==False or hget(o,HDS_PENDING)!=0 or hget(o,HV_PENDING)!=0:
        return hfail(o,39400)
    seq=hget(o,HDS_CALL_SEQUENCE)
    if seq!=hget(o,HDS_COMPLETED) or seq==HMC_MAX or op>2:
        return hfail(o,39401)
    at=hget(o,HDS_INPUT)
    n=1
    store(o,at,op)
    if op==1:
        cursor=hget(o,HDS_CURSOR)
        total=hget(o,HD_BYTES_N)
        if cursor>=total:
            return hfail(o,39402)
        take=total-cursor
        if take>65536:
            take=65536
        hwithin(o,at+1,hget(o,HD_BYTES)+cursor,take)
        hput(o,HDS_CHUNK,take)
        n=n+take
    hwithin(o,at+65544,at,n)
    hput(o,HDS_INPUT_N,n)
    hput(o,HDS_CALL_SEQUENCE,seq+1)
    hput(o,HDS_RESUME,phase)
    at=HDS_BLOCK
    copy=HDS_CAPTURE
    while at<=HDS_STARTED:
        if at!=HDS_PENDING and at!=HDS_RETURN and at!=HDS_RETURNED:
            hput(o,copy,hget(o,at))
            copy=copy+8
        at=at+8
    hput(o,HDS_RETURN,HMC_MAX)
    hput(o,HDS_RETURNED,0)
    hput(o,HDS_PENDING,1)
    return hds_again(o,phase)

def hds_complete(o:mutbuf,phase:u64) -> bool:
    expected=0
    if byte(o,hget(o,HDS_INPUT))==2:
        expected=32
    if hget(o,HDS_PENDING)!=2 or hget(o,HDS_RETURNED)!=1 or hget(o,HDS_RETURN)!=expected or hget(o,HDS_RESUME)!=phase or hds_call_unchanged(o)==False:
        hfail(o,39403)
        return False
    at=hget(o,HDS_WORK)
    hwithin(o,at+1184,at,1184)
    hput(o,HDS_STARTED,1)
    if expected==32:
        at=hget(o,HDS_OUTPUT)
        hwithin(o,at+32,at,32)
        hput(o,HDS_DIGEST_READY,1)
    hput(o,HDS_COMPLETED,hget(o,HDS_CALL_SEQUENCE))
    hput(o,HDS_PENDING,0)
    return True

def hds_start(o:mutbuf) -> u32:
    if hd_source(o)==False or hget(o,HD_READY)!=hget(o,HMC_SEQUENCE) or hget(o,HD_BYTES_READY)!=1 or hget(o,HD_OPERATION)!=HP_ATTRIBUTE or hget(o,HD_CHOICE)>1:
        return hfail(o,39404)
    if hget(o,HDS_SEQUENCE)==hget(o,HMC_SEQUENCE) or hget(o,HDS_PENDING)!=0 or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0:
        return hfail(o,39405)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
            return hfail(o,39406)
        i=i+32
    at=halloc(o,133712)
    if at==0:
        return HMC_RESIZE
    hzero(o,HDS_PHASE,HDS_VALUE_COPY+32-HDS_PHASE)
    hzero(o,at,2432)
    hput(o,HDS_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,HDS_BLOCK,at)
    hput(o,HDS_OUTPUT,at)
    hput(o,HDS_WORK,at+64)
    hput(o,HDS_INPUT,at+2432)
    hput(o,HDS_HEX,at+133520)
    hput(o,HDS_WIRE,at+133648)
    hput(o,HDS_RESULT_ID,HMC_MAX)
    hput(o,HDS_SOURCE_COPY,hget(o,HD_BYTES))
    hput(o,HDS_SOURCE_COPY+8,hget(o,HD_BYTES_N))
    hput(o,HDS_SOURCE_COPY+16,hget(o,HD_BYTES_SHADOW))
    hput(o,HDS_SOURCE_COPY+24,hget(o,HD_SEQUENCE))
    hput(o,HDS_SOURCE_COPY+32,hget(o,HD_READY))
    hput(o,HDS_SOURCE_COPY+40,hget(o,HD_IDENTIFIER))
    hput(o,HDS_SOURCE_COPY+48,hget(o,HD_CHOICE))
    hput(o,HDS_SOURCE_COPY+56,hget(o,HD_OPERATION))
    return hds_again(o,39410)

def hds_step(o:mutbuf) -> u32:
    phase=hget(o,HDS_PHASE)
    if phase==0:
        return hds_start(o)
    if hds_source(o)==False:
        return hfail(o,39407)
    if hget(o,HDS_PENDING)==1:
        if hds_call_unchanged(o)==False:
            return hfail(o,39408)
        return HDS_CALL
    if phase==39410:
        return hds_issue(o,0,39411)
    if phase==39411 or phase==39413 or phase==39415:
        if hds_complete(o,phase)==False:
            return HMC_BAD
        if phase==39413:
            hput(o,HDS_CURSOR,hget(o,HDS_CURSOR)+hget(o,HDS_CHUNK))
        if phase==39415:
            return hds_again(o,39420)
        return hds_again(o,39412)
    if phase==39412:
        if hget(o,HDS_CURSOR)==hget(o,HD_BYTES_N):
            return hds_issue(o,2,39415)
        return hds_issue(o,1,39413)
    if phase==39420:
        if hget(o,HDS_DIGEST_READY)!=1 or hget(o,HDS_CURSOR)!=hget(o,HD_BYTES_N):
            return hfail(o,39420)
        i=0
        at=hget(o,HDS_HEX)
        while i<32:
            value=byte(o,hget(o,HDS_OUTPUT)+i)
            high=value>>4
            low=value&15
            if high>=10:
                high=high+39
            if low>=10:
                low=low+39
            store(o,at+i*2,48+high)
            store(o,at+i*2+1,48+low)
            i=i+1
        hwithin(o,at+64,at,64)
        hput(o,HDS_HEX_READY,1)
        return hds_again(o,39421)
    if phase==39421:
        result=hv_issue(o,HV_Q6,2,0,0,0,4,0,hget(o,HDS_HEX),64,39422)
        if hget(o,HV_PENDING)==1:
            hput(o,HDS_PHASE,39422)
        return result
    if phase==39422:
        if hv_complete(o,phase)==False or hget(o,HV_STATUS)!=0 or hv_take_owned(o,HMC_TEMP)==False:
            return hfail(o,39422)
        return hds_again(o,39423)
    if phase==39423:
        identifier=hp_adopt(o,HMC_TEMP)
        if identifier==HMC_MAX:
            return HMC_RESIZE
        hput(o,HDS_RESULT_ID,identifier)
        hwithin(o,HDS_VALUE_COPY,hp_slot(o,identifier),32)
        return hds_again(o,39424)
    if phase==39424:
        if hget(o,HDS_PENDING)!=0 or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or hget(o,HMC_TEMP)!=0:
            return hfail(o,39424)
        work=hget(o,HDS_WORK)
        i=0
        while i<1184:
            if byte(o,work+i)!=byte(o,work+1184+i):
                return hfail(o,39425)
            i=i+1
        at=hget(o,HDS_WIRE)
        end=hw_u64(o,at,hget(o,HDS_RESULT_ID),hget(o,HMC_PROFILE))
        if end==0:
            return hfail(o,39426)
        hput(o,HMC_RESULT,at)
        hput(o,HMC_RESULT_N,end-at)
        hput(o,HMC_VALUE,hget(o,HDS_RESULT_ID))
        hput(o,HMC_OBJECT_OUTCOME,0)
        hput(o,HMC_OBJECT_CLASSIFICATION,0)
        hput(o,HMC_OBJECT_FINISHED,hget(o,HMC_SEQUENCE))
        hput(o,HD_PHASE,0)
        hput(o,HDS_PHASE,0)
        return 0
    return hfail(o,39499)
'''


def bind(source,common,protocol,pool,wire,record):
    names={'hd_source','hd_bytes_unchanged'}
    held=[n for n in ast.parse(record.SOURCE).body if isinstance(n,ast.FunctionDef)and n.name in names]
    assert {n.name for n in held}==names
    tree=ast.parse(source+'\n'+SOURCE+'\n'+pool.SOURCE+'\n'+wire.SOURCE)
    tree.body+=held
    constants={**record.C,**C}
    class Constants(ast.NodeTransformer):
        def visit_Name(self,node):
            if isinstance(node.ctx,ast.Load)and node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]),node)
            return node
    return protocol.bind(ast.unparse(ast.fix_missing_locations(Constants().visit(tree))),common)
