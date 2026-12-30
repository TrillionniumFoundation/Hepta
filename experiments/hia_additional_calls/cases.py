"""Bounded, deterministic calls for the pinned corpus. No object loading here."""
M = 1 << 20
U32 = (1 << 32)-1
U64 = (1 << 64)-1
BYTES = (0,1,2,3,7,31,63,127,128,254,255)
LENGTHS = (0,1,2,3,7,16,33)
WORDS = (0,1,7,31,32,255,65537,1 << 31,U32-1,U32)


def scalars(name, kinds):
    if not kinds:
        return [()]
    if kinds == ("bool",):
        return [(False,),(True,)]
    if kinds == ("u8",):
        return [(b,) for b in BYTES]
    if kinds == ("usize",):
        return [(n,) for n in LENGTHS]
    if kinds == ("u32",):
        values = LENGTHS if name == "loop_reborrow" else WORDS
        return [(x,) for x in values]
    if kinds == ("u32","u32"):
        return [(0,0),(0,1),(1,0),(1,1),(3,7),(7,3),(31,32),(32,32),(32,31),
                (1 << 31,7),(U32,0),(0,U32),(U32,1),(U32,U32)]
    if kinds == ("usize","usize","u8"):
        return [(1,0,0),(1,0,255),(3,1,128),(17,16,7),(0,0,1),(4,4,2),(4,U64,3)]
    if kinds == ("bool","usize"):
        return [(b,n) for b in (False,True) for n in (0,1,17)]
    if kinds == ("usize",)*5:
        return [(5,0,0,5,4),(8,2,0,5,4),(8,0,2,3,1),(5,5,5,0,4),(8,1,0,4,1),
                (8,2,1,4,7),(8,0,1,4,2),(4,0,0,0,0),(5,1,0,5,0),(7,0,3,5,0),
                (5,0,0,5,5),(5,0,0,U64,1)]
    if kinds == ("usize","u8"):
        if name == "chain_task":
            return [(n,mode) for n in (0,1,7) for mode in (0,1,2,3,255)]
        return [(0,17),(1,0),(1,255),(2,127),(3,1),(7,128),(16,255),(33,32)]
    if kinds == ("usize","u8","bool"):
        return [(n,b,flag) for n,b in ((0,1),(1,128),(4,0),(8,255)) for flag in (False,True)]
    if kinds == ("usize","u32"):
        return [(0,0),(0,U32),(1,0),(1,U32),(7,17),(16,255),(63,0x12345678),(257,7)]
    if kinds == ("u32","u8","u32"):
        return [(0,0,0),(0,255,1),(U32,0,0xedb88320),(U32,255,0xedb88320),
                (0x12345678,17,0x82f63b78),(77,128,U32)]
    if kinds == ("usize","i64","usize"):
        return [(0,0,1),(0,1,3),(3,-2,4),(4,-4,4),(4,-5,4),(7,1,8),
                (0,-(1 << 63),4),(U64,0,U64),(U64-1,0,U64)]
    if kinds == ("usize","u64","usize"):
        return [(0,0,1),(1,1,3),(0,4,4),(4,0,4),(7,0,8),(3,U64,4),(U64-1,0,U64)]
    if kinds == ("usize","u64","u32","u32"):
        return [(n,0x807f00ff01020304,U32,0xedb88320) for n in range(10)] + [
            (4,0,0,0),(8,U64,0,0x82f63b78),(5,0xff,17,U32),(U64,0,0,0)]
    raise ValueError((name,kinds))


def borrowed(name):
    for n in (0,1,3,15,64,257,4096,M):
        data = bytes((i*29+251)&255 for i in range(min(n,256))) * max(1,(n+255)//256)
        data = data[:n]
        for i in dict.fromkeys((0,n//2,max(0,n-1),n,U64)):
            if name == "read_byte":
                yield data,(i,)
            elif name == "update_byte":
                for delta,active in ((17,True),(255,False)):
                    yield data,(i,delta,active)
            else:
                raise ValueError(name)
