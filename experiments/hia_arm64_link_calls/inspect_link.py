# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent x86-64 data reader for the tiny lib -> app link fixture."""
from struct import pack,pack_into,unpack_from

from native import need


def object_parts(raw):
    need(raw[:7] == b"\x7fELF\2\1\1" and unpack_from("<HHI",raw,16) == (1,62,1),"x86-64 ET_REL")
    start, = unpack_from("<Q",raw,40)
    stride,count,strings = unpack_from("<3H",raw,58)
    need(stride == 64 and count == 7 and start+64*count == len(raw),"section table")
    entries = [unpack_from("<II4QIIQQ",raw,start+i*64) for i in range(count)]

    def data(index):
        off,n = entries[index][4:6]
        need(off+n <= start,"entry range")
        return raw[off:off+n]

    names = data(strings)
    ids = {names[x[0]:].split(b"\0",1)[0]:i for i,x in enumerate(entries)}
    text,table,rel = (ids[key] for key in (b".text",b".symtab",b".rela.text"))
    need(entries[text][1:3] == (1,6) and entries[table][1] == 2 and entries[rel][1] == 4,"section kinds")
    need(entries[rel][6:8] == (table,text) and entries[rel][9] == entries[table][9] == 24,"section links")
    labels = data(entries[table][6])
    table_data = data(table)
    code = data(text)
    symbols = {}
    for i in range(0,len(table_data),24):
        j,info,visibility,sec,off,n = unpack_from("<IBBHQQ",table_data,i)
        if not j:
            continue
        name = labels[j:labels.index(b"\0",j)]
        need(info == 18 and sec in (0,text) and off+n <= len(code),"function symbol")
        symbols[i//24] = (name,bool(sec),off,n)
    fixes = data(rel)
    return code,symbols,[unpack_from("<QQq",fixes,i) for i in range(0,len(fixes),24)]


def validate(v,spec,objects,image,value):
    _,entry,argc,descriptor = spec.signature(v)
    need(image[:7] == b"\x7fELF\2\1\1" and unpack_from("<HHIQ",image,16)
         == (2,62,1,0x400000+232),"linked ELF")
    provider,consumer = map(object_parts,objects)
    code,symbols,fix = provider
    body,mapping,edges = consumer
    need(len(symbols) == 1 and not fix and len(edges) == 1,"module edges")
    symbol,defined,at,length = next(iter(symbols.values()))
    need(b"lib" in symbol and b"f1" in symbol and defined and length and
         code.count(b"\x48\xb8"+pack("<Q",value)) == 1,"constant provider")
    off,info,addend = edges[0]
    need((info&0xffffffff,addend) == (4,-4) and mapping[info>>32] == (symbol,False,0,0),"one PLT32")
    need(body[off-1:off+4] == b"\xe8\0\0\0\0","unapplied call")
    start,second = 256,256+((len(code)+15)&-16)
    resolved = bytearray(body)
    pack_into("<i",resolved,off,start+at+addend-(second+off))
    end = second+len(body)
    need(image[start:second] == code.ljust(second-start,b"\0") and
         image[second:end] == resolved and not any(image[end:4096]),"complete text and relative call")
    dest = second+off+4+unpack_from("<i",image,second+off)[0]
    need(dest == start+at,"provider address")
    public, = [(second+addr,n) for name,inside,addr,n in mapping.values() if inside and name == entry]
    slots = tuple(spec.TYPE[t] for t in spec.PARAMS[v])
    if descriptor:
        need(len(image) == 4352 and image[4096:4104] == descriptor and image[232:256] == b"\x0f\x0b"+bytes(22),
             "callable entry")
        fields = unpack_from("<32Q",image,4096)
        need(fields[1:8] == (v if v < 7 else 1,4096,232,*public,start,end),"callable bounds")
        need(fields[8:12] == (len(slots),16,3 if v == 5 else 1,14 if v != 7 else 0)
             and fields[12:12+len(slots)] == slots,"parameter and result shape")
    else:
        need(v == 6 and len(image) == 4096 and image[238] == 0xe8 and
             243+unpack_from("<i",image,239)[0] == public[0],"scalar entry")
    return dict(constant=value,call=second+off-1,provider=dest,entry=public[0],text_end=end,
                symbol=symbol.decode(),imported_type=list(slots),trailer=descriptor.decode())
