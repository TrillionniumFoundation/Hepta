"""Deterministic new call-result corpus; retained 87 flow rows stay byte-identical.

This module describes inputs and intended first refusals. Freezing expectations
uses the original host reference under explicit no-VM/no-native guards. It does
not run the old 177-call plan or any previous producer image.
"""
from __future__ import annotations
import copy
import json

TYPES = ('i8','u8','i16','u16','i32','u32','i64','u64','isize','usize',
         'bool','unit','buffer','chain','readbuf','mutbuf')
CALL_MESSAGES = {
    10: ('E_HIA_NAME','callee: invalid/reserved ASCII identifier'),
    11: ('E_HIA_CALL','unknown callee'),
    12: ('E_HIA_CALL','call arity mismatch'),
    13: ('E_HIA_CALL','call argument type mismatch'),
    14: ('E_HIA_RESOURCE','owner supplied twice to call'),
    15: ('E_HIA_LOAN','aliased exclusive call arguments'),
}
def param(name,typ): return {'name':name,'type':typ}
def instruction(op,args=(),out=(),**attrs):
    return {'op':op,'args':list(args),'out':[param(*p)for p in out],'attrs':attrs}
def function(name,params,ops=(),returns=(),term=None,entry='entry'):
    return {'name':name,'params':[param(*p)for p in params],'returns':list(returns),
            'effects':['alloc','read','write','trap'],'entry':entry,
            'blocks':[{'id':entry,'params':[param(*p)for p in params],'ops':list(ops),
                       'term':term or {'op':'ret','values':[]}}]}
def program(params=(),formals=(),args=None,callee='g',before=(),after=(),out=(),
            callee_returns=(),schema=9):
    if args is None: args=[name for name,_ in params]
    call=instruction('call',args,out,function=callee)
    caller=function('f',params,[*before,call,*after])
    target=function('g',[(f'p{i}',typ)for i,typ in enumerate(formals)],
                    returns=callee_returns,term={'op':'trap','code':'user'},entry='target_entry')
    return {'schema':f'hepta.hia.program.v{schema}','module':'call_result','functions':[caller,target]}
def wire(value):
    return json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def case(label,p,reason,*,category,operation=None,expected_code=None,expected_message=None):
    caller=p['functions'][0];block=caller['blocks'][0]
    if operation is None:
        operation=next(i for i,op in enumerate(block['ops'])if op['op']=='call')
    return {'label':label,'wire':wire(p),'expected_reason':reason,'category':category,
            'intended_call_location':[['function',caller['name']],['block',block['id']],
                                      ['operation',operation],['kind','instruction']],
            'intended_call_related_values':list(block['ops'][operation]['args']),
            'expected_reference_code':expected_code,
            'expected_reference_message':expected_message}

def additions():
    # Exhaust the original 16 x 16 single-argument call permission relation.
    # Accepted edges are exact type equality and mutbuf -> readbuf only.
    for actual in TYPES:
        for formal in TYPES:
            accepted=actual==formal or(actual=='mutbuf'and formal=='readbuf')
            yield case('call-type-'+actual+'-to-'+formal,
                       program([('x',actual)],[formal]),0 if accepted else 13,
                       category='complete-16x16-permission-relation')
    # All six new refusal branches and zero-argument acceptance in every v1-v9.
    for version in range(1,10):
        yield case(f'v{version}-zero-arg-accepted',program(schema=version),0,category='schema')
        yield case(f'v{version}-invalid-callee',program(callee='__hia_bad',schema=version),10,category='schema')
        yield case(f'v{version}-unknown-callee',program(callee='missing',schema=version),11,category='schema')
        yield case(f'v{version}-arity',program(formals=['u32'],schema=version),12,category='schema')
        yield case(f'v{version}-type',program([('x','u32')],['bool'],schema=version),13,category='schema')
        yield case(f'v{version}-duplicate-owner',
                   program([('x','buffer')],['buffer','buffer'],['x','x'],schema=version),14,category='schema')
        yield case(f'v{version}-exclusive-alias',
                   program([('x','mutbuf')],['mutbuf','readbuf'],['x','x'],schema=version),15,category='schema')
    for label,name in [('empty',''),('numeric-prefix','9bad'),('reserved-prefix','__hia_bad'),
                       ('dash','bad-name'),('newline','bad\nname'),('unicode','函数'),
                       ('non-bmp','𐐀'),('129-byte','g'*129),('null',None),('bool',True),
                       ('integer',0),('list',[]),('object',{})]:
        yield case('callee-identifier-'+label,program(callee=name),10,category='identifier-domain')
    yield case('callee-128-byte-valid-but-missing',program(callee='g'*128),11,category='identifier-domain')
    yield case('callee-escaped-control',program(callee='bad\tname'),10,category='identifier-domain')
    # Arity and complete related-values order, including values beyond the
    # compiler's own parameter count. These are raw input operands.
    for supplied,formal in [(0,1),(0,2),(1,0),(1,2),(2,0),(2,1)]:
        params=[(f'x{i}','u32')for i in range(supplied)]
        yield case(f'arity-{supplied}-vs-{formal}',program(params,['u32']*formal),12,category='arity')
    for count in (17,33,129):
        yield case('arity-full-duplicate-related-'+str(count),
                   program([('x','u32')],[],['x']*count),12,category='complete-related-values')
    yield case('arity-ordered-related',program([('x','u32'),('y','u8'),('z','bool')],[],
                   ['x','y','x','z','y']),12,category='complete-related-values')
    for typ in ('buffer','chain'):
        yield case('duplicate-owner-'+typ,program([('owner',typ)],[typ,typ],['owner','owner']),14,
                   category='owner-identity')
        yield case('distinct-owner-'+typ,program([('a',typ),('b',typ)],[typ,typ]),0,
                   category='owner-identity')
    for formals in [('mutbuf','mutbuf'),('mutbuf','readbuf'),('readbuf','mutbuf')]:
        yield case('alias-formals-'+'-'.join(formals),
                   program([('v','mutbuf')],formals,['v','v']),15,category='exclusive-alias')
    yield case('shared-formals-repeated-mutable-view',
               program([('v','mutbuf')],['readbuf','readbuf'],['v','v']),0,category='exclusive-alias')
    yield case('shared-formals-repeated-shared-view',
               program([('v','readbuf')],['readbuf','readbuf'],['v','v']),0,category='exclusive-alias')
    yield case('distinct-exclusive-roots',
               program([('a','mutbuf'),('b','mutbuf')],['mutbuf','mutbuf']),0,category='exclusive-alias')
    p=program([('owner','buffer')],['readbuf','readbuf'],['a','b'],
              before=[instruction('borrow.read',['owner'],[('a','readbuf')]),
                      instruction('borrow.read',['owner'],[('b','readbuf')])],
              after=[instruction('loan.end',['a']),instruction('loan.end',['b']),
                     instruction('owner.drop',['owner'])])
    yield case('distinct-shared-loans-one-root',p,0,category='exclusive-alias')
    # Multi-error precedence. Earlier context-dependent guards are intentionally
    # UNPROJECTED; a later call-type annotation must not mask them.
    p=program([('x','u32')],['u32'],['missing'],callee='__hia_bad')
    yield case('undefined-value-before-callee',p,1,category='first-error')
    p=program([('owner','buffer')],['u32'],['owner'],callee='__hia_bad',
              before=[instruction('owner.drop',['owner'])])
    yield case('consumed-value-before-callee',p,3,category='first-error')
    p=program([('x','u32')],['bool'],callee='__hia_bad')
    yield case('callee-name-before-parameter-type',p,10,category='first-error')
    yield case('unknown-callee-before-arity',program([('x','u32')],[],callee='missing'),11,
               category='first-error')
    yield case('arity-before-parameter-type',program([('x','u32'),('y','u32')],['bool']),12,
               category='first-error')
    p=program([('x','buffer'),('y','u32')],['buffer','bool'],
              before=[instruction('borrow.read',['x'],[('loan','readbuf')])])
    yield case('borrowed-owner-before-later-type',p,None,category='first-error',
               expected_code='E_HIA_LOAN',expected_message='owner moved/dropped/returned while borrowed')
    p=program([('x','mutbuf'),('y','u32')],['mutbuf','bool'],
              before=[instruction('borrow.read',['x'],[('loan','readbuf')])])
    yield case('suspended-view-before-later-type',p,None,category='first-error',
               expected_code='E_HIA_LOAN',expected_message='parent view is suspended until child loans end')
    p=program([('x','buffer'),('y','u32')],['buffer','buffer','bool'],['x','x','y'])
    yield case('duplicate-owner-before-later-type',p,14,category='first-error')
    p=program([('x','mutbuf'),('y','u32')],['mutbuf','readbuf','bool'],['x','x','y'])
    yield case('exclusive-alias-before-later-type',p,15,category='first-error')
    p=program([('x','u32'),('owner','buffer')],['bool','buffer','buffer'],['x','owner','owner'])
    yield case('first-type-before-later-duplicate-owner',p,13,category='first-error')
    p=program([('x','u32'),('v','mutbuf')],['bool','mutbuf','mutbuf'],['x','v','v'])
    yield case('first-type-before-later-alias',p,13,category='first-error')
    p=program([('owner','buffer')],['buffer','buffer'],['owner','owner'],
              before=[instruction('borrow.read',['owner'],[('loan','readbuf')])])
    yield case('owner-free-before-same-argument-duplicate',p,None,category='first-error',
               expected_code='E_HIA_LOAN',expected_message='owner moved/dropped/returned while borrowed')
    p=program([('v','mutbuf')],['mutbuf','mutbuf'],['v','v'],
              before=[instruction('borrow.read',['v'],[('loan','readbuf')])])
    yield case('access-before-same-argument-alias',p,None,category='first-error',
               expected_code='E_HIA_LOAN',expected_message='parent view is suspended until child loans end')
    p=program([('owner','buffer')],['bool'],
              before=[instruction('borrow.read',['owner'],[('loan','readbuf')])])
    yield case('type-before-borrowed-owner-same-argument',p,13,category='first-error')
    p=program([('v','mutbuf')],['bool'],
              before=[instruction('borrow.read',['v'],[('loan','readbuf')])])
    yield case('type-before-suspended-view-same-argument',p,13,category='first-error')
    p=program([('owner','buffer')],['buffer','bool'],['owner','owner'])
    yield case('type-before-duplicate-second-argument',p,13,category='first-error')
    p=program([('v','mutbuf')],['mutbuf','bool'],['v','v'])
    yield case('type-before-alias-second-argument',p,13,category='first-error')
    p=program([('owner','buffer'),('v','mutbuf')],['buffer','mutbuf','mutbuf'],['owner','v','v'],
              before=[instruction('borrow.read',['owner'],[('loan','readbuf')])])
    yield case('borrowed-owner-before-later-alias',p,None,category='first-error',
               expected_code='E_HIA_LOAN',expected_message='owner moved/dropped/returned while borrowed')
    p=program([('v','mutbuf'),('owner','buffer')],['mutbuf','buffer','buffer'],['v','owner','owner'],
              before=[instruction('borrow.read',['v'],[('loan','readbuf')])])
    yield case('suspended-view-before-later-owner-duplicate',p,None,category='first-error',
               expected_code='E_HIA_LOAN',expected_message='parent view is suspended until child loans end')
    p=program([('x','u32')],['bool','u32'],['x','missing'])
    yield case('later-undefined-before-first-parameter-type',p,1,category='first-error')
    p=program([('x','u32'),('owner','buffer')],['bool','buffer'],['x','owner'],
              before=[instruction('owner.drop',['owner'])])
    yield case('later-consumed-before-first-parameter-type',p,3,category='first-error')
    yield case('callee-name-before-arity',program([('x','u32')],[],callee='__hia_bad'),10,
               category='first-error')
    p=program([('owner','buffer')],[],
              before=[instruction('borrow.read',['owner'],[('loan','readbuf')])])
    yield case('arity-before-borrowed-owner',p,12,category='first-error')
    p=program([('x','u32')],['bool'],out=[('out','bool')],callee_returns=['u32'])
    yield case('argument-type-before-output-interface',p,13,category='first-error')
    p=program([('x','u32')],['u32'],out=[('out','bool')],callee_returns=['u32'])
    yield case('output-interface-remains-unprojected',p,None,category='first-error',
               expected_code='E_HIA_TYPE',expected_message="call: output types must be ['u32']")
    p=program(callee='missing');p['functions'][0]['effects']=[]
    yield case('unknown-callee-before-later-effects',p,11,category='first-error')
    p=program(callee='missing');p['functions'][0]['blocks'][0]['term']={'op':'ret','values':['missing_later']}
    yield case('unknown-callee-before-later-return-value',p,11,category='first-error')
    p=program(callee='__hia_bad');p['functions'][0]['blocks'][0]['ops'][0]['attrs']['extra']=0
    yield case('exact-attrs-before-callee-name',p,None,category='first-error',
               expected_code='E_HIA_FORMAT',expected_message='call: expected exactly function attributes')
    p=program(callee='__hia_bad');p['functions'][0]['blocks'][0]['ops'][0]['op']='unknown.op'
    yield case('opcode-before-callee-name',p,None,category='first-error',operation=0,
               expected_code='E_HIA_OPCODE',expected_message='unsupported opcode unknown.op')
    p=program(callee='__hia_bad');p['exports']=['missing_export']
    yield case('export-before-call-body',p,None,category='first-error',
               expected_code='E_HIA_CALL',expected_message='explicit export names a missing function')
    p=program(callee='__hia_bad');p['functions'][1]['params'].append(param('bad','invalid'))
    p['functions'][1]['blocks'][0]['params'].append(param('bad','invalid'))
    yield case('later-shape-before-earlier-call-body',p,None,category='first-error',
               expected_code='E_HIA_TYPE',expected_message='type is outside the closed primitive profile')
    p=program(callee='__hia_bad');p['schema']='invalid'
    yield case('schema-before-call-body',p,None,category='first-error',
               expected_code='E_HIA_SCHEMA',expected_message='unsupported program schema')
    # Original source coordinates and complete escaped identifier content.
    p=program(callee='missing',before=[instruction('const',out=[('k0','u32')],value=0),
             instruction('const',out=[('k1','u32')],value=1),
             instruction('const',out=[('k2','u32')],value=2)])
    yield case('call-operation-index-three',p,11,category='location')
    p=program(callee='missing');p['functions'][0]['name']='f'*128
    p['functions'][0]['entry']='b'*128;p['functions'][0]['blocks'][0]['id']='b'*128
    yield case('full-128-byte-call-location',p,11,category='location')
    p=program(callee='missing');row=case('escaped-call-location',p,11,category='location')
    row['wire']=row['wire'].replace(b'"name":"f"',b'"name":"\\u0066"',1).replace(
        b'"id":"entry"',b'"id":"\\u0065ntry"',1)
    yield row
    # Ordinary Core retains its integer-only wire. These are not full-JSON
    # instruction-profile cases and cannot be reclassified as callee errors.
    for number in ('1.0','1e0','-0.0','1e999'):
        p=program(callee=0);row=case('core-number-domain-'+number,p,None,category='wire-domain',
             expected_code='E_HIA_FORMAT',expected_message='invalid/deep UTF-8 JSON')
        row['wire']=row['wire'].replace(b'"function":0',b'"function":'+number.encode(),1)
        yield row
