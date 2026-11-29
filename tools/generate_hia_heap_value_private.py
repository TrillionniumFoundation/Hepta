"""Add the closed heap dictionary primitives to the complete current Value.

This author consumes the whole cancellation15 owner/core HIA sources, keeps
every other function and every Q01..Q22 domain, and adds one private magic.
The private operations reuse the actual arena, mutex, capability registry,
allocation retry, cancellation and deferred-release paths.  They introduce
neither a foreign object pool nor a public callback/provider authority.
"""
from __future__ import annotations

import ast
import copy
import hashlib
import json
from pathlib import Path

from hepta.hia_agent_assembly import _parse_assembly_document, _render_assembly_document
from tools.generate_hia_system_jobctl_request import RequestBuilder
from tools.generate_hia_selfhost import compact_authoring_cfg, total_scalar_functions

ROOT = Path(__file__).resolve().parents[1]
PRIVATE_MAGIC = int.from_bytes(b'HIAHVP01', 'little')
ORIGINALS = {
    'owner': ('result_value_cancellation15_owner.hepta', 341402,
              'f404e89457a29f609282f08466aabacccefdc0994597060a85ab267141a6e213'),
    'core': ('result_value_cancellation15_core.hepta', 331903,
             '1c5004eb255e4fa62d50fa79ea11be5874206e5e08cf2aab18a16497923b85ae'),
}
C = dict(
    PRIVATE_MAGIC=PRIVATE_MAGIC, MAX=18446744073709551615,
    P_ERROR=160, G_PHASE=256, G_FEEDBACK=264,
    G_RANDOM=272, G_RN=280, G_RUSED=288, G_A=312, G_B=320,
    G_RESULT=336, G_INDEX=376, G_FOUND=384, G_COUNT=392,
    G_REQUIRED=400, G_PLAN=304, G_OP=440,
)

OWNER = r'''
def heap_private_begin(s:readbuf,o:mutbuf,w:mutbuf) -> u64:
    if length(s)!=128:
        return old_begin(s,o,w)
    magic=readword(s,0)
    if magic!=PRIVATE_MAGIC:
        return old_begin(s,o,w)
    operation=readword(s,8)
    reserved=readword(s,16)|readword(s,72)|readword(s,80)|readword(s,88)|readword(s,96)|readword(s,120)
    optional_b=readword(s,48)|readword(s,56)|readword(s,64)
    arg0=readword(s,104)
    arg1=readword(s,112)
    valid=operation>=1 and operation<=4 and reserved==0 and (operation==4 or optional_b==0) and (operation>=3 or arg0==0) and (operation==4 or arg1==0)
    if valid==False:
        return 4294967293
    zero(o,0,8192)
    put(o,8184,1)
    return owner_start(s,o)

def heap_private_graph_id(s:readbuf) -> u64:
    magic=readword(s,0)
    if magic==PRIVATE_MAGIC:
        return 1
    return old_graph_id(s)

def heap_private_finish(s:readbuf,o:mutbuf) -> u64:
    result=old_deferred_finish(s,o)
    magic=readword(s,0)
    if magic==PRIVATE_MAGIC:
        put(o,56,get(o,G_INDEX))
        put(o,64,get(o,G_PLAN))
        put(o,72,get(o,G_REQUIRED))
    return result
'''

CORE = r'''
def heap_private_core(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if readword(s,0)!=PRIVATE_MAGIC:
        return old_core(s,o,w)
    phase=get(o,G_PHASE)
    if phase==0:
        return heap_private_prepare(s,o,w)
    if phase==10:
        count=get(o,G_COUNT)
        if count==0:
            put(o,G_PHASE,20)
        else:
            random=allocate(w,16)
            if random==0:
                return growth(o,w)
            put(o,G_RANDOM,random)
            put(o,G_RN,16)
            put(o,G_RUSED,0)
            put(o,G_PHASE,11)
            return 5
    if get(o,G_PHASE)==11:
        result=get(o,G_FEEDBACK)
        if result==MAX-3:
            return 5
        if result==0 or result>=18446744073709547521 or result>get(o,G_RN)-get(o,G_RUSED):
            return cleanup_done(o,w,11)
        put(o,G_RUSED,get(o,G_RUSED)+result)
        if get(o,G_RUSED)!=get(o,G_RN):
            return 5
        put(o,G_PHASE,20)
    if get(o,G_PHASE)==20:
        action=heap_private_execute(s,o,w)
        if action==1 or action==10 or action==4:
            return action
        return cleanup_done(o,w,get(o,P_ERROR))
    return old_core(s,o,w)

def heap_private_prepare(s:readbuf,o:mutbuf,w:mutbuf) -> u64:
    zero(o,256,448)
    put(w,16,0)
    if get(w,112)>=4096:
        collect(w)
    put(w,112,get(w,112)+1)
    operation=readword(s,8)
    put(o,G_OP,operation)
    a=cap_lookup(w,readword(s,24),readword(s,32),readword(s,40))
    if a==0:
        return done(o,1)
    if get(w,a+8)!=6:
        return done(o,2)
    put(o,G_A,a)
    if operation==1 or operation==2:
        put(o,G_COUNT,1)
    elif operation==3:
        index=readword(s,104)
        used=get(w,a+112)
        data=get(w,a+24)
        while index<used and get(w,data+index*32)==0:
            index=index+1
        put(o,G_REQUIRED,index)
        if index<used:
            put(o,G_RESULT,get(w,data+index*32))
            put(o,G_INDEX,get(w,data+index*32+16))
            put(o,G_COUNT,1)
            put(o,G_PLAN,1)
    else:
        key=cap_lookup(w,readword(s,48),readword(s,56),readword(s,64))
        if key==0:
            return done(o,1)
        put(o,G_B,key)
        put(o,G_FOUND,readword(s,104))
        put(o,G_INDEX,readword(s,112))
    put(o,G_PHASE,10)
    return 10

def heap_private_clone(o:mutbuf,w:mutbuf,source:u64,keys_only:bool) -> u64:
    obj=object_new(w,6)
    if obj==0:
        return 0
    capacity=get(w,source+40)
    if capacity!=0:
        if capacity>192153584101141162:
            object_unlink(w,obj)
            put(w,16,MAX)
            return 0
        data=allocate(w,capacity*48)
        if data==0:
            object_unlink(w,obj)
            return 0
        copy(w,data,get(w,source+24),capacity*48)
        put(w,obj+24,data)
        put(w,obj+40,capacity)
    put(w,obj+16,get(w,source+16))
    put(w,obj+112,get(w,source+112))
    put(w,obj+120,get(w,source+120))
    index=0
    data=get(w,obj+24)
    while index<get(w,obj+112):
        key=get(w,data+index*32)
        if key!=0:
            value=get(w,data+index*32+8)
            if keys_only:
                value=get(w,128)
                put(w,data+index*32+8,value)
            edge_add(w,key)
            edge_add(w,value)
        index=index+1
    return obj

def heap_private_execute(s:readbuf,o:mutbuf,w:mutbuf) -> u64:
    operation=get(o,G_OP)
    a=get(o,G_A)
    if operation==1 or operation==2:
        obj=heap_private_clone(o,w,a,operation==2)
        if obj==0:
            return growth(o,w)
        if publish_one(o,w,obj)!=0:
            object_release(w,obj)
            return growth(o,w)
        return done(o,0)
    if operation==3:
        if get(o,G_PLAN)!=0:
            if publish_one(o,w,get(o,G_RESULT))!=0:
                return growth(o,w)
        return done(o,0)
    index=get(o,G_FOUND)
    if index>=get(w,a+112):
        return done(o,3)
    at=get(w,a+24)+index*32
    key=get(w,at)
    if key!=get(o,G_B) or get(w,at+16)!=get(o,G_INDEX):
        return done(o,3)
    value=get(w,at+8)
    put(w,at,0)
    put(w,a+16,get(w,a+16)-1)
    dict_rehash(w,a)
    edge_drop(w,key)
    edge_drop(w,value)
    object_kind_size(o,w,a)
    return done(o,0)
'''

# Straight-line byte accesses preserve the old ordered trapping behavior,
# including any earlier stores before a later byte is outside the buffer.
# They save nine owner CFG blocks; no compiler limit is changed.
WORDS = '\n'.join([
    'def heap_private_get(w:mutbuf,at:u64) -> u64:\n    value=0\n' +
    ''.join(f'    value=value|(byte(w,at+{i})<<{8*i})\n' for i in range(8)) +
    '    return value\n',
    'def heap_private_readword(s:readbuf,at:u64) -> u64:\n    value=0\n' +
    ''.join(f'    value=value|(byte(s,at+{i})<<{8*i})\n' for i in range(8)) +
    '    return value\n',
    'def heap_private_put(w:mutbuf,at:u64,value:u64) -> u64:\n' +
    ''.join(f'    store(w,at+{i},(value>>{8*i})&255)\n' for i in range(8)) +
    '    return 0\n',
])


class Constants(ast.NodeTransformer):
    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load) and node.id in C:
            return ast.copy_location(ast.Constant(C[node.id]), node)
        return node


def _compile(source, targets, external, original):
    tree = ast.fix_missing_locations(Constants().visit(ast.parse(source)))
    nodes = tree.body
    assert all(isinstance(n, ast.FunctionDef) for n in nodes)
    assert {n.name for n in nodes} == set(targets)
    byname = {f['name']: f for f in original['functions']}
    names = {**external, **targets}
    signatures = {}
    for name, target in external.items():
        f = byname[target]
        assert len(f['returns']) == 1
        signatures[name] = ([p['type'] for p in f['params']], f['returns'][0])
    for node in nodes:
        signatures[node.name] = ([a.annotation.id for a in node.args.args], node.returns.id)
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = RequestBuilder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append(dict(name=names[node.name], params=[builder.param(p) for p in builder.params],
                              returns=[builder.returns], effects=['read', 'write', 'trap'],
                              entry='b0', blocks=builder.blocks))
    # Compaction verifies calls, so supply the full original interfaces and
    # bodies while compacting.  Only the newly authored functions are taken
    # back out; no compaction of an unrelated original function is retained.
    whole = copy.deepcopy(original)
    _replace(whole, functions)
    compacted = compact_authoring_cfg(whole)
    bytarget = {f['name']: f for f in compacted['functions']}
    return [bytarget[f['name']] for f in functions]


def _extend_magic(function, old, extra):
    """Add one disjunct to the existing exact magic comparison, without CFG edits."""
    serial = max(int(p['name'][1:]) for b in function['blocks']
                 for p in b['params'] + [v for op in b['ops'] for v in op.get('out', [])]) + 1
    count = 0
    for block in function['blocks']:
        constants = {op['out'][0]['name']: op['attrs']['value']
                     for op in block['ops'] if op['op'] == 'const'}
        result = []
        for operation in block['ops']:
            if operation['op'] not in ('compare.eq', 'compare.ne'):
                result.append(operation)
                continue
            position = next((i for i, a in enumerate(operation['args']) if constants.get(a) == old), None)
            if position is None:
                result.append(operation)
                continue
            assert len(operation['out']) == 1 and operation['out'][0]['type'] == 'bool'
            oldout = copy.deepcopy(operation['out'])
            first, literal, second = (f'v{serial+i}' for i in range(3))
            serial += 3
            operation['out'] = [dict(name=first, type='bool')]
            result.append(operation)
            result.append(dict(op='const', args=[], out=[dict(name=literal, type='u64')], attrs=dict(value=extra)))
            result.append(dict(op=operation['op'], args=[operation['args'][1-position], literal],
                               out=[dict(name=second, type='bool')], attrs={}))
            result.append(dict(op='bool.or' if operation['op'] == 'compare.eq' else 'bool.and',
                               args=[first, second], out=oldout, attrs={}))
            count += 1
        block['ops'] = result
    return count


def _replace(document, replacements):
    for function in replacements:
        index = int(function['name'][1:])
        if index < len(document['functions']):
            assert document['functions'][index]['name'] == function['name']
            document['functions'][index] = function
        else:
            assert index == len(document['functions'])
            document['functions'].append(function)


def counts(document):
    fs = document['functions']
    return dict(functions=len(fs), blocks=sum(len(f['blocks']) for f in fs),
                operations=sum(len(b['ops']) for f in fs for b in f['blocks']),
                maximum_function_blocks=max(len(f['blocks']) for f in fs),
                maximum_block_parameters=max(len(b['params']) for f in fs for b in f['blocks']))


def derive(kind, raw):
    filename, size, digest = ORIGINALS[kind]
    assert len(raw) == size and hashlib.sha256(raw).hexdigest() == digest, filename
    original = _parse_assembly_document(raw.decode('utf-8'))
    assert _render_assembly_document(original).encode() == raw
    result = copy.deepcopy(original)
    result['module'] = 'result_value_heap_private_' + kind
    if kind == 'owner':
        assert len(result['functions']) == 57
        for old, new in [(1, 57), (11, 58), (16, 59)]:
            f = copy.deepcopy(result['functions'][old]); f['name'] = 'f' + str(new)
            result['functions'].append(f)
        for index, expected in [(2, 1), (14, 2), (59, 1)]:
            assert _extend_magic(result['functions'][index], int.from_bytes(b'HIABVQ14', 'little'), PRIVATE_MAGIC) == expected
        external = dict(old_begin='f57', old_graph_id='f58', old_deferred_finish='f59',
                        owner_start='f2', readword='f45', get='f44', put='f46', zero='f47')
        _replace(result, _compile(OWNER, dict(heap_private_begin='f1', heap_private_graph_id='f11',
                                             heap_private_finish='f16'), external, result))
        _replace(result, _compile(WORDS, dict(heap_private_get='f44', heap_private_readword='f45',
                                             heap_private_put='f46'), {}, result))
        changed = {1, 2, 11, 14, 16, 44, 45, 46}
    else:
        assert len(result['functions']) == 95
        f = copy.deepcopy(result['functions'][0]); f['name'] = 'f95'; result['functions'].append(f)
        external = dict(old_core='f95', get='f39', readword='f40', put='f41', zero='f42', copy='f43',
                        allocate='f52', object_new='f54', object_unlink='f55', edge_add='f56',
                        object_release='f60', edge_drop='f61', collect='f64', cap_lookup='f68',
                        publish_one='f7', dict_rehash='f80', object_kind_size='f87', done='f88',
                        growth='f89', cleanup_done='f5')
        additions = _compile(CORE, dict(heap_private_core='f0', heap_private_prepare='f96',
                                       heap_private_clone='f97', heap_private_execute='f98'), external, result)
        _replace(result, additions)
        changed = {0}
    for index, function in enumerate(original['functions']):
        if index not in changed:
            assert result['functions'][index] == function, (kind, index)
    metric = counts(result)
    assert metric['functions'] <= 128 and metric['blocks'] <= 1536 and metric['operations'] <= 8192
    assert metric['maximum_function_blocks'] <= 256 and metric['maximum_block_parameters'] <= 16
    rendered = _render_assembly_document(result).encode()
    assert _parse_assembly_document(rendered.decode()) == result
    return rendered, dict(original=dict(path=filename, bytes=size, sha256=digest, counts=counts(original)),
                          generated=dict(bytes=len(rendered), sha256=hashlib.sha256(rendered).hexdigest(), counts=metric),
                          original_function_count=len(original['functions']),
                          unchanged_original_functions=len(original['functions'])-len(changed),
                          changed_original_function_indices=sorted(changed),
                          retained_original_entry_functions=True, compiler_limits_unchanged=True)


def main():
    folder = ROOT/'examples/hia_bootstrap'
    report = dict(schema='hia.heap.private-value.exact-source-extension.v1', private_magic='HIAHVP01',
                  public_protocols='Q01..Q22 retained', native_execution_claimed=False, images={})
    for kind, (filename, _, _) in ORIGINALS.items():
        rendered, row = derive(kind, (folder/filename).read_bytes())
        target = folder/('result_value_heap_private_'+kind+'.hepta')
        target.write_bytes(rendered)
        report['images'][kind] = dict(path=str(target.relative_to(ROOT)), **row)
        print(target.name, len(rendered), row['generated']['counts'], flush=True)
    return report


if __name__ == '__main__':
    main()
