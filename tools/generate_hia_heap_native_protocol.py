"""Exact private continuation for the original complete heap HIA controller.

The original policy image remains a separately captured immutable leaf.  The
fixed mechanical owner copies its complete actual header into this private
state.  This adapter validates that header and requests actual shared native
Value operations; it contains no heap-analysis decision or substitute result.
"""
from pathlib import Path
import ast

ROOT = Path(__file__).resolve().parents[1]
C = dict(
    HH_HEADER=3712, HH_RETURN=3840, HH_PRIMITIVE=3848,
    HH_STATUS=3856, HH_TERMINAL_KIND=3864, HH_ACCEPTED=3872,
    HH_MAGIC=int.from_bytes(b'HIAHEP01', 'little'),
    HH_INITIAL=int.from_bytes(b'HIAHWI01', 'little'),
)

SOURCE = r'''
def heap_requests(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)!=0 or length(w)!=0 or length(o)<HMC_DATA:
        return HMC_BAD
    if hget(o,HMC_MAGIC_AT)!=HMC_MAGIC or hget(o,HMC_PROFILE)!=HMC_HEAP or hget(o,HMC_STATE)!=1:
        return hfail(o,20000)
    if hget(o,HMC_UNKNOWN)!=0 or hget(o,HMC_CLEANUP_KNOWN)!=1 or hget(o,HMC_FLAGS)!=HMC_HEAP:
        return hfail(o,20001)
    if hget(o,HMC_MODE)>6:
        return hfail(o,20002)
    phase=hget(o,HMC_PHASE)
    if phase==20001:
        return heap_completed(o)
    if phase==20004:
        return heap_terminal_completed(o)
    if phase!=20000 or hget(o,HH_ACCEPTED)!=0:
        return hfail(o,20003)
    if hget(o,HMC_PENDING)!=0 or hget(o,HMC_SEQUENCE)!=hget(o,HMC_COMPLETED):
        return hfail(o,20004)
    prior=hget(o,HMC_OLD_SEQUENCE)
    if prior!=hget(o,HMC_OLD_COMPLETED) or prior==HMC_MAX:
        return hfail(o,20005)
    sequence=hget(o,HH_HEADER+16)
    request=hget(o,HH_HEADER+24)
    status=hget(o,HH_HEADER+96)
    n=hget(o,HH_HEADER+104)
    if hget(o,HH_HEADER)!=HH_MAGIC or sequence!=prior+1 or hget(o,HH_RETURN)!=request:
        return hfail(o,20006)
    if (request>10 and request<20) or (request>28 and request!=100 and request!=101) or status>6:
        return hfail(o,20007)
    if (request==0 and status==0) or (request!=0 and status!=0) or n>hget(o,HMC_OUTPUT_N):
        return hfail(o,20008)
    query=request==22 or request==23 or request==24 or request==25 or request==27
    if request!=0 and query==False and n!=0:
        return hfail(o,20009)
    if (status!=0 or query) and n==0:
        return hfail(o,20010)
    a=hget(o,HH_HEADER+32)
    b=hget(o,HH_HEADER+40)
    c=hget(o,HH_HEADER+48)
    d=hget(o,HH_HEADER+56)
    if request!=0:
        if c!=0 or d!=0:
            return hfail(o,20011)
        if request==3 and b>3:
            return hfail(o,20012)
        if request==20 and b!=7 and b!=8:
            return hfail(o,20013)
        if request!=3 and request!=4 and request!=9 and request!=20 and request!=26 and b!=0:
            return hfail(o,20014)
        if (request==22 or request==23 or request==24) and a!=0:
            return hfail(o,20015)
    graph=hget(o,HMC_GRAPH)
    if hget(o,HMC_GRAPH_N)!=n:
        return hfail(o,20016)
    if n==0:
        if graph!=0:
            return hfail(o,20017)
    elif graph<HMC_DATA or hspan(o,graph,n)==False:
        return hfail(o,20018)
    hput(o,HMC_OLD_SEQUENCE,sequence)
    hput(o,HMC_REQUEST,request)
    hput(o,HMC_A,a)
    hput(o,HMC_B,b)
    hput(o,HMC_C,c)
    hput(o,HMC_D,d)
    hput(o,HH_STATUS,status)
    if request==0:
        hput(o,HH_ACCEPTED,1)
        hput(o,HH_TERMINAL_KIND,status)
        hput(o,HH_PRIMITIVE,HP_WIRE_TERMINAL)
        return heffect(o,HP_WIRE_TERMINAL,HMC_HEAP,status,0,0,graph,n,20004)
    operation=heap_operation(request)
    if operation==0:
        return hfail(o,20019)
    hput(o,HH_PRIMITIVE,operation)
    return heffect(o,operation,a,b,0,0,graph,n,20001)

def heap_operation(request:u64) -> u64:
    if request==1:
        return HP_METADATA
    if request==2:
        return HP_VERIFY
    if request==3:
        return HP_ATTRIBUTE
    if request==4:
        return HP_CONTAINS
    if request==5:
        return HP_STRING
    if request==6:
        return HP_SEQUENCE_TYPE
    if request==7:
        return HP_TUPLE
    if request==8:
        return HP_LENGTH
    if request==9 or request==26:
        return HP_INDEX
    if request==10:
        return HP_RELEASE
    if request==20 or request==21:
        return HP_STATIC
    if request==22:
        return HP_LIVE
    if request==23:
        return HP_PAYLOAD
    if request==24:
        return HP_HASH
    if request==25:
        return HP_SET_ITEM
    if request==27:
        return HP_GET_ITEM
    if request==28:
        return HP_DOCUMENT
    if request==100:
        return HP_GROW_WORK
    if request==101:
        return HP_GROW_OUTPUT
    return 0

def heap_completed(o:mutbuf) -> u32:
    if hcompletion(o,hget(o,HH_PRIMITIVE),20001)==False:
        return hfail(o,20020)
    status=hget(o,HMC_RECEIPT_AT+16)
    if status==1:
        hput(o,HH_ACCEPTED,1)
        hput(o,HH_TERMINAL_KIND,7)
        return hagain(o,20005)
    if status!=0:
        return hfail(o,20021)
    request=hget(o,HMC_REQUEST)
    if request!=100 and request!=101:
        n=hget(o,HMC_RESULT_N)
        at=hget(o,HMC_RESULT)
        if n<16 or at<HMC_DATA or hspan(o,at,n)==False:
            return hfail(o,20022)
        if hget(o,at+8)!=n-16:
            return hfail(o,20023)
    return hagain(o,20002)

def heap_terminal_completed(o:mutbuf) -> u32:
    if hget(o,HH_ACCEPTED)!=1 or hget(o,HH_PRIMITIVE)!=HP_WIRE_TERMINAL:
        return hfail(o,20024)
    if hcompletion(o,HP_WIRE_TERMINAL,20004)==False:
        return hfail(o,20025)
    status=hget(o,HMC_RECEIPT_AT+16)
    if status==1:
        hput(o,HH_TERMINAL_KIND,7)
    elif status!=0:
        return hfail(o,20026)
    return hagain(o,20005)
'''

INITIAL = r'''
def heap_initial_wire(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)!=128 or length(w)!=0 or length(o)<HMC_DATA:
        return HMC_BAD
    if hword(s,0)!=HH_INITIAL or hget(o,HMC_MAGIC_AT)!=HMC_MAGIC or hget(o,HMC_STATE)!=1:
        return hfail(o,20100)
    if hget(o,HMC_PROFILE)!=HMC_HEAP or hget(o,HMC_UNKNOWN)!=0 or hget(o,HMC_CLEANUP_KNOWN)!=1 or hget(o,HMC_FLAGS)!=HMC_HEAP:
        return hfail(o,20101)
    if hword(s,8)>6 or hword(s,8)!=hget(o,HMC_MODE):
        return hfail(o,20102)
    at=56
    while at<128:
        if hword(s,at)!=0:
            return hfail(o,20103)
        at=at+8
    need=24
    at=8
    while at<56:
        need=need+16+heap_digits(hword(s,at))
        at=at+8
    start=halloc(o,need)
    if start==0:
        if hget(o,HMC_RESIZE_NEEDED)!=0:
            return HMC_RESIZE
        return hfail(o,20104)
    hput(o,start,5)
    hput(o,start+8,need-16)
    hput(o,start+16,6)
    cursor=start+24
    at=8
    while at<56:
        cursor=heap_integer(o,cursor,hword(s,at))
        at=at+8
    if cursor!=start+need:
        return hfail(o,20105)
    hput(o,HMC_RESULT,start)
    hput(o,HMC_RESULT_N,need)
    return 0

def heap_digits(value:u64) -> u64:
    n=1
    while value>=10:
        value=value//10
        n=n+1
    return n

def heap_integer(o:mutbuf,at:u64,value:u64) -> u64:
    n=heap_digits(value)
    hput(o,at,2)
    hput(o,at+8,n)
    stop=at+16
    cursor=stop+n
    while cursor>stop:
        cursor=cursor-1
        store(o,cursor,48+value%10)
        value=value//10
    return stop+n
'''


def source_program(role, common=None):
    if common is None:
        from tools import generate_hia_heap_native_common as common
    source = {'requests': SOURCE, 'initial': INITIAL}[role]
    constants = {**common.C, **C}
    tree = ast.parse(source + '\n' + common.HELPERS)
    class Bind(ast.NodeTransformer):
        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load) and node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]), node)
            return node
    return ast.unparse(ast.fix_missing_locations(Bind().visit(tree))) + '\n'


def program(role):
    from tools.generate_hia_program_llvm_common import document
    return document(source_program(role), 'heap_native_' + role)


def main():
    from tools.generate_hia_program_llvm_common import render_assembly
    for role in ('requests', 'initial'):
        path = ROOT / 'examples/hia_bootstrap' / ('heap_native_' + role + '.hepta')
        path.write_text(render_assembly(program(role)))
        print(path.name, path.stat().st_size, flush=True)


if __name__ == '__main__':
    main()
