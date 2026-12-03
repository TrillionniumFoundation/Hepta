"""Bounded native liveness for scalar RAX forwarding.

This transform only suppresses an unobservable virtual-register spill when the
next nonconstant instruction consumes that exact value through the existing
RAX cache and the value is dead after the consumer on every CFG successor.
All scalar operations, traps, resource accesses, admission and fallback stores
remain. Branch argument sources count as uses; branch destinations are not
killed, deliberately overapproximating liveness.

The original 1 MiB workspace contains all analysis storage. More than 128
blocks in a function, failed convergence or the fixed optimizer work cap uses
the original emitter. These are optimization limits, not admission limits.
"""
import ast
import copy
from hashlib import sha256

PARENT = "e864e868564e137a730290563c8d1ba090f426ada721602390a7a97962e933e1"
# All half-open ranges are disjoint from the parent's tables ending at 831072.
LAYOUT = {
    "blocks": (831072, 835168),       # 128 entries of 32 bytes
    "live_in": (835168, 867936),      # 128 bitsets of 2048 slots
    "temporary": (867936, 868192),    # one bitset
    "eligible": (868192, 870240),     # 16384 instruction bits
    "instruction_block": (870240, 1001312),  # 16384 u64 block indices
    "work_remaining": (1001312, 1001320),
}

HELPERS = r"""
def spill_bit(w:mutbuf,base:u64,slot:u64)->u64:
    return (byte(w,base+(slot>>3))>>(slot&7))&1

def spill_assign(w:mutbuf,base:u64,slot:u64,value:u64)->u64:
    at=base+(slot>>3)
    mask=1<<(slot&7)
    old=byte(w,at)
    if value==0:
        store(w,at,old&(255-mask))
    else:
        store(w,at,old|mask)
    return 0

def spill_list(s:readbuf,w:mutbuf,base:u64,pointer:u64,count:u64,value:u64)->u64:
    index=0
    while index<count:
        spill_assign(w,base,word(s,pointer+index*8),value)
        index=index+1
    return 0

def spill_edge_uses(s:readbuf,w:mutbuf,record:u64)->u64:
    count=word(s,record+16)
    spill_list(s,w,867936,word(s,record+8),count,1)
    return count

def spill_transfer(s:readbuf,w:mutbuf,at:u64)->u64:
    op=word(s,at)
    if op<=27:
        spill_assign(w,867936,word(s,at+8),0)
        spill_assign(w,867936,word(s,at+16),1)
        spill_assign(w,867936,word(s,at+24),1)
        spill_assign(w,867936,word(s,at+32),1)
        return 4
    if op==32:
        spill_assign(w,867936,word(s,at+8),0)
        return 1
    if op==33 or op==38:
        outputs=word(s,at+40)
        inputs=word(s,at+24)
        spill_list(s,w,867936,word(s,at+32),outputs,0)
        spill_list(s,w,867936,word(s,at+16),inputs,1)
        return inputs+outputs+1
    if op==34:
        count=word(s,at+16)
        spill_list(s,w,867936,word(s,at+8),count,1)
        return count+1
    if op==36:
        return spill_edge_uses(s,w,word(s,at+8))+1
    if op==37:
        spill_assign(w,867936,word(s,at+8),1)
        left=spill_edge_uses(s,w,word(s,at+16))
        right=spill_edge_uses(s,w,word(s,at+24))
        return left+right+1
    return 1

def spill_union_target(w:mutbuf,target:u64,bits:u64)->u64:
    block=get(w,870240+((target-get(w,40))>>6)*8)
    source=835168+block*256
    index=0
    while index<bits:
        store(w,867936+index,byte(w,867936+index)|byte(w,source+index))
        index=index+1
    return 0

def spill_successors(s:readbuf,w:mutbuf,block:u64,end:u64,bits:u64)->u64:
    index=0
    while index<bits:
        store(w,867936+index,0)
        index=index+1
    stop=get(w,831080+block*32)
    at=stop-64
    op=word(s,at)
    if op==36:
        spill_union_target(w,word(s,word(s,at+8)),bits)
    elif op==37:
        spill_union_target(w,word(s,word(s,at+16)),bits)
        spill_union_target(w,word(s,word(s,at+24)),bits)
    elif op!=34 and op!=35 and stop<end:
        spill_union_target(w,stop,bits)
    return 0

def spill_mark_consumed(s:readbuf,w:mutbuf,at:u64,begin:u64)->u64:
    op=word(s,at)
    if op>27 or at==begin:
        return 0
    previous=at-64
    skipped=0
    while word(s,previous)==32 and skipped<8:
        if previous==begin:
            return 0
        previous=previous-64
        skipped=skipped+1
    if word(s,previous)>27:
        return 0
    slot=word(s,previous+8)
    left=word(s,at+16)
    right=word(s,at+24)
    if word(s,at+32)==slot or spill_bit(w,867936,slot)!=0:
        return 0
    if left==slot:
        if right==slot:
            return 0
    elif right==slot:
        if op!=1 and op!=3 and op!=12 and op!=13 and op!=14 and op!=16 and op!=17 and op!=22 and op!=23:
            return 0
    else:
        return 0
    check=previous+64
    while check<at:
        if word(s,check+8)==slot:
            return 0
        check=check+64
    spill_assign(w,868192,(previous-get(w,40))>>6,1)
    return 0

def spill_clear_function(w:mutbuf,begin:u64,end:u64)->u64:
    at=begin
    while at<end:
        spill_assign(w,868192,(at-get(w,40))>>6,0)
        at=at+64
    return 0

def spill_function(s:readbuf,w:mutbuf,begin:u64,end:u64)->u64:
    last=word(s,end-64)
    if last<34 or last>37:
        return 0
    count=0
    at=begin
    previous=0
    while at<end:
        if at==begin or get(w,700000+((at-get(w,40))>>6)*8)!=0 or (previous>=34 and previous<=37):
            if count==128:
                return 0
            if count!=0:
                put(w,831080+(count-1)*32,at)
            put(w,831072+count*32,at)
            count=count+1
        put(w,870240+((at-get(w,40))>>6)*8,count-1)
        previous=word(s,at)
        at=at+64
    put(w,831080+(count-1)*32,end)
    bits=(get(w,56)+7)>>3
    budget=get(w,1001312)
    if count*bits>budget:
        put(w,1001312,0)
        return 0
    budget=budget-count*bits
    put(w,1001312,0)
    block=0
    while block<count:
        index=0
        while index<bits:
            store(w,835168+block*256+index,0)
            index=index+1
        block=block+1
    round=0
    changed=1
    while changed!=0 and round<128:
        changed=0
        block=count
        while block!=0:
            block=block-1
            if bits*4>budget:
                return 0
            budget=budget-bits*4
            spill_successors(s,w,block,end,bits)
            first=get(w,831072+block*32)
            at=get(w,831080+block*32)
            while at>first:
                at=at-64
                cost=spill_transfer(s,w,at)
                if cost>budget:
                    return 0
                budget=budget-cost
            index=0
            while index<bits:
                old=byte(w,835168+block*256+index)
                new=byte(w,867936+index)
                if old!=new:
                    changed=1
                store(w,835168+block*256+index,new)
                index=index+1
        round=round+1
    if changed!=0:
        return 0
    block=0
    while block<count:
        if bits*4>budget:
            spill_clear_function(w,begin,end)
            return 0
        budget=budget-bits*4
        spill_successors(s,w,block,end,bits)
        first=get(w,831072+block*32)
        at=get(w,831080+block*32)
        while at>first:
            at=at-64
            if budget<20:
                spill_clear_function(w,begin,end)
                return 0
            budget=budget-20
            spill_mark_consumed(s,w,at,first)
            cost=spill_transfer(s,w,at)
            if cost>budget:
                spill_clear_function(w,begin,end)
                return 0
            budget=budget-cost
        block=block+1
    put(w,1001312,budget)
    return 1

def spill_prepare(s:readbuf,w:mutbuf)->u64:
    index=0
    while index<2048:
        store(w,868192+index,0)
        index=index+1
    put(w,1001312,131072)
    owner=0
    while owner<get(w,72) and get(w,1001312)!=0:
        begin=get(w,272+owner*32)
        end=get(w,48)
        if owner+1<get(w,72):
            end=get(w,304+owner*32)
        spill_function(s,w,begin,end)
        owner=owner+1
    return 0

def spill_required(w:mutbuf,at:u64)->u64:
    return 1-spill_bit(w,868192,(at-get(w,40))>>6)
"""


def scalar_liveness_program(source):
    if sha256(source.encode()).hexdigest() != PARENT:
        raise ValueError("scalar liveness parent source differs")
    original = ast.parse(source)
    current = copy.deepcopy(original)
    functions = {node.name: node for node in current.body}
    if len(functions) != len(current.body):
        raise ValueError("scalar liveness parent functions differ")
    generate = functions["generate"]
    marks = [
        i for i, node in enumerate(generate.body)
        if ast.unparse(node) == "mark_shift_entries(s, w)"
    ]
    if len(marks) != 1:
        raise ValueError("scalar liveness entry marks differ")
    generate.body[marks[0]+1:marks[0]+1] = ast.parse("spill_prepare(s,w)").body
    expected = ast.parse("value_save(o,w,0,word(s,at+8))").body[0]

    class Stores(ast.NodeTransformer):
        count = 0

        def visit_Expr(self, node):
            if ast.dump(node) == ast.dump(expected):
                self.count += 1
                return ast.If(
                    test=ast.parse("spill_required(w,at)!=0", mode="eval").body,
                    body=[node], orelse=[],
                )
            return node

    stores = Stores()
    stores.visit(functions["scalar"])
    if stores.count != 2:
        raise ValueError("scalar liveness result stores differ")
    added = ast.parse(HELPERS).body
    if set(functions).intersection(node.name for node in added):
        raise ValueError("scalar liveness helper collision")
    current.body.extend(added)
    inverse = copy.deepcopy(current)
    inverse.body = inverse.body[:-len(added)]
    for i, node in enumerate(inverse.body):
        if node.name in ("generate", "scalar"):
            inverse.body[i] = copy.deepcopy(
                next(old for old in original.body if old.name == node.name)
            )
    if ast.dump(inverse) != ast.dump(original):
        raise ValueError("scalar liveness changed an original function")
    return ast.unparse(ast.fix_missing_locations(current)) + "\n"


def scalar_liveness_direct_edge_program(source):
    """Compose the two exact-parent transforms on their disjoint functions.

    Both original guards run before composition. Liveness changes only
    generate/scalar, while direct copies change only edge and use no analysis
    workspace. Every common function retains its original AST; each selected
    replacement and added helper is copied exactly from its original author.
    """
    from tools.hia_seed_direct_edges import direct_edge_program

    original = ast.parse(source)
    live = ast.parse(scalar_liveness_program(source))
    edges = ast.parse(direct_edge_program(source, profile="endian-shift"))
    old = {node.name: node for node in original.body}
    left = {node.name: node for node in live.body}
    right = {node.name: node for node in edges.body}
    changed_left = {name for name in old if ast.dump(old[name]) != ast.dump(left[name])}
    changed_right = {name for name in old if ast.dump(old[name]) != ast.dump(right[name])}
    added_left = set(left) - set(old)
    added_right = set(right) - set(old)
    if (changed_left != {"generate", "scalar"} or changed_right != {"edge"}
            or added_left != {node.name for node in ast.parse(HELPERS).body}
            or added_right != {"copy_injective_edge"}
            or added_left & added_right):
        raise ValueError("scalar liveness/direct-edge composition differs")
    combined = copy.deepcopy(original)
    combined.body = [copy.deepcopy(left[node.name] if node.name in changed_left
                                   else right[node.name] if node.name in changed_right
                                   else node) for node in combined.body]
    combined.body.extend(copy.deepcopy(node) for node in live.body if node.name in added_left)
    combined.body.extend(copy.deepcopy(node) for node in edges.body if node.name in added_right)
    # Reversing either component leaves the other complete original transform.
    for selected, removed, expected in (
        (changed_left, added_left, edges), (changed_right, added_right, live)
    ):
        inverse = copy.deepcopy(combined)
        inverse.body = [copy.deepcopy(old[node.name]) if node.name in selected else node
                        for node in inverse.body if node.name not in removed]
        if ast.dump(inverse) != ast.dump(expected):
            raise ValueError("scalar liveness/direct-edge inverse differs")
    return ast.unparse(ast.fix_missing_locations(combined)) + "\n"
