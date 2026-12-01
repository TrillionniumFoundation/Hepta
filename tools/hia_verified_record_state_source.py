"""HIA-owned dataclass field and state protocol continuations.

HIAVSQ01 is separate from the retained HIAVPQ01 record ABI.  In particular,
legacy mode 8 remains invalid.  Python objects remain interpreter objects;
the carrier supplies effects and the HIA table chooses every successor.
"""

LITERALS = (
    '__dataclass_fields__', 'values', '_field_type', '_FIELD', 'name', 'fields',
    'must be called with a dataclass type or instance', '_FIELDS', 'getattr',
    'generator raised StopIteration',
)
SGET, GLOBAL, LISTNEW, APPEND, TOTUPLE, ITER, NEXT, DYNGET, DYNSET, ZIP, UNPACK2, MOVE, ERRMATCH, RERAISE, RAISENONE, CALL2 = range(64, 80)
RAISECAUSE = 80
GET, IS, DROP, RET, CONST, CALL = 1, 3, 10, 11, 12, 16


def program(mode):
    nodes = []
    def node(op, a=0, b=0, c=0, d=0, yes=None, no=None, error=0):
        nodes.append([op, a, b, c, d, yes, no, error])
        return len(nodes)
    def drops(*slots):
        for slot in slots:
            node(DROP, slot)

    # Preserve a replaced public fields callable.  The ordinary, retained
    # dataclasses.fields identity enters the native field traversal below.
    node(GLOBAL, 5, 0, 4)
    selected = node(IS, 4, 3)
    native_start = len(nodes) + 1
    drops(4)
    get = node(GLOBAL, 8, 0, 5)
    field_name = node(GLOBAL, 7, 0, 6)
    fields = node(CALL2, 5, 0, 6, 4)
    drops(6, 5)
    node(SGET, 4, 1, 5)
    node(CALL, 5, 0, 6, 0)
    drops(5)
    node(ITER, 6, 0, 5)
    drops(6)
    node(LISTNEW, 0, 0, 6)
    field_next = node(NEXT, 5, 0, 7)
    field_body = len(nodes) + 1
    field_kind = node(SGET, 7, 2, 8)
    node(GLOBAL, 3, 0, 9)
    included = node(IS, 8, 9)
    keep = len(nodes) + 1
    drops(9, 8)
    node(APPEND, 6, 7, yes=field_next, no=field_next)
    skip = len(nodes) + 1
    drops(9)
    node(DROP, 8, yes=field_next, no=field_next)
    fields_done = len(nodes) + 1
    drops(7, 5)
    node(TOTUPLE, 6, 0, 5)
    drops(6, 4)
    native_done = node(MOVE, 5, 0, 6)

    custom_start = len(nodes) + 1
    node(CALL, 4, 0, 6, 1)
    custom_done = node(DROP, 4)

    state_start = len(nodes) + 1
    if mode == 0:
        node(ITER, 6, 0, 5)
        drops(6)
        node(LISTNEW, 0, 0, 6)
        next_field = node(NEXT, 5, 0, 7)
        body = len(nodes) + 1
        node(SGET, 7, 4, 8)
        node(DYNGET, 0, 8, 9)
        node(APPEND, 6, 9)
        drops(9)
        node(DROP, 8, yes=next_field, no=next_field)
        done = len(nodes) + 1
        drops(7, 5)
        node(RET, 6, yes=0, no=0)
    elif mode == 1:
        # CPython's actual zip supplies left-to-right iteration, pair reuse,
        # and no consumption of a surplus state item after fields end.
        node(ZIP, 6, 1, 5)
        drops(6)
        next_field = node(NEXT, 5, 0, 6)
        body = len(nodes) + 1
        node(UNPACK2, 6, 7, 8)
        drops(6)
        node(SGET, 7, 4, 9)
        node(DYNSET, 0, 9, 8)
        node(DROP, 9, yes=next_field, no=next_field)
        done = len(nodes) + 1
        drops(6, 5, 7, 8)
        node(CONST, 0, yes=0, no=0)
    else:
        raise ValueError(mode)

    catch = node(ERRMATCH)
    converted = node(RAISENONE, 6, yes=0, no=0)
    reraised = node(RERAISE, yes=0, no=0)
    nodes[catch-1][5:7] = [converted, reraised]
    generator_catch = node(ERRMATCH, 1)
    generator_stop = node(RAISECAUSE, 9, yes=0, no=0)
    nodes[generator_catch-1][5:7] = [generator_stop, reraised]
    nodes[field_kind-1][7] = generator_catch
    for index in (get, field_name, fields):
        nodes[index-1][7] = catch
    nodes[selected-1][5:7] = [native_start, custom_start]
    nodes[field_next-1][5:7] = [field_body, fields_done]
    nodes[included-1][5:7] = [keep, skip]
    nodes[native_done-1][5:7] = [state_start, state_start]
    nodes[custom_done-1][5:7] = [state_start, state_start]
    nodes[next_field-1][5:7] = [body, done]
    for i, row in enumerate(nodes):
        if row[5] is None:
            row[5] = i + 2
        if row[6] is None:
            row[6] = row[5]
    return nodes


def source_program():
    req = int.from_bytes(b'HIAVSQ01', 'little')
    state = int.from_bytes(b'HIAVSW01', 'little')
    out = int.from_bytes(b'HIAVSE01', 'little')
    lit = int.from_bytes(b'HIAVSL01', 'little')
    src = f'''def state_policy(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)!=48 or length(o)<64 or word_load(s,0)!={req}:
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
        word_store(o,0,{lit})
'''
    for i, text in enumerate(LITERALS):
        raw = text.encode()
        src += f'        if query=={i}:\n            word_store(o,8,{len(raw)})\n'
        for off in range(0, len(raw), 8):
            src += f'            word_store(o,{16+off},{int.from_bytes(raw[off:off+8],"little")})\n'
    src += '''        return 3
    if mode>1 or (version!=12 and version!=14) or query!=0 or feedback>2 or value>1 or length(w)!=48:
        return 4294967295
    previous=word_load(w,8)
    node=1
    if word_load(w,0)==0:
        if previous!=0 or word_load(w,16)!=0 or word_load(w,24)!=0 or word_load(w,32)!=0 or word_load(w,40)!=0 or feedback!=0 or value!=0:
            return 4294967295
    else:
'''
    src += f'''        if word_load(w,0)!={state} or word_load(w,16)!=mode or word_load(w,24)!=version or word_load(w,32)!=1 or word_load(w,40)!=0 or feedback==0:
            return 4294967295
        previous_row=state_lookup(mode,previous)
        if previous_row==0:
            return 4294967295
        node=(previous_row>>40)&255
        if value==0:
            node=(previous_row>>48)&255
        if feedback==2:
            node=(previous_row>>56)&255
            if node==0:
                word_store(w,32,3)
                return 2
    if node==0:
        word_store(w,32,2)
        return 0
    row=state_lookup(mode,node)
    if row==0:
        return 4294967295
    zero(o,64)
    word_store(o,0,{out})
    word_store(o,8,row&255)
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
def state_lookup(mode:u64,node:u64) -> u64:
    if mode==0:
        return state_table_0(node)
    if mode==1:
        return state_table_1(node)
    return 0
'''
    for mode in range(2):
        src += f'def state_table_{mode}(node:u64) -> u64:\n'
        for i, row in enumerate(program(mode), 1):
            packed = sum(v << (8*j) for j,v in enumerate(row))
            src += f'    if node=={i}:\n        return {packed}\n'
        src += '    return 0\n'
    return src
