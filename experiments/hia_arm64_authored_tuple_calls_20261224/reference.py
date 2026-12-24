"""Independent GNU mnemonic reference for HCFG6403."""
import struct
def assembly(packet,name):
    _,nf,nb,_=struct.unpack_from("<4Q",packet);instructions=["nop"]*((nf*32+nb*256)//4);labels={0:name}
    def put(at,text):
        assert at%4==0 and instructions[at//4]=="nop";instructions[at//4]=text
    def transfer(at,args,target):
        for i,x in enumerate(args):put(at+4*i,f"ldr x{9+i},[sp,#{8*x}]")
        for i,x in enumerate(args):put(at+16+4*i,f"str x{9+i},[sp,#{8*i}]")
        put(at+32,f"b .Lblock{target}")
    for fi in range(nf):
        first,count,p,rank,returns,_=struct.unpack_from("<6Q",packet,32+48*fi);at=fi*32+first*256
        if fi:labels[at]=f".Lfn{fi}"
        put(at,"sub sp,sp,#80");put(at+4,"str x30,[sp,#64]")
        for i in range(p):put(at+8+4*i,f"str x{i},[sp,#{8*i}]")
        put(at+24,f"b .Lblock{first}")
        for b in range(first,first+count):
            base=(fi+1)*32+b*256;labels[base]=f".Lblock{b}"
            p,nop,term,cond,t0,a0,t1,a1,*rest=struct.unpack_from("<48Q",packet,32+48*nf+384*b);defined=p
            for i in range(nop):
                op,x,y,imm,target,argc,z,w=rest[8+i*8:16+i*8];at=base+32*i
                if op==8:
                    for j,arg in enumerate((x,y,z,w)[:argc]):put(at+4*j,f"ldr x{j},[sp,#{8*arg}]")
                    put(at+16,f"bl .Lfn{target}" if target else f"bl {name}")
                    for j in range(imm):put(at+20+4*j,f"str x{j},[sp,#{8*(defined+j)}]")
                    defined+=imm;continue
                if op==1:
                    put(at,f"movz x11,#{imm&65535}")
                    for k in range(1,4):put(at+4*k,f"movk x11,#{(imm>>(16*k))&65535},lsl #{16*k}")
                else:
                    put(at,f"ldr x9,[sp,#{8*x}]");put(at+4,f"ldr x10,[sp,#{8*y}]")
                    if op in (2,3,4):put(at+8,("add","sub","mul")[op-2]+" x11,x9,x10")
                    else:put(at+8,"cmp x9,x10");put(at+12,"cset x11,"+("eq","ne","lo")[op-5])
                put(at+16,f"str x11,[sp,#{8*defined}]");defined+=1
            at=base+128
            if term==1:
                if returns:put(at,f"ldr x0,[sp,#{8*cond}]")
                if returns==2:put(at+4,f"ldr x1,[sp,#{8*t0}]")
                put(at+8,"ldr x30,[sp,#64]");put(at+12,"add sp,sp,#80");put(at+16,"ret")
            elif term==2:transfer(at,rest[:a0],t0)
            else:
                put(at,f"ldr x9,[sp,#{8*cond}]");put(at+4,f"cbz x9,.Lfalse{b}");labels[at+64]=f".Lfalse{b}";transfer(at+8,rest[:a0],t0);transfer(at+64,rest[4:4+a1],t1)
    lines=[".text",f".global {name}",f".type {name},%function"]
    for i,m in enumerate(instructions):
        if i*4 in labels:lines.append(labels[i*4]+":")
        lines.append("    "+m)
    return "\n".join(lines+[f".size {name},.-{name}",'.section .note.GNU-stack,"",%progbits'])+"\n"
