"""Elide a literal consumed only by the next specialized immediate shift.

Complete original wire admission runs first. A bounded all-path liveness walk
checks reads before writes, including parallel edge argument reads before edge
destinations. Calls and unknown paths fall back to the original emitter. The
64-target queue and function bound occupy bytes 850000..850519, above stable
entry marks and within the original 1 MiB workspace. At most 2048 instructions
are examined per literal; exhausting either bound preserves the original code.
All original literal-width, entry, admission and generic emission paths remain.
"""
import ast
import copy
from hashlib import sha256

PARENT_SHA256 = 'e864e868564e137a730290563c8d1ba090f426ada721602390a7a97962e933e1'

HELPERS = '''
def private_literal_list_has(s:readbuf,at:u64,count:u64,slot:u64) -> u64:
    i = 0
    while i < count:
        if word(s,at+i*8) == slot:
            return 1
        i = i + 1
    return 0

def private_literal_edge(s:readbuf,w:mutbuf,record:u64,slot:u64,queued:u64) -> u64:
    count = word(s,record+16)
    if private_literal_list_has(s,word(s,record+8),count,slot) != 0:
        return 18446744073709551615
    if slot < count:
        return queued
    target = word(s,record)
    i = 0
    while i < queued:
        if get(w,850008+i*8) == target:
            return queued
        i = i + 1
    if queued == 64:
        return 18446744073709551615
    put(w,850008+queued*8,target)
    return queued + 1

def private_literal_dead(s:readbuf,w:mutbuf,start:u64,slot:u64) -> u64:
    if word(s,start-64+8) == slot:
        return 1
    put(w,850008,start)
    queued = 1
    cursor = 0
    steps = 0
    while cursor < queued:
        at = get(w,850008+cursor*8)
        cursor = cursor + 1
        pending = 1
        while pending != 0:
            if at >= get(w,850000) or steps == 2048:
                return 0
            steps = steps + 1
            op = word(s,at)
            if op <= 27:
                if word(s,at+16) == slot or word(s,at+24) == slot or word(s,at+32) == slot:
                    return 0
                if word(s,at+8) == slot:
                    pending = 0
            elif op == 32:
                if word(s,at+8) == slot:
                    pending = 0
            elif op == 33:
                return 0
            elif op == 34:
                if private_literal_list_has(s,word(s,at+8),word(s,at+16),slot) != 0:
                    return 0
                pending = 0
            elif op == 35:
                pending = 0
            elif op == 36:
                queued = private_literal_edge(s,w,word(s,at+8),slot,queued)
                if queued == 18446744073709551615:
                    return 0
                pending = 0
            elif op == 37:
                if word(s,at+8) == slot:
                    return 0
                queued = private_literal_edge(s,w,word(s,at+16),slot,queued)
                if queued == 18446744073709551615:
                    return 0
                queued = private_literal_edge(s,w,word(s,at+24),slot,queued)
                if queued == 18446744073709551615:
                    return 0
                pending = 0
            elif op == 38:
                if private_literal_list_has(s,word(s,at+16),word(s,at+24),slot) != 0:
                    return 0
                if private_literal_list_has(s,word(s,at+32),word(s,at+40),slot) != 0:
                    pending = 0
            else:
                return 0
            at = at + 64
    return 1

def private_shift_literal(s:readbuf,w:mutbuf,at:u64) -> u64:
    if get(w,48)-at < 128:
        return 0
    following = at + 64
    op = word(s,following)
    if op != 9 and op != 10:
        return 0
    if get(w,700000+((following-get(w,40))>>6)*8) != 0:
        return 0
    slot = word(s,at+8)
    if word(s,following+24) != slot or word(s,following+16) == slot:
        return 0
    if word(s,at+16) >= word(s,following+40):
        return 0
    return private_literal_dead(s,w,at+128,slot)
'''


def private_literal_program(parent):
    if sha256(parent.encode()).hexdigest() != PARENT_SHA256:
        raise ValueError('fixed private-literal seed parent differs')
    original = ast.parse(parent)
    module = copy.deepcopy(original)
    functions = {node.name: node for node in module.body}
    generate = functions['generate']
    loop = next(n for n in generate.body if isinstance(n,ast.While))
    enter = next(n for n in loop.body if isinstance(n,ast.If) and ast.unparse(n.test)=='at == get(w, 272 + owner * 32)')
    enter.body[0:0] = ast.parse('stop = get(w,48)\nif owner + 1 < get(w,72):\n    stop = get(w,304+owner*32)\nput(w,850000,stop)').body
    instruction = functions['instruction']
    arm = next(n for n in ast.walk(instruction) if isinstance(n,ast.If) and ast.unparse(n.test)=='op == 32')
    arm.body[0:0] = ast.parse('if private_shift_literal(s,w,at) == 1:\n    return 0').body
    helpers = ast.parse(HELPERS).body
    assert not set(n.name for n in helpers).intersection(functions)
    module.body.extend(helpers)
    inverse = copy.deepcopy(module)
    inverse.body = inverse.body[:-len(helpers)]
    for i,node in enumerate(inverse.body):
        if node.name in ('generate','instruction'):
            inverse.body[i] = copy.deepcopy(next(n for n in original.body if n.name==node.name))
    assert ast.dump(inverse)==ast.dump(original)
    return ast.unparse(ast.fix_missing_locations(module))+'\n'
