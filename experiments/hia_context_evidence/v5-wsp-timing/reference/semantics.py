"""Finite, straight-line x86-64 semantics of the exact linked WSP text sections."""
import re
import struct
import z3 as z

def bv(x):
    return z.BitVecVal(x,64)

def section(raw,fn):
    assert raw[:7]==b'\x7fELF\x02\x01\x01' and struct.unpack_from("<HH",raw,16)==(3,62)
    off=struct.unpack_from("<Q",raw,40)[0]
    stride,count,names=struct.unpack_from("<3H",raw,58)
    assert stride==64 and 1<names<count and off+stride*count<=len(raw)
    rows=[struct.unpack_from("<IIQQQQIIQQ",raw,off+stride*i) for i in range(count)]
    def blob(n):
        a,b=rows[n][4:6]
        assert a+b<=len(raw)
        return raw[a:a+b]
    def name(table,i):
        data=blob(table)
        return data[i:data.index(b'\0',i)].decode("ascii")
    index,=[i for i,r in enumerate(rows) if name(names,r[0])==".text"]
    text=blob(index)
    assert rows[index][1:3]==(1,6)
    addr=rows[index][3]
    headers=struct.unpack_from("<Q",raw,32)[0]
    size,number=struct.unpack_from("<HH",raw,54)
    assert size==56
    ph=[struct.unpack_from("<IIQQQQQQ",raw,headers+size*i) for i in range(number)]
    assert any(t==1 and flags==5 and base<=addr and addr+len(text)<=base+filesz
               and pos+addr-base==rows[index][4] for t,flags,pos,base,_,filesz,mem,align in ph)
    entry=None
    for idx,tab in enumerate(rows):
        if tab[1]==4:
            for pos,info,addend in struct.iter_unpack("<QQq",blob(idx)):
                assert pos+8<=addr or pos>=addr+len(text)
        if tab[1] not in (2,11):
            continue
        seen={}
        for ni,ty,vis,ix,value,length in struct.iter_unpack("<IBBHQQ",blob(idx)):
            if ix!=index:continue
            key=name(tab[6],ni)
            assert key not in seen
            seen[key]=(value-addr,length)
        start,n=seen[fn]
        assert start+n==len(text)
        if tab[1]==2:assert seen["__hia_native_fn_0"]==(0,start)
        if entry is not None:assert start==entry
        entry=start
    assert entry is not None
    return text,entry,addr

def decode(code,pc):
    value=code[pc:pc+15]
    a=value[0]
    # Instructions without a variable ModR/M byte.
    for pattern,op in ((b'\x55','push'),(b'\xc9','leave'),(b'\xc3','ret'),
                       (b'\x48\x85\xc0','test'),(b'\x48\x39\xc8','cmp'),
                       (b'\x48\x09\xc8','or'),(b'\x48\x21\xc8','and'),
                       (b'\x48\x0f\x45\xc1','cmovne')):
        if value.startswith(pattern):
            return len(pattern),op,None
    if a in (0xe8,0xe9):
        return 5,("call" if a==0xe8 else "jmp"),pc+5+struct.unpack_from("<i",value,1)[0]
    if value[:2]==b'\x40\x0f' and value[3]==0xc0:
        assert value[2] in (0x92,0x93,0x94,0x96,0x97)
        return 4,"set",value[2]
    if a==0xb8:return 5,"imm",struct.unpack_from("<I",value,1)[0]
    if value[:2]==b'\x48\xb8':return 10,"imm",struct.unpack_from("<Q",value,2)[0]
    if value[:3]==b'\x48\x83\xec':return 4,"sub",struct.unpack_from("<b",value,3)[0]
    if value[:3]==b'\x48\x81\xec':return 7,"sub",struct.unpack_from("<i",value,3)[0]
    # REX.W MOV and LEA, only register or base+disp32 addressing.
    assert a in (0x48,0x49,0x4c,0x4d) and value[1] in (0x89,0x8b,0x8d), (pc,value.hex())
    mode=value[2]>>6
    reg=((value[2]>>3)&7)+(8 if a&4 else 0)
    rm=(value[2]&7)+(8 if a&1 else 0)
    if mode==3:
        assert value[1] in (0x89,0x8b)
        return 3,"mov",(rm,reg) if value[1]==0x89 else (reg,rm)
    assert mode==2
    length=7
    if (rm&7)==4:
        assert value[3]==0x24
        length+=1
    disp=struct.unpack_from("<i",value,length-4)[0]
    return length,{0x89:"store",0x8b:"load",0x8d:"lea"}[value[1]],(reg,rm,disp)

def machine(raw,name,x,dis):
    text,start,addr=section(raw,name)
    # A stack address is a signed distance from the initial RSP. Integer user
    # words are opaque 64-bit vectors and can never be used as pointers here.
    r=[z.BitVec("initial_"+str(i),64) for i in range(16)]
    saved={i:r[i] for i in (3,5,12,13,14,15)}
    for i,arg in zip((7,6,2,1,8,9),x):r[i]=arg
    r[4]=0
    slots={}
    touched=set()
    reads=stores=probes=0
    low=0
    cmp=test=None
    pc=start
    after=None
    saved_pc=None
    inst={}
    def offset(base,d):
        assert type(r[base]) is int and type(r[4]) is int
        j=r[base]+d
        assert -4096<=r[4]<=j<0 and j%8==0
        return j
    while True:
        assert pc not in inst and 0<=pc<len(text)
        n,op,arg=decode(text,pc)
        inst[pc]=n
        pc+=n
        if op=="push":
            r[4]-=8
            slots[r[4]]=r[5]
        elif op=="leave":
            assert type(r[5]) is int
            r[4]=r[5]
            r[5]=slots.pop(r[4])
            r[4]+=8
        elif op=="ret":
            if after is None:
                assert r[4]==0
                break
            assert r[4]==saved_pc and slots.pop(r[4])==("return",after)
            r[4]+=8
            pc,after=after,None
        elif op=="call":
            assert after is None and arg==0 and (8+r[4])%16==0
            after=pc
            r[4]-=8
            saved_pc=r[4]
            slots[r[4]]=("return",after)
            pc=arg
            cmp=test=None
        elif op=="jmp":
            assert pc==arg
        elif op=="mov":
            dst,src=arg
            assert dst!=4
            r[dst]=r[src]
        elif op=="sub":
            assert 0<arg<=4096 and arg%16==0
            r[4]-=arg
            low=min(low,r[4])
            assert low>=-4096
            cmp=test=None
        elif op in ("lea","store","load"):
            reg,base,d=arg
            j=offset(base,d)
            touched.add(j)
            if op=="lea":
                r[reg]=j
            elif op=="store":
                assert j not in (saved_pc,-8) and j!=r[5]
                slots[j]=r[reg]
                stores+=1
            elif base==4 and d==0 and reg==11:
                probes+=1
                r[reg]=slots.get(j,z.BitVec("probe_"+str(probes),64))
            else:
                r[reg]=slots[j]
                reads+=1
        elif op=="imm":
            r[0]=bv(arg)
        elif op=="cmp":
            a,b=r[0],r[1]
            assert z.is_bv(a) and z.is_bv(b)
            cmp={0x92:z.ULT(a,b),0x93:z.UGE(a,b),0x94:a==b,0x96:z.ULE(a,b),0x97:z.UGT(a,b)}
            test=None
        elif op=="set":
            assert cmp is not None
            r[0]=(r[0]&bv(~255))|z.If(cmp[arg],bv(1),bv(0))
        elif op in ("and","or"):
            r[0]=r[0]&r[1] if op=="and" else r[0]|r[1]
            cmp=test=None
        elif op=="test":
            test=r[0]!=bv(0)
            cmp=None
        elif op=="cmovne":
            assert test is not None
            r[0]=z.If(test,r[1],r[0])
        else:
            raise ValueError(op)
    assert pc==len(text) and saved_pc is not None and probes==2
    assert all(z.eq(r[i],v) for i,v in saved.items())
    assert z.is_bv(r[0]) and r[0].size()==64
    seen=set()
    for pc,n in inst.items():
        for i in range(pc,pc+n):
            assert i not in seen
            seen.add(i)
    # Only the fail-stop tail after the internal RET is unreachable.
    assert set(range(len(text)))-seen==set(range(start-7,start))
    assert text[start-7]==0xe8 and text[start-2:start]==b'\x0f\x0b'
    ref={}
    for line in dis.decode().splitlines():
        row=re.fullmatch(r"\s*([0-9a-f]+):\t([0-9a-f ]+)\t.*",line)
        if row:
            pos=int(row[1],16)-addr
            ref[pos]=bytes.fromhex(row[2])
    assert all(ref[pc]==text[pc:pc+n] for pc,n in inst.items())
    return r[0],dict(instructions=len(inst),text=len(text),reachable=len(seen),
                     low_water=-low,reads=reads,stores=stores,stack_probes=probes,
                     stack_words=len(touched),symbol_offset=start)
