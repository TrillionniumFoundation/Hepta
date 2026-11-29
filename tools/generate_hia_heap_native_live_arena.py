"""Decode the real live kernel's attested arena into exact typed transport.

The immutable HIALPR01 envelope is supplied by the fixed private bridge after
the actual pinned live kernel returns. It contains the complete original
four-item request, its actual 32-byte output and its complete actual arena.
This leaf implements the original bounds reader and representation bridge;
all heap analysis remains in the unchanged native live kernel. Value imports
and the original object identifiers are completed by the enclosing owner.
"""
import ast
from pathlib import Path

from tools import generate_hia_heap_native_common as common
from tools.generate_hia_program_llvm_common import document, render_assembly

ROOT = Path(__file__).resolve().parents[1]
C = dict(
    HL_MAGIC=int.from_bytes(b'HIALPR01', 'little'),
    HL_PHASE=14336, HL_SEQUENCE=14344, HL_SOURCE=14352, HL_SOURCE_N=14360,
    HL_WIRE=14368, HL_CAPACITY=14376, HL_WIRE_N=14384, HL_READY=14392,
    HL_DISPOSITION=14400, HL_ARENA_NEEDED=14408, HL_FRAME_COPY=14416,
    HL_OWNER_COPY=14544, HL_ALLOCATION_END=14608,
    HL_PACKET=14616, HL_PACKET_N=14624, HL_ARENA=14632, HL_ARENA_N=14640,
    HL_KERNEL_OUTPUT=14648, HL_USED=14656, HL_MODE=14664,
    HL_FUNCTIONS=14672, HL_FUNCTION_N=14680, HL_SELECTED=14688,
    HL_ANALYSIS=14696, HL_GRAPH=14704, HL_NODES=14712,
    HL_CURSOR=14720, HL_PASS=14728, HL_MEASURED=14736,
    HL_DOCUMENT=14744, HL_DOCUMENT_END=14752,
    HL_KEY_FUNCTIONS=int.from_bytes(b'function', 'little'),
    HL_KEY_NAME=int.from_bytes(b'name', 'little'),
)

SOURCE = r'''
def heap_live_arena(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o)<HMC_DATA:
        return HMC_BAD
    if length(w)!=0:
        return hl_fail(o,39000)
    phase=hget(o,HL_PHASE)
    if phase==0 or (phase==3 and hget(o,HL_SEQUENCE)!=hget(o,HMC_SEQUENCE)):
        return hl_start(s,o)
    if hl_sources(s,o)==False:
        return hl_fail(o,39001)
    if phase==1:
        if hl_result(o,0)==False:
            return hl_fail(o,39002)
        need=hget(o,HL_CURSOR)
        hput(o,HL_MEASURED,need)
        if hget(o,HL_DISPOSITION)==0:
            if need>HMC_MAX-64:
                return hl_fail(o,39003)
            target=halloc(o,need+64)
            if target==0:
                if hget(o,HMC_RESIZE_NEEDED)!=0:
                    return HMC_RESIZE
                return hl_fail(o,39004)
            hput(o,HL_WIRE,target)
            hput(o,HL_CAPACITY,need+64)
            hput(o,HL_ALLOCATION_END,hget(o,HMC_DATA_NEXT))
            if hl_result(o,1)==False or hget(o,HL_CURSOR)!=need:
                return hl_fail(o,39005)
        hput(o,HL_PHASE,2)
        return HMC_CONTINUE
    if phase==2:
        if hl_result(o,2)==False or hget(o,HL_CURSOR)!=hget(o,HL_MEASURED):
            return hl_fail(o,39006)
        hput(o,HL_READY,hget(o,HL_SEQUENCE))
        hput(o,HL_PHASE,3)
        return 0
    return hl_fail(o,39007)

def hl_fail(o:mutbuf,detail:u64) -> u32:
    hput(o,HL_READY,0)
    hput(o,HL_WIRE_N,0)
    hput(o,HL_DISPOSITION,HMC_MAX)
    hput(o,HL_ARENA_NEEDED,0)
    return hfail(o,detail)

def hl_equal(o:mutbuf,left:u64,right:u64,n:u64) -> bool:
    if hspan(o,left,n)==False or hspan(o,right,n)==False:
        return False
    i=0
    while n-i>=8:
        if word_load(o,left+i)!=word_load(o,right+i):
            return False
        i=i+8
    while i<n:
        if byte(o,left+i)!=byte(o,right+i):
            return False
        i=i+1
    return True

def hl_input_equal(s:readbuf,o:mutbuf,at:u64) -> bool:
    n=length(s)
    if hspan(o,at,n)==False:
        return False
    i=0
    while n-i>=8:
        if word_load(s,i)!=word_load(o,at+i):
            return False
        i=i+8
    while i<n:
        if byte(s,i)!=byte(o,at+i):
            return False
        i=i+1
    return True

def hl_copy(s:readbuf,o:mutbuf,at:u64) -> u64:
    n=length(s)
    i=0
    while n-i>=8:
        word_store(o,at+i,word_load(s,i))
        i=i+8
    while i<n:
        store(o,at+i,byte(s,i))
        i=i+1
    return 0

def hl_outer(o:mutbuf) -> bool:
    if hget(o,HMC_MAGIC_AT)!=HMC_MAGIC or hget(o,HMC_STATE)!=1:
        return False
    if hget(o,HMC_UNKNOWN)!=0 or hget(o,HMC_CLEANUP_KNOWN)!=1 or hget(o,HMC_PENDING)!=1:
        return False
    sequence=hget(o,HMC_SEQUENCE)
    if sequence==0 or hget(o,HMC_COMPLETED)!=sequence-1 or hget(o,HMC_PRIMITIVE)!=HP_LIVE:
        return False
    if hl_equal(o,HMC_EFFECT_AT,HMC_ISSUED,128)==False:
        return False
    if hget(o,HMC_ISSUED)!=HP_LIVE or hget(o,HMC_ISSUED+64)!=sequence or hget(o,HMC_ISSUED+56)!=hget(o,HMC_RESUME):
        return False
    return hget(o,HMC_FLAGS)==hget(o,HMC_PROFILE) and hget(o,HMC_FLAGS)==hget(o,HMC_ISSUED+72)

def hl_envelope(s:readbuf,o:mutbuf) -> bool:
    n=length(s)
    if n<128 or hword(s,0)!=HL_MAGIC or hword(s,8)!=0 or hword(s,16)>4294967295:
        return False
    packet=hword(s,24)
    arena=hword(s,40)
    if packet<24 or packet>n-128 or n-128-packet<32:
        return False
    if hword(s,32)!=32 or arena<120 or arena!=n-128-packet-32:
        return False
    if hword(s,48)!=hget(o,HMC_SEQUENCE):
        return False
    at=56
    while at<128:
        if hword(s,at)!=0:
            return False
        at=at+8
    return True

def hl_start(s:readbuf,o:mutbuf) -> u32:
    if hl_outer(o)==False or hl_envelope(s,o)==False:
        return hl_fail(o,39008)
    at=halloc(o,length(s))
    if at==0:
        if hget(o,HMC_RESIZE_NEEDED)!=0:
            return HMC_RESIZE
        return hl_fail(o,39009)
    hzero(o,HL_PHASE,HL_DOCUMENT_END+8-HL_PHASE)
    hput(o,HL_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,HL_SOURCE,at)
    hput(o,HL_SOURCE_N,length(s))
    hput(o,HL_ALLOCATION_END,hget(o,HMC_DATA_NEXT))
    hl_copy(s,o,at)
    hwithin(o,HL_FRAME_COPY,HMC_ISSUED,128)
    hwithin(o,HL_OWNER_COPY,HMC_MAGIC_AT,64)
    hput(o,HL_PACKET,at+128)
    hput(o,HL_PACKET_N,hword(s,24))
    hput(o,HL_KERNEL_OUTPUT,at+128+hword(s,24))
    hput(o,HL_ARENA,at+160+hword(s,24))
    hput(o,HL_ARENA_N,hword(s,40))
    hput(o,HL_DISPOSITION,HMC_MAX)
    hput(o,HL_PHASE,1)
    return HMC_CONTINUE

def hl_sources(s:readbuf,o:mutbuf) -> bool:
    if hl_outer(o)==False or hl_envelope(s,o)==False or hget(o,HL_SEQUENCE)!=hget(o,HMC_SEQUENCE):
        return False
    at=hget(o,HL_SOURCE)
    n=hget(o,HL_SOURCE_N)
    if at<HMC_DATA or n!=length(s) or hl_input_equal(s,o,at)==False or n>HMC_MAX-at-7:
        return False
    if hl_equal(o,HL_FRAME_COPY,HMC_ISSUED,128)==False or hl_equal(o,HL_OWNER_COPY,HMC_MAGIC_AT,64)==False:
        return False
    if hget(o,HL_PACKET)!=at+128 or hget(o,HL_PACKET_N)!=hword(s,24):
        return False
    if hget(o,HL_KERNEL_OUTPUT)!=at+128+hword(s,24) or hget(o,HL_ARENA)!=at+160+hword(s,24) or hget(o,HL_ARENA_N)!=hword(s,40):
        return False
    if hget(o,HL_ALLOCATION_END)!=hget(o,HMC_DATA_NEXT) or hget(o,HL_READY)!=0:
        return False
    end=(at+n+7)&18446744073709551608
    target=hget(o,HL_WIRE)
    capacity=hget(o,HL_CAPACITY)
    if target==0:
        return capacity==0 and hget(o,HL_ALLOCATION_END)==end
    if target!=end or capacity<64 or capacity>HMC_MAX-target-7 or hspan(o,target,capacity)==False:
        return False
    if hget(o,HL_MEASURED)>HMC_MAX-64 or capacity!=hget(o,HL_MEASURED)+64:
        return False
    return hget(o,HL_ALLOCATION_END)==((target+capacity+7)&18446744073709551608)

def hl_end(o:mutbuf,at:u64,limit:u64) -> u64:
    if at>limit or limit-at<16:
        return 0
    n=hget(o,at+8)
    if n>limit-at-16:
        return 0
    return at+16+n

def hl_key(o:mutbuf,at:u64,key:u64) -> bool:
    if hget(o,at)!=4:
        return False
    n=hget(o,at+8)
    if key==1:
        return n==9 and word_load(o,at+16)==HL_KEY_FUNCTIONS and byte(o,at+24)==115
    return key==2 and n==4 and byte(o,at+16)==110 and byte(o,at+17)==97 and byte(o,at+18)==109 and byte(o,at+19)==101

def hl_field(o:mutbuf,object:u64,limit:u64,key:u64) -> u64:
    stop=hl_end(o,object,limit)
    if stop==0 or hget(o,object)!=6 or stop-object<24:
        return 0
    count=hget(o,object+16)
    if count>(stop-object-24)//32:
        return 0
    at=object+24
    found=0
    index=0
    while index<count:
        value=hl_end(o,at,stop)
        if value==0:
            return 0
        next=hl_end(o,value,stop)
        if next==0:
            return 0
        if hl_key(o,at,key):
            if found!=0:
                return 0
            found=value
        at=next
        index=index+1
    if at!=stop:
        return 0
    return found

def hl_packet(o:mutbuf) -> bool:
    at=hget(o,HL_PACKET)
    n=hget(o,HL_PACKET_N)
    stop=at+n
    if hget(o,at)!=5 or hget(o,at+8)!=n-16 or hget(o,at+16)!=4:
        return False
    mode_at=at+24
    doc=hl_end(o,mode_at,stop)
    if doc==0 or hget(o,mode_at)!=2 or hget(o,mode_at+8)!=1:
        return False
    digit=byte(o,mode_at+16)
    if digit<48 or digit>52:
        return False
    selected=hl_end(o,doc,stop)
    if selected==0:
        return False
    args=hl_end(o,selected,stop)
    if args==0 or hl_end(o,args,stop)!=stop:
        return False
    hput(o,HL_MODE,digit-48)
    hput(o,HL_SELECTED,selected)
    hput(o,HL_DOCUMENT,doc)
    hput(o,HL_DOCUMENT_END,selected)
    return True

def hl_functions(o:mutbuf) -> bool:
    selected=hget(o,HL_DOCUMENT_END)
    functions=hl_field(o,hget(o,HL_DOCUMENT),selected,1)
    if functions==0 or hget(o,functions)!=5:
        return False
    end=hl_end(o,functions,selected)
    if end==0 or end-functions<24 or hget(o,functions+16)>(end-functions-24)//16:
        return False
    hput(o,HL_FUNCTIONS,functions)
    hput(o,HL_FUNCTION_N,hget(o,functions+16))
    return True

def hl_arena_span(o:mutbuf,at:u64,n:u64) -> bool:
    used=hget(o,HL_USED)
    if at>used:
        return False
    return n<=used-at

def hl_arena_word(o:mutbuf,at:u64) -> u64:
    return hget(o,hget(o,HL_ARENA)+at)

def hl_utf8(o:mutbuf,at:u64,n:u64) -> bool:
    i=0
    while i<n:
        lead=byte(o,at+i)
        i=i+1
        if lead>=128:
            if lead<194 or lead>244:
                return False
            count=1
            low=128
            code=lead&31
            if lead>=224:
                count=2
                low=2048
                code=lead&15
            if lead>=240:
                count=3
                low=65536
                code=lead&7
            if count>n-i:
                return False
            j=0
            while j<count:
                next=byte(o,at+i)
                if next<128 or next>191:
                    return False
                code=(code<<6)|(next&63)
                i=i+1
                j=j+1
            if code<low or code>1114111:
                return False
    return True

def hl_text(o:mutbuf,at:u64) -> u64:
    if at==0 or at==HMC_MAX:
        return 0
    if hl_arena_span(o,at,16)==False or hl_arena_word(o,at)!=4:
        return HMC_MAX
    n=hl_arena_word(o,at+8)
    if hl_arena_span(o,at+16,n)==False:
        return HMC_MAX
    text=hget(o,HL_ARENA)+at
    if hl_utf8(o,text+16,n)==False:
        return HMC_MAX
    return text

def hl_gap(o:mutbuf,n:u64) -> bool:
    at=hget(o,HL_CURSOR)
    if n>HMC_MAX-at:
        return False
    if hget(o,HL_PASS)!=0 and (at>hget(o,HL_CAPACITY) or n>hget(o,HL_CAPACITY)-at):
        return False
    hput(o,HL_CURSOR,at+n)
    return True

def hl_patch(o:mutbuf,at:u64,value:u64) -> bool:
    if hget(o,HL_PASS)==0:
        return True
    if at>hget(o,HL_CAPACITY) or hget(o,HL_CAPACITY)-at<8:
        return False
    target=hget(o,HL_WIRE)+at
    if hget(o,HL_PASS)==1:
        hput(o,target,value)
        return True
    return hget(o,target)==value

def hl_word(o:mutbuf,value:u64) -> bool:
    at=hget(o,HL_CURSOR)
    return hl_gap(o,8) and hl_patch(o,at,value)

def hl_byte(o:mutbuf,value:u64) -> bool:
    at=hget(o,HL_CURSOR)
    if value>255 or hl_gap(o,1)==False:
        return False
    if hget(o,HL_PASS)==0:
        return True
    target=hget(o,HL_WIRE)+at
    if hget(o,HL_PASS)==1:
        store(o,target,value)
        return True
    return byte(o,target)==value

def hl_raw(o:mutbuf,source:u64,n:u64) -> bool:
    at=hget(o,HL_CURSOR)
    if hspan(o,source,n)==False or hl_gap(o,n)==False:
        return False
    if hget(o,HL_PASS)==0:
        return True
    target=hget(o,HL_WIRE)+at
    if hget(o,HL_PASS)==2:
        return hl_equal(o,target,source,n)
    i=0
    while n-i>=8:
        word_store(o,target+i,word_load(o,source+i))
        i=i+8
    while i<n:
        store(o,target+i,byte(o,source+i))
        i=i+1
    return True

def hl_list(o:mutbuf,count:u64) -> u64:
    at=hget(o,HL_CURSOR)
    if hl_word(o,5)==False or hl_gap(o,8)==False or hl_word(o,count)==False:
        return HMC_MAX
    return at

def hl_list_end(o:mutbuf,at:u64) -> bool:
    end=hget(o,HL_CURSOR)
    if at==HMC_MAX or end<at or end-at<24:
        return False
    return hl_patch(o,at+8,end-at-16)

def hl_none(o:mutbuf) -> bool:
    return hl_word(o,0) and hl_word(o,0)

def hl_uint(o:mutbuf,value:u64) -> bool:
    count=0
    rest=value
    while rest!=0:
        count=count+1
        rest=rest>>8
    if hl_word(o,12)==False or hl_word(o,count+1)==False or hl_byte(o,0)==False:
        return False
    index=0
    while index<count:
        if hl_byte(o,value&255)==False:
            return False
        value=value>>8
        index=index+1
    return True

def hl_string(o:mutbuf,at:u64) -> bool:
    text=hl_text(o,at)
    if text==HMC_MAX:
        return False
    if text==0:
        return hl_none(o)
    n=hget(o,text+8)
    return hl_word(o,4) and hl_word(o,n) and hl_raw(o,text+16,n)

def hl_bigint(o:mutbuf,at:u64) -> bool:
    if hl_arena_span(o,at,24)==False or hl_arena_word(o,at)!=0:
        return False
    count=hl_arena_word(o,at+8)
    capacity=hl_arena_word(o,at+16)
    if count>capacity or capacity>(hget(o,HL_USED)-at-24)//8:
        return False
    last_bytes=0
    if count!=0:
        last=hl_arena_word(o,at+24+(count-1)*8)
        if last==0 or last>4294967295:
            return False
        while last!=0:
            last_bytes=last_bytes+1
            last=last>>8
    n=0
    if count!=0:
        n=(count-1)*4+last_bytes
    if hl_word(o,12)==False or hl_word(o,n+1)==False or hl_byte(o,0)==False:
        return False
    index=0
    while index<count:
        limb=hl_arena_word(o,at+24+index*8)
        if limb>4294967295:
            return False
        width=4
        if index==count-1:
            width=last_bytes
        byte_index=0
        while byte_index<width:
            if hl_byte(o,limb&255)==False:
                return False
            limb=limb>>8
            byte_index=byte_index+1
        index=index+1
    return True

def hl_function_name(o:mutbuf,fn:u64,node:u64) -> u64:
    functions=hget(o,HL_FUNCTIONS)
    limit=functions+16+hget(o,functions+8)
    name=hl_field(o,fn,limit,2)
    if name==0 or hget(o,name)!=4:
        return 0
    actual=hl_text(o,hl_arena_word(o,node))
    if actual==0 or actual==HMC_MAX or hget(o,actual+8)!=hget(o,name+8):
        return 0
    if hl_equal(o,actual+16,name+16,hget(o,name+8))==False:
        return 0
    return name

def hl_inventory(o:mutbuf) -> bool:
    graph=hget(o,HL_GRAPH)
    if hl_arena_span(o,graph,16)==False:
        return False
    count=hl_arena_word(o,graph)
    nodes=hl_arena_word(o,graph+8)
    if nodes>hget(o,HL_USED) or count>(hget(o,HL_USED)-nodes)//48 or count!=hget(o,HL_FUNCTION_N):
        return False
    hput(o,HL_NODES,nodes)
    functions=hget(o,HL_FUNCTIONS)
    stop=functions+16+hget(o,functions+8)
    fn=functions+24
    index=0
    while index<count:
        if hl_function_name(o,fn,nodes+48*index)==0:
            return False
        fn=hl_end(o,fn,stop)
        if fn==0:
            return False
        index=index+1
    return fn==stop

def hl_legacy(o:mutbuf) -> bool:
    analysis=hget(o,HL_ANALYSIS)
    if hget(o,hget(o,HL_KERNEL_OUTPUT)+16)!=HMC_MAX:
        return False
    at=24
    while at<64:
        if hl_arena_span(o,analysis+at,8)==False or hl_arena_word(o,analysis+at)!=0:
            return False
        at=at+8
    outer=hl_list(o,6)
    if outer==HMC_MAX or hl_uint(o,0)==False:
        return False
    count=hget(o,HL_FUNCTION_N)
    rows=hl_list(o,count)
    if rows==HMC_MAX:
        return False
    index=0
    while index<count:
        node=hget(o,HL_NODES)+index*48
        row=hl_list(o,2)
        if row==HMC_MAX or hl_string(o,hl_arena_word(o,node))==False:
            return False
        if hl_bigint(o,hl_arena_word(o,node+32))==False or hl_list_end(o,row)==False:
            return False
        index=index+1
    if hl_list_end(o,rows)==False or hl_none(o)==False:
        return False
    return hl_uint(o,0) and hl_uint(o,0) and hl_uint(o,0) and hl_list_end(o,outer)

def hl_finite(o:mutbuf) -> bool:
    selected=hget(o,hget(o,HL_KERNEL_OUTPUT)+16)
    if selected>=hget(o,HL_FUNCTION_N):
        return False
    node=hget(o,HL_NODES)+selected*48
    name=hl_text(o,hl_arena_word(o,node))
    expected=hget(o,HL_SELECTED)
    if name==0 or name==HMC_MAX or hget(o,expected)!=4 or hget(o,name+8)!=hget(o,expected+8):
        return False
    if hl_equal(o,name+16,expected+16,hget(o,name+8))==False:
        return False
    analysis=hget(o,HL_ANALYSIS)
    if hl_arena_span(o,analysis,72)==False:
        return False
    result=hl_arena_word(o,analysis+64)
    if hl_arena_span(o,result,8)==False:
        return False
    outer=hl_list(o,6)
    if outer==HMC_MAX or hl_uint(o,0)==False:
        return False
    rows=hl_list(o,0)
    if rows==HMC_MAX or hl_list_end(o,rows)==False or hl_bigint(o,hl_arena_word(o,result))==False:
        return False
    return hl_uint(o,hl_arena_word(o,analysis+24)) and hl_uint(o,hl_arena_word(o,analysis+32)) and hl_uint(o,hl_arena_word(o,analysis+48)) and hl_list_end(o,outer)

def hl_semantic(o:mutbuf) -> bool:
    outer=hl_list(o,5)
    if outer==HMC_MAX or hl_uint(o,1)==False or hl_uint(o,hl_arena_word(o,88))==False:
        return False
    at=96
    while at<120:
        if hl_arena_span(o,at,8)==False or hl_string(o,hl_arena_word(o,at))==False:
            return False
        at=at+8
    return hl_list_end(o,outer)

def hl_finish(o:mutbuf,disposition:u64,needed:u64) -> bool:
    n=hget(o,HL_CURSOR)
    if hget(o,HL_PASS)==2:
        return hget(o,HL_DISPOSITION)==disposition and hget(o,HL_ARENA_NEEDED)==needed and hget(o,HL_WIRE_N)==n
    hput(o,HL_DISPOSITION,disposition)
    hput(o,HL_ARENA_NEEDED,needed)
    hput(o,HL_WIRE_N,n)
    return True

def hl_result(o:mutbuf,stage:u64) -> bool:
    hput(o,HL_PASS,stage)
    hput(o,HL_CURSOR,0)
    if hl_packet(o)==False:
        return False
    arena=hget(o,HL_ARENA)
    status=hget(o,hget(o,HL_SOURCE)+16)
    size=hget(o,HL_ARENA_N)
    needed=hget(o,arena+72)
    abi=hget(o,arena+80)
    semantic=hget(o,arena+88)
    if status==1:
        if abi!=0 or semantic!=0 or needed<=size or size>HMC_MAX//2:
            return False
        growth=size*2
        if needed>growth:
            growth=needed
        if growth>HMC_MAX-4095:
            return False
        growth=(growth+4095)&18446744073709547520
        return hl_finish(o,1,growth)
    used=hget(o,arena+64)
    if used>size:
        return False
    hput(o,HL_USED,used)
    if status==3:
        if abi!=0 or hl_semantic(o)==False:
            return False
        return hl_finish(o,0,0)
    if status!=0 or needed!=0 or abi!=0 or semantic!=0 or hl_functions(o)==False:
        return False
    output=hget(o,HL_KERNEL_OUTPUT)
    analysis=hget(o,output)
    graph=hget(o,output+8)
    if hget(o,output+24)!=hget(o,HL_MODE) or hl_arena_span(o,analysis,48)==False:
        return False
    if hl_arena_word(o,analysis)!=graph or hl_arena_word(o,analysis+8)!=hget(o,HL_MODE) or hl_arena_word(o,analysis+16)!=0 or hl_arena_word(o,analysis+40)!=0:
        return False
    hput(o,HL_ANALYSIS,analysis)
    hput(o,HL_GRAPH,graph)
    if hl_inventory(o)==False:
        return False
    if hget(o,HL_MODE)<2:
        if hl_legacy(o)==False:
            return False
    elif hl_finite(o)==False:
        return False
    return hl_finish(o,0,0)
'''


def bound_source():
    tree = ast.parse(SOURCE + '\n' + common.HELPERS)
    constants = {**common.C, **C}

    class Bind(ast.NodeTransformer):
        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load) and node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]), node)
            return node

    return ast.unparse(ast.fix_missing_locations(Bind().visit(tree))) + '\n'


def program():
    return document(bound_source(), 'heap_native_live_arena')


def render():
    return render_assembly(program())


def main():
    path = ROOT / 'examples/hia_bootstrap/heap_native_live_arena.hepta'
    raw = render().encode()
    path.write_bytes(raw)
    print(path.relative_to(ROOT), len(raw))


if __name__ == '__main__':
    main()
