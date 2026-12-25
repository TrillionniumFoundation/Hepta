"""Mechanical output decoder/relay for fixed HIAEXT02 compiler-author leaf."""
import struct
MAGIC=int.from_bytes(b'HIAEXT02','little');PARSER=int.from_bytes(b'HIAEXP02','little');CAP=1048576
SCHEMA=b'hepta.hia.author-ast-canonical.v1'
def require(ok,msg):
    if not ok:raise ValueError('original native expression span tape: '+msg)
def frame(request,result,source):
    require(all(type(x)is bytes for x in (request,result,source)) and len(request)>=64, 'immutable exact input header extent')
    m,t,base,size,*z=struct.unpack_from('<8Q',request)
    require(m==PARSER and 1<=t<=128 and size==len(source) and len(request)==64+32*t and not any(z),'original parser request extent')
    a=struct.unpack_from('<Q',request,72)[0]&0xffffffff;b=struct.unpack_from('<Q',request,64+32*(t-1)+8)[0]>>32
    require(0<=a<b<=size,'original source slice extent')
    out=struct.pack('<8Q',MAGIC,2,len(request),len(result),a,b-a,0,0)+request+result+source[a:b]
    require(len(out)<=CAP,'existing native cap');return out
def decode(raw,result):
    require(type(raw)is bytes and type(result)is bytes and 64<=len(raw)<=CAP and len(result)>=64,'raw immutable result extent')
    om,n,rt,t,base,src,stride,z=struct.unpack_from('<8Q',result)
    require(om==PARSER and 1<=rt<=n<=128 and stride==256 and z==0 and len(result)==64+256*n,'original parser result geometry')
    m,v,nn,rr,count,size,ss,start=struct.unpack_from('<8Q',raw)
    require((m,v,nn,rr,ss,start)==(MAGIC,2,n,rt,32,64+32*n) and size==len(raw)-start and 1<=count<=65535,'actual span output geometry')
    offsets=[0];depths=[0];tokens=[];p=start;balance=0
    for j in range(count):
        require(p+24<=len(raw),'truncated actual token header');k,a,b=struct.unpack_from('<3Q',raw,p)
        if k in (1,2):
            require(a==b==0,'marker payload');balance+=1 if k==1 else -1
            require(0<=balance<=512 and (balance!=0 or j==count-1),'actual marker depth')
        elif k==3:require(a<=4096 and b==0,'text token extent')
        elif k==4:require(a in (0,1) and (a==0 or b!=0),'int token')
        elif k==5:require(a==0 and b in (0,1),'bool token')
        else:raise ValueError('actual token kind')
        step=24+(a if k==3 else 0);require(p+step<=len(raw),'actual token payload extent')
        tokens.append(raw[p:p+step]);p+=step;offsets.append(p-start);depths.append(balance)
    require(p==len(raw) and balance==0 and len(tokens)>=5,'actual full tape extent')
    require(tokens[0]==struct.pack('<3Q',1,0,0) and tokens[1]==struct.pack('<3Q',3,len(SCHEMA),0)+SCHEMA and tokens[-1]==struct.pack('<3Q',2,0,0),'native schema delimiters')
    spans=[];kinds=(b'Name',b'Constant',b'BinOp',b'Compare',b'BoolOp',b'Call')
    ast_tag=struct.pack('<3Q',3,3,0)+b'ast'
    for i in range(n):
        a,b,lo,hi=struct.unpack_from('<4Q',raw,64+32*i)
        require(2<=lo<hi<=count-1 and a==offsets[lo] and b==offsets[hi] and tokens[lo]==tokens[0] and tokens[hi-1]==tokens[-1],'native span token/byte geometry')
        require(depths[hi]==depths[lo] and all(d>depths[lo] for d in depths[lo+1:hi]),'actual complete AST value marker extent')
        kind=struct.unpack_from('<Q',result,64+256*i)[0]
        require(1<=kind<=6 and hi-lo>=4 and tokens[lo+1]==ast_tag,'actual AST value tag')
        name=kinds[kind-1];require(tokens[lo+2]==struct.pack('<3Q',3,len(name),0)+name,'actual original descriptor node kind tag')
        spans.append((lo,hi))
    require(spans[rt-1]==(2,count-1) and len(set(spans))==n,'actual root/unique spans')
    indegree=[0]*n
    for i in range(n):
        d=struct.unpack_from('<32Q',result,64+256*i);c=d[5];require(c<=17 and not any(d[6+c:]),'original descriptor child extent')
        lo,hi=spans[i];last=lo
        for j in d[6:6+c]:
            require(1<=j<=n and j!=i+1,'original child ordinal');indegree[j-1]+=1
            a,b=spans[j-1];require(lo<a and last<=a and a<b<hi,'native child order/nesting');last=b
    require(all(x==(0 if i==rt-1 else 1)for i,x in enumerate(indegree)),'native span topology')
    return tuple(tokens),tuple(spans)
def relay(decoded,ordinal):
    tokens,spans=decoded
    require(type(ordinal)is int and 1<=ordinal<=len(spans),'actual descriptor ordinal')
    lo,hi=spans[ordinal-1]
    # Wrapper bytes relayed from actual native root tape; no host tag decision.
    return tokens[:2]+tokens[lo:hi]+tokens[-1:]
