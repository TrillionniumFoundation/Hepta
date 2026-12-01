"""Author the payload-property control flow for the native record.

The separately versioned request preserves the existing record ABI's refusal
domain. HIA chooses global lookup, actual field reads, the None branch, calls,
and reference retirement. A supplied payload callable is an object dependency;
this owner does not turn a callable's result into program-verification authority.
"""

LITERALS = ('payload_sha256', 'hex')
GLOBAL, ISNONE, CALLONE, HEX = range(33, 37)
GET, DROP, RET = 1, 10, 11


def program(mode):
    nodes = []

    def node(op, a=0, b=0, c=0, d=0, yes=None, no=None):
        nodes.append([op, a, b, c, d, yes, no])
        return len(nodes)

    # LOAD_GLOBAL precedes both ordinary and conditional argument evaluation.
    node(GLOBAL, 0, 0, 4)
    if mode == 0:
        node(GET, 0, 0, 5)
    elif mode == 1:
        node(GET, 0, 1, 5)
        choice = node(ISNONE, 5)
        canonical = len(nodes) + 1
        node(DROP, 5)
        canonical_get = node(GET, 0, 0, 5)
        structured = len(nodes) + 1
        node(DROP, 5)
        structured_get = node(GET, 0, 1, 5)
        call = len(nodes) + 1
        nodes[choice - 1][5:] = [canonical, structured]
        nodes[canonical_get - 1][5:] = [call, call]
        nodes[structured_get - 1][5:] = [call, call]
    else:
        raise ValueError(mode)
    node(CALLONE, 4, 5, 6)
    node(DROP, 5)
    node(DROP, 4)
    node(HEX, 6, 0, 7)
    node(DROP, 6)
    node(RET, 7, yes=0, no=0)
    for i, row in enumerate(nodes):
        if row[5] is None:
            row[5] = i + 2
        if row[6] is None:
            row[6] = row[5]
    return nodes


def source_program():
    request = int.from_bytes(b'HIAVHQ01', 'little')
    state = int.from_bytes(b'HIAVHW01', 'little')
    reply = int.from_bytes(b'HIAVHE01', 'little')
    literal = int.from_bytes(b'HIAVHL01', 'little')
    src = f'''def payload_property_policy(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)!=48 or length(o)<64 or word_load(s,0)!={request}:
        return 4294967295
    mode=word_load(s,8)
    feedback=word_load(s,16)
    value=word_load(s,24)
    version=word_load(s,32)
    query=word_load(s,40)
    if mode==2:
        if feedback!=0 or value!=0 or version!=0 or query>={len(LITERALS)}:
            return 4294967295
        zero(o,64)
        word_store(o,0,{literal})
'''
    for i, text in enumerate(LITERALS):
        raw = text.encode()
        src += f'        if query=={i}:\n            word_store(o,8,{len(raw)})\n'
        for offset in range(0, len(raw), 8):
            word = int.from_bytes(raw[offset:offset + 8], 'little')
            src += f'            word_store(o,{16 + offset},{word})\n'
    src += f'''        return 3
    if mode>1 or (version!=12 and version!=14) or query!=0 or feedback>2 or value>1 or length(w)!=48:
        return 4294967295
    previous=word_load(w,8)
    node=1
    if word_load(w,0)==0:
        if previous!=0 or word_load(w,16)!=0 or word_load(w,24)!=0 or word_load(w,32)!=0 or word_load(w,40)!=0 or feedback!=0 or value!=0:
            return 4294967295
    else:
        if word_load(w,0)!={state} or word_load(w,16)!=mode or word_load(w,24)!=version or word_load(w,32)!=1 or word_load(w,40)!=0 or feedback==0:
            return 4294967295
        previous_row=payload_property_lookup(mode,previous)
        if previous_row==0:
            return 4294967295
        node=(previous_row>>40)&255
        if value==0:
            node=(previous_row>>48)&255
        if feedback==2:
            word_store(w,32,3)
            return 2
    if node==0:
        word_store(w,32,2)
        return 0
    row=payload_property_lookup(mode,node)
    if row==0:
        return 4294967295
    opcode=row&255
    if opcode==0:
        return 4294967295
    zero(o,64)
    word_store(o,0,{reply})
    word_store(o,8,opcode)
    word_store(o,16,(row>>8)&255)
    word_store(o,24,(row>>16)&255)
    word_store(o,32,(row>>24)&255)
    word_store(o,40,(row>>32)&255)
    word_store(o,48,node)
    word_store(w,0,{state})
    word_store(w,8,node)
    word_store(w,16,mode)
    word_store(w,24,version)
    word_store(w,32,1)
    return 1
def payload_property_lookup(mode:u64,node:u64) -> u64:
'''
    for mode in (0, 1):
        src += f'    if mode=={mode}:\n        return payload_property_table_{mode}(node)\n'
    src += '    return 0\n'
    for mode in (0, 1):
        src += f'def payload_property_table_{mode}(node:u64) -> u64:\n'
        for i, row in enumerate(program(mode), 1):
            packed = sum(value << (8 * j) for j, value in enumerate(row))
            src += f'    if node=={i}:\n        return {packed}\n'
        src += '    return 0\n'
    return src
