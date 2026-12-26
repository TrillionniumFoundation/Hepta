"""Authoring source for an isolated, bounded HIA partition-decision owner.

This is a new experimental owner, not a change to a compiler, installed
profile, or default selector. The generated HIA source still needs ordinary
Core admission, actual native compilation and independent equivalence checks.
"""

CONSTANTS = {
    "MAGIC": int.from_bytes(b"HIAPAR01", "little"),
    "RESULT": int.from_bytes(b"HIAPAO01", "little"),
    "NONE": (1 << 64) - 1,
    "INVALID": (1 << 32) - 1,
    "CAPACITY": (1 << 32) - 2,
    "ROOT_CALLED": (1 << 32) - 3,
    "TOO_FEW_COMPONENTS": (1 << 32) - 4,
    "INTERNAL": (1 << 32) - 5,
    "ORDER": (1 << 32) - 6,
    "MAX_FUNCTIONS": 160,
    "MAX_OPERATIONS": 10240,
    "MAX_BLOCKS": 1600,
    "PARTS": 4,
    "SCRATCH_BYTES": 65536,
    "ADJ": 128,
    "INDEX": 25728,
    "LOW": 27008,
    "ACTIVE": 28288,
    "STACK": 29568,
    "DFS_NODE": 30848,
    "DFS_NEXT": 32128,
    "COMPONENT": 33408,
    "COMPONENT_WEIGHT": 34688,
    "OWNER": 35968,
    "STAGING": 37248,
}

SOURCE = r'''
def partition(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    status = validate(s)
    if status != 0:
        return status
    nf = uint(s, 8)
    size = 64 + nf * 16
    if length(o) < size or length(w) < SCRATCH_BYTES:
        return CAPACITY
    fill_range(w, 0, SCRATCH_BYTES, 0)
    seed(s, w)
    components = find_components(s, w)
    if components > MAX_FUNCTIONS:
        return components
    if components < PARTS:
        return TOO_FEW_COMPONENTS
    status = root_last(s, w, components)
    if status != 0:
        return status
    status = pack_components(s, w, components)
    if status != 0:
        return status
    status = check_order(s, w)
    if status != 0:
        return status
    # The output is committed only after all decisions and checks succeed.
    put(w, STAGING, RESULT)
    put(w, STAGING + 8, nf)
    put(w, STAGING + 16, uint(s, 16))
    put(w, STAGING + 24, PARTS)
    put(w, STAGING + 32, uint(s, 32))
    put(w, STAGING + 40, components)
    put(w, STAGING + 48, uint(s, 40))
    put(w, STAGING + 56, uint(s, 48))
    i = 0
    while i < nf:
        put(w, STAGING + 64 + i * 8, get(w, OWNER + i * 8))
        put(w, STAGING + 64 + nf * 8 + i * 8, get(w, COMPONENT + i * 8))
        i = i + 1
    i = 0
    while i < size:
        store(o, i, byte(w, STAGING + i))
        i = i + 1
    return size

def validate(s:readbuf) -> u64:
    if length(s) < 64 or length(s) > 166464:
        return INVALID
    if uint(s, 0) != MAGIC or uint(s, 24) != PARTS or uint(s, 56) != 0:
        return INVALID
    nf = uint(s, 8)
    ne = uint(s, 16)
    if nf < PARTS or nf > MAX_FUNCTIONS or ne > MAX_OPERATIONS:
        return INVALID
    if uint(s, 32) >= nf or uint(s, 40) > MAX_OPERATIONS or uint(s, 48) > MAX_BLOCKS:
        return INVALID
    if length(s) != 64 + nf * 16 + ne * 16:
        return INVALID
    operations = 0
    blocks = 0
    i = 0
    while i < nf:
        weight = uint(s, 64 + i * 16)
        count = uint(s, 72 + i * 16)
        if weight > MAX_OPERATIONS or count == 0 or count > 256:
            return INVALID
        operations = operations + weight
        blocks = blocks + count
        if operations > MAX_OPERATIONS or blocks > MAX_BLOCKS:
            return INVALID
        i = i + 1
    if operations != uint(s, 40) or blocks != uint(s, 48) or ne > operations:
        return INVALID
    i = 0
    previous = 0
    while i < ne:
        caller = edge(s, i, 0)
        target = edge(s, i, 1)
        if caller >= nf or target >= nf:
            return INVALID
        ordinal = caller * MAX_FUNCTIONS + target
        if i != 0 and ordinal <= previous:
            return INVALID
        if target == uint(s, 32):
            return ROOT_CALLED
        previous = ordinal
        i = i + 1
    return 0

def seed(s:readbuf, w:mutbuf) -> u64:
    i = 0
    while i < uint(s, 8):
        put(w, INDEX + i * 8, NONE)
        put(w, COMPONENT + i * 8, NONE)
        put(w, OWNER + i * 8, NONE)
        i = i + 1
    i = 0
    while i < uint(s, 16):
        store(w, ADJ + edge(s, i, 0) * MAX_FUNCTIONS + edge(s, i, 1), 1)
        i = i + 1
    return 0

def find_components(s:readbuf, w:mutbuf) -> u64:
    # Iterative Tarjan. Origins and neighbors use original function rank,
    # matching the existing recursive host oracle's traversal order.
    nf = uint(s, 8)
    serial = 0
    stack_size = 0
    component_count = 0
    origin = 0
    while origin < nf:
        if get(w, INDEX + origin * 8) == NONE:
            put(w, INDEX + origin * 8, serial)
            put(w, LOW + origin * 8, serial)
            serial = serial + 1
            put(w, ACTIVE + origin * 8, 1)
            put(w, STACK + stack_size * 8, origin)
            stack_size = stack_size + 1
            put(w, DFS_NODE, origin)
            put(w, DFS_NEXT, 0)
            depth = 1
            while depth > 0:
                node = get(w, DFS_NODE + (depth - 1) * 8)
                target = get(w, DFS_NEXT + (depth - 1) * 8)
                while target < nf and byte(w, ADJ + node * MAX_FUNCTIONS + target) == 0:
                    target = target + 1
                if target < nf:
                    put(w, DFS_NEXT + (depth - 1) * 8, target + 1)
                    if get(w, INDEX + target * 8) == NONE:
                        if depth >= nf or stack_size >= nf or serial >= nf:
                            return INTERNAL
                        put(w, INDEX + target * 8, serial)
                        put(w, LOW + target * 8, serial)
                        serial = serial + 1
                        put(w, ACTIVE + target * 8, 1)
                        put(w, STACK + stack_size * 8, target)
                        stack_size = stack_size + 1
                        put(w, DFS_NODE + depth * 8, target)
                        put(w, DFS_NEXT + depth * 8, 0)
                        depth = depth + 1
                    else:
                        if get(w, ACTIVE + target * 8) != 0:
                            if get(w, LOW + node * 8) > get(w, INDEX + target * 8):
                                put(w, LOW + node * 8, get(w, INDEX + target * 8))
                else:
                    if get(w, LOW + node * 8) == get(w, INDEX + node * 8):
                        complete = False
                        while complete == False:
                            if stack_size == 0 or component_count >= nf:
                                return INTERNAL
                            stack_size = stack_size - 1
                            member = get(w, STACK + stack_size * 8)
                            put(w, ACTIVE + member * 8, 0)
                            put(w, COMPONENT + member * 8, component_count)
                            if member == node:
                                complete = True
                        component_count = component_count + 1
                    depth = depth - 1
                    if depth > 0:
                        parent = get(w, DFS_NODE + (depth - 1) * 8)
                        if get(w, LOW + parent * 8) > get(w, LOW + node * 8):
                            put(w, LOW + parent * 8, get(w, LOW + node * 8))
        origin = origin + 1
    if serial != nf or stack_size != 0:
        return INTERNAL
    return component_count

def root_last(s:readbuf, w:mutbuf, count:u64) -> u64:
    root = uint(s, 32)
    root_component = get(w, COMPONENT + root * 8)
    if root_component >= count:
        return INTERNAL
    i = 0
    while i < uint(s, 8):
        component = get(w, COMPONENT + i * 8)
        if component >= count:
            return INTERNAL
        if component == root_component:
            if i != root:
                return ROOT_CALLED
            component = count - 1
        else:
            if component > root_component:
                component = component - 1
        put(w, COMPONENT + i * 8, component)
        at = COMPONENT_WEIGHT + component * 8
        put(w, at, get(w, at) + uint(s, 64 + i * 16))
        i = i + 1
    return 0

def ceiling_weight(total:u64, divisor:u64) -> u64:
    # The fixed four-way protocol calls this with divisor 4, 3 or 2.
    # At most 5120 finite iterations; no new arithmetic primitive is needed.
    result = 0
    while total > 0:
        if total < divisor:
            total = 0
        else:
            total = total - divisor
        result = result + 1
    return result

def pack_components(s:readbuf, w:mutbuf, count:u64) -> u64:
    remaining = uint(s, 40)
    at = 0
    ordinal = 0
    while ordinal < PARTS:
        first = at
        used = 0
        if ordinal + 1 == PARTS:
            at = count
        else:
            target = ceiling_weight(remaining, PARTS - ordinal)
            last = count - (PARTS - ordinal - 1)
            while at < last and (at == first or used < target):
                used = used + get(w, COMPONENT_WEIGHT + at * 8)
                at = at + 1
        if first == at or at > count:
            return INTERNAL
        if ordinal + 1 == PARTS:
            used = remaining
        if used > remaining:
            return INTERNAL
        i = 0
        while i < uint(s, 8):
            component = get(w, COMPONENT + i * 8)
            if component >= first and component < at:
                put(w, OWNER + i * 8, ordinal)
            i = i + 1
        remaining = remaining - used
        ordinal = ordinal + 1
    if at != count or remaining != 0:
        return INTERNAL
    return 0

def check_order(s:readbuf, w:mutbuf) -> u64:
    if get(w, OWNER + uint(s, 32) * 8) != PARTS - 1:
        return ORDER
    i = 0
    while i < uint(s, 8):
        if get(w, OWNER + i * 8) >= PARTS:
            return INTERNAL
        i = i + 1
    i = 0
    while i < uint(s, 16):
        caller = get(w, OWNER + edge(s, i, 0) * 8)
        target = get(w, OWNER + edge(s, i, 1) * 8)
        if caller != target and target >= caller:
            return ORDER
        i = i + 1
    return 0

def edge(s:readbuf, i:u64, field:u64) -> u64:
    return uint(s, 64 + uint(s, 8) * 16 + i * 16 + field * 8)

def uint(s:readbuf, at:u64) -> u64:
    return load_word(s, at)

def get(w:mutbuf, at:u64) -> u64:
    return load_word(w, at)

def put(w:mutbuf, at:u64, value:u64) -> u64:
    store_word(w, at, value)
    return 0
'''
