hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# HIAMv001 + source byte count + rendered v1 source + ordinary partition frames.
# Return HIASv001 + group count + real count and [first,past,imports,n] + source.
# Work uses 32 bytes per original function: start, name end, entry end, function end.
fn match_groups(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  n:usize = buffer.len(s)
  m:usize = buffer.len(o)
  k:usize = buffer.len(w)
  min_input:usize = const 63
  max_input:usize = const 8388608
  min_output:usize = const 24
  min_work:usize = const 32768
  a:bool = compare.ge(n,min_input)
  b:bool = compare.le(n,max_input)
  c:bool = compare.ge(m,min_output)
  d:bool = compare.ge(k,min_work)
  ab:bool = bool.and(a,b)
  cd:bool = bool.and(c,d)
  sizes:bool = bool.and(ab,cd)
  branch sizes header(s,o,w,n) fail()
block header(hs:readbuf,ho:mutbuf,hw:mutbuf,hn:usize)
  at0:usize = const 0
  at8:usize = const 8
  base:usize = const 16
  magic:u64 = const 3544386191400978760
  actual:u64 = buffer.load.u64.le(hs,at0)
  source:usize = call word(hs,at8)
  least:usize = const 46
  most:usize = const 4194304
  available:usize = int.sub.checked(hn,base)
  tagged:bool = compare.eq(actual,magic)
  some:bool = compare.gt(source,least)
  bounded:bool = compare.le(source,most)
  follows:bool = compare.lt(source,available)
  ok1:bool = bool.and(tagged,some)
  ok2:bool = bool.and(bounded,follows)
  ready:bool = bool.and(ok1,ok2)
  branch ready index(hs,ho,hw,hn,base,source,at0) fail()
block index(xs:readbuf,xo:mutbuf,xw:mutbuf,xn:usize,xbase:usize,xlen:usize,xzero:usize)
  top:bool = call envelope(xs,xbase)
  first:usize = const 62
  frames:usize = int.add.checked(xbase,xlen)
  count:usize = call index_source(xs,xw,first,frames)
  nonempty:bool = compare.gt(count,xzero)
  valid:bool = bool.and(top,nonempty)
  head:usize = const 24
  branch valid loop(xs,xo,xw,xn,count,frames,head,xzero,xzero) fail()
block loop(ls:readbuf,lo:mutbuf,lw:mutbuf,ln:usize,total:usize,pos:usize,out:usize,expected:usize,groups:usize)
  stop:usize,used:usize,past:usize = call accept_frame(ls,lo,lw,pos,out,expected,total)
  one:usize = const 1
  ng:usize = int.add.checked(groups,one)
  advanced:bool = compare.gt(stop,pos)
  more:bool = compare.lt(stop,ln)
  again:bool = bool.and(more,advanced)
  branch again loop(ls,lo,lw,ln,total,stop,used,past,ng) last(lo,ln,total,stop,used,past,ng)
block last(dst:mutbuf,end:usize,nf:usize,consumed:usize,written:usize,number:usize,parts:usize)
  all:bool = compare.eq(nf,number)
  exact:bool = compare.eq(consumed,end)
  done:bool = bool.and(all,exact)
  branch done finish(dst,nf,written,parts) fail()
block finish(fo:mutbuf,functions:usize,bytes:usize,fragments:usize)
  f0:usize = const 0
  f8:usize = const 8
  f16:usize = const 16
  mark:u64 = const 3544386191501642056
  _ = buffer.store.u64.le(fo,f0,mark)
  _ = call write_word(fo,f8,fragments)
  _ = call write_word(fo,f16,functions)
  result:u32 = int.cast(bytes) {"mode":"wrap"}
  ret(result)
block fail()
  denied:u32 = const 0
  ret(denied)
end
fn word(s:readbuf,i:usize) -> (usize) effects(read,trap) entry(start)
block start(*)
  v:u64 = buffer.load.u64.le(s,i)
  result:usize = int.cast(v) {"mode":"wrap"}
  ret(result)
end
fn write_word(w:mutbuf,i:usize,n:usize) -> () effects(write,trap) entry(start)
block start(*)
  value:u64 = int.cast(n) {"mode":"wrap"}
  _ = buffer.store.u64.le(w,i,value)
  ret()
end
fn get(w:mutbuf,i:usize,k:usize) -> (usize) effects(read,trap) entry(start)
block start(*)
  stride:usize = const 32
  base:usize = int.mul.checked(i,stride)
  addr:usize = int.add.checked(base,k)
  raw:u64 = buffer.load.u64.le(w,addr)
  result:usize = int.cast(raw) {"mode":"wrap"}
  ret(result)
end
fn envelope(s:readbuf,p:usize) -> (bool) effects(read,trap) entry(start)
block start(*)
  d0:usize = const 0
  at0:usize = int.add.checked(p,d0)
  want0:u64 = const 3345456959416527208
  got0:u64 = buffer.load.u64.le(s,at0)
  hit0:bool = compare.eq(want0,got0)
  d1:usize = const 8
  at1:usize = int.add.checked(p,d1)
  want1:u64 = const 7022361299818393974
  got1:u64 = buffer.load.u64.le(s,at1)
  hit1:bool = compare.eq(want1,got1)
  yes1:bool = bool.and(hit0,hit1)
  d2:usize = const 16
  at2:usize = int.add.checked(p,d2)
  want2:u64 = const 8030604430060120110
  got2:u64 = buffer.load.u64.le(s,at2)
  hit2:bool = compare.eq(want2,got2)
  yes2:bool = bool.and(yes1,hit2)
  d3:usize = const 24
  at3:usize = int.add.checked(p,d3)
  want3:u64 = const 2322017024661877351
  got3:u64 = buffer.load.u64.le(s,at3)
  hit3:bool = compare.eq(want3,got3)
  yes3:bool = bool.and(yes2,hit3)
  d4:usize = const 32
  at4:usize = int.add.checked(p,d4)
  want4:u64 = const 8391173024907027827
  got4:u64 = buffer.load.u64.le(s,at4)
  hit4:bool = compare.eq(want4,got4)
  yes4:bool = bool.and(yes3,hit4)
  d5:usize = const 38
  at5:usize = int.add.checked(p,d5)
  want5:u64 = const 748553530844869747
  got5:u64 = buffer.load.u64.le(s,at5)
  hit5:bool = compare.eq(want5,got5)
  yes5:bool = bool.and(yes4,hit5)
  ret(yes5)
end
fn seek(s:readbuf,p:usize,q:usize,c:u8) -> (usize) effects(read,trap) entry(start)
block start(*)
  jump scan(s,p,q,c)
block scan(ss:readbuf,i:usize,stop:usize,byte:u8)
  more:bool = compare.lt(i,stop)
  branch more read(ss,i,stop,byte) done(stop)
block read(rs:readbuf,at:usize,until:usize,target:u8)
  actual:u8 = buffer.load(rs,at)
  hit:bool = compare.eq(actual,target)
  one:usize = const 1
  next:usize = int.add.checked(at,one)
  branch hit done(at) scan(rs,next,until,target)
block done(result:usize)
  ret(result)
end
fn same(s:readbuf,p:usize,q:usize,n:usize) -> (bool) effects(read,trap) entry(start)
block start(*)
  jump loop(s,p,q,n)
block loop(ls:readbuf,u:usize,v:usize,remaining:usize)
  eight:usize = const 8
  blockwise:bool = compare.ge(remaining,eight)
  branch blockwise wide(ls,u,v,remaining,eight) tail(ls,u,v,remaining)
block wide(ws:readbuf,a:usize,b:usize,count:usize,width:usize)
  left:u64 = buffer.load.u64.le(ws,a)
  right:u64 = buffer.load.u64.le(ws,b)
  eq:bool = compare.eq(left,right)
  branch eq step(ws,a,b,count,width) no()
block tail(ts:readbuf,x:usize,y:usize,r:usize)
  zero:usize = const 0
  empty:bool = compare.eq(r,zero)
  branch empty yes() small(ts,x,y,r)
block small(bs:readbuf,i:usize,j:usize,k:usize)
  first:u8 = buffer.load(bs,i)
  second:u8 = buffer.load(bs,j)
  matches:bool = compare.eq(first,second)
  one:usize = const 1
  branch matches step(bs,i,j,k,one) no()
block step(ns:readbuf,c:usize,d:usize,m:usize,stride:usize)
  next_c:usize = int.add.checked(c,stride)
  next_d:usize = int.add.checked(d,stride)
  less:usize = int.sub.checked(m,stride)
  jump loop(ns,next_c,next_d,less)
block yes()
  ok:bool = const true
  ret(ok)
block no()
  fail:bool = const false
  ret(fail)
end
fn index_source(s:readbuf,w:mutbuf,p:usize,q:usize) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  zero:usize = const 0
  jump loop(s,w,p,q,zero)
block loop(ls:readbuf,lw:mutbuf,pos:usize,limit:usize,index:usize)
  max:usize = const 1024
  room:bool = compare.lt(index,max)
  branch room read(ls,lw,pos,limit,index) fail()
block read(rs:readbuf,rw:mutbuf,rp:usize,rq:usize,num:usize)
  paren:usize,body:usize,last:usize = call bounds(rs,rp,rq)
  valid:bool = compare.gt(last,rp)
  branch valid unique(rs,rw,rp,rq,num,paren,body,last) fail()
block unique(us:readbuf,uw:mutbuf,up:usize,uq:usize,ui:usize,un:usize,ub:usize,ue:usize)
  first:usize = const 0
  width:usize = int.sub.checked(un,up)
  match:usize = call resolve(us,uw,up,width,first,ui)
  fresh:bool = compare.eq(match,ui)
  branch fresh put(us,uw,up,uq,ui,un,ub,ue) fail()
block put(ps:readbuf,pw:mutbuf,pp:usize,pq:usize,pi:usize,pn:usize,pb:usize,pe:usize)
  stride:usize = const 32
  d8:usize = const 8
  d16:usize = const 16
  d24:usize = const 24
  at0:usize = int.mul.checked(pi,stride)
  at8:usize = int.add.checked(at0,d8)
  at16:usize = int.add.checked(at0,d16)
  at24:usize = int.add.checked(at0,d24)
  _ = call write_word(pw,at0,pp)
  _ = call write_word(pw,at8,pn)
  _ = call write_word(pw,at16,pb)
  _ = call write_word(pw,at24,pe)
  one:usize = const 1
  next:usize = int.add.checked(pi,one)
  more:bool = compare.lt(pe,pq)
  branch more loop(ps,pw,pe,pq,next) done(next)
block done(result:usize)
  ret(result)
block fail()
  none:usize = const 0
  ret(none)
end
fn resolve(s:readbuf,w:mutbuf,key:usize,len:usize,lo:usize,hi:usize) -> (usize) effects(read,trap) entry(start)
block start(*)
  jump loop(s,w,key,len,lo,hi)
block loop(ls:readbuf,lw:mutbuf,lk:usize,ll:usize,i:usize,limit:usize)
  more:bool = compare.lt(i,limit)
  branch more test(ls,lw,lk,ll,i,limit) done(limit)
block test(ts:readbuf,tw:mutbuf,tk:usize,tl:usize,idx:usize,total:usize)
  zero:usize = const 0
  eight:usize = const 8
  p:usize = call get(tw,idx,zero)
  q:usize = call get(tw,idx,eight)
  width:usize = int.sub.checked(q,p)
  fits:bool = compare.eq(width,tl)
  branch fits check(ts,tw,tk,tl,idx,total,p) advance(ts,tw,tk,tl,idx,total)
block check(cs:readbuf,cw:mutbuf,ck:usize,cl:usize,ci:usize,cn:usize,cp:usize)
  yes:bool = call same(cs,ck,cp,cl)
  branch yes done(ci) advance(cs,cw,ck,cl,ci,cn)
block advance(ns:readbuf,nw:mutbuf,nk:usize,nl:usize,ni:usize,nn:usize)
  one:usize = const 1
  next:usize = int.add.checked(ni,one)
  jump loop(ns,nw,nk,nl,next,nn)
block done(result:usize)
  ret(result)
end
# Original v1 function boundaries. Public admission of the exact copied groups
# checks their HIA grammar. This index only supports rendered, LF-terminated v1.
fn bounds(s:readbuf,p:usize,q:usize) -> (usize,usize,usize) effects(read,trap) entry(start)
block start(*)
  n:usize = int.sub.checked(q,p)
  eight:usize = const 8
  room:bool = compare.ge(n,eight)
  branch room title(s,p,q) fail()
block title(ts:readbuf,tp:usize,tq:usize)
  fn_value:u64 = const 2125414
  fn_mask:u64 = const 16777215
  raw:u64 = buffer.load.u64.le(ts,tp)
  head:u64 = bit.and(raw,fn_mask)
  fn_ok:bool = compare.eq(head,fn_value)
  lf:u8 = const 10
  left:u8 = const 40
  eol:usize = call seek(ts,tp,tq,lf)
  name:usize = call seek(ts,tp,eol,left)
  three:usize = const 3
  name_at:usize = int.add.checked(tp,three)
  named:bool = compare.gt(name,name_at)
  present:bool = compare.lt(name,eol)
  nine:usize = const 9
  need:usize = int.add.checked(eol,nine)
  enough:bool = compare.le(need,tq)
  a:bool = bool.and(fn_ok,named)
  b:bool = bool.and(present,enough)
  real:bool = bool.and(a,b)
  one:usize = const 1
  next:usize = int.add.checked(eol,one)
  branch real entry_line(ts,next,tq,name) fail()
block entry_line(es:readbuf,ep:usize,eq:usize,en:usize)
  block_value:u64 = const 35645601836130
  block_mask:u64 = const 281474976710655
  lead:u64 = buffer.load.u64.le(es,ep)
  prefix:u64 = bit.and(lead,block_mask)
  block_ok:bool = compare.eq(prefix,block_value)
  newline:u8 = const 10
  end_line:usize = call seek(es,ep,eq,newline)
  step:usize = const 1
  body:usize = int.add.checked(end_line,step)
  lines:bool = compare.lt(body,eq)
  ready:bool = bool.and(block_ok,lines)
  branch ready rows(es,body,eq,en,body) fail()
block rows(rs:readbuf,rp:usize,rq:usize,rn:usize,rb:usize)
  four:usize = const 4
  after:usize = int.add.checked(rp,four)
  some:bool = compare.le(after,rq)
  branch some test(rs,rp,rq,rn,rb,after) fail()
block test(xs:readbuf,xp:usize,xq:usize,xn:usize,xb:usize,xe:usize)
  back:usize = const 4
  shift:u64 = const 32
  marker:u64 = const 174354021
  before:usize = int.sub.checked(xp,back)
  pair:u64 = buffer.load.u64.le(xs,before)
  ending:u64 = int.shr.checked(pair,shift)
  done:bool = compare.eq(ending,marker)
  branch done finish(xn,xb,xe) skip(xs,xp,xq,xn,xb)
block skip(ks:readbuf,kp:usize,kq:usize,kn:usize,kb:usize)
  nl:u8 = const 10
  stop:usize = call seek(ks,kp,kq,nl)
  inc:usize = const 1
  later:usize = int.add.checked(stop,inc)
  jump rows(ks,later,kq,kn,kb)
block finish(paren:usize,decl:usize,end:usize)
  ret(paren,decl,end)
block fail()
  denied:usize = const 0
  ret(denied,denied,denied)
end
fn accept_frame(s:readbuf,o:mutbuf,w:mutbuf,p:usize,u:usize,first:usize,total:usize) -> (usize,usize,usize) effects(read,write,trap) entry(start)
block start(*)
  n:usize = buffer.len(s)
  available:usize = int.sub.checked(n,p)
  head:usize = const 24
  room:bool = compare.ge(available,head)
  branch room read(s,o,w,p,u,first,total,available,head) fail()
block read(rs:readbuf,ro:mutbuf,rw:mutbuf,rp:usize,ru:usize,rl:usize,rf:usize,rem:usize,size:usize)
  d8:usize = const 8
  d16:usize = const 16
  at8:usize = int.add.checked(rp,d8)
  at16:usize = int.add.checked(rp,d16)
  lo:usize = call word(rs,rp)
  hi:usize = call word(rs,at8)
  len:usize = call word(rs,at16)
  base:usize = int.add.checked(rp,size)
  capacity:usize = int.sub.checked(rem,size)
  min_bytes:usize = const 46
  max_bytes:usize = const 1048576
  contiguous:bool = compare.eq(lo,rl)
  grows:bool = compare.gt(hi,lo)
  small:bool = compare.le(hi,rf)
  body:bool = compare.gt(len,min_bytes)
  bounded:bool = compare.le(len,max_bytes)
  fits:bool = compare.le(len,capacity)
  a:bool = bool.and(contiguous,grows)
  b:bool = bool.and(small,body)
  c:bool = bool.and(bounded,fits)
  ab:bool = bool.and(a,b)
  ok:bool = bool.and(ab,c)
  branch ok local(rs,ro,rw,base,ru,lo,hi,rf,len) fail()
block local(ls:readbuf,lout:mutbuf,lw:mutbuf,lp:usize,lu:usize,left:usize,right:usize,all:usize,ln:usize)
  zero:usize = const 0
  one:usize = const 1
  end_at:usize = const 24
  header:usize = const 46
  orig:usize = call get(lw,left,zero)
  last:usize = int.sub.checked(right,one)
  stop:usize = call get(lw,last,end_at)
  width:usize = int.sub.checked(stop,orig)
  frame_end:usize = int.add.checked(lp,ln)
  local_start:usize = int.add.checked(lp,header)
  local_stop:usize = int.add.checked(local_start,width)
  possible:bool = compare.le(local_stop,frame_end)
  rendered:bool = call envelope(ls,lp)
  suitable:bool = bool.and(possible,rendered)
  branch suitable compare(ls,lout,lw,lp,lu,left,right,all,ln,frame_end,local_stop,local_start,orig,width) fail()
block compare(cs:readbuf,co:mutbuf,cw:mutbuf,cp:usize,cu:usize,cl:usize,ch:usize,cf:usize,cn:usize,ce:usize,ct:usize,cb:usize,ca:usize,ck:usize)
  equal:bool = call same(cs,cb,ca,ck)
  branch equal tail(cs,co,cw,cp,cu,cl,ch,cf,cn,ce,ct) fail()
block tail(ts:readbuf,to:mutbuf,tw:mutbuf,tp:usize,tu:usize,tl:usize,th:usize,tf:usize,tn:usize,te:usize,tt:usize)
  imports:usize = call match_imports(ts,tw,tt,te,tl,th,tf)
  real:usize = int.sub.checked(th,tl)
  rows:usize = int.add.checked(real,imports)
  max_group:usize = const 256
  accepted:bool = compare.le(rows,max_group)
  output_head:usize = const 32
  data:usize = int.add.checked(tu,output_head)
  new_end:usize = int.add.checked(data,tn)
  available_out:usize = buffer.len(to)
  io_limit:usize = const 8388608
  stored:bool = compare.le(new_end,available_out)
  limited:bool = compare.le(new_end,io_limit)
  dest:bool = bool.and(stored,limited)
  valid:bool = bool.and(dest,accepted)
  branch valid emit(ts,to,tp,tu,tl,th,tn,te,imports,data,new_end) fail()
block emit(es:readbuf,eo:mutbuf,ep:usize,eu:usize,el:usize,eh:usize,en:usize,ee:usize,ei:usize,ed:usize,ew:usize)
  off8:usize = const 8
  off16:usize = const 16
  off24:usize = const 24
  h:usize = int.add.checked(eu,off8)
  i:usize = int.add.checked(eu,off16)
  k:usize = int.add.checked(eu,off24)
  _ = call write_word(eo,eu,el)
  _ = call write_word(eo,h,eh)
  _ = call write_word(eo,i,ei)
  _ = call write_word(eo,k,en)
  _ = buffer.copy_range(eo,es,ed,ep,en)
  ret(ee,ew,eh)
block fail()
  none:usize = const 0
  ret(none,none,none)
end
# A strictly increasing import index enforces uniqueness and source order.
# 1025 indicates a failed match and cannot fit a public group.
fn match_imports(s:readbuf,w:mutbuf,p:usize,q:usize,lo:usize,hi:usize,n:usize) -> (usize) effects(read,trap) entry(start)
block start(*)
  zero:usize = const 0
  jump loop(s,w,p,q,lo,hi,n,zero,zero)
block loop(ls:readbuf,lw:mutbuf,lp:usize,lq:usize,ll:usize,lh:usize,ln:usize,first:usize,count:usize)
  more:bool = compare.lt(lp,lq)
  branch more read(ls,lw,lp,lq,ll,lh,ln,first,count) done(count)
block read(rs:readbuf,rw:mutbuf,rp:usize,rq:usize,rl:usize,rh:usize,rn:usize,rf:usize,rc:usize)
  paren:u8 = const 40
  end_name:usize = call seek(rs,rp,rq,paren)
  width:usize = int.sub.checked(end_name,rp)
  id:usize = call resolve(rs,rw,rp,width,rf,rn)
  known:bool = compare.lt(id,rn)
  before:bool = compare.lt(id,rl)
  after:bool = compare.ge(id,rh)
  external:bool = bool.or(before,after)
  valid:bool = bool.and(known,external)
  branch valid check(rs,rw,rp,rq,rl,rh,rn,id,rc) fail()
block check(cs:readbuf,cw:mutbuf,cp:usize,cq:usize,cl:usize,ch:usize,cn:usize,ci:usize,cc:usize)
  stop:usize = call import_end(cs,cw,cp,cq,ci)
  advanced:bool = compare.gt(stop,cp)
  one:usize = const 1
  next:usize = int.add.checked(ci,one)
  total:usize = int.add.checked(cc,one)
  branch advanced loop(cs,cw,stop,cq,cl,ch,cn,next,total) fail()
block done(result:usize)
  ret(result)
block fail()
  denied:usize = const 1025
  ret(denied)
end
fn import_end(s:readbuf,w:mutbuf,p:usize,q:usize,i:usize) -> (usize) effects(read,trap) entry(start)
block start(*)
  zero:usize = const 0
  entry:usize = const 16
  end_at:usize = const 24
  orig:usize = call get(w,i,zero)
  body:usize = call get(w,i,entry)
  last:usize = call get(w,i,end_at)
  header:usize = int.sub.checked(body,orig)
  at:usize = int.add.checked(p,header)
  enough:bool = compare.lt(at,q)
  branch enough signature(s,p,q,orig,body,header,at,last) fail()
block signature(ss:readbuf,sp:usize,sq:usize,sa:usize,sb:usize,sk:usize,st:usize,se:usize)
  same_decl:bool = call same(ss,sp,sa,sk)
  branch same_decl select_form(ss,sq,sa,sb,st,se) fail()
block select_form(xs:readbuf,xq:usize,xa:usize,xb:usize,xt:usize,xe:usize)
  length:usize = int.sub.checked(xe,xb)
  past:usize = int.add.checked(xt,length)
  fits:bool = compare.le(past,xq)
  branch fits full(xs,xq,xa,xb,xt,length,past) partial(xs,xq,xa,xb,xt)
block full(fs:readbuf,fq:usize,fa:usize,fb:usize,ft:usize,flen:usize,fp:usize)
  duplicate:bool = call same(fs,ft,fb,flen)
  branch duplicate done(fp) partial(fs,fq,fa,fb,ft)
block partial(ps:readbuf,pq:usize,pa:usize,pb:usize,pt:usize)
  size:usize = const 16
  limit:usize = int.add.checked(pt,size)
  ok:bool = compare.le(limit,pq)
  branch ok stub(ps,pa,pb,pt,limit) fail()
block stub(ts:readbuf,ta:usize,tb:usize,tt:usize,te:usize)
  eight:usize = const 8
  other:usize = int.add.checked(tt,eight)
  left:u64 = buffer.load.u64.le(ts,tt)
  right:u64 = buffer.load.u64.le(ts,other)
  x:u64 = const 8439869265526661152
  y:u64 = const 748844818296366451
  first:bool = compare.eq(left,x)
  second:bool = compare.eq(right,y)
  shape:bool = bool.and(first,second)
  effect:bool = call allows_trap(ts,ta,tb)
  permitted:bool = bool.and(shape,effect)
  branch permitted done(te) fail()
block done(result:usize)
  ret(result)
block fail()
  none:usize = const 0
  ret(none)
end
fn allows_trap(s:readbuf,p:usize,q:usize) -> (bool) effects(read,trap) entry(start)
block start(*)
  lf:u8 = const 10
  title:usize = call seek(s,p,q,lf)
  one:usize = const 1
  begin:usize = int.add.checked(p,one)
  jump locate(s,begin,title)
block locate(ls:readbuf,lp:usize,lq:usize)
  eight:usize = const 8
  after:usize = int.add.checked(lp,eight)
  more:bool = compare.lt(after,lq)
  branch more inspect(ls,lp,lq,after) no()
block inspect(isrc:readbuf,ip:usize,iq:usize,ia:usize)
  onebyte:usize = const 1
  before:usize = int.sub.checked(ip,onebyte)
  prior:u8 = buffer.load(isrc,before)
  space:u8 = const 32
  marker:u64 = const 2914801354090636901
  head:u64 = buffer.load.u64.le(isrc,ip)
  separated:bool = compare.eq(prior,space)
  known:bool = compare.eq(head,marker)
  hit:bool = bool.and(separated,known)
  next:usize = int.add.checked(ip,onebyte)
  branch hit token(isrc,ia,iq) locate(isrc,next,iq)
block token(ts:readbuf,tp:usize,tq:usize)
  right:u8 = const 41
  end:usize = call seek(ts,tp,tq,right)
  jump split(ts,tp,end)
block split(ss:readbuf,sp:usize,sq:usize)
  present:bool = compare.lt(sp,sq)
  branch present read(ss,sp,sq) no()
block read(rs:readbuf,rp:usize,rq:usize)
  comma:u8 = const 44
  stop:usize = call seek(rs,rp,rq,comma)
  four:usize = const 4
  size:usize = int.sub.checked(stop,rp)
  possible:bool = compare.eq(size,four)
  step:usize = const 1
  later:usize = int.add.checked(stop,step)
  branch possible test(rs,rp,rq,later) split(rs,later,rq)
block test(xs:readbuf,xp:usize,xq:usize,xn:usize)
  back:usize = const 4
  start_at:usize = int.sub.checked(xp,back)
  raw:u64 = buffer.load.u64.le(xs,start_at)
  shift:u64 = const 32
  name:u64 = int.shr.checked(raw,shift)
  trap_value:u64 = const 1885434484
  trap:bool = compare.eq(name,trap_value)
  branch trap yes() split(xs,xn,xq)
block yes()
  accepted:bool = const true
  ret(accepted)
block no()
  denied:bool = const false
  ret(denied)
end
