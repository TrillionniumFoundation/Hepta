"""Keep block-private scalar temporaries in the seed's existing CPU cache.

The original reference-wire admission, every buffer effect and all register
slots that can be read before a local definition remain unchanged. Analysis
uses three bounded 2048-word arrays inside the original one-MiB workspace.
Only the cold endian/shift emitter opts in. The four original roots, other
backend profiles, source language and machine instruction set are unchanged.

A candidate slot must have exactly two explicit touches in its basic block:
one definition and one immediately following cached scalar use (optionally
across one constant). Any read before a local definition in any block makes
that slot ineligible throughout the program. This conservative rule covers
implicit value preservation by short edge argument lists, call/return and
resource argument tables, function entries, and unreachable block starts.
"""
import ast
import copy
from hashlib import sha256

PARENT_SHA256 = 'e864e868564e137a730290563c8d1ba090f426ada721602390a7a97962e933e1'
HELPERS = r'''
def transient_clear(w:mutbuf,base:u64) -> u64:
    slot = 0
    while slot < get(w,56):
        put(w,base+slot*8,0)
        slot = slot+1
    return 0

def transient_touch(w:mutbuf,slot:u64,is_read:u64,mode:u64) -> u64:
    if mode == 1:
        put(w,1015808+slot*8,get(w,1015808+slot*8)+1)
    elif is_read != 0:
        if get(w,999424+slot*8) == 0:
            put(w,983040+slot*8,1)
    else:
        put(w,999424+slot*8,1)
    return 0

def transient_list(s:readbuf,w:mutbuf,at:u64,count:u64,is_read:u64,mode:u64) -> u64:
    i = 0
    while i < count:
        transient_touch(w,word(s,at+i*8),is_read,mode)
        i = i+1
    return 0

def transient_edge(s:readbuf,w:mutbuf,at:u64,mode:u64) -> u64:
    return transient_list(s,w,word(s,at+8),word(s,at+16),1,mode)

def transient_slots(s:readbuf,w:mutbuf,at:u64,mode:u64) -> u64:
    op = word(s,at)
    if op <= 27:
        transient_touch(w,word(s,at+16),1,mode)
        transient_touch(w,word(s,at+24),1,mode)
        transient_touch(w,word(s,at+32),1,mode)
        transient_touch(w,word(s,at+8),0,mode)
    elif op == 32:
        transient_touch(w,word(s,at+8),0,mode)
    elif op == 33 or op == 38:
        transient_list(s,w,word(s,at+16),word(s,at+24),1,mode)
        transient_list(s,w,word(s,at+32),word(s,at+40),0,mode)
    elif op == 34:
        transient_list(s,w,word(s,at+8),word(s,at+16),1,mode)
    elif op == 36:
        transient_edge(s,w,word(s,at+8),mode)
    elif op == 37:
        transient_touch(w,word(s,at+8),1,mode)
        transient_edge(s,w,word(s,at+16),mode)
        transient_edge(s,w,word(s,at+24),mode)
    return 0

def transient_analyze(s:readbuf,w:mutbuf) -> u64:
    transient_clear(w,983040)
    mark_shift_entries(s,w)
    at = get(w,40)
    boundary = 1
    while at < get(w,48):
        if boundary != 0 or get(w,8192+((at-get(w,40))>>6)*8) != 0:
            transient_clear(w,999424)
        transient_slots(s,w,at,0)
        op = word(s,at)
        boundary = choose(op >= 34 and op <= 37,1,0)
        at = at+64
    return 0

def transient_block_counts(s:readbuf,w:mutbuf,at:u64) -> u64:
    transient_clear(w,1015808)
    start = at
    while at < get(w,48):
        if at != start and get(w,8192+((at-get(w,40))>>6)*8) != 0:
            put(w,1032200,at)
            return 0
        transient_slots(s,w,at,1)
        op = word(s,at)
        at = at+64
        if op >= 34 and op <= 37:
            put(w,1032200,at)
            return 0
    put(w,1032200,at)
    return 0

def transient_scalar_save(s:readbuf,o:mutbuf,w:mutbuf,at:u64) -> u64:
    slot = word(s,at+8)
    after = at+64
    if get(w,983040+slot*8) == 0 and get(w,1015808+slot*8) == 2:
        if after < get(w,1032200) and word(s,after) == 32:
            after = after+64
        if after < get(w,1032200):
            op = word(s,after)
            if op >= 1 and op <= 27 and word(s,after+32) != slot:
                left = word(s,after+16)
                right = word(s,after+24)
                if left == slot and right != slot:
                    return 0
                if right == slot and left != slot and (op == 1 or op == 3 or op == 12 or op == 13 or op == 14 or op == 16 or op == 17 or op == 22 or op == 23):
                    return 0
    return value_save(o,w,0,slot)

def transient_shift_literal(s:readbuf,w:mutbuf,at:u64) -> u64:
    slot = word(s,at+8)
    after = at+64
    if get(w,983040+slot*8) == 0 and get(w,1015808+slot*8) == 2 and after < get(w,1032200):
        op = word(s,after)
        if (op == 9 or op == 10) and word(s,after+24) == slot and word(s,at+16) < word(s,after+40):
            return 1
    return 0
'''


def transient_scalar_program(parent):
    if sha256(parent.encode()).hexdigest() != PARENT_SHA256:
        raise ValueError('fixed cold endian/shift parent differs')
    original = ast.parse(parent)
    tree = copy.deepcopy(original)
    functions = {node.name: node for node in tree.body}
    if len(functions) != len(tree.body):
        raise ValueError('duplicate native emitter function')
    names = ('seed_cold_endian_shift_backend', 'generate', 'instruction', 'scalar')
    originals = {name: copy.deepcopy(functions[name]) for name in names}
    entry = functions[names[0]]
    expected = ast.parse('if instructions(s,w) == 0:\n    return 4294967295').body[0]
    found = [i for i, node in enumerate(entry.body) if ast.dump(node) == ast.dump(expected)]
    if len(found) != 1:
        raise ValueError('original complete wire admission differs')
    entry.body[found[0]+1:found[0]+1] = ast.parse('transient_analyze(s,w)').body
    generate = functions['generate']
    marker = [i for i, node in enumerate(generate.body)
              if ast.unparse(node) == 'mark_shift_entries(s, w)']
    if len(marker) != 1:
        raise ValueError('original control-entry marking differs')
    generate.body[marker[0]+1:marker[0]+1] = ast.parse('put(w,1032200,0)').body
    loops = [node for node in generate.body if isinstance(node, ast.While)]
    if len(loops) != 1:
        raise ValueError('original native generation loop differs')
    loop = loops[0]
    pos = [i for i, node in enumerate(loop.body) if ast.unparse(node) == 'position = get(w, 0)']
    if len(pos) != 1:
        raise ValueError('original instruction offset recording differs')
    loop.body[pos[0]:pos[0]] = ast.parse(
        'if at >= get(w,1032200):\n    transient_block_counts(s,w,at)').body
    instruction = functions['instruction']
    constants = [node for node in ast.walk(instruction)
                 if isinstance(node, ast.If) and ast.unparse(node.test) == 'op == 32']
    if len(constants) != 1:
        raise ValueError('original constant emission differs')
    constants[0].body[0:0] = ast.parse(
        'if transient_shift_literal(s,w,at) == 1:\n    return 0').body

    class Saves(ast.NodeTransformer):
        count = 0

        def visit_Expr(self, node):
            if ast.dump(node) == ast.dump(ast.parse(
                    'value_save(o,w,0,word(s,at+8))').body[0]):
                self.count += 1
                return ast.copy_location(ast.parse(
                    'transient_scalar_save(s,o,w,at)').body[0], node)
            return self.generic_visit(node)
    saves = Saves()
    saves.visit(functions['scalar'])
    if saves.count != 2:
        raise ValueError('original scalar save sites differ')
    added = ast.parse(HELPERS).body
    if set(node.name for node in added).intersection(functions):
        raise ValueError('transient scalar helper collision')
    tree.body.extend(added)
    inverse = copy.deepcopy(tree)
    inverse.body = inverse.body[:-len(added)]
    for i, node in enumerate(inverse.body):
        if node.name in originals:
            inverse.body[i] = originals[node.name]
    if ast.dump(inverse) != ast.dump(original):
        raise ValueError('transient scalar analysis changed unrelated emitter code')
    return ast.unparse(ast.fix_missing_locations(tree)) + '\n'
