hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Input contract: one prior-admitted primitive v1 or v2 source.
# Output: a v2 proposal. The caller separately checks admission and exact Core.
fn compact(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  len:usize = buffer.len(s)
  cap:usize = buffer.len(o)
  fits:bool = compare.ge(cap,len)
  zero:usize = const 0
  branch fits next(s,o,zero,len,zero,zero,zero) refuse()
block next(input:readbuf,out:mutbuf,i:usize,n:usize,k:usize,a:usize,b:usize)
  done:bool = compare.ge(i,n)
  branch done finish(k) line(input,out,i,n,k,a,b)
block line(ls:readbuf,lo:mutbuf,li:usize,ln:usize,lk:usize,la:usize,lb:usize)
  lf:u8 = const 10
  hash:u8 = const 35
  equals:u8 = const 61
  one:usize = const 1
  eol:usize = call find(ls,li,ln,lf)
  withLf:usize = int.add.wrap(eol,one)
  final:bool = compare.eq(eol,ln)
  stop:usize = select(final,ln,withLf)
  p:usize = call skip(ls,li)
  bound:usize = call find(ls,p,eol,hash)
  eq:usize = call find(ls,p,bound,equals)
  instruction:bool = compare.lt(eq,bound)
  branch instruction rhs(ls,lo,li,ln,lk,la,lb,eq,bound,stop) other(ls,lo,li,ln,lk,la,lb,p,bound,stop)
block rhs(rs:readbuf,ro:mutbuf,ri:usize,rn:usize,rk:usize,ra:usize,rb:usize,re:usize,rz:usize,rt:usize)
  after:usize = call shorten_op(rs,ro,ri,rk,re,rz,rt)
  jump next(rs,ro,rt,rn,after,ra,rb)
block other(ds:readbuf,do:mutbuf,di:usize,dn:usize,dk:usize,da:usize,db:usize,dp:usize,dz:usize,dt:usize)
  available:usize = int.sub.wrap(dz,dp)
  word:usize = const 8
  enough:bool = compare.ge(available,word)
  branch enough tag(ds,do,di,dn,dk,da,db,dp,dz,dt) keep(ds,do,di,dn,dk,da,db,dt)
block tag(ts:readbuf,to:mutbuf,ti:usize,tn:usize,tk:usize,ta:usize,tb:usize,tp:usize,tz:usize,tt:usize)
  code:u64 = buffer.load.u64.le(ts,tp)
  two:u64 = const 65535
  firstPair:u64 = bit.and(code,two)
  fnTag:u64 = const 28262
  function:bool = compare.eq(firstPair,fnTag)
  branch function remember(ts,to,ti,tn,tk,tp,tz,tt) leader(ts,to,ti,tn,tk,ta,tb,tp,tz,tt,code)
block remember(fs:readbuf,fo:mutbuf,fi:usize,fnLen:usize,fk:usize,fp:usize,fz:usize,ft:usize)
  # The fourth parenthesized group of a function header is entry(name).
  left:u8 = const 40
  first:usize = call past(fs,fp,fz,left)
  second:usize = call past(fs,first,fz,left)
  third:usize = call past(fs,second,fz,left)
  entryStart:usize = call past(fs,third,fz,left)
  right:u8 = const 41
  entryEnd:usize = call find(fs,entryStart,fz,right)
  jump keep(fs,fo,fi,fnLen,fk,entryStart,entryEnd,ft)
block leader(hs:readbuf,ho:mutbuf,hi:usize,hn:usize,hk:usize,ha:usize,hb:usize,hp:usize,hz:usize,ht:usize,hw:u64)
  header:u64 = const 3345456959416527208
  known:bool = compare.eq(hw,header)
  nine:usize = const 9
  digit:usize = int.add.wrap(hp,nine)
  present:bool = compare.lt(digit,hz)
  marker:bool = bool.and(known,present)
  branch marker change(hs,ho,hi,hn,hk,ha,hb,digit,ht) maybe(hs,ho,hi,hn,hk,ha,hb,hp,hz,ht,hw)
block change(cs:readbuf,co:mutbuf,ci:usize,cn:usize,ck:usize,ca:usize,cb:usize,cd:usize,ct:usize)
  v2:u8 = const 50
  reached:usize = call replace(cs,co,ck,ci,cd,v2)
  step:usize = const 1
  tail:usize = int.add.wrap(cd,step)
  jump keep(cs,co,tail,cn,reached,ca,cb,ct)
block maybe(ms:readbuf,mo:mutbuf,mi:usize,mn:usize,mk:usize,ma:usize,mb:usize,mp:usize,mz:usize,mt:usize,mw:u64)
  low:u64 = const 1099511627775
  five:u64 = bit.and(mw,low)
  blockTag:u64 = const 461229747298
  isBlock:bool = compare.eq(five,blockTag)
  branch isBlock compactBlock(ms,mo,mi,mn,mk,ma,mb,mp,mz,mt) keep(ms,mo,mi,mn,mk,ma,mb,mt)
block compactBlock(bs:readbuf,bo:mutbuf,bi:usize,bn:usize,bk:usize,ba:usize,bb:usize,bp:usize,bz:usize,bt:usize)
  newSize:usize = call shorten_block(bs,bo,bi,bk,ba,bb,bp,bz,bt)
  jump next(bs,bo,bt,bn,newSize,ba,bb)
block keep(ks:readbuf,ko:mutbuf,ki:usize,kn:usize,kk:usize,ka:usize,kb:usize,kt:usize)
  endPos:usize = call append(ks,ko,kk,ki,kt)
  jump next(ks,ko,kt,kn,endPos,ka,kb)
block finish(size:usize)
  answer:u32 = int.cast(size) {"mode":"wrap"}
  ret(answer)
block refuse()
  failure:u32 = const 4294967295
  ret(failure)
end

fn append(s:readbuf,o:mutbuf,k:usize,lo:usize,hi:usize) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  size:usize = int.sub.wrap(hi,lo)
  _ = buffer.copy_range(o,s,k,lo,size)
  end:usize = int.add.wrap(k,size)
  ret(end)
end

fn replace(s:readbuf,o:mutbuf,k:usize,lo:usize,hi:usize,ch:u8) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  position:usize = call append(s,o,k,lo,hi)
  _ = buffer.store(o,position,ch)
  one:usize = const 1
  end:usize = int.add.wrap(position,one)
  ret(end)
end

fn past(s:readbuf,i:usize,z:usize,ch:u8) -> (usize) effects(read,trap) entry(start)
block start(*)
  p:usize = call find(s,i,z,ch)
  one:usize = const 1
  next:usize = int.add.wrap(p,one)
  hit:bool = compare.lt(p,z)
  result:usize = select(hit,next,z)
  ret(result)
end

fn shorten_block(s:readbuf,o:mutbuf,i:usize,k:usize,a:usize,b:usize,p:usize,z:usize,t:usize) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  five:usize = const 5
  after:usize = int.add.wrap(p,five)
  name:usize = call skip(s,after)
  left:u8 = const 40
  open:usize = call find(s,name,z,left)
  matched:bool = call same(s,a,b,name,open)
  found:bool = compare.lt(open,z)
  entryMatch:bool = bool.and(matched,found)
  branch entryMatch inspect(s,o,i,k,open,z,t) keep(s,o,k,i,t)
block inspect(ds:readbuf,do:mutbuf,di:usize,dk:usize,dp:usize,dz:usize,dt:usize)
  one:usize = const 1
  content:usize = int.add.wrap(dp,one)
  first:usize = call skip(ds,content)
  right:u8 = const 41
  close:usize = call find(ds,first,dz,right)
  exists:bool = compare.lt(close,dz)
  nonempty:bool = compare.lt(first,close)
  star:u8 = const 42
  abbreviated:bool = call at(ds,first,star)
  explicit:bool = bool.not(abbreviated)
  full:bool = bool.and(exists,nonempty)
  ok:bool = bool.and(explicit,full)
  branch ok change(ds,do,di,dk,content,close,dt,star) keep(ds,do,dk,di,dt)
block change(cs:readbuf,co:mutbuf,ci:usize,ck:usize,cp:usize,ce:usize,ct:usize,ch:u8)
  next:usize = call replace(cs,co,ck,ci,cp,ch)
  jump keep(cs,co,next,ce,ct)
block keep(ks:readbuf,ko:mutbuf,kk:usize,ki:usize,kt:usize)
  size:usize = call append(ks,ko,kk,ki,kt)
  ret(size)
end

fn shorten_op(s:readbuf,o:mutbuf,i:usize,k:usize,eq:usize,z:usize,t:usize) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  one:usize = const 1
  rhs:usize = int.add.wrap(eq,one)
  p:usize = call skip(s,rhs)
  left:usize = int.sub.wrap(z,p)
  minimum:usize = const 19
  fits:bool = compare.ge(left,minimum)
  branch fits inspect(s,o,i,k,p,z,t) keep(s,o,k,i,t)
block inspect(ds:readbuf,do:mutbuf,di:usize,dk:usize,dp:usize,dz:usize,dt:usize)
  word:u64 = buffer.load.u64.le(ds,dp)
  low7:u64 = const 72057594037927935
  low5:u64 = const 1099511627775
  constTag:u64 = const 11584954663071587
  callTag:u64 = const 173617733987
  first:u64 = bit.and(word,low7)
  second:u64 = bit.and(word,low5)
  literal:bool = compare.eq(first,constTag)
  callee:bool = compare.eq(second,callTag)
  known:bool = bool.or(literal,callee)
  branch known attrs(ds,do,di,dk,dp,dz,dt,literal) keep(ds,do,dk,di,dt)
block attrs(asrc:readbuf,ao:mutbuf,ai:usize,ak:usize,ap:usize,az:usize,at:usize,isConst:bool)
  close:u8 = const 41
  endArgs:usize = call past(asrc,ap,az,close)
  object:usize = call skip(asrc,endArgs)
  remain:usize = int.sub.wrap(az,object)
  constMin:usize = const 11
  callMin:usize = const 16
  min:usize = select(isConst,constMin,callMin)
  enough:bool = compare.ge(remain,min)
  branch enough match(asrc,ao,ai,ak,ap,az,at,isConst,endArgs,object) keep(asrc,ao,ak,ai,at)
block match(ms:readbuf,mo:mutbuf,mi:usize,mk:usize,mp:usize,mz:usize,mt:usize,kind:bool,me:usize,mj:usize)
  key:u64 = buffer.load.u64.le(ms,mj)
  eight:usize = const 8
  index:usize = int.add.wrap(mj,eight)
  branch kind number(ms,mo,mi,mk,mp,mz,mt,key,index) function(ms,mo,mi,mk,mp,mz,mt,key,index,me)
block number(ns:readbuf,no:mutbuf,ni:usize,nk:usize,np:usize,nz:usize,nt:usize,nw:u64,nj:usize)
  # Require the exact compact JSON key and a single unspaced atom.
  valueTag:u64 = const 2478516278289375867
  valueName:bool = compare.eq(nw,valueTag)
  colon:u8 = const 58
  delimiter:bool = call at(ns,nj,colon)
  begin:usize = const 1
  value:usize = int.add.wrap(nj,begin)
  endValue:usize = call atom(ns,value,nz)
  active:bool = compare.gt(endValue,value)
  brace:u8 = const 125
  terminated:bool = call at(ns,endValue,brace)
  field:bool = bool.and(valueName,delimiter)
  complete:bool = bool.and(active,terminated)
  validConst:bool = bool.and(field,complete)
  branch validConst emitNumber(ns,no,ni,nk,np,value,endValue,nt) keep(ns,no,nk,ni,nt)
block emitNumber(cs:readbuf,co:mutbuf,ci:usize,ck:usize,cp:usize,ca:usize,cb:usize,ct:usize)
  five:usize = const 5
  stop:usize = int.add.wrap(cp,five)
  space:u8 = const 32
  before:usize = call replace(cs,co,ck,ci,stop,space)
  after:usize = call append(cs,co,before,ca,cb)
  skipBrace:usize = const 1
  suffix:usize = int.add.wrap(cb,skipBrace)
  jump keep(cs,co,after,suffix,ct)
block function(fs:readbuf,fo:mutbuf,fi:usize,fk:usize,fp:usize,fz:usize,ft:usize,fw:u64,fj:usize,fe:usize)
  # Recognize {"function":"<identifier>"}. Retain the entire argument spelling.
  prefix:u64 = const 7598807797348049531
  tail:u64 = const 147004223087
  mask:u64 = const 1099511627775
  tailBytes:u64 = buffer.load.u64.le(fs,fj)
  last:u64 = bit.and(tailBytes,mask)
  prefixOk:bool = compare.eq(fw,prefix)
  suffixOk:bool = compare.eq(last,tail)
  property:bool = bool.and(prefixOk,suffixOk)
  part:usize = const 5
  startName:usize = int.add.wrap(fj,part)
  endName:usize = call identifier(fs,startName)
  quote:u8 = const 34
  quoted:bool = call at(fs,endName,quote)
  next:usize = const 1
  endQuote:usize = int.add.wrap(endName,next)
  closeBrace:u8 = const 125
  closed:bool = call at(fs,endQuote,closeBrace)
  lastByte:usize = int.add.wrap(endQuote,next)
  within:bool = compare.le(lastByte,fz)
  nonempty:bool = compare.gt(endName,startName)
  pair:bool = bool.and(quoted,closed)
  exact:bool = bool.and(within,nonempty)
  shape:bool = bool.and(pair,exact)
  good:bool = bool.and(shape,property)
  branch good emitCall(fs,fo,fi,fk,fp,startName,endName,fe,lastByte,ft) keep(fs,fo,fk,fi,ft)
block emitCall(xs:readbuf,xo:mutbuf,xi:usize,xk:usize,xp:usize,xa:usize,xb:usize,xe:usize,xz:usize,xt:usize)
  four:usize = const 4
  paren:usize = int.add.wrap(xp,four)
  sp:u8 = const 32
  pos:usize = call replace(xs,xo,xk,xi,paren,sp)
  nameEnd:usize = call append(xs,xo,pos,xa,xb)
  nextPos:usize = call append(xs,xo,nameEnd,paren,xe)
  jump keep(xs,xo,nextPos,xz,xt)
block keep(ks:readbuf,ko:mutbuf,kk:usize,ki:usize,kt:usize)
  size:usize = call append(ks,ko,kk,ki,kt)
  ret(size)
end

fn atom(s:readbuf,i:usize,z:usize) -> (usize) effects(read,trap) entry(start)
block start(*)
  jump next(s,i,z)
block next(source:readbuf,at:usize,stop:usize)
  more:bool = compare.lt(at,stop)
  branch more inspect(source,at,stop) done(at)
block inspect(input:readbuf,p:usize,n:usize)
  byte:u8 = buffer.load(input,p)
  sp:u8 = const 32
  brace:u8 = const 125
  quote:u8 = const 34
  above:bool = compare.gt(byte,sp)
  value:bool = compare.ne(byte,brace)
  unquoted:bool = compare.ne(byte,quote)
  literal:bool = bool.and(above,value)
  proceed:bool = bool.and(literal,unquoted)
  one:usize = const 1
  after:usize = int.add.wrap(p,one)
  branch proceed next(input,after,n) done(p)
block done(end:usize)
  ret(end)
end
