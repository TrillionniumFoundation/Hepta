"""Proposed mode1 neutral framing/independent fixed receipt decode, not a selector."""
import struct
MAGIC=int.from_bytes(b'HIAEXI01','little');PARSER=int.from_bytes(b'HIAEXP02','little');FAIL=0xfffffffd
CAP=1048576;OUT=192;SOURCE_BYTES=109674;TOKEN_COUNT=32495
def require(ok,msg):
 if not ok:raise ValueError('native expression mode1 wire: '+msg)
def frame(slot,statement,ordinal,request,result,source):
 require(type(slot)is int and 1<=slot<=126 and type(statement)is int and 1<=statement<=512 and type(ordinal)is int and 1<=ordinal<=128,'strict actual coordinate')
 require(all(type(x)is bytes for x in (request,result,source)) and len(source)==SOURCE_BYTES and len(request)>=64 and len(result)>=64,'immutable input extent')
 m,t,b,size,*z=struct.unpack_from('<8Q',request);require(m==PARSER and 1<=t<=128 and 1<=b and b+t<=TOKEN_COUNT and size==len(source) and len(request)==64+32*t and not any(z),'actual parser request geometry')
 n=struct.unpack_from('<Q',result,8)[0];require(1<=ordinal<=n<=128 and len(result)==64+256*n,'actual parser result extent')
 start=struct.unpack_from('<Q',request,72)[0]&0xffffffff;end=struct.unpack_from('<Q',request,64+32*(t-1)+8)[0]>>32
 require(0<=start<end<=size,'actual contiguous source extent')
 out=struct.pack('<16Q',MAGIC,1,1,slot,statement,ordinal,len(request),len(result),start,end-start,*([0]*6))+request+result+source[start:end]
 require(len(out)<=CAP,'existing native input cap');return out
def decode(raw):
 require(type(raw)is bytes and len(raw)==OUT,'fixed output extent')
 m,v,s,r,i,k,callee,n,*ch=struct.unpack('<24Q',raw)
 require((m,v)==(MAGIC,1) and 1<=s<=126 and 1<=r<=512 and 1<=i<=128 and 1<=k<=6 and 0<=n<=16 and not any(ch[n:]) and all(1<=a<=128 and a!=i for a in ch[:n]) and len(set(ch[:n]))==n,'strict native coordinate/child output geometry')
 require((k in (1,2) and n==0 or k in(3,4) and n==2 or k==5 and 2<=n<=16 or k==6) and (1<=callee<=128 and callee!=i and callee not in ch[:n] if k==6 else callee==0),'strict native route shape')
 return (s,r,i,k,callee,tuple(ch[:n]))
