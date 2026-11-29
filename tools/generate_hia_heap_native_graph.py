"""Lossless old typed graphs materialized in the one actual native Value arena.

The retained heap/static protocols have an empty external JSON pool.  Their
tag 13 references use the same append-only opaque pool as every other heap
operation.  Original-source references are decoded lazily with a per-graph
cache, and concatenation creates only a fresh outer list.  All constructors,
links, retains and retirements use the captured native Value entry.
"""
import ast

C = dict(
    HG_PHASE=6144, HG_SEQUENCE=6152, HG_STACK=6160, HG_DEPTH=6168,
    HG_GROUP=6176, HG_DROP_GROUP=6184, HG_DROP_INDEX=6192,
    HG_RESULT=6200, HG_WIRE=6208, HG_WIRE_N=6216, HG_READY=6224,
    HG_CALL=69, HG_INTEGER_CALL=70,
    HG_FOREIGN=6400, HG_FOREIGN_KIND=6408, HG_INPUT=6416,
    HG_INPUT_N=6424, HG_INPUT_COPY=6432, HG_OUTPUT=6440,
    HG_OUTPUT_N=6448, HG_WORK=6456, HG_WORK_N=6464,
    HG_RETURN=6472, HG_RETURNED=6480, HG_RESUME=6488,
    HG_CALL_SEQUENCE=6496, HG_CALL_CAPTURE=6528,
    HG_GROUPS=6784, HG_GROUP_BYTES=80,
    HG_INDEX_MAGIC=int.from_bytes(b'HIAHGX01','little'),
    HG_INDEX_REPLY=int.from_bytes(b'HIAHGXR1','little'),
    HG_INTEGER_MAGIC=int.from_bytes(b'HIAHIN01','little'),
    HG_INTEGER_REPLY=int.from_bytes(b'HIAHIR01','little'),
)

SOURCE = r'''
def hg_again(o:mutbuf,phase:u64) -> u32:
    hput(o,HG_PHASE,phase)
    return HMC_CONTINUE

def hg_group(o:mutbuf,group:u64) -> u64:
    if group>1:
        return 0
    return HG_GROUPS+group*HG_GROUP_BYTES

def hg_top(o:mutbuf) -> u64:
    depth=hget(o,HG_DEPTH)
    base=hget(o,HG_STACK)
    if depth==0 or depth>258 or base<HMC_DATA or hspan(o,base,258*64)==False:
        return 0
    return base+(depth-1)*64

def hg_row(o:mutbuf,group:u64,index:u64) -> u64:
    at=hg_group(o,group)
    if at==0 or index>=hget(o,at+32):
        return 0
    work=hget(o,at+16)
    if work<HMC_DATA or hspan(o,work,hget(o,at+24))==False:
        return 0
    return work+3136+index*32

def hg_cap(o:mutbuf,group:u64,index:u64) -> u64:
    at=hg_group(o,group)
    if at==0 or index>=hget(o,at+32):
        return 0
    base=hget(o,at+40)
    if base<HMC_DATA or hspan(o,base,hget(o,at+32)*48)==False:
        return 0
    return base+index*48

def hg_find(o:mutbuf,group:u64,offset:u64) -> u64:
    at=hg_group(o,group)
    if at==0:
        return HMC_MAX
    left=0
    right=hget(o,at+32)
    while left<right:
        middle=left+(right-left)//2
        row=hg_row(o,group,middle)
        if row==0:
            return HMC_MAX
        found=hget(o,row)
        if found<offset:
            left=middle+1
        elif found>offset:
            right=middle
        else:
            return middle
    return HMC_MAX

def hg_push(o:mutbuf,group:u64,index:u64) -> bool:
    depth=hget(o,HG_DEPTH)
    cap=hg_cap(o,group,index)
    if cap==0 or depth>=258:
        return False
    if hget(o,cap+32)==2:
        return True
    if hget(o,cap+32)!=0 or hget(o,cap+24)!=0:
        return False
    frame=hget(o,HG_STACK)+depth*64
    hzero(o,frame,64)
    hput(o,frame,group)
    hput(o,frame+8,index)
    hput(o,HG_DEPTH,depth+1)
    return True

def hg_borrow(o:mutbuf,source:u64,destination:u64) -> bool:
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
    i=0
    while i<32:
        if byte(o,destination+i)!=0:
            return False
        i=i+1
    hwithin(o,destination,source,24)
    hput(o,destination+24,2)
    return True

def hg_clear_borrows(o:mutbuf) -> bool:
    at=HMC_TEMP
    while at<HMC_TEMP_END:
        state=hget(o,at+24)
        if state==2:
            hzero(o,at,32)
        elif state!=0:
            return False
        elif hget(o,at)!=0 or hget(o,at+8)!=0 or hget(o,at+16)!=0:
            return False
        at=at+32
    return True

def hg_issue(o:mutbuf,phase:u64,magic:u64,op:u64,a:u64,b:u64,c:u64,arg0:u64,arg1:u64,tail:u64,n:u64) -> u32:
    result=hv_issue(o,magic,op,a,b,c,arg0,arg1,tail,n,phase)
    if hget(o,HV_PENDING)==1:
        hput(o,HG_PHASE,phase)
    return result

def hg_complete(o:mutbuf,phase:u64) -> bool:
    return hv_complete(o,phase) and hget(o,HV_STATUS)==0

def hg_hold(o:mutbuf,phase:u64) -> bool:
    if hg_complete(o,phase)==False or hg_clear_borrows(o)==False or hv_take_owned(o,HMC_TEMP)==False:
        return False
    frame=hg_top(o)
    if frame==0:
        return False
    cap=hg_cap(o,hget(o,frame),hget(o,frame+8))
    if cap==0 or hget(o,cap+24)!=0 or hget(o,cap+32)!=0:
        return False
    hwithin(o,cap,HMC_TEMP,32)
    hzero(o,HMC_TEMP,32)
    hput(o,cap+32,1)
    return True

def hg_node_done(o:mutbuf) -> u32:
    frame=hg_top(o)
    if frame==0:
        return hfail(o,33100)
    cap=hg_cap(o,hget(o,frame),hget(o,frame+8))
    if cap==0 or hget(o,cap+24)!=1 or hget(o,cap+32)!=1:
        return hfail(o,33101)
    hput(o,cap+32,2)
    hzero(o,frame,64)
    hput(o,HG_DEPTH,hget(o,HG_DEPTH)-1)
    return hg_again(o,33100)

def hg_foreign_unchanged(o:mutbuf) -> bool:
    if hv_outer(o)==False or hget(o,HG_CALL_SEQUENCE)!=hget(o,HMC_SEQUENCE):
        return False
    i=0
    while i<64:
        if byte(o,HG_FOREIGN_KIND+i)!=byte(o,HG_CALL_CAPTURE+i):
            return False
        i=i+1
    if hget(o,HG_RESUME)!=hget(o,HG_CALL_CAPTURE+64) or hget(o,HG_CALL_SEQUENCE)!=hget(o,HG_CALL_CAPTURE+72):
        return False
    i=0
    while i<128:
        if byte(o,HMC_ISSUED+i)!=byte(o,HG_CALL_CAPTURE+80+i):
            return False
        i=i+1
    at=hget(o,HG_INPUT)
    n=hget(o,HG_INPUT_N)
    held=hget(o,HG_INPUT_COPY)
    out=hget(o,HG_OUTPUT)
    on=hget(o,HG_OUTPUT_N)
    work=hget(o,HG_WORK)
    wn=hget(o,HG_WORK_N)
    if at<HMC_DATA or n<33 or held!=at+n or out!=held+n or work!=out+on:
        return False
    if hspan(o,at,n)==False or hspan(o,held,n)==False or hspan(o,out,on)==False or hspan(o,work,wn)==False:
        return False
    i=0
    while i<n:
        if byte(o,at+i)!=byte(o,held+i):
            return False
        i=i+1
    return True

def hg_enter(o:mutbuf,kind:u64) -> bool:
    if hget(o,HG_FOREIGN)!=1 or hget(o,HG_FOREIGN_KIND)!=kind or hget(o,HG_RETURNED)!=0 or hget(o,HG_RETURN)!=HMC_MAX or hg_foreign_unchanged(o)==False:
        return False
    hput(o,HG_FOREIGN,2)
    return True

def hg_foreign(o:mutbuf,kind:u64,raw:u64,n:u64,mode:u64,resume:u64) -> u32:
    if hget(o,HG_FOREIGN)!=0 or n==0 or n>2305843009213693000 or raw<HMC_DATA or hspan(o,raw,n)==False:
        return hfail(o,33001)
    on=32
    wn=3136+(n//16)*32
    magic=HG_INDEX_MAGIC
    result=HG_CALL
    if kind==2:
        if mode!=1:
            return hfail(o,33002)
        on=66+n*3
        wn=64+(n//3+2)*8
        magic=HG_INTEGER_MAGIC
        result=HG_INTEGER_CALL
    elif kind!=1 or mode>1:
        return hfail(o,33003)
    total=n+32
    if total>HMC_MAX//2 or total*2>HMC_MAX-on or total*2+on>HMC_MAX-wn:
        return hfail(o,33004)
    at=halloc(o,total*2+on+wn)
    if at==0:
        return HMC_RESIZE
    hzero(o,at,32)
    hput(o,at,magic)
    hput(o,at+8,mode)
    hput(o,at+16,n)
    hwithin(o,at+32,raw,n)
    hwithin(o,at+total,at,total)
    hput(o,HG_FOREIGN_KIND,kind)
    hput(o,HG_INPUT,at)
    hput(o,HG_INPUT_N,total)
    hput(o,HG_INPUT_COPY,at+total)
    hput(o,HG_OUTPUT,at+total*2)
    hput(o,HG_OUTPUT_N,on)
    hput(o,HG_WORK,at+total*2+on)
    hput(o,HG_WORK_N,wn)
    hput(o,HG_RESUME,resume)
    hput(o,HG_CALL_SEQUENCE,hget(o,HMC_SEQUENCE))
    hwithin(o,HG_CALL_CAPTURE,HG_FOREIGN_KIND,64)
    hput(o,HG_CALL_CAPTURE+64,resume)
    hput(o,HG_CALL_CAPTURE+72,hget(o,HMC_SEQUENCE))
    hwithin(o,HG_CALL_CAPTURE+80,HMC_ISSUED,128)
    hput(o,HG_RETURN,HMC_MAX)
    hput(o,HG_RETURNED,0)
    hput(o,HG_FOREIGN,1)
    hput(o,HG_PHASE,resume)
    return result

def hg_foreign_complete(o:mutbuf,resume:u64) -> bool:
    if hget(o,HG_FOREIGN)!=2 or hget(o,HG_RETURNED)!=1 or hget(o,HG_RETURN)!=0 or hget(o,HG_RESUME)!=resume or hg_foreign_unchanged(o)==False:
        return False
    hput(o,HG_FOREIGN,0)
    return True

def hg_save_index(o:mutbuf,group:u64,resume:u64) -> bool:
    if hg_foreign_complete(o,resume)==False or hget(o,HG_FOREIGN_KIND)!=1:
        return False
    out=hget(o,HG_OUTPUT)
    work=hget(o,HG_WORK)
    n=hget(o,HG_INPUT_N)-32
    count=hget(o,out+8)
    if hget(o,out)!=HG_INDEX_REPLY or hget(o,out+16)!=hget(o,HG_WORK_N) or hget(o,out+24)!=0 or count==0 or count>n//16 or count!=hget(o,work):
        return False
    at=hg_group(o,group)
    hput(o,at,hget(o,HG_INPUT)+32)
    hput(o,at+8,n)
    hput(o,at+16,work)
    hput(o,at+24,hget(o,HG_WORK_N))
    hput(o,at+32,count)
    hput(o,at+48,hget(o,HG_INPUT_COPY)+32)
    return True

def hg_start(o:mutbuf) -> u32:
    if hget(o,HG_SEQUENCE)==hget(o,HMC_SEQUENCE) or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or hget(o,HG_FOREIGN)!=0:
        return hfail(o,33005)
    if hg_clear_borrows(o)==False:
        return hfail(o,33006)
    hzero(o,HG_PHASE,HG_FOREIGN-HG_PHASE)
    hzero(o,HG_GROUPS,2*HG_GROUP_BYTES)
    hput(o,HG_SEQUENCE,hget(o,HMC_SEQUENCE))
    original=hget(o,HMC_INPUT)
    n=hget(o,HMC_INPUT_N)
    if original<HMC_DATA or n<16 or hspan(o,original,n)==False:
        return hfail(o,33007)
    hput(o,HG_GROUPS+56,original)
    hput(o,HG_GROUPS+64,n)
    graph=hget(o,HMC_ISSUED+40)
    gn=hget(o,HMC_ISSUED+48)
    if graph<HMC_DATA or gn<16 or hspan(o,graph,gn)==False:
        return hfail(o,33008)
    hput(o,HG_GROUPS+HG_GROUP_BYTES+56,graph)
    hput(o,HG_GROUPS+HG_GROUP_BYTES+64,gn)
    return hg_again(o,33010)

def hg_prepare(o:mutbuf,phase:u64) -> u32:
    if phase==33010:
        return hg_foreign(o,1,hget(o,HG_GROUPS+56),hget(o,HG_GROUPS+64),0,33011)
    if phase==33011:
        if hg_save_index(o,0,33011)==False:
            return hfail(o,33011)
        return hg_again(o,33012)
    if phase==33012:
        at=HG_GROUPS+HG_GROUP_BYTES
        return hg_foreign(o,1,hget(o,at+56),hget(o,at+64),1,33013)
    if phase==33013:
        if hg_save_index(o,1,33013)==False:
            return hfail(o,33013)
        return hg_again(o,33014)
    if phase==33014:
        group=hget(o,HG_GROUP)
        if group==2:
            stack=halloc(o,258*64)
            if stack==0:
                return HMC_RESIZE
            hzero(o,stack,258*64)
            hput(o,HG_STACK,stack)
            if hg_push(o,1,0)==False:
                return hfail(o,33014)
            return hg_again(o,33100)
        at=hg_group(o,group)
        n=hget(o,at+32)
        if n>HMC_MAX//48:
            return hfail(o,33015)
        base=halloc(o,n*48)
        if base==0:
            return HMC_RESIZE
        hzero(o,base,n*48)
        hput(o,at+40,base)
        hput(o,HG_GROUP,group+1)
        return HMC_CONTINUE
    return hfail(o,33016)

def hg_scalar(o:mutbuf,frame:u64,row:u64,cap:u64) -> u32:
    kind=hget(o,row+8)
    source=hg_group(o,hget(o,frame))
    raw=hget(o,source)+hget(o,row)+16
    n=hget(o,row+16)
    if kind==0 or kind==1 or kind==2 or kind==4:
        tail=raw
        arg=0
        if kind==0 or kind==1:
            tail=0
            if kind==1:
                arg=byte(o,raw)
            n=0
        elif n==0:
            tail=0
        return hg_issue(o,33110,HV_Q6,2,0,0,0,kind,arg,tail,n)
    if kind==3:
        return hg_issue(o,33112,HV_Q1,1,0,0,0,0,0,raw,n)
    if kind==12:
        return hg_foreign(o,2,raw,n,1,33120)
    if kind==13:
        held=hp_slot(o,hget(o,raw))
        if held==0 or hg_borrow(o,held,HMC_TEMP+32)==False:
            return hfail(o,33102)
        return hg_issue(o,33110,HV_Q1,5,HMC_TEMP+32,0,0,0,0,0,0)
    if kind==5 or kind==6 or kind==9:
        op=3
        magic=HV_Q7
        if kind==6:
            op=4
            magic=HV_Q6
        return hg_issue(o,33111,magic,op,0,0,0,0,0,0,0)
    if kind==8:
        target=hg_find(o,0,hget(o,raw))
        if target==HMC_MAX:
            return hfail(o,33103)
        hput(o,frame+16,10)
        hput(o,frame+48,target)
        if hg_push(o,0,target)==False:
            return hfail(o,33104)
        return HMC_CONTINUE
    return hfail(o,33105)

def hg_walk(o:mutbuf) -> u32:
    if hget(o,HG_DEPTH)==0:
        root=hg_cap(o,1,0)
        if root==0 or hget(o,root+32)!=2 or hget(o,root+24)!=1:
            return hfail(o,33106)
        hwithin(o,HMC_TEMP,root,32)
        hzero(o,root,32)
        return hg_again(o,33800)
    frame=hg_top(o)
    if frame==0:
        return hfail(o,33107)
    group=hget(o,frame)
    index=hget(o,frame+8)
    row=hg_row(o,group,index)
    cap=hg_cap(o,group,index)
    if row==0 or cap==0:
        return hfail(o,33108)
    state=hget(o,frame+16)
    if state==0:
        return hg_scalar(o,frame,row,cap)
    if state==10:
        source=hg_cap(o,0,hget(o,frame+48))
        if source==0 or hget(o,source+32)!=2 or hg_borrow(o,source,HMC_TEMP+32)==False:
            return hfail(o,33109)
        return hg_issue(o,33110,HV_Q1,5,HMC_TEMP+32,0,0,0,0,0,0)
    if state==11 or state==12:
        return hg_concat(o,frame,row,cap,state)
    if state==1:
        if hget(o,frame+32)==0:
            if hget(o,frame+24)!=hget(o,row+24):
                return hfail(o,33114)
            return hg_node_done(o)
        child=hg_find(o,group,hget(o,frame+24))
        if child==HMC_MAX:
            return hfail(o,33115)
        hput(o,frame+48,child)
        hput(o,frame+16,2)
        if hg_push(o,group,child)==False:
            return hfail(o,33116)
        return HMC_CONTINUE
    if state==2:
        child=hg_cap(o,group,hget(o,frame+48))
        if child==0 or hget(o,child+32)!=2:
            return hfail(o,33117)
        if hget(o,row+8)==6 and hget(o,frame+32)%2==0:
            if hg_borrow(o,child,HMC_TEMP+32)==False:
                return hfail(o,33118)
            return hg_issue(o,33140,HV_Q6,7,HMC_TEMP+32,0,0,0,0,0,0)
        if hg_borrow(o,cap,HMC_TEMP+32)==False or hg_borrow(o,child,HMC_TEMP+96)==False:
            return hfail(o,33119)
        if hget(o,row+8)==6:
            key=hg_cap(o,group,hget(o,frame+40))
            if hg_borrow(o,key,HMC_TEMP+64)==False:
                return hfail(o,33121)
            return hg_issue(o,33143,HV_Q6,10,HMC_TEMP+32,HMC_TEMP+64,HMC_TEMP+96,0,0,0,0)
        return hg_issue(o,33143,HV_Q7,16,HMC_TEMP+32,HMC_TEMP+96,0,0,0,0,0)
    return hfail(o,33122)

def hg_advance(o:mutbuf) -> u32:
    frame=hg_top(o)
    if frame==0 or hget(o,frame+32)==0:
        return hfail(o,33123)
    child=hg_row(o,hget(o,frame),hget(o,frame+48))
    if child==0:
        return hfail(o,33124)
    hput(o,frame+24,hget(o,child+24))
    hput(o,frame+32,hget(o,frame+32)-1)
    hput(o,frame+16,1)
    return hg_again(o,33100)

def hg_after_value(o:mutbuf,phase:u64) -> u32:
    frame=hg_top(o)
    if frame==0:
        return hfail(o,33125)
    row=hg_row(o,hget(o,frame),hget(o,frame+8))
    cap=hg_cap(o,hget(o,frame),hget(o,frame+8))
    if row==0 or cap==0:
        return hfail(o,33126)
    if phase==33110:
        if hg_hold(o,phase)==False:
            return hfail(o,33110)
        return hg_node_done(o)
    if phase==33111:
        if hg_hold(o,phase)==False:
            return hfail(o,33111)
        source=hg_group(o,hget(o,frame))
        count=hget(o,hget(o,source)+hget(o,row)+16)
        state=1
        if hget(o,row+8)==6:
            count=count*2
        if hget(o,row+8)==9:
            state=11
        hput(o,frame+16,state)
        hput(o,frame+24,hget(o,row)+24)
        hput(o,frame+32,count)
        return hg_again(o,33100)
    if phase==33112:
        if hg_hold(o,phase)==False:
            return hfail(o,33112)
        return hg_again(o,33113)
    if phase==33113:
        if hg_borrow(o,cap,HMC_TEMP+32)==False:
            return hfail(o,33113)
        return hg_issue(o,33130,HV_Q6,7,HMC_TEMP+32,0,0,0,0,0,0)
    if phase==33130:
        if hg_complete(o,phase)==False or hget(o,HMC_VALUE_REPLY+16)!=3 or hget(o,HMC_VALUE_REPLY+72)!=8 or hg_clear_borrows(o)==False:
            return hfail(o,33130)
        return hg_again(o,33131)
    if phase==33131:
        if hg_borrow(o,cap,HMC_TEMP+32)==False:
            return hfail(o,33131)
        return hg_issue(o,33132,HV_Q6,19,HMC_TEMP+32,0,0,0,8,0,0)
    if phase==33132:
        if hg_complete(o,phase)==False or hget(o,HMC_VALUE_REPLY+16)!=3 or hget(o,HMC_VALUE_REPLY+64)!=8 or hg_clear_borrows(o)==False:
            return hfail(o,33132)
        if ((hget(o,HMC_VALUE_REPLY+8192)>>52)&2047)==2047:
            return hfail(o,33133)
        return hg_node_done(o)
    if phase==33120:
        if hg_foreign_complete(o,phase)==False or hget(o,HG_FOREIGN_KIND)!=2:
            return hfail(o,33120)
        out=hget(o,HG_OUTPUT)
        n=hget(o,out+16)
        if hget(o,out)!=HG_INTEGER_REPLY or hget(o,out+8)!=0 or n==0 or n>hget(o,HG_OUTPUT_N)-64 or hget(o,out+24)!=n+64 or hget(o,out+32)>hget(o,HG_WORK_N):
            return hfail(o,33134)
        return hg_again(o,33121)
    if phase==33121:
        out=hget(o,HG_OUTPUT)
        return hg_issue(o,33110,HV_Q6,2,0,0,0,2,0,out+64,hget(o,out+16))
    if phase==33140:
        if hg_complete(o,phase)==False or hget(o,HMC_VALUE_REPLY+16)!=4 or hg_clear_borrows(o)==False:
            return hfail(o,33140)
        hput(o,frame+40,hget(o,frame+48))
        return hg_again(o,33141)
    if phase==33141:
        key=hg_cap(o,hget(o,frame),hget(o,frame+40))
        if hg_borrow(o,cap,HMC_TEMP+32)==False or hg_borrow(o,key,HMC_TEMP+64)==False:
            return hfail(o,33141)
        return hg_issue(o,33142,HV_Q6,9,HMC_TEMP+32,HMC_TEMP+64,0,0,0,0,0)
    if phase==33142:
        if hv_complete(o,phase)==False or hget(o,HV_STATUS)!=3 or hget(o,HV_OWNED_REMAINING)!=0 or hg_clear_borrows(o)==False:
            return hfail(o,33142)
        return hg_advance(o)
    if phase==33143:
        if hg_complete(o,phase)==False or hg_clear_borrows(o)==False:
            return hfail(o,33143)
        return hg_advance(o)
    return hfail(o,33144)

def hg_concat(o:mutbuf,frame:u64,row:u64,cap:u64,state:u64) -> u32:
    if state==11:
        if hget(o,frame+32)==0:
            return hg_node_done(o)
        source=hg_group(o,hget(o,frame))
        target=hg_find(o,0,hget(o,hget(o,source)+hget(o,frame+24)))
        other=hg_row(o,0,target)
        if target==HMC_MAX or other==0 or hget(o,other+8)!=5:
            return hfail(o,33150)
        hput(o,frame+48,target)
        hput(o,frame+56,0)
        hput(o,frame+16,12)
        if hg_push(o,0,target)==False:
            return hfail(o,33151)
        return hg_again(o,33100)
    source=hg_cap(o,0,hget(o,frame+48))
    if source==0 or hget(o,source+32)!=2 or hg_borrow(o,source,HMC_TEMP+32)==False:
        return hfail(o,33152)
    return hg_issue(o,33160,HV_Q1,23,HMC_TEMP+32,0,0,hget(o,frame+56),1,0,0)

def hg_concat_reply(o:mutbuf,phase:u64) -> u32:
    frame=hg_top(o)
    if frame==0:
        return hfail(o,33153)
    if phase==33160:
        if hg_complete(o,phase)==False or hget(o,HMC_VALUE_REPLY+16)!=5 or hg_clear_borrows(o)==False:
            return hfail(o,33160)
        count=hget(o,HV_ROW_COUNT)
        if count==0:
            hput(o,frame+24,hget(o,frame+24)+8)
            hput(o,frame+32,hget(o,frame+32)-1)
            hput(o,frame+16,11)
            return hg_again(o,33100)
        if count!=1 or hv_take_row_owned(o,0,1,HMC_TEMP+64)==False:
            return hfail(o,33161)
        return hg_again(o,33162)
    if phase==33162:
        cap=hg_cap(o,hget(o,frame),hget(o,frame+8))
        if hg_borrow(o,cap,HMC_TEMP+32)==False:
            return hfail(o,33162)
        return hg_issue(o,33163,HV_Q7,16,HMC_TEMP+32,HMC_TEMP+64,0,0,0,0,0)
    if phase==33163:
        if hg_complete(o,phase)==False or hget(o,HMC_TEMP+32+24)!=2:
            return hfail(o,33163)
        hzero(o,HMC_TEMP+32,32)
        return hg_again(o,33164)
    if phase==33164:
        return hg_issue(o,33165,HV_Q5,78,HMC_TEMP+64,0,0,0,0,0,0)
    if phase==33165:
        if hg_complete(o,phase)==False or hget(o,HV_KNOWN)!=1 or hget(o,HV_CONSUMED)!=1:
            return hfail(o,33165)
        hzero(o,HMC_TEMP+64,32)
        hput(o,frame+56,hget(o,frame+56)+1)
        return hg_again(o,33100)
    return hfail(o,33166)

def hg_inputs_unchanged(o:mutbuf) -> bool:
    if hv_outer(o)==False or hget(o,HG_SEQUENCE)!=hget(o,HMC_SEQUENCE):
        return False
    group=0
    while group<2:
        at=hg_group(o,group)
        raw=hget(o,at)
        n=hget(o,at+8)
        held=hget(o,at+48)
        physical=hget(o,at+56)
        if raw<HMC_DATA or held<HMC_DATA or physical<HMC_DATA or n!=hget(o,at+64) or hspan(o,raw,n)==False or hspan(o,held,n)==False or hspan(o,physical,n)==False:
            return False
        i=0
        while i<n:
            if byte(o,raw+i)!=byte(o,held+i) or byte(o,raw+i)!=byte(o,physical+i):
                return False
            i=i+1
        group=group+1
    return True

def hg_cleanup(o:mutbuf,phase:u64) -> u32:
    if phase==33801:
        if hg_complete(o,phase)==False or hget(o,HV_KNOWN)!=1 or hget(o,HV_CONSUMED)!=1:
            return hfail(o,33801)
        hzero(o,HMC_TEMP+32,32)
        hput(o,HG_DROP_INDEX,hget(o,HG_DROP_INDEX)+1)
        hput(o,HG_PHASE,33800)
    group=hget(o,HG_DROP_GROUP)
    while group<2:
        at=hg_group(o,group)
        i=hget(o,HG_DROP_INDEX)
        while i<hget(o,at+32):
            cap=hg_cap(o,group,i)
            if hget(o,HMC_TEMP+32+24)==1:
                return hg_issue(o,33801,HV_Q5,78,HMC_TEMP+32,0,0,0,0,0,0)
            if hget(o,cap+24)==1:
                hwithin(o,HMC_TEMP+32,cap,32)
                hzero(o,cap,32)
                return hg_issue(o,33801,HV_Q5,78,HMC_TEMP+32,0,0,0,0,0,0)
            if hget(o,cap)!=0 or hget(o,cap+8)!=0 or hget(o,cap+16)!=0 or hget(o,cap+24)!=0:
                return hfail(o,33802)
            i=i+1
            hput(o,HG_DROP_INDEX,i)
        group=group+1
        hput(o,HG_DROP_GROUP,group)
        hput(o,HG_DROP_INDEX,0)
    if hg_inputs_unchanged(o)==False or hget(o,HV_OWNED_REMAINING)!=0 or hget(o,HV_PENDING)!=0 or hget(o,HG_FOREIGN)!=0:
        return hfail(o,33803)
    hput(o,HG_READY,hget(o,HMC_SEQUENCE))
    return hg_again(o,33900)

def hg_materialize(o:mutbuf) -> u32:
    if hv_outer(o)==False or hget(o,HMC_OBJECT_FINISHED)!=0:
        return hfail(o,33000)
    phase=hget(o,HG_PHASE)
    if phase==0:
        return hg_start(o)
    if hget(o,HG_SEQUENCE)!=hget(o,HMC_SEQUENCE):
        return hfail(o,33009)
    if phase>=33010 and phase<=33014:
        return hg_prepare(o,phase)
    if phase==33100:
        return hg_walk(o)
    if phase>=33110 and phase<=33143:
        return hg_after_value(o,phase)
    if phase>=33160 and phase<=33165:
        return hg_concat_reply(o,phase)
    if phase==33800 or phase==33801:
        return hg_cleanup(o,phase)
    if phase==33900 and hget(o,HG_READY)==hget(o,HMC_SEQUENCE):
        return 0
    return hfail(o,33017)

def hg_pool_add(o:mutbuf) -> u32:
    if hget(o,HMC_PRIMITIVE)!=HP_POOL_ADD:
        return hfail(o,33901)
    phase=hget(o,HG_PHASE)
    if phase!=33900 and phase!=33910:
        return hg_materialize(o)
    if phase==33900:
        identifier=hp_adopt(o,HMC_TEMP)
        if identifier==HMC_MAX:
            return HMC_RESIZE
        hput(o,HG_RESULT,identifier)
        return hg_again(o,33910)
    at=halloc(o,36)
    if at==0:
        return HMC_RESIZE
    end=hw_u64(o,at,hget(o,HG_RESULT),hget(o,HMC_PROFILE))
    if end==0 or hg_inputs_unchanged(o)==False or hg_clear_borrows(o)==False:
        return hfail(o,33902)
    hput(o,HMC_RESULT,at)
    hput(o,HMC_RESULT_N,end-at)
    hput(o,HMC_VALUE,hget(o,HG_RESULT))
    hput(o,HMC_OBJECT_OUTCOME,0)
    hput(o,HMC_OBJECT_CLASSIFICATION,0)
    hput(o,HMC_OBJECT_FINISHED,hget(o,HMC_SEQUENCE))
    hput(o,HG_PHASE,0)
    return 0
'''


def bind(source, common, protocol, pool, wire):
    tree = ast.parse(source + '\n' + SOURCE + '\n' + pool.SOURCE + '\n' + wire.SOURCE)
    class Constants(ast.NodeTransformer):
        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load) and node.id in C:
                return ast.copy_location(ast.Constant(C[node.id]), node)
            return node
    return protocol.bind(ast.unparse(ast.fix_missing_locations(Constants().visit(tree))), common)
