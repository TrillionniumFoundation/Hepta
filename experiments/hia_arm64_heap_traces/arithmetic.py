# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare three types of byte accounting on first-refusal prefixes."""
from struct import pack, unpack
from observe_heap import need, ARENA


def packet(quota,ops):
    return pack("<Q",quota)+b"".join(pack("<QQ",op,value) for op,value in ops)


def events(trace):
    # Assign local one-based handles in allocation order, including empty owners.
    ordinal = {}
    sizes = {}
    ops = []
    for tag,k,n,ok,fn in trace:
        need(ok and 0 <= n < 2**64,"baseline trace")
        if tag == "new":
            need(k not in ordinal,"identity")
            ordinal[k] = len(ordinal)+1
            sizes[k] = n
            ops.append((0,n))
        else:
            need(tag == "drop" and sizes.pop(k) == n,"drop size")
            ops.append((1,ordinal[k]))
    need(not sizes and len(ops) <= 2048,"normalized events")
    return ops


def count(quota,ops):
    # A list of physical intervals, with interior holes pinned by later live ones.
    sizes = {}
    active = set()
    stack = []
    high = peak = live = physical = denied = 0
    for op,value in ops:
        if op == 0:
            if sum(sizes.values())+value > quota:
                denied = len(sizes)+1
                break
            i = len(sizes)+1
            sizes[i] = value
            stack.append(i)
            active.add(i)
        else:
            active.remove(value)
            while stack and stack[-1] not in active:
                stack.pop()
        live = sum(sizes[i] for i in active)
        physical = sum(sizes[i] for i in stack)
        high = max(high,physical)
        peak = max(peak,live)
        need(live <= physical <= sum(sizes.values()) <= quota,"invariants")
    used = sum(sizes.values())
    return used,peak,len(sizes),sum(map(bool,sizes.values())),live,denied,physical,high,used-physical


def compare(c,exe,quota,ops):
    want = count(quota,ops)
    got = unpack("<9Q",c.arm(exe,packet(quota,ops)))
    need(got == want,"HIA event meter")
    return got


def controls(c,exe):
    cap = ARENA
    valid = [
        (cap,[(0,cap),(1,1),(0,1),(1,2)]),
        (cap,[(0,cap-1),(1,1),(0,1),(1,2)]),
        (cap,[(0,2**64-1),(1,1)]),
        (0,[(0,0),(0,0),(1,1),(1,2)]),
        (18,[(0,7),(0,1),(1,1),(0,4),(1,3),(1,2),(0,6),(1,4)]),
        (cap,[(0,1),(1,1),(0,0),(1,2),(0,cap-1),(1,3)]),
    ]
    answers = [compare(c,exe,q,p) for q,p in valid]
    invalid = [
        b"",b"short",bytes(16),packet(cap+1,[]),packet(0,[(2,0)]),
        packet(1,[(0,1),(1,0)]),packet(1,[(0,1),(1,2)]),
        packet(0,[(0,0),(1,1),(1,1)]),packet(1,[(0,1)]),
        packet(0,[(0,0)]*2049),
    ]
    for data in invalid:
        c.arm(exe,data,75)
    return dict(synthetic=answers,refusals=len(invalid))
