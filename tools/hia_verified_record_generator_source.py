"""HIA generator entry policies for observed CPython host semantics.

The original report wire stays unchanged. This distinct wire shares its HIA
operation tables and adds only the independently observed entry differences.
Profile 1 uses the existing entry, 2 obtains an iterator again at first resume,
and 3 converts StopIteration thrown into a never-started generator.
"""


def source_program():
    req = int.from_bytes(b'HIAVGQ01', 'little')
    effect = int.from_bytes(b'HIAVGE01', 'little')
    state = int.from_bytes(b'HIAVGW01', 'little')
    literal = int.from_bytes(b'HIAVGL01', 'little')
    mask = (1 << 40) - 1
    # Reuse ordinary ITER, DROP and MOVE primitives. HIA controls their order
    # and the exact original error handler; the carrier has no entry shortcut.
    iterate = 141 | (62 << 24) | (3 << 40) | (3 << 48)
    drop = 145 | (4 << 40) | (4 << 48)
    move = 144 | (62 << 8) | (5 << 40) | (5 << 48)
    return f'''def host_generator_policy(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)!=48 or length(o)<64 or word_load(s,0)!={req}:
        return 4294967295
    mode=word_load(s,8)
    feedback=word_load(s,16)
    value=word_load(s,24)
    profile=word_load(s,32)
    query=word_load(s,40)
    if mode==8:
        if feedback!=0 or value!=0 or profile!=0 or query>=80:
            return 4294967295
        zero(o,64)
        word_store(o,0,{literal})
        return report_literal(query,o)
    if mode<4 or mode>9 or feedback>2 or value>1 or profile<1 or profile>3 or query!=0 or length(w)!=48:
        return 4294967295
    previous=word_load(w,8)
    node=1
    if word_load(w,0)==0:
        if previous!=0 or word_load(w,16)!=0 or word_load(w,24)!=0 or word_load(w,32)!=0 or word_load(w,40)!=0 or feedback!=0 or value!=0:
            return 4294967295
    else:
        if word_load(w,0)!={state} or word_load(w,16)!=mode or word_load(w,24)!=profile or word_load(w,32)!=1 or word_load(w,40)!=0 or feedback==0:
            return 4294967295
        row=host_generator_lookup(profile,mode,previous)
        if row==0:
            return 4294967295
        node=(row>>40)&255
        if value==0:
            node=(row>>48)&255
        if feedback==2:
            node=(row>>56)&255
            if node==0:
                word_store(w,32,3)
                return 2
    if node==0:
        word_store(w,32,2)
        return 0
    row=host_generator_lookup(profile,mode,node)
    if row==0:
        return 4294967295
    zero(o,64)
    word_store(o,0,{effect})
    word_store(o,8,row&255)
    word_store(o,16,(row>>8)&255)
    word_store(o,24,(row>>16)&255)
    word_store(o,32,(row>>24)&255)
    word_store(o,40,(row>>32)&255)
    word_store(o,48,node)
    word_store(w,0,{state})
    word_store(w,8,node)
    word_store(w,16,mode)
    word_store(w,24,profile)
    word_store(w,32,1)
    return 1
def host_generator_lookup(profile:u64,mode:u64,node:u64) -> u64:
    if profile==2 and mode>=4 and mode<=7:
        handler=(((report_lookup(mode,1)>>56)&255)+3)<<56
        if node==2:
            return {iterate}|handler
        if node==3:
            return {drop}|handler
        if node==4:
            return {move}|handler
        original=node
        if node>4:
            original=node-3
        row=report_lookup(mode,original)
        if row==0:
            return 0
        yes=(row>>40)&255
        no=(row>>48)&255
        error=(row>>56)&255
        if node!=1:
            if yes>1:
                yes=yes+3
            if no>1:
                no=no+3
        if error>1:
            error=error+3
        return (row&{mask})|(yes<<40)|(no<<48)|(error<<56)
    row=report_lookup(mode,node)
    if profile==3 and mode==9 and node==2:
        return (row&{((1 << 64) - 1) ^ (255 << 48)})|(((row>>40)&255)<<48)
    return row
'''
