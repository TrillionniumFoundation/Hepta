# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Conditional upper bounds from workload shapes, independent of observed totals."""
from struct import unpack_from
from observe_heap import need, ARENA


def ceiling(index,payload,check,trace):
    facts = check["vm_resources"]
    peak = facts["peak_bytes"]
    count = facts["owners_created"]
    n = facts["allocations"]
    need(facts["allocation_attempts"] == n == facts["frees"] and
         facts["owners_dropped"] == count and facts["live_bytes"] == 0,"ledger")
    if index == 564 or not count:
        return peak*n

    # 238, only the two successful fixture shapes. Every allocation must be
    # accounted for here. An iteration making any allocation in f5 is excluded.
    sizes = []
    functions = []
    active = set()
    for op,ident,size,ok,fn in trace:
        need(ok,"baseline allocation")
        if op == "new":
            sizes.append(size)
            functions.append(fn)
            need(ident == len(sizes),"ordinal")
            active.add(ident)
            if ident == 10:
                need({1,4,6,9,10} <= active,"overlap certificate")
        else:
            active.remove(ident)
    length, = unpack_from("<Q",payload,24)
    query, = unpack_from("<Q",payload,72)
    prefix = [192,2048,64+length,1441984+3*length,1327744+2*length]
    need(length == 62 and query in (0,1) and sizes[:5] == prefix and
         sizes[6:8] == [32,256] and not active,"fixed prefix")
    need(functions == ["f0"]*2+["f1"]*3+["f2"]*5+["f3"]*(3 if query else 1)+["f4"],"path")
    # Owners #6, #9 and #10 share a time with #1 and #4.
    first = sum(prefix)+peak-prefix[0]-prefix[3]+32+256
    need(sum(sizes[:10]) <= first,"overlap bound")
    if query == 0:
        need(sizes[10] == 0 and sizes[-1] <= check["capacity"][0],"no position query")
        bound = first+check["capacity"][0]
    else:
        # The fixed prior frame length and the successful copy constrain
        # 32+48*m. Verify all size identities, including the capped second table.
        span = check["span"]
        m,rem = divmod(sizes[8]-32,48)
        need(not rem and m >= 0 and 32+48*m <= span == 944 and
             sizes[9:] == [256+48*m,64+48*m,64+48*min(m,256),64,span],"one position query")
        bound = first+2*(span+32)+64+span
    need(sum(sizes) <= bound <= ARENA,"conditional envelope")
    return bound
