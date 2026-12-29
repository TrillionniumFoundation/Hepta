"""Independently enumerate marker combinations and damage every installed member."""
from itertools import product
from hashlib import sha256


def matrix(a,b):
    absent=b"-"*1152
    for verb,active,pending,ok_a,ok_b in product("IPCKRSUZ","-AB?","-AB?",range(2),range(2)):
        key=(verb+active+pending).encode()
        inventory=(a if ok_a else absent)+(b if ok_b else absent)
        actions={}
        if ok_a:
            actions[b"I--"]=b"WA"
            actions[b"KB-"]=b"WA"
            if ok_b:
                actions[b"PA-"]=b"PB"
                actions[b"CAB"]=b"WB"
        for name,present in (("A",ok_a),("B",ok_b)):
            if present:
                actions[("R"+name+"-").encode()]=("K"+name).encode()
                actions[("S"+name+"-").encode()]=("X"+name).encode()
                actions[("U"+name+"-").encode()]=b"UU"
        default=b"WA" if verb=="R" and ok_a else b"!"
        yield "markers",key+inventory,0,actions.get(key,default)
    for index in range(36):
        offset=index*64
        for replacement in (b"0"*64,b"-"*64):
            inventory=a+b
            if inventory[offset:offset+64]==replacement:
                raise ValueError("unchanged challenge")
            bad=inventory[:offset]+replacement+inventory[offset+64:]
            yield "members",(b"SA-" if index<18 else b"SB-")+bad,0,b"!"
            yield "members",b"PA-"+bad,0,b"!"
            yield "members",b"CAB"+bad,0,b"!"
    valid=b"SB-"+a+b
    for n in (0,1,2,3,1155,2306,2308):
        yield "length",(valid+b"!")[:n],2,b""


def evidence(a,b,run=None):
    digest=sha256()
    counts={}
    for name,src,status,out in matrix(a,b):
        if run is not None and run(src,status)!=out:
            raise ValueError("challenge "+name)
        counts[name]=counts.get(name,0)+1
        digest.update(len(src).to_bytes(4,"little")+src+bytes([status,len(out)])+out)
    return dict(counts=counts,sha256=digest.hexdigest())
