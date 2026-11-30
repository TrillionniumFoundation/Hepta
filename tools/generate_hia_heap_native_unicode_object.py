"""Reconstruct only the original UnicodeEncodeError's complete JSON object.

The ordinary freezer keeps its refusal unchanged. These private roles reuse
its complete canonical serializer and actual owned Value capture. The raw
role accepts only a real detail-5 conversion, emits the exact WTF8 canonical
string, and checks all character/span facts again after emission. It grants
no successful JSON-freeze or heap authority.
"""
import ast
from hashlib import sha256
from pathlib import Path

RAW_SOURCE_SHA256='8db8577a31f400e6c2e6b1d252628e66c87514739a6a25ba62a769ea65d34d3e'
VALUE_SOURCE_SHA256='bf96a1bfae30d085e69dc52864c186ae4ab2e2fbbea667f58f26523b9b2540d0'
RAW_REQUEST=int.from_bytes(b'HIAHUE01','little')
RAW_REPLY=int.from_bytes(b'HIAHUER1','little')

ENTRY=r'''
def heap_unicode_error_object(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)<128 or length(w)<131072 or read64(s,0)!=PRIVATE_REQUEST:
        return 4294967293
    if length(o)<128:
        return 4294967294
    action=read64(s,8)
    root=read64(s,16)
    jn=read64(s,24)
    an=read64(s,32)
    limit=read64(s,40)
    if action>1 or jn==0 or an<64 or jn>length(s)-128 or an!=length(s)-128-jn:
        return 4294967293
    if limit!=0 and (limit<640 or limit>2147483647):
        return 4294967293
    i=48
    while i<128:
        if read64(s,i)!=0:
            return 4294967293
        i=i+8
    if an>length(w)-16384 or arena_valid(s,w,128+jn,an,jn)==False or root>=read64(s,128+jn+8):
        return 4294967293
    if strings_valid(s,128+jn)==False:
        return 4294967293
    i=0
    while i<an:
        store(w,i,byte(s,128+jn+i))
        i=i+1
    p=length(w)-16384
    zero(w,p,128)
    put(w,p+8,root)
    put(w,p+24,limit)
    put(w,p+56,18446744073709551615)
    error=serialize(s,o,w)
    if error!=0 or get(w,p+16)!=0 or get(w,p+40)!=0 or get(w,p+56)==18446744073709551615:
        return 4294967293
    needed=get(w,56)
    chars=get(w,p+32)
    first=get(w,p+56)
    end=get(w,p+64)
    point=get(w,p+72)
    span_state=get(w,p+80)
    if needed==0 or first>=end or end>chars or point<55296 or point>57343 or (span_state!=1 and span_state!=2):
        return 4294967293
    if action==1:
        if needed>length(o)-128:
            return 4294967294
        put(w,p,1)
        put(w,p+32,0)
        put(w,p+40,0)
        put(w,p+48,0)
        put(w,p+56,18446744073709551615)
        put(w,p+64,0)
        put(w,p+72,0)
        put(w,p+80,0)
        if serialize(s,o,w)!=0 or get(w,p+16)!=0 or get(w,p+40)!=0 or get(w,56)!=needed:
            return 4294967293
        if get(w,p+32)!=chars or get(w,p+56)!=first or get(w,p+64)!=end or get(w,p+72)!=point or get(w,p+80)!=span_state:
            return 4294967293
    zero(o,0,128)
    put(o,0,PRIVATE_REPLY)
    put(o,16,5)
    put(o,24,needed)
    put(o,40,chars)
    put(o,48,first)
    put(o,56,end)
    put(o,64,point)
    return 0
'''


def _capture(module,expected):
    path=Path(module.__file__)
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError('unreviewed Unicode source: '+str(path))
    return raw


def _reachable(tree):
    functions={node.name:node for node in tree.body}
    assert len(functions)==len(tree.body)and all(isinstance(n,ast.FunctionDef)for n in tree.body)
    pending=[tree.body[0].name];selected=set(pending)
    while pending:
        for call in ast.walk(functions[pending.pop()]):
            if isinstance(call,ast.Call):
                assert isinstance(call.func,ast.Name)
                if call.func.id in functions and call.func.id not in selected:
                    selected.add(call.func.id);pending.append(call.func.id)
    tree.body=[node for node in tree.body if node.name in selected]
    return tree


def raw_source_program():
    from tools import generate_hia_background_optimizer_freeze as base
    _capture(base,RAW_SOURCE_SHA256)
    prior=ast.parse(base.source_program())
    assert prior.body[0].name=='background_optimizer_freeze'
    body=ast.parse(ENTRY.replace('PRIVATE_REQUEST',str(RAW_REQUEST)).replace('PRIVATE_REPLY',str(RAW_REPLY)))
    body.body+=prior.body[1:]
    body=_reachable(body)
    original={node.name:ast.dump(node)for node in prior.body[1:]}
    assert all(ast.dump(node)==original[node.name]for node in body.body[1:])
    return ast.unparse(ast.fix_missing_locations(body))+'\n'


def value_source_program():
    from tools import generate_hia_background_optimizer_value_freeze as base
    _capture(base,VALUE_SOURCE_SHA256)
    original=ast.parse(base.SOURCE)
    bodies={node.name:ast.unparse(node)for node in original.body}
    freezing=bodies['freezing']
    old='''        if status != 0 or get(o, RP + 24) > MAX - 128:
            return fail(o, 9, status)'''
    new='''        if status != 0 or get(o, RP + 16) != 5 or get(o, RP + 24) > MAX - 128:
            return fail(o, 9, status)
        if get(o, RP + 48) >= get(o, RP + 56) or get(o, RP + 56) > get(o, RP + 40) or get(o, RP + 64) < 55296 or get(o, RP + 64) > 57343:
            return fail(o, 9, 201)
        put(o, DETAIL, 5)
        put(o, UCHAR, get(o, RP + 40))
        put(o, USTART, get(o, RP + 48))
        put(o, UEND, get(o, RP + 56))
        put(o, UCP, get(o, RP + 64))'''
    assert freezing.count(old)==1
    freezing=freezing.replace(old,new)
    old='return memory(o, 205, 0, get(o, EMIT), 3, ST, 64)'
    assert freezing.count(old)==1
    freezing=freezing.replace(old,'return memory(o, 205, 0, get(o, EMIT), 3, ST, 72)')
    old='''        if get(o, ST) != FREEZE_REPLY or get(o, ST + 8) != 0 or get(o, ST + 24) != get(o, FROZEN):
            return fail(o, 9, 205)'''
    new='''        if get(o, ST) != FREEZE_REPLY or get(o, ST + 8) != 0 or get(o, ST + 16) != 5 or get(o, ST + 24) != get(o, FROZEN):
            return fail(o, 9, 205)
        if get(o, ST + 40) != get(o, UCHAR) or get(o, ST + 48) != get(o, USTART) or get(o, ST + 56) != get(o, UEND) or get(o, ST + 64) != get(o, UCP):
            return fail(o, 9, 206)'''
    assert freezing.count(old)==1
    bodies['freezing']=freezing.replace(old,new)
    finish=bodies['finish']
    old='''        zero(o, CAP, 24)'''
    new='''        zero(o, CAP, 24)
        put(o, 72, get(o, UCHAR))
        put(o, 80, get(o, USTART))
        put(o, 88, get(o, UEND))
        put(o, 96, get(o, UCP))'''
    assert finish.count(old)==1
    bodies['finish']=finish.replace(old,new)
    constants=dict(base.C)
    constants.update({key:int.from_bytes(raw,'little')for key,raw in{
        'MAGIC':b'HIAHUQ01','NEW_MAGIC':b'HIAHUQ01',
        'REPLY':b'HIAHUR01','NEW_REPLY':b'HIAHUR01',
        'CONTEXT':b'HIAHUC01','NEW_CONTEXT':b'HIAHUC01',
        'FREEZE_REQUEST':b'HIAHUE01','FREEZE_REPLY':b'HIAHUER1'}.items()})
    tree=ast.parse('\n\n'.join(bodies[node.name]for node in original.body))
    class Bind(ast.NodeTransformer):
        def visit_Name(self,node):
            if isinstance(node.ctx,ast.Load)and node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]),node)
            return node
    return ast.unparse(ast.fix_missing_locations(Bind().visit(tree)))+'\n'


def source_program(role):
    if role=='raw':return raw_source_program()
    if role=='value':return value_source_program()
    raise ValueError(role)
