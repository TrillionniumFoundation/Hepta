"""Deterministic textual authoring recipe for static HIA assembly. No compile/run."""
from pathlib import Path
out=Path(__file__).with_name('author_short_circuit_polarity.hepta')
MAG=int.from_bytes(b'HIABRP01','little');RES=int.from_bytes(b'HIAREO02','little');RESP=int.from_bytes(b'HIABRO01','little')
lines=['hia-asm.v1 hepta.hia.program.v9 author_short_circuit_polarity']
serial=0
def v():
 global serial
 s='v'+str(serial);serial+=1;return s
def block(label,types):
 vs=[v() for _ in types];lines.append('block '+label+'('+','.join(a+':'+t for a,t in zip(vs,types))+')');return vs
def op(t,kind,*args,attrs=''):
 x=v();lines.append('  '+x+':'+t+' = '+kind+'('+','.join(args)+')'+(' '+attrs if attrs else ''));return x
def c(n,t='u64'):return op(t,'const',attrs='{"value":'+str(n)+'}')
def cmp(kind,a,b):return op('bool','compare.'+kind,a,b)
def combine(kind,rows):
 x=rows[0]
 for y in rows[1:]:x=op('bool','bool.'+kind,x,y)
 return x
def cond(test,yes,ya,no,na):lines.append('  branch '+test+' '+yes+'('+','.join(ya)+') '+no+'('+','.join(na)+')')
def ret(x):lines.append('  ret('+x+')')
def length(x):return op('u64','int.cast',op('usize','buffer.len',x),attrs='{"mode":"wrap"}')
def get(s,i):return op('u64','buffer.load.u64.le',s,c(i,'usize'))
def put(o,i,value):lines.append('  _ = buffer.store.u64.le('+','.join((o,c(i,'usize'),value))+')')
lines.append('fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)')
s,o,w=block('b0',('readbuf','mutbuf','mutbuf'))
sl,ol,wl=length(s),length(o),length(w)
bad=combine('or',[cmp('ne',sl,c(160)),cmp('gt',ol,c(256)),cmp('gt',wl,c(256))])
cond(bad,'b1',[],'b2',[s,o,ol])
block('b1',());ret(c(4294967295,'u32'))
s,o,ol=block('b2',('readbuf','mutbuf','u64'))
magic,ver,source,condition,ctype,nxt,blocks,calc,done,tail,node,total,rm,rv,action,rnode,rtotal,value,typ,count=[get(s,i*8) for i in range(20)]
one=c(1);two=c(2);zero=c(0)
bad=combine('or',[
 cmp('ne',magic,c(MAG)),cmp('ne',ver,one),
 cmp('lt',blocks,c(3)),cmp('gt',blocks,c(256)),
 cmp('lt',source,one),cmp('ge',source,calc),
 cmp('lt',calc,one),cmp('ne',done,blocks),cmp('ne',op('u64','int.add.wrap',calc,one),done),
 cmp('lt',nxt,two),cmp('gt',nxt,c(2049)),cmp('lt',condition,one),cmp('ge',condition,nxt),cmp('ne',ctype,c(5)),
 cmp('lt',node,one),cmp('gt',node,c(128)),cmp('lt',total,one),cmp('gt',total,c(24576)),
 cmp('ne',rm,c(RES)),cmp('ne',rv,two),cmp('ne',action,c(4)),cmp('ne',rnode,node),cmp('ne',rtotal,total),cmp('ne',value,zero),
 combine('and',[cmp('ne',typ,c(6)),cmp('ne',typ,c(7))]),
 cmp('lt',count,two),cmp('gt',count,c(16)),cmp('lt',tail,one),cmp('ge',tail,count)])
cond(bad,'b1',[],'b3',[o,ol,node,total,tail,condition,calc,done,typ])
o,ol,node,total,tail,condition,calc,done,typ=block('b3',('mutbuf','u64','u64','u64','u64','u64','u64','u64','u64'))
cond(cmp('lt',ol,c(64)),'b4',[],'b5',[o,node,total,tail,condition,calc,done,typ])
block('b4',());ret(c(4294967294,'u32'))
o,node,total,tail,condition,calc,done,typ=block('b5',('mutbuf','u64','u64','u64','u64','u64','u64','u64'))
isand=cmp('eq',typ,c(6));yes=op('u64','select',isand,calc,done);no=op('u64','select',isand,done,calc)
for i,value in enumerate((c(RESP),c(1),node,total,tail,condition,yes,no)):put(o,i*8,value)
ret(c(64,'u32'))
lines.append('end')
out.write_text('\n'.join(lines)+'\n',encoding='ascii')
