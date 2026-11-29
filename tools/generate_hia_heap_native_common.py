"""Private shared ABI for the complete heap and static mechanical owner.

This is composition source, not a public admission endpoint.  The public
native bridge creates one private state and supplies all fixed dependencies.
No request supplies a callback, Value entry, kernel address or source fact.
Heap and static dispatch share one append-only Value pool, graph codec,
verified-program capture, sorted freezer, exception and cleanup engine.
"""

# Heap and static policy images remain byte-identical.  These offsets belong
# solely to their mechanical adapter, not to either old image's workspace.
C = dict(
    HMC_MAGIC=int.from_bytes(b'HIAHMC01', 'little'),
    HMC_RECEIPT=int.from_bytes(b'HIAHMCR1', 'little'),
    HMC_BAD=4294967281, HMC_EFFECT=64, HMC_CONTINUE=65, HMC_RESIZE=66,
    HMC_MAX=18446744073709551615,
    HMC_MAGIC_AT=192, HMC_SELF=200, HMC_ROOT=208, HMC_PID=216,
    HMC_PHASE=256, HMC_PROFILE=264, HMC_MODE=272,
    HMC_ERROR=280, HMC_DETAIL=288, HMC_PENDING=296,
    HMC_SEQUENCE=304, HMC_COMPLETED=312,
    HMC_PRIMITIVE=320, HMC_RESUME=328,
    HMC_OLD_SEQUENCE=336, HMC_OLD_COMPLETED=344,
    HMC_REQUEST=352, HMC_A=360, HMC_B=368, HMC_C=376, HMC_D=384,
    HMC_GRAPH=392, HMC_GRAPH_N=400, HMC_VALUE=408,
    HMC_NEEDED=416, HMC_RESULT=424, HMC_RESULT_N=432,
    HMC_STATE=440, HMC_FLAGS=448, HMC_PARENT_PROFILE=456,
    HMC_ALLOW_HEAP_CALLBACK=464, HMC_ROOT_GENERATION=472,
    HMC_UNKNOWN=480, HMC_CLEANUP_KNOWN=488, HMC_NEEDS_CLEANUP=496,
    HMC_EFFECT_AT=512, HMC_RECEIPT_AT=640,
    HMC_INPUT=776, HMC_INPUT_N=784, HMC_OUTPUT=792, HMC_OUTPUT_N=800,
    HMC_WORK=808, HMC_WORK_N=816, HMC_MAPS=832,
    HMC_POOL=1088, HMC_POOL_N=1096, HMC_POOL_CAP=1104,
    HMC_SAVED_RESUME=1112, HMC_SAVED_PROFILE=1120,
    HMC_DATA_NEXT=1128, HMC_RESIZE_NEEDED=1136,
    HMC_ISSUED=1152,
    HMC_OBJECT_OUTCOME=1880, HMC_OBJECT_FINISHED=1888,
    HMC_OBJECT_CLASSIFICATION=1896,
    HMC_TEMP=3072, HMC_TEMP_END=3584,
    HMC_POOL_PENDING=3584, HMC_POOL_PENDING_ID=3616,
    HMC_POOL_PENDING_ACTIVE=3624, HMC_POOL_PENDING_SLOT=3632,
    HMC_OBJECT_STATE=4096, HMC_OBJECT_STATE_END=6144,
    HMC_VALUE_REPLY=16384,
    HMC_DATA=32768,
    HMC_HEAP=1, HMC_STATIC=2, HMC_LIVE=3, HMC_PAYLOAD=4,
    # Fixed private primitive numbers.  Each result is the old wire result,
    # never a precomputed policy verdict.  Flags distinguish the old exact
    # metadata integer convention and explicit fresh verification profile.
    HP_METADATA=1, HP_VERIFY=2, HP_DOCUMENT=3, HP_ATTRIBUTE=4,
    HP_CONTAINS=5, HP_STRING=6, HP_SEQUENCE_TYPE=7, HP_TUPLE=8,
    HP_LENGTH=9, HP_INDEX=10, HP_RELEASE=11, HP_STATIC=12,
    HP_LIVE=13, HP_PAYLOAD=14, HP_HASH=15, HP_SET_ITEM=16,
    HP_GET_ITEM=17, HP_BINARY_INT=18,
    HP_COPY=19, HP_KEY_SET=20, HP_NOT_EQUAL=21,
    HP_ITER_VALUES=22, HP_NEXT=23, HP_ITER_KEYS=24,
    HP_POOL_ADD=25, HP_HEAP=26, HP_STATIC_INITIAL=27,
    HP_GROW_WORK=28, HP_GROW_OUTPUT=29,
    HP_WIRE_INITIAL=30, HP_WIRE_TERMINAL=31,
    HP_MAX=31,
)

# Profile phase reservations: common setup/cleanup 0..9999, STATIC
# 10000..19999, HEAP 20000..29999, Value/graph 30000..49999,
# live/payload 50000..59999.  A profile consumes its one completion before
# issuing another primitive.  The fixed bridge alone writes the receipt.
HELPERS = r'''
def hget(o:mutbuf,at:u64) -> u64:
    value=0
    i=0
    while i<8:
        value=value|(byte(o,at+i)<<(i*8))
        i=i+1
    return value

def hword(s:readbuf,at:u64) -> u64:
    value=0
    i=0
    while i<8:
        value=value|(byte(s,at+i)<<(i*8))
        i=i+1
    return value

def hput(o:mutbuf,at:u64,value:u64) -> u64:
    i=0
    while i<8:
        store(o,at+i,(value>>(i*8))&255)
        i=i+1
    return 0

def hzero(o:mutbuf,at:u64,n:u64) -> u64:
    i=0
    while i<n:
        store(o,at+i,0)
        i=i+1
    return 0

def hwithin(o:mutbuf,destination:u64,source:u64,n:u64) -> u64:
    if destination<=source:
        i=0
        while i<n:
            store(o,destination+i,byte(o,source+i))
            i=i+1
    else:
        i=n
        while i!=0:
            i=i-1
            store(o,destination+i,byte(o,source+i))
    return 0

def hcopy(s:readbuf,o:mutbuf,destination:u64,source:u64,n:u64) -> u64:
    i=0
    while i<n:
        store(o,destination+i,byte(s,source+i))
        i=i+1
    return 0

def hspan(o:mutbuf,at:u64,n:u64) -> bool:
    if at>length(o):
        return False
    return n<=length(o)-at

def halloc(o:mutbuf,n:u64) -> u64:
    at=hget(o,HMC_DATA_NEXT)
    if at==0:
        at=HMC_DATA
    if at<HMC_DATA or at%8!=0 or n>HMC_MAX-at or n+at>HMC_MAX-7:
        hput(o,HMC_ERROR,1)
        hput(o,HMC_DETAIL,6)
        return 0
    end=(at+n+7)&18446744073709551608
    if end>length(o):
        hput(o,HMC_RESIZE_NEEDED,end)
        return 0
    hput(o,HMC_DATA_NEXT,end)
    return at

def hfail(o:mutbuf,detail:u64) -> u32:
    if length(o)>=HMC_DATA:
        hput(o,HMC_ERROR,1)
        hput(o,HMC_DETAIL,detail)
        hput(o,HMC_STATE,2)
        hput(o,HMC_UNKNOWN,1)
        hput(o,HMC_CLEANUP_KNOWN,0)
    return HMC_BAD

def hagain(o:mutbuf,phase:u64) -> u32:
    hput(o,HMC_PHASE,phase)
    return HMC_CONTINUE

def heffect(o:mutbuf,operation:u64,a:u64,b:u64,c:u64,d:u64,graph:u64,n:u64,resume:u64) -> u32:
    if length(o)<HMC_DATA:
        return HMC_BAD
    if hget(o,HMC_MAGIC_AT)!=HMC_MAGIC or hget(o,HMC_STATE)!=1 or hget(o,HMC_UNKNOWN)!=0 or hget(o,HMC_CLEANUP_KNOWN)!=1:
        return hfail(o,1)
    sequence=hget(o,HMC_SEQUENCE)
    if hget(o,HMC_PENDING)!=0 or sequence!=hget(o,HMC_COMPLETED) or sequence==HMC_MAX:
        return hfail(o,2)
    if operation==0 or operation>HP_MAX or resume==0:
        return hfail(o,3)
    if n==0:
        if graph!=0:
            return hfail(o,4)
    elif graph<HMC_DATA or hspan(o,graph,n)==False:
        return hfail(o,5)
    sequence=sequence+1
    hzero(o,HMC_EFFECT_AT,128)
    hzero(o,HMC_RECEIPT_AT,128)
    hput(o,HMC_EFFECT_AT,operation)
    hput(o,HMC_EFFECT_AT+8,a)
    hput(o,HMC_EFFECT_AT+16,b)
    hput(o,HMC_EFFECT_AT+24,c)
    hput(o,HMC_EFFECT_AT+32,d)
    hput(o,HMC_EFFECT_AT+40,graph)
    hput(o,HMC_EFFECT_AT+48,n)
    hput(o,HMC_EFFECT_AT+56,resume)
    hput(o,HMC_EFFECT_AT+64,sequence)
    hput(o,HMC_EFFECT_AT+72,hget(o,HMC_FLAGS))
    hwithin(o,HMC_ISSUED,HMC_EFFECT_AT,128)
    hput(o,HMC_SEQUENCE,sequence)
    hput(o,HMC_PRIMITIVE,operation)
    hput(o,HMC_RESUME,resume)
    hput(o,HMC_PENDING,1)
    hput(o,HMC_RESULT,0)
    hput(o,HMC_RESULT_N,0)
    hput(o,HMC_VALUE,0)
    hput(o,HMC_OBJECT_OUTCOME,HMC_MAX)
    hput(o,HMC_OBJECT_FINISHED,0)
    hput(o,HMC_OBJECT_CLASSIFICATION,HMC_MAX)
    return HMC_EFFECT

def hcompletion(o:mutbuf,operation:u64,resume:u64) -> bool:
    if length(o)<HMC_DATA or hget(o,HMC_MAGIC_AT)!=HMC_MAGIC or hget(o,HMC_STATE)!=1 or hget(o,HMC_UNKNOWN)!=0 or hget(o,HMC_CLEANUP_KNOWN)!=1:
        return False
    sequence=hget(o,HMC_SEQUENCE)
    if hget(o,HMC_PENDING)!=1 or sequence==0 or sequence-1!=hget(o,HMC_COMPLETED):
        return False
    if hget(o,HMC_PRIMITIVE)!=operation or hget(o,HMC_RESUME)!=resume:
        return False
    at=0
    while at<128:
        if byte(o,HMC_EFFECT_AT+at)!=byte(o,HMC_ISSUED+at):
            return False
        at=at+1
    if hget(o,HMC_EFFECT_AT)!=operation or hget(o,HMC_EFFECT_AT+56)!=resume or hget(o,HMC_EFFECT_AT+64)!=sequence:
        return False
    if hget(o,HMC_RECEIPT_AT)!=HMC_RECEIPT or hget(o,HMC_RECEIPT_AT+8)!=sequence:
        return False
    if hget(o,HMC_RECEIPT_AT+16)>2 or hget(o,HMC_RECEIPT_AT+48)>1:
        return False
    if hget(o,HMC_RECEIPT_AT+16)==2 or hget(o,HMC_RECEIPT_AT+48)==0:
        hput(o,HMC_UNKNOWN,1)
        hput(o,HMC_CLEANUP_KNOWN,0)
        hput(o,HMC_STATE,2)
        return False
    at=56
    while at<128:
        if hget(o,HMC_RECEIPT_AT+at)!=0:
            return False
        at=at+8
    graph=hget(o,HMC_RECEIPT_AT+24)
    n=hget(o,HMC_RECEIPT_AT+32)
    if n==0:
        if graph!=0:
            return False
    elif graph<HMC_DATA or hspan(o,graph,n)==False:
        return False
    hput(o,HMC_RESULT,graph)
    hput(o,HMC_RESULT_N,n)
    hput(o,HMC_VALUE,hget(o,HMC_RECEIPT_AT+40))
    hput(o,HMC_CLEANUP_KNOWN,1)
    hput(o,HMC_COMPLETED,sequence)
    hput(o,HMC_PENDING,0)
    return True
'''


def bind(source):
    """Use the repository's normal literal binder after concatenating helpers."""
    import ast
    tree = ast.parse(source + '\n' + HELPERS)
    class Constants(ast.NodeTransformer):
        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load) and node.id in C:
                return ast.copy_location(ast.Constant(C[node.id]), node)
            return node
    return ast.unparse(ast.fix_missing_locations(Constants().visit(tree))) + '\n'
