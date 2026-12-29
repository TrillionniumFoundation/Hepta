"""Independent GNU mnemonic reference for complete HCFG6405 text."""
import struct
def assembly(packet,name):
    _,nf,nb,_=struct.unpack_from("<4Q",packet);instructions=["nop"]*((nf*64+nb*416)//4);labels={0:name}
    def put(at,text):
        assert at%4==0 and instructions[at//4]=="nop";instructions[at//4]=text
    def transfer(at,args,target):
        for i,x in enumerate(args):put(at+4*i,f"ldr x{9+i},[sp,#{16+8*x}]")
        for i,x in enumerate(args):put(at+36+4*i,f"str x{9+i},[sp,#{16+8*i}]")
        put(at+72,f"b .Lblock{target}")
    for fi in range(nf):
        first,count,p,rank,returns,_=struct.unpack_from("<6Q",packet,32+48*fi);at=fi*64+first*416
        if fi:labels[at]=f".Lfn{fi}"
        put(at,"sub sp,sp,#160");put(at+4,"str x30,[sp,#152]")
        for i in range(min(p,8)):put(at+8+4*i,f"str x{i},[sp,#{16+8*i}]")
        if p==9:put(at+40,"ldr x9,[sp,#160]");put(at+44,"str x9,[sp,#80]")
        put(at+56,f"b .Lblock{first}")
        for b in range(first,first+count):
            base=(fi+1)*64+b*416;labels[base]=f".Lblock{b}"
            p,nop,term,cond,t0,a0,t1,a1,*rest=struct.unpack_from("<90Q",packet,32+48*nf+720*b);defined=p
            for i in range(nop):
                op,x,y,imm,target,argc,*args=rest[18+i*16:34+i*16];at=base+56*i
                if op==8:
                    for j,arg in enumerate(args[:min(argc,8)]):put(at+4*j,f"ldr x{j},[sp,#{16+8*arg}]")
                    if argc==9:put(at+32,f"ldr x9,[sp,#{16+8*args[8]}]");put(at+36,"str x9,[sp,#0]")
                    put(at+40,f"bl .Lfn{target}" if target else f"bl {name}")
                    for j in range(imm):put(at+44+4*j,f"str x{j},[sp,#{16+8*(defined+j)}]")
                    defined+=imm;continue
                if op==1:
                    put(at,f"movz x11,#{imm&65535}")
                    for k in range(1,4):put(at+4*k,f"movk x11,#{(imm>>(16*k))&65535},lsl #{16*k}")
                else:
                    put(at,f"ldr x9,[sp,#{16+8*x}]");put(at+4,f"ldr x10,[sp,#{16+8*y}]")
                    if op in (2,3,4):put(at+8,("add","sub","mul")[op-2]+" x11,x9,x10")
                    else:put(at+8,"cmp x9,x10");put(at+12,"cset x11,"+("eq","ne","lo")[op-5])
                put(at+16,f"str x11,[sp,#{16+8*defined}]");defined+=1
            at=base+224
            if term==1:
                if returns:put(at,f"ldr x0,[sp,#{16+8*cond}]")
                if returns==2:put(at+4,f"ldr x1,[sp,#{16+8*t0}]")
                put(at+8,"ldr x30,[sp,#152]");put(at+12,"add sp,sp,#160");put(at+16,"ret")
            elif term==2:transfer(at,rest[:a0],t0)
            else:
                put(at,f"ldr x9,[sp,#{16+8*cond}]");put(at+4,f"cbz x9,.Lfalse{b}");labels[at+104]=f".Lfalse{b}";transfer(at+8,rest[:a0],t0);transfer(at+104,rest[9:9+a1],t1)
    lines=[".text",f".global {name}",f".type {name},%function"]
    for i,m in enumerate(instructions):
        if i*4 in labels:lines.append(labels[i*4]+":")
        lines.append("    "+m)
    return "\n".join(lines+[f".size {name},.-{name}",'.section .note.GNU-stack,"",%progbits'])+"\n"
