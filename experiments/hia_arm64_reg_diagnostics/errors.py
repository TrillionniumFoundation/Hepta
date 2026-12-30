# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Fixed diagnostic expectations. All byte offsets are from the beginning of the plan."""
from struct import unpack

TAG = b"HIADIAG2"


def malformed():
    head = b"HIAREG02 2 sum\n"
    ret = b"ret\n"
    plan = head+ret
    yield b"x",1,0
    yield plan+b"x"*4097,1,0
    yield b"_IAREG02"+plan[8:],2,0
    yield plan.replace(b" 2 ",b" 7 "),3,9
    yield plan.replace(b"sum",b"_sum"),4,11
    yield plan.replace(b"sum",b"t"*64),5,75
    for line,code,at in [
        (b"rEt\n",6,0),(b"a.unknown w0\n",8,7),(b"unknown w0\n",9,0),
        (b"mov W0 w1\n",10,3),(b"add w0 w1 w?\n",11,11),
        (b"add w0 w1 w5\n",12,10),(b"lit w2\n",13,6),
        (b"lit w1 1b\n",14,8),(b"lit w1 01\n",15,7),(b"lit w1 4294967296\n",16,7),
        (b"mov w0 w1 \n",17,9),(b"sub.i w0 w1 4096\n",18,12),
        (b"lsl w0 w1 32\n",19,10),(b"add.lsl w0 w0 w1 32\n",19,17),
        (b"sel.eq w0 w1 w0\n",20,0),(b"tst.1 w1\nsel.hs w0 w1 w0\n",20,9),
        (b"add w0 w0 w1\n",21,13)]:
        yield head+line+(b"" if code in (6,21) else ret),code,len(head)+at
    yield head+b"mov w0 w1\n"*129+ret,7,len(head)+1280


def parse(reply):
    stamp,code,at,steps,defined,flags,detail = unpack("<8s6Q",reply[:56])
    if stamp!=TAG or flags>2 or defined>=1024 or steps>128 or code>21:
        raise ValueError("diagnostic header")
    body = reply[56:]
    if len(body)!=(0 if code else detail):
        raise ValueError("diagnostic length")
    return code,at,steps,defined,flags,detail,body
