"""Build a bounded, constant-stack lease transition verifier in HIA assembly."""
from pathlib import Path
import runpy
import sys

ROOT = Path(sys.argv[1]).resolve()
assembly = runpy.run_path(str(ROOT / "experiments/hia_direct_bundle/author.py"))["assembly"]
SOURCE = """
def run(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    n = length(s)
    if n < 96 or n > 1048576 or length(o) < 8:
        return 4294967295
    if load_word(s,0) != 3544419043639380296:
        return 4294967295
    mid = load_word(s,8)
    if mid < 56 or mid > n-40:
        return 4294967295
    if valid(s,16,mid) == 0 or valid(s,mid,n) == 0:
        return 4294967295
    result = transition(s,16,mid)
    if result == 0:
        return 4294967295
    store_word(o,0,result)
    return 8

def transition(s:readbuf,x:u64,y:u64) -> u64:
    if load_word(s,y) < load_word(s,x):
        return 0
    left = data_start(s,x)
    right = data_start(s,y)
    action = 0
    group = 0
    while group < 4:
        na = size(s,x,group)
        nb = size(s,y,group)
        if nb < na or nb > na+1:
            return 0
        ix = first(s,x,group)
        iy = first(s,y,group)
        i = 0
        while i < na:
            change = retained(s,group,ix,iy,left,right)
            if change == 255:
                return 0
            if change != 0:
                if action != 0:
                    return 0
                action = change
            left = left+load_word(s,ix+24)+load_word(s,ix+32)
            right = right+load_word(s,iy+24)+load_word(s,iy+32)
            ix = ix+40
            iy = iy+40
            i = i+1
        if nb > na:
            if load_word(s,iy) != 1:
                return 0
            parent = load_word(s,iy+8)
            if group == 2:
                if action != 3 or load_word(s,iy+16) != size(s,y,0):
                    return 0
                if load_word(s,first(s,y,1)+(parent-1)*40) != 1:
                    return 0
                action = 4
            else:
                if action != 0:
                    return 0
                if group == 0:
                    action = 3
                if group == 1:
                    action = 2
                if group == 3:
                    lease = first(s,y,2)+(parent-1)*40
                    owner = load_word(s,lease+8)
                    if load_word(s,first(s,y,1)+(owner-1)*40) != 1:
                        return 0
                    action = 5
            right = right+load_word(s,iy+24)+load_word(s,iy+32)
        group = group+1
    if load_word(s,x) != load_word(s,y):
        if action != 2:
            return 0
        return 1
    return action

def retained(s:readbuf,group:u64,ix:u64,iy:u64,left:u64,right:u64) -> u64:
    old = load_word(s,ix)
    new = load_word(s,iy)
    k = load_word(s,ix+24)
    t = load_word(s,ix+32)
    u = load_word(s,iy+32)
    if load_word(s,iy+24) != k or same(s,ix+8,iy+8,16) == 0 or same(s,left,right,k) == 0:
        return 255
    if old == new:
        if u != t or same(s,left+k,right+k,t) == 0:
            return 255
        return 0
    if new != old+1 or group == 0:
        return 255
    if group == 1:
        return 6+new
    if group == 2:
        return 7
    return 6

def valid(s:readbuf,base:u64,end:u64) -> u64:
    schema = load_word(s,base)
    if schema > 1:
        return 0
    group = 0
    while group < 4:
        if size(s,base,group) > 256:
            return 0
        if schema == 0 and group != 0 and size(s,base,group) != 0:
            return 0
        group = group+1
    at = data_start(s,base)
    if at > end:
        return 0
    group = 0
    while group < 4:
        start = first(s,base,group)
        i = 0
        while i < size(s,base,group):
            row = start+40*i
            state = load_word(s,row)
            parent = load_word(s,row+8)
            aux = load_word(s,row+16)
            key = load_word(s,row+24)
            receipt = load_word(s,row+32)
            if key == 0 or key > end-at:
                return 0
            at = at+key
            if receipt > end-at:
                return 0
            at = at+receipt
            if state == 0:
                return 0
            if group < 2:
                if receipt != 0 or parent != 0 or aux != 0:
                    return 0
                if state > 3 or (group == 0 and state != 1):
                    return 0
            else:
                if state > 2 or (state == 1 and receipt != 0) or (state == 2 and receipt == 0):
                    return 0
                if parent == 0 or parent > size(s,base,group-1):
                    return 0
                up = first(s,base,group-1)+(parent-1)*40
                if group == 2:
                    if aux == 0 or aux > size(s,base,0):
                        return 0
                    if state == 1 and load_word(s,up) == 3:
                        return 0
                    if i > 0 and load_word(s,row-24) >= aux:
                        return 0
                else:
                    if aux != 0:
                        return 0
                    if state == 1:
                        if load_word(s,up) != 1:
                            return 0
                        j = 0
                        while j < i:
                            r = start+j*40
                            if load_word(s,r) == 1 and load_word(s,r+8) == parent:
                                return 0
                            j = j+1
            i = i+1
        group = group+1
    if at == end:
        return 1
    return 0

def data_start(s:readbuf,base:u64) -> u64:
    return first(s,base,4)

def first(s:readbuf,base:u64,group:u64) -> u64:
    pos = base+40
    i = 0
    while i < group:
        pos = pos+size(s,base,i)*40
        i = i+1
    return pos

def size(s:readbuf,base:u64,group:u64) -> u64:
    return load_word(s,base+8+group*8)

def same(s:readbuf,x:u64,y:u64,n:u64) -> u64:
    i = 0
    while i+8 <= n:
        if load_word(s,x+i) != load_word(s,y+i):
            return 0
        i = i+8
    while i < n:
        if byte(s,x+i) != byte(s,y+i):
            return 0
        i = i+1
    return 1
"""
sys.stdout.buffer.write(assembly(SOURCE, "selfhost_exec"))
