"""Read back exact closed register-only forms. Derived from hia_terminal_windows/review.py."""
import struct

def amd64(text):
    regs = {0:"rax", 1:"rcx", 2:"rdx", 6:"rsi", 7:"rdi", 8:"r8", 9:"r9", 10:"r10"}
    pos = 0
    def take(n=1):
        nonlocal pos
        assert pos+n <= len(text)
        pos += n
        return int.from_bytes(text[pos-n:pos],"little")
    while pos < len(text):
        start = pos
        rex, op = 0, take()
        if op == 0xc3:
            assert pos == len(text)
            yield start, ("ret",)
            return
        if op in (0x41,0x48,0x49,0x4c,0x4d):
            rex, op = op, take()
        if 0xb8 <= op <= 0xbf:
            assert rex in (0,0x41,0x48,0x49)
            size = 8 if rex & 8 else 4
            yield start, ("mov%d"%(8*size),regs[op-0xb8+8*(rex&1)],take(size))
            continue
        assert rex & 8
        cc = take() if op == 15 else None
        modrm = take()
        assert modrm >> 6 == 3
        reg, rm = ((modrm>>3)&7) + 2*(rex&4), (modrm&7) + 8*(rex&1)
        if op == 0x83:
            assert reg == 7
            v = take()
            yield start, ("cmp.i8",regs[rm],v-256 if v>=128 else v)
        elif op == 0x31:
            assert reg == rm
            yield start, ("xor",regs[rm],regs[reg])
        elif op == 0x39:
            yield start, ("cmp",regs[rm],regs[reg])
        else:
            assert op == 15
            yield start, ({64:"cmov.o",76:"cmov.l",77:"cmov.ge",66:"cmov.b",67:"cmov.ae",68:"cmov.e",71:"cmov.a"}[cc],regs[reg],regs[rm])
    raise ValueError("missing ret")


def arm64(text):
    regs = {k:"x%d"%k for k in (*range(8),9)}
    assert len(text)%4 == 0
    for i,(word,) in enumerate(struct.iter_unpack("<I", text)):
        d,n,m = word&31, (word>>5)&31, (word>>16)&31
        if word == 0xd65f03c0:
            assert i*4+4 == len(text)
            yield i*4, ("ret",)
            return
        if word & 0xff800000 == 0xd2800000:
            shift = ((word>>21)&3)*16
            yield i*4, ("movz",regs[d],((word>>5)&65535)<<shift,shift)
        elif word & 0xfffffc1f == 0xf240f81f:
            yield i*4, ("tst.mag",regs[n],63)
        elif word & 0xffe0fc1f == 0xfa409002:
            yield i*4, ("ccmp.ls",regs[n],regs[m],2)
        elif word & 0xffe0fc1f == 0xeb00001f:
            yield i*4, ("cmp",regs[n],regs[m])
        elif word & 0xffc0001f == 0xf100001f:
            yield i*4, ("cmp.i",regs[n],(word>>10)&4095)
        else:
            assert word & 0xffe00c00 in (0x9a800000,0x9a800400)
            cc = {0:"eq",3:"lo",8:"hi",9:"ls",11:"lt",13:"le"}[(word>>12)&15]
            name = ("csinc." if word&1024 else "csel.")+cc
            yield i*4, (name,regs[d],"xzr" if n==31 else regs[n],regs[m])
    raise ValueError("missing ret")
