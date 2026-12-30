"""Fixed arithmetic and buffered examples. No executing downstream products."""
from extension import need,digest,q,u,GUARD,MASK

VECTORS={
 17: [(17,4),(0xffffffff,2)],
 18: [(0,1,2),(255,254,9)],
 24: [(49,51,52,53,54,55),(0,1,2,255,256,257)],
 27: [(0,),(12,)],28: [(8,5),(2,1)],29: [(3,12),(40,90)],
 31: [(8,255,10,77),(123,255,2,120)],32: [(5,17),(0xffffffff,65537)],33: [(4,3),(127,123)],
 34: [(),()],35: [(0,1),(2,3)],36:[(1,2),(0xffffffff,8)],
 37: [(4,4,6,7,8,6),(2,0,1,4,5,9)],38:[(13,9,5),(13,9,2)],39:[(3,5),(0xffffffff,17)],
 41: [(12,7),(70,4)],42:[(3,),(7,)],43:[(5,),(6,)],45:[(),()],46:[(8,7),(32,0)],
 47:[(1,),(12,)],48:[(),()],49:[(0,12),(3,4)],50:[(3,4),(10,5)],51:[(1,4),(0,13)]
}
for k in (21,44,52):
    VECTORS[k]=[(0x62,13),(0x11,0xfffffeff)]
for k in (23,30):
    VECTORS[k]=[(),()]


def call(t,name,index,args):
    # HBE1 limits borrowing to 65535 bytes. Here each view is at most 32 bytes.
    vectors=[q(10)+b'\nAB\x81Z0987\n',q(12)+b'\xf0\x81\x83\x82\nZ\x01\x02']
    kinds=t.abi[name][:-1]
    views=sum(kind in ('readbuf','mutbuf') for kind in kinds)
    raw=vectors[index%2]
    initial=bytes(range(32))
    buffers=[raw,initial][:views]
    expected,after,ticks=t.reference(name,[*buffers,*args],3_000_000)
    need(views<=2 and len(args)+views*2<=6,'SysV register limit')
    # Save the mapped output on the stack. Copy each complete, guarded view
    # into a disjoint portion of that region before the call.
    wire=b''.join(GUARD+b for b in buffers)+GUARD
    ref=b''.join(GUARD+b for b in after)+GUARD
    hx=bytes.fromhex
    code=hx('52 48 89 fe 48 89 d7 b9')+u(len(wire))+hx('f3 a4')
    if views:
        code+=hx('48 8d 7a 10 be')+u(len(raw))
    if views==2:
        code+=hx('48 8d 52')+bytes([32+len(raw)])+hx('b9')+u(len(initial))
    registers=['48 bf','48 be','48 ba','48 b9','49 b8','49 b9']
    for reg,value in zip(registers[views*2:],args):
        code+=hx(reg)+q(value)
    end=hx('5a 48 89 82')+u(len(wire))+hx('b8')+u(len(wire)+8)+hx('c3')
    code+=hx('e8')+u(len(end)+t.symbols[name])+end
    row=t.compare(code,wire,ref+q(expected),f'{name}-{index}',name,ticks,3_000_000,False)
    row.update(args=list(args),view_lengths=list(map(len,buffers)),result=expected,
               changed=[sum(a!=b for a,b in zip(x,y,strict=True)) for x,y in zip(buffers,after,strict=True)])


def run(t):
    if t.kind=='relocatable':
        for symbol in t.symbols:
            if t.idx==59:
                cases=([(9,4),(0,7),(1<<24,3)] if symbol=='hia_alloc_size' else
                       [(64,64^MASK),(64,17),(32,32^MASK)])
            else:
                cases=VECTORS[t.idx]
            for j,args in enumerate(cases):
                call(t,symbol,j,args)
    else:
        import channels
        channels.run(t)
