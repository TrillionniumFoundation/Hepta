"""Closed, independent readers for the selected Darwin archive, object and LLD probe."""
from __future__ import annotations

from hashlib import sha256
from struct import pack, unpack_from

# LC_BUILD_VERSION id, ld64 platform, clang triple, minimum OS, XCFramework identifier.
TARGETS = {
    1: ("macos", "arm64-apple-macos13", 13, "macos-arm64"),
    2: ("ios", "arm64-apple-ios16.0", 16, "ios-arm64"),
    7: ("ios-simulator", "arm64-apple-ios16.0-simulator", 16, "ios-arm64-simulator"),
}
# Pinned ld64.lld-19 outputs. Field 144 is section_64.size, the only
# varying field in these headers for the admitted sizes and link options.
HEADER = {
    1:"555aa5a26e3a6df7fad40dd51335338288f9c789bff377864684de536fab50a5",
    2:"a6bddb0e43baf2957d79b9a71952f3ec43bbf3f70031e28081bb3cb599a8844d",
    7:"f8ce50ab626098fb6979ea06e1dcfb6d54dd18cf03f5b57b98d051d6ba27697a",
}
TEXT = b"__TEXT".ljust(16,b"\0")
SECTION = b"__text".ljust(16,b"\0")


def need(ok, label):
    if not ok:
        raise ValueError(label)


def read_object(obj, target):
    need(target in TARGETS and 362<=len(obj)<=698, "target or member size")
    need(unpack_from("<8I",obj)==(0xfeedfacf,0x0100000c,0,1,4,280,0,0), "closed MH_OBJECT")
    size, = unpack_from("<Q",obj,144)
    need(size in (12,16,20,24,28,116,172,228,284,340),"admitted function size")
    symbols = (320+size+7)&~7
    need(len(obj)==symbols+26,"symbol extent")
    need(unpack_from("<II16sQQQQiiII",obj,32)==(25,152,bytes(16),0,size,320,size,7,7,1,0),
         "closed object segment")
    need(unpack_from("<16s16sQQIIIIIIII",obj,104)==
         (SECTION,TEXT,0,size,320,4,symbols,0,0x80000400,0,0,0),"one text section without relocations")
    need(unpack_from("<6I",obj,184)==(50,24,target,TARGETS[target][2]<<16,0,0),
         "platform and minimum version")
    need(unpack_from("<6I",obj,208)==(2,24,symbols,1,symbols+16,10) and
         unpack_from("<20I",obj,232)==(11,80,0,0,0,1,1,0,*([0]*12)),"symbol commands")
    need(unpack_from("<IBBHQ",obj,symbols)==(1,15,1,0,0) and obj[symbols+16:]==b"\0_combine\0",
         "unique external _combine")
    need(not any(obj[312:320]+obj[320+size:symbols]),"zero object padding")
    return obj[320:320+size]


def read_library(data, target):
    # Strictly one ranlib table and one indexed object. Object sizes
    # are 2 mod 8, followed by six newline bytes in this ar member.
    need(552<=len(data)<=888 and data[:8]==b"!<arch>\n","single-member Darwin archive")
    for offset, mode, size, name in [(8,b"0",44,b"__.SYMDEF"),(112,b"100644",len(data)-172,b"combine.o")]:
        fields = unpack_from("<16s12s6s6s8s10s2s12s",data,offset)
        need(fields==(b"#1/12".ljust(16),b"0".ljust(12),b"0".ljust(6),b"0".ljust(6),
                      mode.ljust(8),str(size).encode().ljust(10),bytes((96,10)),name.ljust(12,b"\0")),
             "BSD ar member header")
    need(unpack_from("<4I",data,80)==(8,0,112,9) and data[96:112]==b"_combine"+bytes(8),
         "ranlib entry, member offset and name")
    need(len(data)%8==0 and data[-6:]==b"\n"*6,"ar padding")
    obj = data[184:-6]
    return obj,read_object(obj,target)


def uleb(value):
    return (bytes((value,)) if value<128 else bytes(((value&127)|128,))+uleb(value>>7))


def linkedit(start,delta):
    # Two regular exports. Check the complete trie and function-start list
    # as well as nlist entries, without relying on one to stand for another.
    def node(address):
        data = b"\0"+uleb(address)
        return bytes((len(data),))+data+b"\0"
    first = node(start)
    trie = b"\0\1_\0\5\0\2hia_probe\0\x1bcombine\0"+bytes((27+len(first),))+first+node(start+delta)
    fixups = pack("<12I",0,32,48,48,0,1,0,0,2,0,0,0)
    symbols = pack("<IBBHQIBBHQ",2,15,1,0,start,13,15,1,0,start+delta)
    strings = b" \0_hia_probe\0_combine\0\0\0"
    return fixups+trie.ljust(40,b"\0")+(uleb(start)+uleb(delta)).ljust(8,b"\0")+symbols+strings


def probe(image, target, n, body):
    need(target in TARGETS and n in range(2,7),"probe target and arity")
    dev = target==2
    start, end = (16384,32768) if dev else (544,16384)
    need(len(image)==end+152,"bounded linked file")
    need(unpack_from("<8I",image)==(0xfeedfacf,0x0100000c,0,6,10+dev,472+24*dev,1048709,0),
         "unsigned MH_DYLIB")
    need(sha256(image[:144]+image[152:start]).hexdigest()==HEADER[target],"locked linker commands")
    need(unpack_from("<II16sQQQQiiII",image,32)==(25,152,TEXT,0,end,0,end,5,5,1,0) and
         unpack_from("<II16sQQQQiiII",image,184)==
         (25,72,b"__LINKEDIT"+bytes(6),end,152,end,152,1,1,0,0),"RX and read-only segments")
    version = TARGETS[target][2]<<16
    need(unpack_from("<8I",image,440+24*dev)==(50,32,target,version,version,1,4,0x130107),
         "linked target and declared version")
    site = 8+4*n
    delta = (site+12+15)&~15
    size = delta+len(body)
    need(unpack_from("<16s16sQQIIIIIIII",image,104)==
         (SECTION,TEXT,start,size,start,4,0,0,0x80000400,0,0,0),"linked __text")
    code = image[start:start+size]
    need(not any(image[start+size:end]) and image[end:]==linkedit(start,delta),
         "padding, empty imports, exports, function starts and symbol table")
    need(unpack_from("<2I",code)==(0xa9bf7bfd,0x910003fd),"save x29 and x30")
    for i in range(n):
        need(unpack_from("<I",code,8+4*i)==(0x12001c00 | i<<5 | i,),"u8 argument extension")
    bl,restore,ret = unpack_from("<3I",code,site)
    need(bl>>26==0b100101 and site+4*(bl&0x3ffffff)==delta,"forward BL to _combine")
    need((restore,ret)==(0xa8c17bfd,0xd65f03c0) and not any(code[site+12:delta]),
         "restore frame, return and zero alignment")
    need(code[delta:]==body,"unchanged linked body")
    return code,dict(caller=start,site=start+site,callee=start+delta,return_to=start+site+4)
