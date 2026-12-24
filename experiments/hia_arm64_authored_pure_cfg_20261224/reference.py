"""Independent GNU mnemonic reference, never the actual output producer."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import struct
def assembly(packet,name):
    _,n,p,_=struct.unpack_from("<4Q",packet)
    instructions=["nop"]*((32+n*256)//4);labels={0:name}
    def set_at(at,text):
        assert at%4==0 and instructions[at//4]=="nop";instructions[at//4]=text
    set_at(0,"sub sp,sp,#64")
    for i in range(p):set_at(4+4*i,f"str x{i},[sp,#{8*i}]")
    set_at(20,"b .Lblock0")
    def transfer(at,args,target):
        for i,x in enumerate(args):set_at(at+4*i,f"ldr x{9+i},[sp,#{8*x}]")
        for i,x in enumerate(args):set_at(at+16+4*i,f"str x{9+i},[sp,#{8*i}]")
        set_at(at+32,f"b .Lblock{target}")
    for b in range(n):
        base=32+256*b;labels[base]=f".Lblock{b}"
        p,count,term,cond,t0,a0,t1,a1,*rest=struct.unpack_from("<32Q",packet,base)
        for i in range(count):
            op,x,y,imm=rest[8+i*4:12+i*4];at=base+24*i
            if op==1:
                set_at(at,f"movz x11,#{imm&65535}")
                for k in range(1,4):set_at(at+4*k,f"movk x11,#{(imm>>(16*k))&65535},lsl #{16*k}")
            else:
                set_at(at,f"ldr x9,[sp,#{8*x}]");set_at(at+4,f"ldr x10,[sp,#{8*y}]")
                if op in (2,3,4):set_at(at+8,("add","sub","mul")[op-2]+" x11,x9,x10")
                else:
                    set_at(at+8,"cmp x9,x10");set_at(at+12,"cset x11,"+("eq","ne","lo")[op-5])
            set_at(at+16,f"str x11,[sp,#{8*(p+i)}]")
        at=base+96
        if term==1:
            set_at(at,f"ldr x0,[sp,#{8*cond}]");set_at(at+4,"add sp,sp,#64");set_at(at+8,"ret")
        elif term==2:transfer(at,rest[:a0],t0)
        else:
            set_at(at,f"ldr x9,[sp,#{8*cond}]");set_at(at+4,f"cbz x9,.Lfalse{b}")
            labels[at+64]=f".Lfalse{b}";transfer(at+8,rest[:a0],t0);transfer(at+64,rest[4:4+a1],t1)
    lines=[".text",f".global {name}",f".type {name},%function"]
    for i,m in enumerate(instructions):
        if i*4 in labels:lines.append(labels[i*4]+":")
        lines.append("    "+m)
    lines.extend([f".size {name},.-{name}",'.section .note.GNU-stack,"",%progbits'])
    return "\n".join(lines)+"\n"
