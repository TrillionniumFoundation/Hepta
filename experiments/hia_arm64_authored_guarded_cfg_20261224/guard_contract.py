"""Explicit native guard shape, separately rendered into source-packet/raw machine owners."""
# The exact ordinary primitive CFG has the sole entry as guard, true edge
# forwards both unchanged scalar words, sole safe block performs one checked
# operation; false block returns a declared scalar sentinel without that op.
GUARD=r'''
def guard_shape(s:readbuf) -> u64:
    decl = word(s,24)
    t = decl & 7
    if word(s,8) != 3 or word(s,16) != 2 or t < 1 or t > 3 or decl != t+16:
        return 0
    e = 32
    g = 352
    f = 672
    if word(s,e) != 2 or word(s,e+8) != 2 or word(s,e+16) != 3 or word(s,e+24) != 3 or word(s,e+32) != 1 or word(s,e+40) != 2 or word(s,e+48) != 2 or word(s,e+56) != 0:
        return 0
    if word(s,e+64) != 0 or word(s,e+72) != 1 or word(s,e+128) != t or word(s,e+136) != t:
        return 0
    if word(s,g) != 2 or word(s,g+8) != 1 or word(s,g+16) != 1 or word(s,g+24) != 2 or word(s,g+128) != t or word(s,g+136) != t:
        return 0
    if word(s,f) != 0 or word(s,f+8) != 1 or word(s,f+16) != 1 or word(s,f+24) != 0:
        return 0
    p = e+160
    q = p+40
    r = g+160
    z = f+160
    op = word(s,r)
    if word(s,p) != 1 or word(s,p+32) != t or word(s,q+8) != 1 or word(s,q+16) != 2 or word(s,q+32) != 4 or word(s,r+8) != 0 or word(s,r+16) != 1 or word(s,r+32) != t or word(s,z) != 1 or word(s,z+32) != t:
        return 0
    if op == 13 or op == 14:
        width = 64
        if t == 1:
            width = 8
        elif t == 2:
            width = 32
        if word(s,p+24) != width or word(s,q) != 7:
            return 0
    elif op == 19 or op == 20:
        if word(s,p+24) != 0 or word(s,q) != 6:
            return 0
    else:
        return 0
    return 1
'''
