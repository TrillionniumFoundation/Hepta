"""Strict parser for the specific SysV, one-global, relocation-free ET_REL profile."""
from struct import unpack_from
from corpus import require


def inspect_elf(data,symbol,body=None):
    require(1<=len(symbol)<=128 and 64<=len(data)<=1424,"extent")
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
        (b".symtab",2,0,4,2,8,24),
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
    require(not (rela or note) and shstrtab==labels and strings==b"\0"+symbol+b"\0"
            and len(table)==72 and not any(table[:24]),"section contents")
    require(unpack_from("<IBBHQQ",table,24)==(0,3,0,1,0,0)
            and unpack_from("<IBBHQQ",table,48)==(1,18,0,1,0,len(code)),"symbol records")
    require(1<=len(code)<=644 and code[-1]==0xc3 and (body is None or body==code),"body")
    return code
