"""Direct parallel copies for the fixed admitted cold-profile edge domain.

The original validator still bounds edges to 64 destinations and register IDs
to the existing frame. An internal source may occur once; external sources can
be shared. Such mappings decompose into chains ending outside the destinations
and disjoint cycles. Chains consume old values before overwriting them. A cycle
keeps one old value in caller-clobbered R11. Every other mapping retains the
complete original bounce fallback, before any machine instruction is emitted.
"""
import ast
import copy
from hashlib import sha256


PARENTS = {
    'endian-shift': 'e864e868564e137a730290563c8d1ba090f426ada721602390a7a97962e933e1',
    'bulk-word': '7ef36eaf3beea0e470ec6a90eac9dd60820cb593132284dab62f7b714c659363',
}

DIRECT_EDGE = '''
def copy_injective_edge(s:readbuf,o:mutbuf,w:mutbuf,list:u64,count:u64)->u64:
    referenced=0
    index=0
    while index<count:
        slot=word(s,list+index*8)
        if slot<count:
            bit=1<<slot
            if referenced&bit!=0:
                return 0
            referenced=referenced|bit
        index=index+1
    done=0
    index=0
    while index<count:
        if (referenced>>index)&1==0:
            current=index
            while current<count:
                slot=word(s,list+current*8)
                value_load(o,w,0,slot)
                value_save(o,w,0,current)
                done=done|(1<<current)
                current=slot
        index=index+1
    index=0
    while index<count:
        if (done>>index)&1==0:
            slot=word(s,list+index*8)
            if slot==index:
                done=done|(1<<index)
            else:
                value_load(o,w,11,index)
                current=index
                while slot!=index:
                    value_load(o,w,0,slot)
                    value_save(o,w,0,current)
                    done=done|(1<<current)
                    current=slot
                    slot=word(s,list+current*8)
                value_save(o,w,11,current)
                done=done|(1<<current)
        index=index+1
    return 1
'''


def direct_edge_program(parent, *, profile):
    if profile not in PARENTS or sha256(parent.encode()).hexdigest() != PARENTS[profile]:
        raise ValueError('fixed direct-edge parent source differs')
    before = ast.parse(parent)
    if any(not isinstance(node, ast.FunctionDef) for node in before.body):
        raise ValueError('direct-edge parent contains a non-function')
    names = [node.name for node in before.body]
    if len(names) != len(set(names)) or names.count('edge') != 1 or 'copy_injective_edge' in names:
        raise ValueError('direct-edge parent function inventory differs')
    tree = copy.deepcopy(before)
    edge = next(node for node in tree.body if node.name == 'edge')
    edge.body[:0] = ast.parse(
        'if copy_injective_edge(s,o,w,word(s,record+8),word(s,record+16)) != 0:\n'
        '    patch(o,w,33,0,word(s,record))\n'
        '    return 0\n').body
    tree.body.append(ast.parse(DIRECT_EDGE).body[0])
    inverse = copy.deepcopy(tree)
    inverse.body.pop()
    next(node for node in inverse.body if node.name == 'edge').body.pop(0)
    if ast.dump(inverse) != ast.dump(before):
        raise ValueError('direct-edge transform changed an original function or fallback')
    return ast.unparse(ast.fix_missing_locations(tree)) + '\n'
