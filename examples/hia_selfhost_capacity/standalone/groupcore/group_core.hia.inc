hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# Inputs are publicly checked compact canonical groups, in source order.
# Stream <HIAJv001,group_count,real_count>. Each frame <first,past,imports,bytes> + Core.
# All integers are u64 LE. A zero result publishes no bytes.
fn recompose(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  n:usize = buffer.len(s)
  capacity:usize = buffer.len(o)
  shortest:usize = const 131
  largest:usize = const 8388608
  enough:bool = compare.ge(n,shortest)
  bounded:bool = compare.le(n,largest)
  shortest_output:usize = const 75
  room:bool = compare.ge(capacity,shortest_output)
  within:bool = bool.and(enough,bounded)
  possible:bool = bool.and(within,room)
  branch possible header(s,o,n) fail()
block header(hs:readbuf,ho:mutbuf,limit:usize)
  zero:usize = const 0
  at_count:usize = const 8
  at_total:usize = const 16
  expected:u64 = const 3544386191350647112
  magic:u64 = buffer.load.u64.le(hs,zero)
  valid:bool = compare.eq(magic,expected)
  count:usize = call word(hs,at_count)
  total:usize = call word(hs,at_total)
  max_total:usize = const 1024
  some:bool = compare.gt(count,zero)
  few:bool = compare.le(count,total)
  size:bool = compare.le(total,max_total)
  shape:bool = bool.and(some,few)
  ready:bool = bool.and(shape,size)
  accept:bool = bool.and(ready,valid)
  branch accept begin(hs,ho,limit,count,total,zero) fail()
block begin(bs:readbuf,bo:mutbuf,bn:usize,ng:usize,nf:usize,bz:usize)
  first:usize = const 24
  prefix:usize = const 14
  payload:usize = const 56
  _ = buffer.copy_range(bo,bs,bz,payload,prefix)
  jump loop(bs,bo,bn,ng,nf,first,bz,prefix)
block loop(ls:readbuf,lo:mutbuf,ln:usize,left:usize,lall:usize,pos:usize,next:usize,used:usize)
  stop:usize,past:usize,written:usize = call append_group(ls,lo,pos,next,lall,used)
  step:usize = const 1
  less:usize = int.sub.checked(left,step)
  more:bool = compare.gt(left,step)
  good:bool = compare.gt(stop,pos)
  again:bool = bool.and(more,good)
  branch again loop(ls,lo,ln,less,lall,stop,past,written) last(ls,lo,ln,less,lall,stop,past,written)
block last(ts:readbuf,to:mutbuf,tn:usize,remaining:usize,wanted:usize,actual:usize,have:usize,bytes:usize)
  none:usize = const 0
  end_groups:bool = compare.eq(remaining,none)
  end_input:bool = compare.eq(actual,tn)
  end_functions:bool = compare.eq(have,wanted)
  both:bool = bool.and(end_groups,end_input)
  done:bool = bool.and(both,end_functions)
  branch done finish(ts,to,tn,bytes) fail()
block finish(fs:readbuf,fo:mutbuf,fnbytes:usize,at:usize)
  width:usize = const 59
  suffix:usize = int.sub.checked(fnbytes,width)
  _ = buffer.copy_range(fo,fs,at,suffix,width)
  length:usize = int.add.checked(at,width)
  result:u32 = int.cast(length) {"mode":"wrap"}
  ret(result)
block fail()
  denied:u32 = const 0
  ret(denied)
end
fn word(s:readbuf,i:usize) -> (usize) effects(read,trap) entry(start)
block start(*)
  value:u64 = buffer.load.u64.le(s,i)
  x:usize = int.cast(value) {"mode":"wrap"}
  ret(x)
end
fn append_group(s:readbuf,o:mutbuf,pos:usize,first:usize,all:usize,used:usize) -> (usize,usize,usize) effects(read,write,trap) entry(start)
block start(*)
  n:usize = buffer.len(s)
  rem:usize = int.sub.checked(n,pos)
  header:usize = const 32
  fits:bool = compare.ge(rem,header)
  branch fits read(s,o,pos,first,all,used,rem,header) fail()
block read(rs:readbuf,ro:mutbuf,rp:usize,lo:usize,limit:usize,ru:usize,available:usize,size:usize)
  eight:usize = const 8
  sixteen:usize = const 16
  twentyfour:usize = const 24
  at_hi:usize = int.add.checked(rp,eight)
  at_imports:usize = int.add.checked(rp,sixteen)
  at_size:usize = int.add.checked(rp,twentyfour)
  begin:usize = int.add.checked(rp,size)
  remaining:usize = int.sub.checked(available,size)
  start_index:usize = call word(rs,rp)
  hi:usize = call word(rs,at_hi)
  imported:usize = call word(rs,at_imports)
  length:usize = call word(rs,at_size)
  group_limit:usize = const 256
  least:usize = const 75
  contiguous:bool = compare.eq(start_index,lo)
  nonempty:bool = compare.gt(hi,lo)
  in_range:bool = compare.le(hi,limit)
  small:bool = compare.le(imported,group_limit)
  large_enough:bool = compare.ge(length,least)
  complete:bool = compare.le(length,remaining)
  range1:bool = bool.and(contiguous,nonempty)
  range2:bool = bool.and(in_range,small)
  range3:bool = bool.and(large_enough,complete)
  counts:bool = bool.and(range1,range2)
  valid:bool = bool.and(counts,range3)
  smaller:bool = compare.lt(limit,group_limit)
  ceiling:usize = select(smaller,limit,group_limit)
  branch valid envelope(rs,ro,begin,lo,hi,imported,length,ru,ceiling) fail()
block envelope(es:readbuf,eo:mutbuf,ep:usize,el:usize,eh:usize,ei:usize,en:usize,eu:usize,maxrows:usize)
  required:usize = int.sub.checked(eh,el)
  rows:usize = int.add.checked(required,ei)
  per_group:bool = compare.le(rows,maxrows)
  end:usize = int.add.checked(ep,en)
  left:usize = const 14
  right:usize = const 59
  body:usize = int.add.checked(ep,left)
  bound:usize = int.sub.checked(end,right)
  correct:bool = call matches(es,ep,bound)
  admissible:bool = bool.and(per_group,correct)
  branch admissible parse(es,eo,body,bound,required,rows,eu,el,eh,end) fail()
block parse(ps:readbuf,po:mutbuf,from:usize,until:usize,real:usize,total:usize,pu:usize,pl:usize,ph:usize,pend:usize)
  cut:usize = call section(ps,from,until,real,total)
  ok:bool = compare.gt(cut,from)
  branch ok join(ps,po,from,cut,pu,pl,ph,pend) fail()
block join(js:readbuf,jo:mutbuf,entry_at:usize,stop:usize,written:usize,jl:usize,jh:usize,jend:usize)
  zero:usize = const 0
  another:bool = compare.gt(jl,zero)
  branch another separate(js,jo,entry_at,stop,written,jh,jend) ship(js,jo,entry_at,stop,written,jh,jend)
block separate(ss:readbuf,so:mutbuf,sp:usize,st:usize,su:usize,sh:usize,se:usize)
  comma:u8 = const 44
  _ = buffer.store(so,su,comma)
  one:usize = const 1
  after:usize = int.add.checked(su,one)
  jump ship(ss,so,sp,st,after,sh,se)
block ship(src:readbuf,dst:mutbuf,base:usize,last:usize,here:usize,past:usize,final:usize)
  width:usize = int.sub.checked(last,base)
  offset:usize = int.add.checked(here,width)
  reserve:usize = const 59
  needed:usize = int.add.checked(offset,reserve)
  out_max:usize = buffer.len(dst)
  enough:bool = compare.le(needed,out_max)
  branch enough copy(src,dst,base,here,width,final,past,offset) fail()
block copy(cs:readbuf,co:mutbuf,cp:usize,cu:usize,cn:usize,ce:usize,ch:usize,ct:usize)
  _ = buffer.copy_range(co,cs,cu,cp,cn)
  ret(ce,ch,ct)
block fail()
  none:usize = const 0
  ret(none,none,none)
end
# Check {"functions":[ and ],"module":"selfhost_exec","schema":"hepta.hia.program.v9"}.
fn matches(s:readbuf,p:usize,q:usize) -> (bool) effects(read,trap) entry(start)
block start(*)
  d0:usize = const 0
  at0:usize = int.add.checked(p,d0)
  actual0:u64 = buffer.load.u64.le(s,at0)
  expected0:u64 = const 7598807797348049531
  hit0:bool = compare.eq(actual0,expected0)
  d1:usize = const 6
  at1:usize = int.add.checked(p,d1)
  actual1:u64 = buffer.load.u64.le(s,at1)
  expected1:u64 = const 6573604485270038900
  hit1:bool = compare.eq(actual1,expected1)
  ready1:bool = bool.and(hit0,hit1)
  d2:usize = const 0
  at2:usize = int.add.checked(q,d2)
  actual2:u64 = buffer.load.u64.le(s,at2)
  expected2:u64 = const 7815263158106467421
  hit2:bool = compare.eq(actual2,expected2)
  ready2:bool = bool.and(ready1,hit2)
  d3:usize = const 8
  at3:usize = int.add.checked(q,d3)
  actual3:u64 = buffer.load.u64.le(s,at3)
  expected3:u64 = const 7380385434523279973
  hit3:bool = compare.eq(actual3,expected3)
  ready3:bool = bool.and(ready2,hit3)
  d4:usize = const 16
  at4:usize = int.add.checked(q,d4)
  actual4:u64 = buffer.load.u64.le(s,at4)
  expected4:u64 = const 7311705455686020968
  hit4:bool = compare.eq(actual4,expected4)
  ready4:bool = bool.and(ready3,hit4)
  d5:usize = const 24
  at5:usize = int.add.checked(q,d5)
  actual5:u64 = buffer.load.u64.le(s,at5)
  expected5:u64 = const 7307199741554336355
  hit5:bool = compare.eq(actual5,expected5)
  ready5:bool = bool.and(ready4,hit5)
  d6:usize = const 32
  at6:usize = int.add.checked(q,d6)
  actual6:u64 = buffer.load.u64.le(s,at6)
  expected6:u64 = const 8098994001109213549
  hit6:bool = compare.eq(actual6,expected6)
  ready6:bool = bool.and(ready5,hit6)
  d7:usize = const 40
  at7:usize = int.add.checked(q,d7)
  actual7:u64 = buffer.load.u64.le(s,at7)
  expected7:u64 = const 8083505486523949428
  hit7:bool = compare.eq(actual7,expected7)
  ready7:bool = bool.and(ready6,hit7)
  d8:usize = const 48
  at8:usize = int.add.checked(q,d8)
  actual8:u64 = buffer.load.u64.le(s,at8)
  expected8:u64 = const 8515864210702823282
  hit8:bool = compare.eq(actual8,expected8)
  ready8:bool = bool.and(ready7,hit8)
  d9:usize = const 51
  at9:usize = int.add.checked(q,d9)
  actual9:u64 = buffer.load.u64.le(s,at9)
  expected9:u64 = const 9016832583696998770
  hit9:bool = compare.eq(actual9,expected9)
  ready9:bool = bool.and(ready8,hit9)
  ret(ready9)
end
# Consume all rows and remember the byte just past the last retained object.
fn section(s:readbuf,p:usize,q:usize,real:usize,total:usize) -> (usize) effects(read,trap) entry(start)
block start(*)
  zero:usize = const 0
  jump row(s,p,q,real,total,zero,zero)
block row(rs:readbuf,at:usize,bound:usize,keep:usize,all:usize,i:usize,prev:usize)
  after:usize = call object(rs,at,bound)
  valid:bool = compare.gt(after,at)
  branch valid next(rs,after,bound,keep,all,i,prev) fail()
block next(ns:readbuf,np:usize,nq:usize,nr:usize,nt:usize,index:usize,old:usize)
  one:usize = const 1
  count:usize = int.add.checked(index,one)
  chosen:bool = compare.eq(count,nr)
  cut:usize = select(chosen,np,old)
  more:bool = compare.lt(count,nt)
  branch more separator(ns,np,nq,nr,nt,count,cut) finish(np,nq,cut)
block separator(ss:readbuf,sp:usize,sq:usize,sr:usize,st:usize,si:usize,sc:usize)
  space:bool = compare.lt(sp,sq)
  branch space check(ss,sp,sq,sr,st,si,sc) fail()
block check(cs:readbuf,cp:usize,cq:usize,cr:usize,ct:usize,ci:usize,cc:usize)
  comma:u8 = const 44
  byte:u8 = buffer.load(cs,cp)
  ok:bool = compare.eq(byte,comma)
  stride:usize = const 1
  following:usize = int.add.checked(cp,stride)
  branch ok row(cs,following,cq,cr,ct,ci,cc) fail()
block finish(pos:usize,end:usize,result:usize)
  exact:bool = compare.eq(pos,end)
  branch exact success(result) fail()
block success(value:usize)
  ret(value)
block fail()
  denied:usize = const 0
  ret(denied)
end
# The public checker owns JSON validation. Only object boundaries are needed here.
fn object(s:readbuf,p:usize,q:usize) -> (usize) effects(read,trap) entry(start)
block start(*)
  has:bool = compare.lt(p,q)
  branch has begin(s,p,q) fail()
block begin(bs:readbuf,bp:usize,bq:usize)
  open:u8 = const 123
  byte:u8 = buffer.load(bs,bp)
  valid:bool = compare.eq(byte,open)
  one:usize = const 1
  after:usize = int.add.checked(bp,one)
  branch valid scan(bs,after,bq,one) fail()
block scan(ss:readbuf,sp:usize,sq:usize,depth:usize)
  more:bool = compare.lt(sp,sq)
  branch more read(ss,sp,sq,depth) fail()
block read(rs:readbuf,rp:usize,rq:usize,rd:usize)
  ch:u8 = buffer.load(rs,rp)
  quote:u8 = const 34
  string:bool = compare.eq(ch,quote)
  step:usize = const 1
  later:usize = int.add.checked(rp,step)
  branch string quoted(rs,later,rq,rd) plain(rs,later,rq,rd,ch)
block plain(ps:readbuf,pp:usize,pq:usize,pd:usize,c:u8)
  left:u8 = const 123
  right:u8 = const 125
  opening:bool = compare.eq(c,left)
  closing:bool = compare.eq(c,right)
  stride:usize = const 1
  raised:usize = int.add.checked(pd,stride)
  reduced:usize = int.sub.checked(pd,stride)
  head:usize = select(opening,raised,pd)
  next:usize = select(closing,reduced,head)
  zero:usize = const 0
  done:bool = compare.eq(next,zero)
  branch done finish(pp) scan(ps,pp,pq,next)
block quoted(qs:readbuf,qp:usize,qq:usize,qd:usize)
  room:bool = compare.lt(qp,qq)
  branch room inside(qs,qp,qq,qd) fail()
block inside(isrc:readbuf,ip:usize,iq:usize,id:usize)
  current:u8 = buffer.load(isrc,ip)
  slash:u8 = const 92
  end_quote:u8 = const 34
  escaped:bool = compare.eq(current,slash)
  ending:bool = compare.eq(current,end_quote)
  short:usize = const 1
  long:usize = const 2
  skip:usize = select(escaped,long,short)
  at:usize = int.add.checked(ip,skip)
  branch ending scan(isrc,at,iq,id) quoted(isrc,at,iq,id)
block finish(result:usize)
  ret(result)
block fail()
  denied:usize = const 0
  ret(denied)
end
