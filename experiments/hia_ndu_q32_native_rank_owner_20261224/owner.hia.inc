fn stage_one(c:readbuf,t:mutbuf,ordinal:u64,extent:u32) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  p240:usize = const 240
  h:u64 = buffer.load.u64.le(c,p240)
  used:u64 = buffer.load.u64.le(t,p240)
  one:u64 = const 1
  limit:u64 = const 512
  eighty:u64 = const 80
  head:u64 = const 248
  bound:u64 = const 8320
  hrel:u64 = int.mul.wrap(h,eighty)
  needed:u64 = int.add.wrap(head,hrel)
  actual:u64 = int.cast(extent) {"mode":"wrap"}
  b0:bool = compare.lt(h,one)
  b1:bool = compare.gt(h,limit)
  b2:bool = compare.ne(needed,actual)
  b3:bool = compare.gt(used,bound)
  a0:bool = bool.or(b0,b1)
  a1:bool = bool.or(b2,b3)
  bad:bool = bool.or(a0,a1)
  branch bad invalid(c,t) total(c,t,ordinal,h,used)
block total(tc:readbuf,tt:mutbuf,to:u64,th:u64,tu:u64)
  tone:u64 = const 1
  tbound:u64 = const 8320
  tn:u64 = int.add.wrap(tu,th)
  tu2:u64 = int.add.wrap(tn,tone)
  tok:bool = compare.le(tu2,tbound)
  branch tok alloc_input(tc,tt,to,th,tu) invalid(tc,tt)
block alloc_input(ac:readbuf,at:mutbuf,ao:u64,ah:u64,au:u64)
  a16:u64 = const 16
  arel:u64 = int.mul.wrap(ah,a16)
  asize:u64 = int.add.wrap(arel,a16)
  ap:usize = int.cast(asize) {"mode":"wrap"}
  ai:buffer,aok:bool = buffer.try_new(ap)
  branch aok alloc_values(ac,at,ao,ah,au,ai) no_input(ac,at,ai)
block no_input(nc:readbuf,nt:mutbuf,ni:buffer)
  _ = owner.drop(ni)
  ncode:u32 = const 4294966962
  ret(ncode)
block alloc_values(vc:readbuf,vt:mutbuf,vo:u64,vh:u64,vu:u64,vi:buffer)
  vone:u64 = const 1
  v8:u64 = const 8
  vn:u64 = int.add.wrap(vh,vone)
  vs:u64 = int.mul.wrap(vn,v8)
  vp:usize = int.cast(vs) {"mode":"wrap"}
  vv:buffer,vok:bool = buffer.try_new(vp)
  branch vok prepare(vc,vt,vo,vh,vu,vi,vv) no_values(vc,vt,vi,vv)
block no_values(nvc:readbuf,nvt:mutbuf,nvi:buffer,nvv:buffer)
  _ = owner.drop(nvv)
  _ = owner.drop(nvi)
  nvcode:u32 = const 4294966962
  ret(nvcode)
block prepare(pc:readbuf,pt:mutbuf,po:u64,ph:u64,pu:u64,pi:buffer,pv:buffer)
  pm:mutbuf = borrow.mut(pi)
  packed:u64 = call(pc,pm,ph) {"function":"stage_pack_path"}
  _ = loan.end(pm)
  pr:readbuf = borrow.read(pi)
  pvm:mutbuf = borrow.mut(pv)
  pstatus:u32 = call(pr,pvm) {"function":"q32_numeric_path"}
  _ = loan.end(pvm)
  _ = loan.end(pr)
  pzero:u32 = const 0
  pok:bool = compare.eq(pstatus,pzero)
  branch pok record(pc,pt,po,ph,pu,pi,pv) numeric_error(pc,pt,pi,pv,pstatus)
block numeric_error(ec:readbuf,et:mutbuf,ei:buffer,ev:buffer,es:u32)
  _ = owner.drop(ev)
  _ = owner.drop(ei)
  ebase:u32 = const 4294966940
  ecode:u32 = int.add.wrap(ebase,es)
  ret(ecode)
block record(rc:readbuf,rt:mutbuf,ro:u64,rh:u64,ru:u64,ri:buffer,rv:buffer)
  rr:readbuf = borrow.read(rv)
  written:u64 = call(rc,rr,rt,ro,rh,ru) {"function":"stage_record"}
  _ = loan.end(rr)
  _ = owner.drop(rv)
  _ = owner.drop(ri)
  rcode:u32 = const 0
  ret(rcode)
block invalid(ic:readbuf,it:mutbuf)
  icode:u32 = const 4294966961
  ret(icode)
end
fn stage_header(source:readbuf,t:mutbuf,hdr:mutbuf,decode_budget:u64,profile:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  zero:u64 = const 0
  shape:u32 = call(source,hdr,zero,zero,decode_budget,profile) {"function":"owned_bind"}
  z:u32 = const 0
  ok:bool = compare.eq(shape,z)
  branch ok header(source,t,hdr,decode_budget,profile) fail(source,t,hdr,shape)
block header(hsource:readbuf,ht:mutbuf,hs:mutbuf,hb:u64,hp:u64)
  hrole:u64 = const 1
  hzero:u64 = const 0
  hcode:u32 = call(hsource,hs,hrole,hzero,hb,hp) {"function":"owned_bind"}
  hlen:u32 = const 240
  hok:bool = compare.eq(hcode,hlen)
  branch hok read_header(hsource,ht,hs) fail(hsource,ht,hs,hcode)
block read_header(rsource:readbuf,rt:mutbuf,rs:mutbuf)
  rzero:usize = const 0
  rlen:usize = const 240
  rread:readbuf = borrow.read(rs)
  _ = buffer.copy_range(rt,rread,rzero,rzero,rlen)
  _ = loan.end(rread)
  rcode:u32 = const 0
  ret(rcode)
block fail(fsource:readbuf,ft:mutbuf,fs:mutbuf,fc:u32)
  ret(fc)
end
fn stage_collect_into(source:readbuf,t:mutbuf,scratch:mutbuf,decode_budget:u64,profile:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  rzero:usize = const 0
  rn:u64 = buffer.load.u64.le(t,rzero)
  rone:u64 = const 1
  rlimit:u64 = const 128
  rb0:bool = compare.lt(rn,rone)
  rb1:bool = compare.gt(rn,rlimit)
  rbad:bool = bool.or(rb0,rb1)
  rfail:u32 = const 4294966961
  ri:u64 = const 0
  branch rbad fail(source,t,scratch,rfail) loop(source,t,scratch,decode_budget,profile,rn,ri)
block loop(lsource:readbuf,lt:mutbuf,ls:mutbuf,lb:u64,lp:u64,ln:u64,li:u64)
  more:bool = compare.lt(li,ln)
  branch more next_candidate(lsource,lt,ls,lb,lp,ln,li) finish(lsource,lt,ls,lb,lp)
block next_candidate(csource:readbuf,ct:mutbuf,cs:mutbuf,cb:u64,cp:u64,cn:u64,ci:u64)
  role:u64 = const 2
  ccode:u32 = call(csource,cs,role,ci,cb,cp) {"function":"owned_bind"}
  cmin:u32 = const 248
  cmax:u32 = const 41208
  csmall:bool = compare.lt(ccode,cmin)
  cbig:bool = compare.gt(ccode,cmax)
  cbad:bool = bool.or(csmall,cbig)
  branch cbad fail(csource,ct,cs,ccode) numeric(csource,ct,cs,cb,cp,cn,ci,ccode)
block numeric(nsource:readbuf,nt:mutbuf,ns:mutbuf,nb:u64,np:u64,nn:u64,ni:u64,nextent:u32)
  nr:readbuf = borrow.read(ns)
  nstatus:u32 = call(nr,nt,ni,nextent) {"function":"stage_one"}
  _ = loan.end(nr)
  nz:u32 = const 0
  nok:bool = compare.eq(nstatus,nz)
  none:u64 = const 1
  nnext:u64 = int.add.wrap(ni,none)
  branch nok loop(nsource,nt,ns,nb,np,nn,nnext) fail(nsource,nt,ns,nstatus)
block finish(fsource:readbuf,ft:mutbuf,fs:mutbuf,fb:u64,fp:u64)
  frole:u64 = const 3
  fzero:u64 = const 0
  fc:u32 = call(fsource,fs,frole,fzero,fb,fp) {"function":"owned_bind"}
  ret(fc)
block fail(xsource:readbuf,xt:mutbuf,xs:mutbuf,xc:u32)
  ret(xc)
end
fn stage_collect(source:readbuf,t:mutbuf,decode_budget:u64,profile:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  size:usize = const 240
  hdr:buffer,ok:bool = buffer.try_new(size)
  branch ok header(source,t,decode_budget,profile,hdr) failed(source,t,hdr)
block header(hs:readbuf,ht:mutbuf,hb:u64,hp:u64,ho:buffer)
  hm:mutbuf = borrow.mut(ho)
  hc:u32 = call(hs,ht,hm,hb,hp) {"function":"stage_header"}
  _ = loan.end(hm)
  _ = owner.drop(ho)
  hz:u32 = const 0
  hok:bool = compare.eq(hc,hz)
  branch hok allocate(hs,ht,hb,hp) refuse(hs,ht,hc)
block refuse(rs:readbuf,rt:mutbuf,rc:u32)
  ret(rc)
block allocate(as:readbuf,at:mutbuf,ab:u64,ap:u64)
  asize:usize = const 41208
  scratch:buffer,aok:bool = buffer.try_new(asize)
  branch aok run(as,at,ab,ap,scratch) failed(as,at,scratch)
block run(us:readbuf,ut:mutbuf,ub:u64,up:u64,uo:buffer)
  um:mutbuf = borrow.mut(uo)
  uc:u32 = call(us,ut,um,ub,up) {"function":"stage_collect_into"}
  _ = loan.end(um)
  _ = owner.drop(uo)
  ret(uc)
block failed(fs:readbuf,ft:mutbuf,fo:buffer)
  _ = owner.drop(fo)
  fc:u32 = const 4294966962
  ret(fc)
end
fn stage_rank_and_commit(t:readbuf,out:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  zero:usize = const 0
  n:u64 = buffer.load.u64.le(t,zero)
  one:u64 = const 1
  max:u64 = const 128
  small:bool = compare.lt(n,one)
  large:bool = compare.gt(n,max)
  bad:bool = bool.or(small,large)
  branch bad invalid(t,out) alloc_order(t,out,n)
block alloc_order(at:readbuf,ao:mutbuf,an:u64)
  a8:u64 = const 8
  as:u64 = int.mul.wrap(an,a8)
  ap:usize = int.cast(as) {"mode":"wrap"}
  ab:buffer,aok:bool = buffer.try_new(ap)
  branch aok alloc_input(at,ao,an,ab) fail_order(at,ao,ab)
block fail_order(ft:readbuf,fo:mutbuf,fb:buffer)
  _ = owner.drop(fb)
  fc:u32 = const 4294966962
  ret(fc)
block alloc_input(it:readbuf,io:mutbuf,in:u64,ib:buffer)
  i40:u64 = const 40
  i32:u64 = const 32
  ir:u64 = int.mul.wrap(in,i40)
  is:u64 = int.add.wrap(ir,i32)
  ip:usize = int.cast(is) {"mode":"wrap"}
  ii:buffer,iok:bool = buffer.try_new(ip)
  branch iok alloc_output(it,io,in,ib,ii) fail_input(it,io,ib,ii)
block fail_input(fit:readbuf,fio:mutbuf,fib:buffer,fii:buffer)
  _ = owner.drop(fii)
  _ = owner.drop(fib)
  fic:u32 = const 4294966962
  ret(fic)
block alloc_output(ot:readbuf,oo:mutbuf,on:u64,ob:buffer,oi:buffer)
  o16:u64 = const 16
  o32:u64 = const 32
  orr:u64 = int.mul.wrap(on,o16)
  os:u64 = int.add.wrap(orr,o32)
  op:usize = int.cast(os) {"mode":"wrap"}
  ox:buffer,ook:bool = buffer.try_new(op)
  branch ook sort(ot,oo,on,ob,oi,ox) fail_output(ot,oo,ob,oi,ox)
block fail_output(fot:readbuf,foo:mutbuf,fob:buffer,foi:buffer,fox:buffer)
  _ = owner.drop(fox)
  _ = owner.drop(foi)
  _ = owner.drop(fob)
  foc:u32 = const 4294966962
  ret(foc)
block sort(st:readbuf,so:mutbuf,sn:u64,sb:buffer,si:buffer,sx:buffer)
  sm:mutbuf = borrow.mut(sb)
  sorted:u64 = call(st,sm,sn) {"function":"stage_sort"}
  _ = loan.end(sm)
  sr:readbuf = borrow.read(sb)
  sim:mutbuf = borrow.mut(si)
  sabstain:u64 = call(st,sr,sim,sn) {"function":"stage_rank_input"}
  _ = loan.end(sim)
  _ = loan.end(sr)
  sir:readbuf = borrow.read(si)
  sxm:mutbuf = borrow.mut(sx)
  status:u32 = call(sir,sxm) {"function":"q32_rank"}
  _ = loan.end(sxm)
  _ = loan.end(sir)
  sz:u32 = const 0
  sok:bool = compare.eq(status,sz)
  branch sok commit(st,so,sn,sb,si,sx) rank_error(st,so,sb,si,sx,status)
block rank_error(et:readbuf,eo:mutbuf,eb:buffer,ei:buffer,ex:buffer,es:u32)
  _ = owner.drop(ex)
  _ = owner.drop(ei)
  _ = owner.drop(eb)
  ebase:u32 = const 4294966950
  ec:u32 = int.add.wrap(ebase,es)
  ret(ec)
block commit(ct:readbuf,co:mutbuf,cn:u64,cb:buffer,ci:buffer,cx:buffer)
  cr:readbuf = borrow.read(cb)
  cir:readbuf = borrow.read(ci)
  cxr:readbuf = borrow.read(cx)
  cc:u32 = call(ct,cr,cir,cxr,co,cn) {"function":"stage_commit"}
  _ = loan.end(cxr)
  _ = loan.end(cir)
  _ = loan.end(cr)
  _ = owner.drop(cx)
  _ = owner.drop(ci)
  _ = owner.drop(cb)
  ret(cc)
block invalid(xt:readbuf,xo:mutbuf)
  xc:u32 = const 4294966961
  ret(xc)
end
fn stage_owned_rank(source:readbuf,out:mutbuf,decode_budget:u64,stage_budget:u64,profile:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  bound:u64 = const 163640
  enough:bool = compare.eq(stage_budget,bound)
  branch enough allocate(source,out,decode_budget,profile) budget_error(source,out)
block allocate(as:readbuf,ao:mutbuf,ab:u64,ap:u64)
  size:usize = const 101624
  owner:buffer,ok:bool = buffer.try_new(size)
  branch ok collect(as,ao,ab,ap,owner) alloc_error(as,ao,owner)
block collect(cs:readbuf,co:mutbuf,cb:u64,cp:u64,ct:buffer)
  cm:mutbuf = borrow.mut(ct)
  cc:u32 = call(cs,cm,cb,cp) {"function":"stage_collect"}
  _ = loan.end(cm)
  cz:u32 = const 0
  cok:bool = compare.eq(cc,cz)
  branch cok rank(cs,co,ct) collect_error(cs,co,ct,cc)
block rank(rs:readbuf,ro:mutbuf,rt:buffer)
  rr:readbuf = borrow.read(rt)
  rc:u32 = call(rr,ro) {"function":"stage_rank_and_commit"}
  _ = loan.end(rr)
  _ = owner.drop(rt)
  ret(rc)
block collect_error(es:readbuf,eo:mutbuf,et:buffer,ec:u32)
  _ = owner.drop(et)
  ret(ec)
block alloc_error(fs:readbuf,fo:mutbuf,ft:buffer)
  _ = owner.drop(ft)
  fc:u32 = const 4294966962
  ret(fc)
block budget_error(bs:readbuf,bo:mutbuf)
  bc:u32 = const 4294966964
  ret(bc)
end
fn rank_owner_128k(source:readbuf,out:mutbuf,decode_budget:u64,stage_budget:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  profile:u64 = const 0
  code:u32 = call(source,out,decode_budget,stage_budget,profile) {"function":"stage_owned_rank"}
  ret(code)
end
fn rank_owner_1m(source:readbuf,out:mutbuf,decode_budget:u64,stage_budget:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  profile:u64 = const 1
  code:u32 = call(source,out,decode_budget,stage_budget,profile) {"function":"stage_owned_rank"}
  ret(code)
end
