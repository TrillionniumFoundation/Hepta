"""Model the straight-line register and private spill fragments and check the entire ELF object.

Only a pure, uniform-width single-block function admitted by share.validate
is in scope. Interpret each register by the SSA node giving its low w bits.
"""
from pathlib import Path
from struct import pack, unpack_from
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from share import validate, need, digest, encode
from certificate import trace

PARAMETERS = [7,6,2,1,8,9]
ALLOWED = {0,1,2,6,7,8,9,10,11}
OPERATIONS = {1:"int.add.wrap",41:"int.sub.wrap",33:"bit.and",9:"bit.or",49:"bit.xor"}
NAMES = b"\x00.text\x00.rela.text\x00.symtab\x00.strtab\x00.shstrtab\x00.note.GNU-stack\x00"


def envelope(code, symbol):
    """Independent ELF64 representation for exactly one public function."""
    st = b"\0"+symbol.encode("ascii")+b"\0"
    syms = bytes(24)+pack("<IBBHQQ",0,3,0,1,0,0)+pack("<IBBHQQ",1,18,0,1,0,len(code))
    table = 64+((len(code)+7)&-8)
    strings = table+len(syms)
    labels = strings+len(st)
    end = labels+len(NAMES)
    shoff = (end+7)&-8
    header = pack("<16sHHIQQQIHHHHHH",b"\x7fELF\2\1\1",1,62,1,0,0,shoff,0,64,0,0,64,7,5)
    def section(name,kind,flags,offset,size,link,info,align,entry):
        index = NAMES.index(b"\0"+name+b"\0")+1
        return pack("<IIQQQQIIQQ",index,kind,flags,0,offset,size,link,info,align,entry)
    content = (header+code).ljust(table,b"\0")+syms+st+NAMES
    return (content.ljust(shoff,b"\0")+bytes(64)+
            section(b".text",1,6,64,len(code),0,0,16,0)+
            section(b".rela.text",4,0,table,0,3,1,8,24)+
            section(b".symtab",2,0,table,72,4,2,8,24)+
            section(b".strtab",3,0,strings,len(st),0,0,1,0)+
            section(b".shstrtab",3,0,labels,len(NAMES),0,0,1,0)+
            section(b".note.GNU-stack",1,0,end,0,0,0,1,0))


def check(program, image, *, stack_limit=0):
    need(type(stack_limit) is int and 0<=stack_limit<=65536,"stack budget")
    word = validate(program)
    function, = program["functions"]
    need(64+448<=len(image)<=1048576,"ELF size")
    shoff, = unpack_from("<Q",image,40)
    need(shoff+448==len(image),"ELF extent")
    size, = unpack_from("<Q",image,shoff+64+32)
    code = image[64:64+size]
    need(envelope(code,function["name"])==image,"ELF contents")
    tail = {"u8":b"\x0f\xb6\xc0","u32":b"\x89\xc0"}.get(word,b"")+b"\xc3"
    need(code.endswith(tail),"return width")
    text = code[:-len(tail)]
    registers = {r:-1-i for i,r in enumerate(PARAMETERS[:len(function["params"])])}
    used = set(registers)
    nodes = []
    moves = 0
    frame = []
    depth = stores = loads = 0
    pc = 0
    while pc<len(text):
        if stack_limit and text.startswith(b"\x41\x52",pc):
            # PUSH R10 stores one defined 64-bit value at entry RSP - depth.
            depth += 8
            need(10 in registers and depth<=stack_limit,"defined push within budget")
            frame.append(registers[10])
            pc += 2
            continue
        if stack_limit and text.startswith(b"\x48\x81\xc4",pc):
            # ADD RSP, imm32, with positive, exact restoration before the tail.
            need(pc+7==len(text) and depth and
                 unpack_from("<i",text,pc+3)[0]==depth,"restore frame")
            pc += 7
            frame.clear()
            break
        if (stack_limit and pc+8<=len(text) and text[pc] in (0x48,0x4c)
                and text[pc+1] in (0x89,0x8b) and text[pc+2]&0xc7==0x84):
            rex,op,modrm,sib = text[pc:pc+4]
            reg = ((modrm>>3)&7) | ((rex&4)<<1)
            disp, = unpack_from("<i",text,pc+4)
            need(sib==0x24 and reg in ALLOWED,"RSP plus displacement")
            need(disp>=0 and disp%8==0 and disp+8<=depth,"allocated word")
            # Index zero is the first push, the current RSP points at the last.
            index = len(frame)-1-disp//8
            if op==0x89:
                need(reg in registers,"defined store")
                frame[index] = registers[reg]
                stores += 1
            else:
                registers[reg] = frame[index]
                loads += 1
            used.add(reg)
            pc += 8
            continue
        need(pc+3<=len(text),"instruction length")
        rex,op = text[pc:pc+2]
        need(rex in (0x48,0x49,0x4c,0x4d),"register operands")
        pc += 2
        if op==15:
            need(pc+2<=len(text) and text[pc]==175,"multiply")
            pc += 1
        modrm = text[pc]
        pc += 1
        need(modrm>>6==3,"register addressing")
        reg = ((modrm>>3)&7) | ((rex&4)<<1)
        rm = (modrm&7) | ((rex&1)<<3)
        need(reg in ALLOWED and rm in ALLOWED,"caller-saved registers")
        used.update((reg,rm))
        if op==137:
            need(reg in registers,"defined copy input")
            registers[rm] = registers[reg]
            moves += 1
        else:
            need(op in OPERATIONS or op==15,"arithmetic")
            dst,src = (reg,rm) if op==15 else (rm,reg)
            need(dst in registers and src in registers,"defined arithmetic inputs")
            kind = "int.mul.wrap" if op==15 else OPERATIONS[op]
            nodes.append((kind,word,registers[dst],registers[src]))
            registers[dst] = len(nodes)-1
    need(not frame,"unrestored frame")
    header,source,ret = trace(program)
    need(0 in registers and nodes==source and registers[0]==ret,"machine trace")
    memory = dict(frame_bytes=depth,loads=loads,stores=stores,pushes=depth//8) if stack_limit else {}
    return dict(**memory,operations=len(nodes),moves=moves,registers=sorted(used),
                trace=digest(encode((header,nodes,ret))),text=digest(code),text_bytes=size)
