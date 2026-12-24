fn eval_owner_small_frame(src:readbuf,dst:mutbuf,kind:u64) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  zero:u64 = const 0
  policy:bool = compare.eq(kind,zero)
  branch policy do_policy(src,dst) next(src,dst,kind)
block do_policy(ps:readbuf,pd:mutbuf)
  pc:u32 = call(pd) {"function":"eval_core_policy_frame"}
  ret(pc)
block next(ns:readbuf,nd:mutbuf,nk:u64)
  one:u64 = const 1
  prof:bool = compare.eq(nk,one)
  branch prof do_profile(ns,nd) next2(ns,nd,nk)
block do_profile(rs:readbuf,rd:mutbuf)
  rc:u32 = call(rs,rd) {"function":"eval_core_profile_frame"}
  ret(rc)
block next2(xs:readbuf,xd:mutbuf,xk:u64)
  two:u64 = const 2
  bound:bool = compare.eq(xk,two)
  branch bound do_bound(xs,xd) next3(xs,xd,xk)
block do_bound(bs:readbuf,bd:mutbuf)
  bc:u32 = call(bs,bd) {"function":"eval_core_bound_frame"}
  ret(bc)
block next3(ys:readbuf,yd:mutbuf,yk:u64)
  three:u64 = const 3
  contrib:bool = compare.eq(yk,three)
  branch contrib do_contrib(ys,yd) do_v2(ys,yd)
block do_contrib(cs:readbuf,cd:mutbuf)
  cc:u32 = call(cs,cd) {"function":"eval_core_contribution_frame"}
  ret(cc)
block do_v2(vs:readbuf,vd:mutbuf)
  vc:u32 = call(vs,vd) {"function":"eval_core_evaluation_v2_frame"}
  ret(vc)
end
fn eval_owner_hash_small(src:readbuf,dst:mutbuf,offset:u64,kind:u64,size:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  min:u64 = const 1
  max:u64 = const 362
  kmax:u64 = const 4
  small:bool = compare.lt(size,min)
  big:bool = compare.gt(size,max)
  kbad:bool = compare.gt(kind,kmax)
  b:bool = bool.or(small,big)
  bad:bool = bool.or(b,kbad)
  branch bad invalid(src,dst) allocate(src,dst,offset,kind,size)
block allocate(as:readbuf,ad:mutbuf,aa:u64,ak:u64,az:u64)
  ap:usize = int.cast(az) {"mode":"wrap"}
  ab:buffer,aok:bool = buffer.try_new(ap)
  branch aok frame(as,ad,aa,ak,ab) failed(as,ad,ab)
block frame(fs:readbuf,fd:mutbuf,fa:u64,fk:u64,fb:buffer)
  fm:mutbuf = borrow.mut(fb)
  fc:u32 = call(fs,fm,fk) {"function":"eval_owner_small_frame"}
  _ = loan.end(fm)
  fz:u32 = const 0
  fok:bool = compare.eq(fc,fz)
  branch fok hash(fs,fd,fa,fb) frame_error(fs,fd,fb,fc)
block hash(hs:readbuf,hd:mutbuf,ha:u64,hb:buffer)
  hr:readbuf = borrow.read(hb)
  hc:u32 = call(hr,hd,ha) {"function":"receipt_hash_at"}
  _ = loan.end(hr)
  _ = owner.drop(hb)
  ret(hc)
block frame_error(es:readbuf,ed:mutbuf,eb:buffer,ec:u32)
  _ = owner.drop(eb)
  er:u32 = const 4294966902
  ret(er)
block failed(xs:readbuf,xd:mutbuf,xb:buffer)
  _ = owner.drop(xb)
  xc:u32 = const 4294966901
  ret(xc)
block invalid(is:readbuf,id:mutbuf)
  ic:u32 = const 4294966902
  ret(ic)
end
fn eval_owner_axis_digest(out:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  size:usize = const 46
  data:buffer,ok:bool = buffer.try_new(size)
  branch ok fill(out,data) failed(out,data)
block fill(fo:mutbuf,fb:buffer)
  fm:mutbuf = borrow.mut(fb)
  count:u64 = call(fm) {"function":"eval_owner_axis"}
  _ = loan.end(fm)
  fr:readbuf = borrow.read(fb)
  fz:u64 = const 0
  fc:u32 = call(fr,fo,fz) {"function":"receipt_hash_at"}
  _ = loan.end(fr)
  _ = owner.drop(fb)
  ret(fc)
block failed(xo:mutbuf,xb:buffer)
  _ = owner.drop(xb)
  xc:u32 = const 4294966901
  ret(xc)
end
fn eval_owner_profile_axis(t:readbuf,axis:readbuf,out:mutbuf,ranklen:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  size:usize = const 80
  input:buffer,ok:bool = buffer.try_new(size)
  branch ok pack(t,axis,out,ranklen,input) failed(t,axis,out,input)
block pack(pt:readbuf,pa:readbuf,po:mutbuf,pl:u64,pb:buffer)
  pm:mutbuf = borrow.mut(pb)
  pc:u64 = call(pt,pa,pm,pl) {"function":"eval_owner_profile_input"}
  _ = loan.end(pm)
  pr:readbuf = borrow.read(pb)
  pzero:u64 = const 0
  pone:u64 = const 1
  psize:u64 = const 213
  pk:u32 = call(pr,po,pzero,pone,psize) {"function":"eval_owner_hash_small"}
  _ = loan.end(pr)
  _ = owner.drop(pb)
  ret(pk)
block failed(ft:readbuf,fa:readbuf,fo:mutbuf,fb:buffer)
  _ = owner.drop(fb)
  fc:u32 = const 4294966901
  ret(fc)
end
fn eval_owner_common(t:readbuf,out:mutbuf,ranklen:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  size:usize = const 32
  axis:buffer,ok:bool = buffer.try_new(size)
  branch ok axis_hash(t,out,ranklen,axis) failed(t,out,axis)
block axis_hash(at:readbuf,ao:mutbuf,al:u64,ab:buffer)
  am:mutbuf = borrow.mut(ab)
  ac:u32 = call(am) {"function":"eval_owner_axis_digest"}
  _ = loan.end(am)
  az:u32 = const 0
  aok:bool = compare.eq(ac,az)
  branch aok profile(at,ao,al,ab) axis_error(at,ao,ab,ac)
block axis_error(et:readbuf,eo:mutbuf,eb:buffer,ec:u32)
  _ = owner.drop(eb)
  ret(ec)
block profile(pt:readbuf,po:mutbuf,pl:u64,pb:buffer)
  pr:readbuf = borrow.read(pb)
  pc:u32 = call(pt,pr,po,pl) {"function":"eval_owner_profile_axis"}
  _ = loan.end(pr)
  _ = owner.drop(pb)
  pz:u32 = const 0
  pok:bool = compare.eq(pc,pz)
  branch pok policy(pt,po) refused(pt,po,pc)
block policy(yt:readbuf,yo:mutbuf)
  yoff:u64 = const 32
  ykind:u64 = const 0
  ysize:u64 = const 178
  yc:u32 = call(yt,yo,yoff,ykind,ysize) {"function":"eval_owner_hash_small"}
  ret(yc)
block refused(rt:readbuf,ro:mutbuf,rc:u32)
  ret(rc)
block failed(ft:readbuf,fo:mutbuf,fb:buffer)
  _ = owner.drop(fb)
  fc:u32 = const 4294966901
  ret(fc)
end
fn eval_owner_bound(t:readbuf,digest:mutbuf,row:u64,ranklen:u64,index:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  size:usize = const 160
  input:buffer,ok:bool = buffer.try_new(size)
  branch ok pack(t,digest,row,ranklen,index,input) failed(t,digest,input)
block pack(pt:readbuf,pd:mutbuf,pr:u64,pl:u64,pi:u64,pb:buffer)
  pm:mutbuf = borrow.mut(pb)
  pp:u64 = call(pt,pm,pr,pl,pi) {"function":"eval_owner_bound_input"}
  _ = loan.end(pm)
  pview:readbuf = borrow.read(pb)
  pzero:u64 = const 0
  pkind:u64 = const 2
  psize:u64 = const 190
  pc:u32 = call(pview,pd,pzero,pkind,psize) {"function":"eval_owner_hash_small"}
  _ = loan.end(pview)
  _ = owner.drop(pb)
  ret(pc)
block failed(ft:readbuf,fd:mutbuf,fb:buffer)
  _ = owner.drop(fb)
  fc:u32 = const 4294966901
  ret(fc)
end
fn eval_owner_contribution(t:readbuf,rows:mutbuf,row:u64,pos:u64,digest:buffer) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  size:usize = const 248
  input:buffer,ok:bool = buffer.try_new(size)
  branch ok pack(t,rows,row,pos,digest,input) failed(t,rows,digest,input)
block pack(pt:readbuf,prows:mutbuf,pr:u64,pp:u64,pd:buffer,pb:buffer)
  pdview:readbuf = borrow.read(pd)
  pm:mutbuf = borrow.mut(pb)
  ppck:u64 = call(pt,pdview,pm,pr) {"function":"eval_owner_contribution_input"}
  _ = loan.end(pm)
  _ = loan.end(pdview)
  idpos:usize = int.cast(pr) {"mode":"wrap"}
  idlen:u64 = buffer.load.u64.le(pt,idpos)
  c234:u64 = const 234
  extent:u64 = int.add.wrap(c234,idlen)
  pin:readbuf = borrow.read(pb)
  pdm:mutbuf = borrow.mut(pd)
  pzero:u64 = const 0
  pkind:u64 = const 3
  pc:u32 = call(pin,pdm,pzero,pkind,extent) {"function":"eval_owner_hash_small"}
  _ = loan.end(pdm)
  _ = loan.end(pin)
  _ = owner.drop(pb)
  pz:u32 = const 0
  pok:bool = compare.eq(pc,pz)
  branch pok support(pt,prows,pp,pd) refused(pt,prows,pd,pc)
block support(st:readbuf,srows:mutbuf,sp:u64,sd:buffer)
  sr:readbuf = borrow.read(sd)
  c176:u64 = const 176
  soff:u64 = int.add.wrap(sp,c176)
  sc:u32 = call(sr,srows,soff) {"function":"receipt_hash_at"}
  _ = loan.end(sr)
  _ = owner.drop(sd)
  ret(sc)
block refused(rt:readbuf,rrows:mutbuf,rd:buffer,rc:u32)
  _ = owner.drop(rd)
  ret(rc)
block failed(ft:readbuf,frows:mutbuf,fd:buffer,fb:buffer)
  _ = owner.drop(fb)
  _ = owner.drop(fd)
  fc:u32 = const 4294966901
  ret(fc)
end
fn eval_owner_one(t:readbuf,rows:mutbuf,row:u64,pos:u64,ranklen:u64,index:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  metadata:u64 = call(t,rows,row,pos) {"function":"eval_owner_metadata"}
  size:usize = const 32
  digest:buffer,ok:bool = buffer.try_new(size)
  branch ok bound(t,rows,row,pos,ranklen,index,digest) failed(t,rows,digest)
block bound(bt:readbuf,brs:mutbuf,br:u64,bp:u64,bl:u64,bi:u64,bd:buffer)
  bm:mutbuf = borrow.mut(bd)
  bc:u32 = call(bt,bm,br,bl,bi) {"function":"eval_owner_bound"}
  _ = loan.end(bm)
  bz:u32 = const 0
  bok:bool = compare.eq(bc,bz)
  branch bok contribution(bt,brs,br,bp,bd) refused(bt,brs,bd,bc)
block contribution(ct:readbuf,crs:mutbuf,cr:u64,cp:u64,cd:buffer)
  cc:u32 = call(ct,crs,cr,cp,cd) {"function":"eval_owner_contribution"}
  ret(cc)
block refused(rt:readbuf,rrs:mutbuf,rd:buffer,rc:u32)
  _ = owner.drop(rd)
  ret(rc)
block failed(ft:readbuf,frs:mutbuf,fd:buffer)
  _ = owner.drop(fd)
  fc:u32 = const 4294966901
  ret(fc)
end
fn eval_owner_rows(t:readbuf,common:readbuf,rows:mutbuf,ranklen:u64,n:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  header:u64 = call(t,common,rows) {"function":"eval_owner_rows_header"}
  zero:u64 = const 0
  jump loop(t,common,rows,ranklen,n,zero)
block loop(lt:readbuf,lm:readbuf,lr:mutbuf,ll:u64,ln:u64,li:u64)
  more:bool = compare.lt(li,ln)
  branch more one(lt,lm,lr,ll,ln,li) done(lt,lm,lr)
block one(ot:readbuf,om:readbuf,ors:mutbuf,ol:u64,on:u64,oi:u64)
  orow:u64 = call(oi) {"function":"eval_owner_candidate_row"}
  opos:u64 = call(oi) {"function":"eval_owner_row"}
  oc:u32 = call(ot,ors,orow,opos,ol,oi) {"function":"eval_owner_one"}
  oz:u32 = const 0
  ook:bool = compare.eq(oc,oz)
  onev:u64 = const 1
  next:u64 = int.add.wrap(oi,onev)
  branch ook loop(ot,om,ors,ol,on,next) refused(ot,om,ors,oc)
block refused(rt:readbuf,rm:readbuf,rr:mutbuf,rc:u32)
  ret(rc)
block done(dt:readbuf,dm:readbuf,dr:mutbuf)
  dc:u32 = const 0
  ret(dc)
end
fn eval_owner_frame_digest(rows:readbuf,rin:readbuf,rout:readbuf,out:mutbuf,size:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  min:u64 = const 110
  max:u64 = const 72178
  small:bool = compare.lt(size,min)
  big:bool = compare.gt(size,max)
  bad:bool = bool.or(small,big)
  branch bad invalid(rows,rin,rout,out) allocate(rows,rin,rout,out,size)
block allocate(ar:readbuf,ai:readbuf,ao:readbuf,ad:mutbuf,az:u64)
  ap:usize = int.cast(az) {"mode":"wrap"}
  ab:buffer,aok:bool = buffer.try_new(ap)
  branch aok frame(ar,ai,ao,ad,ab) failed(ar,ai,ao,ad,ab)
block frame(fr:readbuf,fi:readbuf,fo:readbuf,fd:mutbuf,fb:buffer)
  fm:mutbuf = borrow.mut(fb)
  fc:u32 = call(fr,fi,fo,fm) {"function":"eval_core_eval_frame"}
  _ = loan.end(fm)
  fz:u32 = const 0
  fok:bool = compare.eq(fc,fz)
  branch fok hash(fr,fi,fo,fd,fb) refused(fr,fi,fo,fd,fb)
block hash(hr:readbuf,hi:readbuf,ho:readbuf,hd:mutbuf,hb:buffer)
  hview:readbuf = borrow.read(hb)
  h64:u64 = const 64
  hc:u32 = call(hview,hd,h64) {"function":"receipt_hash_at"}
  _ = loan.end(hview)
  _ = owner.drop(hb)
  ret(hc)
block refused(rr:readbuf,ri:readbuf,ro:readbuf,rd:mutbuf,rb:buffer)
  _ = owner.drop(rb)
  rc:u32 = const 4294966902
  ret(rc)
block failed(xr:readbuf,xi:readbuf,xo:readbuf,xd:mutbuf,xb:buffer)
  _ = owner.drop(xb)
  xc:u32 = const 4294966901
  ret(xc)
block invalid(ir:readbuf,ii:readbuf,io:readbuf,id:mutbuf)
  ic:u32 = const 4294966902
  ret(ic)
end
fn eval_owner_base(t:readbuf,rows:readbuf,out:mutbuf,n:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  c40:u64 = const 40
  c32:u64 = const 32
  rel:u64 = int.mul.wrap(n,c40)
  size:u64 = int.add.wrap(rel,c32)
  p:usize = int.cast(size) {"mode":"wrap"}
  rin:buffer,ok:bool = buffer.try_new(p)
  branch ok alloc_out(t,rows,out,n,p,rin) fail_in(t,rows,out,rin)
block fail_in(ft:readbuf,fr:readbuf,fo:mutbuf,fb:buffer)
  _ = owner.drop(fb)
  fc:u32 = const 4294966901
  ret(fc)
block alloc_out(at:readbuf,ar:readbuf,ao:mutbuf,an:u64,as:usize,ai:buffer)
  a16:u64 = const 16
  a32:u64 = const 32
  arel:u64 = int.mul.wrap(an,a16)
  az:u64 = int.add.wrap(arel,a32)
  ap:usize = int.cast(az) {"mode":"wrap"}
  ab:buffer,aok:bool = buffer.try_new(ap)
  branch aok pack(at,ar,ao,an,as,ap,ai,ab) fail_out(at,ar,ao,ai,ab)
block fail_out(fot:readbuf,forr:readbuf,foo:mutbuf,foi:buffer,fob:buffer)
  _ = owner.drop(fob)
  _ = owner.drop(foi)
  foc:u32 = const 4294966901
  ret(foc)
block pack(pt:readbuf,pr:readbuf,po:mutbuf,pn:u64,pin:usize,pout:usize,pi:buffer,pb:buffer)
  p_ip:u64 = call(pt,pn) {"function":"eval_owner_rank_input_pos"}
  p_op:u64 = call(pt,pn) {"function":"eval_owner_rank_output_pos"}
  ip:usize = int.cast(p_ip) {"mode":"wrap"}
  op:usize = int.cast(p_op) {"mode":"wrap"}
  pz:usize = const 0
  pim:mutbuf = borrow.mut(pi)
  pom:mutbuf = borrow.mut(pb)
  _ = buffer.copy_range(pim,pt,pz,ip,pin)
  _ = buffer.copy_range(pom,pt,pz,op,pout)
  _ = loan.end(pom)
  _ = loan.end(pim)
  length:u64 = call(pt,pn) {"function":"eval_owner_frame_len"}
  pir:readbuf = borrow.read(pi)
  por:readbuf = borrow.read(pb)
  pc:u32 = call(pr,pir,por,po,length) {"function":"eval_owner_frame_digest"}
  _ = loan.end(por)
  _ = loan.end(pir)
  _ = owner.drop(pb)
  _ = owner.drop(pi)
  ret(pc)
end
fn eval_owner_v2(t:readbuf,common:mutbuf,n:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  size:usize = const 72
  input:buffer,ok:bool = buffer.try_new(size)
  branch ok pack(t,common,n,input) failed(t,common,input)
block pack(pt:readbuf,pc:mutbuf,pn:u64,pb:buffer)
  pcr:readbuf = borrow.read(pc)
  pm:mutbuf = borrow.mut(pb)
  packed:u64 = call(pcr,pt,pm,pn) {"function":"eval_owner_v2_input"}
  _ = loan.end(pm)
  _ = loan.end(pcr)
  pr:readbuf = borrow.read(pb)
  p96:u64 = const 96
  p4:u64 = const 4
  p88:u64 = const 88
  code:u32 = call(pr,pc,p96,p4,p88) {"function":"eval_owner_hash_small"}
  _ = loan.end(pr)
  _ = owner.drop(pb)
  ret(code)
block failed(ft:readbuf,fc:mutbuf,fb:buffer)
  _ = owner.drop(fb)
  fcode:u32 = const 4294966901
  ret(fcode)
end
fn eval_owner_after_receipt(t:readbuf,out:mutbuf,used:u32) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  p0:usize = const 0
  p240:usize = const 240
  n:u64 = buffer.load.u64.le(t,p0)
  vals:u64 = buffer.load.u64.le(t,p240)
  one:u64 = const 1
  max:u64 = const 128
  maxval:u64 = const 8320
  small:bool = compare.lt(n,one)
  big:bool = compare.gt(n,max)
  vbad:bool = compare.gt(vals,maxval)
  b:bool = bool.or(small,big)
  bad:bool = bool.or(b,vbad)
  branch bad invalid(t,out) size(t,out,used,n)
block size(st:readbuf,so:mutbuf,su:u32,sn:u64)
  sl:u64 = call(st,sn) {"function":"eval_owner_rank_len"}
  s96:u64 = const 96
  s32:u64 = const 32
  sr:u64 = int.mul.wrap(sn,s32)
  sc:u64 = int.add.wrap(sl,s96)
  se:u64 = int.add.wrap(sc,sr)
  sa:u64 = int.cast(su) {"mode":"wrap"}
  sok:bool = compare.eq(se,sa)
  branch sok alloc_common(st,so,sa,sn,sl) invalid(st,so)
block alloc_common(at:readbuf,ao:mutbuf,au:u64,an:u64,al:u64)
  a128:usize = const 128
  ac:buffer,aok:bool = buffer.try_new(a128)
  branch aok common(at,ao,au,an,al,ac) fail_common(at,ao,ac)
block fail_common(ft:readbuf,fo:mutbuf,fc:buffer)
  _ = owner.drop(fc)
  fcode:u32 = const 4294966901
  ret(fcode)
block common(ct:readbuf,co:mutbuf,cu:u64,cn:u64,cl:u64,cc:buffer)
  cm:mutbuf = borrow.mut(cc)
  ccode:u32 = call(ct,cm,cl) {"function":"eval_owner_common"}
  _ = loan.end(cm)
  cz:u32 = const 0
  cok:bool = compare.eq(ccode,cz)
  branch cok alloc_rows(ct,co,cu,cn,cl,cc) common_error(ct,co,cc,ccode)
block common_error(et:readbuf,eo:mutbuf,ec:buffer,err:u32)
  _ = owner.drop(ec)
  ret(err)
block alloc_rows(rt:readbuf,ro:mutbuf,ru:u64,rn:u64,rl:u64,rc:buffer)
  r208:u64 = const 208
  r72:u64 = const 72
  rrel:u64 = int.mul.wrap(rn,r208)
  rsize:u64 = int.add.wrap(rrel,r72)
  rp:usize = int.cast(rsize) {"mode":"wrap"}
  rr:buffer,rok:bool = buffer.try_new(rp)
  branch rok rows(rt,ro,ru,rn,rl,rc,rr) fail_rows(rt,ro,rc,rr)
block fail_rows(frt:readbuf,fro:mutbuf,frc:buffer,frr:buffer)
  _ = owner.drop(frr)
  _ = owner.drop(frc)
  frcode:u32 = const 4294966901
  ret(frcode)
block rows(wt:readbuf,wo:mutbuf,wu:u64,wn:u64,wl:u64,wc:buffer,wr:buffer)
  wcr:readbuf = borrow.read(wc)
  wrm:mutbuf = borrow.mut(wr)
  wcode:u32 = call(wt,wcr,wrm,wl,wn) {"function":"eval_owner_rows"}
  _ = loan.end(wrm)
  _ = loan.end(wcr)
  wz:u32 = const 0
  wok:bool = compare.eq(wcode,wz)
  branch wok base(wt,wo,wu,wn,wc,wr) rows_error(wt,wo,wc,wr,wcode)
block base(bt:readbuf,bo:mutbuf,bu:u64,bn:u64,bc:buffer,br:buffer)
  brv:readbuf = borrow.read(br)
  bcm:mutbuf = borrow.mut(bc)
  bcode:u32 = call(bt,brv,bcm,bn) {"function":"eval_owner_base"}
  _ = loan.end(bcm)
  _ = loan.end(brv)
  bz:u32 = const 0
  bok:bool = compare.eq(bcode,bz)
  branch bok v2(bt,bo,bu,bn,bc,br) rows_error(bt,bo,bc,br,bcode)
block v2(vt:readbuf,vo:mutbuf,vu:u64,vn:u64,vc:buffer,vr:buffer)
  vcm:mutbuf = borrow.mut(vc)
  vcode:u32 = call(vt,vcm,vn) {"function":"eval_owner_v2"}
  _ = loan.end(vcm)
  vz:u32 = const 0
  vok:bool = compare.eq(vcode,vz)
  branch vok commit(vt,vo,vu,vn,vc,vr) rows_error(vt,vo,vc,vr,vcode)
block commit(kt:readbuf,ko:mutbuf,ku:u64,kn:u64,kc:buffer,kr:buffer)
  kcr:readbuf = borrow.read(kc)
  krr:readbuf = borrow.read(kr)
  kcode:u32 = call(kt,kcr,krr,ko,ku,kn) {"function":"eval_owner_commit"}
  _ = loan.end(krr)
  _ = loan.end(kcr)
  _ = owner.drop(kr)
  _ = owner.drop(kc)
  ret(kcode)
block rows_error(xr:readbuf,xo:mutbuf,xc:buffer,xb:buffer,xcode:u32)
  _ = owner.drop(xb)
  _ = owner.drop(xc)
  ret(xcode)
block invalid(it:readbuf,io:mutbuf)
  ic:u32 = const 4294966902
  ret(ic)
end
fn evaluation_owned(raw:readbuf,out:mutbuf,decode_budget:u64,evaluation_budget:u64,profile:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  bound:u64 = const 450000
  ok:bool = compare.eq(evaluation_budget,bound)
  branch ok allocate(raw,out,decode_budget,profile) budget_error(raw,out)
block allocate(ar:readbuf,ao:mutbuf,ab:u64,ap:u64)
  size:usize = const 113048
  receipt:buffer,aok:bool = buffer.try_new(size)
  branch aok owned(ar,ao,ab,ap,receipt) failed(ar,ao,receipt)
block owned(orr:readbuf,oo:mutbuf,ob:u64,op:u64,ot:buffer)
  om:mutbuf = borrow.mut(ot)
  obudget:u64 = const 300000
  oc:u32 = call(orr,om,ob,obudget,op) {"function":"receipt_owned"}
  _ = loan.end(om)
  omin:u32 = const 784
  omax:u32 = const 113048
  os:bool = compare.lt(oc,omin)
  og:bool = compare.gt(oc,omax)
  bad:bool = bool.or(os,og)
  branch bad refused(orr,oo,ot,oc) evaluate(orr,oo,ot,oc)
block evaluate(er:readbuf,eo:mutbuf,et:buffer,eu:u32)
  ev:readbuf = borrow.read(et)
  ec:u32 = call(ev,eo,eu) {"function":"eval_owner_after_receipt"}
  _ = loan.end(ev)
  _ = owner.drop(et)
  ret(ec)
block refused(rr:readbuf,ro:mutbuf,rt:buffer,rc:u32)
  _ = owner.drop(rt)
  ret(rc)
block failed(fr:readbuf,fo:mutbuf,ft:buffer)
  _ = owner.drop(ft)
  fc:u32 = const 4294966901
  ret(fc)
block budget_error(br:readbuf,bo:mutbuf)
  bc:u32 = const 4294966904
  ret(bc)
end
fn evaluation_owner_128k(raw:readbuf,out:mutbuf,decode_budget:u64,evaluation_budget:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  profile:u64 = const 0
  code:u32 = call(raw,out,decode_budget,evaluation_budget,profile) {"function":"evaluation_owned"}
  ret(code)
end
fn evaluation_owner_1m(raw:readbuf,out:mutbuf,decode_budget:u64,evaluation_budget:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(*)
  profile:u64 = const 1
  code:u32 = call(raw,out,decode_budget,evaluation_budget,profile) {"function":"evaluation_owned"}
  ret(code)
end
