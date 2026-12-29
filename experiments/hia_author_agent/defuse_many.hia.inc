hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Search for a binding in each module of a value-index bundle.
# The output is the single-source table with a leading doc field.
fn seek(source:readbuf,output:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(begin)
block begin(*)
  preflight:u64 = call f22(source)
  none:u64 = const 0
  valid:bool = compare.eq(preflight,none)
  branch valid initialize(source,output,work) fail()
block initialize(is:readbuf,io:mutbuf,iw:mutbuf)
  five:usize = const 5
  space:u8 = const 32
  lf:u8 = const 10
  unit:usize = const 1
  spaceAt:usize = call scan_name(is,five,space)
  name:usize = int.add.wrap(spaceAt,unit)
  line:usize = call scan_name(is,name,lf)
  beginText:usize = int.add.wrap(line,unit)
  size:usize = buffer.len(is)
  zero:usize = const 0
  found:bool = compare.gt(line,zero)
  headerEnd:usize = call header(io)
  four:usize = const 4
  _ = buffer.move_within(io,four,zero,headerEnd)
  d:usize = const 0
  o:usize = const 1
  c:usize = const 2
  tab:usize = const 3
  letterD:u8 = const 100
  letterO:u8 = const 111
  letterC:u8 = const 99
  sep:u8 = const 9
  _ = buffer.store(io,d,letterD)
  _ = buffer.store(io,o,letterO)
  _ = buffer.store(io,c,letterC)
  _ = buffer.store(io,tab,sep)
  pos:usize = int.add.wrap(headerEnd,four)
  branch found next(is,io,iw,beginText,size,zero,pos) fail()
block next(s:readbuf,out:mutbuf,w:mutbuf,i:usize,n:usize,doc:usize,p:usize)
  width:usize = const 9
  need:usize = int.add.wrap(i,width)
  room:bool = compare.lt(need,n)
  maximum:usize = const 256
  fits:bool = compare.lt(doc,maximum)
  ok:bool = bool.and(room,fits)
  branch ok read(s,out,w,i,n,doc,p) fail()
block read(rs:readbuf,ro:mutbuf,rw:mutbuf,ri:usize,rn:usize,rd:usize,rp:usize)
  bytes:usize = call extent(rs,ri)
  eight:usize = const 8
  start:usize = int.add.wrap(ri,eight)
  stop:usize = int.add.wrap(start,bytes)
  present:bool = compare.gt(stop,start)
  bounded:bool = compare.lt(stop,rn)
  legal:bool = bool.and(present,bounded)
  branch legal delimiter(rs,ro,rw,start,stop,rn,rd,rp) fail()
block delimiter(ds:readbuf,doo:mutbuf,dw:mutbuf,da:usize,db:usize,dn:usize,dd:usize,dp:usize)
  newline:u8 = const 10
  ch:u8 = buffer.load(ds,db)
  correct:bool = compare.eq(ch,newline)
  branch correct parse(ds,doo,dw,da,db,dn,dd,dp) fail()
block parse(ps:readbuf,po:mutbuf,pw:mutbuf,pa:usize,pb:usize,pn:usize,pd:usize,pp:usize)
  low:usize = const 65536
  high:usize = const 65544
  fieldDoc:usize = const 65552
  fieldPos:usize = const 65560
  a64:u64 = int.cast(pa) {"mode":"wrap"}
  b64:u64 = int.cast(pb) {"mode":"wrap"}
  d64:u64 = int.cast(pd) {"mode":"wrap"}
  p64:u64 = int.cast(pp) {"mode":"wrap"}
  _ = buffer.store.u64.le(pw,low,a64)
  _ = buffer.store.u64.le(pw,high,b64)
  _ = buffer.store.u64.le(pw,fieldDoc,d64)
  _ = buffer.store.u64.le(pw,fieldPos,p64)
  status:u32 = call usages(ps,po,pw)
  cursor:usize = int.cast(status) {"mode":"wrap"}
  capacity:usize = buffer.len(po)
  accepted:bool = compare.le(cursor,capacity)
  branch accepted advance(ps,po,pw,pb,pn,pd,cursor) fail()
block advance(vs:readbuf,vo:mutbuf,vw:mutbuf,vb:usize,vn:usize,vd:usize,ve:usize)
  one:usize = const 1
  after:usize = int.add.wrap(vb,one)
  count:usize = int.add.wrap(vd,one)
  final:bool = compare.eq(after,vn)
  branch final finish(ve) next(vs,vo,vw,after,vn,count,ve)
block finish(total:usize)
  result:u32 = int.cast(total) {"mode":"wrap"}
  ret(result)
block fail()
  error:u32 = const 4294967295
  ret(error)
end

fn page_start(w:mutbuf) -> (usize) effects(read,trap) entry(begin)
block begin(*)
  pos:usize = const 65560
  cursor:usize = call at(w,pos)
  ret(cursor)
end
