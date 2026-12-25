"""Mechanical fixed HIACTP01 skeleton frame/record relay. No hosted AST selection."""
import struct
MAGIC=int.from_bytes(b'HIACTP01','little');CAP=1048576
def require(ok,msg):
    if not ok:raise ValueError('original native module skeleton: '+msg)
def frame(slot,header,stmt=b'',lex_base=0,lex=b'',source=b''):
    require(type(slot) is int and 0<=slot<=126 and all(type(x) is bytes for x in (header,stmt,lex,source)) and len(header)==48448,'exact header/slot')
    require(type(lex_base) is int and lex_base>=0 and len(lex)%32==0 and len(lex)//32<=2304,'fixed lexical window')
    if slot==0:require(not stmt and lex_base==0 and not lex and not source,'module role extent')
    else:require(192<=len(stmt)<=65600 and lex_base>=0 and 1<=len(lex)//32<=2304 and len(source)==109674,'function role extent')
    p=struct.pack('<16Q',MAGIC,1,int(slot!=0),slot,len(header),len(stmt),lex_base,len(lex)//32,len(lex),len(source),*([0]*6))+header+stmt+lex+source
    require(len(p)<=CAP,'fixed packet cap');return p
def decode(raw,role,slot):
    require(type(raw) is bytes and 64<=len(raw)<=CAP,'raw output extent')
    magic,ver,r,k,count,n,splices,z=struct.unpack_from('<8Q',raw)
    require((magic,ver,r,k,z)==(MAGIC,1,role,slot,0) and n==len(raw)-64 and 0<count<=n//24,'actual header')
    rows=[];p=64;ns=0;depth=0
    for j in range(count):
        require(p+24<=len(raw),'actual token header');tag,a,b=struct.unpack_from('<3Q',raw,p)
        if tag in (1,2):
            require(a==b==0,'marker payload');depth+=1 if tag==1 else -1
            require(0<=depth<=512 and (depth!=0 or j==count-1),'marker depth')
        elif tag==3:require(a<=4096 and b==0,'literal text')
        elif tag==4:require(a in (0,1) and (a==0 or b!=0),'literal integer')
        elif tag==5:require(a==0 and b in (0,1),'literal boolean')
        elif tag==6:
            require(role==1 and a==slot and 1<=b<=512,'function root splice');ns+=1
        elif tag==7:
            require(role==0 and 1<=a<=126 and b==0,'module function splice');ns+=1
        else:raise ValueError('original native module skeleton: unknown actual record tag')
        extent=24+(a if tag==3 else 0);require(p+extent<=len(raw),'actual literal extent');rows.append((tag,a,b,raw[p:p+extent]));p+=extent
    require(p==len(raw) and ns==splices and depth==0,'actual tail/splice inventory')
    return tuple(rows)
def validate_refs(module_rows,functions,roots):
    """Validate only actual native splice address sets/geometry before serializer."""
    require(set(functions)==set(range(1,127)),'exact function artifacts')
    seenf=set();seenr=set()
    for tag,slot,b,literal in module_rows:
        if tag!=7:continue
        require(slot not in seenf and slot in functions,'unique actual function splice');seenf.add(slot)
        for k,a,r,_ in functions[slot]:
            if k!=6:continue
            require((a,r) in roots and (a,r) not in seenr,'unique actual native root splice');seenr.add((a,r))
    require(seenf==set(functions) and seenr==set(roots),'complete actual native splice sets')
def relay(module_rows,functions,roots):
    """Stream exact native literals and native span slices in actual native order."""
    for tag,slot,b,literal in module_rows:
        if tag!=7:yield literal;continue
        for k,a,r,leaf in functions[slot]:
            if k!=6:yield leaf;continue
            tokens,lo,hi=roots[a,r]
            yield from tokens[lo:hi]
