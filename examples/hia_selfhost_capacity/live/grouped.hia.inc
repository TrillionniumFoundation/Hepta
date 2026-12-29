hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# Narrow composite v4 specialization. Input field order and the one-use
# record discipline are checked by the driver. The editor consumes the
# complete source, including the definitions and anonymous record lists.
fn grouped(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(init)
block init(*)
  start:usize = const 0
  ops:u64 = const 6573604485303575084
  marker:usize = call find(s,start,ops)
  eight:usize = const 8
  begin:usize = int.add.wrap(marker,eight)
  jump unpack(s,o,w,begin,start)
block unpack(us:readbuf,uo:mutbuf,uw:mutbuf,loc:usize,offset:usize)
  # {"op":"r   precedes every record operation here
  tag:u64 = const 8224199789121577595
  head:u64 = buffer.load.u64.le(us,loc)
  record:bool = compare.eq(head,tag)
  branch record names(us,uo,uw,loc,offset) body(us,uo,uw,loc,offset)
block names(ns:readbuf,no:mutbuf,nw:mutbuf,np:usize,ni:usize)
  # ,"out":[   then a nonempty, flat list of scalar results
  key:u64 = const 6573604489682428460
  found:usize = call find(ns,np,key)
  width:usize = const 8
  at:usize = int.add.wrap(found,width)
  count:usize = call index_formals(ns,nw,at,ni)
  close:u8 = const 93
  endpos:usize = call seek(ns,at,close)
  suffix:usize = const 14
  rest:usize = int.add.wrap(endpos,suffix)
  bound:usize = const 512
  fits:bool = compare.le(count,bound)
  branch fits unpack(ns,no,nw,rest,count) refuse()
block body(bs:readbuf,bo:mutbuf,bw:mutbuf,base:usize,arity:usize)
  # ],"term"   and   "]}}]},{
  term:u64 = const 2480764749816671325
  sep:u64 = const 8875606806131203362
  limit:usize = call find(bs,base,term)
  between:usize = call find(bs,limit,sep)
  delta:usize = const 7
  caller:usize = int.add.wrap(between,delta)
  mark:u64 = const 8224199789121577595
  first:usize = call find(bs,caller,mark)
  size:usize = call header(bs,bo,caller)
  used:usize = call copy(bs,bo,caller,first,size)
  zero:usize = const 0
  jump makes(bs,bo,bw,base,limit,arity,first,used,zero)
block makes(ms:readbuf,mo:mutbuf,mw:mutbuf,ml:usize,mh:usize,mn:usize,mp:usize,mt:usize,mi:usize)
  stamp:u64 = const 8224199789121577595
  kind:u64 = buffer.load.u64.le(ms,mp)
  make:bool = compare.eq(stamp,kind)
  branch make values(ms,mo,mw,ml,mh,mn,mp,mt,mi) check(ms,mo,mw,ml,mh,mn,mp,mt,mi)
block values(vs:readbuf,vo:mutbuf,vw:mutbuf,vl:usize,vh:usize,vn:usize,vp:usize,vt:usize,vi:usize)
  prefix:usize = const 28
  args:usize = int.add.wrap(vp,prefix)
  slots:usize = call index_actuals(vs,vw,args,vi)
  # trs":{}} followed by the comma
  tail:u64 = const 9042519116446134900
  pos:usize = call find(vs,args,tail)
  advance:usize = const 9
  following:usize = int.add.wrap(pos,advance)
  max:usize = const 512
  valid:bool = compare.le(slots,max)
  branch valid makes(vs,vo,vw,vl,vh,vn,following,vt,slots) refuse()
block check(cs:readbuf,co:mutbuf,cw:mutbuf,cl:usize,ch:usize,cn:usize,cp:usize,ct:usize,ci:usize)
  calltag:u64 = const 7143335878552658555
  actual:u64 = buffer.load.u64.le(cs,cp)
  direct:bool = compare.eq(actual,calltag)
  equal:bool = compare.eq(cn,ci)
  min:usize = const 2
  enough:bool = compare.ge(cn,min)
  pair:bool = bool.and(equal,enough)
  ready:bool = bool.and(direct,pair)
  branch ready replace(cs,co,cw,cl,ch,cn,cp,ct) refuse()
block replace(rs:readbuf,ro:mutbuf,rw:mutbuf,rl:usize,rh:usize,rn:usize,rp:usize,rt:usize)
  bracket:u8 = const 93
  brace:u8 = const 125
  closing:usize = call seek(rs,rp,bracket)
  extra:usize = const 18
  returned:usize = int.add.wrap(closing,extra)
  one:usize = const 1
  two:usize = const 2
  object:usize = call seek(rs,returned,brace)
  attributes:usize = int.add.wrap(object,one)
  final:usize = call seek(rs,attributes,brace)
  resume:usize = int.add.wrap(final,two)
  site:usize = const 0
  cursor:usize = call paste(rs,ro,rw,rl,rh,rn,returned,rt,site)
  length:usize = buffer.len(rs)
  total:usize = call copy(rs,ro,resume,length,cursor)
  bytes:u32 = int.cast(total) {"mode":"wrap"}
  ret(bytes)
block refuse()
  failed:u32 = const 4294967295
  ret(failed)
end

# Produce the module name, explicit export and functions prefix.
fn header(s:readbuf,o:mutbuf,caller:usize) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  zero:usize = const 0
  comma:u8 = const 44
  module:usize = const 44
  to:usize = call seek(s,module,comma)
  size:usize = const 8
  export:usize = int.add.wrap(caller,size)
  stop:usize = call seek(s,export,comma)
  p:usize = call start_json(o,zero)
  q:usize = call copy(s,o,module,to,p)
  r:usize = call export_json(o,q)
  t:usize = call copy(s,o,export,stop,r)
  u:usize = call functions_json(o,t)
  ret(u)
end

fn start_json(o:mutbuf,t:usize) -> (usize) effects(read,write,trap) entry(write)
block write(*)
  c0:u64 = const 7020378893159965307
  _ = buffer.store.u64.le(o,t,c0)
  k0:usize = const 8
  p0:usize = int.add.wrap(t,k0)
  c8:u64 = const 7022361299818527266
  _ = buffer.store.u64.le(o,p0,c8)
  k8:usize = const 8
  p8:usize = int.add.wrap(p0,k8)
  c16:u64 = const 8030604430060120110
  _ = buffer.store.u64.le(o,p8,c16)
  k16:usize = const 8
  p16:usize = int.add.wrap(p8,k16)
  c24:u64 = const 2465850737761022567
  _ = buffer.store.u64.le(o,p16,c24)
  k24:usize = const 8
  p24:usize = int.add.wrap(p16,k24)
  c32:u64 = const 7308345369542074924
  _ = buffer.store.u64.le(o,p24,c32)
  k32:usize = const 8
  p32:usize = int.add.wrap(p24,k32)
  c40:u8 = const 34
  _ = buffer.store(o,p32,c40)
  k40:usize = const 1
  p40:usize = int.add.wrap(p32,k40)
  c41:u8 = const 58
  _ = buffer.store(o,p40,c41)
  k41:usize = const 1
  p41:usize = int.add.wrap(p40,k41)
  ret(p41)
end

fn export_json(o:mutbuf,t:usize) -> (usize) effects(read,write,trap) entry(write)
block write(*)
  c0:u64 = const 8390891584591569452
  _ = buffer.store.u64.le(o,t,c0)
  k0:usize = const 8
  p0:usize = int.add.wrap(t,k0)
  c8:u8 = const 115
  _ = buffer.store(o,p0,c8)
  k8:usize = const 1
  p8:usize = int.add.wrap(p0,k8)
  c9:u8 = const 34
  _ = buffer.store(o,p8,c9)
  k9:usize = const 1
  p9:usize = int.add.wrap(p8,k9)
  c10:u8 = const 58
  _ = buffer.store(o,p9,c10)
  k10:usize = const 1
  p10:usize = int.add.wrap(p9,k10)
  c11:u8 = const 91
  _ = buffer.store(o,p10,c11)
  k11:usize = const 1
  p11:usize = int.add.wrap(p10,k11)
  ret(p11)
end

fn functions_json(o:mutbuf,t:usize) -> (usize) effects(read,write,trap) entry(write)
block write(*)
  c0:u64 = const 8386668381597740125
  _ = buffer.store.u64.le(o,t,c0)
  k0:usize = const 8
  p0:usize = int.add.wrap(t,k0)
  c8:u8 = const 105
  _ = buffer.store(o,p0,c8)
  k8:usize = const 1
  p8:usize = int.add.wrap(p0,k8)
  c9:u8 = const 111
  _ = buffer.store(o,p8,c9)
  k9:usize = const 1
  p9:usize = int.add.wrap(p8,k9)
  c10:u8 = const 110
  _ = buffer.store(o,p9,c10)
  k10:usize = const 1
  p10:usize = int.add.wrap(p9,k10)
  c11:u8 = const 115
  _ = buffer.store(o,p10,c11)
  k11:usize = const 1
  p11:usize = int.add.wrap(p10,k11)
  c12:u8 = const 34
  _ = buffer.store(o,p11,c12)
  k12:usize = const 1
  p12:usize = int.add.wrap(p11,k12)
  c13:u8 = const 58
  _ = buffer.store(o,p12,c13)
  k13:usize = const 1
  p13:usize = int.add.wrap(p12,k13)
  c14:u8 = const 91
  _ = buffer.store(o,p13,c14)
  k14:usize = const 1
  p14:usize = int.add.wrap(p13,k14)
  ret(p14)
end

fn index_formals(s:readbuf,w:mutbuf,start:usize,initial:usize) -> (usize) effects(read,write,trap) entry(init)
block init(*)
  jump loop(s,w,start,initial)
block loop(r:readbuf,m:mutbuf,p:usize,i:usize)
  limit:usize = const 512
  room:bool = compare.lt(i,limit)
  branch room put(r,m,p,i) refuse()
block put(a:readbuf,b:mutbuf,q:usize,j:usize)
  prefix:usize = const 9
  at:usize = int.add.wrap(q,prefix)
  width:usize = const 8
  pos:usize = int.mul.wrap(j,width)
  index:u64 = int.cast(at) {"mode":"wrap"}
  _ = buffer.store.u64.le(b,pos,index)
  brace:u8 = const 125
  endpos:usize = call seek(a,at,brace)
  one:usize = const 1
  stop:usize = int.add.wrap(endpos,one)
  token:u8 = buffer.load(a,stop)
  close:u8 = const 93
  final:bool = compare.eq(token,close)
  next:usize = int.add.wrap(stop,one)
  count:usize = int.add.wrap(j,one)
  branch final done(count) loop(a,b,next,count)
block done(total:usize)
  ret(total)
block refuse()
  fail:usize = const 513
  ret(fail)
end

fn index_actuals(s:readbuf,w:mutbuf,start:usize,initial:usize) -> (usize) effects(read,write,trap) entry(init)
block init(*)
  jump check(s,w,start,initial)
block check(u:readbuf,v:mutbuf,loc:usize,ordinal:usize)
  upper:usize = const 512
  ok:bool = compare.lt(ordinal,upper)
  branch ok loop(u,v,loc,ordinal) refuse()
block loop(r:readbuf,m:mutbuf,p:usize,i:usize)
  one:usize = const 1
  at:usize = int.add.wrap(p,one)
  width:usize = const 8
  base:usize = const 4096
  rel:usize = int.mul.wrap(i,width)
  pos:usize = int.add.wrap(base,rel)
  index:u64 = int.cast(at) {"mode":"wrap"}
  _ = buffer.store.u64.le(m,pos,index)
  quote:u8 = const 34
  endpos:usize = call seek(r,at,quote)
  stop:usize = int.add.wrap(endpos,one)
  token:u8 = buffer.load(r,stop)
  close:u8 = const 93
  final:bool = compare.eq(token,close)
  next:usize = int.add.wrap(stop,one)
  num:usize = int.add.wrap(i,one)
  branch final finish(num) check(r,m,next,num)
block finish(total:usize)
  ret(total)
block refuse()
  fail:usize = const 513
  ret(fail)
end

