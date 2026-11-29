"""Exact retained typed wire from actual native Values and owned row receipts.

Traversal uses only the fixed Value transport. Dynamic frames retain real
capabilities; object identity facts come from the native metadata reply and
are used only to detect active cycles. Optional source bindings retain each
original atom in the same append-only pool. They never create a second Value
arena or reconstruct an object in a host runtime.
"""
import ast

C = dict(
    HE_PHASE=7168, HE_SEQUENCE=7176, HE_IDENTIFIER=7184,
    HE_STACK=7192, HE_STACK_CAP=7200, HE_DEPTH=7208,
    HE_OUTPUT=7216, HE_USED=7224, HE_CAPACITY=7232, HE_READY=7240,
    HE_BINDINGS=7248, HE_BIND_OUT=7256, HE_BIND_N=7264,
    HE_BIND_CAP=7272, HE_PROFILE=7280, HE_BIND_ID=7288,
    HE_ROOT_COPY=7328, HE_FRAME_BYTES=160,
)

SOURCE = r'''
def he_again(o:mutbuf,phase:u64) -> u32:
    hput(o,HE_PHASE,phase)
    return HMC_CONTINUE

def he_top(o:mutbuf) -> u64:
    n=hget(o,HE_DEPTH)
    cap=hget(o,HE_STACK_CAP)
    at=hget(o,HE_STACK)
    if n==0 or n>cap or cap>115292150460684697 or at<HMC_DATA or hspan(o,at,cap*HE_FRAME_BYTES)==False:
        return 0
    return at+(n-1)*HE_FRAME_BYTES

def he_source_unchanged(o:mutbuf) -> bool:
    if hv_outer(o)==False or hget(o,HE_SEQUENCE)!=hget(o,HMC_SEQUENCE):
        return False
    if hget(o,HE_IDENTIFIER)!=hget(o,HMC_ISSUED+8) or hget(o,HE_BINDINGS)!=hget(o,HMC_ISSUED+16) or hget(o,HE_PROFILE)!=hget(o,HMC_PROFILE):
        return False
    at=hp_slot(o,hget(o,HE_IDENTIFIER))
    if at==0:
        return False
    i=0
    while i<32:
        if byte(o,at+i)!=byte(o,HE_ROOT_COPY+i):
            return False
        i=i+1
    return True

def he_borrow(o:mutbuf,source:u64,destination:u64) -> bool:
    if source==0 or hspan(o,source,32)==False or hget(o,source)==0 or hget(o,source+24)!=1:
        return False
    if destination<HMC_TEMP or destination>=HMC_TEMP_END or destination%32!=0:
        return False
    if hget(o,destination+24)==2:
        i=0
        while i<24:
            if byte(o,source+i)!=byte(o,destination+i):
                return False
            i=i+1
        return True
    if hget(o,destination)!=0 or hget(o,destination+8)!=0 or hget(o,destination+16)!=0 or hget(o,destination+24)!=0:
        return False
    hwithin(o,destination,source,24)
    hput(o,destination+24,2)
    return True

def he_issue(o:mutbuf,phase:u64,magic:u64,op:u64,source:u64,arg0:u64,arg1:u64) -> u32:
    if he_borrow(o,source,HMC_TEMP)==False:
        return hfail(o,34001)
    result=hv_issue(o,magic,op,HMC_TEMP,0,0,arg0,arg1,0,0,phase)
    if hget(o,HV_PENDING)==1:
        hput(o,HE_PHASE,phase)
    return result

def he_complete(o:mutbuf,phase:u64) -> bool:
    if hv_complete(o,phase)==False or hget(o,HV_STATUS)!=0 or hget(o,HMC_TEMP+24)!=2:
        return False
    hzero(o,HMC_TEMP,32)
    return True

def he_push(o:mutbuf) -> bool:
    depth=hget(o,HE_DEPTH)
    cap=hget(o,HE_STACK_CAP)
    old=hget(o,HE_STACK)
    if hget(o,HMC_TEMP+24)!=1 or hget(o,HMC_TEMP)==0 or depth>cap:
        return False
    if cap==0 or depth==cap:
        more=16
        if cap!=0:
            if cap>57646075230342348:
                return False
            more=cap*2
        at=halloc(o,more*HE_FRAME_BYTES)
        if at==0:
            return False
        hzero(o,at,more*HE_FRAME_BYTES)
        if depth!=0:
            hwithin(o,at,old,depth*HE_FRAME_BYTES)
            hzero(o,old,depth*HE_FRAME_BYTES)
        hput(o,HE_STACK,at)
        hput(o,HE_STACK_CAP,more)
    at=hget(o,HE_STACK)+depth*HE_FRAME_BYTES
    hzero(o,at,HE_FRAME_BYTES)
    hwithin(o,at,HMC_TEMP,32)
    hzero(o,HMC_TEMP,32)
    hput(o,HE_DEPTH,depth+1)
    return True

def he_room(o:mutbuf,n:u64) -> u64:
    used=hget(o,HE_USED)
    cap=hget(o,HE_CAPACITY)
    old=hget(o,HE_OUTPUT)
    if used>cap or n>HMC_MAX-used:
        return 0
    need=used+n
    if cap<need:
        more=512
        if cap!=0:
            more=cap
        while more<need:
            if more>9223372036854775807:
                more=need
            else:
                more=more*2
        at=halloc(o,more)
        if at==0:
            return 0
        if used!=0:
            if old<HMC_DATA or hspan(o,old,used)==False:
                return 0
            hwithin(o,at,old,used)
        hput(o,HE_OUTPUT,at)
        hput(o,HE_CAPACITY,more)
    at=hget(o,HE_OUTPUT)
    if at<HMC_DATA or hspan(o,at+used,n)==False:
        return 0
    return at+used

def he_binding(o:mutbuf,offset:u64,identifier:u64) -> bool:
    n=hget(o,HE_BIND_N)
    cap=hget(o,HE_BIND_CAP)
    old=hget(o,HE_BIND_OUT)
    if n>cap or cap>576460752303423487:
        return False
    if n==cap:
        more=16
        if cap!=0:
            more=cap*2
        at=halloc(o,more*16)
        if at==0:
            return False
        if n!=0:
            hwithin(o,at,old,n*16)
        hput(o,HE_BIND_OUT,at)
        hput(o,HE_BIND_CAP,more)
    at=hget(o,HE_BIND_OUT)+n*16
    hput(o,at,offset)
    hput(o,at+8,identifier)
    hput(o,HE_BIND_N,n+1)
    return True

def he_start(o:mutbuf) -> u32:
    if hv_outer(o)==False or hget(o,HE_SEQUENCE)==hget(o,HMC_SEQUENCE) or hget(o,HV_PENDING)!=0 or hget(o,HI_PENDING)!=0:
        return hfail(o,34002)
    identifier=hget(o,HMC_ISSUED+8)
    at=hp_slot(o,identifier)
    bindings=hget(o,HMC_ISSUED+16)
    profile=hget(o,HMC_PROFILE)
    if at==0 or bindings>1 or profile<1 or profile>4 or (bindings==1 and profile!=HMC_PAYLOAD):
        return hfail(o,34003)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
            return hfail(o,34004)
        i=i+32
    hzero(o,HE_PHASE,HE_ROOT_COPY+32-HE_PHASE)
    hput(o,HE_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,HE_IDENTIFIER,identifier)
    hput(o,HE_BINDINGS,bindings)
    hput(o,HE_PROFILE,profile)
    hwithin(o,HE_ROOT_COPY,at,32)
    return he_again(o,34000)

def he_metadata(o:mutbuf) -> u32:
    at=he_top(o)
    if at==0:
        return hfail(o,34005)
    if he_complete(o,34011)==False:
        return hfail(o,34006)
    kind=hget(o,HMC_VALUE_REPLY+16)
    hput(o,at+32,kind)
    hput(o,at+40,hget(o,HMC_VALUE_REPLY+48))
    hput(o,at+104,hget(o,HMC_VALUE_REPLY+72))
    hput(o,at+128,hget(o,HMC_VALUE_REPLY+104))
    hput(o,at+136,hget(o,HMC_VALUE_REPLY+112))
    if kind==5 or kind==6 or kind==11:
        depth=hget(o,HE_DEPTH)
        i=0
        while i+1<depth:
            prior=hget(o,HE_STACK)+i*HE_FRAME_BYTES
            if hget(o,prior+128)==hget(o,at+128) and hget(o,prior+136)==hget(o,at+136):
                return hfail(o,34007)
            i=i+1
        return he_again(o,34012)
    if kind==0:
        return he_again(o,34060)
    if kind==1 or kind==2 or kind==3 or kind==4:
        if kind==3 and hget(o,HE_PROFILE)==HMC_HEAP:
            return hfail(o,34008)
        return he_again(o,34020)
    if hget(o,HE_PROFILE)==HMC_HEAP or hget(o,HE_BINDINGS)!=0:
        return hfail(o,34009)
    return he_again(o,34060)

def he_walk(o:mutbuf) -> u32:
    frame=he_top(o)
    if frame==0:
        if hget(o,HE_DEPTH)==0:
            return he_again(o,34990)
        return hfail(o,34010)
    state=hget(o,frame+144)
    if state==0:
        return he_issue(o,34011,HV_Q6,7,frame,0,0)
    if state==2:
        index=hget(o,frame+56)
        count=hget(o,frame+40)
        if index>count:
            return hfail(o,34013)
        if index==count:
            offset=hget(o,frame+48)
            used=hget(o,HE_USED)
            if used<offset or used-offset<24:
                return hfail(o,34014)
            hput(o,hget(o,HE_OUTPUT)+offset+8,used-offset-16)
            return he_again(o,34090)
        return he_issue(o,34031,HV_Q1,23,frame,index,1)
    if state==3:
        if hget(o,frame+64+24)!=1 or hget(o,HMC_TEMP+24)!=0:
            return hfail(o,34015)
        hwithin(o,HMC_TEMP,frame+64,32)
        hzero(o,frame+64,32)
        hput(o,frame+144,4)
        return he_again(o,34003)
    if state==4:
        hput(o,frame+56,hget(o,frame+56)+1)
        hput(o,frame+144,2)
        return HMC_CONTINUE
    return hfail(o,34016)

def he_raw(o:mutbuf) -> u32:
    frame=he_top(o)
    n=hget(o,frame+104)
    at=hget(o,frame+112)
    if frame==0 or at>n or n>HMC_MAX-16:
        return hfail(o,34020)
    if hget(o,frame+96)==0:
        raw=halloc(o,n+16)
        if raw==0:
            return HMC_RESIZE
        hput(o,frame+96,raw)
    if at==n:
        kind=hget(o,frame+32)
        if kind==2 and hget(o,HE_PROFILE)==HMC_HEAP:
            return he_again(o,34040)
        if kind==3 and hget(o,frame+152)==0:
            return he_again(o,34050)
        return he_again(o,34060)
    take=n-at
    if take>8192:
        take=8192
    hput(o,frame+120,take)
    source=frame
    if hget(o,frame+152)==1:
        source=frame+64
    return he_issue(o,34021,HV_Q6,19,source,at,take)

def he_float(o:mutbuf) -> u32:
    frame=he_top(o)
    if frame==0 or hget(o,frame+104)!=8:
        return hfail(o,34050)
    bits=hget(o,hget(o,frame+96))
    if ((bits>>52)&2047)!=2047:
        return he_issue(o,34051,HV_Q7,18,frame,0,0)
    raw=hget(o,frame+96)
    n=3
    if (bits&4503599627370495)!=0:
        store(o,raw,110)
        store(o,raw+1,97)
        store(o,raw+2,110)
    else:
        if (bits>>63)!=0:
            store(o,raw,45)
            raw=raw+1
            n=4
        store(o,raw,105)
        store(o,raw+1,110)
        store(o,raw+2,102)
    hput(o,frame+104,n)
    hput(o,frame+152,2)
    return he_again(o,34060)

def he_emit(o:mutbuf) -> u32:
    frame=he_top(o)
    if frame==0:
        return hfail(o,34060)
    kind=hget(o,frame+32)
    n=hget(o,frame+104)
    raw=hget(o,frame+96)
    tag=kind
    if kind>4:
        tag=7
        n=0
    if kind==0:
        n=0
    if kind==1 and (n!=1 or byte(o,raw)>1):
        return hfail(o,34061)
    if n>HMC_MAX-16 or (n!=0 and (raw<HMC_DATA or hspan(o,raw,n)==False)):
        return hfail(o,34062)
    at=he_room(o,n+16)
    if at==0:
        return HMC_RESIZE
    hput(o,frame+48,hget(o,HE_USED))
    hput(o,at,tag)
    hput(o,at+8,n)
    if n!=0:
        hwithin(o,at+16,raw,n)
    hput(o,HE_USED,hget(o,HE_USED)+n+16)
    if hget(o,frame+152)==1:
        return he_again(o,34085)
    return he_again(o,34080)

def he_drop(o:mutbuf,slot:u64,phase:u64) -> u32:
    if hget(o,HMC_TEMP+24)==0:
        if slot==0 or hget(o,slot+24)!=1:
            return hfail(o,34090)
        hwithin(o,HMC_TEMP,slot,32)
        hzero(o,slot,32)
    elif hget(o,HMC_TEMP+24)!=1:
        return hfail(o,34091)
    result=hv_issue(o,HV_Q5,78,HMC_TEMP,0,0,0,0,0,0,phase)
    if hget(o,HV_PENDING)==1:
        hput(o,HE_PHASE,phase)
    return result

def he_drop_complete(o:mutbuf,phase:u64) -> bool:
    if hv_complete(o,phase)==False or hget(o,HV_KNOWN)!=1 or hget(o,HV_CONSUMED)!=1:
        return False
    hzero(o,HMC_TEMP,32)
    return True

def he_step(o:mutbuf) -> u64:
    phase=hget(o,HE_PHASE)
    if phase==0:
        return he_start(o)
    if he_source_unchanged(o)==False:
        return hfail(o,34017)
    if phase==34000:
        return he_issue(o,34001,HV_Q1,5,hp_slot(o,hget(o,HE_IDENTIFIER)),0,0)
    if phase==34001:
        if he_complete(o,phase)==False or hv_take_owned(o,HMC_TEMP)==False:
            return hfail(o,34018)
        return he_again(o,34003)
    if phase==34003:
        if he_push(o)==False:
            if hget(o,HMC_RESIZE_NEEDED)!=0:
                return HMC_RESIZE
            return hfail(o,34019)
        return he_again(o,34010)
    if phase==34010:
        return he_walk(o)
    if phase==34011:
        return he_metadata(o)
    frame=he_top(o)
    if phase==34012:
        at=he_room(o,24)
        if at==0:
            return HMC_RESIZE
        hput(o,frame+48,hget(o,HE_USED))
        tag=5
        if hget(o,frame+32)==6:
            tag=6
        hput(o,at,tag)
        hput(o,at+8,8)
        hput(o,at+16,hget(o,frame+40))
        hput(o,HE_USED,hget(o,HE_USED)+24)
        hput(o,frame+144,2)
        return he_again(o,34010)
    if phase==34020:
        return he_raw(o)
    if phase==34021:
        if he_complete(o,phase)==False:
            return hfail(o,34021)
        at=hget(o,frame+112)
        n=hget(o,frame+120)
        expected=hget(o,frame+32)
        if hget(o,frame+152)==1:
            expected=7
        if hget(o,HMC_VALUE_REPLY+16)!=expected or hget(o,HMC_VALUE_REPLY+56)!=at or hget(o,HMC_VALUE_REPLY+64)!=n or at>hget(o,frame+104) or n>hget(o,frame+104)-at:
            return hfail(o,34022)
        hwithin(o,hget(o,frame+96)+at,HMC_VALUE_REPLY+8192,n)
        hput(o,frame+112,at+n)
        return he_again(o,34020)
    if phase==34031:
        if he_complete(o,phase)==False or hget(o,HV_ROW_COUNT)!=1 or hget(o,HMC_VALUE_REPLY+HV_ROWS_AT)!=hget(o,frame+56):
            return hfail(o,34031)
        kind=hget(o,frame+32)
        if hget(o,HMC_VALUE_REPLY+16)!=kind or hget(o,HMC_VALUE_REPLY+48)!=hget(o,frame+40):
            return hfail(o,34032)
        if kind==6:
            if hv_take_row_owned(o,0,0,HMC_TEMP)==False or hv_take_row_owned(o,0,1,HMC_TEMP+32)==False:
                return hfail(o,34033)
            hwithin(o,frame+64,HMC_TEMP+32,32)
            hzero(o,HMC_TEMP+32,32)
            hput(o,frame+144,3)
        else:
            if hv_take_row_owned(o,0,1,HMC_TEMP)==False:
                return hfail(o,34034)
            hput(o,frame+144,4)
        return he_again(o,34003)
    if phase==34040:
        result=hi_issue(o,hget(o,frame+96),hget(o,frame+104),0)
        if hget(o,HI_PENDING)==1:
            hput(o,HE_PHASE,34041)
        return result
    if phase==34041:
        if hi_complete(o)==False:
            return hfail(o,34040)
        return he_again(o,34042)
    if phase==34042:
        source=hget(o,HI_OUTPUT)
        n=hget(o,source+16)
        at=he_room(o,n+16)
        if at==0:
            return HMC_RESIZE
        hput(o,frame+48,hget(o,HE_USED))
        hput(o,at,12)
        hput(o,at+8,n)
        hwithin(o,at+16,source+64,n)
        hput(o,HE_USED,hget(o,HE_USED)+n+16)
        return he_again(o,34080)
    if phase==34050:
        return he_float(o)
    if phase==34051:
        if he_complete(o,phase)==False or hv_take_owned(o,HMC_TEMP)==False:
            return hfail(o,34051)
        hwithin(o,frame+64,HMC_TEMP,32)
        hzero(o,HMC_TEMP,32)
        return he_again(o,34052)
    if phase==34052:
        return he_issue(o,34053,HV_Q6,7,frame+64,0,0)
    if phase==34053:
        if he_complete(o,phase)==False or hget(o,HMC_VALUE_REPLY+16)!=7:
            return hfail(o,34053)
        hput(o,frame+96,0)
        hput(o,frame+104,hget(o,HMC_VALUE_REPLY+72))
        hput(o,frame+112,0)
        hput(o,frame+152,1)
        return he_again(o,34020)
    if phase==34060:
        return he_emit(o)
    if phase==34080:
        if hget(o,HE_BINDINGS)==0:
            return he_again(o,34090)
        if hget(o,frame+32)>4:
            return hfail(o,34080)
        return he_issue(o,34081,HV_Q1,5,frame,0,0)
    if phase==34081:
        if he_complete(o,phase)==False or hv_take_owned(o,HMC_TEMP)==False:
            return hfail(o,34081)
        return he_again(o,34082)
    if phase==34082:
        identifier=hp_adopt(o,HMC_TEMP)
        if identifier==HMC_MAX:
            return HMC_RESIZE
        hput(o,HE_BIND_ID,identifier)
        return he_again(o,34083)
    if phase==34083:
        if he_binding(o,hget(o,frame+48),hget(o,HE_BIND_ID))==False:
            return HMC_RESIZE
        return he_again(o,34090)
    if phase==34085:
        return he_drop(o,frame+64,34086)
    if phase==34086:
        if he_drop_complete(o,phase)==False:
            return hfail(o,34086)
        return he_again(o,34080)
    if phase==34090:
        return he_drop(o,frame,34091)
    if phase==34091:
        if he_drop_complete(o,phase)==False or frame==0 or hget(o,frame+64+24)!=0:
            return hfail(o,34092)
        hzero(o,frame,HE_FRAME_BYTES)
        hput(o,HE_DEPTH,hget(o,HE_DEPTH)-1)
        return he_again(o,34010)
    if phase==34990:
        if hget(o,HE_DEPTH)!=0 or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or hget(o,HI_PENDING)!=0:
            return hfail(o,34990)
        hput(o,HE_READY,hget(o,HMC_SEQUENCE))
        return 0
    return hfail(o,34998)

def he_export(o:mutbuf) -> u32:
    result=he_step(o)
    if result!=0:
        return result
    if hget(o,HE_READY)!=hget(o,HMC_SEQUENCE) or he_source_unchanged(o)==False:
        return hfail(o,34991)
    hput(o,HMC_RESULT,hget(o,HE_OUTPUT))
    hput(o,HMC_RESULT_N,hget(o,HE_USED))
    hput(o,HMC_VALUE,hget(o,HE_IDENTIFIER))
    hput(o,HMC_OBJECT_OUTCOME,0)
    hput(o,HMC_OBJECT_CLASSIFICATION,0)
    hput(o,HMC_OBJECT_FINISHED,hget(o,HMC_SEQUENCE))
    hput(o,HE_PHASE,0)
    return 0
'''


def bind(source, common, protocol, pool, wire, objects):
    selected={'ho_room','hi_unchanged','hi_enter','hi_issue','hi_complete'}
    nodes=[node for node in ast.parse(objects.SOURCE).body
           if isinstance(node,ast.FunctionDef)and node.name in selected]
    assert {node.name for node in nodes}==selected
    integer=ast.unparse(ast.Module(body=nodes,type_ignores=[]))
    tree=ast.parse(source+'\n'+SOURCE+'\n'+integer+'\n'+pool.SOURCE+'\n'+wire.SOURCE)
    constants={**objects.C,**C}
    class Constants(ast.NodeTransformer):
        def visit_Name(self,node):
            if isinstance(node.ctx,ast.Load)and node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]),node)
            return node
    return protocol.bind(ast.unparse(ast.fix_missing_locations(Constants().visit(tree))),common)
