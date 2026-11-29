"""Assemble the complete source-bound heap request in native HIA.

The immutable input is the complete four-item expected transport.  The shared
owner already holds the real export and the owned atom slots created by that
export.  This leaf validates their complete byte and slot custody, preserves
every atom, and appends the original decimal transport binding table.  It
does not inspect program policy, acquire a Value, or accept a function address.
"""
import ast
from pathlib import Path

from tools import generate_hia_heap_native_common as common
from tools import generate_hia_heap_native_export as exporter
from tools import generate_hia_heap_native_pool as pool
from tools import generate_hia_heap_native_wire as wire
from tools.generate_hia_program_llvm_common import document, render_assembly

ROOT = Path(__file__).resolve().parents[1]
C = dict(
    HK_PHASE=10240, HK_SEQUENCE=10248, HK_SOURCE=10256, HK_SOURCE_N=10264,
    HK_BINDINGS=10272, HK_BIND_N=10280, HK_BIND_CAP=10288,
    HK_POOL=10296, HK_POOL_N=10304, HK_POOL_CAP=10312,
    HK_SHADOW=10320, HK_BIND_SHADOW=10328, HK_STACK=10336,
    HK_OUTPUT=10344, HK_CAPACITY=10352, HK_SIZE=10360,
    HK_ALLOCATION_END=10368, HK_IDENTIFIER=10376,
    HK_PENDING=10384, HK_COMPLETED=10392, HK_OUTER_COPY=10400,
    HK_ROOT_COPY=10528, HK_HEADER_COPY=10560, HK_VALIDATED=10624,
)

SOURCE = r'''
def heap_kernel_packet(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o)<HMC_DATA:
        return HMC_BAD
    if length(w)!=0:
        return hk_fail(o,36000)
    phase=hget(o,HK_PHASE)
    if phase==0 or (phase==3 and hget(o,HK_SEQUENCE)!=hget(o,HMC_SEQUENCE)):
        return hk_start(s,o)
    if phase==1:
        if hk_sources(s,o)==False or hk_parse(o)==False:
            return hk_fail(o,36020)
        if hk_build(o)==False:
            return hk_fail(o,36021)
        hput(o,HK_VALIDATED,1)
        hput(o,HK_PHASE,2)
        return HMC_CONTINUE
    if phase==2:
        if hget(o,HK_VALIDATED)!=1 or hk_sources(s,o)==False or hk_output(o)==False:
            return hk_fail(o,36022)
        hput(o,HMC_RESULT,hget(o,HK_OUTPUT))
        hput(o,HMC_RESULT_N,hget(o,HK_SIZE))
        hput(o,HMC_VALUE,hget(o,HK_IDENTIFIER))
        hput(o,HMC_OBJECT_OUTCOME,0)
        hput(o,HMC_OBJECT_CLASSIFICATION,0)
        hput(o,HMC_OBJECT_FINISHED,hget(o,HK_SEQUENCE))
        hput(o,HK_PHASE,3)
        return 0
    return hk_fail(o,36023)

def hk_fail(o:mutbuf,detail:u64) -> u32:
    hput(o,HMC_RESULT,0)
    hput(o,HMC_RESULT_N,0)
    hput(o,HMC_OBJECT_OUTCOME,HMC_MAX)
    hput(o,HMC_OBJECT_CLASSIFICATION,HMC_MAX)
    hput(o,HMC_OBJECT_FINISHED,0)
    return hfail(o,detail)

def hk_equal(o:mutbuf,a:u64,b:u64,n:u64) -> bool:
    if hspan(o,a,n)==False or hspan(o,b,n)==False:
        return False
    i=0
    while i<n:
        if byte(o,a+i)!=byte(o,b+i):
            return False
        i=i+1
    return True

def hk_outer(o:mutbuf) -> bool:
    if hget(o,HMC_MAGIC_AT)!=HMC_MAGIC or hget(o,HMC_STATE)!=1:
        return False
    if hget(o,HMC_UNKNOWN)!=0 or hget(o,HMC_CLEANUP_KNOWN)!=1:
        return False
    sequence=hget(o,HMC_SEQUENCE)
    pending=hget(o,HMC_PENDING)
    if sequence==0 or pending>1:
        return False
    if pending==1 and hget(o,HMC_COMPLETED)!=sequence-1:
        return False
    if pending==0 and hget(o,HMC_COMPLETED)!=sequence:
        return False
    if hget(o,HMC_PRIMITIVE)!=HP_WIRE_TERMINAL or hget(o,HMC_PROFILE)!=HMC_PAYLOAD or hget(o,HMC_FLAGS)!=HMC_PAYLOAD:
        return False
    if hk_equal(o,HMC_EFFECT_AT,HMC_ISSUED,128)==False:
        return False
    if hget(o,HMC_ISSUED)!=HP_WIRE_TERMINAL or hget(o,HMC_ISSUED+56)!=hget(o,HMC_RESUME) or hget(o,HMC_ISSUED+64)!=sequence or hget(o,HMC_ISSUED+72)!=HMC_PAYLOAD:
        return False
    if hget(o,HE_READY)!=sequence or hget(o,HE_SEQUENCE)!=sequence or hget(o,HE_PHASE)!=0:
        return False
    if hget(o,HE_PROFILE)!=HMC_PAYLOAD or hget(o,HE_BINDINGS)!=1 or hget(o,HMC_ISSUED+16)!=1:
        return False
    identifier=hget(o,HE_IDENTIFIER)
    if identifier!=hget(o,HMC_ISSUED+8):
        return False
    slot=hp_slot(o,identifier)
    if slot==0 or hk_equal(o,slot,HE_ROOT_COPY,32)==False:
        return False
    return True

def hk_start(s:readbuf,o:mutbuf) -> u32:
    if hk_outer(o)==False or hget(o,HMC_OBJECT_FINISHED)!=hget(o,HMC_SEQUENCE):
        return hk_fail(o,36001)
    n=length(s)
    source=hget(o,HE_OUTPUT)
    count=hget(o,HE_BIND_N)
    binds=hget(o,HE_BIND_OUT)
    cap=hget(o,HE_BIND_CAP)
    if n<24 or hword(s,0)!=5 or hword(s,8)!=n-16 or hword(s,16)!=4:
        return hk_fail(o,36002)
    if hget(o,HE_USED)!=n or hget(o,HE_CAPACITY)<n or source<HMC_DATA or hspan(o,source,hget(o,HE_CAPACITY))==False:
        return hk_fail(o,36003)
    if hget(o,HMC_RESULT)!=source or hget(o,HMC_RESULT_N)!=n or hget(o,HMC_VALUE)!=hget(o,HE_IDENTIFIER):
        return hk_fail(o,36004)
    if count>n//16 or count>cap or cap>1152921504606846975:
        return hk_fail(o,36005)
    if count==0:
        if cap!=0 or binds!=0:
            return hk_fail(o,36005)
    elif binds<HMC_DATA or hspan(o,binds,cap*16)==False:
        return hk_fail(o,36005)
    if count>hget(o,HMC_POOL_N) or hget(o,HMC_POOL_N)-count<=hget(o,HE_IDENTIFIER):
        return hk_fail(o,36006)
    if n>6148914691236517189 or count>(HMC_MAX-48-3*n)//144:
        return hk_fail(o,36007)
    i=0
    while i<n:
        if byte(s,i)!=byte(o,source+i):
            return hk_fail(o,36008)
        i=i+1
    next=hget(o,HMC_DATA_NEXT)
    if next<source+hget(o,HE_CAPACITY) or next<binds+cap*16 or next<hget(o,HMC_POOL)+hget(o,HMC_POOL_CAP)*32:
        return hk_fail(o,36009)
    first=hget(o,HMC_POOL_N)-count
    i=0
    while i<count:
        if hget(o,binds+i*16+8)!=first+i or hp_slot(o,first+i)==0:
            return hk_fail(o,36010)
        i=i+1
    total=3*n+144*count+48
    held=halloc(o,total)
    if held==0:
        if hget(o,HMC_RESIZE_NEEDED)!=0:
            return HMC_RESIZE
        return hk_fail(o,36011)
    hzero(o,HK_PHASE,HK_VALIDATED+8-HK_PHASE)
    hput(o,HK_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,HK_SOURCE,source)
    hput(o,HK_SOURCE_N,n)
    hput(o,HK_BINDINGS,binds)
    hput(o,HK_BIND_N,count)
    hput(o,HK_BIND_CAP,cap)
    hput(o,HK_POOL,hget(o,HMC_POOL))
    hput(o,HK_POOL_N,hget(o,HMC_POOL_N))
    hput(o,HK_POOL_CAP,hget(o,HMC_POOL_CAP))
    hput(o,HK_SHADOW,held)
    hput(o,HK_BIND_SHADOW,held+n)
    hput(o,HK_STACK,held+n+48*count)
    hput(o,HK_OUTPUT,held+2*n+48*count+24)
    hput(o,HK_CAPACITY,n+24+96*count)
    hput(o,HK_ALLOCATION_END,hget(o,HMC_DATA_NEXT))
    hput(o,HK_IDENTIFIER,hget(o,HE_IDENTIFIER))
    hput(o,HK_PENDING,hget(o,HMC_PENDING))
    hput(o,HK_COMPLETED,hget(o,HMC_COMPLETED))
    hcopy(s,o,held,0,n)
    hwithin(o,HK_OUTER_COPY,HMC_ISSUED,128)
    hwithin(o,HK_ROOT_COPY,hp_slot(o,hget(o,HE_IDENTIFIER)),32)
    hwithin(o,HK_HEADER_COPY,HMC_MAGIC_AT,64)
    i=0
    while i<count:
        at=held+n+i*48
        hwithin(o,at,binds+i*16,16)
        hwithin(o,at+16,hp_slot(o,first+i),32)
        i=i+1
    hput(o,HMC_RESULT,0)
    hput(o,HMC_RESULT_N,0)
    hput(o,HMC_OBJECT_FINISHED,0)
    hput(o,HK_PHASE,1)
    return HMC_CONTINUE

def hk_sources(s:readbuf,o:mutbuf) -> bool:
    if hk_outer(o)==False or hget(o,HK_SEQUENCE)!=hget(o,HMC_SEQUENCE):
        return False
    n=hget(o,HK_SOURCE_N)
    held=hget(o,HK_SHADOW)
    count=hget(o,HK_BIND_N)
    if n!=length(s) or held<HMC_DATA or hspan(o,held,n)==False:
        return False
    if hget(o,HK_SOURCE)!=hget(o,HE_OUTPUT) or n!=hget(o,HE_USED) or hget(o,HK_BINDINGS)!=hget(o,HE_BIND_OUT) or count!=hget(o,HE_BIND_N) or hget(o,HK_BIND_CAP)!=hget(o,HE_BIND_CAP):
        return False
    if hget(o,HK_POOL)!=hget(o,HMC_POOL) or hget(o,HK_POOL_N)!=hget(o,HMC_POOL_N) or hget(o,HK_POOL_CAP)!=hget(o,HMC_POOL_CAP):
        return False
    if hget(o,HK_PENDING)!=hget(o,HMC_PENDING) or hget(o,HK_COMPLETED)!=hget(o,HMC_COMPLETED) or hget(o,HK_ALLOCATION_END)!=hget(o,HMC_DATA_NEXT):
        return False
    if hget(o,HK_IDENTIFIER)!=hget(o,HE_IDENTIFIER) or hk_equal(o,HK_ROOT_COPY,hp_slot(o,hget(o,HK_IDENTIFIER)),32)==False:
        return False
    if hk_equal(o,HK_OUTER_COPY,HMC_ISSUED,128)==False or hk_equal(o,HK_HEADER_COPY,HMC_MAGIC_AT,64)==False:
        return False
    if hk_equal(o,held,hget(o,HK_SOURCE),n)==False:
        return False
    i=0
    while i<n:
        if byte(s,i)!=byte(o,held+i):
            return False
        i=i+1
    if hget(o,HK_BIND_SHADOW)!=held+n or hget(o,HK_STACK)!=held+n+48*count or hget(o,HK_OUTPUT)!=held+2*n+48*count+24 or hget(o,HK_CAPACITY)!=n+24+96*count:
        return False
    if hspan(o,hget(o,HK_BIND_SHADOW),count*48)==False or hspan(o,hget(o,HK_STACK),n+24)==False or hspan(o,hget(o,HK_OUTPUT),hget(o,HK_CAPACITY))==False:
        return False
    i=0
    while i<count:
        at=hget(o,HK_BIND_SHADOW)+i*48
        if hk_equal(o,at,hget(o,HK_BINDINGS)+i*16,16)==False:
            return False
        slot=hp_slot(o,hget(o,at+8))
        if slot==0 or hk_equal(o,at+16,slot,32)==False:
            return False
        i=i+1
    return hget(o,HMC_OBJECT_FINISHED)==0 and hget(o,HMC_RESULT)==0 and hget(o,HMC_RESULT_N)==0

def hk_parse(o:mutbuf) -> bool:
    start=hget(o,HK_SHADOW)
    n=hget(o,HK_SOURCE_N)
    stack=hget(o,HK_STACK)
    hput(o,stack,n)
    hput(o,stack+8,1)
    depth=1
    at=0
    atom=0
    while depth!=0:
        frame=stack+(depth-1)*16
        stop=hget(o,frame)
        left=hget(o,frame+8)
        if left==0:
            if at!=stop:
                return False
            depth=depth-1
        else:
            if at>stop or stop-at<16:
                return False
            kind=hget(o,start+at)
            size=hget(o,start+at+8)
            if kind>6 or size>stop-at-16:
                return False
            end=at+16+size
            hput(o,frame+8,left-1)
            if kind==5 or kind==6:
                if size<8 or depth>n//16:
                    return False
                children=hget(o,start+at+16)
                if kind==6:
                    if children>9223372036854775807:
                        return False
                    children=children*2
                if children>(size-8)//16:
                    return False
                frame=stack+depth*16
                hput(o,frame,end)
                hput(o,frame+8,children)
                depth=depth+1
                at=at+24
            else:
                if kind==0 and size!=0:
                    return False
                if kind==1 and (size!=1 or byte(o,start+at+16)>1):
                    return False
                if kind==2 and hk_integer(o,start+at+16,size)==False:
                    return False
                if atom>=hget(o,HK_BIND_N):
                    return False
                row=hget(o,HK_BIND_SHADOW)+atom*48
                if hget(o,row)!=at or hget(o,row+8)!=hget(o,HK_POOL_N)-hget(o,HK_BIND_N)+atom:
                    return False
                atom=atom+1
                at=end
    return at==n and atom==hget(o,HK_BIND_N)

def hk_integer(o:mutbuf,at:u64,n:u64) -> bool:
    if n==0:
        return False
    i=0
    negative=byte(o,at)==45
    if negative:
        i=1
        if n==1:
            return False
    if byte(o,at+i)==48 and (n-i!=1 or negative):
        return False
    while i<n:
        b=byte(o,at+i)
        if b<48 or b>57:
            return False
        i=i+1
    return True

def hk_build(o:mutbuf) -> bool:
    out=hget(o,HK_OUTPUT)
    n=hget(o,HK_SOURCE_N)
    count=hget(o,HK_BIND_N)
    hwithin(o,out,hget(o,HK_SHADOW),n)
    table=out+n
    at=table+24
    i=0
    while i<count:
        row=hget(o,HK_BIND_SHADOW)+i*48
        pair=at
        at=hw_u64(o,at+24,hget(o,row),HMC_STATIC)
        if at==0:
            return False
        at=hw_u64(o,at,hget(o,row+8),HMC_STATIC)
        if at==0 or hw_list(o,pair,at,2)==False:
            return False
        i=i+1
    if hw_list(o,table,at,count)==False or hw_list(o,out,at,5)==False:
        return False
    if at<out or at-out>hget(o,HK_CAPACITY):
        return False
    hput(o,HK_SIZE,at-out)
    return True

def hk_uint(o:mutbuf,at:u64,end:u64,value:u64) -> u64:
    digits=1
    v=value
    while v>=10:
        v=v//10
        digits=digits+1
    if at>end or end-at<16+digits or hget(o,at)!=2 or hget(o,at+8)!=digits:
        return 0
    i=digits
    while i!=0:
        i=i-1
        if byte(o,at+16+i)!=48+value%10:
            return 0
        value=value//10
    return at+16+digits

def hk_output(o:mutbuf) -> bool:
    out=hget(o,HK_OUTPUT)
    n=hget(o,HK_SOURCE_N)
    size=hget(o,HK_SIZE)
    count=hget(o,HK_BIND_N)
    if size<n+24 or size>hget(o,HK_CAPACITY) or hspan(o,out,size)==False:
        return False
    end=out+size
    if hget(o,out)!=5 or hget(o,out+8)!=size-16 or hget(o,out+16)!=5:
        return False
    if hk_equal(o,out+24,hget(o,HK_SHADOW)+24,n-24)==False:
        return False
    table=out+n
    if hget(o,table)!=5 or hget(o,table+8)!=size-n-16 or hget(o,table+16)!=count:
        return False
    at=table+24
    i=0
    while i<count:
        if at>end or end-at<24 or hget(o,at)!=5 or hget(o,at+16)!=2:
            return False
        pair=at
        row=hget(o,HK_BIND_SHADOW)+i*48
        at=hk_uint(o,at+24,end,hget(o,row))
        if at==0:
            return False
        at=hk_uint(o,at,end,hget(o,row+8))
        if at==0 or hget(o,pair+8)!=at-pair-16:
            return False
        i=i+1
    return at==end
'''


def source_program():
    source = SOURCE + '\n' + pool.SOURCE + '\n' + wire.SOURCE
    constants = {**exporter.C, **C}
    tree = ast.parse(source)

    class Constants(ast.NodeTransformer):
        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load) and node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]), node)
            return node

    return common.bind(ast.unparse(ast.fix_missing_locations(Constants().visit(tree))))


def program():
    value = document(source_program(), 'heap_native_kernel_packet')
    functions = value['functions']
    blocks = [block for function in functions for block in function['blocks']]
    operations = [op for block in blocks for op in block['ops']]
    if not (len(functions) <= 128 and len(blocks) <= 1536 and len(operations) <= 8192
            and all(len(function['blocks']) <= 256 for function in functions)):
        raise ValueError('native kernel packet exceeds original compiler limits')
    return value


def main():
    value = program()
    path = ROOT / 'examples/hia_bootstrap/heap_native_kernel_packet.hepta'
    path.write_text(render_assembly(value))
    print(path.name, path.stat().st_size, flush=True)
    return value


if __name__ == '__main__':
    main()
