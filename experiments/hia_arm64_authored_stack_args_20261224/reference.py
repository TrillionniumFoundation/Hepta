"""Independent GNU mnemonic reference for HCFG6404 complete module bytes."""
import struct
def assembly(packet,name):
    _,nf,_,_=struct.unpack_from("<4Q",packet);instructions=["nop"]*(nf*544//4);labels={0:name}
    def put(at,text):
        assert at%4==0 and instructions[at//4]=="nop";instructions[at//4]=text
    for f in range(nf):
        start=f*544;offset=32+f*1056;p,n,rank,result=struct.unpack_from("<4Q",packet,offset)
        if f:labels[start]=f".Lfn{f}"
        labels[start+64]=f".Lbody{f}";put(start,"sub sp,sp,#160");put(start+4,"str x30,[sp,#152]")
        for i in range(min(p,8)):put(start+8+4*i,f"str x{i},[sp,#{16+8*i}]")
        if p==9:put(start+40,"ldr x9,[sp,#160]");put(start+44,"str x9,[sp,#80]")
        put(start+56,f"b .Lbody{f}")
        for i in range(n):
            code,x,y,imm,target,argc,*args=struct.unpack_from("<16Q",packet,offset+32+i*128);at=start+64+i*56
            if code==5:
                for j,arg in enumerate(args[:min(argc,8)]):put(at+4*j,f"ldr x{j},[sp,#{16+8*arg}]")
                if argc==9:
                    put(at+32,f"ldr x9,[sp,#{16+8*args[8]}]");put(at+36,"str x9,[sp,#0]")
                put(at+40,f"bl .Lfn{target}" if target else f"bl {name}");put(at+44,f"str x0,[sp,#{16+8*(p+i)}]")
            elif code==1:
                put(at,f"movz x11,#{imm&65535}")
                for k in range(1,4):put(at+4*k,f"movk x11,#{(imm>>(16*k))&65535},lsl #{16*k}")
                put(at+16,f"str x11,[sp,#{16+8*(p+i)}]")
            else:
                put(at,f"ldr x9,[sp,#{16+8*x}]");put(at+4,f"ldr x10,[sp,#{16+8*y}]")
                put(at+8,("add","sub","mul")[code-2]+" x11,x9,x10")
                put(at+16,f"str x11,[sp,#{16+8*(p+i)}]")
        at=start+512
        put(at,f"ldr x0,[sp,#{16+8*result}]");put(at+4,"ldr x30,[sp,#152]");put(at+8,"add sp,sp,#160");put(at+12,"ret")
    lines=[".text",f".global {name}",f".type {name},%function"]
    for i,m in enumerate(instructions):
        if i*4 in labels:lines.append(labels[i*4]+":")
        lines.append("    "+m)
    return "\n".join(lines+[f".size {name},.-{name}",'.section .note.GNU-stack,"",%progbits'])+"\n"
