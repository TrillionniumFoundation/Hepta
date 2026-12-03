"""Capture eight parallel edge inputs in existing caller-saved registers.

Only the already-selected cached bulk/word instruction emitter uses this
specialization. The complete source admission, uncached fallback, call staging,
stack frame and page probes remain byte-for-byte authorship inputs.
All nonidentity inputs are captured before any destination store. Eight inputs
use RCX/RDX/RSI/RDI/R8/R9/R10/R11; remaining inputs retain their original bounce
slots through RAX. Identity destinations are untouched in both passes.
"""
import ast
import copy
from hashlib import sha256

PARENT_SHA256 = "7ef36eaf3beea0e470ec6a90eac9dd60820cb593132284dab62f7b714c659363"
HELPERS = """
def edge_register_number(index:u64) -> u64:
    if index < 2:
        return index + 1
    return index + 4

def edge_cached_registers(s:readbuf,o:mutbuf,w:mutbuf,record:u64) -> u64:
    count = word(s,record+16)
    list = word(s,record+8)
    index = 0
    selected = 0
    while index < count:
        slot = word(s,list+index*8)
        if slot != index:
            if selected < 8:
                value_load(o,w,edge_register_number(selected),slot)
            else:
                value_load(o,w,0,slot)
                save(o,w,0,5,get(w,96)+index*8)
            selected = selected + 1
        index = index + 1
    index = 0
    selected = 0
    while index < count:
        if word(s,list+index*8) != index:
            if selected < 8:
                value_save(o,w,edge_register_number(selected),index)
            else:
                load(o,w,0,5,get(w,96)+index*8)
                value_save(o,w,0,index)
            selected = selected + 1
        index = index + 1
    patch(o,w,33,0,word(s,record))
    return 0
"""


def edge_register_program(source):
    if sha256(source.encode()).hexdigest() != PARENT_SHA256:
        raise ValueError("cached edge parent source differs")
    original = ast.parse(source)
    current = copy.deepcopy(original)
    functions = {n.name: n for n in current.body if isinstance(n, ast.FunctionDef)}
    if len(functions) != len(current.body):
        raise ValueError("cached edge parent function domain differs")
    instruction = functions["instruction_cached"]
    calls = [n for n in ast.walk(instruction)
             if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)
             and n.func.id == "edge"]
    expected = {"edge(s, o, w, word(s, at + 8))",
                "edge(s, o, w, word(s, at + 16))",
                "edge(s, o, w, word(s, at + 24))"}
    if len(calls) != 3 or {ast.unparse(n) for n in calls} != expected:
        raise ValueError("cached edge call sites differ")
    for call in calls:
        call.func.id = "edge_cached_registers"
    added = ast.parse(HELPERS).body
    if set(n.name for n in added).intersection(functions):
        raise ValueError("cached edge helper collision")
    current.body.extend(added)
    inverse = copy.deepcopy(current)
    inverse.body = inverse.body[:-len(added)]
    original_instruction = next(n for n in original.body if n.name == "instruction_cached")
    for i,node in enumerate(inverse.body):
        if node.name == "instruction_cached":
            inverse.body[i] = copy.deepcopy(original_instruction)
    if ast.dump(inverse) != ast.dump(original):
        raise ValueError("cached edge changed an unrelated original function")
    return ast.unparse(ast.fix_missing_locations(current)) + "\n"

