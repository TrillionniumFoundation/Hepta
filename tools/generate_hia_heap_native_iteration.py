"""Custodied exact-dict copy and iteration for the native heap owner.

The four original mechanical operations use the existing private dictionary
copy and live Q02 iterator.  This fixed role does not advertise general user
iteration.  Its complete native transition body is selected from the common
object author, with separate source, temporary, continuation and final-result
custody.  Native Value errors retain their actual canonical exception objects.
"""
import ast

C = dict(
    HN_PHASE=15360, HN_SEQUENCE=15368, HN_OPERATION=15376,
    HN_IDENTIFIER=15384, HN_SHADOW=15392,
    HN_POOL=15400, HN_POOL_N=15408, HN_POOL_CAP=15416,
    HN_FIRST_ID=15424, HN_RESULT=15432,
    HN_PREFIX=15440, HN_PREFIX_N=15448,
    HN_SOURCE_COPY=15488, HN_OUTER_COPY=15520,
    HN_OWNER_COPY=15648, HN_RESULT_COPY=15712,
    HN_CAPTURE_N=384, HN_SHADOW_N=4096,
)

ENTRY = r'''
def heap_iteration(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w)!=0 or length(o)<HMC_DATA:
        return HMC_BAD
    if length(s)==0:
        return hn_step(o)
    if length(s)==8 and hword(s,0)==1:
        if hn_enter(o):
            return 0
        return 1
    return HMC_BAD
'''

SOURCE = r'''
def hn_code(value:u32) -> u64:
    return value

def hn_shadow(o:mutbuf) -> u64:
    at=hget(o,HN_SHADOW)
    if at<HMC_DATA or at%8!=0 or hspan(o,at,HN_SHADOW_N)==False:
        return 0
    if hget(o,HMC_DATA_NEXT)<at+HN_SHADOW_N:
        return 0
    return at

def hn_equal(o:mutbuf,a:u64,b:u64,n:u64) -> bool:
    if hspan(o,a,n)==False or hspan(o,b,n)==False:
        return False
    i=0
    while i<n:
        if byte(o,a+i)!=byte(o,b+i):
            return False
        i=i+1
    return True

def hn_capture(o:mutbuf) -> bool:
    at=hn_shadow(o)
    if at==0:
        return False
    hput(o,HN_POOL,hget(o,HMC_POOL))
    hput(o,HN_POOL_N,hget(o,HMC_POOL_N))
    hput(o,HN_POOL_CAP,hget(o,HMC_POOL_CAP))
    hwithin(o,at,HMC_TEMP,HMC_TEMP_END-HMC_TEMP)
    hwithin(o,at+512,HO_PHASE,584)
    hwithin(o,at+1152,HN_PHASE,HN_CAPTURE_N)
    n=hget(o,HO_WIRE_N)
    wire=hget(o,HO_WIRE)
    if n>80 or (n==0 and wire!=0):
        return False
    if n!=0:
        if wire<HMC_DATA or hspan(o,wire,n)==False:
            return False
        hwithin(o,at+1536,wire,n)
    n=hget(o,HO_ERROR_MESSAGE_N)
    message=hget(o,HO_ERROR_MESSAGE)
    if n>64 or (n==0 and message!=0):
        return False
    if n!=0:
        if message<HMC_DATA or hspan(o,message,n)==False:
            return False
        hwithin(o,at+1664,message,n)
    hput(o,at+1816,hget(o,HMC_DATA_NEXT))
    hwithin(o,at+2048,HV_STATE,704)
    return True

def hn_source(o:mutbuf) -> bool:
    if hv_outer(o)==False or hget(o,HMC_OBJECT_FINISHED)!=0:
        return False
    if hget(o,HMC_RESULT)!=0 or hget(o,HMC_RESULT_N)!=0 or hget(o,HMC_VALUE)!=0:
        return False
    if hget(o,HMC_OBJECT_OUTCOME)!=HMC_MAX or hget(o,HMC_OBJECT_CLASSIFICATION)!=HMC_MAX:
        return False
    if hget(o,HN_SEQUENCE)!=hget(o,HMC_SEQUENCE) or hget(o,HN_OPERATION)!=hget(o,HMC_PRIMITIVE):
        return False
    if hget(o,HN_IDENTIFIER)!=hget(o,HMC_ISSUED+8):
        return False
    at=hn_shadow(o)
    slot=hp_slot(o,hget(o,HN_IDENTIFIER))
    if at==0 or slot==0:
        return False
    if hget(o,HN_POOL)!=hget(o,HMC_POOL) or hget(o,HN_POOL_N)!=hget(o,HMC_POOL_N) or hget(o,HN_POOL_CAP)!=hget(o,HMC_POOL_CAP):
        return False
    count=hget(o,HN_FIRST_ID)
    if count>576460752303423359 or count>hget(o,HMC_POOL_N):
        return False
    if hget(o,HN_PREFIX)!=at+HN_SHADOW_N or hget(o,HN_PREFIX_N)!=count*32:
        return False
    if hget(o,HN_PREFIX_N)>hget(o,HMC_DATA_NEXT)-hget(o,HN_PREFIX):
        return False
    if hn_equal(o,hget(o,HMC_POOL),hget(o,HN_PREFIX),hget(o,HN_PREFIX_N))==False:
        return False
    if hget(o,at+1816)!=hget(o,HMC_DATA_NEXT):
        return False
    if hn_equal(o,slot,HN_SOURCE_COPY,32)==False or hn_equal(o,HMC_ISSUED,HN_OUTER_COPY,128)==False:
        return False
    if hn_equal(o,HMC_MAGIC_AT,HN_OWNER_COPY,64)==False:
        return False
    if hn_equal(o,HMC_TEMP,at,HMC_TEMP_END-HMC_TEMP)==False or hn_equal(o,HO_PHASE,at+512,584)==False:
        return False
    if hn_equal(o,HN_PHASE,at+1152,HN_CAPTURE_N)==False:
        return False
    i=0
    while i<704:
        location=HV_STATE+i
        if location<HV_RETURN or location>=HV_RETURNED+8:
            if byte(o,location)!=byte(o,at+2048+i):
                return False
        i=i+1
    pending=hget(o,HV_PENDING)
    if pending!=2:
        if hn_equal(o,HV_RETURN,at+2048+HV_RETURN-HV_STATE,16)==False:
            return False
    elif hget(o,HV_RETURNED)>1 or (hget(o,HV_RETURNED)==0 and hget(o,HV_RETURN)!=HMC_MAX):
        return False
    n=hget(o,HO_WIRE_N)
    if n>80 or hn_equal(o,hget(o,HO_WIRE),at+1536,n)==False:
        return False
    n=hget(o,HO_ERROR_MESSAGE_N)
    if n>64 or hn_equal(o,hget(o,HO_ERROR_MESSAGE),at+1664,n)==False:
        return False
    if hget(o,HN_RESULT_COPY)!=0:
        result=hp_slot(o,hget(o,HN_RESULT))
        if result==0 or hn_equal(o,result,HN_RESULT_COPY,32)==False:
            return False
    return True

def hn_start(o:mutbuf) -> u32:
    if hv_outer(o)==False or hget(o,HN_SEQUENCE)==hget(o,HMC_SEQUENCE):
        return hfail(o,44001)
    operation=hget(o,HMC_PRIMITIVE)
    if operation!=HP_COPY and operation!=HP_ITER_VALUES and operation!=HP_NEXT and operation!=HP_ITER_KEYS:
        return hfail(o,44002)
    if hget(o,HMC_PROFILE)!=HMC_HEAP and hget(o,HMC_PROFILE)!=HMC_STATIC:
        return hfail(o,44003)
    if hget(o,HMC_OBJECT_FINISHED)!=0 or hget(o,HMC_RESULT)!=0 or hget(o,HMC_RESULT_N)!=0 or hget(o,HMC_VALUE)!=0:
        return hfail(o,44004)
    if hget(o,HMC_OBJECT_OUTCOME)!=HMC_MAX or hget(o,HMC_OBJECT_CLASSIFICATION)!=HMC_MAX:
        return hfail(o,44005)
    i=16
    while i<56:
        if hget(o,HMC_ISSUED+i)!=0:
            return hfail(o,44006)
        i=i+8
    i=80
    while i<128:
        if hget(o,HMC_ISSUED+i)!=0:
            return hfail(o,44007)
        i=i+8
    if hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or hget(o,HI_PENDING)!=0 or hget(o,HO_PHASE)!=0:
        return hfail(o,44008)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
            return hfail(o,44009)
        i=i+32
    slot=hp_slot(o,hget(o,HMC_ISSUED+8))
    if slot==0:
        return hfail(o,44010)
    count=hget(o,HMC_POOL_N)
    if count>576460752303423359:
        return hfail(o,44012)
    at=halloc(o,HN_SHADOW_N+count*32)
    if at==0:
        return HMC_RESIZE
    hzero(o,at,HN_SHADOW_N)
    hzero(o,HN_PHASE,HN_CAPTURE_N)
    hzero(o,HO_PHASE,584)
    hput(o,HN_PHASE,1)
    hput(o,HN_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,HN_OPERATION,operation)
    hput(o,HN_IDENTIFIER,hget(o,HMC_ISSUED+8))
    hput(o,HN_SHADOW,at)
    hput(o,HN_FIRST_ID,count)
    hput(o,HN_PREFIX,at+HN_SHADOW_N)
    hput(o,HN_PREFIX_N,count*32)
    hwithin(o,at+HN_SHADOW_N,hget(o,HMC_POOL),count*32)
    hwithin(o,HN_SOURCE_COPY,slot,32)
    hwithin(o,HN_OUTER_COPY,HMC_ISSUED,128)
    hwithin(o,HN_OWNER_COPY,HMC_MAGIC_AT,64)
    if hn_capture(o)==False:
        return hfail(o,44011)
    return HMC_CONTINUE

def hn_enter(o:mutbuf) -> bool:
    if hget(o,HN_PHASE)!=1 or hn_source(o)==False or hv_enter(o)==False:
        return False
    return hn_capture(o)

def hn_prepare(o:mutbuf) -> u32:
    if hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or hget(o,HI_PENDING)!=0 or hget(o,HO_SEQUENCE)!=hget(o,HMC_SEQUENCE):
        return hfail(o,44020)
    outcome=hget(o,HO_OUTCOME)
    if outcome>1 or hget(o,HO_EXHAUSTED)>1:
        return hfail(o,44021)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
            return hfail(o,44022)
        i=i+32
    identifier=hget(o,HO_RESULT_ID)
    have=1
    if outcome==0 and hget(o,HN_OPERATION)==HP_NEXT and hget(o,HO_EXHAUSTED)==1:
        have=0
    if have==1:
        if identifier!=hget(o,HN_FIRST_ID) or hget(o,HMC_POOL_N)!=identifier+1:
            return hfail(o,44023)
        slot=hp_slot(o,identifier)
        if slot==0:
            return hfail(o,44024)
        hput(o,HN_RESULT,identifier)
        hwithin(o,HN_RESULT_COPY,slot,32)
    elif identifier!=0 or hget(o,HMC_POOL_N)!=hget(o,HN_FIRST_ID):
        return hfail(o,44025)
    at=hget(o,HO_WIRE)
    n=hget(o,HO_WIRE_N)
    if outcome==1:
        if at!=0 or n!=0:
            return hfail(o,44026)
    elif at<HMC_DATA or n<17 or n>80 or hspan(o,at,n)==False or hget(o,at+8)!=n-16:
        return hfail(o,44027)
    if hv_saved_reply(o)==False:
        return hfail(o,44028)
    hput(o,HN_PHASE,2)
    return HMC_CONTINUE

def hn_finish(o:mutbuf) -> u32:
    if hn_source(o)==False or hv_saved_reply(o)==False or hget(o,HN_PHASE)!=2:
        return hfail(o,44030)
    hput(o,HMC_VALUE,hget(o,HO_RESULT_ID))
    hput(o,HMC_RESULT,hget(o,HO_WIRE))
    hput(o,HMC_RESULT_N,hget(o,HO_WIRE_N))
    hput(o,HMC_OBJECT_OUTCOME,hget(o,HO_OUTCOME))
    hput(o,HMC_OBJECT_CLASSIFICATION,0)
    hput(o,HMC_OBJECT_FINISHED,hget(o,HMC_SEQUENCE))
    hput(o,HO_PHASE,0)
    hput(o,HN_PHASE,3)
    return 0

def hn_step(o:mutbuf) -> u32:
    phase=hget(o,HN_PHASE)
    if phase==0 or phase==3:
        return hn_start(o)
    if phase!=1 and phase!=2:
        return hfail(o,44040)
    if hn_source(o)==False:
        return hfail(o,44041)
    if phase==2:
        return hn_finish(o)
    result=hn_code(hn_transition(o))
    if result!=HMC_CONTINUE and result!=HMC_RESIZE and result!=HV_CALL:
        return hfail(o,44042)
    if result==HMC_RESIZE and hget(o,HMC_RESIZE_NEEDED)<=length(o):
        return hfail(o,44043)
    if hn_capture(o)==False:
        return hfail(o,44044)
    return result
'''

TRANSITION_PREFIX = r'''
def hn_transition(o:mutbuf) -> u32:
    phase=hget(o,HO_PHASE)
    if phase==0:
        hput(o,HO_SEQUENCE,hget(o,HMC_SEQUENCE))
        hput(o,HO_IDENTIFIER,hget(o,HN_IDENTIFIER))
        operation=hget(o,HN_OPERATION)
        if operation==HP_COPY:
            return ho_again(o,32100)
        if operation==HP_ITER_VALUES or operation==HP_ITER_KEYS:
            return ho_again(o,32200)
        if operation==HP_NEXT:
            return ho_again(o,32300)
        return hfail(o,44050)
    if hget(o,HO_SEQUENCE)!=hget(o,HMC_SEQUENCE) or ho_slot(o)==0:
        return hfail(o,44051)
    if phase>=32900 and phase<32999:
        return ho_exception(o)
    if phase==32800 or phase==32801:
        return ho_drop_temporaries(o)
    if phase==32999:
        return hn_prepare(o)
'''


def transition_source(objects):
    """Retain all ten original copy/iterator branches without edits."""
    original = next(n for n in ast.parse(objects.SOURCE).body if n.name == 'ho_step')
    phases = {32100, 32101, 32200, 32201, 32300, 32301,
              32303, 32304, 32400, 32401}
    selected = []
    for node in original.body:
        if not isinstance(node, ast.If) or not isinstance(node.test, ast.Compare):
            continue
        test = node.test
        if (isinstance(test.left, ast.Name) and test.left.id == 'phase'
                and len(test.ops) == 1 and isinstance(test.ops[0], ast.Eq)
                and isinstance(test.comparators[0], ast.Constant)
                and test.comparators[0].value in phases):
            selected.append(node)
    assert len(selected) == len(phases)
    result = ast.parse(TRANSITION_PREFIX)
    result.body[0].body.extend(selected)
    result.body[0].body.append(ast.parse('return hfail(o,44052)').body[0])
    return ast.unparse(ast.fix_missing_locations(result)) + '\n'


def bind(source, common, protocol, pool, wire, objects):
    combined = source + '\n' + SOURCE + '\n' + transition_source(objects)
    tree = ast.parse(combined)
    class Constants(ast.NodeTransformer):
        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load) and node.id in C:
                return ast.copy_location(ast.Constant(C[node.id]), node)
            return node
    partial = ast.unparse(ast.fix_missing_locations(Constants().visit(tree)))
    bound = ast.parse(objects.bind(partial, common, protocol, pool, wire))
    functions = {node.name: node for node in bound.body}
    assert len(functions) == len(bound.body)
    assert all(isinstance(node, ast.FunctionDef) for node in bound.body)
    selected = {node.name for node in ast.parse(source).body}
    pending = list(selected)
    while pending:
        for call in ast.walk(functions[pending.pop()]):
            if isinstance(call, ast.Call):
                assert isinstance(call.func, ast.Name)
                name = call.func.id
                if name in functions and name not in selected:
                    selected.add(name)
                    pending.append(name)
    bound.body = [node for node in bound.body if node.name in selected]
    return ast.unparse(ast.fix_missing_locations(bound)) + '\n'


def program():
    from tools import generate_hia_heap_native_common as common
    from tools import generate_hia_heap_native_value_protocol as protocol
    from tools import generate_hia_heap_native_pool as pool
    from tools import generate_hia_heap_native_wire as wire
    from tools import generate_hia_heap_native_objects as objects
    from tools.generate_hia_program_llvm_common import document
    return document(bind(ENTRY, common, protocol, pool, wire, objects), 'heap_iteration')


def render():
    from tools.generate_hia_program_llvm_common import render_assembly
    return render_assembly(program())


if __name__ == '__main__':
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/heap_native_iteration.hepta'
    path.write_text(render())
