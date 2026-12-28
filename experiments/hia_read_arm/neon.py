"""Two HIA word regions lowered to integer NEON. Scalar CFG uses the common read-leaf emitter."""
from isa import require

MASKS=(95,65,26,1,47,11,58,40,123,63,61,32,10,127)
M={n:16+i for i,n in enumerate(MASKS)}


def prepare(c):
    for byte,r in M.items():
        c.dup(r,byte)


def classify(c):
    # v4 holds the preceding word classification, v5 the running subtotal.
    # Only lane bit 7 influences the stop masks. Normalize high bytes before
    # narrowing to 16 nibbles so even malformed input gets a full marker.
    op=c.vector
    c.read(0,2,16)
    c._word(0x4f090406)          # sshr v6.16b,v0.16b,#7
    op("and",0,0,M[127])
    op("and",1,0,M[95])
    op("sub",1,1,M[65])
    op("hi",1,M[26],1)
    op("eq",2,0,M[95])
    op("or",1,1,2)
    op("xor",2,0,M[1])
    op("sub",2,2,M[47])
    op("hi",2,M[11],2)
    op("or",2,2,1)
    c.prev(3,4,2)
    op("and",3,3,2)
    op("or",4,2,2)
    for mask,key in ((58,40),(123,58),(63,61)):
        op("and",2,0,M[mask])
        op("eq",2,2,M[key])
        op("or",1,1,2)
    op("eq",2,0,M[32])
    op("eq",0,0,M[10])
    op("or",2,2,0)
    op("or",2,2,3)
    c._word(0x6e205842)          # mvn v2.16b,v2.16b
    op("bic",1,2,1)
    op("or",6,6,1)
    c.compact(4,6)


def reduce(c):
    c._word(0x4eb1b8a5)          # addv s5,v5.4s
    c._word(0x1e2600a6)          # fmov w6,s5
    c.binary("add",3,3,6)


def vector_block(leaf,last):
    c=leaf.c
    params=leaf.blocks["nonempty_tail" if last else "bulk"]["params"]
    names=[p["name"] for p in params[1:]]
    require([leaf.homes[n] for n in names]==[2,3,4],"wrong live input registers")
    for target,locations in (("first_bad",[2,3,4]),("done",[2]),("nonempty_tail",[2,3,4])):
        require([leaf.layout[target][0][p["name"]] for p in leaf.blocks[target]["params"]
                 if p["type"]!="readbuf"]==locations,"wrong exit registers")
    c.cmp_k(1,16)
    c.branch("lt","trap")
    c.immediate("sub",9,1,16)
    c.dup(4,0)
    if last:
        c.binary("sub",8,2,9)
        c.zero(8,"trap")
        c.cmp_k(8,15)
        c.branch("gt","trap")
        c.shift("shl",8,8,2)
        c.literal(7,(1<<64)-1)
        c.binary("shl",8,7,8)
        c.move(2,9)
    else:
        c.cmp_reg(2,9)
        c.branch("gt","trap")
        # The exact verified source resets the carried name bit on every
        # non-loop edge. The internal back-edge carries the preceding v4.
        c.zero(4,"trap",True)
        c.dup(5,0)
        c.align(64)
        c.label("paired")
    if leaf.table:
        import tables
        tables.classify(c)
    else:
        classify(c)
    if last:
        c.binary("and",4,4,8)
    else:
        c.zero(4,"partial_word",True)
        c.vector("and",2,2,M[1])
        c._word(0x6e202842)      # uaddlp v2.8h,v2.16b
        c._word(0x6e606845)      # uadalp v5.4s,v2.8h
        c.immediate("add",2,2,16)
        c.cmp_reg(2,9)
        c.branch("le","paired")
        reduce(c)
        c.cmp_reg(2,1)
        c.branch("lt","nonempty_tail")
        c.move(2,3)
        c.jmp("done")
        c.label("partial_word")
        reduce(c)
    # Count one nibble for each token preceding the first stop.
    c.compact(5,2)
    if last:
        c.binary("and",5,5,8)
    c._word(0xcb0403e6)         # neg x6,x4
    c.binary("and",6,4,6)
    c.immediate("sub",6,6,1)
    c.binary("and",6,5,6)
    c._word(0x9e6700c7)         # fmov d7,x6
    c._word(0x0e2058e7)         # cnt v7.8b,v7.8b
    c._word(0x0e31b8e7)         # addv b7,v7.8b
    c._word(0x0e013ce6)         # umov w6,v7.b[0]
    c.shift("shr",6,6,2)
    c.binary("add",3,3,6)
    if last:
        c.zero(4,"last_stop",True)
        c.move(2,3)
        c.jmp("done")
        c.label("last_stop")
    c.trailing(6,4)
    c.shift("shr",6,6,2)
    # This nonzero nibble mask already determines the live first_index
    # result. No other intermediate of the scalar search escapes.
    c.jmp("known_index")
