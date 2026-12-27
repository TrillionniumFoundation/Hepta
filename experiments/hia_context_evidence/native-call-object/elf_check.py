"""Strict parser for the specific SysV, multiple-function, local-call ET_REL profile."""
from struct import unpack_from
from binding import require,digest
from struct import pack_into


def inspect_elf(data,items):
    items = [dict(item,symbol=item["name"].encode("ascii"),binding=int(item["public"])) for item in items]
    symbols = [x["name"].encode("ascii") for x in items]
    locals_count = sum(x["public"]==0 for x in items)
    require(1<=len(items)<=4 and 64<=len(data)<=3816 and len(symbols)==len(set(symbols)) and
            all(1<=len(s)<=128 for s in symbols) and locals_count<len(items),"batch profile")
    ident,kind,machine,version,entry,phoff,shoff,flags,ehsize,phent,phnum,shent,shnum,names = (
        unpack_from("<16sHHIQQQIHHHHHH",data))
    require(ident==b"\x7fELF\x02\x01\x01"+bytes(9) and (kind,machine,version)==(1,62,1)
            and not (entry or phoff or flags or phent or phnum) and
            (ehsize,shent,shnum,names)==(64,64,7,5) and shoff%8==0 and
            shoff+shent*shnum==len(data),"ELF header")
    headers = [unpack_from("<IIQQQQIIQQ",data,shoff+i*shent) for i in range(shnum)]
    require(not any(headers[0]),"null section")
    labels = b"\0.text\0.rela.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0"
    expected = (
        (b".text",1,6,0,0,16,0),
        (b".rela.text",4,0,3,1,8,24),
        (b".symtab",2,0,4,2+locals_count,8,24),
        (b".strtab",3,0,0,0,1,0),
        (b".shstrtab",3,0,0,0,1,0),
        (b".note.GNU-stack",1,0,0,0,1,0))
    end,contents = ehsize,[]
    for row,meta in zip(headers[1:],expected,strict=True):
        name,t,f,address,off,size,link,info,align,stride = row
        require(name==labels.index(b"\0"+meta[0]+b"\0")+1 and address==0 and
                (t,f,link,info,align,stride)==meta[1:],"section descriptor")
        require(end<=off<end+align and off%align==0 and off+size<=shoff and
                not any(data[end:off]),"section packing")
        contents.append(data[off:off+size])
        end = off+size
    require(0<=shoff-end<8 and not any(data[end:shoff]),"trailing padding")
    code,rela,table,strings,shstrtab,note = contents
    names = b"\0"+b"".join(s+b"\0" for s in sorted(symbols))
    require(not note and shstrtab==labels and strings==names and
            len(table)==24*(2+len(items)) and not any(table[:24]),"section contents")
    require(unpack_from("<IBBHQQ",table,24)==(0,3,0,1,0,0),"local section record")
    offsets = {}
    for j,item in enumerate(sorted(items,key=lambda v:(v["binding"],v["symbol"])),2):
        idx,info,visibility,section_id,start,n = unpack_from("<IBBHQQ",table,j*24)
        g = item["binding"]
        name = item["symbol"]
        require(g in (0,1) and section_id==1 and idx==strings.index(b"\0"+name+b"\0")+1
                and (info,visibility)==((18,0) if g else (2,2)),"function entry")
        require(1<=n<=644 and start+n<=len(code),"function extent")
        offsets[name] = (start,n)
    cursor = 0
    records = []
    for item in items:
        name = item["symbol"]
        off,n = offsets[name]
        require(off==cursor and code[off+n-1]==195,"packed, nonoverlapping function")
        body = code[off:off+n]
        require("body" not in item or item["body"]==body,"per-function previous text")
        records.append({"name":name.decode("ascii"),"global":bool(item["binding"]),
                        "offset":off,"size":n,"text_sha256":digest(body)})
        cursor += n
    require(cursor==len(code),"unclaimed text")
    return resolve(code,records,rela,items)


def resolve(code,records,rela,items):
    """Independently bind every relocation to its source call site and target function."""
    calls = [(f,x) for f,x in zip(records,items,strict=True) if x["kind"]!="leaf"]
    require(len(rela)==len(calls)*24,"relocation count")
    indexed = sorted(records,key=lambda f:(f["global"],f["name"]))
    names = {x["name"]:x for x in items}
    links = []
    linked = bytearray(code)
    for i,(caller,meta) in enumerate(calls):
        at,info,addend = unpack_from("<QQq",rela,i*24)
        require(at==caller["offset"]+5 and (info&0xffffffff)==4 and addend==-4
                and 2<=info>>32<len(indexed)+2,"relocation field")
        target = indexed[(info>>32)-2]
        require(meta["target"]==target["name"] and not target["global"] and
                names[target["name"]]["arity"]==meta["arity"] and
                target["offset"]>=caller["offset"]+caller["size"],"binding, order or signature")
        start = caller["offset"]
        body = code[start:start+caller["size"]]
        require(body[:9]==bytes.fromhex("4883ec08e800000000") and body[9:13]==bytes.fromhex("4883c408")
                and body[-1]==195,"wrapper layout")
        if meta["kind"]=="call":
            require(len(body)==14 and meta["delta"]==0,"plain wrapper")
        else:
            require(meta["kind"]=="call.add.wrap.imm32" and len(body)==21 and body[13:16]==b"\x48\x81\xc0"
                    and unpack_from("<i",body,16)[0]%(1<<64)==meta["delta"],"post-call arithmetic")
        displacement = target["offset"]+addend-at
        require(-(1<<31)<=displacement<(1<<31) and at+4+displacement==target["offset"],"rel32 range")
        pack_into("<i",linked,at,displacement)
        links.append(dict(caller=caller["name"],target=target["name"],offset=at,symbol_index=info>>32,
                          type=4,addend=-4,displacement=displacement,target_offset=target["offset"]))
    return code,records,links,bytes(linked)
