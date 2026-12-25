"""Neutral fixed mode0 framing; no name, type or signature selection."""
import struct
MAGIC=int.from_bytes(b'HIAEXI01','little');HEADER=int.from_bytes(b'HIAMOD01','little');FAIL=0xfffffffd
SRC=128+48448;OCC=SRC+109674;OUTPUT=28288;CAP=1048576
TYPE_NAMES=('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit')
H=lambda b:__import__('hashlib').sha256(b).hexdigest()
PINS=('42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71','66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e','58b1918130c916d6dd5ddb94a00321865e2e61b90702f678820d0004e636876b')
def frame(source,lex,header):
 assert tuple(map(H,(source,lex,header)))==PINS and (len(source),len(lex),len(header))==(109674,1039904,48448)
 out=[]
 for i in range(126):
  row=struct.unpack_from('<48Q',header,64+384*i);n=row[8];assert 0<=n<=16
  for j in (row[1],row[2],*row[16:16+2*n]):
   assert 0<=j<32495;out.append(struct.pack('<Q',j)+lex[64+32*j:96+32*j])
 n=len(out);assert 252<=n<=4284
 return struct.pack('<16Q',MAGIC,1,0,48448,109674,32495,n,40*n,*([0]*8))+header+source+b''.join(out)
def expected_after_native(names,sigs,rows):
 assert len(names)==len(sigs)==len(rows)==126
 out=[struct.pack('<8Q',MAGIC,1,0,126,224,0,0,0)]
 for i,r in enumerate(rows):
  name=r['name'].encode('ascii');param,ret=sigs[r['name']];types=[TYPE_NAMES.index(t)+1 for t in param];assert r['ordinal']==i and names[r['name']]=='f'+str(i) and len(name)<=64 and len(types)<=16
  out.append(struct.pack('<4Q64s16Q',i+1,len(name),len(types),TYPE_NAMES.index(ret)+1,name,*types,*([0]*(16-len(types)))))
 return b''.join(out)
