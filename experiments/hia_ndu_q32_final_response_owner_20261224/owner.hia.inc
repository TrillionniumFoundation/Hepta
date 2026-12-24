fn final_owner_provider(binding:readbuf,snapshot:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  size:usize = const PROVIDER_BYTES
  input:buffer,ok:bool = buffer.try_new(size)
  branch ok pack(binding,snapshot,input) failed(binding,snapshot,input)
block pack(pb:readbuf,ps:mutbuf,pi:buffer)
  pm:mutbuf = borrow.mut(pi)
  used:u64 = call(pb,pm) {"function":"final_owner_provider_material"}
  _ = loan.end(pm)
  pr:readbuf = borrow.read(pi)
  p192:u64 = const 192
  pc:u32 = call(pr,ps,p192) {"function":"receipt_hash_at"}
  _ = loan.end(pr)
  _ = owner.drop(pi)
  ret(pc)
block failed(fb:readbuf,fs:mutbuf,fi:buffer)
  _ = owner.drop(fi)
  fc:u32 = const 4294966891
  ret(fc)
end
fn final_owner_emit(t:readbuf,snapshot:readbuf,out:mutbuf,n:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  c40:u64 = const 40
  c32:u64 = const 32
  rel:u64 = int.mul.wrap(n,c40)
  size:u64 = int.add.wrap(rel,c32)
  p:usize = int.cast(size) {"mode":"wrap"}
  rin:buffer,ok:bool = buffer.try_new(p)
  branch ok alloc_out(t,snapshot,out,n,p,rin) fail_in(t,snapshot,out,rin)
block fail_in(ft:readbuf,fs:readbuf,fo:mutbuf,fb:buffer)
  _ = owner.drop(fb)
  fc:u32 = const 4294966891
  ret(fc)
block alloc_out(at:readbuf,as:readbuf,ao:mutbuf,an:u64,az:usize,ai:buffer)
  a16:u64 = const 16
  a32:u64 = const 32
  arel:u64 = int.mul.wrap(an,a16)
  asize:u64 = int.add.wrap(arel,a32)
  ap:usize = int.cast(asize) {"mode":"wrap"}
  ab:buffer,aok:bool = buffer.try_new(ap)
  branch aok pack(at,as,ao,an,az,ap,ai,ab) fail_out(at,as,ao,ai,ab)
block fail_out(fot:readbuf,fos:readbuf,foo:mutbuf,foi:buffer,fob:buffer)
  _ = owner.drop(fob)
  _ = owner.drop(foi)
  foc:u32 = const 4294966891
  ret(foc)
block pack(pt:readbuf,ps:readbuf,po:mutbuf,pn:u64,pin:usize,pout:usize,pi:buffer,pb:buffer)
  p_ip:u64 = call(pt,pn) {"function":"final_owner_rank_input_pos"}
  p_op:u64 = call(pt,pn) {"function":"final_owner_rank_output_pos"}
  ip:usize = int.cast(p_ip) {"mode":"wrap"}
  op:usize = int.cast(p_op) {"mode":"wrap"}
  pz:usize = const 0
  pim:mutbuf = borrow.mut(pi)
  pom:mutbuf = borrow.mut(pb)
  _ = buffer.copy_range(pim,pt,pz,ip,pin)
  _ = buffer.copy_range(pom,pt,pz,op,pout)
  _ = loan.end(pom)
  _ = loan.end(pim)
  pir:readbuf = borrow.read(pi)
  por:readbuf = borrow.read(pb)
  pc:u32 = call(ps,pir,por,po) {"function":"final_response_core_native_response"}
  _ = loan.end(por)
  _ = loan.end(pir)
  _ = owner.drop(pb)
  _ = owner.drop(pi)
  ret(pc)
end
fn final_owner_after_eval(t:readbuf,binding:readbuf,out:mutbuf,used:u32) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  p0:usize = const 0
  p240:usize = const 240
  n:u64 = buffer.load.u64.le(t,p0)
  vals:u64 = buffer.load.u64.le(t,p240)
  u:u64 = int.cast(used) {"mode":"wrap"}
  shape:u64 = call(t,n,vals,u) {"function":"final_owner_snapshot_ok"}
  one:u64 = const 1
  ok:bool = compare.eq(shape,one)
  branch ok allocate(t,binding,out,n,vals) invalid(t,binding,out)
block allocate(at:readbuf,ab:readbuf,ao:mutbuf,an:u64,av:u64)
  a296:u64 = const 296
  a248:u64 = const 248
  a8:u64 = const 8
  ar:u64 = int.mul.wrap(an,a296)
  abase:u64 = int.add.wrap(ar,a248)
  arel:u64 = int.mul.wrap(av,a8)
  asize:u64 = int.add.wrap(abase,arel)
  ap:usize = int.cast(asize) {"mode":"wrap"}
  asnap:buffer,aok:bool = buffer.try_new(ap)
  branch aok pack(at,ab,ao,an,av,asnap) failed(at,ab,ao,asnap)
block pack(pt:readbuf,pb:readbuf,po:mutbuf,pn:u64,pv:u64,ps:buffer)
  pm:mutbuf = borrow.mut(ps)
  count:u64 = call(pt,pm,pn,pv) {"function":"final_owner_snapshot"}
  _ = loan.end(pm)
  pok:bool = compare.eq(count,pv)
  branch pok identity(pt,pb,po,pn,ps) bad_snapshot(pt,pb,po,ps)
block identity(it:readbuf,ib:readbuf,io:mutbuf,in:u64,is:buffer)
  im:mutbuf = borrow.mut(is)
  ic:u32 = call(ib,im) {"function":"final_owner_provider"}
  _ = loan.end(im)
  iz:u32 = const 0
  iok:bool = compare.eq(ic,iz)
  branch iok emit(it,ib,io,in,is) provider_error(it,ib,io,is,ic)
block emit(et:readbuf,eb:readbuf,eo:mutbuf,en:u64,es:buffer)
  er:readbuf = borrow.read(es)
  ec:u32 = call(et,er,eo,en) {"function":"final_owner_emit"}
  _ = loan.end(er)
  _ = owner.drop(es)
  ret(ec)
block provider_error(xt:readbuf,xb:readbuf,xo:mutbuf,xs:buffer,xc:u32)
  _ = owner.drop(xs)
  ret(xc)
block bad_snapshot(bt:readbuf,bb:readbuf,bo:mutbuf,bs:buffer)
  _ = owner.drop(bs)
  bc:u32 = const 4294966892
  ret(bc)
block failed(ft:readbuf,fb:readbuf,fo:mutbuf,fs:buffer)
  _ = owner.drop(fs)
  fc:u32 = const 4294966891
  ret(fc)
block invalid(rt:readbuf,rb:readbuf,ro:mutbuf)
  rc:u32 = const 4294966892
  ret(rc)
end
fn final_response_owned(raw:readbuf,out:mutbuf,binding:readbuf,decode_budget:u64,response_budget:u64,profile:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  bound:u64 = const 600000
  ok:bool = compare.eq(response_budget,bound)
  branch ok check(raw,out,binding,decode_budget,profile) budget_error(raw,out,binding)
block check(cr:readbuf,co:mutbuf,cb:readbuf,cd:u64,cp:u64)
  cvalid:u64 = call(cb) {"function":"final_owner_binding_ok"}
  cone:u64 = const 1
  cok:bool = compare.eq(cvalid,cone)
  branch cok allocate(cr,co,cb,cd,cp) binding_error(cr,co,cb)
block allocate(ar:readbuf,ao:mutbuf,ab:readbuf,ad:u64,ap:u64)
  size:usize = const 117272
  eval:buffer,aok:bool = buffer.try_new(size)
  branch aok evaluate(ar,ao,ab,ad,ap,eval) failed(ar,ao,ab,eval)
block evaluate(er:readbuf,eo:mutbuf,eb:readbuf,ed:u64,ep:u64,et:buffer)
  em:mutbuf = borrow.mut(et)
  ebudget:u64 = const 450000
  ec:u32 = call(er,em,ed,ebudget,ep) {"function":"evaluation_owned"}
  _ = loan.end(em)
  emin:u32 = const 944
  emax:u32 = const 117272
  es:bool = compare.lt(ec,emin)
  eg:bool = compare.gt(ec,emax)
  ebad:bool = bool.or(es,eg)
  branch ebad refused(er,eo,eb,et,ec) response(er,eo,eb,et,ec)
block response(rr:readbuf,ro:mutbuf,rb:readbuf,rt:buffer,ru:u32)
  rread:readbuf = borrow.read(rt)
  rc:u32 = call(rread,rb,ro,ru) {"function":"final_owner_after_eval"}
  _ = loan.end(rread)
  _ = owner.drop(rt)
  ret(rc)
block refused(xr:readbuf,xo:mutbuf,xb:readbuf,xt:buffer,xc:u32)
  _ = owner.drop(xt)
  ret(xc)
block failed(fr:readbuf,fo:mutbuf,fb:readbuf,ft:buffer)
  _ = owner.drop(ft)
  fc:u32 = const 4294966891
  ret(fc)
block budget_error(br:readbuf,bo:mutbuf,bb:readbuf)
  bc:u32 = const 4294966894
  ret(bc)
block binding_error(ir:readbuf,io:mutbuf,ib:readbuf)
  ic:u32 = const 4294966893
  ret(ic)
end
fn final_response_owner_128k(raw:readbuf,out:mutbuf,binding:readbuf,decode_budget:u64,response_budget:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  profile:u64 = const 0
  code:u32 = call(raw,out,binding,decode_budget,response_budget,profile) {"function":"final_response_owned"}
  ret(code)
end
fn final_response_owner_1m(raw:readbuf,out:mutbuf,binding:readbuf,decode_budget:u64,response_budget:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  profile:u64 = const 1
  code:u32 = call(raw,out,binding,decode_budget,response_budget,profile) {"function":"final_response_owned"}
  ret(code)
end
