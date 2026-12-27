"""Fixed-profile, independent ELF reader. Operates on non-executable byte copies."""
from struct import pack,pack_into,unpack_from
from cases import PAIRS,digest,require

IDENT = b"\x7fELF\x02\x01\x01"+bytes(9)


def typed(mod,name,count):
    return f".hia_slots_v1_effect0.m{len(mod):04x}{mod}f{len(name):04x}{name}p{count:02x}"+("01"*count)+"r01"


def split(packet):
    require(packet[:37]==pack("<8s3Q5s",b"HIALNK01",2,5,0,b"entry"),"HIALNK01 header")
    at,parts = 37,[]
    for _ in range(2):
        n, = unpack_from("<Q",packet,at)
        require(512<=n<=4096 and at+8+n<=len(packet),"object bounds")
        parts.append(packet[at+8:at+8+n])
        at += 8+n
    require(at==len(packet),"unclaimed packet bytes")
    return tuple(parts)


def parse(obj,wanted):
    ident,kind,machine,version,entry,phoff,shoff,flags,head,phlen,phcount,shlen,shcount,shnames = (
        unpack_from("<16sHHIQQQIHHHHHH",obj))
    require(ident==IDENT and (kind,machine,version)==(1,62,1) and not any((entry,phoff,flags,phlen,phcount))
            and (head,shlen,shcount,shnames)==(64,64,7,4) and shoff+448==len(obj) and shoff%8==0,"ET_REL")
    headers = [unpack_from("<IIQQQQIIQQ",obj,shoff+64*j) for j in range(7)]
    require(not any(headers[0]),"null section")
    labels = b"\0.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0.rela.text\0"
    expected = [(b".text",1,6,0,0,16,0),(b".symtab",2,0,3,2,8,24),(b".strtab",3,0,0,0,1,0),
                (b".shstrtab",3,0,0,0,1,0),(b".note.GNU-stack",1,0,0,0,1,0),(b".rela.text",4,0,2,1,8,24)]
    sections = []
    cursor = 64
    for row,want in zip(headers[1:],expected,strict=True):
        name,ty,fl,addr,pos,n,link,info,alignment,stride = row
        require((ty,fl,link,info,alignment,stride)==want[1:] and addr==0
            and name==labels.index(b"\0"+want[0]+b"\0")+1 and pos==(cursor+alignment-1)//alignment*alignment
            and not any(obj[cursor:pos]) and pos+n<=shoff,"section contents and extent")
        sections.append(obj[pos:pos+n])
        cursor = pos+n
    text,symbols,strings,shstr,note,rela = sections
    require(cursor==shoff and not note and shstr==labels and 32<=len(text)<=1536
            and len(symbols)==24*(len(wanted)+2) and not any(symbols[:24])
            and unpack_from("<IBBHQQ",symbols,24)==(0,3,0,1,0,0),"canonical sections")
    names = bytearray(b"\0")
    records = []
    pos = 0
    for i,(label,vis,section) in enumerate(wanted,2):
        name,info,other,ndx,offset,size = unpack_from("<IBBHQQ",symbols,24*i)
        require((name,info,other,ndx)==(len(names),18,vis,section),"typed binding")
        names.extend(label.encode("ascii")+b"\0")
        if section:
            require(offset==pos and 1<=size<=len(text)-offset and text[offset+size-1]==195,"definition coverage")
            pos += size
        else:
            require(offset==size==0,"undefined import")
        records.append(dict(symbol=label,index=i,section=section,hidden=bool(vis),offset=offset,size=size))
    require(bytes(names)==strings and pos==len(text),"full typed identity")
    return text,records,rela


def resolve(name,packet,image):
    app,lib = split(packet)
    arity,symbol = PAIRS[name]
    params = 0 if name=="launch" else arity
    caller = typed("app","entry",params)
    callee = typed("lib",symbol,arity)
    left,main,rela = parse(app,[(caller,2,1),("entry",0,1),(callee,2,0)])
    right,definitions,provider_rela = parse(lib,[(callee,2,1)])
    require(not provider_rela and len(rela)==(48 if name=="spread" else 24),"call count")
    require(len(left)%16==0,"fixture requires two contiguous aligned instruction regions")
    expected = bytearray(left+right)
    links = []
    for pos in range(0,len(rela),24):
        place,info,bias = unpack_from("<QQq",rela,pos)
        require(0<place<=main[0]["size"]-4 and place> (links[-1]["offset"]+3 if links else 0)
                and (info,bias)==((4<<32)|4,-4) and left[place-1:place+4]==bytes.fromhex("e800000000"),
                "cross-object relocation fields")
        target = len(left)+definitions[0]["offset"]
        delta = target+bias-place
        require(0<delta<2**31 and place+4+delta==target,"rel32 distance")
        pack_into("<i",expected,place,delta)
        links.append(dict(offset=place,target=target,displacement=delta,symbol=callee))
    entry = main[1]["offset"]
    call = entry+main[1]["size"]-14
    require(left[call]==0xe8 and call+5+unpack_from("<i",left,call+1)[0]==0,"SysV wrapper call")
    require(len(image)==4096 and unpack_from("<16sHHIQQQIHHHHHH",image)==
            (IDENT,2,62,1,0x4000e8,64,0,0,64,56,3,0,0,0),"HIA image header")
    rx,rw,stack = [unpack_from("<IIQQQQQQ",image,64+56*j) for j in range(3)]
    end = 256+len(expected)
    require(rx==(1,5,0,0x400000,0x400000,end,end,4096) and rw==(1,6,4096,0x401000,0x401000,0,0,4096)
            and stack==(0x6474e551,6,0,0,0,0,0,16) and not any(image[end:]),"HIA program headers")
    stub = bytes.fromhex("31ed4883e4f0e8")+pack("<i",256+entry-243)+bytes.fromhex("4889c7b83c0000000f050f0b00")
    require(image[232:256]==stub and image[256:end]==expected,"entry stub, alignment or linked text")
    meta = dict(name=name,arity=params,import_arity=arity,entry=entry,wrapper_call=call,
                objects=[dict(sha256=digest(raw),size=len(raw),symbols=records,text_bytes=len(text))
                         for raw,records,text in ((app,main,left),(lib,definitions,right))],
                image_sha256=digest(image),packet_sha256=digest(packet),text_sha256=digest(expected),
                text_bytes=len(expected),cross_calls=links)
    return meta,image[256:end]
