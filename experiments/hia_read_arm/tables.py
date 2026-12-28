"""Optional literal-table variant of the verified masked classifier."""
import struct

# A 128-entry ASCII classifier. The sign bit permits a first character.
# Bit 6 marks membership in an identifier. Bit 5 denotes a blank.
def flags(x):
    if x in b" \n":
        return 32
    if x in b"(),-:=>}":
        return 128
    if x in b".0123456789":
        return 64
    if x==95 or 65<=x<=90 or 97<=x<=122:
        return 192
    return 0


def prepare(c):
    c.dup(16,64)
    c.dup(17,32)
    c.dup(19,1)
    for i in range(8):
        c.near.append((c.offset(),"literal"+str(i)))
        c._word(0x9c000000+20+i)   # LDR q(20+i), PC + imm19 * 4


def literals(c):
    # Readable RX text is part of the candidate contract. The pool is
    # beyond the final BRK with no fallthrough from any valid return.
    c.align(16)
    for i in range(8):
        c.label("literal"+str(i))
        block=bytes(flags(16*i+j) for j in range(16))
        for word in struct.unpack("<IIII",block):
            c._word(word)


def classify(c):
    c.read(0,2,16)
    c._word(0x4e006281)             # TBL v1.16b, { v20-v23 }, v0.16b
    c.vector("xor",0,0,16)
    c._word(0x4e007301)             # TBX v1.16b, { v24-v27 }, v0.16b
    c._word(0x4e308c22)             # CMTST v2.16b, v1.16b, v16.16b
    c.vector("eq",0,1,17)
    c._word(0x4e20a821)             # CMLT v1.16b, v1.16b, #0
    c.prev(3,4,2)
    c.vector("and",3,3,2)
    c.vector("or",4,2,2)
    c.vector("or",2,0,3)
    c._word(0x6e205842)             # MVN v2.16b, v2.16b
    c.vector("bic",6,2,1)
    c.compact(4,6)
