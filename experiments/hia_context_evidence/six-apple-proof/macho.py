"""Static binding of the three fixed Apple object pairs and unsigned test dylibs."""
from hashlib import sha256
import struct
from probe import TARGETS

PINS = {
    "macos": ("5dc33c324984ed477407b8ed9f31d443fb27bd81bfd9b29c1419de0c7e0a80c4",
              "995156a29bd9ed5512f0d2f6aac506b506135ac8f41cc77d8ce68370827776aa"),
    "ios": ("9bc06e2f7bcbb043b4cd8b4c653520037147e445e813f0e8a95c153cbe1b89ea",
            "64819849ebf39dd7a1315add746a065dbdffee0b7d9081cdf914ff659bd990a1"),
    "ios-simulator": ("3b486805481e0fb5ea43ad3b443f3cf553e7b5c69e7efda5586e59f1b81248ed",
                      "bbe7f5c1d0159092fb9ab23e599ded4fe258059dd5c70d9f745a2e1de9924f5b"),
}


def sha(data):
    return sha256(data).hexdigest()


def need(ok, why):
    if not ok:
        raise ValueError(why)


def commands(data, platform, kind):
    magic,cpu,sub,typ,count,size,flags,reserved = struct.unpack_from("<8I",data)
    need((magic,cpu,sub,typ,reserved) == (0xfeedfacf,0x100000c,0,kind,0)
         and count <= 12 and size <= len(data)-32, "arm64 Mach-O header")
    off, items = 32, []
    for _ in range(count):
        cmd,n = struct.unpack_from("<II",data,off)
        need(8 <= n <= len(data)-off and n%8 == 0, "command size")
        items.append((cmd,n,off))
        off += n
    need(off == 32+size, "load command extent")
    _,p,minimum,_ = TARGETS[platform]
    versions = [(n,struct.unpack_from("<4I",data,at+8)) for cmd,n,at in items if cmd==0x32]
    tools = int(kind==6)
    need(versions == [(24+tools*8,(p,minimum<<16,0,tools))], "Apple platform or deployment target")
    return flags,items


def symbols(data, at):
    start,n,strings,length = struct.unpack_from("<4I",data,at+8)
    need(1 <= n <= 3 and start+16*n == strings and strings+length == len(data), "symbol extent")
    result = []
    for i in range(n):
        offset,kind,section,desc,value = struct.unpack_from("<IBBHQ", data,start+16*i)
        need(0 < offset < length and desc == 0, "symbol record")
        name = data[strings+offset:].split(b"\0",1)[0].decode("ascii")
        result.append((name,kind,section,value))
    return result


def object_text(data, platform, probe):
    flags,cmds = commands(data,platform,1)
    need(flags == (0x2000 if probe else 0) and
         cmds == [(25,152,32),(50,24,184),(2,24,208),(11,80,232)], "object commands")
    off,n,align,rel,count = (312,20,2,336,1) if probe else (320,164,4,488,0)
    need(struct.unpack_from("<16s4Q4I",data,40) == (bytes(16),0,n,off,n,7,7,1,0)
         and struct.unpack_from("<16s16s2Q8I",data,104) ==
         (b"__text".ljust(16,b"\0"),b"__TEXT".ljust(16,b"\0"),
          0,n,off,align,rel,count,0x80000400,0,0,0), "object text or relocation extent")
    names = symbols(data,208)
    if probe:
        need(names == [("ltmp0",14,1,0),("_hia_probe",15,1,0),("_weighted",1,0,0)],
             "caller symbol")
        where, info = struct.unpack_from("<II",data,rel)
        need((where,info & 0xffffff,(info>>24)&1,(info>>25)&3,(info>>27)&1,info>>28) ==
             (8,2,1,2,1,2) and struct.unpack_from("<I",data,off+where)[0] == 0x94000000,
             "ARM64_RELOC_BRANCH26")
        need(sha(data) == PINS[platform][0], "probe digest")
    else:
        need(names == [("_weighted",15,1,0)], "HIA export")
    return data[off:off+n]


def uleb(data, at):
    value = 0
    for index in range(5):
        need(at < len(data), "ULEB range")
        byte = data[at]
        at += 1
        value |= (byte & 127) << (7*index)
        if byte < 128:
            need(index == 0 or byte, "noncanonical ULEB")
            return value,at
    raise ValueError("oversize ULEB")


def exports(blob):
    """Parse only the two-leaf regular-export tree. No reexports or resolvers."""
    seen, result = set(), {}
    def visit(at, name):
        need(at not in seen and len(seen) < 4, "export tree cycle or extent")
        seen.add(at)
        size,at = uleb(blob,at)
        if size:
            end = at+size
            flags,at = uleb(blob,at)
            addr,at = uleb(blob,at)
            need(flags == 0 and at == end and at < len(blob) and blob[at] == 0
                 and name not in result, "export leaf")
            result[name] = addr
            return
        need(at < len(blob) and blob[at] in (1,2), "export children")
        count = blob[at]
        at += 1
        for _ in range(count):
            pos = blob.find(b"\0",at)
            need(pos > at, "export edge")
            label = blob[at:pos].decode("ascii")
            child,at = uleb(blob,pos+1)
            visit(child,name+label)
    visit(0,"")
    need(len(seen)==4 and len(result)==2, "export count")
    return result


def linked(data, platform, body, probe):
    flags,items = commands(data,platform,6)
    device = platform == "ios"
    text = 0x4000 if device else 0x230
    end = 0x8000 if device else 0x4000
    cmds = [(25,152),(25,72),(0x80000034,16),(0x80000033,16),(2,24),(11,80)]
    cmds += [(44,24)] if device else []
    cmds += [(13,40),(27,24),(50,32),(38,16),(41,16)]
    need(flags == 0x100085 and [(cmd,n) for cmd,n,_ in items] == cmds
         and len(data) == end+152, "linked command inventory")
    at = {cmd:off for cmd,_,off in items}
    need(struct.unpack_from("<16s4Q4I",data,40) == (b"__TEXT".ljust(16,b"\0"),0,end,0,end,5,5,1,0)
         and struct.unpack_from("<16s4Q4I",data,192) ==
         (b"__LINKEDIT".ljust(16,b"\0"),end,152,end,152,1,1,0,0), "segment permissions")
    need(struct.unpack_from("<16s16s2Q8I",data,104) ==
         (b"__text".ljust(16,b"\0"),b"__TEXT".ljust(16,b"\0"),text,196,text,4,0,0,0x80000400,0,0,0),
         "linked text")
    if device:
        need(struct.unpack_from("<4I",data,at[44]+8) == (0x4000,0x4000,0,0), "encrypted text")
    need(struct.unpack_from("<2I",data,at[50]+24) == (4,0x140108), "linker tag")
    need(struct.unpack_from("<18I",data,at[11]+8) == (0,0,0,2,2,0) + (0,)*12, "dynamic symbols")

    def blob(cmd,rel,size):
        need(struct.unpack_from("<II",data,at[cmd]+8) == (end+rel,size), "linkedit extent")
        return data[end+rel:end+rel+size]

    fixups = struct.unpack("<12I",blob(0x80000034,0,48))
    need(fixups == (0,32,48,48,0,1,0,0,2,0,0,0), "nonempty dynamic fixups")
    entries = exports(blob(0x80000033,48,40))
    need(entries == {"_hia_probe":text,"_weighted":text+32}
         and symbols(data,at[2]) == [(k,15,1,v) for k,v in entries.items()], "entry disagreement")
    starts = blob(38,88,8)
    first,i = uleb(starts,0)
    second,i = uleb(starts,i)
    need(first == text and second == 32 and i < len(starts) and not any(starts[i:]),
         "function starts")
    blob(41,96,0)
    code = data[text:text+196]
    expected = bytearray(probe)
    delta = entries["_weighted"] - (entries["_hia_probe"]+8)
    need(delta % 4 == 0 and -(1<<27) <= delta < (1<<27), "branch range")
    struct.pack_into("<I",expected,8,0x94000000|((delta//4)&0x3ffffff))
    need(code[:20] == bytes(expected) and code[20:32] == bytes(12) and code[32:] == body,
         "linked branch, padding or HIA text")
    need(sha(data) == PINS[platform][1], "linked image digest")
    return code,dict(exports=entries, code_bytes=len(code),text_sha256=sha(code),
                     dylib_sha256=sha(data),dylib_bytes=len(data), dynamic_fixups=0,imports=[],
                     segments={"__TEXT":"RX","__LINKEDIT":"R"},resolved_bl_delta=delta)
